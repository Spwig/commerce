"""
DRF Serializers for License Key API

Provides serializers for license validation, activation, and management operations.
"""

import json

from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from .models import (
    LicenseActivation,
    LicenseKey,
    LicensePool,
)

DEVICE_INFO_MAX_BYTES = 4096
DEVICE_INFO_MAX_KEYS = 20
DEVICE_INFO_MAX_STRING = 255


def validate_device_info(value):
    """Device details a buyer's software may send: a small, flat object of plain values.

    At most 20 keys and 4 KB as JSON; values are text, numbers, true/false or
    null; keys and text at most 255 characters and without NUL characters (the
    database cannot store them).
    """
    if not isinstance(value, dict):
        raise serializers.ValidationError(_("Device details must be a JSON object."))
    if len(value) > DEVICE_INFO_MAX_KEYS:
        raise serializers.ValidationError(
            _("Device details can have at most %(count)d entries.")
            % {"count": DEVICE_INFO_MAX_KEYS}
        )
    for name, item in value.items():
        texts = [name]
        if isinstance(item, str):
            texts.append(item)
        elif item is not None and not isinstance(item, (bool, int, float)):
            raise serializers.ValidationError(
                _("Device details can only hold text, numbers, true/false or null.")
            )
        for text in texts:
            if len(text) > DEVICE_INFO_MAX_STRING:
                raise serializers.ValidationError(
                    _("Device details: names and text can be at most %(count)d characters.")
                    % {"count": DEVICE_INFO_MAX_STRING}
                )
            if "\x00" in text:
                raise serializers.ValidationError(
                    _("Device details cannot contain NUL characters.")
                )
    if len(json.dumps(value, ensure_ascii=False).encode("utf-8")) > DEVICE_INFO_MAX_BYTES:
        raise serializers.ValidationError(
            _("Device details can be at most %(size)d bytes.") % {"size": DEVICE_INFO_MAX_BYTES}
        )
    return value


class LicenseActivationSerializer(serializers.ModelSerializer):
    """A device's own activation, as the public licence API returns it to that device.

    Only the activation just made is returned, never the key's other devices:
    their identifiers are what deactivation takes. The IP address and device
    details stay with the merchant (admin) and the key's owner (customer account).
    """

    class Meta:
        model = LicenseActivation
        fields = [
            "id",
            "device_name",
            "device_identifier",
            "activated_at",
            "deactivated_at",
            "is_active",
        ]
        read_only_fields = fields


class LicenseKeySerializer(serializers.ModelSerializer):
    """A licence key as the public licence API shows it to anyone holding the key.

    Counts only: the devices themselves are not listed.
    """

    product_id = serializers.SerializerMethodField()
    remaining_activations = serializers.SerializerMethodField()
    is_expired = serializers.SerializerMethodField()

    class Meta:
        model = LicenseKey
        fields = [
            "id",
            "key",
            "key_type",
            "product_id",
            "status",
            "max_activations",
            "current_activations",
            "remaining_activations",
            "expires_at",
            "is_lifetime",
            "is_expired",
            "issued_at",
            "first_activated_at",
            "last_activated_at",
        ]
        read_only_fields = fields  # All fields are read-only for security

    def get_product_id(self, obj) -> int | None:
        """The product the key is for (None when it is tied to none)"""
        return obj.licensed_product_id

    def get_remaining_activations(self, obj):
        """Calculate remaining activation slots"""
        return max(0, obj.max_activations - obj.current_activations)

    def get_is_expired(self, obj):
        """Check if license is expired"""
        from django.utils import timezone

        if obj.is_lifetime or not obj.expires_at:
            return False
        return timezone.now() > obj.expires_at


class LicenseValidationRequestSerializer(serializers.Serializer):
    """Serializer for license validation requests"""

    key = serializers.CharField(
        max_length=255, required=True, help_text=_("License key to validate")
    )
    product_id = serializers.IntegerField(
        required=False, help_text=_("Optional product ID to validate key against")
    )


class LicenseValidationResponseSerializer(serializers.Serializer):
    """Serializer for license validation responses"""

    valid = serializers.BooleanField()
    message = serializers.CharField()
    license_info = LicenseKeySerializer(required=False, allow_null=True)
    errors = serializers.ListField(child=serializers.CharField(), required=False)


class LicenseActivationRequestSerializer(serializers.Serializer):
    """Serializer for license activation requests"""

    key = serializers.CharField(
        max_length=255, required=True, help_text=_("License key to activate")
    )
    device_fingerprint = serializers.CharField(
        max_length=255, required=True, help_text=_("Unique device identifier")
    )
    product_id = serializers.IntegerField(
        required=False,
        help_text=_("Optional product ID: the key is refused unless it is for this product"),
    )
    device_name = serializers.CharField(
        max_length=255,
        required=False,
        allow_blank=True,
        help_text=_("Human-readable device name (e.g., 'John's MacBook Pro')"),
    )
    device_info = serializers.DictField(
        required=False,
        child=serializers.JSONField(allow_null=True),
        validators=[validate_device_info],
        help_text=_(
            "Additional device information (OS, version, etc.): up to 20 entries of text "
            "(255 characters at most), numbers, true/false or null; 4 KB at most"
        ),
    )


class LicenseActivationResponseSerializer(serializers.Serializer):
    """Serializer for license activation responses"""

    success = serializers.BooleanField()
    message = serializers.CharField()
    activation = LicenseActivationSerializer(required=False, allow_null=True)
    license_info = LicenseKeySerializer(required=False, allow_null=True)
    errors = serializers.ListField(child=serializers.CharField(), required=False)


class LicenseDeactivationRequestSerializer(serializers.Serializer):
    """Serializer for license deactivation requests"""

    key = serializers.CharField(max_length=255, required=True, help_text=_("License key"))
    device_fingerprint = serializers.CharField(
        max_length=255, required=True, help_text=_("Device fingerprint to deactivate")
    )


class LicenseDeactivationResponseSerializer(serializers.Serializer):
    """Serializer for license deactivation responses"""

    success = serializers.BooleanField()
    message = serializers.CharField()
    license_info = LicenseKeySerializer(required=False, allow_null=True)


class LicensePoolSerializer(serializers.ModelSerializer):
    """Serializer for license pools (admin use)"""

    product_name = serializers.CharField(source="product.name", read_only=True)
    progress = serializers.IntegerField(source="progress_percentage", read_only=True)
    available_count = serializers.IntegerField(source="available_keys_count", read_only=True)

    class Meta:
        model = LicensePool
        fields = [
            "id",
            "name",
            "description",
            "product",
            "product_name",
            "license_template",
            "total_keys",
            "keys_generated",
            "keys_distributed",
            "available_count",
            "progress",
            "status",
            "key_type",
            "max_activations",
            "expires_after_days",
            "pool_expires_at",
            "created_at",
            "created_by",
        ]
        read_only_fields = [
            "id",
            "keys_generated",
            "keys_distributed",
            "status",
            "created_at",
            "created_by",
        ]


class BulkGenerateRequestSerializer(serializers.Serializer):
    """Serializer for bulk license generation requests"""

    pool_id = serializers.IntegerField(
        required=True, help_text=_("License pool ID to generate keys for")
    )
    count = serializers.IntegerField(
        required=False,
        min_value=1,
        max_value=10000,
        help_text=_("Number of keys to generate (defaults to pool.total_keys)"),
    )


class BulkGenerateResponseSerializer(serializers.Serializer):
    """Serializer for bulk generation responses"""

    success = serializers.BooleanField()
    message = serializers.CharField()
    pool = LicensePoolSerializer(required=False, allow_null=True)
    keys_generated = serializers.IntegerField(required=False)
    task_id = serializers.CharField(
        required=False, help_text=_("Celery task ID for background generation (if async)")
    )


class LicenseInfoRequestSerializer(serializers.Serializer):
    """Serializer for license information requests"""

    key = serializers.CharField(
        max_length=255, required=True, help_text=_("License key to get information for")
    )
