from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from laptimes.models import LapTime

from .forms import CommentForm
from .leaderboard import get_leaderboard, get_user_rank
from .models import Circuit, Comment

VALID_CATEGORIES = [choice[0] for choice in LapTime.Category.choices]


def circuit_list(request):
    circuits = list(Circuit.objects.all())
    for circuit in circuits:
        circuit.overall_record = circuit.record()
    return render(request, 'circuits/list.html', {'circuits': circuits})


def circuit_detail(request, pk: int, comment_form=None):
    circuit = get_object_or_404(Circuit, pk=pk)
    selected_category = request.GET.get('category', '').strip()
    if selected_category not in VALID_CATEGORIES:
        selected_category = ''

    leaderboard = get_leaderboard(circuit, selected_category or None)
    user_rank = get_user_rank(request.user, circuit, selected_category or None)
    comments = circuit.comments.select_related('user').all()

    if comment_form is None:
        comment_form = CommentForm()

    return render(
        request,
        'circuits/detail.html',
        {
            'circuit': circuit,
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
