from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .forms import LapTimeForm
from .models import LapTime


@login_required
def lap_list(request):
    laps = (
        LapTime.objects.filter(user=request.user)
        .select_related('circuit')
        .order_by('-session_date', '-id')
    )
    return render(request, 'laptimes/list.html', {'laps': laps})


@login_required
def lap_create(request):
    if request.method == 'POST':
        form = LapTimeForm(request.POST)
        if form.is_valid():
            lap = form.save(commit=False)
            lap.user = request.user
            lap.save()
            return redirect('laptimes:list')
    else:
        form = LapTimeForm()

    return render(request, 'laptimes/form.html', {'form': form, 'is_edit': False})


@login_required
def lap_edit(request, pk: int):
    lap = get_object_or_404(LapTime, pk=pk, user=request.user)
    if request.method == 'POST':
        form = LapTimeForm(request.POST, instance=lap)
        if form.is_valid():
            form.save()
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
        lap.delete()
        return redirect('laptimes:list')

    return render(request, 'laptimes/confirm_delete.html', {'lap': lap})
