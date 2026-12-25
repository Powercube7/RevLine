from django.db.models import Avg, Count

from laptimes.models import LapTime


def format_ms(time_ms: int) -> str:
    """Convert integer milliseconds into 'M:SS.mmm' format."""
    minutes, remainder = divmod(int(time_ms), 60_000)
    seconds, millis = divmod(remainder, 1_000)
    return f'{minutes}:{seconds:02d}.{millis:03d}'


def get_leaderboard(circuit, category: str | None = None) -> list[dict]:
    """Return each pilot's personal best lap at circuit, sorted fastest first."""
    qs = (
        LapTime.objects.filter(circuit=circuit)
        .select_related('user', 'circuit')
        .order_by('time_ms', 'session_date', 'id')
    )
    if category:
        qs = qs.filter(category=category)

    seen_users: set[int] = set()
    entries: list[dict] = []
    for lap in qs:
        if lap.user_id in seen_users:
            continue
        seen_users.add(lap.user_id)
        entries.append(
            {
                'rank': len(entries) + 1,
                'user': lap.user,
                'lap': lap,
            }
        )
    return entries


def get_user_rank(user, circuit, category: str | None = None) -> int | None:
    """Return a pilot's 1-based rank on the circuit leaderboard, or None."""
    if not user or not user.is_authenticated:
        return None
    for entry in get_leaderboard(circuit, category):
        if entry['user'].pk == user.pk:
            return entry['rank']
    return None


def get_personal_bests(user) -> list[LapTime]:
    """Return the pilot's fastest lap on each circuit they have ridden."""
    if not user or not user.is_authenticated:
        return []
    qs = (
        LapTime.objects.filter(user=user)
        .select_related('circuit')
        .order_by('time_ms', 'session_date', 'id')
    )
    best_by_circuit: dict[int, LapTime] = {}
    for lap in qs:
        if lap.circuit_id not in best_by_circuit:
            best_by_circuit[lap.circuit_id] = lap
    return sorted(best_by_circuit.values(), key=lambda lap: lap.circuit.name)


def get_stats(user) -> dict:
    """Return summary stats: best lap, total laps, and track-day averages."""
    if not user or not user.is_authenticated:
        return {
            'total_laps': 0,
            'best_lap': None,
            'avg_time_ms': None,
            'avg_time_formatted': None,
            'track_day_averages': [],
        }

    qs = LapTime.objects.filter(user=user).select_related('circuit')
    total_laps = qs.count()
    best_lap = qs.order_by('time_ms', 'session_date', 'id').first()

    daily_rows = (
        qs.values('session_date')
        .annotate(avg_ms=Avg('time_ms'), lap_count=Count('id'))
        .order_by('-session_date')
    )
    track_day_averages = [
        {
            'session_date': row['session_date'],
            'avg_ms': round(row['avg_ms']),
            'avg_formatted': format_ms(round(row['avg_ms'])),
            'lap_count': row['lap_count'],
        }
        for row in daily_rows
    ]

    latest_avg = track_day_averages[0]['avg_ms'] if track_day_averages else None
    return {
        'total_laps': total_laps,
        'best_lap': best_lap,
        'avg_time_ms': latest_avg,
        'avg_time_formatted': format_ms(latest_avg) if latest_avg is not None else None,
        'track_day_averages': track_day_averages,
    }


def get_progression(user, circuit, category: str | None = None) -> list[LapTime]:
    """Return a pilot's laps on a circuit in chronological order."""
    if not user or not user.is_authenticated:
        return []
    qs = (
        LapTime.objects.filter(user=user, circuit=circuit)
        .select_related('circuit')
        .order_by('session_date', 'id')
    )
    if category:
        qs = qs.filter(category=category)
    return list(qs)
