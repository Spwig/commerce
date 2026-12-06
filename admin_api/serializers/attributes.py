"""
Attribute Serializers for Admin API

Serializers for product attribute management.
"""

from collections import Counter

from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from catalog.models import AttributeValue, ProductAttribute


class AdminAttributeValueSerializer(serializers.ModelSerializer):
    """Serializer for attribute values."""

    class Meta:
        model = AttributeValue
        fields = ["id", "value", "slug", "color_hex", "sort_order"]


class AdminAttributeListSerializer(serializers.ModelSerializer):
    """Serializer for attribute list with values."""

    values = AdminAttributeValueSerializer(many=True, read_only=True)
    value_count = serializers.SerializerMethodField()

    class Meta:
        model = ProductAttribute
        fields = [
            "id",
            "name",
            "slug",
            "type",
            "is_required",
            "sort_order",
            "values",
            "value_count",
        ]

    def get_value_count(self, obj):
        # Use the prefetched ``values`` cache (the attribute endpoints call
        # ``prefetch_related("values")``) rather than ``.count()``, which would
        # issue a separate COUNT query per object and cause an N+1 pattern when
        # serialising a list with ``many=True``.
        return len(obj.values.all())


class AttributeValueInputSerializer(serializers.Serializer):
    """Serializer for a single attribute value in creation payload."""

    value = serializers.CharField(max_length=100)
    color_hex = serializers.CharField(max_length=7, required=False, allow_blank=True, default="")
    sort_order = serializers.IntegerField(default=0, min_value=0)


class AttributeCreateSerializer(serializers.Serializer):
    """Serializer for creating an attribute with optional values."""

    name = serializers.CharField(max_length=100)
    type = serializers.ChoiceField(
        choices=[
            ("select", "Select"),
            ("color", "Color"),
            ("button", "Button"),
            ("radio", "Radio"),
        ],
        default="select",
    )
    is_required = serializers.BooleanField(default=True)
    sort_order = serializers.IntegerField(default=0, min_value=0)
    values = AttributeValueInputSerializer(many=True, required=False, default=list)

    def validate_name(self, value):
        if ProductAttribute.objects.filter(name=value).exists():
            raise serializers.ValidationError(_("An attribute with this name already exists."))
        return value


class AttributeAssignmentInputSerializer(serializers.Serializer):
    """Serializer for a single attribute assignment in the payload."""

    attribute_id = serializers.IntegerField(min_value=1)
    value_ids = serializers.ListField(child=serializers.IntegerField(min_value=1))
    sort_order = serializers.IntegerField(default=0, min_value=0)


class ProductAttributeAssignSerializer(serializers.Serializer):
    """Serializer for assigning attributes and their allowed values to a product."""

    assignments = AttributeAssignmentInputSerializer(many=True)

    def validate_assignments(self, value):
        if len(value) == 0:
            raise serializers.ValidationError(_("At least one assignment is required."))
        # Reject duplicate ``attribute_id`` entries: each assignment maps to a
        # single unique product/attribute record, so processing the same
        # attribute twice would silently overwrite the first entry's values and
        # sort order while double-counting it as both created and updated.
        id_counts = Counter(item["attribute_id"] for item in value)
        duplicate_ids = sorted(aid for aid, count in id_counts.items() if count > 1)
        if duplicate_ids:
            raise serializers.ValidationError(
                _("Duplicate attribute IDs in assignments: %(ids)s.")
                % {"ids": ", ".join(str(aid) for aid in duplicate_ids)}
            )
        return value
