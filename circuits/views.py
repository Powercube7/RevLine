from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from laptimes.models import LapTime

from .forms import CommentForm
from .leaderboard import get_leaderboard, get_user_rank
from .models import Circuit, Comment
from .track_info import get_track_meta
from .weather import get_weather_for_circuits

VALID_CATEGORIES = [choice[0] for choice in LapTime.Category.choices]


def circuit_list(request):
    query = request.GET.get('q', '').strip()
    country = request.GET.get('country', '').strip()
    sort = request.GET.get('sort', 'name').strip()

    countries = list(
        Circuit.objects.order_by('country')
        .values_list('country', flat=True)
        .distinct()
    )

    qs = Circuit.objects.annotate(
        lap_count=Count('laptimes', distinct=True),
    )

    if query:
        qs = qs.filter(Q(name__icontains=query) | Q(country__icontains=query))
    if country:
        qs = qs.filter(country=country)

    if sort == 'length':
        qs = qs.order_by('-length_km', 'name')
    elif sort == 'laps':
        qs = qs.order_by('-lap_count', 'name')
    else:
        sort = 'name'
        qs = qs.order_by('name')

    circuits = list(qs)
    weather_map = get_weather_for_circuits(circuits)

    total_laps = 0
    for circuit in circuits:
        circuit.overall_record = circuit.record()
        circuit.meta = get_track_meta(circuit.name)
        circuit.weather = weather_map.get(circuit.pk)
        total_laps += circuit.lap_count

    return render(
        request,
        'circuits/list.html',
        {
            'circuits': circuits,
            'countries': countries,
            'selected_country': country,
            'search_query': query,
            'selected_sort': sort,
            'total_laps': total_laps,
        },
    )

def circuit_detail(request, pk: int, comment_form=None):
    circuit = get_object_or_404(Circuit, pk=pk)
    selected_category = request.GET.get('category', '').strip()
    if selected_category not in VALID_CATEGORIES:
        selected_category = ''

    leaderboard = get_leaderboard(circuit, selected_category or None)
    user_rank = get_user_rank(request.user, circuit, selected_category or None)
    comments = circuit.comments.select_related('user').all()

    rank_styles = {1: 'p1', 2: 'p2', 3: 'p3'}
    for entry in leaderboard:
        entry['rank_class'] = rank_styles.get(entry['rank'], '')
        entry['is_me'] = request.user.is_authenticated and entry['user'] == request.user

    if comment_form is None:
        comment_form = CommentForm()

    return render(
        request,
        'circuits/detail.html',
        {
            'circuit': circuit,
            'meta': get_track_meta(circuit.name),
            'categories': VALID_CATEGORIES,
            'selected_category': selected_category,
            'leaderboard': leaderboard,
            'user_rank': user_rank,
            'comments': comments,
            'comment_form': comment_form,
        },
    )


@login_required
def add_comment(request, pk: int):
    circuit = get_object_or_404(Circuit, pk=pk)
    if request.method != 'POST':
        return redirect('circuits:detail', pk=circuit.pk)

    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.user = request.user
        comment.circuit = circuit
        comment.save()
        return redirect('circuits:detail', pk=circuit.pk)

    return circuit_detail(request, pk=circuit.pk, comment_form=form)


@login_required
def delete_comment(request, pk: int):
    comment = get_object_or_404(Comment, pk=pk, user=request.user)
    circuit_pk = comment.circuit_id
    if request.method == 'POST':
        comment.delete()
        return redirect('circuits:detail', pk=circuit_pk)

    return render(request, 'circuits/comment_confirm_delete.html', {'comment': comment})
