"""Revoking a till's session from the staff page signs the till out.

The staff page lists a staff member's mobile sessions by their access token. Its
Revoke button revoked only that token, which lives 30 minutes anyway: the device's
refresh token renewed the session at once, and a till kept driving its customer
display. Revoke now signs the whole device out, as removing a device from one's own
profile does.
"""

import pytest
from asgiref.sync import async_to_sync
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from admin_api.models import MobileAuthToken
from pos_app.models import DisplayPairingCode
from tests.factories import POSTerminalFactory
from tests.integration.pos.customer_display import (
    CART_UPDATE,
    CLOSED_NO_LONGER_ALLOWED,
    SALE_COMPLETE,
    db,
    hang_up,
    next_output,
    open_display,
    open_till,
    pos_login,
    receive,
)

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integration,
    pytest.mark.pos,
    pytest.mark.usefixtures("display_channel_layer"),
]

REFRESH_URL = "/api/pos/auth/refresh/"
MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"


@pytest.fixture
def owner(db):
    return get_user_model().objects.create_superuser(
        "session-owner", "session-owner@staff.test.invalid", "not-a-real-password"
    )


def _revoke_from_staff_page(owner, cashier, access_token):
    client = Client()
    client.force_login(owner, backend=MODEL_BACKEND)
    token = MobileAuthToken.objects.get(token=access_token)
    url = reverse("admin:staffmember_revoke_session", args=[cashier.pk, token.pk])
    return client.post(url, content_type="application/json", data={})


def test_revoking_a_till_session_from_the_staff_page_signs_the_till_out(owner, pos_staff_user):
    terminal = POSTerminalFactory()
    signed_in = pos_login(pos_staff_user, terminal)

    response = _revoke_from_staff_page(owner, pos_staff_user, signed_in["access_token"])

    assert response.status_code == 200, response.content
    assert response.json() == {"success": True}
    device_tokens = MobileAuthToken.objects.filter(device_id=f"pos-{terminal.uuid}")
    assert device_tokens.filter(token_type="refresh").exists()
    assert not device_tokens.filter(is_revoked=False).exists()
    renewal = Client().post(
        REFRESH_URL, {"refresh_token": signed_in["refresh_token"]}, content_type="application/json"
    )
    assert renewal.status_code == 401


def test_revoking_a_till_session_leaves_the_accounts_other_devices_signed_in(owner, pos_staff_user):
    till = POSTerminalFactory()
    other_till = POSTerminalFactory()
    signed_in = pos_login(pos_staff_user, till)
    pos_login(pos_staff_user, other_till)

    _revoke_from_staff_page(owner, pos_staff_user, signed_in["access_token"])

    other = MobileAuthToken.objects.filter(device_id=f"pos-{other_till.uuid}")
    assert other.count() == 2
    assert not other.filter(is_revoked=True).exists()


def test_revoking_a_till_session_stops_it_driving_its_customer_display(
    owner, pos_staff_user, monkeypatch
):
    """The till's display socket closes at its next update; the sale never shows."""
    monkeypatch.setattr("pos_app.consumers.RECHECK_SECONDS", 0)
    terminal = POSTerminalFactory()
    access_token = pos_login(pos_staff_user, terminal)["access_token"]
    code = DisplayPairingCode.create_for_terminal(terminal).code

    async def scenario():
        till = await open_till(terminal, access_token)
        display = await open_display(terminal, code, till=till)
        await till.send_json_to(CART_UPDATE)
        before = await receive(display)

        revoked = await db(_revoke_from_staff_page, owner, pos_staff_user, access_token)
        await till.send_json_to(SALE_COMPLETE)
        till_got = await next_output(till)
        display_got = await receive(display, timeout=0.5)
        await hang_up(till, display)
        return before, revoked, till_got, display_got

    before, revoked, till_got, display_got = async_to_sync(scenario)()

    assert before == CART_UPDATE
    assert revoked.status_code == 200, revoked.content
    assert till_got == CLOSED_NO_LONGER_ALLOWED
    assert display_got is None
