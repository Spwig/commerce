"""Stripe calls use one fixed API version, not whatever the installed library defaults to."""

import stripe

from payment_providers.stripe_api import STRIPE_API_VERSION, pin_stripe_api_version


def test_every_process_starts_on_the_pinned_stripe_api_version():
    # Django has started, so the payment providers app has pinned it.
    assert stripe.api_version == STRIPE_API_VERSION


def test_the_pin_replaces_a_newer_library_default(monkeypatch):
    monkeypatch.setattr(stripe, "api_version", "2026-09-30.endive")

    pin_stripe_api_version()

    assert stripe.api_version == STRIPE_API_VERSION


def test_stripe_answers_still_convert_to_a_plain_dict():
    # The Stripe payment component, in every version up to 1.5.3, stores Stripe's
    # answers with dict(payment_intent). From stripe-python 16 that raises TypeError
    # and no card payment can start. Update the library only once the component no
    # longer relies on it and stores have had time to install that component version.
    intent = stripe.PaymentIntent.construct_from({"id": "pi_1", "status": "succeeded"}, "sk_test_x")

    assert dict(intent) == {"id": "pi_1", "status": "succeeded"}
