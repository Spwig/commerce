"""Counting product views and remembering what a visitor has looked at."""

from django.db.models import F

from core.visitor_session import can_keep_session

RECENTLY_VIEWED_LIMIT = 20


def record_product_view(product):
    """Count one view of a product.

    A view is not a change of the product. Saving the product would send a
    ``product.updated`` webhook and empty the search cache for every visitor.
    """
    from catalog.models import Product

    Product.objects.filter(pk=product.pk).update(views_count=F("views_count") + 1)
    product.refresh_from_db(fields=["views_count"])


def remember_viewed_product(request, product):
    """Put a product at the front of the visitor's recently viewed list."""
    if not can_keep_session(request):
        return
    viewed = [pk for pk in request.session.get("recently_viewed", []) if pk != product.pk]
    request.session["recently_viewed"] = [product.pk, *viewed][:RECENTLY_VIEWED_LIMIT]
