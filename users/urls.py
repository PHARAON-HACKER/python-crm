from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from .views import DashboardView

urlpatterns = [
    path("", DashboardView.as_view(), name="home"),
    path("accounts/login/", LoginView.as_view(), name="login"),
    path("accounts/logout/", LogoutView.as_view(), name="logout"),
]
