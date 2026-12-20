"""
Subscription REST API Views
Following rules.md API standards with drf-spectacular documentation.
"""

import logging
from decimal import Decimal

from django.db.models import DecimalField, Q, Sum
from django.db.models.functions import Coalesce
from django.utils.translation import gettext_lazy as _
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from core.api.authentication import HeadlessAPIMixin
from payment_providers.models import PaymentProviderAccount
from staff_roles.permissions import staff_has_category

from .manager import SubscriptionManager
from .models import CustomerSubscription, PaymentToken, SubscriptionPlan
from .serializers import (
    BillingCycleLogSerializer,
    CancelScheduledChangeSerializer,
    CancelSubscriptionSerializer,
    ChangePlanSerializer,
    CreatePaymentTokenSerializer,
    CustomerSubscriptionSerializer,
    PauseSubscriptionSerializer,
    PaymentTokenSerializer,
    ReactivateSubscriptionSerializer,
    SubscriptionPlanSerializer,
    UpdatePaymentMethodSerializer,
)

logger = logging.getLogger(__name__)


def _unexpected_error():
    """The answer to an error we didn't expect: a fixed message, never its own text (it
    can carry provider or internal details). The caller logs the detail."""
    from django.utils.translation import gettext

    return Response(
        {
            "error": gettext(
                "Something went wrong. Please try again, or contact the store if it "
                "keeps happening."
            )
        },
        status=status.HTTP_400_BAD_REQUEST,
    )


def _build_client_setup_bundle(provider_account) -> dict:
    """
    Manifest-driven client bundle for reusable-method setup:
    ``{provider_key, handler_url, sdk_dependencies}``.

    NO gateway is named here — the shared builder reads the provider component's
    manifest (``frontend.checkout_handler`` / ``frontend.sdk_dependencies``) and
    resolves ``{{VAR}}`` SDK templates from the account's credentials (e.g.
    PayPal's ``client-id={{CLIENT_ID}}``), exactly like the charge flow. The
    client dispatches on ``provider_key`` through the same
    ``window.PaymentHandlers`` registry it already uses for charging.
    """
    from payment_providers.services.frontend_bundle import build_client_bundle

    return build_client_bundle(provider_account)


@extend_schema_view(
    list=extend_schema(
        tags=["Subscriptions"],
        summary=_("List subscription plans"),
        description=_("""Get all available subscription plans.

        **Filtering**: Only returns active and public plans, with their active pricing
        tiers, unless user is staff.

        **Use Case**: Display available subscription options to customers during checkout or on pricing pages.

        **Security**: Public endpoint - no authentication required."""),
    ),
    retrieve=extend_schema(
        tags=["Subscriptions"],
        summary=_("Get subscription plan details"),
        description=_("""Get detailed information about a specific subscription plan.

        **Use Case**: Show plan details before subscription creation or on plan comparison pages.

        **Security**: Public endpoint - no authentication required."""),
    ),
)
class SubscriptionPlanViewSet(HeadlessAPIMixin, viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for subscription plans.

    Provides read-only access to available subscription plans.
    Only shows active and public plans to non-staff users.
    """

    serializer_class = SubscriptionPlanSerializer
    lookup_field = "plan_id"
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        """Filter plans based on user permissions"""
        if staff_has_category(self.request.user, "payments"):
            return SubscriptionPlan.objects.prefetch_related("pricing_tiers").all()

        # Customers see only what they can buy: active public plans, active tiers
        from django.db.models import Prefetch

        from .models import PlanPricingTier

        return SubscriptionPlan.objects.filter(is_active=True, is_public=True).prefetch_related(
            Prefetch("pricing_tiers", queryset=PlanPricingTier.objects.filter(is_active=True))
        )


@extend_schema_view(
    list=extend_schema(
        tags=["Subscriptions"],
        summary=_("List payment tokens"),
        description=_("""Get all payment tokens for the authenticated user.

        **Filtering**: Only returns active tokens unless user is staff.

        **Use Case**: Show saved payment methods to users when subscribing or updating subscription payment method.

        **Security**: Requires authentication. Users can only see their own tokens."""),
    ),
    retrieve=extend_schema(
        tags=["Subscriptions"],
        summary=_("Get payment token details"),
        description=_("""Get detailed information about a specific payment token.

        **Security**: Requires authentication. Users can only access their own tokens."""),
    ),
    create=extend_schema(
        tags=["Subscriptions"],
        summary=_("Create payment token"),
        description=_("""Create a new payment token for recurring billing.

        **Provider-Specific Data Required**:

        **Stripe**:
        - `payment_method_id`: From Stripe.js on frontend
        - `set_as_default`: Boolean

        **Square**:
        - `card_nonce`: From Square Payment Form
        - `billing_postal_code`: Cardholder ZIP
        - `cardholder_name`: Cardholder name

        **Use Case**: Save a payment method for recurring subscription billing.

        **Security**: Requires authentication. Rate limited to prevent abuse."""),
        request=CreatePaymentTokenSerializer,
        responses={
            201: OpenApiResponse(
                description=_("Payment token created successfully"), response=PaymentTokenSerializer
            ),
            400: OpenApiResponse(description=_("Invalid payment method data")),
            401: OpenApiResponse(description=_("Authentication required")),
        },
    ),
    destroy=extend_schema(
        tags=["Subscriptions"],
        summary=_("Delete payment token"),
        description=_("""Delete a payment token.

        **Warning**: Cannot delete token if it's being used by an active subscription.

        **Security**: Requires authentication. Users can only delete their own tokens."""),
    ),
)
class PaymentTokenViewSet(HeadlessAPIMixin, viewsets.ModelViewSet):
    """
    ViewSet for payment tokens.

    Manages tokenized payment methods for recurring billing.
    """

    serializer_class = PaymentTokenSerializer
    lookup_field = "token_id"
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ["get", "post", "delete"]

    def get_queryset(self):
        """Filter tokens to current user"""
        return PaymentToken.objects.filter(user=self.request.user).select_related(
            "provider_account"
        )

    def perform_create(self, serializer):
        """Create payment token via SubscriptionManager"""
        data = serializer.validated_data
        provider_account = PaymentProviderAccount.objects.get(id=data["provider_account_id"])

        manager = SubscriptionManager(provider_account)

        payment_token = manager.create_customer_token(
            user=self.request.user,
            payment_method_data=data["payment_method_data"],
            set_as_default=data["set_as_default"],
        )

        return payment_token

    def create(self, request, *args, **kwargs):
        """Override create to use SubscriptionManager"""
        serializer = CreatePaymentTokenSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)

        try:
            payment_token = self.perform_create(serializer)

            output_serializer = PaymentTokenSerializer(payment_token)
            return Response(output_serializer.data, status=status.HTTP_201_CREATED)
        except Exception as e:
            logger.exception(f"Failed to create payment token: {str(e)}")
            return _unexpected_error()

    @extend_schema(
        tags=["Subscriptions"],
        summary=_("Begin reusable payment-method setup"),
        description=_(
            "Provider-agnostic start of capturing a reusable (off-session) payment method "
            "for subscriptions. Given a provider_account_id, returns the manifest-driven client "
            "bundle {supported, provider_key, handler_url, sdk_dependencies, client_params} for "
            "whichever gateway the merchant configured, so the storefront renders that provider's "
            "setup UI via the shared window.PaymentHandlers registry — no gateway-specific code. "
            "Returns {supported: false} when the provider has not shipped a setup handler, so the "
            "storefront can fall back to the shopper's saved tokens."
        ),
    )
    @action(detail=False, methods=["post"], url_path="begin-setup")
    def begin_setup(self, request):
        """Provider-agnostic begin-setup for a reusable payment method."""
        provider_account_id = request.data.get("provider_account_id")
        if not provider_account_id:
            return Response(
                {"error": "provider_account_id is required"}, status=status.HTTP_400_BAD_REQUEST
            )

        try:
            provider_account = PaymentProviderAccount.objects.select_related("component").get(
                id=provider_account_id, is_active=True
            )
        except (PaymentProviderAccount.DoesNotExist, ValueError, TypeError):
            return Response(
                {"error": "Payment provider not found"}, status=status.HTTP_404_NOT_FOUND
            )

        from .provider_base import is_subscription_supported

        slug = provider_account.component.slug if provider_account.component else ""

        # A provider that isn't subscription-capable, or hasn't shipped a setup
        # handler, degrades gracefully — the storefront falls back to saved
        # tokens. No gateway is ever named here.
        if not is_subscription_supported(provider_account):
            return Response({"supported": False, "provider_key": slug})

        manager = SubscriptionManager(provider_account)
        if not manager.supports_reusable_setup():
            return Response({"supported": False, "provider_key": slug})

        try:
            client_params = manager.begin_customer_setup(request.user)
        except NotImplementedError:
            return Response({"supported": False, "provider_key": slug})
        except Exception:
            logger.exception("begin_setup failed for provider %s", slug)
            return _unexpected_error()

        bundle = _build_client_setup_bundle(provider_account)
        return Response(
            {
                "supported": True,
                "provider_account_id": str(provider_account.id),
                "client_params": client_params,
                **bundle,
            }
        )

    def perform_destroy(self, instance):
        """Delete payment token - check for active subscriptions first"""
        # Check if token is used by active subscriptions
        active_subs = CustomerSubscription.objects.filter(
            payment_token=instance, status__in=["trial", "active", "past_due", "paused"]
        ).exists()

        if active_subs:
            raise serializers.ValidationError(
                "Cannot delete payment token - it's being used by active subscriptions"
            )

        # Delete token at provider
        from .provider_base import get_provider

        provider = get_provider(instance.provider_account)
        provider.delete_payment_token(instance.gateway_token_id)

        # Delete local record
        instance.delete()


@extend_schema_view(
    list=extend_schema(
        tags=["Subscriptions"],
        summary=_("List customer subscriptions"),
        description=_("""Get all subscriptions for the authenticated user.

        **Filtering**: Supports filtering by status.

        **Use Case**: Show user's active and past subscriptions in their account dashboard.

        **Security**: Requires authentication. Users can only see their own subscriptions."""),
        parameters=[
            OpenApiParameter(
                name="status",
                type=str,
                location=OpenApiParameter.QUERY,
                description=_(
                    "Filter by status (trial, active, past_due, paused, canceled, expired)"
                ),
                required=False,
            ),
        ],
    ),
    retrieve=extend_schema(
        tags=["Subscriptions"],
        summary=_("Get subscription details"),
        description=_("""Get detailed information about a specific subscription.

        **Security**: Requires authentication. Users can only access their own subscriptions."""),
    ),
    create=extend_schema(
        tags=["Subscriptions"],
        summary=_("Create subscription (not available)"),
        description=_("""Always refused with 403 and the code `subscription_requires_checkout`.

        A subscription starts through checkout: add the product to the cart as a
        subscription line (`is_subscription`, `subscription_plan_id`, `pricing_tier_id`),
        attach a saved payment token to the line, and pay for the order. The subscription
        starts when the order is paid, and then appears in this list.

        Up to 1.9.1 this endpoint started a subscription without taking any payment.

        **Security**: Requires authentication."""),
        request=None,
        responses={
            401: OpenApiResponse(description=_("Authentication required")),
            403: OpenApiResponse(
                description=_(
                    "Always: subscriptions start through checkout. Body: "
                    "{success: false, code: 'subscription_requires_checkout', message, error}"
                )
            ),
        },
        deprecated=True,
    ),
)
class CustomerSubscriptionViewSet(HeadlessAPIMixin, viewsets.ModelViewSet):
    """
    ViewSet for customer subscriptions.

    Lets customers view and manage their own subscriptions. Creating one is refused:
    subscriptions start through checkout.
    """

    serializer_class = CustomerSubscriptionSerializer
    lookup_field = "subscription_id"
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ["get", "post"]  # Read, plus actions (POST); create is refused

    def get_queryset(self):
        """Filter subscriptions to current user"""
        queryset = (
            CustomerSubscription.objects.filter(user=self.request.user)
            .select_related(
                "plan", "payment_provider_account", "payment_token", "product", "variant"
            )
            .prefetch_related("plan__pricing_tiers")
            .annotate(
                total_paid_amount=Coalesce(
                    Sum(
                        "billing_logs__total_amount",
                        filter=Q(billing_logs__status="successful"),
                    ),
                    Decimal("0.00"),
                    output_field=DecimalField(max_digits=12, decimal_places=2),
                )
            )
        )

        # Filter by status if provided
        status_filter = self.request.query_params.get("status")
        if status_filter:
            queryset = queryset.filter(status=status_filter)

        return queryset

    def create(self, request, *args, **kwargs):
        """Refuse: a subscription starts when the checkout order for it is paid.

        Starting one here took no payment: no order, so no tax, invoice or refund
        either, and a paid membership came with it. Checkout records the subscription
        on the order (subscriptions.order_subscriptions) and starts it once paid.
        """
        message = str(
            _(
                "Subscriptions start through checkout. Add the product to your cart as a "
                "subscription and pay for the order."
            )
        )
        return Response(
            {
                "success": False,
                "code": "subscription_requires_checkout",
                "message": message,
                "error": message,
            },
            status=status.HTTP_403_FORBIDDEN,
        )

    @extend_schema(
        tags=["Subscriptions"],
        summary=_("Cancel subscription"),
        description=_("""Cancel a subscription.

        **Options**:
        - `immediately`: If true, cancel immediately; otherwise cancel at period end
        - `reason`: Optional cancellation reason for analytics

        **Use Case**: Allow users to cancel their subscription from account settings.

        **Security**: Requires authentication. Users can only cancel their own subscriptions."""),
        request=CancelSubscriptionSerializer,
        responses={
            200: OpenApiResponse(
                description=_("Subscription canceled successfully"),
                response=CustomerSubscriptionSerializer,
            ),
            400: OpenApiResponse(description=_("Cannot cancel subscription")),
            404: OpenApiResponse(description=_("Subscription not found")),
        },
    )
    @action(detail=True, methods=["post"])
    def cancel(self, request, subscription_id=None):
        """Cancel subscription"""
        subscription = self.get_object()

        serializer = CancelSubscriptionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            manager = SubscriptionManager(subscription.payment_provider_account)
            updated_subscription = manager.cancel_subscription(
                subscription=subscription,
                immediately=serializer.validated_data.get("immediately", False),
                reason=serializer.validated_data.get("reason", ""),
            )

            output_serializer = CustomerSubscriptionSerializer(updated_subscription)
            return Response(output_serializer.data)

        except ValueError as e:
            # Our own refusal (not active, held for review, ...): its message is for them
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.exception(f"Failed to cancel subscription: {str(e)}")
            return _unexpected_error()

    @extend_schema(
        tags=["Subscriptions"],
        summary=_("Pause subscription"),
        description=_("""Pause a subscription temporarily.

        **Options**:
        - `reason`: Optional pause reason
        - `auto_resume_date`: Optional date to automatically resume

        **Use Case**: Allow users to pause subscription during vacation or temporary inactivity.

        **Security**: Requires authentication. Users can only pause their own subscriptions."""),
        request=PauseSubscriptionSerializer,
        responses={
            200: OpenApiResponse(
                description=_("Subscription paused successfully"),
                response=CustomerSubscriptionSerializer,
            ),
            400: OpenApiResponse(description=_("Cannot pause subscription")),
            404: OpenApiResponse(description=_("Subscription not found")),
        },
    )
    @action(detail=True, methods=["post"])
    def pause(self, request, subscription_id=None):
        """Pause subscription"""
        subscription = self.get_object()

        serializer = PauseSubscriptionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            manager = SubscriptionManager(subscription.payment_provider_account)
            updated_subscription = manager.pause_subscription(
                subscription=subscription,
                reason=serializer.validated_data.get("reason", ""),
                auto_resume_date=serializer.validated_data.get("auto_resume_date"),
            )

            output_serializer = CustomerSubscriptionSerializer(updated_subscription)
            return Response(output_serializer.data)

        except ValueError as e:
            # Our own refusal (not active, held for review, ...): its message is for them
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.exception(f"Failed to pause subscription: {str(e)}")
            return _unexpected_error()

    @extend_schema(
        tags=["Subscriptions"],
        summary=_("Resume subscription"),
        description=_("""Resume a paused subscription.

        **Use Case**: Allow users to resume paused subscription.

        **Security**: Requires authentication. Users can only resume their own subscriptions."""),
        responses={
            200: OpenApiResponse(
                description=_("Subscription resumed successfully"),
                response=CustomerSubscriptionSerializer,
            ),
            400: OpenApiResponse(description=_("Cannot resume subscription")),
            404: OpenApiResponse(description=_("Subscription not found")),
        },
    )
    @action(detail=True, methods=["post"])
    def resume(self, request, subscription_id=None):
        """Resume paused subscription"""
        subscription = self.get_object()

        try:
            manager = SubscriptionManager(subscription.payment_provider_account)
            updated_subscription = manager.resume_subscription(subscription)

            output_serializer = CustomerSubscriptionSerializer(updated_subscription)
            return Response(output_serializer.data)

        except ValueError as e:
            # Our own refusal (not active, held for review, ...): its message is for them
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.exception(f"Failed to resume subscription: {str(e)}")
            return _unexpected_error()

    @extend_schema(
        tags=["Subscriptions"],
        summary=_("Update payment method"),
        description=_("""Update subscription payment method.

        **Required Field**:
        - `payment_token_id`: UUID of new payment token

        **Use Case**: Allow users to change credit card used for subscription.

        **Security**: Requires authentication. Users can only update their own subscriptions."""),
        request=UpdatePaymentMethodSerializer,
        responses={
            200: OpenApiResponse(
                description=_("Payment method updated successfully"),
                response=CustomerSubscriptionSerializer,
            ),
            400: OpenApiResponse(description=_("Invalid payment token")),
            404: OpenApiResponse(description=_("Subscription not found")),
        },
    )
    @action(detail=True, methods=["post"])
    def update_payment_method(self, request, subscription_id=None):
        """Update subscription payment method"""
        subscription = self.get_object()

        serializer = UpdatePaymentMethodSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)

        try:
            new_token = PaymentToken.objects.get(
                token_id=serializer.validated_data["payment_token_id"], user=request.user
            )

            manager = SubscriptionManager(subscription.payment_provider_account)
            updated_subscription = manager.update_payment_method(
                subscription=subscription, payment_token=new_token
            )

            output_serializer = CustomerSubscriptionSerializer(updated_subscription)
            return Response(output_serializer.data)

        except PaymentToken.DoesNotExist:
            return Response({"error": "Payment token not found"}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as e:
            # Our own refusal (not active, held for review, ...): its message is for them
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.exception(f"Failed to update payment method: {str(e)}")
            return _unexpected_error()

    @extend_schema(
        tags=["Subscriptions"],
        summary=_("Get billing history"),
        description=_("""Get billing history for a subscription.

        Shows all billing attempts, successful and failed, with retry information.

        **Use Case**: Display subscription billing history to users.

        **Security**: Requires authentication. Users can only view their own subscription history."""),
        responses={
            200: OpenApiResponse(
                description=_("Billing history retrieved successfully"),
                response=BillingCycleLogSerializer(many=True),
            ),
            404: OpenApiResponse(description=_("Subscription not found")),
        },
    )
    @action(detail=True, methods=["get"])
    def billing_history(self, request, subscription_id=None):
        """Get billing history for subscription"""
        subscription = self.get_object()

        logs = subscription.billing_logs.all().order_by("-billing_date")

        serializer = BillingCycleLogSerializer(logs, many=True)
        return Response(serializer.data)

    @extend_schema(
        tags=["Subscriptions"],
        summary=_("Change subscription plan"),
        description=_("""Change the subscription to a different plan.

        **Required Fields**:
        - `new_plan_id`: UUID of the new subscription plan
        - `new_tier_id`: UUID of the new pricing tier

        **Optional Fields**:
        - `mode`: 'auto' (default, uses plan-configured behavior), 'immediate', or 'at_renewal'

        **Behavior**:
        - **Upgrades**: By default applied immediately with prorated charge
        - **Downgrades**: By default deferred to next renewal with prorated credit
        - The `mode` parameter overrides plan-configured behavior
        - **Trials**: an upgrade during a trial is always scheduled for the next renewal,
          where it is charged (platform-billed subscriptions)
        - **Another billing period** (e.g. monthly to yearly): starts at the next renewal;
          `mode=immediate` is refused (400)
        - **Provider-billed (native) subscriptions**: changes apply right away;
          `mode=at_renewal` is refused (400)
        - Proration covers every seat (quantity)

        **Restrictions**: the new plan must be active, public, and offered with the
        subscription's product; otherwise 400.

        **Security**: Requires authentication. Users can only change their own subscriptions."""),
        request=ChangePlanSerializer,
        responses={
            200: OpenApiResponse(
                description=_("Plan changed or scheduled successfully"),
                response=CustomerSubscriptionSerializer,
            ),
            400: OpenApiResponse(description=_("Cannot change plan")),
            404: OpenApiResponse(description=_("Subscription not found")),
        },
    )
    @action(detail=True, methods=["post"])
    def change_plan(self, request, subscription_id=None):
        """Change subscription plan (upgrade/downgrade)"""
        subscription = self.get_object()

        serializer = ChangePlanSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            from .models import PlanPricingTier

            new_plan = SubscriptionPlan.objects.get(
                plan_id=serializer.validated_data["new_plan_id"]
            )
            new_tier = PlanPricingTier.objects.get(tier_id=serializer.validated_data["new_tier_id"])

            manager = SubscriptionManager(subscription.payment_provider_account)
            updated_subscription = manager.change_plan(
                subscription=subscription,
                new_plan=new_plan,
                new_tier=new_tier,
                mode=serializer.validated_data.get("mode", "auto"),
                # Customers only move to plans the store shows them; staff who manage
                # payments see the others in the plan list too
                unlisted_ok=staff_has_category(request.user, "payments", level="full"),
            )

            output_serializer = CustomerSubscriptionSerializer(updated_subscription)
            return Response(output_serializer.data)

        except SubscriptionPlan.DoesNotExist:
            return Response(
                {"error": "Subscription plan not found"}, status=status.HTTP_404_NOT_FOUND
            )
        except PlanPricingTier.DoesNotExist:
            return Response({"error": "Pricing tier not found"}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.exception(f"Failed to change plan: {str(e)}")
            return _unexpected_error()

    @extend_schema(
        tags=["Subscriptions"],
        summary=_("Cancel scheduled plan change"),
        description=_("""Cancel a pending scheduled plan change.

        If a plan change is scheduled for the next billing cycle, this action
        cancels it and keeps the current plan. Refused (400) while a payment priced for
        the change is still being confirmed (no outcome yet); after a refused payment it
        can be cancelled, and the retry is charged at the current plan.

        **Use Case**: User changed their mind about a deferred plan change.

        **Security**: Requires authentication. Users can only modify their own subscriptions."""),
        request=CancelScheduledChangeSerializer,
        responses={
            200: OpenApiResponse(
                description=_("Scheduled change canceled"), response=CustomerSubscriptionSerializer
            ),
            400: OpenApiResponse(
                description=_(
                    "No scheduled change to cancel, or a payment for it is still being confirmed"
                )
            ),
            404: OpenApiResponse(description=_("Subscription not found")),
        },
    )
    @action(detail=True, methods=["post"])
    def cancel_scheduled_change(self, request, subscription_id=None):
        """Cancel a scheduled plan change"""
        subscription = self.get_object()

        if not subscription.has_scheduled_plan_change():
            return Response(
                {"error": "No scheduled plan change to cancel"}, status=status.HTTP_400_BAD_REQUEST
            )

        try:
            subscription.cancel_scheduled_plan_change()
        except ValueError as e:
            # A charge priced for the change has no outcome yet
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        output_serializer = CustomerSubscriptionSerializer(subscription)
        return Response(output_serializer.data)

    @extend_schema(
        tags=["Subscriptions"],
        summary=_("Reactivate canceled subscription"),
        description=_("""Reactivate a previously canceled subscription within the reactivation window.

        **Optional Fields**:
        - `payment_token_id`: UUID of payment token (uses existing if not provided)

        **Behavior**:
        - While its next charge is not due yet and no charge is unpaid: carries on where it
          was (period or trial). Nothing is charged and no new period starts; billing
          resumes when it was due.
        - Otherwise (a charge is due, as at the end of a period or a trial): the next
          period is charged right away, and the subscription reactivates only if that
          payment succeeds (otherwise 400, and it stays canceled). A billing period whose
          payment already failed cannot be reactivated (400).
        - For native providers: creates a new provider subscription, billed by the provider
        - Requires the reactivation deadline to not have passed
        - `payment_token_id` must be one of the customer's tokens for the subscription's
          payment provider

        **Use Case**: Allow customers to resubscribe after canceling, using the same plan and settings.

        **Security**: Requires authentication. Users can only reactivate their own subscriptions."""),
        request=ReactivateSubscriptionSerializer,
        responses={
            200: OpenApiResponse(
                description=_("Subscription reactivated successfully"),
                response=CustomerSubscriptionSerializer,
            ),
            400: OpenApiResponse(description=_("Cannot reactivate subscription")),
            404: OpenApiResponse(description=_("Subscription not found")),
        },
    )
    @action(detail=True, methods=["post"])
    def reactivate(self, request, subscription_id=None):
        """Reactivate a canceled subscription"""
        subscription = self.get_object()

        serializer = ReactivateSubscriptionSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)

        # Resolve payment token if provided
        payment_token = None
        token_id = serializer.validated_data.get("payment_token_id")
        if token_id:
            try:
                payment_token = PaymentToken.objects.get(token_id=token_id, user=request.user)
            except PaymentToken.DoesNotExist:
                return Response(
                    {"error": "Payment token not found"}, status=status.HTTP_404_NOT_FOUND
                )

        try:
            manager = SubscriptionManager(subscription.payment_provider_account)
            updated_subscription = manager.reactivate_subscription(
                subscription=subscription, payment_token=payment_token
            )

            output_serializer = CustomerSubscriptionSerializer(updated_subscription)
            return Response(output_serializer.data)

        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.exception(f"Failed to reactivate subscription: {str(e)}")
            return _unexpected_error()
