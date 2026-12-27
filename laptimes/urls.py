from django.urls import path

from . import views

app_name = 'laptimes'

urlpatterns = [
    path('', views.lap_list, name='list'),
    path('add', views.lap_create, name='add'),
    path('<int:pk>/edit', views.lap_edit, name='edit'),
    path('<int:pk>/delete', views.lap_delete, name='delete'),
    path('export.csv', views.lap_export_csv, name='export_csv'),
]
