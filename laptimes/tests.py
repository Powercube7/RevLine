from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from circuits.models import Circuit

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
