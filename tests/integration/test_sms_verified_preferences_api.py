"""
The preferences API says a number is SMS-verified only while it is.

Texts go only to the number the customer verified, so ``sms_verified`` in the preferences
API (and in the customer's data export) is true only while the number on their profile is
that number, compared in E.164 form, and false without a number on the profile.
"""

import pytest
from django.core.cache import cache
from django.test import RequestFactory
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import CommunicationPreference, CustomerProfile
from tests.factories import UserFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.preferences_api]

# Numbers in the 555-01xx range, which is set aside for fiction
NUMBER = "+12025550101"
OTHER_NUMBER = "+12025550102"


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


def _customer_who_verified(number=NUMBER, profile_phone=NUMBER):
    user = UserFactory()
    CustomerProfile.objects.update_or_create(user=user, defaults={"phone": profile_phone})
    prefs, _ = CommunicationPreference.get_or_create_for_user(user)
    prefs.sms_enabled = True
    prefs.sms_verified = True
    prefs.sms_verified_at = timezone.now()
    prefs.sms_verified_phone = number
    prefs.save()
    client = APIClient()
    client.force_authenticate(user=user)
    return user, client


def _sms_verified(client):
    response = client.get(reverse("accounts_api:communication_preferences_get"))
    assert response.status_code == 200, response.content
    return response.json()["data"]["sms_verified"]


def _export(client):
    response = client.get(reverse("accounts_api:export_preferences"))
    assert response.status_code == 200, response.content
    return response.json()


def test_preferences_api_says_verified_for_the_number_the_customer_verified():
    _, client = _customer_who_verified()

    assert _sms_verified(client) is True


def test_changing_phone_number_clears_sms_verified():
    _, client = _customer_who_verified()

    changed = client.patch(
        reverse("accounts_api:profile_update"), {"phone": OTHER_NUMBER}, format="json"
    )
    assert changed.status_code == 200, changed.content

    assert _sms_verified(client) is False
    assert _export(client)["preferences"]["sms_verified"] is False


def test_changing_back_to_the_verified_number_makes_it_verified_again():
    user, client = _customer_who_verified()
    CustomerProfile.objects.filter(user=user).update(phone=OTHER_NUMBER)
    assert _sms_verified(client) is False

    CustomerProfile.objects.filter(user=user).update(phone="+1 (202) 555-0101")

    assert _sms_verified(client) is True


def test_same_number_written_differently_is_still_verified():
    _, client = _customer_who_verified(number=NUMBER, profile_phone="+1 202-555-0101")

    assert _sms_verified(client) is True


def test_customer_without_a_phone_number_is_not_sms_verified():
    _, client = _customer_who_verified(number="", profile_phone="")

    assert _sms_verified(client) is False
    assert _export(client)["preferences"]["sms_verified"] is False


def test_data_export_reports_sms_verified_the_way_the_preferences_api_does():
    _, client = _customer_who_verified()
    assert _export(client)["preferences"]["sms_verified"] is True

    client.patch(reverse("accounts_api:profile_update"), {"phone": OTHER_NUMBER}, format="json")

    assert _export(client)["preferences"]["sms_verified"] is _sms_verified(client) is False


def test_data_export_verification_section_agrees_with_its_preferences_section():
    _, client = _customer_who_verified()
    client.patch(reverse("accounts_api:profile_update"), {"phone": OTHER_NUMBER}, format="json")

    export = _export(client)

    assert export["verification"]["sms_verified"] == export["preferences"]["sms_verified"]


# ---------------------------------------------------------------------------
# What staff see: the preference cards, the list and the dashboard
# ---------------------------------------------------------------------------


def _customer_who_changed_number():
    user, _ = _customer_who_verified(NUMBER, profile_phone=NUMBER)
    CustomerProfile.objects.filter(user=user).update(phone=OTHER_NUMBER)
    return user


def _staff_client(client):
    from django.contrib.auth import get_user_model

    admin_user = get_user_model().objects.create_superuser(
        "prefs-admin", "prefs-admin@example.com", "pw"
    )
    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")
    return client


def _preference_cards(client, user):
    response = client.get(
        reverse("filter_communication_preferences"),
        {"search": user.email},
        HTTP_X_REQUESTED_WITH="XMLHttpRequest",
    )
    assert response.status_code == 200, response.content
    return response.json()["html"]


def test_preference_cards_show_sms_verified_only_for_the_current_number(client):
    staff = _staff_client(client)
    verified, _ = _customer_who_verified()
    changed = _customer_who_changed_number()

    assert "SMS Verified" in _preference_cards(staff, verified)
    assert "SMS Verified" not in _preference_cards(staff, changed)


def test_preference_list_shows_sms_verified_only_for_the_current_number():
    from django.contrib import admin

    from accounts.admin import CommunicationPreferenceAdmin

    model_admin = CommunicationPreferenceAdmin(CommunicationPreference, admin.site)
    verified, _ = _customer_who_verified()
    changed = _customer_who_changed_number()

    shown = {
        pref.user_id: str(model_admin.verification_status(pref))
        for pref in model_admin.get_queryset(RequestFactory().get("/"))
    }

    assert "SMS verified: Yes" in shown[verified.id]
    assert "SMS verified: No" in shown[changed.id]


def test_preference_list_knows_each_profile_number_without_asking_again(
    django_assert_num_queries,
):
    _customer_who_verified()
    _customer_who_changed_number()
    preferences = list(
        CommunicationPreference.with_profile_phone(CommunicationPreference.objects.all())
    )

    with django_assert_num_queries(0):
        [pref.sms_current_number_is_verified() for pref in preferences]


def test_dashboard_counts_only_customers_whose_number_is_the_verified_one():
    from accounts.services.preference_dashboard_service import PreferenceDashboardService

    _customer_who_verified()
    _customer_who_verified(NUMBER, profile_phone="+1 (202) 555-0101")
    _customer_who_changed_number()
    _customer_who_verified(NUMBER, profile_phone="")

    assert CommunicationPreference.count_sms_numbers_verified() == 2
    total = CommunicationPreference.objects.count()
    [rate] = [
        metric["value"]
        for metric in PreferenceDashboardService.get_metrics()
        if metric["label"] == "SMS Verification Rate"
    ]
    assert rate == f"{2 / total * 100:.1f}%"
