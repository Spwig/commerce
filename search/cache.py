"""The generation of the search cache.

Every cached search result carries the current generation in its key. Starting a new
generation makes all of them unreachable at once, and they expire by themselves. Looking for
the keys instead would read through everything in the cache, including all sessions.
"""

import uuid

from django.core.cache import cache

GENERATION_KEY = "search:generation"


def current_generation():
    """Return the generation that cached search results belong to."""
    return cache.get_or_set(GENERATION_KEY, _new_generation, timeout=None)


def start_new_generation():
    """Make every cached search result out of date."""
    cache.set(GENERATION_KEY, _new_generation(), timeout=None)


def _new_generation():
    # Random, not counted up: if Redis drops the key, an old number must not come back
    return uuid.uuid4().hex[:12]
