import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models

# Customers were told about these orders when they were created. Counting them all as
# placed makes sure that nobody gets a confirmation for an old order.
FILL = """
    INSERT INTO orders_orderplacement (order_id, placed_at)
    SELECT id, created_at FROM orders_order
"""


class Migration(migrations.Migration):
    dependencies = [
        ("orders", "0007_order_shipping_method_name"),
    ]

    operations = [
        migrations.CreateModel(
            name="OrderPlacement",
            fields=[
                (
                    "order",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        primary_key=True,
                        related_name="placement",
                        serialize=False,
                        to="orders.order",
                    ),
                ),
                ("placed_at", models.DateTimeField(default=django.utils.timezone.now)),
            ],
            options={
                "verbose_name": "order placement",
                "verbose_name_plural": "order placements",
            },
        ),
        migrations.RunSQL(FILL, migrations.RunSQL.noop),
    ]
