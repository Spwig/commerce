"""Template helpers for showing product reviews on the storefront."""

from django import template

register = template.Library()


@register.simple_tag(takes_context=True)
def shown_review_images(context, review):
    """
    The image links of a review that may be shown to shoppers.

    Usage: {% shown_review_images review as review_images %}

    For a stored review, only links that pass the review image rules (see
    catalog.services.review_moderation.shown_review_image). The store's media
    locations are looked up once per request, however many reviews the page
    shows. Reviews typed into an element by the merchant (plain dicts) keep their
    images as they are.
    """
    from catalog.models import ProductReview
    from catalog.services.review_moderation import shown_review_images as shown

    if isinstance(review, ProductReview):
        return shown(review, request=context.get("request"))
    if isinstance(review, dict):
        return review.get("images") or []
    return getattr(review, "images", None) or []
