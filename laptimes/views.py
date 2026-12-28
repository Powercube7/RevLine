import csv

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Min, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from circuits.models import Comment
from circuits.weather import get_weather

from .analytics import (
    compute_avg_speed_kmh,
    compute_pace_stats,
    filter_and_sort_laps,
    format_ms,
    get_track_records_map,
)
from .forms import LapTimeForm
from .models import LapTime

User = get_user_model()


def _attach_weather_snapshot(lap) -> None:
    circuit = lap.circuit
    if getattr(circuit, 'latitude', None) is None or getattr(circuit, 'longitude', None) is None:
        return

    snapshot = get_weather(circuit)
    if not snapshot:
        return

    if hasattr(lap, 'weather_temp_c') and snapshot.get('temperature') is not None:
        lap.weather_temp_c = snapshot['temperature']
    if hasattr(lap, 'weather_wind_kmh') and snapshot.get('wind_speed') is not None:
        lap.weather_wind_kmh = snapshot['wind_speed']
    if hasattr(lap, 'weather_condition') and snapshot.get('condition') is not None:
        lap.weather_condition = snapshot['condition']
    if hasattr(lap, 'weather_label') and snapshot.get('label') is not None:
        lap.weather_label = snapshot['label']
    if hasattr(lap, 'weather_tooltip') and snapshot.get('tooltip') is not None:
        lap.weather_tooltip = snapshot['tooltip']


@login_required
def lap_list(request):
    all_user_laps = LapTime.objects.filter(user=request.user).select_related('circuit')

    pb_map = {}
    circuits_ridden = {}
    total_laps = 0
    dry_count = 0
    wet_count = 0

    for lap in all_user_laps:
        total_laps += 1
        circuits_ridden[lap.circuit_id] = lap.circuit
        if lap.track_condition == LapTime.TrackCondition.DRY:
            dry_count += 1
        else:
            wet_count += 1

        key = (lap.circuit_id, lap.category)
        if key not in pb_map or lap.time_ms < pb_map[key]:
            pb_map[key] = lap.time_ms

    qs, filters = filter_and_sort_laps(all_user_laps, request.GET)

    laps = list(qs)
    for lap in laps:
        best_ms = pb_map.get((lap.circuit_id, lap.category))
        lap.is_pb = best_ms is not None and lap.time_ms == best_ms
        if best_ms is not None and lap.time_ms > best_ms:
            lap.delta_pb = f'+{(lap.time_ms - best_ms) / 1000:.3f}s'
        else:
            lap.delta_pb = ''

    rider_circuits = sorted(circuits_ridden.values(), key=lambda c: c.name)

    return render(
        request,
        'laptimes/list.html',
        {
            'laps': laps,
            'total_laps': total_laps,
            'circuits_count': len(rider_circuits),
            'pb_count': len(pb_map),
            'dry_count': dry_count,
            'wet_count': wet_count,
            'rider_circuits': rider_circuits,
            'categories': filters['valid_categories'],
            'conditions': LapTime.TrackCondition.choices,
            'selected_circuit_id': filters['selected_circuit_id'],
            'selected_category': filters['selected_category'],
            'selected_condition': filters['selected_condition'],
            'selected_sort': filters['selected_sort'],
            'has_filters': filters['has_filters'],
        },
    )


@login_required
def lap_create(request):
    if request.method == 'POST':
        form = LapTimeForm(request.POST)
        if form.is_valid():
            lap = form.save(commit=False)
            lap.user = request.user
            _attach_weather_snapshot(lap)
            lap.save()
            messages.success(
                request,
                f'Lap {lap.formatted()} logged at {lap.circuit.name}.',
                fail_silently=True,
            )
            return redirect('laptimes:list')
    else:
        initial = {}
        circuit_pk = request.GET.get('circuit', '').strip()
        if circuit_pk.isdigit():
            initial['circuit'] = int(circuit_pk)
        form = LapTimeForm(initial=initial)

    return render(request, 'laptimes/form.html', {'form': form, 'is_edit': False})


@login_required
def lap_edit(request, pk: int):
    lap = get_object_or_404(LapTime, pk=pk, user=request.user)
    if request.method == 'POST':
        form = LapTimeForm(request.POST, instance=lap)
        if form.is_valid():
            updated = form.save()
            messages.success(
                request,
                f'Updated lap {updated.formatted()} at {updated.circuit.name}.',
                fail_silently=True,
            )
            return redirect('laptimes:list')
    else:
        form = LapTimeForm(instance=lap)

    return render(
        request,
        'laptimes/form.html',
        {'form': form, 'lap': lap, 'is_edit': True},
    )


@login_required
def lap_delete(request, pk: int):
    lap = get_object_or_404(LapTime, pk=pk, user=request.user)
    if request.method == 'POST':
        circuit_name = lap.circuit.name
        lap_time = lap.formatted()
        lap.delete()
        messages.success(
            request,
            f'Deleted lap {lap_time} from {circuit_name}.',
            fail_silently=True,
        )
        return redirect('laptimes:list')

    return render(request, 'laptimes/confirm_delete.html', {'lap': lap})


@login_required
def my_profile(request):
    return redirect('rider_profile', username=request.user.username)


def rider_profile(request, username: str):
    profile_user = get_object_or_404(User, username=username)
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
    pb_qs = list(
        laps.values('circuit_id', 'circuit__name', 'circuit__country', 'category')
        .annotate(best_ms=Min('time_ms'), lap_count=Count('id'))
        .order_by('circuit__name', 'category')
    )
    pb_map = {(row['circuit_id'], row['category']): row['best_ms'] for row in pb_qs}

    all_laps_list = list(laps)
    track_records = get_track_records_map(all_laps_list)
    pace_stats = compute_pace_stats(
        all_laps_list, category_labels, track_records=track_records
    )
    pace_by_key = {(p.circuit_id, p.category_code): p for p in pace_stats}

    personal_bests = []
    for row in pb_qs:
        pace = pace_by_key.get((row['circuit_id'], row['category']))
        personal_bests.append(
            {
                'circuit_id': row['circuit_id'],
                'circuit_name': row['circuit__name'],
                'circuit_country': row['circuit__country'],
                'category_code': row['category'],
                'category_label': category_labels.get(row['category'], row['category']),
                'best_formatted': format_ms(row['best_ms']),
                'lap_count': row['lap_count'],
                'avg_speed_kmh': pace.best_avg_speed_kmh if pace else None,
                'consistency_s': pace.consistency_s if pace else None,
                'improvement_s': pace.improvement_s if pace else None,
                'track_record_formatted': pace.track_record_formatted if pace else None,
                'delta_to_record_s': pace.delta_to_record_s if pace else None,
                'pct_of_record': pace.pct_of_record if pace else None,
                'within_107_pct': pace.within_107_pct if pace else None,
                'is_track_record': pace.is_track_record if pace else False,
            }
        )

    cat_qs = laps.values('category').annotate(count=Count('id')).order_by('-count')
    category_breakdown = [
        {
            'label': category_labels.get(row['category'], row['category']),
            'count': row['count'],
            'pct': round((row['count'] / total) * 100) if total else 0,
        }
        for row in cat_qs
    ]
    favorite_category = category_breakdown[0]['label'] if category_breakdown else '—'

    bikes = (
        laps.exclude(bike_model='')
        .values('bike_model', 'category')
        .annotate(lap_count=Count('id'))
        .order_by('-lap_count')
    )
    garage = [
        {
            'bike_model': b['bike_model'],
            'category_label': category_labels.get(b['category'], b['category']),
            'lap_count': b['lap_count'],
        }
        for b in bikes
    ]

    recent_laps = list(laps.order_by('-session_date', '-id')[:10])
    for lap in recent_laps:
        best_ms = pb_map.get((lap.circuit_id, lap.category))
        lap.is_pb = best_ms is not None and lap.time_ms == best_ms
        if best_ms is not None and lap.time_ms > best_ms:
            lap.delta_pb = f'+{(lap.time_ms - best_ms) / 1000:.3f}s'
        else:
            lap.delta_pb = ''

    comments_count = Comment.objects.filter(user=profile_user).count()

    return render(
        request,
        'laptimes/profile.html',
        {
            'profile_user': profile_user,
            'is_own_profile': request.user.is_authenticated and request.user == profile_user,
            'stats': stats,
            'dry_pct': dry_pct,
            'wet_pct': wet_pct,
            'favorite_category': favorite_category,
            'personal_bests': personal_bests,
            'pace_stats': pace_stats,
            'category_breakdown': category_breakdown,
            'garage': garage,
            'recent_laps': recent_laps,
            'comments_count': comments_count,
        },
    )


@login_required
def lap_export_csv(request):
    all_user_laps = LapTime.objects.filter(user=request.user).select_related('circuit')
    qs, _ = filter_and_sort_laps(all_user_laps, request.GET)

    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="revline_laps_{request.user.username}.csv"'
    response.write('\ufeff')

    writer = csv.writer(response)
    writer.writerow([
        'Circuit',
        'Country',
        'Category',
        'Lap Time',
        'Time (ms)',
        'Avg Speed (km/h)',
        'Session Date',
        'Track Condition',
        'Bike',
        'Notes',
    ])

    category_labels = dict(LapTime.Category.choices)
    condition_labels = dict(LapTime.TrackCondition.choices)

    for lap in qs:
        avg_speed = compute_avg_speed_kmh(lap.circuit.length_km, lap.time_ms)
        writer.writerow([
            lap.circuit.name,
            lap.circuit.country,
            category_labels.get(lap.category, lap.category),
            lap.formatted(),
            lap.time_ms,
            avg_speed if avg_speed is not None else '',
            lap.session_date.isoformat() if lap.session_date else '',
            condition_labels.get(lap.track_condition, lap.track_condition),
            lap.bike_model,
            getattr(lap, 'notes', ''),
        ])

    return response
     

 