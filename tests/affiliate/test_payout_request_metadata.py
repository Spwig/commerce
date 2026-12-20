"""Providers are told whether a payout may have reached them before.

PayoutRequest.metadata["sent_before"] is False on the first attempt at a payout
and True on every attempt after one whose outcome is unknown. A provider can
then treat a sign-in failure on a first attempt as definite (nothing was sent)
and one on a retry as unknown.
"""

import pytest
import requests

from affiliate.services.payouts import request_payout
from payout_providers import tasks
from payout_providers.models import PayoutProviderAccount
from payout_providers.providers.base import PayoutResult, PayoutStatus
from payout_providers.providers.paypal import PayPalPayoutProvider
from tests.affiliate.support import add_commission

pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("no_background_work")]


class Retry(Exception):
    """Stands in for Celery's retry, so each attempt is run by the test."""


@pytest.fixture
def paypal_account():
    account = PayoutProviderAccount(name="PayPal", provider_type="paypal", is_active=True)
    account.credentials = {"client_id": "id", "client_secret": "secret"}
    account.save()
    return account


@pytest.fixture
def payout(affiliate, program):
    add_commission(affiliate, program, "25.00", days_ago=5)
    return request_payout(affiliate, method="paypal")


def _attempt(payout, account):
    try:
        tasks.process_payout.apply(args=[payout.pk, account.pk]).get()
    except Retry:
        pass
    payout.refresh_from_db()


def test_the_first_attempt_says_nothing_was_sent_before_and_a_retry_says_it_may_have_been(
    monkeypatch, payout, paypal_account
):
    seen = []

    def create_payout(self, request):
        seen.append(request.metadata.get("sent_before"))
        if len(seen) == 1:
            raise requests.ConnectionError("lost")
        return PayoutResult(success=True, provider_reference="B1", status=PayoutStatus.PROCESSING)

    monkeypatch.setattr(PayPalPayoutProvider, "create_payout", create_payout)
    monkeypatch.setattr(tasks.process_payout, "retry", lambda *a, **k: Retry())

    _attempt(payout, paypal_account)
    _attempt(payout, paypal_account)

    assert seen == [False, True]
    assert (payout.status, payout.provider_reference) == ("processing", "B1")
