from django.urls import path

from . import views

app_name = 'circuits'

urlpatterns = [
    path('', views.circuit_list, name='list'),
    path('<int:pk>/', views.circuit_detail, name='detail'),
    path('<int:pk>/comment', views.add_comment, name='add_comment'),
]
