"""
A fake payment gateway for subscription tests that keeps the money it takes.

It stands behind every ``SubscriptionManager`` while the context is open, so a charge
shows up as money and not only as a status. Built on the deterministic fallback provider
of ``tests/factories.py``: no real gateway is ever called.

Each charge is answered from a script (``gateway.answer(...)``), else by default: it goes
through, or is declined when ``declines`` is set. The answers are the ones real providers
give, and that billing tells apart:

- ``"succeeded"``: the money was taken;
- ``"declined"``: refused, with the provider's code (a definitive answer);
- ``"unknown"``: failed with no code (no answer, a timeout): the money may have been taken;
  ``"exception"`` and ``"key in use"`` are unknown outcomes too, with the codes that say so;
- ``"pending"``: not settled yet at the provider;
- ``"raises"``: the call itself raises.

Every charge is kept with its amount, card token and metadata (``charges``), so the
idempotency key and the card it was sent with can be checked. It also answers for subscriptions the provider bills
itself (native mode): it keeps the provider subscriptions it creates and the plan
changes it is sent.
"""

import threading
import time
from collections import deque
from contextlib import contextmanager
from decimal import Decimal
from unittest import mock

from tests.factories import FakeSubscriptionProvider

ANSWERS = {
    "declined": {
        "status": "failed",
        "error_message": "Your card was declined.",
        "error_code": "card_declined",
    },
    "unknown": {"status": "failed", "error_message": "The provider did not answer."},
    "exception": {
        "status": "failed",
        "error_message": "The provider did not answer.",
        "error_code": "exception",
    },
    "key in use": {
        "status": "failed",
        "error_message": "A request with this key is in progress.",
        "error_code": "idempotency_key_in_use",
    },
    "pending": {"status": "pending"},
}


class Gateway(FakeSubscriptionProvider):
    """A fallback provider that records every charge asked of it."""

    def __init__(self):
        super().__init__(gateway=None)
        self.charges = []  # every charge asked for: amount, currency, metadata, outcome
        self.declines = False  # the default answer, once the script has run out
        self.seconds_per_charge = 0  # to keep two requests inside one charge
        self.during_charge = None  # called while a charge is with the provider
        self._script = deque()
        # Native mode: provider subscriptions
        self.created = []  # provider subscriptions created
        self.updated = []  # plan changes sent to the provider
        self.creating_fails = False
        self.seconds_per_create = 0
        self.dates = {}  # what the provider says about the dates of a new one
        self._lock = threading.Lock()

    def answer(self, *outcomes):
        """Answer the next charges with these outcomes, in order: a name above, or the
        provider's exact answer as a dict (e.g. a failure with a code of its own)."""
        self._script.extend(outcomes)

    @property
    def attempts(self):
        """The amount of every charge asked for."""
        return [charge["amount"] for charge in self.charges]

    @property
    def taken(self):
        """The amount of every charge that went through."""
        return [c["amount"] for c in self.charges if c["outcome"] == "succeeded"]

    @property
    def keys(self):
        """The idempotency key of every charge asked for."""
        return [charge["metadata"].get("idempotency_key") for charge in self.charges]

    def charge_payment_token(self, token_id, amount, currency, description, metadata=None):
        with self._lock:
            outcome = self._script.popleft() if self._script else None
        outcome = outcome or ("declined" if self.declines else "succeeded")
        answer = None
        if isinstance(outcome, dict):  # the provider's exact answer
            answer, outcome = dict(outcome), outcome.get("status", "failed")
        charge = {
            "amount": Decimal(str(amount)),
            "currency": currency,
            "token": token_id,
            "description": description,
            "metadata": dict(metadata or {}),
            "outcome": outcome,
        }
        with self._lock:
            self.charges.append(charge)
        if self.seconds_per_charge:
            time.sleep(self.seconds_per_charge)
        if self.during_charge:
            self.during_charge()
        if outcome == "raises":
            raise ConnectionError("Gateway internal error 4711 on node-7")
        if answer is not None and outcome != "succeeded":
            return answer
        if outcome != "succeeded":
            return dict(ANSWERS[outcome])
        return super().charge_payment_token(token_id, amount, currency, description, metadata)

    def create_subscription(
        self, customer_id, plan_id, payment_token_id, trial_end=None, metadata=None
    ):
        if self.seconds_per_create:
            time.sleep(self.seconds_per_create)
        if self.creating_fails:
            raise ConnectionError("The provider did not answer")
        with self._lock:
            self.created.append({"plan_id": plan_id, "metadata": metadata or {}})
            subscription_id = f"sub_fake_{len(self.created)}"
        return {
            "subscription_id": subscription_id,
            "status": "active",
            "current_period_start": None,
            "current_period_end": None,
            "next_billing_date": None,
            **self.dates,
        }

    def update_subscription(self, subscription_id, **changes):
        self.updated.append({"subscription_id": subscription_id, **changes})
        return {"subscription_id": subscription_id, "status": "active"}


@contextmanager
def fake_gateway():
    """Put one recording gateway behind every subscription manager."""
    gateway = Gateway()
    with mock.patch("subscriptions.manager.get_provider", return_value=gateway):
        yield gateway
