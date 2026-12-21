from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from laptimes.models import LapTime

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

    def test_seed_circuits_is_idempotent(self):
        call_command('seed_circuits')
        count_first = Circuit.objects.count()
        call_command('seed_circuits')
        self.assertEqual(Circuit.objects.count(), count_first)
        self.assertGreaterEqual(count_first, 5)
