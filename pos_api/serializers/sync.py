from decimal import Decimal

from rest_framework import serializers


class POSOfflineManualDiscountSerializer(serializers.Serializer):
    """A manual discount the till gave offline, on a line or on the whole sale."""

    # What the till took off, in the sale's currency
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.00"))
    # The percentage it was given as, when it was; the amount is then worked out from it
    percent = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        min_value=Decimal("0.00"),
        max_value=Decimal("100.00"),
        required=False,
        allow_null=True,
    )
    # The manager who approved a discount above the cashier's limit
    approved_by_id = serializers.IntegerField(required=False, allow_null=True)


class POSOfflineTransactionItemSerializer(serializers.Serializer):
    """Single item in an offline transaction."""

    product_id = serializers.IntegerField()
    variant_id = serializers.IntegerField(required=False, allow_null=True)
    quantity = serializers.IntegerField(min_value=1, max_value=9999)
    unit_price = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal("0.00")
    )
    manual_discount = POSOfflineManualDiscountSerializer(required=False, allow_null=True)
    # The cashier set this price themselves, with permission to change prices
    price_overridden = serializers.BooleanField(required=False, default=False)


class POSOfflinePaymentSerializer(serializers.Serializer):
    """Payment in an offline transaction."""

    method = serializers.ChoiceField(choices=["cash", "card", "gift_card"])
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.00"))
    amount_tendered = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False,
        allow_null=True,
        min_value=Decimal("0.00"),
    )
    card_last_four = serializers.CharField(required=False, allow_blank=True)
    card_reference = serializers.CharField(required=False, allow_blank=True)
    gift_card_code = serializers.CharField(required=False, allow_blank=True)


class POSOfflineTransactionSerializer(serializers.Serializer):
    """Single offline transaction for batch upload."""

    local_id = serializers.CharField(max_length=100)
    terminal_uuid = serializers.UUIDField()
    cashier_id = serializers.IntegerField()
    items = POSOfflineTransactionItemSerializer(many=True, allow_empty=False)
    payments = POSOfflinePaymentSerializer(many=True, allow_empty=False)
    # The vouchers the till applied to the sale, as their codes. Always sent by tills
    # from 1.9.2, [] when none; absent from a sale an older till recorded, whose
    # discount it never told (see upload_offline_transactions).
    voucher_codes = serializers.ListField(
        child=serializers.CharField(max_length=50),
        required=False,
        max_length=10,
    )
    # Tills from 1.9.2 send 2: voucher codes and manual discounts are recorded, and the
    # payments are the discounted total
    format = serializers.IntegerField(required=False, min_value=1, max_value=2)
    manual_discount = POSOfflineManualDiscountSerializer(required=False, allow_null=True)
    customer_id = serializers.IntegerField(required=False, allow_null=True)
    created_at = serializers.DateTimeField()

    def validate(self, attrs):
        """
        Reject malformed transactions, never ones whose money doesn't add up.

        Payments used to have to equal the item total. A sale with a voucher, or with tax
        added to its prices, never does, so it was refused for good although it had
        happened. The upload now prices the sale as the till does online and records any
        difference for staff (see upload_offline_transactions).
        """
        for payment in attrs["payments"]:
            if payment["method"] == "cash":
                tendered = payment.get("amount_tendered")
                if tendered is not None and tendered < payment["amount"]:
                    raise serializers.ValidationError(
                        "Cash tendered cannot be less than the cash payment amount."
                    )
        return attrs


class POSOfflineUploadSerializer(serializers.Serializer):
    """Batch offline transaction upload."""

    transactions = POSOfflineTransactionSerializer(many=True)


class POSOfflineStockAdjustmentItemSerializer(serializers.Serializer):
    """Single offline stock adjustment."""

    idempotency_key = serializers.CharField(max_length=64)
    product_id = serializers.IntegerField()
    variant_id = serializers.IntegerField(required=False, allow_null=True)
    adjustment_type = serializers.ChoiceField(choices=["receive", "damage", "recount", "return"])
    quantity = serializers.IntegerField(min_value=0)
    reason = serializers.CharField(min_length=1)
    created_at = serializers.DateTimeField(required=False)


class POSOfflineStockAdjustmentUploadSerializer(serializers.Serializer):
    """Batch offline stock adjustment upload."""

    adjustments = POSOfflineStockAdjustmentItemSerializer(many=True)


class POSOrderSyncItemSerializer(serializers.Serializer):
    """Order line item for offline sync."""

    id = serializers.IntegerField()
    product_id = serializers.IntegerField()
    product_name = serializers.CharField()
    variant_name = serializers.CharField(allow_null=True, allow_blank=True)
    sku = serializers.CharField(allow_blank=True)
    quantity = serializers.IntegerField()
    unit_price = serializers.DecimalField(max_digits=10, decimal_places=2)
    line_total = serializers.DecimalField(max_digits=10, decimal_places=2)


class POSOrderSyncPaymentSerializer(serializers.Serializer):
    """Payment detail for offline sync."""

    method = serializers.CharField()
    method_display = serializers.CharField()
    amount = serializers.DecimalField(max_digits=10, decimal_places=2)
    amount_tendered = serializers.DecimalField(max_digits=10, decimal_places=2, allow_null=True)
    change_given = serializers.DecimalField(max_digits=10, decimal_places=2, allow_null=True)
    card_last_four = serializers.CharField(allow_blank=True)


class POSOrderSyncSerializer(serializers.Serializer):
    """Full order for offline sync cache."""

    id = serializers.IntegerField()
    order_number = serializers.CharField()
    status = serializers.CharField()
    channel = serializers.CharField()
    items = POSOrderSyncItemSerializer(many=True)
    payments = POSOrderSyncPaymentSerializer(many=True)
    subtotal = serializers.DecimalField(max_digits=10, decimal_places=2)
    tax_amount = serializers.DecimalField(max_digits=10, decimal_places=2)
    discount_amount = serializers.DecimalField(max_digits=10, decimal_places=2)
    total = serializers.DecimalField(max_digits=10, decimal_places=2)
    currency = serializers.CharField()
    customer_name = serializers.CharField(allow_null=True, allow_blank=True)
    customer_email = serializers.CharField(allow_null=True, allow_blank=True)
    cashier_name = serializers.CharField(allow_null=True, allow_blank=True)
    terminal_name = serializers.CharField(allow_null=True, allow_blank=True)
    item_count = serializers.IntegerField()
    payment_methods = serializers.ListField(child=serializers.CharField())
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class POSSyncStatusSerializer(serializers.Serializer):
    """Sync status response."""

    server_time = serializers.DateTimeField()
    total_products = serializers.IntegerField()
    total_customers = serializers.IntegerField()
