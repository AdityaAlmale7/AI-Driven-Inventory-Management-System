"""
URL configuration for inventory_system project.
"""

from django.urls import path, include
from django.contrib.auth import views as auth_views

urlpatterns = [
    # Auth routes
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='/login/'), name='logout'),

    # Dashboard app routes
    path("", include("dashboard.urls")),
]