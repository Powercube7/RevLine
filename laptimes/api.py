from collections import defaultdict
from dataclasses import asdict

from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from circuits.models import Circuit, Comment
from circuits.weather import get_weather

from .analytics import compute_avg_speed_kmh, compute_pace_stats, get_track_records_map
from .models import LapTime

User = get_user_model()


@require_GET
def circuit_leaderboard(request, pk: int):
    circuit = Circuit.objects.filter(pk=pk).first()
    if circuit is None:
        return JsonResponse({'error': 'Circuit not found'}, status=404)

    category_labels = dict(LapTime.Category.choices)
    condition_labels = dict(LapTime.TrackCondition.choices)
    valid_categories = set(category_labels.keys())

    category_filter = request.GET.get('category', '').strip()
    if category_filter and category_filter not in valid_categories:
        return JsonResponse(
            {
                'error': 'Invalid category',
                'valid_categories': list(category_labels.keys()),
            },
            status=400,
        )

    limit_raw = request.GET.get('limit', '10').strip()
    limit = int(limit_raw) if limit_raw.isdigit() else 10
    limit = max(1, min(limit, 50))

    laps_qs = (
        LapTime.objects.filter(circuit=circuit)
        .select_related('user')
        .order_by('time_ms', 'session_date', 'id')
    )
    if category_filter:
        laps_qs = laps_qs.filter(category=category_filter)

    best_per_rider = defaultdict(list)
    seen = set()
    for lap in laps_qs:
        key = (lap.category, lap.user_id)
        if key in seen:
            continue
        seen.add(key)
        if len(best_per_rider[lap.category]) < limit:
            best_per_rider[lap.category].append(lap)

    leaderboards = {}
    for cat_code, cat_laps in best_per_rider.items():
        record_ms = cat_laps[0].time_ms
        leaderboards[cat_code] = {
            'category_label': category_labels.get(cat_code, cat_code),
            'entries': [
                {
                    'rank': idx,
                    'rider': lap.user.username,
                    'lap_time': lap.formatted(),
                    'time_ms': lap.time_ms,
                    'delta_to_record_s': round((lap.time_ms - record_ms) / 1000, 3),
                    'avg_speed_kmh': compute_avg_speed_kmh(circuit.length_km, lap.time_ms),
                    'bike_model': lap.bike_model,
                    'track_condition': condition_labels.get(
                        lap.track_condition, lap.track_condition
                    ),
                    'session_date': lap.session_date.isoformat() if lap.session_date else None,
                }
                for idx, lap in enumerate(cat_laps, start=1)
            ],
        }

    weather = None
    if getattr(circuit, 'latitude', None) is not None and getattr(circuit, 'longitude', None) is not None:
        weather = get_weather(circuit)

    return JsonResponse(
        {
            'circuit': {
                'id': circuit.pk,
                'name': circuit.name,
                'country': circuit.country,
                'length_km': float(circuit.length_km) if circuit.length_km is not None else None,
            },
            'weather': weather,
            'total_laps': laps_qs.count(),
            'leaderboards': leaderboards,
        },
        json_dumps_params={'ensure_ascii': False},
    )


@require_GET
def rider_stats(request, username: str):
    profile_user = User.objects.filter(username=username).first()
    if profile_user is None:
        return JsonResponse({'error': 'Rider not found'}, status=404)

    laps = LapTime.objects.filter(user=profile_user).select_related('circuit')
    stats = laps.aggregate(
        total_laps=Count('id'),
        circuits_count=Count('circuit', distinct=True),
        track_days=Count('session_date', distinct=True),
        dry_laps=Count('id', filter=Q(track_condition=LapTime.TrackCondition.DRY)),
        wet_laps=Count('id', filter=Q(track_condition=LapTime.TrackCondition.WET)),
    )
    total = stats['total_laps'] or 0
    dry_pct = round((stats['dry_laps'] / total) * 100) if total else 0
    wet_pct = 100 - dry_pct if total else 0

    category_labels = dict(LapTime.Category.choices)
    all_laps_list = list(laps)
    track_records = get_track_records_map(all_laps_list)
    pace_stats = compute_pace_stats(
        all_laps_list, category_labels, track_records=track_records
    )

    bikes = (
        laps.exclude(bike_model='')
        .values('bike_model', 'category')
        .annotate(lap_count=Count('id'))
        .order_by('-lap_count')
    )
    garage = [
        {
            'bike_model': b['bike_model'],
            'category_code': b['category'],
            'category_label': category_labels.get(b['category'], b['category']),
            'lap_count': b['lap_count'],
        }
        for b in bikes
    ]

    return JsonResponse(
        {
            'rider': profile_user.username,
            'summary': {
                'total_laps': total,
                'circuits_count': stats['circuits_count'] or 0,
                'track_days': stats['track_days'] or 0,
                'dry_laps': stats['dry_laps'] or 0,
                'wet_laps': stats['wet_laps'] or 0,
                'dry_pct': dry_pct,
                'wet_pct': wet_pct,
                'comments_count': Comment.objects.filter(user=profile_user).count(),
            },
            'garage': garage,
            'pace_by_circuit': [asdict(item) for item in pace_stats],
        },
        json_dumps_params={'ensure_ascii': False},
    )

