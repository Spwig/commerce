"""
Cache invalidation signals for the search app.

Handles automatic cache clearing when related models are updated.
"""

from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .cache import start_new_generation
from .models import SearchSettings, Synonym


@receiver(post_save, sender=SearchSettings)
def on_search_settings_save(sender, instance, **kwargs):
    """Weights and settings change what a search finds."""
    start_new_generation()


@receiver(post_save, sender=Synonym)
@receiver(post_delete, sender=Synonym)
def on_synonym_change(sender, instance, **kwargs):
    """Synonyms change what a search finds."""
    start_new_generation()


def connect_content_signals():
    """
    Connect signals for content models (Product, Category, Brand, BlogPost).
    Called from apps.py ready() to ensure models are loaded.
    """
    try:
        from blog.models import BlogPost
        from catalog.models import Brand, Category, Product

        @receiver(post_save, sender=Product, weak=False)
        @receiver(post_delete, sender=Product, weak=False)
        def on_product_change(sender, instance, **kwargs):
            start_new_generation()

        @receiver(post_save, sender=Category, weak=False)
        @receiver(post_delete, sender=Category, weak=False)
        def on_category_change(sender, instance, **kwargs):
            start_new_generation()

        @receiver(post_save, sender=Brand, weak=False)
        @receiver(post_delete, sender=Brand, weak=False)
        def on_brand_change(sender, instance, **kwargs):
            start_new_generation()

        @receiver(post_save, sender=BlogPost, weak=False)
        @receiver(post_delete, sender=BlogPost, weak=False)
        def on_blog_post_change(sender, instance, **kwargs):
            start_new_generation()

    except ImportError:
        # Catalog or blog app not installed yet
        pass
