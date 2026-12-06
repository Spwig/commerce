"""
Admin API Branding Views

Store branding settings management endpoints: get/update branding info
and logo upload for the merchant mobile app.
"""

import logging
import secrets

from django.db import transaction
from django.utils.translation import gettext_lazy as _
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.response import Response

from admin_api.permissions import category_permission
from admin_api.serializers.auth import ErrorResponseSerializer
from admin_api.serializers.branding import (
    BrandingLogoUploadSerializer,
    BrandingSettingsResponseSerializer,
    BrandingSettingsUpdateSerializer,
)
from admin_api.services.audit_service import AuditService
from admin_api.throttling import AdminAPIThrottle, AdminSensitiveOperationThrottle
from core.api.api_descriptions import AUTH_REQUIRED, PERMISSION_DENIED, RATE_LIMIT_EXCEEDED
from core.models import SiteSettings
from media_library.models import MediaAsset

logger = logging.getLogger(__name__)


def generate_error_reference():
    """Generate a unique error reference for debugging."""
    return f"ERR-{secrets.token_hex(3).upper()}"


def _get_site_settings():
    """Get or create the SiteSettings singleton.

    Delegates to the model's canonical singleton accessor rather than
    re-deriving the lookup, so this view honours whatever invariant the
    platform enforces for the singleton (``get_or_create(pk=1)``) and can't
    diverge from it.
    """
    return SiteSettings.get_settings()


def _get_primary_color():
    """Return the active store's primary brand colour.

    Resolves the ThemeBranding for the active theme (SiteSettings has no
    primary_color field) and reads its configured ``color_tokens["primary"]``,
    falling back to the platform default when no branding is configured.
    """
    default = "#3B82F6"
    try:
        from design.theme_models import ThemeBranding
        from design.theme_utils import get_active_theme

        branding = None
        active_theme = get_active_theme()
        if active_theme:
            branding = ThemeBranding.objects.filter(theme=active_theme).first()
        if branding is None:
            branding = ThemeBranding.objects.first()
        if branding and branding.color_tokens:
            return branding.color_tokens.get("primary") or default
    except Exception as e:
        logger.warning(f"Could not resolve primary brand colour: {e}")
    return default


def _get_logo_url(site_settings):
    """Get the logo URL from SiteSettings, returning None if not set."""
    if not site_settings.site_logo:
        return None
    try:
        logo = site_settings.site_logo
        # Prefer WebP version, fall back to original
        if hasattr(logo, "webp_file") and logo.webp_file:
            return logo.webp_file.url
        if hasattr(logo, "original_file") and logo.original_file:
            return logo.original_file.url
        return None
    except (FileNotFoundError, ValueError) as e:
        # Only the configured file being missing is an expected, recoverable
        # condition; let unexpected storage errors surface as an API error
        # rather than silently reporting the store as having no logo.
        logger.warning(f"Configured logo file is missing: {e}")
        return None


def _build_branding_response(site_settings):
    """Build the branding settings response dictionary."""
    return {
        "store_name": site_settings.site_name or "",
        "logo_url": _get_logo_url(site_settings),
        "primary_color": _get_primary_color(),
        "invoice_footer_text": getattr(site_settings, "invoice_footer_text", ""),
        "packing_slip_footer_text": getattr(site_settings, "packing_slip_footer_text", ""),
        "tax_id": getattr(site_settings, "tax_id", ""),
        "business_address": {
            "line1": getattr(site_settings, "address_line_1", ""),
            "line2": getattr(site_settings, "address_line_2", ""),
            "city": getattr(site_settings, "city", ""),
            "state": getattr(site_settings, "state_province", ""),
            "postal_code": getattr(site_settings, "postal_code", ""),
            "country": getattr(site_settings, "country", ""),
        },
        "business_phone": getattr(site_settings, "phone_number", ""),
        "business_email": getattr(site_settings, "admin_email", ""),
    }


@extend_schema(
    tags=["Admin - Branding"],
    summary=_("Get branding settings"),
    description=_("""
    Retrieve the store's branding and identity settings.

    **Rate Limit:** 300 requests per minute

    Returns store name, logo URL, colors, document footer texts,
    tax ID, business address, phone, and email.
    """),
    responses={
        200: BrandingSettingsResponseSerializer,
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=PERMISSION_DENIED),
        429: OpenApiResponse(description=RATE_LIMIT_EXCEEDED),
    },
)
@api_view(["GET"])
@permission_classes([category_permission("settings", "view")])
@throttle_classes([AdminAPIThrottle])
def branding_settings_get(request):
    """
    Get store branding settings.
    """
    site_settings = _get_site_settings()
    branding_data = _build_branding_response(site_settings)

    return Response({"success": True, "data": branding_data}, status=status.HTTP_200_OK)


@extend_schema(
    tags=["Admin - Branding"],
    summary=_("Update branding settings"),
    description=_("""
    Update the store's branding and identity settings.

    **Rate Limit:** 30 requests per minute (sensitive operation)

    Only provided fields will be updated. Supports partial updates.

    **Updatable fields:**
    - store_name: Store display name
    - invoice_footer_text: Custom invoice footer
    - packing_slip_footer_text: Custom packing slip footer
    - tax_id: Business tax ID / VAT number
    - business_address: Address object (line1, line2, city, state, postal_code, country)
    - business_phone: Business phone number
    - business_email: Business email address
    """),
    request=BrandingSettingsUpdateSerializer,
    responses={
        200: BrandingSettingsResponseSerializer,
        400: ErrorResponseSerializer,
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=PERMISSION_DENIED),
        429: OpenApiResponse(description=RATE_LIMIT_EXCEEDED),
    },
)
@api_view(["PATCH"])
@permission_classes([category_permission("settings", "full")])
@throttle_classes([AdminSensitiveOperationThrottle])
def branding_settings_update(request):
    """
    Update store branding settings.
    """
    serializer = BrandingSettingsUpdateSerializer(data=request.data, partial=True)
    if not serializer.is_valid():
        return Response(
            {
                "success": False,
                "error": {
                    "code": 400,
                    "message": _("Invalid branding settings."),
                    "reference": generate_error_reference(),
                    "details": serializer.errors,
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    site_settings = _get_site_settings()
    data = serializer.validated_data

    old_values = {}
    new_values = {}
    update_fields = []

    # Map API field names to model field names
    field_mapping = {
        "store_name": "site_name",
        "invoice_footer_text": "invoice_footer_text",
        "packing_slip_footer_text": "packing_slip_footer_text",
        "tax_id": "tax_id",
        "business_phone": "phone_number",
        "business_email": "admin_email",
    }

    for api_field, model_field in field_mapping.items():
        if api_field in data:
            old_val = getattr(site_settings, model_field, "")
            new_val = data[api_field]
            if old_val != new_val:
                old_values[api_field] = old_val
                new_values[api_field] = new_val
                setattr(site_settings, model_field, new_val)
                update_fields.append(model_field)

    # Handle nested business_address
    if "business_address" in data:
        address_data = data["business_address"]
        address_field_mapping = {
            "line1": "address_line_1",
            "line2": "address_line_2",
            "city": "city",
            "state": "state_province",
            "postal_code": "postal_code",
            "country": "country",
        }
        for api_field, model_field in address_field_mapping.items():
            if api_field in address_data:
                old_val = getattr(site_settings, model_field, "")
                new_val = address_data[api_field]
                if old_val != new_val:
                    old_values[f"address.{api_field}"] = old_val
                    new_values[f"address.{api_field}"] = new_val
                    setattr(site_settings, model_field, new_val)
                    update_fields.append(model_field)

    if update_fields:
        site_settings.save(update_fields=update_fields)

        AuditService.log(
            user=request.user,
            action="branding.update",
            resource_type="site_settings",
            resource_id="1",
            old_value=old_values,
            new_value=new_values,
            request=request,
        )

    branding_data = _build_branding_response(site_settings)

    return Response(
        {
            "success": True,
            "message": _("Branding settings updated successfully."),
            "data": branding_data,
        },
        status=status.HTTP_200_OK,
    )


@extend_schema(
    tags=["Admin - Branding"],
    summary=_("Upload branding logo"),
    description=_("""
    Upload a new store logo image.

    **Rate Limit:** 30 requests per minute (sensitive operation)

    Accepts multipart/form-data with an image file.
    Supported formats: JPEG, PNG, GIF, WebP, SVG.

    The uploaded image will be:
    - Stored as a MediaAsset
    - Set as the store's site_logo in SiteSettings
    - Previous logo association is replaced (previous MediaAsset is retained)
    """),
    request={"multipart/form-data": BrandingLogoUploadSerializer},
    responses={
        200: BrandingSettingsResponseSerializer,
        400: ErrorResponseSerializer,
        401: OpenApiResponse(description=AUTH_REQUIRED),
        403: OpenApiResponse(description=PERMISSION_DENIED),
        429: OpenApiResponse(description=RATE_LIMIT_EXCEEDED),
    },
)
@api_view(["POST"])
@permission_classes([category_permission("settings", "full")])
@throttle_classes([AdminSensitiveOperationThrottle])
def branding_logo_upload(request):
    """
    Upload a new store logo.
    """
    serializer = BrandingLogoUploadSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(
            {
                "success": False,
                "error": {
                    "code": 400,
                    "message": _("Invalid logo upload."),
                    "reference": generate_error_reference(),
                    "details": serializer.errors,
                },
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    image_file = serializer.validated_data["image"]

    try:
        from PIL import Image as PILImage

        # Derive the MIME type and dimensions from the decoded file content,
        # never from the client-controlled filename. The serializer has already
        # validated that this upload is either a Pillow-decodable raster or a
        # sanitized SVG, so Pillow is the authority on which: a successful decode
        # means a raster image (whatever its name), and a decode failure means
        # the sanitized SVG (which Pillow can't parse). Detecting SVG by
        # extension would mislabel a real PNG/JPEG named "logo.svg" as SVG and
        # drop its dimensions and WebP rendition.
        format_to_mime = {
            "JPEG": "image/jpeg",
            "PNG": "image/png",
            "GIF": "image/gif",
            "WEBP": "image/webp",
        }

        mime_type = None
        width = None
        height = None

        try:
            image_file.seek(0)
            img = PILImage.open(image_file)
            width, height = img.size
            mime_type = format_to_mime.get(img.format, "image/png")
        except Exception:
            # Not a raster Pillow can decode: the serializer guarantees the only
            # other accepted type is a sanitized SVG.
            mime_type = "image/svg+xml"
        finally:
            image_file.seek(0)

        if not mime_type:
            mime_type = "image/png"

        # Persist the asset, its WebP rendition, and the SiteSettings link as a
        # single unit so a later failure can't leave an orphaned MediaAsset or
        # swap in a logo for a change that otherwise failed. Files written to
        # storage survive a rollback, so track and delete them on failure.
        stored_files = []
        try:
            with transaction.atomic():
                media_asset = MediaAsset.objects.create(
                    title="Store Logo",
                    alt_text="Store Logo",
                    original_file=image_file,
                    mime_type=mime_type,
                    file_size=image_file.size,
                    width=width,
                    height=height,
                    uploaded_by=request.user,
                )
                if media_asset.original_file:
                    stored_files.append(media_asset.original_file)

                # Generate WebP version for raster images, preserving any alpha
                # channel so transparent logos aren't flattened onto white.
                if mime_type != "image/svg+xml":
                    try:
                        from media_library.services import ImageProcessor

                        processor = ImageProcessor()
                        image_file.seek(0)
                        webp_content = processor.convert_to_webp(
                            image_file, preserve_transparency=True
                        )
                        if webp_content:
                            media_asset.webp_file.save(
                                f"{media_asset.id}.webp", webp_content, save=True
                            )
                            stored_files.append(media_asset.webp_file)
                    except Exception as e:
                        logger.warning(f"WebP conversion failed for logo: {e}")

                # Update SiteSettings
                site_settings = _get_site_settings()
                old_logo_id = (
                    str(site_settings.site_logo_id) if site_settings.site_logo_id else None
                )

                site_settings.site_logo = media_asset
                site_settings.save(update_fields=["site_logo"])

                AuditService.log(
                    user=request.user,
                    action="branding.logo_upload",
                    resource_type="site_settings",
                    resource_id="1",
                    old_value={"logo_media_asset_id": old_logo_id},
                    new_value={"logo_media_asset_id": str(media_asset.id)},
                    request=request,
                )
        except Exception:
            # The transaction rolled back the rows; clean up any files it left
            # behind in storage before surfacing the error.
            for stored_file in stored_files:
                try:
                    stored_file.delete(save=False)
                except Exception as cleanup_error:
                    logger.warning(f"Failed to clean up stored logo file: {cleanup_error}")
            raise

        branding_data = _build_branding_response(site_settings)

        return Response(
            {"success": True, "message": _("Logo uploaded successfully."), "data": branding_data},
            status=status.HTTP_200_OK,
        )

    except Exception as e:
        logger.error(f"Logo upload failed: {e}", exc_info=True)
        return Response(
            {
                "success": False,
                "error": {
                    "code": 500,
                    "message": _("Failed to upload logo."),
                    "reference": generate_error_reference(),
                },
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
