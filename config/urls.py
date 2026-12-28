from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from django.views.generic import RedirectView, TemplateView

from circuits import views as circuit_views
from laptimes import api as laptimes_api
from laptimes import views as laptime_views
from reports import views as report_views

from . import views

CONTACT_INFO = {
    'contact_email': 'andreimrc@proton.me',
    'location': 'Bucharest, Romania',
    'response_time': 'Usually within 12–24 hours',
    'partner_name': 'UPBRIDE',
    'partner_url': 'https://upbride.ro',
}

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
    path('profile/', laptime_views.my_profile, name='my_profile'),
    path('riders/<str:username>/', laptime_views.rider_profile, name='rider_profile'),
    path('report/pdf', report_views.pilot_report_pdf, name='report_pdf'),
    path(
        'contact/',
        TemplateView.as_view(template_name='contact.html', extra_context=CONTACT_INFO),
        name='contact',
    ),
    path('api/circuits/<int:pk>/leaderboard/', laptimes_api.circuit_leaderboard, name='api_circuit_leaderboard'),
    path('api/riders/<str:username>/stats/', laptimes_api.rider_stats, name='api_rider_stats'),
]
 
  