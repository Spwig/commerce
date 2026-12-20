"""
Branding Serializers for Admin API

Serializers for store branding settings management.
"""

from django.utils.translation import gettext_lazy as _
from rest_framework import serializers


class BusinessAddressSerializer(serializers.Serializer):
    """Nested serializer for business address within branding settings."""

    line1 = serializers.CharField(
        max_length=255,
        required=False,
        allow_blank=True,
        help_text=_("Street address line 1."),
    )
    line2 = serializers.CharField(
        max_length=255,
        required=False,
        allow_blank=True,
        help_text=_("Street address line 2."),
    )
    city = serializers.CharField(
        max_length=100, required=False, allow_blank=True, help_text=_("City.")
    )
    state = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True,
        help_text=_("State or province."),
    )
    postal_code = serializers.CharField(
        max_length=20,
        required=False,
        allow_blank=True,
        help_text=_("ZIP or postal code."),
    )
    country = serializers.CharField(
        max_length=100, required=False, allow_blank=True, help_text=_("Country.")
    )


class BrandingSettingsResponseSerializer(serializers.Serializer):
    """Serializer for branding settings GET response."""

    store_name = serializers.CharField(help_text=_("Store name displayed in header and emails."))
    logo_url = serializers.CharField(
        allow_null=True, allow_blank=True, help_text=_("URL of the store logo image.")
    )
    primary_color = serializers.CharField(
        allow_blank=True, help_text=_("Primary brand color hex code.")
    )
    invoice_footer_text = serializers.CharField(
        allow_blank=True, help_text=_("Custom footer text for invoices.")
    )
    packing_slip_footer_text = serializers.CharField(
        allow_blank=True, help_text=_("Custom footer text for packing slips.")
    )
    tax_id = serializers.CharField(allow_blank=True, help_text=_("Business tax ID / VAT number."))
    business_address = BusinessAddressSerializer(help_text=_("Business address details."))
    business_phone = serializers.CharField(allow_blank=True, help_text=_("Business phone number."))
    business_email = serializers.CharField(allow_blank=True, help_text=_("Business email address."))


class BrandingSettingsUpdateSerializer(serializers.Serializer):
    """Serializer for branding settings PATCH update."""

    store_name = serializers.CharField(
        max_length=100, required=False, help_text=_("Store name displayed in header and emails.")
    )
    invoice_footer_text = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True,
        help_text=_("Custom footer text for invoices."),
    )
    packing_slip_footer_text = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True,
        help_text=_("Custom footer text for packing slips."),
    )
    tax_id = serializers.CharField(
        max_length=50,
        required=False,
        allow_blank=True,
        help_text=_("Business tax ID / VAT number."),
    )
    business_address = BusinessAddressSerializer(
        required=False, help_text=_("Business address details.")
    )
    business_phone = serializers.CharField(
        max_length=20, required=False, allow_blank=True, help_text=_("Business phone number.")
    )
    business_email = serializers.EmailField(
        required=False, allow_blank=True, help_text=_("Business email address.")
    )


class BrandingLogoUploadSerializer(serializers.Serializer):
    """Serializer for branding logo upload."""

    # Use FileField, not ImageField: Pillow-backed ImageField validation rejects
    # SVG, which this endpoint documents as supported. Content-based validation
    # in validate_image accepts SVG alongside raster formats.
    image = serializers.FileField(
        help_text=_("Logo image file. Supported formats: JPEG, PNG, GIF, WebP, SVG.")
    )

    def validate_image(self, value):
        """Validate the logo by content, allowing raster images and SVG.

        Raster uploads must really be JPEG, PNG, GIF or WebP (libmagic and a
        Pillow decode) and are renamed to the detected type's extension. SVG
        uploads are rebuilt by the SVG sanitiser and only that copy is kept.
        """
        import os

        import magic
        from django.core.files.base import ContentFile

        from media_library.svg_sanitizer import sanitize_svg
        from media_library.upload_validation import (
            RASTER_IMAGE_EXTENSIONS,
            InvalidImage,
            verify_raster_image,
        )

        stem, ext = os.path.splitext(os.path.basename(value.name or ""))
        stem = stem or "logo"
        ext = ext.lower().lstrip(".")

        value.seek(0)
        header = value.read(2048)
        value.seek(0)
        detected_mime = magic.from_buffer(header, mime=True)

        is_svg = detected_mime in ("image/svg+xml", "text/xml", "text/plain") and ext in (
            "svg",
            "svgz",
        )

        if is_svg:
            try:
                sanitized = sanitize_svg(value.read())
            except ValueError as exc:
                raise serializers.ValidationError(str(exc)) from exc
            finally:
                value.seek(0)
            return ContentFile(sanitized, name=f"{stem}.svg")

        try:
            detected_mime = verify_raster_image(value)
        except InvalidImage as exc:
            if exc.reason == "unsupported":
                raise serializers.ValidationError(
                    _("Unsupported image format. Supported formats: JPEG, PNG, GIF, WebP, SVG.")
                ) from exc
            raise serializers.ValidationError(exc.message) from exc

        # Stored under the detected type's extension: the client's name could be
        # "logo.html", which the web server would serve as a page.
        value.name = f"{stem}.{RASTER_IMAGE_EXTENSIONS[detected_mime]}"
        return value
