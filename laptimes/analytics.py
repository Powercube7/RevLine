from collections import defaultdict
from dataclasses import dataclass
from statistics import fmean, pstdev

from django.db.models import Min

from .models import LapTime

QUALIFYING_RULE_RATIO = 1.07


@dataclass(frozen=True)
class CircuitPaceStats:
    circuit_id: int
    circuit_name: str
    circuit_country: str
    category_code: str
    category_label: str
    best_ms: int
    best_formatted: str
    best_avg_speed_kmh: float | None
    lap_count: int
    consistency_s: float | None
    avg_delta_s: float | None
    improvement_s: float | None
    track_record_ms: int | None = None
    track_record_formatted: str | None = None
    delta_to_record_s: float | None = None
    pct_of_record: float | None = None
    within_107_pct: bool | None = None
    is_track_record: bool = False


def format_ms(ms: int | None) -> str:
    if ms is None:
        return '--:--.---'
    minutes, rem = divmod(ms, 60_000)
    seconds, millis = divmod(rem, 1_000)
    return f'{minutes}:{seconds:02d}.{millis:03d}'


def compute_avg_speed_kmh(length_km, time_ms: int | None) -> float | None:
    if not length_km or not time_ms or time_ms <= 0:
        return None
    speed = (float(length_km) * 3_600_000) / time_ms
    return round(speed, 1)


def get_track_records_map(laps) -> dict[tuple[int, str], int]:
    circuit_ids = {lap.circuit_id for lap in laps}
    if not circuit_ids:
        return {}
    rows = (
        LapTime.objects.filter(circuit_id__in=circuit_ids)
        .values('circuit_id', 'category')
        .annotate(record_ms=Min('time_ms'))
    )
    return {(row['circuit_id'], row['category']): row['record_ms'] for row in rows}


def filter_and_sort_laps(queryset, params):
    circuit_filter = params.get('circuit', '').strip()
    category_filter = params.get('category', '').strip()
    condition_filter = params.get('condition', '').strip()
    sort = params.get('sort', 'recent').strip()

    qs = queryset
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

    return qs, {
        'selected_circuit_id': selected_circuit_id,
        'selected_category': category_filter,
        'selected_condition': condition_filter,
        'selected_sort': sort,
        'valid_categories': valid_categories,
        'has_filters': bool(
            selected_circuit_id or category_filter or condition_filter or sort != 'recent'
        ),
    }


def compute_pace_stats(
    laps,
    category_labels: dict[str, str],
    track_records: dict[tuple[int, str], int] | None = None,
) -> list[CircuitPaceStats]:
    grouped = defaultdict(list)
    for lap in laps:
        grouped[(lap.circuit_id, lap.category)].append(lap)

    results = []
    for (circuit_id, category), group_laps in grouped.items():
        circuit = group_laps[0].circuit
        times = [lap.time_ms for lap in group_laps]
        best_ms = min(times)
        best_avg_speed = compute_avg_speed_kmh(circuit.length_km, best_ms)

        if len(times) >= 2:
            consistency_s = round(pstdev(times) / 1000, 3)
            avg_delta_s = round((fmean(times) - best_ms) / 1000, 3)
        else:
            consistency_s = None
            avg_delta_s = None

        by_date = defaultdict(list)
        for lap in group_laps:
            if lap.session_date:
                by_date[lap.session_date].append(lap.time_ms)

        if len(by_date) >= 2:
            ordered_dates = sorted(by_date.keys())
            first_best = min(by_date[ordered_dates[0]])
            last_best = min(by_date[ordered_dates[-1]])
            improvement_s = round((first_best - last_best) / 1000, 3)
        else:
            improvement_s = None

        record_ms = track_records.get((circuit_id, category)) if track_records else None
        if record_ms and record_ms > 0:
            ratio = best_ms / record_ms
            track_record_formatted = format_ms(record_ms)
            delta_to_record_s = round((best_ms - record_ms) / 1000, 3)
            pct_of_record = round(ratio * 100, 2)
            within_107_pct = ratio <= QUALIFYING_RULE_RATIO
            is_track_record = best_ms <= record_ms
        else:
            track_record_formatted = None
            delta_to_record_s = None
            pct_of_record = None
            within_107_pct = None
            is_track_record = False

        results.append(
            CircuitPaceStats(
                circuit_id=circuit_id,
                circuit_name=circuit.name,
                circuit_country=circuit.country,
                category_code=category,
                category_label=category_labels.get(category, category),
                best_ms=best_ms,
                best_formatted=format_ms(best_ms),
                best_avg_speed_kmh=best_avg_speed,
                lap_count=len(group_laps),
                consistency_s=consistency_s,
                avg_delta_s=avg_delta_s,
                improvement_s=improvement_s,
                track_record_ms=record_ms,
                track_record_formatted=track_record_formatted,
                delta_to_record_s=delta_to_record_s,
                pct_of_record=pct_of_record,
                within_107_pct=within_107_pct,
                is_track_record=is_track_record,
            )
        )

    results.sort(key=lambda item: (item.circuit_name, item.category_code))
    return results
 
  