"""
Payment-method restrictions that can never match at checkout.

Checkout checks a voucher's payment-method restriction against the payment
provider the order is paid with: its key, its name, or the store's name for the
connection. A value naming a type of payment ("card", "apple_pay",
"bank_transfer") is only known after paying, so it matches nothing there. An
"only these methods" restriction with such a value refuses the voucher at every
checkout, and a "not these methods" one bars nothing.

This finds them, with the same comparison checkout uses
(``vouchers.models.payment_method_matches``), so the warning and checkout agree.
"""

from dataclasses import dataclass

from vouchers.models import VoucherRestriction, payment_method_matches, payment_method_names


@dataclass(frozen=True)
class UnmatchableRestriction:
    restriction: VoucherRestriction
    # The values that match no provider
    values: list[str]
    # Whether another value matches one. The values are alternatives, so the
    # restriction still works through it and only these values are ignored.
    others_match: bool = False

    @property
    def voucher(self):
        return self.restriction.voucher


def store_payment_method_names() -> list[str]:
    """
    Every name checkout can match a payment-method restriction against in this store.

    Only connections checkout can pay with: a switched-off or disconnected one is
    never the provider paying, so its names match nothing at checkout.
    """
    from payment_providers.models import PaymentProviderAccount

    names = []
    for account in PaymentProviderAccount.taking_payments().select_related("component"):
        names += payment_method_names(account)
    return names


def provider_names() -> list[str]:
    """The names of the payment providers checkout can use, to suggest instead."""
    from payment_providers.models import PaymentProviderAccount

    return sorted(
        set(
            PaymentProviderAccount.taking_payments()
            .exclude(component__name="")
            .values_list("component__name", flat=True)
        )
    )


def find_unmatchable_payment_restrictions(vouchers=None) -> list[UnmatchableRestriction]:
    """
    List the payment-method restrictions with values no payment provider in the store matches.

    Args:
        vouchers: VoucherCode queryset to look in. Defaults to every voucher.
    """
    restrictions = VoucherRestriction.objects.filter(
        restriction_type="payment_method"
    ).select_related("voucher")
    if vouchers is not None:
        restrictions = restrictions.filter(voucher__in=vouchers)

    names = store_payment_method_names()
    found = []
    for restriction in restrictions.order_by("voucher__code", "pk"):
        given = [str(value) for value in restriction.values() if str(value).strip()]
        values = [value for value in given if not payment_method_matches(value, names)]
        if values:
            found.append(
                UnmatchableRestriction(
                    restriction=restriction,
                    values=values,
                    others_match=len(values) < len(given),
                )
            )
    return found


def describe(found: UnmatchableRestriction) -> str:
    """What a merchant is told about one of them."""
    from django.utils.translation import gettext as _

    values = ", ".join(f'"{value}"' for value in found.values)
    if found.others_match:
        message = _(
            "Voucher %(code)s: %(values)s in its payment-method restriction matches no "
            "payment provider the store takes payments with, and is ignored at checkout."
        )
    elif found.restriction.is_inclusive:
        message = _(
            "Voucher %(code)s is refused at checkout: its payment-method restriction "
            "%(values)s matches no payment provider the store takes payments with."
        )
    else:
        message = _(
            "Voucher %(code)s: its payment-method restriction %(values)s matches no "
            "payment provider the store takes payments with, so it bars nothing."
        )
    message %= {"code": found.voucher.code, "values": values}
    names = provider_names()
    if names:
        return (
            message
            + " "
            + _("Use the provider's name, such as %(names)s.") % {"names": ", ".join(names)}
        )
    return message + " " + _("Use the provider's name, such as Stripe or PayPal Checkout.")
