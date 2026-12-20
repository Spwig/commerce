# Copyright (c) 2025-2026 Spwig contributors. Licensed under AGPL-3.0.
"""The Stripe API version every process talks to."""

# What stripe-python 11.6 sent by default. Newer library releases default to newer
# API versions, which move fields that Stripe code reads (from 2025-03-31 a
# subscription's current period is on its items, not on the subscription). The
# Stripe payment component pins its own version when it starts, but the till's
# Stripe Terminal code and the component's subscription provider rely on this one.
# Change it only together with every piece of code that reads Stripe's answers.
STRIPE_API_VERSION = "2025-02-24.acacia"


def pin_stripe_api_version():
    """Make Stripe calls in this process use STRIPE_API_VERSION, whatever the library's default."""
    try:
        import stripe
    except ImportError:
        return
    stripe.api_version = STRIPE_API_VERSION
