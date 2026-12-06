"""Membership admin URLs (mounted under ``admin/membership/`` inside i18n_patterns)."""

from django.urls import path

from membership import views

app_name = "membership"

urlpatterns = [
    path("", views.membership_dashboard, name="dashboard"),
]
