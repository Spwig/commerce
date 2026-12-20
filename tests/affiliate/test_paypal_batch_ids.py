"""The id a payout goes to PayPal under matches the PayPal payouts component's.

With the component installed it replaces the built-in provider, and a merchant
can install or remove it while a payout is being sent again. Both must send the
payout under the same sender_batch_id, or PayPal would not recognise the second
batch and would pay twice. The component (1.1.0 onwards) makes it from the
payout's reference as below.
"""

import hashlib
import json

import pytest

from payout_providers.providers.base import PayoutMethod, PayoutRecipient, PayoutRequest
from payout_providers.providers.paypal import PayPalPayoutProvider, sender_batch_id_for


def _components_id(references):
    """The PayPal payouts component's derivation, as it ships."""
    stable_key = json.dumps(sorted(references), separators=(",", ":"))
    return "spwig_payout_" + hashlib.sha256(stable_key.encode("utf-8")).hexdigest()[:16]


REFERENCES = [
    "SPWIG-PAYOUT-1-0a1b2c3d4e5f",
    "SPWIG-PAYOUT-987654-ffffffffffff",
    'with "quotes", commas and \\ backslashes',
    "ünïcödé-réf",
]


@pytest.mark.parametrize("reference", REFERENCES)
def test_the_built_in_provider_derives_the_same_batch_id_as_the_component(reference):
    assert sender_batch_id_for(reference) == _components_id([reference])


def test_different_payouts_get_different_batch_ids():
    assert len({sender_batch_id_for(reference) for reference in REFERENCES}) == len(REFERENCES)


def test_a_payout_goes_to_paypal_under_the_derived_id_and_keeps_its_reference_as_item_id(
    monkeypatch,
):
    sent = []

    def answer(self, method, endpoint, data=None, params=None):
        sent.append(data)
        return {"status_code": 201, "data": {"batch_header": {"payout_batch_id": "B1"}}}

    monkeypatch.setattr(PayPalPayoutProvider, "_get_access_token", lambda self: "token")
    monkeypatch.setattr(PayPalPayoutProvider, "_make_request", answer)
    reference = "SPWIG-PAYOUT-42-" + "x" * 80
    request = PayoutRequest(
        payout_id=42,
        recipient=PayoutRecipient(affiliate_id=1, email="partner@example.invalid"),
        amount=10,
        currency="USD",
        reference=reference,
        method=PayoutMethod.PAYPAL,
    )

    PayPalPayoutProvider({}).create_payout(request)

    [body] = sent
    assert body["sender_batch_header"]["sender_batch_id"] == _components_id([reference])
    assert body["items"][0]["sender_item_id"] == reference[:63]
