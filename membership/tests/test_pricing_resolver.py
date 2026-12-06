"""Phase 0 resolver contract tests: public-by-default and fail-open."""

from types import SimpleNamespace

from django.test import TestCase

from membership import pricing


class ResolverContractTests(TestCase):
    def test_anonymous_user_resolves_to_public_context(self):
        ctx = pricing.resolve_access_context(None)
        self.assertEqual(ctx.segment_key, pricing.PUBLIC_SEGMENT)
        self.assertFalse(ctx.is_member)

    def test_unauthenticated_user_resolves_to_public_context(self):
        user = SimpleNamespace(is_authenticated=False)
        ctx = pricing.resolve_access_context(user)
        self.assertEqual(ctx.segment_key, pricing.PUBLIC_SEGMENT)

    def test_resolver_fails_open_on_error(self):
        """A broken user object must degrade to public, never raise."""

        class Exploding:
            @property
            def is_authenticated(self):
                raise RuntimeError("boom")

        ctx = pricing.resolve_access_context(Exploding())
        self.assertEqual(ctx, pricing.PUBLIC_CONTEXT)

    def test_public_gates_are_all_open(self):
        self.assertTrue(pricing.PUBLIC_GATES.visible)
        self.assertTrue(pricing.PUBLIC_GATES.price_visible)
        self.assertTrue(pricing.PUBLIC_GATES.purchasable)
