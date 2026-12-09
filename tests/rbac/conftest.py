"""Shared helpers for the staff-permission (RBAC) tests.

Only plain fixtures live here, none autouse, so the existing modules in this
directory behave exactly as before.
"""

from unittest.mock import MagicMock

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client

from staff_roles.models import StaffRole
from staff_roles.services import invalidate_user_cache

# More than one backend is configured, so force_login() has to be told which one
# to record. The password backend is the ordinary staff sign-in.
MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"


@pytest.fixture
def staff_with_role(db):
    """Factory: a staff user who may enter the admin and holds exactly one role."""

    def _make(username, categories):
        user = get_user_model().objects.create_user(
            username,
            f"{username}@staff.test.invalid",
            "not-a-real-password",
            is_staff=True,
        )
        group = Group.objects.create(name=f"gates-{username}")
        StaffRole.objects.create(
            group=group,
            display_name=f"Gates test role: {username}",
            can_access_admin=True,
            permission_categories=categories,
        )
        user.groups.add(group)
        # Role lookups are cached by user pk in the shared cache, which is not
        # rolled back between tests.
        invalidate_user_cache(user)
        return user

    return _make


@pytest.fixture
def content_staff(staff_with_role):
    """May enter the admin and work on content, and nothing else."""
    return staff_with_role("content-only", {"content": "full"})


@pytest.fixture
def owner(db):
    user = get_user_model().objects.create_superuser(
        "gates-owner", "gates-owner@staff.test.invalid", "not-a-real-password"
    )
    invalidate_user_cache(user)
    return user


@pytest.fixture
def signed_in():
    """Factory: a test client signed in as ``user``."""

    def _make(user):
        client = Client()
        client.force_login(user, backend=MODEL_BACKEND)
        return client

    return _make


@pytest.fixture
def no_background_work(monkeypatch):
    """Record Celery dispatches instead of sending them to a broker, and answer
    the webhook SSRF check without a DNS lookup."""
    apply_async = MagicMock(name="Task.apply_async", return_value=MagicMock(id="test-task-id"))
    monkeypatch.setattr("celery.app.task.Task.apply_async", apply_async)
    monkeypatch.setattr("webhooks.serializers.check_webhook_target_url", lambda url: url)
    return apply_async
