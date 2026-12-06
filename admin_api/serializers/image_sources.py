"""Sized image sources for the mobile Admin API.

The storefront serves a full ``<picture>`` source set via
``MediaAsset.get_picture_sources()``. The mobile app can't do HTML-style
content negotiation — it picks a single URL per context (a 48pt list cell, a
280pt detail hero, a full-screen zoom) — so we expose named sizes mapped to one
WebP-preferred URL each.

Sizes are keyed by the rendition's intrinsic pixel **width**, not its
``size_preset`` name. The admin image-upload path historically generated presets
under different names than the system presets (app upload:
``small=150/medium=300/large=600``; system: ``thumbnail=150/small=300/
medium=600/large=1200``), so keying on width yields a stable contract across
images from either source without a data migration.
"""

from django.core.cache import cache

from media_library.models import ImageSizePreset

# Semantic size name -> default intrinsic width in px, ordered smallest first.
# These defaults double as the legacy-compatibility widths: the historic app
# upload path generated renditions at these pixel widths under *different*
# preset names (app upload: small=150/medium=300/large=600), so probing them
# keeps older images resolvable even after an admin retunes the live presets.
_DEFAULT_SIZE_WIDTHS = (
    ("thumbnail", 150),
    ("small", 300),
    ("medium", 600),
    ("large", 1200),
)
# Sizes returned in list contexts (cells never need large/full).
_LIST_SIZES = frozenset({"thumbnail", "small", "medium"})
# Preferred preset names when several renditions share a width (e.g. a square
# `large` 1200x1200 vs a wide `banner` 1200x400 — pick the square one).
_PREFERRED_PRESETS = frozenset(name for name, _ in _DEFAULT_SIZE_WIDTHS)

# Preset widths change rarely — only when an admin retunes a system preset and
# regenerates — so cache the semantic-name -> candidate-widths map briefly to
# keep list serialization free of a per-asset preset query (an N+1 the sized
# sources contract exists to avoid).
_WIDTHS_CACHE_KEY = "admin_api:image_source_widths"
_WIDTHS_CACHE_TTL = 300


def _size_width_candidates():
    """Map each semantic size name to the widths to probe, best match first.

    The live ``ImageSizePreset`` width is probed first so a retuned preset is
    honoured, then the historic default width as a fallback — both for
    renditions generated before the retune and for legacy app-upload renditions
    that reused these same pixel widths under other preset names.
    """
    candidates = cache.get(_WIDTHS_CACHE_KEY)
    if candidates is not None:
        return candidates

    preset_widths = dict(
        ImageSizePreset.objects.filter(
            is_active=True,
            slug__in=[name for name, _ in _DEFAULT_SIZE_WIDTHS],
        ).values_list("slug", "width")
    )
    candidates = {}
    for name, default_width in _DEFAULT_SIZE_WIDTHS:
        widths = []
        configured = preset_widths.get(name)
        if configured is not None:
            widths.append(configured)
        if default_width not in widths:
            widths.append(default_width)
        candidates[name] = tuple(widths)

    cache.set(_WIDTHS_CACHE_KEY, candidates, _WIDTHS_CACHE_TTL)
    return candidates


def build_image_sources(asset, *, detail=False):
    """Return ``{size_name: url}`` of sized renditions for the app, or ``None``.

    List contexts get thumbnail/small/medium; ``detail=True`` adds ``large`` and
    a full-resolution ``full`` URL for pinch-to-zoom. Only sizes with a real
    generated rendition are included, so the app never receives a full-size
    image masquerading as a thumbnail.

    Reads the prefetched ``thumbnails`` relation — callers MUST prefetch
    ``…media_asset__thumbnails`` (or ``image_asset__thumbnails``) to avoid an
    N+1 in list rendering.
    """
    if asset is None:
        return None

    # Pick one rendition per width, preferring the standard square presets when
    # several presets share a width. `.all()` reads the prefetch cache.
    by_width = {}
    for thumb in asset.thumbnails.all():
        current = by_width.get(thumb.width)
        if current is None or (
            thumb.size_preset in _PREFERRED_PRESETS
            and current.size_preset not in _PREFERRED_PRESETS
        ):
            by_width[thumb.width] = thumb

    sources = {}
    for name, widths in _size_width_candidates().items():
        if not detail and name not in _LIST_SIZES:
            continue
        thumb = next((by_width[w] for w in widths if w in by_width), None)
        if thumb is None:
            continue
        url = thumb.webp_file.url if thumb.webp_file else (thumb.file.url if thumb.file else None)
        if url:
            sources[name] = url

    if detail:
        try:
            full = asset.get_display_url()
        except ValueError:
            # The asset row exists but its display file isn't saved yet —
            # repository upload flows create the row before writing the file,
            # so `original_file.url` would raise. Omit "full" and keep the
            # generated thumbnail sources above.
            full = None
        if full:
            sources["full"] = full

    return sources or None
