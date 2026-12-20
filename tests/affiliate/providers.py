"""Stand-ins for the payout providers' HTTP APIs, and helpers to send a payout.

Nothing here talks to PayPal or Airwallex: each provider module's ``requests``
is replaced by a stand-in that answers as the test says and records each call.
"""

import json
from types import SimpleNamespace
from urllib.parse import urlsplit

from payout_providers import tasks
from payout_providers.models import PayoutProviderAccount
from payout_providers.providers import airwallex, paypal

PAYPAL_SEND = ("POST", "/v1/payments/payouts")
AIRWALLEX_SEND = ("POST", "/transfers/create")


class ProviderAPI:
    """Stands in for a provider's HTTP API: answers with ``answer`` and records each call.

    ``answer(method, path, body, params)`` returns ``(status, body)`` or raises,
    as the network would. ``sign_in`` is the answer to signing in.
    """

    def __init__(self, monkeypatch, module, answer, *, sign_in):
        self.calls = []
        self.sign_ins = 0
        self.answer = answer
        self.sign_in = sign_in
        monkeypatch.setattr(
            module, "requests", SimpleNamespace(post=self._sign_in, request=self._request)
        )

    @staticmethod
    def _response(status, body):
        text = json.dumps(body) if body is not None else ""
        return SimpleNamespace(status_code=status, text=text, json=lambda: body, headers={})

    def _sign_in(self, url, **kwargs):
        self.sign_ins += 1
        answer = self.sign_in() if callable(self.sign_in) else self.sign_in
        return self._response(*answer)

    def _request(self, method, url, json=None, params=None, **kwargs):
        path = urlsplit(url).path.removeprefix("/api/v1")
        self.calls.append(SimpleNamespace(method=method, path=path, body=json, params=params))
        return self._response(*self.answer(method, path, json, params))

    def sent(self, method, path):
        return [call for call in self.calls if (call.method, call.path) == (method, path)]


PAYPAL_SIGNED_IN = (200, {"access_token": "token", "expires_in": 3600})


def paypal_api(monkeypatch, answer, sign_in=PAYPAL_SIGNED_IN):
    return ProviderAPI(monkeypatch, paypal, answer, sign_in=sign_in)


def airwallex_api(monkeypatch, answer):
    return ProviderAPI(monkeypatch, airwallex, answer, sign_in=(201, {"token": "token"}))


def batch(batch_id, status="PENDING", item_status=None):
    """A PayPal payout batch, as PayPal describes it, with its one item when ``item_status`` is given."""
    items = []
    if item_status:
        items = [{"payout_item_id": f"{batch_id}ITEM", "transaction_status": item_status}]
    return {"batch_header": {"payout_batch_id": batch_id, "batch_status": status}, "items": items}


def duplicate_batch(batch_id=None):
    """PayPal's refusal of a sender_batch_id it has had before.

    It links to the batch PayPal has under that id, when given ``batch_id``
    (PayPal's batch ids are letters and digits).
    """
    body = {
        "name": "USER_BUSINESS_ERROR",
        "message": "User business error.",
        "details": [
            {"field": "SENDER_BATCH_ID", "issue": "Batch with given sender_batch_id already exists"}
        ],
    }
    if batch_id:
        body["links"] = [
            {
                "href": f"https://api-m.sandbox.paypal.com/v1/payments/payouts/{batch_id}",
                "rel": "self",
                "method": "GET",
            }
        ]
    return body


BUILT_IN = {
    "paypal": paypal.PayPalPayoutProvider,
    "airwallex": airwallex.AirwallexPayoutProvider,
}


def use_provider_classes(monkeypatch, classes):
    """Send through ``classes`` (provider type -> class), whatever components are installed."""
    monkeypatch.setattr(
        "payout_providers.loader.get_provider_class",
        lambda provider_type, component=None: classes.get(provider_type),
    )


def make_account(provider_type, **credentials):
    account = PayoutProviderAccount(
        name=provider_type.title(), provider_type=provider_type, is_active=True, is_default=True
    )
    account.credentials = credentials
    account.save()
    return account


def send(payout, account=None):
    """Run the send task for ``payout`` in-process, retries included, and reload it."""
    args = [payout.pk] if account is None else [payout.pk, account.pk]
    result = tasks.process_payout.apply(args=args).get()
    payout.refresh_from_db()
    return result
