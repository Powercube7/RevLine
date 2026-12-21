from django.shortcuts import render


def circuit_list(request):
    return render(request, 'circuits/list.html')
