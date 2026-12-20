import json
import logging
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from djmoney.models.fields import MoneyField
from djmoney.money import Money

from core.utils.codes import generate_unique_code
from core.utils.countries import country_code

logger = logging.getLogger(__name__)

User = get_user_model()

# An order the customer paid for: it took their money, even if it went back later
PAID_PAYMENT_STATUSES = ("paid", "partially_paid", "partially_refunded", "refunded")

# Payment provider names merchants type that are not the provider's own key or name
PAYMENT_METHOD_ALIASES = {"paypal": "paypal checkout"}

# Restrictions about who the customer is, rather than about the order
CUSTOMER_RESTRICTIONS = ("user_group", "user_email_domain")

GIFT_CARD_VALUE_REFUSAL = _(
    "This gift card code can't be used at checkout. Please contact the store about its balance."
)

# Why a voucher is refused when the reason would tell something about someone:
# whether an email address has paid here, or how often a code was used with it
NOT_FOR_THIS_ORDER = _("This voucher can't be used on this order.")


def store_now():
    """The date and time where the store is, in the time zone set in Site Settings."""
    from zoneinfo import ZoneInfo

    from core.models import SiteSettings

    try:
        zone = ZoneInfo(SiteSettings.get_settings().default_timezone or "UTC")
    except (KeyError, ValueError):
        zone = ZoneInfo("UTC")
    return timezone.localtime(timezone.now(), zone)


def payment_method_names(provider_account=None, method_type=""):
    """
    Every name a payment-method restriction may give for how an order is paid.

    The provider's key ("paypal_checkout"), its name ("PayPal Checkout") and the
    store's own name for the connection, plus the type of payment when one is
    known after paying ("card").
    """
    names = [method_type]
    if provider_account is not None:
        component = provider_account.component
        names += [component.slug, component.name, provider_account.display_name]
    return [name for name in names if name]


def _payment_method_key(value) -> str:
    """Compare loosely: "PayPal Checkout", "paypal_checkout" and "paypal" are one provider."""
    key = " ".join(str(value or "").lower().replace("_", " ").replace("-", " ").split())
    return PAYMENT_METHOD_ALIASES.get(key, key)


def payment_method_matches(value, names) -> bool:
    """
    Say whether a payment-method restriction value names one of ``names``.

    The one comparison for payment methods: checkout uses it on the names of the
    provider paying, and the admin warning on the names of every provider the
    store has, so the two can't disagree.
    """
    return _payment_method_key(value) in {_payment_method_key(name) for name in names if name}


def _signed_in_account(user) -> bool:
    """A customer's own account: signed in, not the guest record checkout makes."""
    return bool(
        user is not None
        and getattr(user, "is_authenticated", False)
        and not str(getattr(user, "username", "")).startswith("guest_")
    )


def _email_is_theirs(user) -> bool:
    """
    Whether a user's email is proven to be theirs: an account's confirmed address,
    or the guest record's own, which is nothing but that address.
    """
    if not _signed_in_account(user):
        return user is not None and str(getattr(user, "username", "")).startswith("guest_")
    from accounts.services.email_ownership import owns_email

    return owns_email(user)


def _verified_emails(user) -> list[str]:
    """The addresses an account has verified, none for a guest."""
    if not _signed_in_account(user):
        return []
    from allauth.account.models import EmailAddress

    return list(
        EmailAddress.objects.filter(user=user, verified=True).values_list("email", flat=True)
    )


WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def parse_restriction_values(raw) -> list[str]:
    """The values of a restriction: a JSON list, or comma-separated. Always text, never empty."""
    text = str(raw or "")
    if text.lstrip().startswith("["):
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            parsed = None
        if isinstance(parsed, list):
            return [
                str(value).strip()
                for value in parsed
                if not isinstance(value, dict | list) and str(value).strip()
            ]
    return [value.strip() for value in text.split(",") if value.strip()]


def _time_window(value):
    """The (start, end) of "09:00-17:00", or None when it isn't one."""
    from datetime import time

    parts = value.split("-")
    if len(parts) != 2:
        return None
    try:
        start_h, start_m = map(int, parts[0].strip().split(":"))
        end_h, end_m = map(int, parts[1].strip().split(":"))
        return time(start_h, start_m), time(end_h, end_m)
    except (TypeError, ValueError):
        return None


def validate_restriction_value(restriction_type, raw):
    """
    Refuse a restriction value checkout could not read.

    Raises:
        ValidationError: on the restriction_value field, saying what is wrong.
    """
    from django.core.exceptions import ValidationError

    def refuse(message):
        raise ValidationError({"restriction_value": message})

    text = str(raw or "").strip()
    if text.startswith("["):
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            parsed = None
        if not isinstance(parsed, list) or any(isinstance(v, dict | list) for v in parsed):
            refuse(_("Write the values as a JSON list of text, or separate them with commas."))
    values = parse_restriction_values(text)
    if not values:
        refuse(_("Give at least one value."))
    if restriction_type == "time_of_day":
        bad = [value for value in values if _time_window(value) is None]
        if bad:
            refuse(_("Write each time as 09:00-17:00: %(values)s") % {"values": ", ".join(bad)})
    elif restriction_type == "day_of_week":
        bad = [value for value in values if value.lower() not in WEEKDAYS]
        if bad:
            refuse(_("Not a day of the week: %(values)s") % {"values": ", ".join(bad)})
    elif restriction_type == "shipping_country":
        bad = [value for value in values if not country_code(value)]
        if bad:
            refuse(_("Not a country: %(values)s") % {"values": ", ".join(bad)})


class VoucherCode(models.Model):
    """
    Main voucher/coupon model supporting discounts and gift cards
    """

    DISCOUNT_TYPES = [
        ("percentage", _("Percentage Discount")),
        ("fixed", _("Fixed Amount Discount")),
        ("gift_card", _("Gift Card Value")),
    ]

    APPLICATION_SCOPES = [
        ("cart", _("Entire Cart")),
        ("products", _("Specific Products")),
        ("categories", _("Specific Categories")),
    ]

    # Basic voucher information
    code = models.CharField(max_length=50, unique=True, db_index=True)
    name = models.CharField(max_length=200, help_text=_("Internal name for this voucher"))
    description = models.TextField(blank=True, help_text=_("Description shown to customers"))

    # Import tracking
    external_id = models.CharField(
        max_length=100,
        blank=True,
        db_index=True,
        help_text=_("Original coupon ID from source platform"),
    )

    # Revenue attribution: tie a code to a campaign (e.g. an influencer or
    # partner code) so redeeming it credits that campaign in the attribution
    # engine, even when link-based tracking never fired.
    attribution_campaign = models.ForeignKey(
        "attribution.Campaign",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="voucher_codes",
        verbose_name=_("attribution campaign"),
        help_text=_("Redeeming this code credits this campaign in revenue attribution."),
    )
    migration_job = models.ForeignKey(
        "migration.MigrationJob",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="imported_coupons",
        help_text=_("Migration job that imported this coupon"),
    )

    # Discount configuration
    discount_type = models.CharField(max_length=20, choices=DISCOUNT_TYPES, default="percentage")
    discount_value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        help_text=_("Percentage (0-100) or fixed amount"),
    )

    # For percentage discounts
    max_discount_amount = MoneyField(
        max_digits=10,
        decimal_places=2,
        default_currency="USD",
        null=True,
        blank=True,
        help_text=_("Maximum discount amount for percentage vouchers"),
    )

    # Application scope
    application_scope = models.CharField(
        max_length=20,
        choices=APPLICATION_SCOPES,
        default="cart",
        help_text=_("What this voucher applies to"),
    )

    # Expiry settings
    start_date = models.DateTimeField(default=timezone.now)
    end_date = models.DateTimeField(null=True, blank=True, help_text=_("Leave blank for no expiry"))
    days_valid = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text=_("Number of days valid from creation date (overrides end_date)"),
    )

    # Usage limits
    max_uses_total = models.PositiveIntegerField(
        null=True, blank=True, help_text=_("Total number of times this voucher can be used")
    )
    max_uses_per_customer = models.PositiveIntegerField(
        null=True, blank=True, help_text=_("Max uses per customer (0 = unlimited)")
    )
    current_uses = models.PositiveIntegerField(default=0)

    # Restrictions and rules
    min_order_value = MoneyField(
        max_digits=10,
        decimal_places=2,
        default_currency="USD",
        null=True,
        blank=True,
        help_text=_("Minimum cart value to apply voucher"),
    )

    exclude_sale_items = models.BooleanField(
        default=False, help_text=_("Cannot be used on items already on sale")
    )

    cannot_combine_with_other_vouchers = models.BooleanField(
        default=False, help_text=_("Cannot be used with other vouchers")
    )

    cannot_combine_with_sale_items = models.BooleanField(
        default=False, help_text=_("Cannot be used if cart contains sale items")
    )

    # Customer restrictions
    first_time_customers_only = models.BooleanField(
        default=False, help_text=_("Only for customers with no previous orders")
    )

    # Gift card specific fields
    gift_card_balance = MoneyField(
        max_digits=10,
        decimal_places=2,
        default_currency="USD",
        null=True,
        blank=True,
        help_text=_("Current balance for gift cards"),
    )

    original_gift_card_value = MoneyField(
        max_digits=10,
        decimal_places=2,
        default_currency="USD",
        null=True,
        blank=True,
        help_text=_("Original gift card value"),
    )

    # Issued currency — vouchers and gift cards are only redeemable against
    # carts operating in the currency they were issued in; there is no
    # cross-currency conversion, by design.
    currency = models.CharField(
        max_length=3,
        blank=True,
        verbose_name=_("Issued Currency"),
        help_text=_(
            "Currency this voucher was issued in. It can only be applied to "
            "orders in the same currency."
        ),
    )

    # Admin and status
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="created_vouchers"
    )

    issued_to = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="issued_vouchers",
        verbose_name=_("Issued To"),
        help_text=_(
            "Restrict this code to one customer. Used for codes earned by a "
            "specific person (loyalty redemptions, referral rewards). Leave "
            "blank for a general promotional code."
        ),
    )

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    # Eligible products and categories (for targeted discounts)
    eligible_products = models.ManyToManyField(
        "catalog.Product",
        blank=True,
        help_text=_("Products this voucher applies to (if scope is products)"),
    )
    eligible_categories = models.ManyToManyField(
        "catalog.Category",
        blank=True,
        help_text=_("Categories this voucher applies to (if scope is categories)"),
    )

    class Meta:
        verbose_name = _("Voucher Code")
        verbose_name_plural = _("Voucher Codes")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["code"]),
            models.Index(fields=["is_active", "start_date", "end_date"]),
            models.Index(fields=["discount_type"]),
            models.Index(fields=["application_scope"]),
        ]

    def __str__(self):
        return f"{self.code} - {self.name}"

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = self.generate_unique_code()

        # For gift cards, set discount_value to gift card value
        if self.discount_type == "gift_card" and self.original_gift_card_value:
            self.discount_value = self.original_gift_card_value.amount
            if not self.gift_card_balance:
                self.gift_card_balance = self.original_gift_card_value

        # Derive the issued currency when unset: from the monetary fields if
        # any carry one, else the store default at issuance time.
        if not self.currency:
            for money in (
                self.original_gift_card_value,
                self.min_order_value,
                self.max_discount_amount,
            ):
                if money is not None:
                    self.currency = str(money.currency)
                    break
            else:
                from core.utils import get_default_currency

                self.currency = str(get_default_currency())

        # The issued currency is authoritative for every monetary field
        from djmoney.money import Money as _Money

        for field_name in (
            "max_discount_amount",
            "min_order_value",
            "gift_card_balance",
            "original_gift_card_value",
        ):
            money = getattr(self, field_name)
            if money is not None and str(money.currency) != self.currency:
                setattr(self, field_name, _Money(money.amount, self.currency))

        super().save(*args, **kwargs)

    def generate_unique_code(self, length=8):
        """Generate a unique voucher code"""
        return generate_unique_code(
            exists=lambda code: VoucherCode.objects.filter(code=code).exists(),
            length=length,
        )

    @property
    def is_valid(self):
        """Check if voucher is currently valid"""
        return self.is_usable()

    def is_usable(self, own_uses=0):
        """
        Check if the voucher is currently valid for a cart.

        Args:
            own_uses: Uses held by the cart's own order that is not paid yet. They don't
                count against it. See Cart.voucher_uses_held.
        """
        if self.date_problem() is not None:
            return False

        # Check usage limits
        return not (self.max_uses_total and self.current_uses - own_uses >= self.max_uses_total)

    def date_problem(self):
        """
        Say why this voucher can't be used today, or None when it can.

        Switched off, not started yet, past its end date, or past its days valid.
        """
        if not self.is_active:
            return _("This voucher is no longer active.")

        now = timezone.now()

        # Check start date
        if self.start_date and now < self.start_date:
            return _("This voucher can't be used yet.")

        # Check end date
        if self.end_date and now > self.end_date:
            return _("This voucher has expired.")

        # Check days_valid (days from creation)
        if self.days_valid and self.created_at:
            expiry = self.created_at + timedelta(days=self.days_valid)
            if now > expiry:
                return _("This voucher has expired.")

        return None

    @property
    def is_gift_card(self):
        """Check if this is a gift card"""
        return self.discount_type == "gift_card"

    @property
    def uses_remaining(self):
        """Get number of uses remaining"""
        if not self.max_uses_total:
            return None
        return max(0, self.max_uses_total - self.current_uses)

    @staticmethod
    def _same_customer(user):
        """
        Match rows of this user, and of a guest who ordered with the same email.

        Only for an email that is the customer's: an account's address once they
        have confirmed it, or the guest record's own. Anyone can open an account
        with someone else's address, and must not learn what that person used.
        """
        match = models.Q(user=user)
        if user.email and _email_is_theirs(user):
            match |= models.Q(user__email__iexact=user.email)
        return match

    def count_uses_by(self, user):
        """Count how often this customer has used the code, signed in or as a guest."""
        return self.uses.filter(self._same_customer(user)).count()

    def count_uses_for_order(self, user, email=""):
        """
        Count the uses that stand against an order being placed.

        The customer's own, and every use made with the order's email or the
        account's, confirmed or not: a code used as a guest must not be used again
        by opening an account with the same address. Only checkout and staff ask
        this, and checkout refuses without saying why (see count_uses_by for what a
        customer may be told).
        """
        match = models.Q(user=user) if user is not None else models.Q(pk__in=[])
        for address in {a.lower() for a in (email, getattr(user, "email", "")) if a}:
            match |= models.Q(user__email__iexact=address) | models.Q(order__email__iexact=address)
        return self.uses.filter(match).count()

    def can_be_used_by_customer(
        self,
        user,
        order_total=None,
        context=None,
        own_uses=0,
        cart=None,
        others=None,
        currency=None,
    ):
        """
        Check if customer can use this voucher.

        Args:
            user: The user attempting to use the voucher
            order_total: Optional Money object for min_order_value check, when there is no cart
            context: What is known about the order, see check_rules
            own_uses: See is_usable
            cart: The cart it would go on, see check_rules
            others: The vouchers it would be combined with, see check_rules
            currency: The order's currency when there is no cart, see check_rules

        Returns:
            tuple: (bool, str) - (can_use, message)
        """
        if not self.is_usable(own_uses):
            return False, _("Voucher is not valid")

        reason = self.check_rules(
            cart=cart,
            customer=user,
            context=context,
            order_total=order_total,
            others=others,
            currency=currency,
        )
        if reason:
            return False, reason

        # Check per-customer usage limit. Only meaningful for an identified
        # customer — VoucherUsage rows for guests carry user=None, so counting
        # them would pool every guest together. Checkout counts again, guests
        # included, when the use is recorded.
        is_identified = bool(user is not None and getattr(user, "is_authenticated", False))
        if self.max_uses_per_customer and is_identified:
            if self.count_uses_by(user) - own_uses >= self.max_uses_per_customer:
                return False, _("You have reached the usage limit for this voucher")

        return True, _("Valid")

    def check_rules(
        self,
        cart=None,
        customer=None,
        context=None,
        others=None,
        order_total=None,
        check_customer=True,
        currency=None,
        placed_order=None,
    ):
        """
        Say why this voucher can't be used on an order, or None when it can.

        Every rule except whether it is still valid and how often it has been used:
        the currency it was issued in, who it was issued to, first orders only, the
        minimum order, combining with other vouchers or with sale items, and the
        restrictions set in the admin. Applying a voucher, changing the cart and
        placing the order all ask this, so a cart can't keep a voucher it no longer
        qualifies for.

        A restriction is checked only when what it needs is known: the shipping
        country, the payment method or the email. Until then it is skipped. Placing
        the order passes all of them, so nothing is skipped there.

        Args:
            cart: The cart it goes on. Gives the currency, the total and the sale items.
            customer: The user, or None or an anonymous user for a guest. A guest
                fails the rules that need to know who they are.
            context: What is known about the order: "shipping_country",
                "payment_method" (a name or a list of names, see
                payment_method_names), "email", and "customer_known" once who the
                customer is can no longer change (see VoucherRestriction.can_evaluate).
            others: The vouchers it would be combined with. Defaults to the others on
                the cart.
            order_total: Money to hold against the minimum order when there is no cart.
            check_customer: False to leave out the rules about who the customer is.
                Nothing about that changes when a cart changes.
            currency: The order's currency when there is no cart (staff editing an
                order). The cart's otherwise.
            placed_order: The order being placed, when it exists already. It does not
                make its own customer a returning one (the till makes its orders paid).
        """
        ctx = dict(context or {})
        identified = bool(customer is not None and getattr(customer, "is_authenticated", False))

        # A "Gift Card Value" voucher is not stored value: its balance was never
        # debited, it came off gift cards in the cart too, and nothing gave it back
        # on a refund, so one code paid for any number of orders. Gift cards are sold
        # and redeemed as gift cards (catalog.GiftCard). See the command
        # find_gift_card_value_vouchers to find any still issued.
        if self.discount_type == "gift_card":
            return GIFT_CARD_VALUE_REFUSAL

        # Vouchers and gift cards are only redeemable in the currency they
        # were issued in — no cross-currency conversion, by design.
        if cart is not None:
            currency = str(cart.effective_currency)
        if currency and self.currency and self.currency != str(currency):
            return _("This voucher can only be used for orders in %(currency)s.") % {
                "currency": self.currency
            }

        if check_customer:
            # A code earned by a specific customer (loyalty redemption, referral
            # reward) must not be usable by whoever else learns the string —
            # max_uses_total=1 alone would make it first-come-first-served, so
            # the earner can lose their own reward.
            if self.issued_to_id is not None and (
                not identified or customer.pk != self.issued_to_id
            ):
                return _("This voucher was issued to a different customer")

            if self.first_time_customers_only:
                if ctx.get("customer_known"):
                    # Placing the order (or staff editing one): the account and the
                    # order's email. Refused without saying why, so placing an order
                    # can't be used to learn whether an address has paid here.
                    if self._has_paid_order(
                        customer if identified else None, ctx.get("email"), exclude=placed_order
                    ):
                        return NOT_FOR_THIS_ORDER
                elif identified and self._has_paid_order(
                    customer, None, by_email=False, exclude=placed_order
                ):
                    # Before that, only the signed-in account's own orders: never an
                    # email typed at checkout, which anyone can type.
                    return _("This voucher is only for first-time customers")

        # The goods the voucher could take something off: not gift cards, which are
        # money, and not sale items when it leaves those out
        total = cart.voucher_goods_total(self) if cart is not None else order_total
        if total is not None and self.min_order_value and total < self.min_order_value:
            from core.utils.currency_helpers import format_money

            return _("This voucher needs a minimum order of %(amount)s.") % {
                "amount": format_money(
                    self.min_order_value.amount, str(self.min_order_value.currency)
                )
            }

        if others is None:
            others = (
                [applied.voucher for applied in cart.applied_vouchers.select_related("voucher")]
                if cart is not None
                else []
            )
        others = [other for other in others if other.pk != self.pk]
        if others and self.cannot_combine_with_other_vouchers:
            return _("This voucher cannot be combined with other vouchers")
        for other in others:
            if other.cannot_combine_with_other_vouchers:
                return _("This voucher cannot be combined with %(code)s.") % {"code": other.code}

        if cart is not None and self.cannot_combine_with_sale_items:
            if any(item.savings > Money(0, item.savings.currency) for item in cart.items.all()):
                return _("This voucher cannot be used with sale items")

        if check_customer:
            ctx.setdefault("user", customer if identified else None)
        else:
            ctx.pop("user", None)
            ctx.pop("email", None)
            ctx.pop("customer_known", None)
        for restriction in self.restrictions.all():
            if not check_customer and restriction.restriction_type in CUSTOMER_RESTRICTIONS:
                continue
            try:
                passes = not restriction.can_evaluate(ctx) or restriction.evaluate(ctx)
            except Exception:
                # A value saved before it was checked: refuse this voucher, never
                # fail the cart or the sign-in it is checked on
                logger.exception(
                    "Voucher %s restriction %s could not be checked", self.code, restriction.pk
                )
                passes = False
            if not passes:
                return restriction.refusal(ctx)

        return None

    @staticmethod
    def _has_paid_order(user, email, by_email=True, exclude=None):
        """
        Whether this customer, or anyone ordering with this email, has paid for an order.

        ``by_email=False`` looks at the account's own orders only.
        ``exclude``: an order not to count, the one being placed.
        """
        from orders.models import Order

        matches = []
        emails = (
            {address.lower() for address in (email, getattr(user, "email", "")) if address}
            if by_email
            else set()
        )
        if user is not None:
            matches.append(models.Q(user=user))
        for address in emails:
            matches.append(models.Q(user__email__iexact=address) | models.Q(email__iexact=address))
        if not matches:
            return False
        match = matches[0]
        for other in matches[1:]:
            match |= other
        orders = Order.objects.filter(match, payment_status__in=PAID_PAYMENT_STATUSES)
        if exclude is not None:
            orders = orders.exclude(pk=exclude.pk)
        return orders.exists()

    def calculate_discount(self, cart_total, eligible_amount=None, own_uses=0):
        """Calculate discount amount for given cart total. ``own_uses``: see is_usable."""
        if not self.is_usable(own_uses):
            return Decimal("0.00")

        # Use eligible amount if provided (for product/category specific discounts)
        base_amount = eligible_amount if eligible_amount is not None else cart_total

        if self.discount_type == "percentage":
            discount = base_amount * (self.discount_value / 100)
            # Apply max discount limit if set
            if self.max_discount_amount:
                discount = min(discount, self.max_discount_amount)
            return discount

        elif self.discount_type == "fixed":
            # Fixed discount cannot exceed the base amount
            fixed_discount = Money(self.discount_value, base_amount.currency)
            return min(fixed_discount, base_amount)

        elif self.discount_type == "gift_card":
            # Never more than the balance, nor than the goods it may come off: the
            # eligible amount leaves out gift cards. (check_rules refuses this type.)
            if self.gift_card_balance:
                return min(self.gift_card_balance, base_amount)
            return Money(0, cart_total.currency)

        from core.utils import get_default_currency

        return Money(0, cart_total.currency if cart_total else get_default_currency())


class VoucherUsage(models.Model):
    """
    Track individual voucher uses
    """

    voucher = models.ForeignKey(VoucherCode, on_delete=models.CASCADE, related_name="uses")
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    order = models.ForeignKey("orders.Order", on_delete=models.CASCADE, null=True, blank=True)

    # Usage details
    discount_amount = MoneyField(max_digits=10, decimal_places=2, default_currency="USD")
    cart_total = MoneyField(max_digits=10, decimal_places=2, default_currency="USD")

    # Session tracking for guest users
    session_key = models.CharField(max_length=255, null=True, blank=True)

    used_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Voucher Usage")
        verbose_name_plural = _("Voucher Usages")
        ordering = ["-used_at"]
        indexes = [
            models.Index(fields=["voucher", "-used_at"]),
            models.Index(fields=["user", "-used_at"]),
            models.Index(fields=["order"]),
        ]

    def __str__(self):
        user_info = self.user.username if self.user else f"Guest ({self.session_key[:8]})"
        return f"{self.voucher.code} used by {user_info}"


class VoucherRestriction(models.Model):
    """
    Advanced voucher restrictions and rules
    """

    RESTRICTION_TYPES = [
        ("user_group", _("Specific User Groups")),
        ("user_email_domain", _("Email Domain")),
        ("shipping_country", _("Shipping Country")),
        ("payment_method", _("Payment Method")),
        ("day_of_week", _("Day of Week")),
        ("time_of_day", _("Time of Day")),
    ]

    voucher = models.ForeignKey(VoucherCode, on_delete=models.CASCADE, related_name="restrictions")
    restriction_type = models.CharField(max_length=30, choices=RESTRICTION_TYPES)
    restriction_value = models.TextField(help_text=_("JSON or comma-separated values"))
    is_inclusive = models.BooleanField(
        default=True, help_text=_("True = must match, False = must not match")
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Voucher Restriction")
        verbose_name_plural = _("Voucher Restrictions")
        indexes = [
            models.Index(fields=["voucher", "restriction_type"]),
        ]

    def __str__(self):
        return f"{self.voucher.code} - {self.restriction_type}"

    def values(self) -> list[str]:
        """The values the merchant gave: a JSON list, or comma-separated. Always text."""
        return parse_restriction_values(self.restriction_value)

    def clean(self):
        super().clean()
        validate_restriction_value(self.restriction_type, self.restriction_value)

    def can_evaluate(self, context) -> bool:
        """
        Say whether ``context`` holds what this restriction is checked against.

        The day and time are always known. The rest come with the order: who the
        customer is, the shipping country and the payment method. Once the order
        is known in full ("customer_known" in the context: placing it, or staff
        editing one) who the customer is is known too, even when it is nobody: a
        guest or an order without an account fails a restriction to some groups.
        """
        if self.restriction_type in ("day_of_week", "time_of_day"):
            return True
        user = context.get("user")
        identified = bool(user is not None and getattr(user, "is_authenticated", False))
        known = identified or bool(context.get("customer_known"))
        if self.restriction_type == "user_group":
            return known
        if self.restriction_type == "user_email_domain":
            # Needs a signed-in account; without one it fails, and says so
            return True
        return context.get(self.restriction_type) is not None

    def refusal(self, context=None):
        """What a customer is told when this restriction keeps a voucher off their order."""
        if self.restriction_type == "user_email_domain" and self.is_inclusive:
            if not _signed_in_account((context or {}).get("user")):
                return _("Sign in to use this voucher.")
        if self.restriction_type == "shipping_country":
            return _("This voucher cannot be used due to restrictions on the delivery country.")
        if self.restriction_type == "payment_method":
            return _("This voucher cannot be used due to restrictions on the payment method.")
        if self.restriction_type in ("day_of_week", "time_of_day"):
            return _("This voucher cannot be used due to restrictions on the day or time.")
        return _("This voucher cannot be used due to restrictions on who can use it.")

    def evaluate(self, context):
        """
        Evaluate this restriction against the given context.

        Args:
            context: dict with keys like 'user', 'email', 'shipping_country',
                     'payment_method' (a name or a list of names),
                     'current_time', 'current_day'. The day and time default to the
                     store's, in the time zone set in Site Settings.

        Returns:
            bool: True if the restriction passes (voucher can be used)
        """
        values = self.values()
        match = False

        if self.restriction_type == "user_group":
            # Only a customer's own account is in a group. The guest record checkout
            # finds by email belongs to whoever types that email.
            user = context.get("user")
            if _signed_in_account(user):
                user_groups = set(user.groups.values_list("name", flat=True))
                match = bool(user_groups & set(values))

        elif self.restriction_type == "user_email_domain":
            # Only a verified address proves someone is at a domain: anyone can type
            # one at checkout or put one on an account. So "only these domains" is met
            # only by a signed-in account with a verified address there. "Not these
            # domains" bars any address the customer has given, verified or not.
            user = context.get("user")
            emails = set(_verified_emails(user))
            if not self.is_inclusive:
                emails |= {getattr(user, "email", "") if user else "", context.get("email") or ""}
            domains = {v.lower() for v in values}
            match = any(email.split("@")[-1].lower() in domains for email in emails if email)

        elif self.restriction_type == "shipping_country":
            # A country may be stored or typed as a code or as a name
            country = country_code(context.get("shipping_country"))
            if not country:
                # Not a country this can recognise: refused whichever way the rule
                # goes, or "USA" would pass a rule barring the US
                return False
            match = country in {country_code(v) for v in values}

        elif self.restriction_type == "payment_method":
            # The names of how the order is paid; see payment_method_names
            methods = context.get("payment_method") or ""
            if isinstance(methods, str):
                methods = [methods]
            match = any(payment_method_matches(value, methods) for value in values)

        elif self.restriction_type == "day_of_week":
            # The store's day, not the server's
            current_day = context.get("current_day") or store_now().strftime("%A")
            match = current_day.lower() in [v.lower() for v in values]

        elif self.restriction_type == "time_of_day":
            # The store's clock, not the server's: "09:00-17:00" means opening hours
            current_time = context.get("current_time") or store_now().time()
            for value in values:
                window = _time_window(value)
                if window and window[0] <= current_time <= window[1]:
                    match = True
                    break

        # is_inclusive=True means must match; is_inclusive=False means must NOT match
        return match if self.is_inclusive else not match


class GiftCard(models.Model):
    """
    Voucher-based gift card model (extends VoucherCode system).

    NOTE: The primary gift card system used in checkout, admin, POS, and
    email delivery is catalog.GiftCard. This model wraps VoucherCode for
    voucher-based gift card codes created via the admin voucher interface.
    See catalog/models.py GiftCard for the active implementation used
    in the main checkout and purchase flows.
    """

    GIFT_CARD_STATUS = [
        ("active", _("Active")),
        ("redeemed", _("Fully Redeemed")),
        ("expired", _("Expired")),
        ("cancelled", _("Cancelled")),
    ]

    # Links to voucher code
    voucher = models.OneToOneField(VoucherCode, on_delete=models.CASCADE, related_name="gift_card")

    # Gift card specific information
    recipient_email = models.EmailField(blank=True)
    recipient_name = models.CharField(max_length=200, blank=True)
    sender_name = models.CharField(max_length=200, blank=True)
    message = models.TextField(blank=True, help_text=_("Personal message from sender"))

    # Delivery options
    send_immediately = models.BooleanField(default=True)
    delivery_date = models.DateTimeField(null=True, blank=True)
    is_delivered = models.BooleanField(default=False)
    delivered_at = models.DateTimeField(null=True, blank=True)

    # Purchase information
    purchased_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="purchased_gift_cards"
    )
    purchase_order = models.ForeignKey(
        "orders.Order", on_delete=models.SET_NULL, null=True, blank=True
    )

    status = models.CharField(max_length=20, choices=GIFT_CARD_STATUS, default="active")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Gift Card")
        verbose_name_plural = _("Gift Cards")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["recipient_email"]),
            models.Index(fields=["status"]),
            models.Index(fields=["delivery_date"]),
        ]

    def __str__(self):
        return f"Gift Card {self.voucher.code} - ${self.voucher.original_gift_card_value}"

    @property
    def balance(self):
        """Get current gift card balance"""
        return self.voucher.gift_card_balance

    @property
    def original_value(self):
        """Get original gift card value"""
        return self.voucher.original_gift_card_value

    def redeem_amount(self, amount):
        """Redeem a specific amount from gift card"""
        if self.balance and amount <= self.balance.amount:
            new_balance = self.balance.amount - amount
            self.voucher.gift_card_balance = Money(new_balance, self.balance.currency)
            self.voucher.save()

            if new_balance == 0:
                self.status = "redeemed"
                self.save()

            return True
        return False


class AppliedVoucher(models.Model):
    """
    Track vouchers applied to carts or orders.
    Used for cart-level voucher tracking during checkout,
    and for admin-side voucher application to existing orders.
    """

    cart = models.ForeignKey(
        "cart.Cart",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="applied_vouchers",
    )
    order = models.ForeignKey(
        "orders.Order",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="applied_vouchers",
    )
    voucher = models.ForeignKey(VoucherCode, on_delete=models.CASCADE)

    # Calculated discount at time of application
    discount_amount = MoneyField(max_digits=10, decimal_places=2, default_currency="USD")

    applied_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Applied Voucher")
        verbose_name_plural = _("Applied Vouchers")
        ordering = ["-applied_at"]
        indexes = [
            models.Index(fields=["cart"]),
            models.Index(fields=["order"]),
            models.Index(fields=["voucher"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["cart", "voucher"],
                condition=models.Q(cart__isnull=False),
                name="unique_voucher_per_cart",
            ),
            models.UniqueConstraint(
                fields=["order", "voucher"],
                condition=models.Q(order__isnull=False),
                name="unique_voucher_per_order",
            ),
        ]

    def __str__(self):
        target = "cart" if self.cart_id else "order" if self.order_id else "unknown"
        return f"{self.voucher.code} applied to {target}"
