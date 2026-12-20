"""
Affiliate payouts: which commissions a payout pays for, and what happens to them
as the payout moves on.

A payout always pays for whole commissions, and its amount is what they come to.
A commission belongs to at most one payout that is pending, processing or
completed (a *claiming* payout). A payout that fails or is cancelled gives its
commissions back to the affiliate's balance, so a later payout can pay them.

Everything that claims commissions locks the affiliate's row first, then the
payout, then the commissions, so that two requests can never pay for the same
commission and the locks are always taken in the same order.

Commissions are valued in the store's base currency (``amount_base``, or
``amount`` where a commission has no base amount), which is the currency
payouts are made in.
"""

import logging
import secrets
from dataclasses import dataclass, field
from decimal import Decimal

from django.db import transaction
from django.db.models import DecimalField, F, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone
from django.utils.translation import gettext as _

logger = logging.getLogger(__name__)

CLAIMING_STATUSES = ("pending", "processing", "completed")
ZERO = Decimal("0.00")
_MONEY = DecimalField(max_digits=12, decimal_places=2)


class PayoutRequestError(Exception):
    """A payout cannot be created. The message is safe to show to the affiliate."""


@dataclass
class Allocation:
    """The commissions that would account for a payout which lists none."""

    payout: object
    commissions: list = field(default_factory=list)
    covered: Decimal = ZERO
    already_linked: Decimal = ZERO

    @property
    def remainder(self):
        """The part of the payout that no whole commission accounts for, those already linked included."""
        return self.payout.amount - self.already_linked - self.covered


def commission_value(commission):
    """What a commission is worth in a payout, in the store's base currency."""
    return commission.amount_base if commission.amount_base is not None else commission.amount


def _total(commissions):
    return sum((commission_value(c) for c in commissions), ZERO)


def _format(amount):
    return f"{amount:.2f}"


def _append_note(existing, line):
    stamp = timezone.now().strftime("%Y-%m-%d %H:%M")
    entry = f"[{stamp}] {line}"
    return f"{existing}\n{entry}" if existing else entry


def _replace_note(payout, note):
    """Set the note the affiliate sees, keeping the one it replaces in the internal notes."""
    note = str(note)
    if payout.notes and payout.notes != note:
        payout.internal_notes = _append_note(payout.internal_notes, f"Note before: {payout.notes}")
    payout.notes = note


def claiming_payouts():
    """Payouts that hold their commissions: pending, processing, completed, or held for review.

    A payout held for review keeps the commissions linked to it, whatever its
    status, until staff have decided what was paid.
    """
    from affiliate.models import Payout

    return Payout.objects.filter(Q(status__in=CLAIMING_STATUSES) | Q(held_for_review=True))


def is_legacy_payout(payout):
    """Whether a payout is from before 1.9.2: it lists no commissions, gave none back, and was never sent under a request id."""
    return (
        not payout.released_commission_ids
        and not payout.provider_request_id
        and not payout.commissions.exists()
    )


def legacy_payouts_filter():
    """The Q matching payouts that ``is_legacy_payout`` accepts."""
    return Q(commissions__isnull=True, released_commission_ids=[], provider_request_id="")


def commission_blocks_deletion(commissions):
    """The commissions among ``commissions`` that must not be deleted: paid, or linked to a payout.

    Deleting one would erase the record of what a payout paid, and break
    total_earned == outstanding + paid.
    """
    return commissions.filter(Q(status="paid") | Q(payouts__isnull=False)).distinct()


def unclaimed_commissions(affiliate):
    """Approved commissions of an affiliate that no claiming payout covers, oldest first."""
    from affiliate.models import Commission

    return (
        Commission.objects.filter(affiliate=affiliate, status="approved")
        .exclude(payouts__in=claiming_payouts())
        .order_by("created_at", "id")
    )


def uncovered_payout_total(affiliate, exclude=None):
    """The money an affiliate's claiming payouts pay beyond the commissions linked to them.

    Payouts requested before 1.9.2 list no commissions at all, and a payout can be
    for more than the whole commissions found for it. That money is already spoken
    for, so it is held back from what the affiliate can still request. ``exclude``
    leaves one payout out of the sum.
    """
    # Held payouts count; one whose unmatched part staff settled does not.
    payouts = claiming_payouts().filter(affiliate=affiliate, remainder_settled=False)
    if exclude is not None:
        payouts = payouts.exclude(pk=exclude.pk)
    payouts = payouts.annotate(
        covered=Coalesce(
            Sum(Coalesce("commissions__amount_base", "commissions__amount")),
            Value(ZERO),
            output_field=_MONEY,
        )
    ).filter(amount__gt=F("covered"))
    return sum((p.amount - p.covered for p in payouts), ZERO)


def available_for_payout(affiliate):
    """What an affiliate can request now: their unclaimed approved commissions, less money already spoken for."""
    unclaimed = unclaimed_commissions(affiliate).aggregate(
        total=Coalesce(Sum(Coalesce("amount_base", "amount")), Value(ZERO), output_field=_MONEY)
    )["total"]
    return max(unclaimed - uncovered_payout_total(affiliate), ZERO)


def minimum_payout_for(affiliate):
    """The lowest minimum payout of the programs an affiliate is approved for, or 0."""
    minimums = list(
        affiliate.programs.filter(affiliateprogrammembership__status="approved").values_list(
            "minimum_payout", flat=True
        )
    )
    return min(minimums) if minimums else ZERO


def _pick_oldest_first(commissions, limit):
    """Whole commissions, oldest first, each taken if it still fits within ``limit``."""
    chosen, total = [], ZERO
    for commission in commissions:
        value = commission_value(commission)
        if total + value <= limit:
            chosen.append(commission)
            total += value
    return chosen, total


def _lock_affiliate(affiliate_id):
    from affiliate.models import Affiliate

    # NO KEY UPDATE: serialises payout requests without blocking checkout from
    # inserting a new commission that references the affiliate.
    return Affiliate.objects.select_for_update(no_key=True).get(pk=affiliate_id)


def _choose_commissions(candidates, budget, *, amount, minimum):
    """The oldest candidates that fit within ``amount`` and ``budget``, and their total.

    Raises PayoutRequestError when that is nothing, or less than ``minimum``.
    """
    limit = budget if amount is None else min(amount, budget)
    chosen, total = _pick_oldest_first(candidates, limit) if limit > 0 else ([], ZERO)
    if total <= 0:
        if amount is not None and budget > 0:
            raise PayoutRequestError(
                _("No whole commission fits within %(amount)s. Available: %(available)s.")
                % {"amount": _format(amount), "available": _format(budget)}
            )
        raise PayoutRequestError(_("There is nothing available to pay out yet."))
    if total < minimum:
        raise PayoutRequestError(
            _(
                "The commissions that fit come to %(total)s, below the minimum payout "
                "of %(minimum)s."
            )
            % {"total": _format(total), "minimum": _format(minimum)}
        )
    return chosen, total


def preview_payout(affiliate, *, amount=None, minimum=ZERO):
    """The commissions, and their total, that a payout created now would be for.

    Creates nothing. Raises PayoutRequestError as create_payout would.
    """
    # create_payout first links the payouts of releases before 1.9.2 that are still in
    # flight, which holds commissions back; the same linking is done here, then undone.
    with transaction.atomic():
        locked = _lock_affiliate(affiliate.pk)
        link_in_flight_legacy_payouts(locked, source="Payout preview")
        candidates = list(unclaimed_commissions(locked))
        budget = _total(candidates) - uncovered_payout_total(locked)
        result = _choose_commissions(candidates, budget, amount=amount, minimum=minimum)
        transaction.set_rollback(True)
    return result


def create_payout(
    affiliate, *, method, amount=None, minimum=ZERO, notes="", internal_note="", mark_paid=False
):
    """Create a pending payout of an affiliate's approved commissions, whole commissions only, oldest first.

    Takes the oldest unclaimed approved commissions that fit within ``amount`` (all
    of them when ``amount`` is None), links them to the payout and sets its amount
    to what they come to. Raises PayoutRequestError when that is nothing, or less
    than ``minimum``.
    """
    from affiliate.models import Commission, Payout
    from core.utils import get_default_currency

    with transaction.atomic():
        locked = _lock_affiliate(affiliate.pk)
        link_in_flight_legacy_payouts(locked, source="New payout request")
        candidates = list(unclaimed_commissions(locked).select_for_update())
        budget = _total(candidates) - uncovered_payout_total(locked)
        chosen, total = _choose_commissions(candidates, budget, amount=amount, minimum=minimum)

        currency = get_default_currency()
        payout = Payout.objects.create(
            affiliate=locked,
            amount=total,
            currency=currency,
            amount_base=total,
            base_currency=currency,
            method=method,
            status="pending",
            notes=notes,
            internal_notes=_append_note("", internal_note) if internal_note else "",
        )
        payout.commissions.set(chosen)
        if mark_paid:
            Commission.objects.filter(pk__in=[c.pk for c in chosen]).update(
                status="paid", paid_at=timezone.now()
            )
    logger.info(
        "Payout %s created for affiliate %s: %s commission(s), %s",
        payout.pk,
        locked.pk,
        len(chosen),
        _format(total),
    )
    return payout


def request_payout(affiliate, *, method, amount=None):
    """Request a payout of an affiliate's approved commissions, up to ``amount``, whole commissions only.

    The payout is for the oldest unclaimed commissions that fit, so it can be for
    less than ``amount``; leaving ``amount`` out pays out every one of them.
    """
    asked = "everything available" if amount is None else _format(amount)
    return create_payout(
        affiliate,
        method=method,
        amount=amount,
        minimum=minimum_payout_for(affiliate),
        internal_note=f"Requested: {asked}",
    )


def _set_unclaimed_commission_status(commission_id, from_statuses, **changes):
    """Change a commission's status only if it is in ``from_statuses`` and no payout covers it.

    Under the affiliate's lock, as the payout service takes it, and as one
    conditional update, so a payout claiming or paying the commission at the
    same moment is never overwritten. Returns whether it changed.
    """
    from affiliate.models import Commission

    affiliate_id = (
        Commission.objects.filter(pk=commission_id).values_list("affiliate_id", flat=True).first()
    )
    if affiliate_id is None:
        return False
    with transaction.atomic():
        _lock_affiliate(affiliate_id)
        changed = (
            Commission.objects.filter(pk=commission_id, status__in=from_statuses)
            .exclude(payouts__in=claiming_payouts())
            .update(**changes)
        )
    return changed == 1


def approve_commission(commission_id):
    """Approve a pending commission that no payout covers. Returns whether it was approved."""
    return _set_unclaimed_commission_status(
        commission_id, ["pending"], status="approved", approved_at=timezone.now()
    )


def reject_commission(commission_id):
    """Reject a pending or approved commission that no payout covers. Returns whether it was rejected."""
    return _set_unclaimed_commission_status(
        commission_id, ["pending", "approved"], status="rejected"
    )


def legacy_paid_commissions(affiliate):
    """Commissions marked paid with no payout covering them, oldest first.

    The "Mark selected commissions as paid" action of releases before 1.9.2 set
    commissions paid without linking them to a payout. The payout that paid them
    is usually one from then that lists nothing.
    """
    from affiliate.models import Commission

    return (
        Commission.objects.filter(affiliate=affiliate, status="paid")
        .exclude(payouts__in=claiming_payouts())
        .order_by("created_at", "id")
    )


def plan_allocation(payout, exclude=(), limit=None):
    """Find the commissions a payout that lists none most likely paid for.

    Commissions approved by the time the payout was created, whole ones only, up
    to the payout's amount (and ``limit``, if given), leaving out the ids in
    ``exclude``: first those marked paid that no payout covers (the old "Mark as
    paid" action), oldest first, then the unclaimed approved ones, oldest first.
    Whatever they do not cover is the allocation's remainder.

    A commission marked paid before the payout was requested was paid by
    something else, so it is never matched to it: that action stamped the time
    it was used as the commission's paid date. Nor is one staff took out of it.
    """
    exclude = [*exclude, *payout.unlinked_commission_ids]
    approved_by_then = Q(approved_at__lte=payout.created_at) | Q(
        approved_at__isnull=True, created_at__lte=payout.created_at
    )
    candidates = [
        *legacy_paid_commissions(payout.affiliate_id)
        .filter(approved_by_then, paid_at__gte=payout.created_at)
        .exclude(pk__in=list(exclude)),
        *unclaimed_commissions(payout.affiliate_id)
        .filter(approved_by_then)
        .exclude(pk__in=list(exclude)),
    ]
    most = payout.amount if limit is None else max(min(payout.amount, limit), ZERO)
    chosen, covered = _pick_oldest_first(candidates, most)
    already_linked = _total(list(payout.commissions.all())) if payout.pk else ZERO
    return Allocation(
        payout=payout, commissions=chosen, covered=covered, already_linked=already_linked
    )


def settle_older_unlinked_payouts(payout, *, source):
    """Link the affiliate's older completed payouts that list nothing to what they paid, oldest first.

    Completed before 1.9.2, such a payout links nothing, so the commissions it paid
    still look unpaid, and a later payout that lists nothing would take them
    again. One that lists nothing because staff took its commissions out is
    left to staff. The caller holds the affiliate's lock.
    """
    from affiliate.models import Payout

    older = (
        Payout.objects.select_for_update(of=("self",))
        .filter(
            affiliate_id=payout.affiliate_id,
            status="completed",
            created_at__lte=payout.created_at,
            unlinked_commission_ids=[],
        )
        .filter(legacy_payouts_filter())
        .exclude(pk=payout.pk)
        .order_by("created_at", "id")
    )
    for completed in older:
        allocation = plan_allocation(completed)
        if allocation.commissions:
            apply_allocation(allocation, mark_paid=True, source=source)
            completed.save(update_fields=["internal_notes"])


def _plan_unlinked(locked, *, source):
    """Plan a payout that lists nothing, after the older ones that paid commissions are settled.

    Never more than what the affiliate's unclaimed commissions leave once the
    other payouts' uncovered money is held back, so two payouts listing nothing
    cannot both take the same commissions.
    """
    settle_older_unlinked_payouts(locked, source=source)
    unclaimed = _total(list(unclaimed_commissions(locked.affiliate_id))) + _total(
        list(legacy_paid_commissions(locked.affiliate_id))
    )
    budget = unclaimed - uncovered_payout_total(locked.affiliate_id, exclude=locked)
    return plan_allocation(locked, limit=budget)


def link_in_flight_legacy_payouts(affiliate, *, source):
    """Link the affiliate's unfinished payouts that list nothing to the commissions they are paying.

    Payouts requested before 1.9.2 list no commissions, so a new payout would
    otherwise pick the very commissions they are paying: only their amount is
    held back, not which commissions. One that matches a commission marked paid
    by hand is left to staff. The caller holds the affiliate's lock.
    """
    from affiliate.models import Payout

    in_flight = (
        Payout.objects.select_for_update(of=("self",))
        .filter(
            affiliate_id=affiliate.pk,
            status__in=("pending", "processing"),
            held_for_review=False,
            unlinked_commission_ids=[],
        )
        .filter(legacy_payouts_filter())
        .order_by("created_at", "id")
    )
    for payout in in_flight:
        allocation = _plan_unlinked(payout, source=source)
        if allocation.commissions and not any(c.status == "paid" for c in allocation.commissions):
            apply_allocation(allocation, mark_paid=False, source=source)
            payout.save(update_fields=["internal_notes"])


def apply_allocation(allocation, *, mark_paid, source):
    """Link an allocation's commissions to its payout, and mark them paid if the payout is.

    Writes what was done on the payout's internal notes and each commission's notes.
    The payout's internal notes are changed on the instance; the caller saves it.
    """
    from affiliate.models import Commission

    payout = allocation.payout
    ids = [c.pk for c in allocation.commissions]
    if ids:
        payout.commissions.add(*ids)
        now = timezone.now()
        for commission in Commission.objects.select_for_update().filter(pk__in=ids):
            commission.notes = _append_note(
                commission.notes, f"Linked to payout #{payout.pk} by {source}."
            )
            fields = ["notes"]
            if mark_paid and commission.status == "approved":
                commission.status, commission.paid_at = "paid", now
                fields += ["status", "paid_at"]
            commission.save(update_fields=fields)

    listed = ", ".join(f"#{pk}" for pk in ids) or "none"
    line = f"{source}: linked commissions {listed} ({_format(allocation.covered)})."
    if allocation.remainder > 0:
        line += (
            f" {_format(allocation.remainder)} of this payout is not matched by whole"
            " commissions: please review."
        )
        logger.warning(
            "Payout %s: %s is not matched by whole commissions",
            payout.pk,
            _format(allocation.remainder),
        )
    payout.internal_notes = _append_note(payout.internal_notes, line)
    logger.info("Payout %s: %s", payout.pk, line)


def allocate_payout_commissions(payout, *, source):
    """Link the most likely commissions to a completed payout that lists none, and mark them paid.

    Returns the allocation, or None if the payout is not completed, lists
    commissions already, or lists none because staff took them out (it is left
    to staff). A payout no commission can be found for is left as it is, so it
    is listed again for review.
    """
    with transaction.atomic():
        locked = _locked_payout(payout)
        if (
            locked.status != "completed"
            or not is_legacy_payout(locked)
            or locked.unlinked_commission_ids
        ):
            return None
        allocation = plan_allocation(locked)
        if allocation.commissions:
            apply_allocation(allocation, mark_paid=True, source=source)
            locked.save(update_fields=["internal_notes"])
    payout.refresh_from_db()
    return allocation


def release_commissions(payout, reason):
    """Give a payout's commissions back to the affiliate's balance: approved again, and no longer linked to it.

    A commission another claiming payout also covers keeps its status. One whose
    order has been refunded or cancelled since is rejected, as the refund would
    have done had the commission not been marked paid. The payout's internal notes
    record what was given back; the caller saves the payout.
    """
    from affiliate.models import Commission, Payout

    commissions = list(payout.commissions.select_for_update())
    if not commissions:
        return []
    # A commission that a payout reported paid after it was released had given
    # back goes back to that held payout, not to the balance: it may have been
    # paid by it.
    late_paid = {}
    for held in (
        Payout.objects.select_for_update()
        .filter(
            affiliate_id=payout.affiliate_id,
            held_for_review=True,
            status__in=("failed", "cancelled"),
        )
        .exclude(pk=payout.pk)
        .order_by("pk")
    ):
        for commission_id in held.released_commission_ids:
            late_paid.setdefault(commission_id, held)
    for commission in [c for c in commissions if c.pk in late_paid]:
        held = late_paid[commission.pk]
        payout.commissions.remove(commission)
        held.commissions.add(commission)
        held.internal_notes = _append_note(
            held.internal_notes,
            f"Commission #{commission.pk} came back to it from payout #{payout.pk}, which "
            "ended unpaid.",
        )
        held.save(update_fields=["internal_notes"])
    commissions = [c for c in commissions if c.pk not in late_paid]
    if not commissions:
        return []
    ids = sorted(c.pk for c in commissions)
    others = claiming_payouts().exclude(pk=payout.pk)
    reverted = Commission.objects.filter(pk__in=ids, status="paid").exclude(payouts__in=others)
    rejected = list(reverted.filter(_refunded_order()).values_list("pk", flat=True))
    Commission.objects.filter(pk__in=rejected).update(status="rejected", paid_at=None)
    reverted.exclude(pk__in=rejected).update(status="approved", paid_at=None)
    payout.commissions.remove(*commissions)
    payout.released_commission_ids = sorted({*payout.released_commission_ids, *ids})
    listed = ", ".join(f"#{pk}" for pk in ids)
    line = (
        f"{reason}: commissions {listed} ({_format(_total(commissions))}) went back to the"
        " affiliate's balance."
    )
    if rejected:
        line += " Rejected, as their order was refunded: " + ", ".join(f"#{pk}" for pk in rejected)
        line += "."
    payout.internal_notes = _append_note(payout.internal_notes, line)
    logger.info("Payout %s released commissions %s (%s)", payout.pk, listed, reason)
    return commissions


def _refunded_order():
    from affiliate.signals import REVERSING_ORDER_STATUSES, REVERSING_PAYMENT_STATUSES

    return Q(order__status__in=REVERSING_ORDER_STATUSES) | Q(
        order__payment_status__in=REVERSING_PAYMENT_STATUSES
    )


def reconcile_payout(payout, *, source):
    """Make a pending payout match the commissions it pays for, before any money goes out.

    A payout that lists no commissions (requested before 1.9.2) is first linked
    to the ones it most likely pays for. Linked commissions that another
    claiming payout covers, that are no longer approved, or that were marked
    paid but whose order has been refunded since, are unlinked; the amount
    becomes what the rest come to, never more. A payout
    left with nothing to pay is cancelled. The amount never goes up: commissions
    beyond it are given back, and if none fits the payout is held for staff.
    Returns the amount to pay, or None if the payout is not pending, was
    cancelled or is held. Every change is noted.

    Only a payout never sent is changed. One with a provider request id may
    already be with the provider, which would pay the amount it was sent for:
    it is sent again as it is, under the same reference, which tells whether
    the provider has it.
    """
    from affiliate.models import Commission

    with transaction.atomic():
        locked = _locked_payout(payout)
        if locked.status != "pending":
            payout.refresh_from_db()
            return None
        if locked.provider_request_id:
            payout.refresh_from_db()
            return locked.amount
        if is_legacy_payout(locked):
            allocation = _plan_unlinked(locked, source=source)
            already_paid = [c for c in allocation.commissions if c.status == "paid"]
            if already_paid:
                # It matches commissions marked paid by hand before 1.9.2: it may
                # have been paid already, outside Spwig. Staff decide. Nothing
                # is linked, so cancelling it leaves those commissions paid, and
                # completing it links them then.
                locked.held_for_review = True
                locked.internal_notes = _append_note(
                    locked.internal_notes,
                    f"{source}: held. It matches commissions already marked paid "
                    f"({', '.join(f'#{c.pk}' for c in already_paid)}). If it was paid outside "
                    "Spwig, mark it completed; if not, cancel it.",
                )
                locked.save(update_fields=["held_for_review", "internal_notes"])
                payout.refresh_from_db()
                return None
            if allocation.commissions:
                apply_allocation(allocation, mark_paid=False, source=source)

        linked = list(locked.commissions.select_for_update())
        # As in release_commissions: a commission another claiming payout also
        # covers keeps its status; only this payout lets go of it.
        others = claiming_payouts().exclude(pk=locked.pk)
        refunded_paid = set(
            locked.commissions.filter(status="paid")
            .filter(_refunded_order())
            .values_list("pk", flat=True)
        )
        # Covered by another pending, processing, completed or held payout (an
        # older admin edit could link one to two payouts): that payout pays it,
        # so this one lets go of it, leaving its status alone.
        elsewhere = set(
            Commission.objects.filter(pk__in=[c.pk for c in linked], payouts__in=others)
            .values_list("pk", flat=True)
            .distinct()
        )
        if elsewhere:
            shared = [c for c in linked if c.pk in elsewhere]
            locked.commissions.remove(*shared)
            linked = [c for c in linked if c.pk not in elsewhere]
            locked.internal_notes = _append_note(
                locked.internal_notes,
                f"{source}: commissions {', '.join(f'#{c.pk}' for c in shared)} "
                f"({_format(_total(shared))}) dropped, as another payout covers them.",
            )
        dropped = [
            c for c in linked if c.status not in ("approved", "paid") or c.pk in refunded_paid
        ]
        kept = [c for c in linked if c not in dropped]
        if dropped:
            locked.commissions.remove(*dropped)
            if refunded_paid:
                Commission.objects.filter(pk__in=refunded_paid).exclude(payouts__in=others).update(
                    status="rejected", paid_at=None
                )
            listed = ", ".join(f"#{c.pk}" for c in dropped)
            locked.internal_notes = _append_note(
                locked.internal_notes,
                f"{source}: commissions {listed} ({_format(_total(dropped))}) dropped, as they "
                "are no longer approved (refunded or rejected since).",
            )

        total = _total(kept)
        if total > locked.amount:
            # Never more than the amount the payout was made for: keep the whole
            # commissions that fit within it, oldest first, and give the rest back.
            ordered = sorted(kept, key=lambda c: (c.created_at, c.pk))
            within, within_total = _pick_oldest_first(ordered, locked.amount)
            if within_total <= 0:
                locked.internal_notes = _append_note(
                    locked.internal_notes,
                    f"{source}: its commissions come to {_format(total)}, more than its "
                    f"amount of {_format(locked.amount)}, and none fits within that amount. "
                    "Not paid: please review.",
                )
                locked.save(update_fields=["internal_notes"])
                logger.warning("Payout %s held: commissions exceed its amount", locked.pk)
                payout.refresh_from_db()
                return None
            extra = [c for c in kept if c not in within]
            locked.commissions.remove(*extra)
            Commission.objects.filter(pk__in=[c.pk for c in extra], status="paid").exclude(
                payouts__in=others
            ).update(status="approved", paid_at=None)
            listed = ", ".join(f"#{c.pk}" for c in extra)
            locked.internal_notes = _append_note(
                locked.internal_notes,
                f"{source}: commissions {listed} ({_format(_total(extra))}) given back: with "
                f"them it would pay {_format(total)}, more than its amount of "
                f"{_format(locked.amount)}.",
            )
            kept, total = within, within_total
        if total <= 0:
            locked.save(update_fields=["internal_notes"])
            cancel_payout(
                locked,
                notes=_(
                    "Nothing is left to pay: its commissions were already paid, refunded or "
                    "rejected."
                ),
            )
            payout.refresh_from_db()
            return None
        if total != locked.amount:
            locked.internal_notes = _append_note(
                locked.internal_notes,
                f"{source}: amount {_format(locked.amount)} changed to {_format(total)}, "
                "what its commissions come to.",
            )
            locked.amount = total
            if locked.amount_base is not None:
                locked.amount_base = total
        locked.save(update_fields=["amount", "amount_base", "internal_notes"])
    payout.refresh_from_db()
    return payout.amount


# A payout in one of these states has given its commissions back and has no
# money in flight; only such a payout may be deleted.
DELETABLE_STATUSES = ("cancelled", "failed")


def deletable_payouts(payouts):
    """The payouts among ``payouts`` that may be deleted: see payout_can_be_deleted."""
    return payouts.filter(
        status__in=DELETABLE_STATUSES,
        held_for_review=False,
        provider_request_id="",
        provider_reference="",
    )


def payout_can_be_deleted(payout):
    """Whether a payout may be deleted: only once cancelled or failed, held for nothing, and never sent.

    A pending or processing payout may still be paid and holds its commissions,
    and a completed one records money sent. Cancelling gives the commissions
    back, with a note and the affiliate told; deleting would do neither. A payout
    held for review keeps its provider references, released commissions and
    notes until staff have resolved it. One ever sent to a provider is kept, so
    a late report from the provider still finds it.
    """
    return (
        payout.status in DELETABLE_STATUSES
        and not payout.held_for_review
        and not payout.provider_request_id
        and not payout.provider_reference
    )


def needing_provider_check(payouts):
    """The payouts among ``payouts`` held for staff to check with the provider themselves.

    Sent to a provider that never confirmed them, reported paid after they had
    failed or been cancelled, or sharing commissions with such a payout. The
    hourly status sync cannot settle them.
    """
    return payouts.filter(held_for_review=True)


def provider_may_still_pay(payout):
    """Whether a payout provider may still pay a payout that has not ended yet.

    True while the payout is with the provider, or being sent to it, and the
    provider has not reported how it ended; also while a send that may have
    reached the provider is being retried. A payout held for review is for staff
    to decide on.
    """
    if payout.held_for_review:
        return False
    if payout.status == "processing":
        return bool(payout.provider_reference or payout.provider_request_id)
    if payout.status == "pending":
        return bool(payout.provider_request_id)
    return False


def start_processing_by_staff(payout):
    """Staff mark a pending payout as being paid by them, outside any provider.

    Refused for a payout ever sent to a provider (being retried) or held for
    review. Locked, and only the processing fields are saved. Returns whether it
    changed.
    """
    with transaction.atomic():
        locked = _locked_payout(payout)
        if locked.status != "pending" or locked.provider_request_id or locked.held_for_review:
            payout.refresh_from_db()
            return False
        locked.status = "processing"
        locked.processed_at = timezone.now()
        locked.save(update_fields=["status", "processed_at"])
    payout.refresh_from_db()
    return True


def provider_request_id_for(payout):
    """The reference a payout is sent to its provider under: made once, then kept.

    Random, so two stores sending through the same provider account never share
    one. The caller saves the payout.
    """
    if not payout.provider_request_id:
        payout.provider_request_id = f"SPWIG-PAYOUT-{payout.pk}-{secrets.token_hex(6)}"
    return payout.provider_request_id


def hold_payout_for_review(payout, reason):
    """Keep a payout with its provider, noted for staff, when the provider may have taken it unconfirmed.

    It is not failed: that would give its commissions back while the provider
    may still pay it. Returns False if the payout has moved on already.
    """
    with transaction.atomic():
        locked = _locked_payout(payout)
        if locked.status not in ("pending", "processing"):
            payout.refresh_from_db()
            return False
        locked.status = "processing"
        locked.held_for_review = True
        locked.internal_notes = _append_note(
            locked.internal_notes,
            f"The payout provider did not confirm this payout, sent under "
            f"{locked.provider_request_id or 'no reference'}. Check the provider for it before "
            f"cancelling or failing the payout. {reason}",
        )
        locked.save(update_fields=["status", "held_for_review", "internal_notes"])
    logger.error("Payout %s held for review: %s", payout.pk, reason)
    payout.refresh_from_db()
    return True


def hold_after_reversal(payout, reason, provider_response=None, *, report=""):
    """Hold a payout whose money reached the affiliate and was then refunded, reversed or returned.

    Its status and commissions are left as they are, since what the affiliate
    is owed now is for staff to work out. ``report`` is what the provider
    reported (its status for the payout); once staff have resolved a hold, the
    same report again changes nothing, as the provider keeps reporting a
    reversed payout as reversed. Returns whether the payout was held (False if
    it was held already, when the report is noted, or that report was resolved).
    """
    with transaction.atomic():
        locked = _locked_payout(payout)
        if report and report == locked.resolved_report and not locked.held_for_review:
            logger.info("Payout %s: report %r was resolved by staff already", payout.pk, report)
            payout.refresh_from_db()
            return False
        # Recorded even when the provider gave no status: the resolve actions
        # only act on a hold with a recorded reason
        locked.reported_taken_back = report or "reversed"
        locked.save(update_fields=["reported_taken_back"])
        if locked.held_for_review:
            _note_while_held(
                locked,
                f"the payout provider reports the money taken back ({reason})",
                provider_response,
            )
            payout.refresh_from_db()
            return False
        locked.held_for_review = True
        if provider_response:
            locked.provider_response = provider_response
        locked.internal_notes = _append_note(
            locked.internal_notes,
            f"The payout provider reports this payout's money refunded, reversed or returned "
            f"after it was sent ({reason}). Held: its commissions are left as they are; check "
            "what the affiliate kept.",
        )
        locked.save(update_fields=["held_for_review", "provider_response", "internal_notes"])
    logger.error("Payout %s held: money refunded or reversed (%s)", payout.pk, reason)
    payout.refresh_from_db()
    return True


def resolve_completed_review(payout, *, money_returned, by):
    """Staff settle a completed payout held because its money was reported refunded or reversed.

    ``money_returned``: the money came back, so the payout failed after all; its
    commissions go back to the affiliate's balance. Otherwise it was really
    paid and its commissions stay paid. Either way the hold is lifted and who
    decided is noted. Returns whether the payout was resolved (it must be
    completed and held). Money can be confirmed returned only for a hold with a
    recorded reason (money reported taken back); a hold with none, such as a
    replacement held because the payout it replaced was reported paid, can only
    be confirmed paid.
    """
    with transaction.atomic():
        locked = _locked_payout(payout)
        if (
            locked.status != "completed"
            or not locked.held_for_review
            or (money_returned and not locked.reported_taken_back)
        ):
            payout.refresh_from_db()
            return False
        locked.held_for_review = False
        # The provider keeps reporting what staff resolved: the same report again
        # must not hold it again.
        locked.resolved_report, locked.reported_taken_back = locked.reported_taken_back, ""
        if money_returned:
            locked.status = "failed"
            _replace_note(locked, _("The payment was returned."))
            locked.internal_notes = _append_note(
                locked.internal_notes,
                f"{by} confirmed the money came back; its commissions go back to the "
                "affiliate's balance.",
            )
            release_commissions(locked, "Money came back")
        else:
            locked.internal_notes = _append_note(
                locked.internal_notes,
                f"{by} confirmed it was paid; its commissions stay paid.",
            )
        locked.save()
    logger.info(
        "Payout %s review resolved by %s (money returned: %s)", payout.pk, by, money_returned
    )
    payout.refresh_from_db()
    return True


def _hold_paid_after_release(locked, provider_response):
    """Hold a failed or cancelled payout that the provider reports paid after all, and what shares its commissions.

    It gave its commissions back when it failed or was cancelled, so they may be
    in another payout now: completing it would leave them paid twice. The ones
    no other payout holds are linked back to it, so no payout can take them
    while it is held; another payout that has taken some is held too. Staff
    check both. The caller holds the affiliate and payout locks.
    """
    from affiliate.models import Commission, Payout

    released = list(locked.released_commission_ids)
    locked.held_for_review = True
    free = Commission.objects.filter(pk__in=released).exclude(
        payouts__in=claiming_payouts().exclude(pk=locked.pk)
    )
    locked.commissions.add(*free)
    if provider_response:
        locked.provider_response = provider_response
    locked.internal_notes = _append_note(
        locked.internal_notes,
        f"The payout provider reports this payout paid, after it was {locked.status} and gave "
        f"its commissions back ({', '.join(f'#{pk}' for pk in released) or 'none'}). Not "
        "completed: check what the affiliate received.",
    )
    locked.save(update_fields=["held_for_review", "provider_response", "internal_notes"])
    logger.error("Payout %s reported paid after it was %s", locked.pk, locked.status)

    sharing_ids = set(
        Payout.objects.filter(status__in=CLAIMING_STATUSES, commissions__pk__in=released)
        .exclude(pk=locked.pk)
        .values_list("pk", flat=True)
    )
    for other in Payout.objects.select_for_update().filter(pk__in=sharing_ids).order_by("pk"):
        other.held_for_review = True
        other.internal_notes = _append_note(
            other.internal_notes,
            f"Held: it covers commissions that payout #{locked.pk} gave back, and the provider "
            f"reports payout #{locked.pk} paid after all. Check before paying or completing it.",
        )
        other.save(update_fields=["held_for_review", "internal_notes"])
        logger.error("Payout %s held: shares commissions with payout %s", other.pk, locked.pk)


def _locked_payout(payout):
    from affiliate.models import Payout

    _lock_affiliate(payout.affiliate_id)
    return Payout.objects.select_for_update().get(pk=payout.pk)


def commissions_payout_may_have_paid(payout):
    """Approved commissions no payout covers that the unmatched part of a payout may have paid.

    Each was approved by the time the payout was requested and is no more than
    that part, and staff did not take it out of the payout. Settling the part
    would make them requestable, and paid twice if the payout did pay them.
    """
    remainder = payout.amount - _total(list(payout.commissions.all()))
    if remainder <= 0:
        return []
    approved_by_then = Q(approved_at__lte=payout.created_at) | Q(
        approved_at__isnull=True, created_at__lte=payout.created_at
    )
    candidates = (
        unclaimed_commissions(payout.affiliate_id)
        .filter(approved_by_then)
        .exclude(pk__in=payout.unlinked_commission_ids)
    )
    return [c for c in candidates if commission_value(c) <= remainder]


def why_remainder_cannot_be_settled(payout):
    """Why staff cannot settle a payout's unmatched part now, or "" if they can."""
    if payout.status != "completed":
        return _(
            "it is not completed: until it is, what it pays is not known, and its "
            "commissions are linked when it completes."
        )
    if payout.held_for_review:
        return _("it is held for review.")
    remainder = payout.amount - _total(list(payout.commissions.all()))
    if payout.remainder_settled or remainder <= 0:
        return _("it has no unmatched part left to settle.")
    may_have_paid = commissions_payout_may_have_paid(payout)
    if may_have_paid:
        return _(
            "it may have paid commissions %(ids)s, which are still approved. Link them with "
            '"Link the commissions it most likely paid"; if it did not pay one, take that '
            'one out again with the commission\'s "Take out of its completed payout" action, '
            "then settle."
        ) % {"ids": ", ".join(f"#{c.pk}" for c in may_have_paid)}
    return ""


def settle_payout_remainder(payout, *, by):
    """Staff confirm the part of a completed payout that no whole commission accounts for.

    That part is held back from what the affiliate can request until then; once
    settled it no longer is. Only a completed payout that is not held can be
    settled, and only when no approved commission it may have paid is left
    (see ``why_remainder_cannot_be_settled``): settling would make that
    commission requestable again. Returns the part settled, or None if it was
    not settled.
    """
    with transaction.atomic():
        locked = _locked_payout(payout)
        covered = _total(list(locked.commissions.all()))
        remainder = locked.amount - covered
        if why_remainder_cannot_be_settled(locked):
            payout.refresh_from_db()
            return None
        locked.remainder_settled = True
        locked.internal_notes = _append_note(
            locked.internal_notes,
            f"{by} settled the {_format(remainder)} of this payout that no commission accounts "
            "for: it is no longer held back from the affiliate's balance.",
        )
        locked.save(update_fields=["remainder_settled", "internal_notes"])
    logger.info("Payout %s: %s settled %s unmatched", payout.pk, by, _format(remainder))
    payout.refresh_from_db()
    return remainder


def link_commissions_payout_paid(payout, *, by):
    """Staff link a completed payout's unmatched part to the commissions it most likely paid.

    Whole commissions, oldest first, up to that part: those marked paid by hand
    once it was requested, then approved ones no payout covers that were
    approved by then, leaving out any staff took out of it. They are marked
    paid. Returns the allocation, or None if the payout is not completed, is
    held, or has no unmatched part.
    """
    with transaction.atomic():
        locked = _locked_payout(payout)
        remainder = locked.amount - _total(list(locked.commissions.all()))
        if locked.status != "completed" or locked.held_for_review or remainder <= 0:
            payout.refresh_from_db()
            return None
        # Older payouts that list nothing take what they paid first, so this one
        # cannot take their commissions.
        settle_older_unlinked_payouts(locked, source=by)
        allocation = plan_allocation(locked, limit=remainder)
        if allocation.commissions:
            apply_allocation(allocation, mark_paid=True, source=by)
            locked.save(update_fields=["internal_notes"])
    payout.refresh_from_db()
    return allocation


def unlink_commission_from_payout(commission, *, by):
    """Staff take a commission out of the completed payout it was linked to by mistake.

    It becomes approved again, and can be paid by a later payout; one whose order
    has been refunded or cancelled since is rejected instead, as the refund would
    have done had it not been paid. The payout is never matched to it
    automatically again. The payout's part it covered is then held
    back from the affiliate's balance until staff settle it, with any unmatched
    part they settled before: that settlement did not count this part, so it is
    undone. Returns the payout
    it was taken from, or None if it is not in exactly one completed payout (or
    that payout is held).
    """
    from affiliate.models import Commission

    with transaction.atomic():
        _lock_affiliate(commission.affiliate_id)
        locked = Commission.objects.select_for_update().get(pk=commission.pk)
        payouts = list(locked.payouts.select_for_update())
        if len(payouts) != 1 or payouts[0].status != "completed" or payouts[0].held_for_review:
            return None
        payout = payouts[0]
        payout.commissions.remove(locked)
        refunded = Commission.objects.filter(pk=locked.pk).filter(_refunded_order()).exists()
        if refunded:
            locked.status, outcome = "rejected", "Rejected, as its order was refunded or cancelled."
        else:
            locked.status, outcome = "approved", "It is approved again."
        locked.paid_at = None
        locked.notes = _append_note(
            locked.notes, f"{by} took it out of payout #{payout.pk}, linked by mistake. {outcome}"
        )
        locked.save(update_fields=["status", "paid_at", "notes"])
        line = (
            f"{by} took commission #{locked.pk} ({_format(commission_value(locked))}) out of "
            f"this payout, linked by mistake. {outcome}"
        )
        # Recorded, so no automatic matching links it back to this payout.
        payout.unlinked_commission_ids = sorted({*payout.unlinked_commission_ids, locked.pk})
        fields = ["internal_notes", "unlinked_commission_ids"]
        if payout.remainder_settled:
            # Settled for a smaller unmatched part: the whole of it is held back
            # again until staff settle it.
            payout.remainder_settled = False
            fields.append("remainder_settled")
            line += (
                " The unmatched part settled before is held back again, with this "
                "commission's part, until staff settle it."
            )
        payout.internal_notes = _append_note(payout.internal_notes, line)
        payout.save(update_fields=fields)
    logger.info("Commission %s taken out of payout %s by %s", commission.pk, payout.pk, by)
    commission.refresh_from_db()
    return payout


def link_commission_to_payout(commission, *, by):
    """Staff put back a commission they took out of a completed payout, so that payout paid it after all.

    Undoes ``unlink_commission_from_payout``: the commission is marked paid and
    linked to the payout it was taken out of again. Only an approved commission
    no payout covers, whose order was not refunded, and that fits within the
    payout's amount, is linked. Returns the payout, or None if it was not.
    """
    from affiliate.models import Commission, Payout

    with transaction.atomic():
        _lock_affiliate(commission.affiliate_id)
        locked = Commission.objects.select_for_update().get(pk=commission.pk)
        payout = (
            Payout.objects.select_for_update()
            .filter(affiliate_id=locked.affiliate_id, status="completed", held_for_review=False)
            .filter(unlinked_commission_ids__contains=[locked.pk])
            .first()
        )
        if (
            payout is None
            or locked.status != "approved"
            or locked.payouts.filter(pk__in=claiming_payouts()).exists()
            or Commission.objects.filter(pk=locked.pk).filter(_refunded_order()).exists()
        ):
            return None
        room = payout.amount - _total(list(payout.commissions.all()))
        if commission_value(locked) > room:
            return None
        payout.commissions.add(locked)
        locked.status, locked.paid_at = "paid", timezone.now()
        locked.notes = _append_note(locked.notes, f"{by} put it back in payout #{payout.pk}.")
        locked.save(update_fields=["status", "paid_at", "notes"])
        payout.unlinked_commission_ids = [
            i for i in payout.unlinked_commission_ids if i != locked.pk
        ]
        payout.internal_notes = _append_note(
            payout.internal_notes,
            f"{by} put commission #{locked.pk} ({_format(commission_value(locked))}) back in this "
            "payout. It is paid again.",
        )
        payout.save(update_fields=["internal_notes", "unlinked_commission_ids"])
    logger.info("Commission %s linked back to payout %s by %s", commission.pk, payout.pk, by)
    commission.refresh_from_db()
    return payout


def _note_while_held(locked, what, provider_response=None):
    """Record what was reported about a held payout, and keep the hold: only staff lift it."""
    if provider_response:
        locked.provider_response = provider_response
    locked.internal_notes = _append_note(
        locked.internal_notes, f"While held for review: {what}. Left for staff to decide."
    )
    locked.save(update_fields=["provider_response", "internal_notes"])
    logger.warning("Payout %s is held; %s", locked.pk, what)


def complete_payout(
    payout, *, reference="", provider_reference="", provider_response=None, by_staff=False
):
    """Mark a payout completed and the commissions it pays for paid, in one transaction.

    A payout that lists no commissions (requested before 1.9.2) is first linked
    to the commissions it most likely paid for. A payout held for review is
    completed only by staff (``by_staff``); a provider's report of it is noted
    and the hold kept. A failed or cancelled payout reported paid is held, not
    completed. Returns whether the payout was completed.
    """
    with transaction.atomic():
        locked = _locked_payout(payout)
        if locked.status == "completed":
            payout.refresh_from_db()
            return False
        if locked.held_for_review and not by_staff:
            _note_while_held(locked, "the payout provider reports it paid", provider_response)
            payout.refresh_from_db()
            return False
        if (
            by_staff
            and locked.status == "pending"
            and locked.provider_request_id
            and not locked.held_for_review
        ):
            # Being sent again after an error: the provider decides how it ends
            payout.refresh_from_db()
            return False
        if locked.status in ("failed", "cancelled") and not by_staff:
            # Its commissions went back, and may be in another payout by now
            _hold_paid_after_release(locked, provider_response)
            payout.refresh_from_db()
            return False
        now = timezone.now()
        locked.status = "completed"
        locked.held_for_review = False
        locked.completed_at = now
        if reference:
            locked.reference = reference
        if provider_reference:
            locked.provider_reference = provider_reference
        if provider_response:
            locked.provider_response = provider_response
        if is_legacy_payout(locked):
            apply_allocation(
                _plan_unlinked(locked, source="Completion"), mark_paid=True, source="Completion"
            )
        else:
            locked.commissions.filter(status="approved").update(status="paid", paid_at=now)
        locked.save()
    payout.refresh_from_db()
    return True


def fail_payout(payout, *, notes="", provider_response=None, by_staff=False, detail=""):
    """Mark a payout failed and give its commissions back to the affiliate's balance.

    A completed payout is left as it is: its money has gone. A payout held for
    review is failed only by staff (``by_staff``); otherwise what was reported
    is noted and the hold kept. ``notes`` is the reason the affiliate sees (in
    the API and the failure email); ``detail``, such as a provider's message,
    goes in the internal notes only. Returns whether the payout changed.
    """
    with transaction.atomic():
        locked = _locked_payout(payout)
        if locked.status == "completed":
            logger.warning("Payout %s is completed; not marking it failed", locked.pk)
            payout.refresh_from_db()
            return False
        if locked.held_for_review and not by_staff:
            _note_while_held(
                locked, f"reported failed ({detail or notes or 'no reason'})", provider_response
            )
            payout.refresh_from_db()
            return False
        if by_staff and provider_may_still_pay(locked):
            # Checked under the lock: staff wait for the provider's report
            payout.refresh_from_db()
            return False
        locked.status = "failed"
        locked.held_for_review = False
        if notes:
            _replace_note(locked, notes)
        if detail:
            # What the provider or the error said: for staff, not the affiliate
            locked.internal_notes = _append_note(locked.internal_notes, f"Failed: {detail}")
        if provider_response:
            locked.provider_response = provider_response
        release_commissions(locked, "Payout failed")
        locked.save()
    payout.refresh_from_db()
    return True


def cancel_payout(payout, *, notes="", by_staff=False, detail=""):
    """Cancel a payout and give its commissions back to the affiliate's balance.

    A completed payout is left as it is: its money has gone. A payout held for
    review is cancelled only by staff (``by_staff``); otherwise what was reported
    is noted and the hold kept. Returns whether the payout changed.
    """
    with transaction.atomic():
        locked = _locked_payout(payout)
        if locked.status == "completed":
            logger.warning("Payout %s is completed; not cancelling it", locked.pk)
            payout.refresh_from_db()
            return False
        if locked.held_for_review and not by_staff:
            _note_while_held(locked, f"cancellation reported ({detail or notes or 'no reason'})")
            payout.refresh_from_db()
            return False
        if by_staff and provider_may_still_pay(locked):
            # Checked under the lock: staff wait for the provider's report
            payout.refresh_from_db()
            return False
        locked.status = "cancelled"
        locked.held_for_review = False
        if notes:
            _replace_note(locked, notes)
        if detail:
            # What the provider said: for staff, not the affiliate
            locked.internal_notes = _append_note(locked.internal_notes, f"Cancelled: {detail}")
        release_commissions(locked, "Payout cancelled")
        locked.save()
    payout.refresh_from_db()
    return True
