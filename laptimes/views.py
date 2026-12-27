from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .forms import LapTimeForm
from .models import LapTime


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

    circuit_filter = request.GET.get('circuit', '').strip()
    category_filter = request.GET.get('category', '').strip()
    condition_filter = request.GET.get('condition', '').strip()
    sort = request.GET.get('sort', 'recent').strip()

    qs = all_user_laps
    selected_circuit_id = None
    if circuit_filter.isdigit():
        selected_circuit_id = int(circuit_filter)
        qs = qs.filter(circuit_id=selected_circuit_id)

    valid_categories = [c[0] for c in LapTime.Category.choices]
    if category_filter in valid_categories:
        qs = qs.filter(category=category_filter)
    else:
        category_filter = ''

    valid_conditions = [c[0] for c in LapTime.TrackCondition.choices]
    if condition_filter in valid_conditions:
        qs = qs.filter(track_condition=condition_filter)
    else:
        condition_filter = ''

    if sort == 'fastest':
        qs = qs.order_by('time_ms', '-session_date')
    elif sort == 'circuit':
        qs = qs.order_by('circuit__name', 'time_ms')
    else:
        sort = 'recent'
        qs = qs.order_by('-session_date', '-id')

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
            'categories': valid_categories,
            'conditions': LapTime.TrackCondition.choices,
            'selected_circuit_id': selected_circuit_id,
            'selected_category': category_filter,
            'selected_condition': condition_filter,
            'selected_sort': sort,
            'has_filters': bool(
                selected_circuit_id or category_filter or condition_filter or sort != 'recent'
            ),
        },
    )


@login_required
def lap_create(request):
    if request.method == 'POST':
        form = LapTimeForm(request.POST)
        if form.is_valid():
            lap = form.save(commit=False)
            lap.user = request.user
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

 
 