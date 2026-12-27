import random
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from circuits.models import Circuit, Comment
from laptimes.models import LapTime

User = get_user_model()

DEMO_PASSWORD = 'revline123'

DEMO_CIRCUITS = [
    {
        'name': 'MotorPark Romania',
        'country': 'Romania',
        'length_km': Decimal('4.129'),
        'latitude': 44.779422,
        'longitude': 26.471723,
        'sbk_base_ms': 103_000,
    },
    {
        'name': 'Transilvania Motor Ring',
        'country': 'Romania',
        'length_km': Decimal('3.708'),
        'latitude': 46.43528,
        'longitude': 24.42694,
        'sbk_base_ms': 96_000,
    },
    {
        'name': 'Autodromo Internazionale del Mugello',
        'country': 'Italy',
        'length_km': Decimal('5.245'),
        'latitude': 43.9975,
        'longitude': 11.37194,
        'sbk_base_ms': 114_000,
    },
    {
        'name': 'Brno Circuit',
        'country': 'Czech Republic',
        'length_km': Decimal('5.403'),
        'latitude': 49.20472,
        'longitude': 16.45056,
        'sbk_base_ms': 122_000,
    },
    {
        'name': 'Red Bull Ring',
        'country': 'Austria',
        'length_km': Decimal('4.348'),
        'latitude': 47.21972,
        'longitude': 14.76472,
        'sbk_base_ms': 93_000,
    },
    {
        'name': 'Autodromo Nazionale Monza',
        'country': 'Italy',
        'length_km': Decimal('5.793'),
        'latitude': 45.6183,
        'longitude': 9.2817,
        'sbk_base_ms': 107_000,
    },
    {
        'name': 'Autodromo do Estoril',
        'country': 'Portugal',
        'length_km': Decimal('4.182'),
        'latitude': 38.7508,
        'longitude': -9.3942,
        'sbk_base_ms': 101_000,
    },
    {
        'name': 'Lusail International Circuit',
        'country': 'Qatar',
        'length_km': Decimal('5.419'),
        'latitude': 25.49,
        'longitude': 51.4542,
        'sbk_base_ms': 118_000,
    },
    {
        'name': 'Circuit de Spa-Francorchamps',
        'country': 'Belgium',
        'length_km': Decimal('7.004'),
        'latitude': 50.43722,
        'longitude': 5.97139,
        'sbk_base_ms': 144_000,
    },
    {
        'name': 'Algarve International Circuit',
        'country': 'Portugal',
        'length_km': Decimal('4.653'),
        'latitude': 37.23194,
        'longitude': -8.63194,
        'sbk_base_ms': 106_000,
    },
    {
        'name': 'Circuito de Jerez - Angel Nieto',
        'country': 'Spain',
        'length_km': Decimal('4.423'),
        'latitude': 36.70833,
        'longitude': -6.03417,
        'sbk_base_ms': 104_000,
    },
    {
        'name': 'Misano World Circuit Marco Simoncelli',
        'country': 'Italy',
        'length_km': Decimal('4.226'),
        'latitude': 43.96139,
        'longitude': 12.68333,
        'sbk_base_ms': 99_000,
    },
    {
        'name': 'TT Circuit Assen',
        'country': 'Netherlands',
        'length_km': Decimal('4.542'),
        'latitude': 52.96167,
        'longitude': 6.52333,
        'sbk_base_ms': 95_000,
    },
    {
        'name': 'Circuit de Barcelona-Catalunya',
        'country': 'Spain',
        'length_km': Decimal('4.657'),
        'latitude': 41.57,
        'longitude': 2.26111,
        'sbk_base_ms': 102_000,
    },
    {
        'name': 'Cremona Circuit',
        'country': 'Italy',
        'length_km': Decimal('3.768'),
        'latitude': 45.08444,
        'longitude': 10.30889,
        'sbk_base_ms': 89_000,
    },
    {
        'name': 'Hungaroring',
        'country': 'Hungary',
        'length_km': Decimal('4.381'),
        'latitude': 47.57889,
        'longitude': 19.24861,
        'sbk_base_ms': 105_000,
    },
    {
        'name': 'Autodromo Enzo e Dino Ferrari (Imola)',
        'country': 'Italy',
        'length_km': Decimal('4.936'),
        'latitude': 44.34389,
        'longitude': 11.71667,
        'sbk_base_ms': 108_000,
    },
    {
        'name': 'MotorLand Aragon',
        'country': 'Spain',
        'length_km': Decimal('5.077'),
        'latitude': 41.07833,
        'longitude': -0.2075,
        'sbk_base_ms': 109_000,
    },
    {
        'name': 'Sachsenring',
        'country': 'Germany',
        'length_km': Decimal('3.671'),
        'latitude': 50.79056,
        'longitude': 12.68944,
        'sbk_base_ms': 82_000,
    },
    {
        'name': 'Slovakia Ring',
        'country': 'Slovakia',
        'length_km': Decimal('5.922'),
        'latitude': 48.05333,
        'longitude': 17.57056,
        'sbk_base_ms': 124_000,
    },
    {
        'name': 'Autodromo Vallelunga Piero Taruffi',
        'country': 'Italy',
        'length_km': Decimal('4.085'),
        'latitude': 42.15972,
        'longitude': 12.36889,
        'sbk_base_ms': 97_000,
    },
    {
        'name': 'Autodromo Riccardo Paletti (Varano)',
        'country': 'Italy',
        'length_km': Decimal('2.350'),
        'latitude': 44.6775,
        'longitude': 10.01556,
        'sbk_base_ms': 68_000,
    },
]

# (username, email, skill_offset_ms, preferred_category)
DEMO_RIDERS = [
    ('cosmin', 'cosmin@revline.local', 400, LapTime.Category.SUPERBIKE),
    ('andrei', 'andrei@revline.local', 1_100, LapTime.Category.SUPERSPORT),
    ('marco_rossi', 'marco@revline.local', 0, LapTime.Category.SUPERBIKE),
    ('elena_pop', 'elena@revline.local', 1_800, LapTime.Category.SUPERSPORT_300),
    ('lukas_weber', 'lukas@revline.local', 750, LapTime.Category.SUPERBIKE),
    ('sofia_mendes', 'sofia@revline.local', 1_450, LapTime.Category.SUPERSPORT),
    ('tomas_novak', 'tomas@revline.local', 2_300, LapTime.Category.SUPERBIKE),
    ('alex_ionescu', 'alex@revline.local', 2_900, LapTime.Category.SUPERSPORT_300),
    ('kenji_sato', 'kenji@revline.local', 350, LapTime.Category.SUPERBIKE),
    ('maria_gomez', 'maria@revline.local', 1_250, LapTime.Category.SUPERSPORT),
    ('dani_keller', 'dani@revline.local', 3_400, LapTime.Category.SUPERSPORT),
    ('radu_stan', 'radu@revline.local', 2_100, LapTime.Category.SUPERSPORT_300),
]

CATEGORY_OFFSETS_MS = {
    LapTime.Category.SUPERBIKE: 0,
    LapTime.Category.SUPERSPORT: 5_400,
    LapTime.Category.SUPERSPORT_300: 19_500,
}

BIKES_BY_CATEGORY = {
    LapTime.Category.SUPERBIKE: [
        'BMW S1000RR',
        'Ducati Panigale V4 S',
        'Yamaha YZF-R1',
        'Aprilia RSV4 Factory',
        'Honda CBR1000RR-R SP',
        'Kawasaki ZX-10R',
    ],
    LapTime.Category.SUPERSPORT: [
        'Yamaha YZF-R6',
        'Ducati Panigale V2',
        'Kawasaki ZX-6R',
        'Triumph Daytona 675R',
        'Honda CBR600RR',
        'Suzuki GSX-R600',
    ],
    LapTime.Category.SUPERSPORT_300: [
        'Kawasaki Ninja 400',
        'Yamaha YZF-R3',
        'KTM RC 390',
        'Honda CBR500R',
    ],
}

DRY_NOTES = [
    'Rear tire 1.6 bar hot, strong drive off final corner.',
    'Front felt slightly vague on trail braking; +2 clicks compression helped.',
    'Late apex into the hairpin unlocked cleaner exit speed.',
    'Fresh slicks; consistent grip throughout the whole 20-minute stint.',
    'Dropped 1 tooth on the front sprocket for better mid-range punch.',
    'Track temperature climbed after noon, slight rear slide on throttle.',
    'Braked 10m later at the end of the main straight, felt stable.',
    'Good rhythm, still leaving time on the fast chicane entry.',
    'Raised rear preload half a turn; bike holds line much better.',
    'Clean session with zero traffic, matched sector times consistently.',
    'Front tire pressure 2.3 bar hot, rock-solid feedback.',
    'Missed the apex twice in turn 3, cost roughly half a second.',
    '',
    '',
]

WET_NOTES = [
    'Standing water in turn 3, feathered throttle on exit.',
    'Rain tires 2.1 bar front / 1.9 bar rear, decent confidence.',
    'Drying line appeared late in session, avoided painted curbs.',
    'Very low grip off-line, stayed tight and focused on smooth inputs.',
    'Light drizzle mid-stint; backed off braking markers by 20m.',
    'Rear TC set to max, still spun slightly over bumps.',
    '',
]

COMMENT_TEMPLATES = [
    'Grip was solid all morning; asphalt warmed up nicely by 11:00.',
    'Watch for a slight bump on the braking zone before the hairpin.',
    'Recommended hot rear pressure around 1.6 bar on Pirelli SC1 slicks.',
    'Slight dust near the outer curb in sector 2 after the car session.',
    'Damp patch lingered under the shaded trees in the first two sessions.',
    'Fresh rubber laid down this weekend — best drive out of the last corner.',
    'Curbs are pretty aggressive when wet, definitely stay off the paint.',
    'Headwind on the back straight cost a few km/h at the top of 5th.',
    'Surface wear is noticeable on the left shoulder; bring a spare rear if doing 2 days.',
    'Pit lane exit is narrow during peak groups — check your blind spot.',
    'Afternoon track temp hit 48C, rear started greasing up after 7 fast laps.',
    'Super smooth tarmac and clear braking boards, great track for dialing suspension.',
    'Small oil-dry patch offline past turn 4, clean on the racing line.',
    'Morning dew cleared by 09:45; grip ramped up steadily from session 2 onward.',
]


class Command(BaseCommand):
    help = 'Seed rich deterministic demo data (circuits, riders, lap times, comments) for showcase.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Delete existing demo users, laps, and comments before re-seeding.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        rng = random.Random(42)
        demo_usernames = [row[0] for row in DEMO_RIDERS]

        if options['reset']:
            LapTime.objects.filter(user__username__in=demo_usernames).delete()
            Comment.objects.filter(user__username__in=demo_usernames).delete()
            User.objects.filter(username__in=demo_usernames).delete()
            self.stdout.write(self.style.WARNING('Cleared existing demo data.'))

        # 1. Seed circuits (always idempotent via update_or_create)
        circuits: list[tuple[Circuit, int]] = []
        created_circuits = 0
        for data in DEMO_CIRCUITS:
            circuit, created = Circuit.objects.update_or_create(
                name=data['name'],
                defaults={
                    'country': data['country'],
                    'length_km': data['length_km'],
                    'latitude': data['latitude'],
                    'longitude': data['longitude'],
                },
            )
            if created:
                created_circuits += 1
            circuits.append((circuit, data['sbk_base_ms']))

        # 2. Seed demo riders
        riders: list[tuple[object, int, str]] = []
        created_riders = 0
        for username, email, skill_offset_ms, preferred_cat in DEMO_RIDERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={'email': email},
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save(update_fields=['password'])
                created_riders += 1
            riders.append((user, skill_offset_ms, preferred_cat))

        # Check if demo laps/comments already exist for idempotency
        existing_demo_laps = LapTime.objects.filter(user__username__in=demo_usernames).count()
        existing_demo_comments = Comment.objects.filter(user__username__in=demo_usernames).count()

        created_laps = 0
        if existing_demo_laps == 0:
            laps_to_create: list[LapTime] = []
            categories = list(CATEGORY_OFFSETS_MS.keys())
            today = date(2026, 12, 10)

            # Give showcase riders (cosmin, andrei) rich multi-circuit, multi-day histories
            for user, skill_offset_ms, preferred_cat in riders:
                is_showcase = user.username in ('cosmin', 'andrei')
                if is_showcase:
                    rider_circuits = circuits[:6] if user.username == 'cosmin' else circuits[1:7]
                else:
                    rider_circuits = rng.sample(circuits, k=4)

                for c_idx, (circuit, sbk_base_ms) in enumerate(rider_circuits):
                    # Choose 1-2 categories per circuit (always include preferred for showcase riders)
                    if is_showcase and c_idx < 2:
                        other_cats = [c for c in categories if c != preferred_cat]
                        chosen_cats = [preferred_cat, rng.choice(other_cats)]
                    elif is_showcase:
                        chosen_cats = [preferred_cat]
                    else:
                        chosen_cats = [rng.choice(categories)]

                    for category in chosen_cats:
                        bike = rng.choice(BIKES_BY_CATEGORY[category])
                        base_ms = sbk_base_ms + CATEGORY_OFFSETS_MS[category] + skill_offset_ms
                        num_days = rng.randint(3, 5) if is_showcase else rng.randint(1, 2)
                        start_days_ago = rng.randint(90, 210)
                        day_offsets = sorted(
                            [start_days_ago - i * rng.randint(14, 28) for i in range(num_days)],
                            reverse=True,
                        )

                        for d_idx, days_ago in enumerate(day_offsets):
                            session_date = today - timedelta(days=max(days_ago, 2))
                            laps_in_day = rng.randint(2, 3) if is_showcase else rng.randint(1, 2)
                            is_wet_day = rng.random() < 0.22
                            # Gradual realistic improvement across track days (~0.55s per day)
                            progression_ms = -d_idx * rng.randint(350, 750)

                            for l_idx in range(laps_in_day):
                                is_wet = is_wet_day and (l_idx == 0 or rng.random() < 0.7)
                                wet_penalty = rng.randint(7_000, 10_500) if is_wet else 0
                                noise_ms = rng.randint(-650, 1_450)
                                lap_ms = max(base_ms + progression_ms + wet_penalty + noise_ms, 55_000)
                                notes_pool = WET_NOTES if is_wet else DRY_NOTES
                                laps_to_create.append(
                                    LapTime(
                                        user=user,
                                        circuit=circuit,
                                        category=category,
                                        time_ms=lap_ms,
                                        session_date=session_date,
                                        track_condition=(
                                            LapTime.TrackCondition.WET
                                            if is_wet
                                            else LapTime.TrackCondition.DRY
                                        ),
                                        bike_model=bike,
                                        notes=rng.choice(notes_pool),
                                    )
                                )

            # Ensure every circuit has representation across all 3 categories
            existing_pairs = {(lap.circuit_id, lap.category) for lap in laps_to_create}
            for circuit, sbk_base_ms in circuits:
                for category in categories:
                    if (circuit.pk, category) in existing_pairs:
                        continue
                    filler_user, filler_skill, _ = rng.choice(riders)
                    bike = rng.choice(BIKES_BY_CATEGORY[category])
                    lap_ms = (
                        sbk_base_ms
                        + CATEGORY_OFFSETS_MS[category]
                        + filler_skill
                        + rng.randint(-300, 900)
                    )
                    laps_to_create.append(
                        LapTime(
                            user=filler_user,
                            circuit=circuit,
                            category=category,
                            time_ms=lap_ms,
                            session_date=today - timedelta(days=rng.randint(5, 60)),
                            track_condition=LapTime.TrackCondition.DRY,
                            bike_model=bike,
                            notes=rng.choice(DRY_NOTES[:-2]),
                        )
                    )

            LapTime.objects.bulk_create(laps_to_create)
            created_laps = len(laps_to_create)

        # 3. Seed realistic track condition comments with staggered timestamps
        created_comments = 0
        if existing_demo_comments == 0:
            now_utc = datetime(2026, 12, 15, 16, 0, tzinfo=timezone.utc)
            comments_to_update: list[Comment] = []
            for circuit, _ in circuits:
                num_comments = rng.randint(4, 6)
                authors = rng.sample(riders, k=num_comments)
                bodies = rng.sample(COMMENT_TEMPLATES, k=num_comments)
                for author_tuple, body in zip(authors, bodies):
                    comment = Comment.objects.create(
                        user=author_tuple[0],
                        circuit=circuit,
                        body=body,
                    )
                    comment.created_at = now_utc - timedelta(
                        days=rng.randint(1, 140),
                        hours=rng.randint(0, 23),
                        minutes=rng.randint(0, 59),
                    )
                    comments_to_update.append(comment)
            Comment.objects.bulk_update(comments_to_update, ['created_at'])
            created_comments = len(comments_to_update)

        self.stdout.write(
            self.style.SUCCESS(
                f'Demo seed complete: {created_circuits} circuits created ({len(circuits)} total), '
                f'{created_riders} riders created, {created_laps} laps created, '
                f'{created_comments} comments created.'
            )
        )
        if created_riders:
            self.stdout.write(
                f'Demo riders share password "{DEMO_PASSWORD}" (e.g. cosmin / {DEMO_PASSWORD}).'
            )

        
 
