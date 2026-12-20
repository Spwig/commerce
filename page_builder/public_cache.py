"""
The public page API's short cache of element trees.

A page whose elements have no visibility rules looks the same to every visitor,
so ``api_views._visible_elements`` keeps its tree for ``CACHE_SECONDS``. That tree
must not outlive a change to the page: a merchant who adds a members-only rule to
one of its elements expects that element to disappear for visitors on the very
next request, not a minute later.

So the cache key carries a per-page version, which ``forget()`` bumps (see
``page_builder.signals``) whenever the page, one of its elements, or an element's
visibility-rule links change. It also carries the shared visibility-config
version, which ``visibility.signals`` bumps when a rule, group or group
membership changes.
"""

from django.core.cache import cache
from django.db import transaction

CACHE_SECONDS = 60

_VERSION_KEY = "page_builder:public_elements_version:{page_pk}"


def cache_key(page_pk, language):
    """The cache key of ``page_pk``'s public element tree in ``language``."""
    from visibility.models import visibility_config_version

    version = cache.get(_VERSION_KEY.format(page_pk=page_pk), 0)
    return (
        f"page_builder:public_elements:{page_pk}:{version}:{visibility_config_version()}:{language}"
    )


def forget(page_pk, using=None):
    """Drop ``page_pk``'s cached public element tree, in every language.

    Done at once and again when the transaction commits, so a request that ran in
    between can't keep serving the tree from before the change.
    """
    if page_pk is None:
        return
    _bump(page_pk)
    transaction.on_commit(lambda: _bump(page_pk), using=using)


def _bump(page_pk):
    key = _VERSION_KEY.format(page_pk=page_pk)
    try:
        cache.incr(key)
    except ValueError:
        cache.set(key, 1, timeout=None)
