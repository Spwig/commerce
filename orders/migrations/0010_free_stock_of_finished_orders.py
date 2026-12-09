from django.db import migrations, models
from django.db.models import F, Max, Q, Sum
from django.db.models.functions import Coalesce

REASON = "Shipped with earlier orders"


def free_stock_of_finished_orders(apps, schema_editor):
    """
    Take the goods of earlier shipped orders out of stock, and stop reserving them.

    Until this version, marking an order as shipped did not take its goods out of stock. They
    stayed there, and reserved, for good. The stock and the reserved number go down together,
    so what can be sold stays the same. If the stock was recounted after they were delivered,
    its number is already right, and only the reservation goes.

    Cancelled orders that were perhaps never shipped still reserve their goods too. They are
    left as they are: staff may have shipped them without a tracking number, or raised the stock
    by hand to sell the goods anyway. Selling goods that are not there would be worse.
    """
    OrderItem = apps.get_model("orders", "OrderItem")
    StockItem = apps.get_model("catalog", "StockItem")
    StockMovement = apps.get_model("catalog", "StockMovement")
    StockReservation = apps.get_model("catalog", "StockReservation")

    # These did leave the stock at the time
    OrderItem.objects.filter(stock_allocated=True, stock_fulfilled=True).update(
        stock_taken=F("quantity")
    )
    holding = OrderItem.objects.filter(
        stock_allocated=True, stock_fulfilled=False, warehouse__isnull=False
    )
    was_sent = Q(order__delivered_at__isnull=False) | ~Q(order__tracking_number="")
    shipped = holding.filter(
        Q(order__status__in=("shipped", "delivered"))
        | (Q(order__status__in=("cancelled", "refunded")) & was_sent)
    )

    def units(lines):
        """Return the units of order lines by product, variant and warehouse."""
        lines = lines.filter(product__track_inventory=True).order_by()
        rows = lines.values_list("product_id", "variant_id", "warehouse_id")
        return {tuple(row[:3]): row[3] for row in rows.annotate(Sum("quantity"))}

    gone = units(shipped)
    held = units(holding.exclude(pk__in=shipped.values("pk")))
    in_carts = dict(
        StockReservation.objects.order_by().values_list("stock_item_id").annotate(Sum("quantity"))
    )
    counted = dict(
        StockMovement.objects.filter(movement_type="recount")
        .order_by()
        .values_list("stock_item_id")
        .annotate(Max("created_at"))
    )

    # Places where less than the shipped units is missing from the stock, and how much is
    partly, count_dates = dict.fromkeys(gone, 0), {}
    products = {key[0] for key in gone}
    for stock in StockItem.objects.select_for_update().filter(product__in=products).order_by("pk"):
        key = (stock.product_id, stock.variant_id, stock.warehouse_id)
        # Staff can edit the reserved number, so free no more than nobody else holds
        unclaimed = max(0, stock.allocated - held.get(key, 0) - in_carts.get(stock.pk, 0))
        left = min(gone.get(key, 0), unclaimed)
        count_dates[key] = counted.get(stock.pk)
        before_count = 0
        if key in gone and stock.pk in counted:
            before_count = shipped.filter(
                product=stock.product_id,
                variant=stock.variant_id,
                warehouse=stock.warehouse_id,
                order__delivered_at__lt=counted[stock.pk],
            ).aggregate(total=Coalesce(Sum("quantity"), 0))["total"]
        # With more reserved than there is, nothing can be sold, and that stays so
        on_hand = stock.on_hand - min(max(left - before_count, 0), max(stock.on_hand, 0))
        missing = stock.on_hand - on_hand + before_count
        if missing >= gone.get(key, 0):
            partly.pop(key, None)
        else:
            partly[key] = missing
        if not left:
            continue
        StockItem.objects.filter(pk=stock.pk).update(
            allocated=F("allocated") - left, on_hand=on_hand
        )
        if on_hand != stock.on_hand:
            StockMovement.objects.create(
                stock_item=stock,
                movement_type="adjustment",
                quantity=on_hand - stock.on_hand,
                previous_quantity=stock.on_hand,
                new_quantity=on_hand,
                reason=REASON,
            )
    for (product, variant, warehouse), missing in partly.items():
        lines = shipped.filter(product=product, variant=variant, warehouse=warehouse)
        # Those that were gone when the stock was counted are missing for certain
        count_date = count_dates.get((product, variant, warehouse))
        first = lines.filter(order__delivered_at__lt=count_date) if count_date else lines.none()
        first = dict(first.order_by("pk").values_list("pk", "quantity"))
        rest = dict(lines.order_by("pk").values_list("pk", "quantity"))
        for pk, quantity in (first | rest).items():
            taken = min(quantity, missing)
            missing -= taken
            OrderItem.objects.filter(pk=pk).update(stock_fulfilled=True, stock_taken=taken)
    shipped.update(stock_fulfilled=True, stock_taken=F("quantity"))
    # Some of them have come back at a till since. Those are in stock, and not out any more.
    returns = StockMovement.objects.filter(movement_type="return", order__isnull=False).order_by()
    for order, product, variant, back in returns.values_list(
        "order", "stock_item__product", "stock_item__variant"
    ).annotate(Sum("quantity")):
        for item in OrderItem.objects.filter(
            order=order, product=product, variant=variant, stock_taken__gt=0
        ).order_by("pk"):
            came_back = min(item.stock_taken, back)
            back -= came_back
            OrderItem.objects.filter(pk=item.pk).update(stock_taken=item.stock_taken - came_back)
    # If one of these is reopened, its goods are reserved again
    OrderItem.objects.filter(
        order__status__in=("cancelled", "refunded"), stock_allocated=False, stock_fulfilled=False
    ).update(stock_released=True)
    # Those that reserved nothing too: marking them as delivered must not deduct them now
    OrderItem.objects.filter(order__status__in=("shipped", "delivered")).update(
        stock_fulfilled=True
    )


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0015_license_trigger_help"),
        ("orders", "0009_refund_customer_told_at"),
    ]

    operations = [
        migrations.AddField(
            model_name="orderitem",
            name="stock_taken",
            field=models.PositiveIntegerField(
                default=0,
                editable=False,
                help_text="Units that left the stock for this item and have not come back",
            ),
        ),
        migrations.AddField(
            model_name="orderitem",
            name="stock_refunded",
            field=models.PositiveIntegerField(
                default=0,
                editable=False,
                help_text="Units that were refunded before shipping, so that they are not sent or reserved",
            ),
        ),
        migrations.AddField(
            model_name="orderitem",
            name="stock_released",
            field=models.BooleanField(
                default=False,
                editable=False,
                help_text="Whether the stock of this item was freed because its order was closed. It is "
                "reserved again if the order is reopened",
            ),
        ),
        migrations.RunPython(free_stock_of_finished_orders, migrations.RunPython.noop),
    ]
