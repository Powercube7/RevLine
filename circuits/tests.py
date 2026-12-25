from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from laptimes.models import LapTime

from .leaderboard import (
    get_leaderboard,
    get_personal_bests,
    get_progression,
    get_stats,
    get_user_rank,
)
from .models import Circuit, Comment

User = get_user_model()


class CircuitModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='rider1', password='password123')
        self.circuit = Circuit.objects.create(
            name='MotorPark Romania',
            country='Romania',
            length_km=Decimal('4.129'),
            latitude=44.779422,
            longitude=26.471723,
        )

    def test_record_returns_none_when_empty(self):
        self.assertIsNone(self.circuit.record())
        self.assertIsNone(self.circuit.record(LapTime.Category.SUPERBIKE))

    def test_record_returns_fastest_overall_and_by_category(self):
        slow_sbk = LapTime.objects.create(
            user=self.user,
            circuit=self.circuit,
            category=LapTime.Category.SUPERBIKE,
            time_ms=105000,
            session_date=date(2026, 6, 1),
        )
        fast_sbk = LapTime.objects.create(
            user=self.user,
            circuit=self.circuit,
            category=LapTime.Category.SUPERBIKE,
            time_ms=98450,
            session_date=date(2026, 6, 2),
        )
        fast_ssp = LapTime.objects.create(
            user=self.user,
            circuit=self.circuit,
            category=LapTime.Category.SUPERSPORT,
            time_ms=102120,
            session_date=date(2026, 6, 2),
        )

        self.assertEqual(self.circuit.record(), fast_sbk)
        self.assertEqual(self.circuit.record(LapTime.Category.SUPERBIKE), fast_sbk)
        self.assertEqual(self.circuit.record(LapTime.Category.SUPERSPORT), fast_ssp)
        self.assertIsNone(self.circuit.record(LapTime.Category.SUPERSPORT_300))
        self.assertNotEqual(self.circuit.record(), slow_sbk)

    def test_comment_ordering_newest_first(self):
        first = Comment.objects.create(
            user=self.user,
            circuit=self.circuit,
            body='Good grip in T1.',
        )
        second = Comment.objects.create(
            user=self.user,
            circuit=self.circuit,
            body='Watch dust on T4.',
        )
        self.assertEqual(list(self.circuit.comments.all()), [second, first])

    def test_seed_demo_is_idempotent_and_populates_all_categories(self):
        call_command('seed_demo')
        circuit_count = Circuit.objects.count()
        lap_count = LapTime.objects.count()
        comment_count = Comment.objects.count()
        user_count = User.objects.count()

        self.assertGreaterEqual(circuit_count, 12)
        self.assertGreaterEqual(lap_count, 150)
        self.assertGreaterEqual(comment_count, 40)
        self.assertGreaterEqual(user_count, 12)

        categories_present = set(LapTime.objects.values_list('category', flat=True).distinct())
        self.assertEqual(
            categories_present,
            {
                LapTime.Category.SUPERSPORT_300,
                LapTime.Category.SUPERSPORT,
                LapTime.Category.SUPERBIKE,
            },
        )
        conditions_present = set(LapTime.objects.values_list('track_condition', flat=True).distinct())
        self.assertEqual(
            conditions_present,
            {LapTime.TrackCondition.DRY, LapTime.TrackCondition.WET},
        )

        # Re-running without --reset should not duplicate data
        call_command('seed_demo')
        self.assertEqual(Circuit.objects.count(), circuit_count)
        self.assertEqual(LapTime.objects.count(), lap_count)
        self.assertEqual(Comment.objects.count(), comment_count)
        self.assertEqual(User.objects.count(), user_count)

        # Reset should regenerate the same deterministic counts
        call_command('seed_demo', '--reset')
        self.assertEqual(Circuit.objects.count(), circuit_count)
        self.assertEqual(LapTime.objects.count(), lap_count)
        self.assertEqual(Comment.objects.count(), comment_count)


class LeaderboardTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username='alice', password='Password!123')
        self.bob = User.objects.create_user(username='bob', password='Password!123')
        self.carol = User.objects.create_user(username='carol', password='Password!123')
        self.circuit1 = Circuit.objects.create(
            name='MotorPark Romania',
            country='Romania',
            length_km=Decimal('4.129'),
            latitude=44.779422,
            longitude=26.471723,
        )
        self.circuit2 = Circuit.objects.create(
            name='Brno Circuit',
            country='Czech Republic',
            length_km=Decimal('5.403'),
            latitude=49.20472,
            longitude=16.45056,
        )

        # Alice has two SBK laps on circuit1 (best = 98000) and one on circuit2
        self.alice_c1_old = LapTime.objects.create(
            user=self.alice,
            circuit=self.circuit1,
            category=LapTime.Category.SUPERBIKE,
            time_ms=101000,
            session_date=date(2026, 5, 1),
        )
        self.alice_c1_best = LapTime.objects.create(
            user=self.alice,
            circuit=self.circuit1,
            category=LapTime.Category.SUPERBIKE,
            time_ms=98000,
            session_date=date(2026, 6, 1),
        )
        self.alice_c1_same_day = LapTime.objects.create(
            user=self.alice,
            circuit=self.circuit1,
            category=LapTime.Category.SUPERBIKE,
            time_ms=100000,
            session_date=date(2026, 6, 1),
        )
        self.alice_c2_best = LapTime.objects.create(
            user=self.alice,
            circuit=self.circuit2,
            category=LapTime.Category.SUPERSPORT,
            time_ms=125000,
            session_date=date(2026, 6, 10),
        )

        # Bob is faster on circuit1 in SBK
        self.bob_c1_best = LapTime.objects.create(
            user=self.bob,
            circuit=self.circuit1,
            category=LapTime.Category.SUPERBIKE,
            time_ms=96500,
            session_date=date(2026, 6, 2),
        )
        # Bob also rode SSP slower
        self.bob_c1_ssp = LapTime.objects.create(
            user=self.bob,
            circuit=self.circuit1,
            category=LapTime.Category.SUPERSPORT,
            time_ms=103000,
            session_date=date(2026, 6, 3),
        )

    def test_get_leaderboard_personal_bests_and_filter(self):
        overall = get_leaderboard(self.circuit1)
        self.assertEqual(len(overall), 2)
        self.assertEqual(overall[0]['rank'], 1)
        self.assertEqual(overall[0]['user'], self.bob)
        self.assertEqual(overall[0]['lap'], self.bob_c1_best)
        self.assertEqual(overall[1]['rank'], 2)
        self.assertEqual(overall[1]['user'], self.alice)
        self.assertEqual(overall[1]['lap'], self.alice_c1_best)

        ssp = get_leaderboard(self.circuit1, LapTime.Category.SUPERSPORT)
        self.assertEqual(len(ssp), 1)
        self.assertEqual(ssp[0]['lap'], self.bob_c1_ssp)

    def test_get_user_rank(self):
        self.assertEqual(get_user_rank(self.bob, self.circuit1), 1)
        self.assertEqual(get_user_rank(self.alice, self.circuit1), 2)
        self.assertIsNone(get_user_rank(self.carol, self.circuit1))
        self.assertIsNone(get_user_rank(AnonymousUser(), self.circuit1))

    def test_get_personal_bests(self):
        bests = get_personal_bests(self.alice)
        self.assertEqual(bests, [self.alice_c2_best, self.alice_c1_best])
        self.assertEqual(get_personal_bests(self.carol), [])

    def test_get_stats(self):
        stats = get_stats(self.alice)
        self.assertEqual(stats['total_laps'], 4)
        self.assertEqual(stats['best_lap'], self.alice_c1_best)
        self.assertEqual(stats['avg_time_ms'], 125000)
        self.assertEqual(stats['avg_time_formatted'], '2:05.000')
        self.assertEqual(len(stats['track_day_averages']), 3)
        june1 = [row for row in stats['track_day_averages'] if row['session_date'] == date(2026, 6, 1)][0]
        self.assertEqual(june1['avg_ms'], 99000)
        self.assertEqual(june1['lap_count'], 2)

        empty_stats = get_stats(self.carol)
        self.assertEqual(empty_stats['total_laps'], 0)
        self.assertIsNone(empty_stats['best_lap'])
        self.assertIsNone(empty_stats['avg_time_ms'])

    def test_get_progression_chronological(self):
        progression = get_progression(
            self.alice,
            self.circuit1,
            LapTime.Category.SUPERBIKE,
        )
        self.assertEqual(
            progression,
            [self.alice_c1_old, self.alice_c1_best, self.alice_c1_same_day],
        )


class CircuitViewsTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username='alice', password='Password!123')
        self.bob = User.objects.create_user(username='bob', password='Password!123')
        self.circuit = Circuit.objects.create(
            name='MotorPark Romania',
            country='Romania',
            length_km=Decimal('4.129'),
            latitude=44.779422,
            longitude=26.471723,
        )
        self.lap_sbk = LapTime.objects.create(
            user=self.alice,
            circuit=self.circuit,
            category=LapTime.Category.SUPERBIKE,
            time_ms=98450,
            session_date=date(2026, 6, 1),
        )
        self.lap_ssp = LapTime.objects.create(
            user=self.bob,
            circuit=self.circuit,
            category=LapTime.Category.SUPERSPORT,
            time_ms=102000,
            session_date=date(2026, 6, 2),
        )

    def test_circuit_list_public(self):
        response = self.client.get(reverse('circuits:list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'MotorPark Romania')
        self.assertContains(response, '1:38.450')

    def test_circuit_detail_filters_by_category(self):
        url = reverse('circuits:detail', args=[self.circuit.pk])
        all_resp = self.client.get(url)
        self.assertEqual(all_resp.status_code, 200)
        self.assertContains(all_resp, '1:38.450')
        self.assertContains(all_resp, '1:42.000')

        ssp_resp = self.client.get(f'{url}?category=Supersport')
        self.assertEqual(ssp_resp.status_code, 200)
        self.assertContains(ssp_resp, '1:42.000')
        self.assertNotContains(ssp_resp, '1:38.450')

        invalid_resp = self.client.get(f'{url}?category=InvalidClass')
        self.assertEqual(invalid_resp.status_code, 200)
        self.assertEqual(invalid_resp.context['selected_category'], '')

    def test_add_comment_requires_login_and_validates(self):
        url = reverse('circuits:add_comment', args=[self.circuit.pk])
        anon = self.client.post(url, {'body': 'Nice track!'})
        self.assertRedirects(anon, f"{reverse('login')}?next={url}")

        self.client.force_login(self.alice)
        blank = self.client.post(url, {'body': '   '})
        self.assertEqual(blank.status_code, 200)
        self.assertFalse(Comment.objects.exists())

        ok = self.client.post(url, {'body': 'Great grip in Turn 1.'})
        self.assertRedirects(ok, reverse('circuits:detail', args=[self.circuit.pk]))
        self.assertEqual(Comment.objects.count(), 1)
        self.assertEqual(Comment.objects.first().user, self.alice)

    def test_delete_comment_author_only(self):
        comment = Comment.objects.create(
            user=self.alice,
            circuit=self.circuit,
            body='Wet patch in Turn 4.',
        )
        url = reverse('comment_delete', args=[comment.pk])

        anon = self.client.get(url)
        self.assertRedirects(anon, f"{reverse('login')}?next={url}")

        self.client.force_login(self.bob)
        forbidden = self.client.post(url)
        self.assertEqual(forbidden.status_code, 404)
        self.assertTrue(Comment.objects.filter(pk=comment.pk).exists())

        self.client.force_login(self.alice)
        confirm = self.client.get(url)
        self.assertEqual(confirm.status_code, 200)
        self.assertTemplateUsed(confirm, 'circuits/comment_confirm_delete.html')

        deleted = self.client.post(url)
        self.assertRedirects(deleted, reverse('circuits:detail', args=[self.circuit.pk]))
        self.assertFalse(Comment.objects.filter(pk=comment.pk).exists())
