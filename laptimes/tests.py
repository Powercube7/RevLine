from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from circuits.models import Circuit

from .forms import LapTimeForm, parse_lap_time
from .models import LapTime

User = get_user_model()


class LapTimeModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='rider1', password='password123')
        self.circuit = Circuit.objects.create(
            name='Transilvania Motor Ring',
            country='Romania',
            length_km=Decimal('3.708'),
            latitude=46.43528,
            longitude=24.42694,
        )

    def _make_lap(self, time_ms: int) -> LapTime:
        return LapTime(
            user=self.user,
            circuit=self.circuit,
            category=LapTime.Category.SUPERSPORT,
            time_ms=time_ms,
            session_date=date(2026, 7, 10),
            track_condition=LapTime.TrackCondition.DRY,
            bike_model='Yamaha R6',
        )

    def test_formatted_lap_time(self):
        self.assertEqual(self._make_lap(92450).formatted(), '1:32.450')
        self.assertEqual(self._make_lap(59005).formatted(), '0:59.005')
        self.assertEqual(self._make_lap(120000).formatted(), '2:00.000')

    def test_zero_time_fails_validation(self):
        lap = self._make_lap(0)
        with self.assertRaises(ValidationError):
            lap.full_clean()


class LapTimeFormTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='rider1', password='password123')
        self.circuit = Circuit.objects.create(
            name='MotorPark Romania',
            country='Romania',
            length_km=Decimal('4.129'),
            latitude=44.779422,
            longitude=26.471723,
        )

    def test_parse_lap_time_valid(self):
        self.assertEqual(parse_lap_time('1:32.450'), 92450)
        self.assertEqual(parse_lap_time(' 0:59.005 '), 59005)
        self.assertEqual(parse_lap_time('12:00.000'), 720000)
        self.assertEqual(parse_lap_time('1:45.2'), 105200)
        self.assertEqual(parse_lap_time('1:45.23'), 105230)
        self.assertEqual(parse_lap_time('1:45.05'), 105050)

    def test_parse_lap_time_invalid(self):
        for bad in ['', '92.450', '1:60.000', '1:32.', '1:32.4567', '-1:32.450', '0:00.000', 'abc']:
            with self.subTest(value=bad):
                with self.assertRaises(ValidationError):
                    parse_lap_time(bad)

    def test_form_prefills_formatted_time_on_edit(self):
        lap = LapTime.objects.create(
            user=self.user,
            circuit=self.circuit,
            category=LapTime.Category.SUPERBIKE,
            time_ms=92450,
            session_date=date(2026, 8, 1),
            track_condition=LapTime.TrackCondition.DRY,
        )
        form = LapTimeForm(instance=lap)
        self.assertEqual(form.fields['time'].initial, '1:32.450')


class LapTimeViewsTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='owner', password='Password!123')
        self.other = User.objects.create_user(username='other', password='Password!123')
        self.circuit = Circuit.objects.create(
            name='MotorPark Romania',
            country='Romania',
            length_km=Decimal('4.129'),
            latitude=44.779422,
            longitude=26.471723,
        )
        self.owner_lap = LapTime.objects.create(
            user=self.owner,
            circuit=self.circuit,
            category=LapTime.Category.SUPERBIKE,
            time_ms=98450,
            session_date=date(2026, 6, 15),
            track_condition=LapTime.TrackCondition.DRY,
            bike_model='BMW S1000RR',
            notes='Good rear grip.',
        )
        self.other_lap = LapTime.objects.create(
            user=self.other,
            circuit=self.circuit,
            category=LapTime.Category.SUPERSPORT,
            time_ms=102000,
            session_date=date(2026, 6, 16),
            track_condition=LapTime.TrackCondition.WET,
        )

    def test_routes_require_login(self):
        urls = [
            reverse('laptimes:list'),
            reverse('laptimes:add'),
            reverse('laptimes:edit', args=[self.owner_lap.pk]),
            reverse('laptimes:delete', args=[self.owner_lap.pk]),
        ]
        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertRedirects(response, f"{reverse('login')}?next={url}")

    def test_list_shows_only_own_laps(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse('laptimes:list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '1:38.450')
        self.assertNotContains(response, '1:42.000')

    def test_create_lap_assigns_current_user(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse('laptimes:add'),
            {
                'circuit': self.circuit.pk,
                'category': LapTime.Category.SUPERSPORT,
                'time': '1:32.450',
                'session_date': '2026-07-01',
                'track_condition': LapTime.TrackCondition.DRY,
                'bike_model': 'Yamaha R6',
                'notes': '1.6 bar rear',
            },
        )
        self.assertRedirects(response, reverse('laptimes:list'))
        created = LapTime.objects.get(time_ms=92450)
        self.assertEqual(created.user, self.owner)

    def test_create_lap_rejects_invalid_time(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse('laptimes:add'),
            {
                'circuit': self.circuit.pk,
                'category': LapTime.Category.SUPERSPORT,
                'time': '-1:10.000',
                'session_date': '2026-07-01',
                'track_condition': LapTime.TrackCondition.DRY,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context['form'],
            'time',
            'Enter a valid lap time in M:SS.mmm format (e.g. 1:32.450).',
        )

    def test_edit_own_lap_and_block_other_user(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse('laptimes:edit', args=[self.owner_lap.pk]),
            {
                'circuit': self.circuit.pk,
                'category': LapTime.Category.SUPERBIKE,
                'time': '1:37.100',
                'session_date': '2026-06-15',
                'track_condition': LapTime.TrackCondition.DRY,
                'bike_model': 'BMW S1000RR',
                'notes': 'Updated note.',
            },
        )
        self.assertRedirects(response, reverse('laptimes:list'))
        self.owner_lap.refresh_from_db()
        self.assertEqual(self.owner_lap.time_ms, 97100)
        self.assertEqual(self.owner_lap.notes, 'Updated note.')

        forbidden_get = self.client.get(reverse('laptimes:edit', args=[self.other_lap.pk]))
        self.assertEqual(forbidden_get.status_code, 404)

    def test_delete_own_lap_and_block_other_user(self):
        self.client.force_login(self.owner)
        confirm = self.client.get(reverse('laptimes:delete', args=[self.owner_lap.pk]))
        self.assertEqual(confirm.status_code, 200)
        self.assertTemplateUsed(confirm, 'laptimes/confirm_delete.html')

        response = self.client.post(reverse('laptimes:delete', args=[self.owner_lap.pk]))
        self.assertRedirects(response, reverse('laptimes:list'))
        self.assertFalse(LapTime.objects.filter(pk=self.owner_lap.pk).exists())

        forbidden_post = self.client.post(reverse('laptimes:delete', args=[self.other_lap.pk]))
        self.assertEqual(forbidden_post.status_code, 404)
        self.assertTrue(LapTime.objects.filter(pk=self.other_lap.pk).exists())
