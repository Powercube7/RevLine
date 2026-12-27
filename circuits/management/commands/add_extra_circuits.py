from decimal import Decimal
from django.core.management.base import BaseCommand
from circuits.models import Circuit

EXTRA_CIRCUITS = [
    {
        'name': 'MotorLand Aragon',
        'country': 'Spain',
        'length_km': Decimal('5.077'),
        'latitude': 41.0783,
        'longitude': -0.2075,
    },
    {
        'name': 'Autodromo Enzo e Dino Ferrari (Imola)',
        'country': 'Italy',
        'length_km': Decimal('4.936'),
        'latitude': 44.3439,
        'longitude': 11.7167,
    },
    {
        'name': 'Autodromo Vallelunga Piero Taruffi',
        'country': 'Italy',
        'length_km': Decimal('4.085'),
        'latitude': 42.1583,
        'longitude': 12.3694,
    },
    {
        'name': 'Cremona Circuit',
        'country': 'Italy',
        'length_km': Decimal('3.768'),
        'latitude': 45.0861,
        'longitude': 10.3125,
    },
    {
        'name': 'Autodromo Riccardo Paletti (Varano)',
        'country': 'Italy',
        'length_km': Decimal('2.350'),
        'latitude': 44.6822,
        'longitude': 10.0247,
    },
    {
        'name': 'TT Circuit Assen',
        'country': 'Netherlands',
        'length_km': Decimal('4.542'),
        'latitude': 52.9614,
        'longitude': 6.5233,
    },
    {
        'name': 'Circuit de Barcelona-Catalunya',
        'country': 'Spain',
        'length_km': Decimal('4.657'),
        'latitude': 41.5700,
        'longitude': 2.2611,
    },
    {
        'name': 'Sachsenring',
        'country': 'Germany',
        'length_km': Decimal('3.671'),
        'latitude': 50.7908,
        'longitude': 12.6889,
    },
    {
        'name': 'Hungaroring',
        'country': 'Hungary',
        'length_km': Decimal('4.381'),
        'latitude': 47.5789,
        'longitude': 19.2486,
    },
    {
        'name': 'Slovakia Ring',
        'country': 'Slovakia',
        'length_km': Decimal('5.922'),
        'latitude': 48.0539,
        'longitude': 17.5714,
    },
]

FIM_LENGTH_FIXES = {
    'Algarve International Circuit': Decimal('4.592'),
    'Lusail International Circuit': Decimal('5.380'),
    'Circuit de Spa-Francorchamps': Decimal('6.985'),
    'Autodromo Nazionale Monza': Decimal('5.777'),
}


class Command(BaseCommand):
    def handle(self, *args, **options):
        created_count = 0
        for item in EXTRA_CIRCUITS:
            _, created = Circuit.objects.update_or_create(
                name=item['name'],
                defaults={
                    'country': item['country'],
                    'length_km': item['length_km'],
                    'latitude': item['latitude'],
                    'longitude': item['longitude'],
                },
            )
            if created:
                created_count += 1

        updated_count = 0
        for name, km in FIM_LENGTH_FIXES.items():
            updated_count += Circuit.objects.filter(name=name).update(length_km=km)

        self.stdout.write(
            f'Done: {created_count} added, {updated_count} updated ({Circuit.objects.count()} total)'
        )

 