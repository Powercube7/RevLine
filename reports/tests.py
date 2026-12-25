from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from circuits.models import Circuit
from laptimes.models import LapTime

from .pdf import _compute_category_metrics, build_pilot_report

User = get_user_model()


class PdfReportTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(
            username='alice',
            email='alice@example.com',
            password='Password!123',
        )
        self.bob = User.objects.create_user(
            username='bob',
            password='Password!123',
        )
        self.circuit1 = Circuit.objects.create(
            name='MotorPark Romania',
            country='Romania',
            length_km=Decimal('4.129'),
            latitude=44.779422,
            longitude=26.471723,
        )
        self.circuit2 = Circuit.objects.create(
            name='Autodromo Internazionale del Mugello',
            country='Italy',
            length_km=Decimal('5.245'),
            latitude=43.9975,
            longitude=11.37194,
        )

    def _create_sample_laps(self):
        l1 = LapTime.objects.create(
            user=self.alice,
            circuit=self.circuit1,
            category=LapTime.Category.SUPERBIKE,
            time_ms=102500,
            session_date=date(2026, 5, 10),
            track_condition=LapTime.TrackCondition.WET,
            bike_model='BMW S1000RR',
            notes='Wet patch at T3 <low grip & caution> "rear slide"',
        )
        l2 = LapTime.objects.create(
            user=self.alice,
            circuit=self.circuit1,
            category=LapTime.Category.SUPERBIKE,
            time_ms=99100,
            session_date=date(2026, 6, 1),
            track_condition=LapTime.TrackCondition.DRY,
            bike_model='BMW S1000RR',
            notes='Rear tire pressure 1.6 bar hot. Much better corner exit.',
        )
        l3 = LapTime.objects.create(
            user=self.alice,
            circuit=self.circuit1,
            category=LapTime.Category.SUPERBIKE,
            time_ms=98450,
            session_date=date(2026, 6, 1),
            track_condition=LapTime.TrackCondition.DRY,
            bike_model='BMW S1000RR',
        )
        l4 = LapTime.objects.create(
            user=self.alice,
            circuit=self.circuit2,
            category=LapTime.Category.SUPERSPORT,
            time_ms=118000,
            session_date=date(2026, 7, 15),
            track_condition=LapTime.TrackCondition.DRY,
            bike_model='Yamaha R6',
        )
        LapTime.objects.create(
            user=self.bob,
            circuit=self.circuit1,
            category=LapTime.Category.SUPERBIKE,
            time_ms=97800,
            session_date=date(2026, 6, 2),
            track_condition=LapTime.TrackCondition.DRY,
        )
        return [l1, l2, l3, l4]

    def test_report_requires_login(self):
        url = reverse('report_pdf')
        response = self.client.get(url)
        self.assertRedirects(response, f"{reverse('login')}?next={url}")

    def test_report_empty_user_returns_valid_pdf(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse('report_pdf'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('attachment; filename="revline-report-alice.pdf"', response['Content-Disposition'])
        self.assertTrue(response.content.startswith(b'%PDF-'))

    def test_report_with_analysis_and_charts_returns_valid_pdf(self):
        self._create_sample_laps()
        pdf_bytes = build_pilot_report(self.alice)
        self.assertTrue(pdf_bytes.startswith(b'%PDF-'))
        self.assertGreater(len(pdf_bytes), 2000)

    def test_report_handles_identical_lap_times(self):
        LapTime.objects.create(
            user=self.alice,
            circuit=self.circuit1,
            category=LapTime.Category.SUPERSPORT,
            time_ms=100000,
            session_date=date(2026, 6, 1),
        )
        LapTime.objects.create(
            user=self.alice,
            circuit=self.circuit1,
            category=LapTime.Category.SUPERSPORT,
            time_ms=100000,
            session_date=date(2026, 6, 1),
        )
        pdf_bytes = build_pilot_report(self.alice)
        self.assertTrue(pdf_bytes.startswith(b'%PDF-'))

    def test_report_single_circuit_filter_and_bad_param(self):
        self._create_sample_laps()
        self.client.force_login(self.alice)

        ok = self.client.get(f"{reverse('report_pdf')}?circuit={self.circuit1.pk}")
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok['Content-Type'], 'application/pdf')
        self.assertIn('motorpark-romania.pdf', ok['Content-Disposition'])
        self.assertTrue(ok.content.startswith(b'%PDF-'))

        missing = self.client.get(f"{reverse('report_pdf')}?circuit=99999")
        self.assertEqual(missing.status_code, 404)

        bad = self.client.get(f"{reverse('report_pdf')}?circuit=abc")
        self.assertEqual(bad.status_code, 400)

    def test_compute_category_metrics(self):
        laps = self._create_sample_laps()[:3]
        metrics = _compute_category_metrics(laps, self.circuit1)
        self.assertEqual(metrics['count'], 3)
        self.assertEqual(metrics['pb_lap'].time_ms, 98450)
        self.assertEqual(metrics['avg_ms'], 100017)
        self.assertEqual(metrics['median_ms'], 99100)
        self.assertEqual(metrics['avg_vs_pb_ms'], 1567)
        self.assertGreater(metrics['std_dev_ms'], 0)
        self.assertAlmostEqual(metrics['pb_speed_kmh'], 4.129 / (98450 / 3_600_000), places=2)
        self.assertEqual(metrics['dry_count'], 2)
        self.assertEqual(metrics['wet_count'], 1)
        self.assertEqual(len(metrics['day_summaries']), 2)
        self.assertIsNone(metrics['day_summaries'][0]['delta_prev_avg_ms'])
        self.assertEqual(metrics['day_summaries'][1]['delta_prev_avg_ms'], 98775 - 102500)
