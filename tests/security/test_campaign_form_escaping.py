"""The loyalty campaign form escapes stored journey JSON: stored text can't close its container."""

import pytest

from loyalty.models import LoyaltyCampaign

pytestmark = pytest.mark.django_db

PAYLOAD = "</textarea><script>alert(1)</script>"


def test_campaign_journey_json_cannot_close_its_textarea(admin_client, admin_user):
    campaign = LoyaltyCampaign.objects.create(
        name="C",
        slug="c-wp28",
        is_journey=True,
        journey_steps=[{"name": PAYLOAD}],
        actions=[{"note": PAYLOAD}],
    )
    admin_client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")

    response = admin_client.get(f"/en/admin/loyalty/loyaltycampaign/{campaign.pk}/change/")

    assert response.status_code == 200
    body = response.content.decode()
    assert PAYLOAD not in body
    assert "\\u003C/textarea\\u003E" in body
