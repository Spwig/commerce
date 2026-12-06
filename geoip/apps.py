from django.apps import AppConfig


class GeoipConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "geoip"
    verbose_name = "GeoIP Location Service"

    def ready(self):
        """
        Initialize the GeoIP app
        """
        import logging

        from django.db.models.signals import post_delete, post_save

        from .models import CountryMapping
        from .templatetags.geoip_tags import invalidate_country_name_cache

        post_save.connect(
            invalidate_country_name_cache,
            sender=CountryMapping,
            dispatch_uid="geoip_country_name_cache_save",
        )
        post_delete.connect(
            invalidate_country_name_cache,
            sender=CountryMapping,
            dispatch_uid="geoip_country_name_cache_delete",
        )

        logger = logging.getLogger(__name__)
        logger.info("GeoIP app initialized")
