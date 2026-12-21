from django.urls import path

from . import views

app_name = 'circuits'

urlpatterns = [
    path('', views.circuit_list, name='list'),
]
