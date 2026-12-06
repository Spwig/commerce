"""
Membership models.

A "membership" is a merchant-assigned *access grant* that can unlock
members-only pricing and gate what the public can see or buy. It is distinct
from the loyalty program (a spend-earned points ledger): membership is
granted (by an admin, an invite, an approved request, or a paid subscription),
not earned by spend.

Access is always *derived* from the grant's current ``status`` + ``expires_at``
(+ linked subscription for paid tiers) — never from a denormalized boolean —
so a lapsed subscription can never leave a stale "member" flag unlocking prices.
"""

import secrets
import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from djmoney.models.fields import MoneyField

from core.models import SoftDeleteModel


class MembershipTier(SoftDeleteModel):
    """A merchant-defined membership group with its own pricing and gate policy.

    Defines how much members of this tier pay (percentage off or an explicit
    price list) and the default visibility/purchase gates applied to products
    for non-members. Distinct from an analytics ``CustomerSegment`` (auto
    computed) — a tier is assigned, not inferred.
    """

    PRICING_NONE = "none"
    PRICING_PERCENTAGE = "percentage_off"
    PRICING_PRICE_LIST = "price_list"
    PRICING_MODES = [
        (PRICING_NONE, _("No member pricing")),
        (PRICING_PERCENTAGE, _("Percentage off regular price")),
        (PRICING_PRICE_LIST, _("Per-product price list")),
    ]

    id = models.BigAutoField(primary_key=True)
    uuid = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True,
        db_index=True,
        help_text=_("External reference UUID for API access"),
    )

    name = models.CharField(
        _("Name"), max_length=100, help_text=_("Tier name (e.g. 'Trade', 'VIP')")
    )
    slug = models.SlugField(
        _("Slug"), max_length=100, unique=True, help_text=_("URL-friendly identifier")
    )
    description = models.TextField(_("Description"), blank=True)

    # Resolver precedence when a customer qualifies for several tiers:
    # highest rank wins (deterministic "best benefit").
    rank = models.IntegerField(
        _("Rank"),
        default=0,
        db_index=True,
        help_text=_("Higher rank wins when a customer holds multiple active grants"),
    )
    icon = models.CharField(
        _("Icon"),
        max_length=50,
        blank=True,
        help_text=_("Font Awesome icon class (e.g. 'fa-crown')"),
    )
    color = models.CharField(
        _("Color"),
        max_length=7,
        blank=True,
        help_text=_("Hex colour for the tier badge (e.g. '#C9A227')"),
    )

    is_enabled = models.BooleanField(
        _("Enabled"), default=True, db_index=True, help_text=_("Whether this tier is active")
    )

    # --- Pricing policy (store the rule; the price is derived by the resolver) ---
    pricing_mode = models.CharField(
        _("Pricing mode"), max_length=20, choices=PRICING_MODES, default=PRICING_NONE
    )
    discount_percentage = models.DecimalField(
        _("Discount percentage"),
        max_digits=5,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text=_(
            "Percentage off the regular price (used when pricing mode is 'percentage off')"
        ),
    )

    # Gating is configured per product (ProductMembershipPolicy) or store-wide
    # (SiteSettings.membership_default_mode) and keyed to a required tier — not by
    # per-tier default toggles — so a tier carries no gate-default fields.

    # --- Paid membership (optional; reuses the subscriptions engine) ---
    is_paid = models.BooleanField(
        _("Paid membership"),
        default=False,
        help_text=_("Membership is sold as a recurring subscription"),
    )
    subscription_plan = models.ForeignKey(
        "subscriptions.SubscriptionPlan",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="membership_tiers",
        verbose_name=_("Subscription plan"),
        help_text=_("Plan customers subscribe to in order to join this tier"),
    )

    # --- Joining & invite policy ---
    requires_approval = models.BooleanField(
        _("Requires approval to join"),
        default=False,
        help_text=_(
            "When set, customers can't join directly — they request access and an admin "
            "approves. Free tiers without this are joined instantly."
        ),
    )
    member_invite_quota = models.PositiveIntegerField(
        _("Member invite quota"),
        default=0,
        help_text=_(
            "How many pending invites a member of this tier may issue (0 disables member invites)"
        ),
    )
    member_invites_require_approval = models.BooleanField(
        _("Member invites require approval"),
        default=False,
        help_text=_("Whether an accepted member-to-member invite still needs admin approval"),
    )

    # Convenience alignment with a loyalty tier (never a dependency).
    loyalty_tier = models.ForeignKey(
        "loyalty.LoyaltyTier",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="membership_tiers",
        verbose_name=_("Linked loyalty tier"),
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Membership Tier")
        verbose_name_plural = _("Membership Tiers")
        ordering = ["-rank", "name"]
        indexes = [
            models.Index(fields=["is_enabled", "rank"]),
            models.Index(fields=["slug"]),
        ]

    def __str__(self):
        return self.name

    def clean(self):
        """A subscription plan may back at most one paid tier.

        Otherwise a subscriber to the shared plan would be granted an ambiguous
        tier (the sync picks highest-rank), silently over- or under-granting.
        """
        super().clean()
        if self.is_paid and self.subscription_plan_id:
            from django.core.exceptions import ValidationError

            clash = (
                MembershipTier.objects.filter(
                    subscription_plan_id=self.subscription_plan_id, is_paid=True
                )
                .exclude(pk=self.pk)
                .exists()
            )
            if clash:
                raise ValidationError(
                    {"subscription_plan": _("This plan already backs another paid tier.")}
                )


class Membership(models.Model):
    """A customer's membership grant.

    Tracks one grant per customer through an explicit lifecycle. Active-member
    status and member pricing are always derived from this record's state, never
    from a cached flag, so upgrades and lapses cannot drift out of sync.
    """

    STATUS_FREE = "free"
    STATUS_PENDING = "pending"
    STATUS_ACTIVE = "active"
    STATUS_EXPIRED = "expired"
    STATUS_CANCELLED = "cancelled"
    STATUS_CHOICES = [
        (STATUS_FREE, _("Free")),
        (STATUS_PENDING, _("Pending")),
        (STATUS_ACTIVE, _("Active")),
        (STATUS_EXPIRED, _("Expired")),
        (STATUS_CANCELLED, _("Cancelled")),
    ]

    SOURCE_ADMIN = "admin"
    SOURCE_SELF_SERVE = "self_serve"
    SOURCE_INVITE = "invite"
    SOURCE_CONVERTED = "converted"
    SOURCE_SUBSCRIPTION = "subscription"
    SOURCE_CHOICES = [
        (SOURCE_ADMIN, _("Admin")),
        (SOURCE_SELF_SERVE, _("Self-serve")),
        (SOURCE_INVITE, _("Invite")),
        (SOURCE_CONVERTED, _("Converted")),
        (SOURCE_SUBSCRIPTION, _("Subscription")),
    ]

    id = models.BigAutoField(primary_key=True)
    uuid = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True,
        db_index=True,
        help_text=_("External reference UUID for API access"),
    )

    customer = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="membership",
        verbose_name=_("Customer"),
    )
    tier = models.ForeignKey(
        MembershipTier,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="memberships",
        verbose_name=_("Tier"),
    )

    status = models.CharField(
        _("Status"), max_length=20, choices=STATUS_CHOICES, default=STATUS_FREE, db_index=True
    )
    source = models.CharField(
        _("Source"), max_length=20, choices=SOURCE_CHOICES, default=SOURCE_ADMIN
    )

    enrolled_at = models.DateTimeField(_("Enrolled at"), default=timezone.now)
    activated_at = models.DateTimeField(_("Activated at"), null=True, blank=True)
    expires_at = models.DateTimeField(
        _("Expires at"),
        null=True,
        blank=True,
        help_text=_("Null means the membership never expires"),
    )
    cancelled_at = models.DateTimeField(_("Cancelled at"), null=True, blank=True)

    # Paid grants derive expiry from the linked subscription (never denormalized).
    subscription = models.ForeignKey(
        "subscriptions.CustomerSubscription",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="memberships",
        verbose_name=_("Subscription"),
    )
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="membership_invitees",
        verbose_name=_("Invited by"),
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Membership")
        verbose_name_plural = _("Memberships")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "tier"]),
            models.Index(fields=["customer", "status"]),
            models.Index(fields=["expires_at"]),
        ]

    def __str__(self):
        name = self.customer.get_full_name() or self.customer.get_username()
        tier = self.tier.name if self.tier else _("No tier")
        return f"{name} — {tier} ({self.get_status_display()})"

    @property
    def is_active_member(self):
        """Derive active-member status from current state — the single source of truth.

        A grant is active only when its status is ``active`` and it has not
        passed its expiry. Reads never trust a stored flag.
        """
        if self.status != self.STATUS_ACTIVE:
            return False
        return self.expires_at is None or self.expires_at > timezone.now()


class MemberProductPrice(models.Model):
    """An explicit per-product (or per-variant) member price for a ``price_list`` tier.

    Used only by tiers whose ``pricing_mode`` is ``price_list``; ``percentage_off``
    tiers derive the member price and never touch this table. The shopper pays
    ``min(public_sale_price, member_price)`` so the member is never worse off.
    """

    id = models.BigAutoField(primary_key=True)
    tier = models.ForeignKey(
        MembershipTier,
        on_delete=models.CASCADE,
        related_name="product_prices",
        verbose_name=_("Tier"),
    )
    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.CASCADE,
        related_name="member_prices",
        verbose_name=_("Product"),
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="member_prices",
        verbose_name=_("Variant"),
        help_text=_("Leave blank to price the product; set to price a specific variant"),
    )
    member_price = MoneyField(
        _("Member price"),
        max_digits=12,
        decimal_places=2,
        default_currency=None,
    )
    is_active = models.BooleanField(_("Active"), default=True, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Member Product Price")
        verbose_name_plural = _("Member Product Prices")
        constraints = [
            models.UniqueConstraint(
                fields=["tier", "product", "variant"], name="uniq_member_price_tier_product_variant"
            )
        ]
        indexes = [
            models.Index(fields=["tier", "product", "is_active"]),
        ]

    def __str__(self):
        target = self.variant or self.product
        return f"{self.tier.name}: {target} = {self.member_price}"

    def clean(self):
        """Member price must be stored in the store's base currency.

        The per-object resolver converts a price-list amount to the display
        currency, but the SQL list annotation compares raw amounts; constraining
        the stored currency to base keeps list and detail in agreement. Multi-
        currency member price lists are a future enhancement with SQL conversion.
        """
        super().clean()
        if not self.member_price:
            return
        from django.core.exceptions import ValidationError

        from core.models import SiteSettings

        base = str(SiteSettings.get_settings().default_currency)
        if str(self.member_price.currency) != base:
            raise ValidationError(
                {
                    "member_price": _(
                        "Member price must be in the store's base currency (%(currency)s)."
                    )
                    % {"currency": base}
                }
            )


class ProductMembershipPolicy(models.Model):
    """Per-product members-only gate override.

    Kept off the large ``Product`` model as a thin OneToOne. The store-wide
    default lives on ``SiteSettings`` (``membership_default_mode`` /
    ``membership_required_tier``); a product policy whose mode is not ``off``
    overrides that default. The three orthogonal gates are derived from the mode
    by the resolver — the mode is a convenient merchant-facing shorthand, not a
    replacement for the gate booleans.
    """

    MODE_OFF = "off"
    MODE_PRICE_HIDDEN = "price_hidden"
    MODE_PURCHASE_BLOCKED = "purchase_blocked"
    MODE_VIEW_BLOCKED = "view_blocked"
    MODE_CHOICES = [
        (MODE_OFF, _("Open to everyone")),
        (MODE_PRICE_HIDDEN, _("Hide price from non-members")),
        (MODE_PURCHASE_BLOCKED, _("Show price, block purchase by non-members")),
        (MODE_VIEW_BLOCKED, _("Hide product entirely from non-members")),
    ]

    id = models.BigAutoField(primary_key=True)
    product = models.OneToOneField(
        "catalog.Product",
        on_delete=models.CASCADE,
        related_name="membership_policy",
        verbose_name=_("Product"),
    )
    members_only_mode = models.CharField(
        _("Members-only mode"), max_length=20, choices=MODE_CHOICES, default=MODE_OFF, db_index=True
    )
    required_tier = models.ForeignKey(
        MembershipTier,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="gated_products",
        verbose_name=_("Required tier"),
        help_text=_("Leave blank to allow any active member; set to require a specific tier"),
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Product Membership Policy")
        verbose_name_plural = _("Product Membership Policies")

    def __str__(self):
        return f"{self.product}: {self.get_members_only_mode_display()}"


class MembershipInvitation(models.Model):
    """An invitation to join a membership tier, by email + single-use token.

    Mirrors the staff-invitation pattern: a signed, expiring, single-use token
    delivered by email. An admin can invite anyone; a member can invite others
    when their tier allows it (``member_invite_quota``), tracked via
    ``invite_source``. Accepting grants the tier (or lands a request for
    approval when the tier requires it).
    """

    SOURCE_ADMIN = "admin"
    SOURCE_MEMBER = "member"
    SOURCE_CHOICES = [
        (SOURCE_ADMIN, _("Admin")),
        (SOURCE_MEMBER, _("Member")),
    ]

    id = models.BigAutoField(primary_key=True)
    email = models.EmailField(_("Email"), help_text=_("Who the invitation is for"))
    first_name = models.CharField(_("First name"), max_length=150, blank=True)
    last_name = models.CharField(_("Last name"), max_length=150, blank=True)
    tier = models.ForeignKey(
        MembershipTier,
        on_delete=models.CASCADE,
        related_name="invitations",
        verbose_name=_("Tier"),
    )
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sent_membership_invitations",
        verbose_name=_("Invited by"),
    )
    invite_source = models.CharField(
        _("Source"), max_length=10, choices=SOURCE_CHOICES, default=SOURCE_ADMIN
    )
    token = models.CharField(_("Token"), max_length=64, unique=True, db_index=True)

    is_accepted = models.BooleanField(_("Accepted"), default=False)
    accepted_at = models.DateTimeField(_("Accepted at"), null=True, blank=True)
    expires_at = models.DateTimeField(_("Expires at"))

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Membership Invitation")
        verbose_name_plural = _("Membership Invitations")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["email", "is_accepted"]),
            models.Index(fields=["token"]),
            models.Index(fields=["invited_by", "is_accepted"]),
        ]

    def __str__(self):
        return f"Invitation for {self.email} → {self.tier}"

    @property
    def is_expired(self):
        return timezone.now() > self.expires_at

    @property
    def is_valid(self):
        return not self.is_expired and not self.is_accepted

    @classmethod
    def generate_token(cls):
        return secrets.token_urlsafe(48)


class MembershipRequest(models.Model):
    """A customer's request to join a tier, awaiting admin approval.

    Powers the self-serve "request access" flow and the admin approval queue.
    Approve/reject are guarded transitions (one reviewer wins) that grant the
    membership and notify the customer.
    """

    STATUS_PENDING = "pending"
    STATUS_APPROVED = "approved"
    STATUS_REJECTED = "rejected"
    STATUS_CHOICES = [
        (STATUS_PENDING, _("Pending")),
        (STATUS_APPROVED, _("Approved")),
        (STATUS_REJECTED, _("Rejected")),
    ]

    id = models.BigAutoField(primary_key=True)
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="membership_requests",
        verbose_name=_("Customer"),
    )
    tier = models.ForeignKey(
        MembershipTier,
        on_delete=models.CASCADE,
        related_name="requests",
        verbose_name=_("Tier"),
    )
    status = models.CharField(
        _("Status"), max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True
    )
    note = models.TextField(_("Note"), blank=True, help_text=_("Optional note from the customer"))
    review_note = models.TextField(_("Review note"), blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_membership_requests",
        verbose_name=_("Reviewed by"),
    )
    reviewed_at = models.DateTimeField(_("Reviewed at"), null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Membership Request")
        verbose_name_plural = _("Membership Requests")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "tier"]),
            models.Index(fields=["customer", "status"]),
        ]
        constraints = [
            # At most one pending request per customer per tier (partial unique).
            models.UniqueConstraint(
                fields=["customer", "tier"],
                condition=models.Q(status="pending"),
                name="uniq_pending_membership_request",
            )
        ]

    def __str__(self):
        name = self.customer.get_full_name() or self.customer.get_username()
        return f"{name} → {self.tier} ({self.get_status_display()})"
