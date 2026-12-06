"""
Membership Celery tasks.

Background maintenance for membership grants. Reads never trust a stored flag —
this sweep exists only to move the *persisted* status of lapsed grants to
``expired`` so admin lists and reporting stay tidy; live access is always
re-derived from :attr:`Membership.is_active_member`.
"""

import logging

from celery import shared_task
from django.utils import timezone

from membership.models import Membership
from membership.services import GrantService

logger = logging.getLogger(__name__)


@shared_task(name="membership.expire_memberships")
def expire_memberships():
    """Flip active grants whose expiry has passed to ``expired``.

    Runs on a schedule; safe to run repeatedly (idempotent per grant).
    """
    now = timezone.now()
    lapsed = Membership.objects.filter(
        status=Membership.STATUS_ACTIVE,
        expires_at__isnull=False,
        expires_at__lte=now,
    )
    count = 0
    for membership in lapsed.iterator():
        # only_if_lapsed re-checks the predicate under the row lock, so a grant
        # renewed between selection here and the lock is not wrongly expired.
        result = GrantService.expire(membership, only_if_lapsed=True)
        if result.status == Membership.STATUS_EXPIRED:
            count += 1
    if count:
        logger.info("Expired %s lapsed membership grant(s)", count)
    return count
