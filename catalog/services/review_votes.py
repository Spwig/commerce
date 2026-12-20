"""
"Helpful" votes on product reviews.

A signed-in customer can mark someone else's review as helpful, once. The vote
is a ReviewVote row, unique per review and customer, and helpful_count goes up
by one in the same transaction with an F() update, so racing votes can neither
double-count nor be lost.
"""

from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils.translation import gettext_lazy as _


class VoteRefused(Exception):
    """The vote can't be recorded; the message says why, for the customer."""


@transaction.atomic
def mark_review_helpful(review, user) -> int:
    """Record that a customer found a review helpful, once per customer; returns the new count."""
    from catalog.models import ProductReview, ReviewVote

    if user is None or not user.is_authenticated:
        raise VoteRefused(_("Sign in to mark a review as helpful."))
    if review.user_id == user.pk:
        raise VoteRefused(_("You can't mark your own review as helpful."))
    try:
        with transaction.atomic():
            ReviewVote.objects.create(review=review, user=user)
    except IntegrityError:
        raise VoteRefused(_("You have already marked this review as helpful")) from None
    # Not an edit of the review: leave updated_at alone.
    ProductReview.objects.filter(pk=review.pk).update(helpful_count=F("helpful_count") + 1)
    return ProductReview.objects.values_list("helpful_count", flat=True).get(pk=review.pk)
