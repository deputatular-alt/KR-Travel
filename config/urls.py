"""URL configuration for config project."""
from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView
from rest_framework.authtoken.views import obtain_auth_token

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('travel.urls')),
    path('api/token/', obtain_auth_token, name='api-token'),
    path('api/auth/', include('rest_framework.urls')),
    path('', TemplateView.as_view(template_name='Kyrgyzstan Travel.html'), name='home'),
]
