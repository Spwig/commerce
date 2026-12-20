"""
License Key API Views

Provides public API endpoints for license validation, activation, and management.
These endpoints are designed to be called by client software for license verification.
"""

import logging

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.views.decorators.csrf import csrf_exempt
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from core.api.api_descriptions import INVALID_REQUEST
from core.api.throttling import (
    LicenseCheckBurstThrottle,
    LicenseCheckSustainedThrottle,
    LicenseDeviceBurstThrottle,
    LicenseDeviceSustainedThrottle,
)
from staff_roles.permissions import category_access_permission

from .license_serializers import (
    BulkGenerateRequestSerializer,
    BulkGenerateResponseSerializer,
    LicenseActivationRequestSerializer,
    LicenseActivationResponseSerializer,
    LicenseActivationSerializer,
    LicenseDeactivationRequestSerializer,
    LicenseDeactivationResponseSerializer,
    LicenseInfoRequestSerializer,
    LicenseKeySerializer,
    LicensePoolSerializer,
    LicenseValidationRequestSerializer,
    LicenseValidationResponseSerializer,
)
from .models import (
    LicenseActivationError,
    LicenseDeactivationLimitReached,
    LicenseKey,
    LicensePool,
)
from .services.license_device_events import (
    announce_device_activated,
    announce_device_deactivated,
)

logger = logging.getLogger(__name__)

# The four anonymous endpoints have their own limits, counted per REMOTE_ADDR:
# checking a key (validate, info) allows more than changing its devices.
LICENSE_CHECK_THROTTLES = [LicenseCheckBurstThrottle, LicenseCheckSustainedThrottle]
LICENSE_DEVICE_THROTTLES = [LicenseDeviceBurstThrottle, LicenseDeviceSustainedThrottle]


@extend_schema(
    tags=["Licenses"],
    summary=_("Validate a license key"),
    description=_("""
    Validate a license key without activating it.

    This endpoint checks:
    - License key exists and is valid format
    - License is active (not suspended, expired, or revoked)
    - License has not exceeded expiration date
    - Optionally validates key is for a specific product (a key tied to no
      product is not valid for any product_id)

    **Public endpoint** - no authentication required.
    Use this for quick validation checks before activation.
    """),
    request=LicenseValidationRequestSerializer,
    responses={
        200: LicenseValidationResponseSerializer,
        400: OpenApiResponse(description=INVALID_REQUEST),
    },
)
@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes(LICENSE_CHECK_THROTTLES)
@csrf_exempt
def validate_license(request):
    """
    Validate a license key.

    Request body:
    {
        "key": "XXXX-XXXX-XXXX-XXXX",
        "product_id": 123  # Optional
    }
    """
    serializer = LicenseValidationRequestSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            {"valid": False, "message": "Invalid request", "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    key = serializer.validated_data["key"]
    product_id = serializer.validated_data.get("product_id")

    try:
        # Get license key
        license_key = LicenseKey.objects.select_related(
            "order_item__product", "license_pool", "digital_asset", "user"
        ).get(key=key)

        # Check product match if specified. Pool keys have no order line, so the
        # pool's (or file's) product counts; a key tied to no product matches none.
        if product_id:
            if not license_key.is_for_product(product_id):
                return Response(
                    {
                        "valid": False,
                        "message": "License key is not valid for this product",
                        "license_info": None,
                    }
                )

        # Check status
        if license_key.status != "active":
            return Response(
                {
                    "valid": False,
                    "message": f"License is {license_key.status}",
                    "license_info": LicenseKeySerializer(license_key).data,
                }
            )

        # Check expiration
        if not license_key.is_lifetime and license_key.expires_at:
            if timezone.now() > license_key.expires_at:
                # Auto-update status to expired
                license_key.status = "expired"
                license_key.save(update_fields=["status"])

                return Response(
                    {
                        "valid": False,
                        "message": "License has expired",
                        "license_info": LicenseKeySerializer(license_key).data,
                    }
                )

        # Valid license
        return Response(
            {
                "valid": True,
                "message": "License is valid",
                "license_info": LicenseKeySerializer(license_key).data,
            }
        )

    except LicenseKey.DoesNotExist:
        return Response({"valid": False, "message": "License key not found", "license_info": None})


@extend_schema(
    tags=["Licenses"],
    summary=_("Activate a license on a device"),
    description=_("""
    Activate a license key on a specific device.

    This endpoint:
    - Validates the license key
    - Checks activation limits
    - Registers the device with a unique fingerprint
    - Tracks IP address and device information
    - Dispatches webhook events
    - Syncs to external providers (if configured)

    Safe to call every time the software starts: a device that already holds the
    key gets a success response ("Device already activated") without using another
    slot, and a device that was deactivated can activate again while a slot is free.

    Send product_id to make sure the key is for your product: a key for another
    product, or tied to no product, is refused.

    **Public endpoint** - no authentication required.

    **Device Fingerprint:** Should be a unique, stable identifier for the device.
    Recommended format: hash of (CPU ID + MAC address + motherboard serial) or similar.
    """),
    request=LicenseActivationRequestSerializer,
    responses={
        200: LicenseActivationResponseSerializer,
        400: OpenApiResponse(description=_("Invalid request or activation failed")),
        404: OpenApiResponse(description=_("License not found")),
    },
)
@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes(LICENSE_DEVICE_THROTTLES)
@csrf_exempt
def activate_license(request):
    """
    Activate a license on a device.

    Request body:
    {
        "key": "XXXX-XXXX-XXXX-XXXX",
        "device_fingerprint": "unique-device-id",
        "device_name": "John's MacBook Pro",  # Optional
        "device_info": {  # Optional
            "os": "macOS 13.1",
            "version": "1.2.0",
            "hostname": "johns-macbook.local"
        }
    }
    """
    serializer = LicenseActivationRequestSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            {"success": False, "message": "Invalid request", "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    key = serializer.validated_data["key"]
    device_fingerprint = serializer.validated_data["device_fingerprint"]
    device_name = serializer.validated_data.get("device_name", "")
    device_info = serializer.validated_data.get("device_info", {})
    product_id = serializer.validated_data.get("product_id")

    try:
        license_key = LicenseKey.objects.select_related(
            "order_item", "license_pool", "digital_asset"
        ).get(key=key)
    except LicenseKey.DoesNotExist:
        return Response(
            {
                "success": False,
                "message": "License key not found",
            },
            status=status.HTTP_404_NOT_FOUND,
        )

    if product_id and not license_key.is_for_product(product_id):
        return Response(
            {
                "success": False,
                "message": "License key is not valid for this product",
                "license_info": None,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        # Status, expiry, the device's own record and the device limit are all
        # checked under a lock on the key, so parallel requests cannot overshoot it.
        activation, newly_active = license_key.activate_device(
            device_fingerprint,
            device_name=device_name or device_fingerprint[:50],
            ip_address=request.META.get("REMOTE_ADDR", ""),
            device_info=device_info,
        )
    except LicenseActivationError as refusal:
        return Response(
            {
                "success": False,
                "message": str(refusal),
                "license_info": LicenseKeySerializer(license_key).data,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not newly_active:
        return Response(
            {
                "success": True,
                "message": "Device already activated",
                "activation": LicenseActivationSerializer(activation).data,
                "license_info": LicenseKeySerializer(license_key).data,
            }
        )

    transaction.on_commit(
        lambda: announce_device_activated(license_key, activation, device_fingerprint, device_info)
    )

    return Response(
        {
            "success": True,
            "message": "License activated successfully",
            "activation": LicenseActivationSerializer(activation).data,
            "license_info": LicenseKeySerializer(license_key).data,
        }
    )


@extend_schema(
    tags=["Licenses"],
    summary=_("Deactivate a license from a device"),
    description=_("""
    Deactivate a license key from a specific device.

    This frees up an activation slot for use on another device.
    Requires the device fingerprint that was used during activation.

    A key can be deactivated at most twice its device limit times a day (UTC)
    through this endpoint; the key's owner can always manage devices from their
    account.

    **Public endpoint** - no authentication required.
    """),
    request=LicenseDeactivationRequestSerializer,
    responses={
        200: LicenseDeactivationResponseSerializer,
        400: OpenApiResponse(description=_("Invalid request or deactivation failed")),
        404: OpenApiResponse(description=_("License or activation not found")),
        429: OpenApiResponse(description=_("Too many deactivations of this key today")),
    },
)
@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes(LICENSE_DEVICE_THROTTLES)
@csrf_exempt
def deactivate_license(request):
    """
    Deactivate a license from a device.

    Request body:
    {
        "key": "XXXX-XXXX-XXXX-XXXX",
        "device_fingerprint": "unique-device-id"
    }
    """
    serializer = LicenseDeactivationRequestSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            {"success": False, "message": "Invalid request", "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    key = serializer.validated_data["key"]
    device_fingerprint = serializer.validated_data["device_fingerprint"]

    try:
        license_key = LicenseKey.objects.get(key=key)
    except LicenseKey.DoesNotExist:
        return Response(
            {
                "success": False,
                "message": "License key not found",
            },
            status=status.HTTP_404_NOT_FOUND,
        )

    # Under a lock on the key; the key's device count is taken from its records.
    # Anyone with the key can call this, so it is capped per key per day.
    try:
        activation = license_key.deactivate_device(device_fingerprint, limit_per_day=True)
    except LicenseDeactivationLimitReached as refusal:
        return Response(
            {
                "success": False,
                "message": str(refusal),
                "license_info": LicenseKeySerializer(license_key).data,
            },
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    if activation is None:
        return Response(
            {
                "success": False,
                "message": "No active activation found for this device",
                "license_info": LicenseKeySerializer(license_key).data,
            },
            status=status.HTTP_404_NOT_FOUND,
        )

    transaction.on_commit(
        lambda: announce_device_deactivated(license_key, activation, device_fingerprint)
    )

    return Response(
        {
            "success": True,
            "message": "License deactivated successfully",
            "license_info": LicenseKeySerializer(license_key).data,
        }
    )


@extend_schema(
    tags=["Licenses"],
    summary=_("Get license information"),
    description=_("""
    Retrieve detailed information about a license key.

    Returns license status, product, activation counts and expiration info. The
    devices holding the key are not listed.

    **Public endpoint** - no authentication required.
    """),
    request=LicenseInfoRequestSerializer,
    responses={
        200: LicenseKeySerializer,
        400: OpenApiResponse(description=INVALID_REQUEST),
        404: OpenApiResponse(description=_("License not found")),
    },
)
@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes(LICENSE_CHECK_THROTTLES)
@csrf_exempt
def get_license_info(request):
    """
    Get license information by key.

    Request body:
    {
        "key": "XXXX-XXXX-XXXX-XXXX"
    }
    """
    serializer = LicenseInfoRequestSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            {"error": "Invalid request", "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    key = serializer.validated_data["key"]

    try:
        license_key = LicenseKey.objects.select_related(
            "order_item", "license_pool", "digital_asset"
        ).get(key=key)
        serializer = LicenseKeySerializer(license_key)
        return Response(serializer.data)

    except LicenseKey.DoesNotExist:
        return Response({"error": "License key not found"}, status=status.HTTP_404_NOT_FOUND)


# ============================================================================
# Admin License Pool Management Endpoints
# ============================================================================


@extend_schema(
    tags=["Licenses - Admin"],
    summary=_("List license pools"),
    description=_("List all license pools. **Admin only.**"),
)
@api_view(["GET"])
@permission_classes([category_access_permission("catalog")])
def list_license_pools(request):
    """
    List all license pools with generation status.
    """
    pools = LicensePool.objects.select_related("product", "license_template").all()
    serializer = LicensePoolSerializer(pools, many=True)
    return Response({"success": True, "pools": serializer.data})


@extend_schema(
    tags=["Licenses - Admin"],
    summary=_("Get license pool details"),
    description=_("Get details of a specific license pool. **Admin only.**"),
)
@api_view(["GET"])
@permission_classes([category_access_permission("catalog")])
def get_license_pool(request, pool_id):
    """
    Get license pool details.
    """
    pool = get_object_or_404(LicensePool, id=pool_id)
    serializer = LicensePoolSerializer(pool)
    return Response({"success": True, "pool": serializer.data})


@extend_schema(
    tags=["Licenses - Admin"],
    summary=_("Bulk generate license keys"),
    description=_("""
    Generate license keys in bulk for a license pool.

    This endpoint can be used to:
    - Generate all remaining keys for a pool
    - Generate a specific number of additional keys

    **Admin only.**
    **May run as background task for large batches (>1000 keys).**
    """),
    request=BulkGenerateRequestSerializer,
    responses={
        200: BulkGenerateResponseSerializer,
        400: OpenApiResponse(description=INVALID_REQUEST),
        404: OpenApiResponse(description=_("Pool not found")),
    },
)
@api_view(["POST"])
@permission_classes([category_access_permission("catalog")])
def bulk_generate_licenses(request):
    """
    Bulk generate license keys for a pool.

    Request body:
    {
        "pool_id": 123,
        "count": 100  # Optional, defaults to pool.total_keys - pool.keys_generated
    }
    """
    from django.core.exceptions import ValidationError as DjangoValidationError

    from .services.license_generator import LicenseKeyGenerator

    serializer = BulkGenerateRequestSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            {"success": False, "message": "Invalid request", "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    pool_id = serializer.validated_data["pool_id"]
    count = serializer.validated_data.get("count")

    pool = get_object_or_404(LicensePool, id=pool_id)

    # Calculate count if not provided
    if count is None:
        count = pool.total_keys - pool.keys_generated

    if count <= 0:
        return Response(
            {"success": False, "message": "Pool already has all keys generated"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Get template
    template = pool.license_template or pool.product.license_template

    # A template saved before the strength check could give guessable keys
    if template is not None and not template.is_strong_enough:
        return Response(
            {"success": False, "message": str(template.strength_error())},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Update pool status
    pool.status = "generating"
    pool.generation_started_at = timezone.now()
    pool.save(update_fields=["status", "generation_started_at"])

    # Generate keys
    generator = LicenseKeyGenerator()
    generated_count = 0
    errors = []

    try:
        with transaction.atomic():
            for i in range(count):
                try:
                    # Prepare context
                    context = {
                        "product_sku": pool.product.sku,
                        "pool_id": pool.id,
                        "sequence": pool.keys_generated + i + 1,
                    }

                    # Generate key
                    key = generator.generate(template, context)

                    # Create license key record
                    LicenseKey.objects.create(
                        license_pool=pool,
                        digital_asset=pool.product.digital_assets.first()
                        if pool.product.digital_assets.exists()
                        else None,
                        key=key,
                        key_type=pool.key_type,
                        max_activations=pool.max_activations,
                        status="active",
                        is_lifetime=(pool.expires_after_days is None),
                    )

                    generated_count += 1
                    pool.keys_generated += 1

                except DjangoValidationError as e:
                    # The template's own rule (e.g. key too long): worth showing as is
                    errors.append("; ".join(e.messages))
                    logger.exception(f"Error generating license key {i + 1}: {e}")
                    break
                except Exception as e:
                    errors.append(f"Key {i + 1} could not be generated")
                    logger.exception(f"Error generating license key {i + 1}: {e}")
                    break

        # Update pool status
        pool.status = "ready" if pool.keys_generated >= pool.total_keys else "generating"
        pool.generation_completed_at = timezone.now()
        if errors:
            pool.generation_error = "; ".join(errors)
        pool.save(
            update_fields=[
                "keys_generated",
                "status",
                "generation_completed_at",
                "generation_error",
            ]
        )

        return Response(
            {
                "success": True,
                "message": f"Generated {generated_count} license keys",
                "pool": LicensePoolSerializer(pool).data,
                "keys_generated": generated_count,
                "errors": errors if errors else None,
            }
        )

    except Exception as e:
        pool.status = "ready"
        pool.generation_error = str(e)
        pool.save(update_fields=["status", "generation_error"])

        logger.exception(f"Error during bulk license generation: {e}")
        return Response(
            {"success": False, "message": "Bulk generation failed"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
