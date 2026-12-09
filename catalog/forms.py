"""
Forms for Catalog app admin customization
"""

import json
from decimal import Decimal, InvalidOperation

from django import forms
from django.core.validators import DecimalValidator
from django.utils.translation import gettext_lazy as _

from .models import ProductAttributeAssignment, ProductVariant

# Gift card denominations are stored as a JSON list but are later purchased as
# money amounts, so each entry must satisfy the same constraints as the
# purchase-amount DecimalFields on the model (max_digits=10, decimal_places=2).
# The validator rejects non-finite values (Infinity/NaN) and any excess
# precision or magnitude, so a parsed Decimal is safe to convert to float.
DENOMINATION_VALIDATOR = DecimalValidator(max_digits=10, decimal_places=2)


class CommaSeparatedDecimalField(forms.CharField):
    """
    A form field that accepts comma-separated decimal values and stores them as a JSON list.

    Input: "25, 50, 100, 200"
    Output (to model): [25, 50, 100, 200]

    This provides a user-friendly interface for entering gift card denominations
    without requiring merchants to understand JSON syntax.
    """

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("help_text", _("Enter amounts separated by commas (e.g., 25, 50, 100)"))
        kwargs.setdefault("required", False)
        super().__init__(*args, **kwargs)

    def prepare_value(self, value):
        """
        Convert JSON list to comma-separated string for display.
        [25, 50, 100] -> "25, 50, 100"
        """
        if value is None:
            return ""

        if isinstance(value, str):
            # If it's already a string (e.g., from form POST), return as is
            # but check if it's JSON first
            try:
                value = json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return value

        if isinstance(value, list):
            # Format numbers nicely - remove trailing zeros for whole numbers
            formatted = []
            for v in value:
                if isinstance(v, (int, float, Decimal)):
                    if v == int(v):
                        formatted.append(str(int(v)))
                    else:
                        formatted.append(str(v))
                else:
                    formatted.append(str(v))
            return ", ".join(formatted)

        return str(value) if value else ""

    def to_python(self, value):
        """
        Convert comma-separated string to Python list.
        "25, 50, 100" -> [25, 50, 100]
        """
        if not value:
            return []

        # Handle case where value is already a list
        if isinstance(value, list):
            return value

        # Split by comma and process each value
        result = []
        parts = value.split(",")

        for part in parts:
            part = part.strip()
            if not part:
                continue

            try:
                # Parse as Decimal first to preserve the merchant's exact input.
                decimal_val = Decimal(part)
            except (InvalidOperation, ValueError):
                raise forms.ValidationError(
                    _('Invalid value "%(value)s". Please enter numbers only, separated by commas.'),
                    code="invalid",
                    params={"value": part},
                )

            # Validate the amount against the purchase constraints *before*
            # converting to float. This rejects non-finite values (Infinity/NaN)
            # and anything exceeding 10 digits or 2 decimal places, so the stored
            # value can never silently differ from the input (e.g. 1.0000000000000001
            # collapsing to 1.0) or become a non-finite float the database rejects.
            try:
                DENOMINATION_VALIDATOR(decimal_val)
            except forms.ValidationError:
                raise forms.ValidationError(
                    _(
                        'Invalid value "%(value)s". Amounts may have at most 10 digits '
                        "and 2 decimal places."
                    ),
                    code="invalid",
                    params={"value": part},
                )

            # The value is now finite and within range, so int()/float() are safe.
            if decimal_val == int(decimal_val):
                result.append(int(decimal_val))
            else:
                result.append(float(decimal_val))

        return result

    def validate(self, value):
        """Validate that all values are positive numbers."""
        super().validate(value)

        if value:
            for v in value:
                if v <= 0:
                    raise forms.ValidationError(
                        _("All amounts must be positive numbers. Found: %(value)s"),
                        code="invalid",
                        params={"value": v},
                    )


class ProductVariantForm(forms.ModelForm):
    """
    Custom form for ProductVariant with context-aware attribute filtering.

    Only shows attribute values for attributes that are assigned to the product.
    This prevents merchants from seeing irrelevant attribute values.
    """

    class Meta:
        model = ProductVariant
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Note: The actual queryset filtering is handled by ProductVariantInline.formfield_for_manytomany
        # This form primarily handles other customizations and validations

        if "selected_attributes" not in self.fields:
            return

        # All variant forms in an inline share one parent product, so the inline
        # precomputes the product's attribute-assignment state once (see
        # ProductVariantInline.get_formset) and stashes it on the form class.
        # Reading it here avoids both dereferencing the product FK and repeating
        # an identical existence query for every variant (an N+1 pattern).
        if hasattr(self, "_product_has_assigned_attrs"):
            product_known = self._parent_product is not None
            has_assigned_attrs = self._product_has_assigned_attrs
        else:
            # Fallback when the form is used outside the inline: resolve from the
            # already-loaded product_id without dereferencing the FK.
            product_id = self.instance.product_id if self.instance else None
            product_known = product_id is not None
            has_assigned_attrs = product_known and (
                ProductAttributeAssignment.objects.filter(product_id=product_id).exists()
            )

        if not product_known:
            return

        if has_assigned_attrs:
            self.fields["selected_attributes"].help_text = _(
                "Select attribute values for this variant. "
                "Only values for attributes assigned to this product are shown."
            )
        else:
            self.fields["selected_attributes"].help_text = _(
                "No attributes assigned to this product yet. "
                "Add attributes in the 'Product Attributes & Variations' section above."
            )
