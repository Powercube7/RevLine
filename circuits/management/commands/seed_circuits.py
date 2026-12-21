from decimal import Decimal

from django.core.management.base import BaseCommand

from circuits.models import Circuit

SEED_CIRCUITS = [
    {
        'name': 'MotorPark Romania',
        'country': 'Romania',
        'length_km': Decimal('4.129'),
        'latitude': 44.779422,
        'longitude': 26.471723,
    },
    {
        'name': 'Transilvania Motor Ring',
        'country': 'Romania',
        'length_km': Decimal('3.708'),
        'latitude': 46.43528,
        'longitude': 24.42694,
    },
    {
        'name': 'Autodromo Internazionale del Mugello',
        'country': 'Italy',
        'length_km': Decimal('5.245'),
        'latitude': 43.9975,
        'longitude': 11.37194,
    },
    {
        'name': 'Brno Circuit',
        'country': 'Czech Republic',
        'length_km': Decimal('5.403'),
        'latitude': 49.20472,
        'longitude': 16.45056,
    },
    {
        'name': 'Red Bull Ring',
        'country': 'Austria',
        'length_km': Decimal('4.348'),
        'latitude': 47.21972,
        'longitude': 14.76472,
    },
]


class Command(BaseCommand):
    help = 'Seed initial motorcycle circuits with verified coordinates.'

    def handle(self, *args, **options):
        created_count = 0
        updated_count = 0
        for data in SEED_CIRCUITS:
            _, created = Circuit.objects.update_or_create(
                name=data['name'],
                defaults={
                    'country': data['country'],
                    'length_km': data['length_km'],
                    'latitude': data['latitude'],
                    'longitude': data['longitude'],
                },
            )
            if created:
                created_count += 1
            else:
                updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Seeded circuits: {created_count} created, {updated_count} updated.'
            )
        )
