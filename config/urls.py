from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from django.views.generic import RedirectView

from circuits import views as circuit_views
from reports import views as report_views

from . import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', RedirectView.as_view(pattern_name='circuits:list', permanent=False), name='home'),
    path('register', views.register, name='register'),
    path(
        'login',
        auth_views.LoginView.as_view(
            template_name='registration/login.html',
            redirect_authenticated_user=True,
        ),
        name='login',
    ),
    path('logout', auth_views.LogoutView.as_view(), name='logout'),
    path('circuits/', include('circuits.urls')),
    path('comments/<int:pk>/delete', circuit_views.delete_comment, name='comment_delete'),
    path('laps/', include('laptimes.urls')),
    path('report/pdf', report_views.pilot_report_pdf, name='report_pdf'),
]
