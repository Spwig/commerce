"""
Label paid, refunded and gift card amounts with their order's currency.

They were saved without their currency column, which kept the model's default
(USD) in stores that sell in another currency. The amounts themselves have always
been in the order's currency, so only the label changes.
"""

from django.db import migrations
from django.db.models import F

FIELDS = ("amount_paid", "amount_refunded", "gift_card_discount")


def use_order_currency(apps, schema_editor):
    Order = apps.get_model("orders", "Order")
    for name in FIELDS:
        currency = f"{name}_currency"
        Order.objects.filter(**{currency: "USD"}).exclude(total_amount_currency="USD").update(
            **{currency: F("total_amount_currency")}
        )


class Migration(migrations.Migration):
    dependencies = [
        ("orders", "0005_alter_order_channel"),
    ]

    operations = [
        migrations.RunPython(use_order_currency, migrations.RunPython.noop, elidable=True),
    ]
