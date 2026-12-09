from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("orders", "0006_order_amounts_in_order_currency"),
    ]

    operations = [
        migrations.AddField(
            model_name="order",
            name="shipping_method_name",
            field=models.CharField(
                blank=True,
                default="",
                help_text="The shipping method the customer chose, as it was called at the time",
                max_length=200,
                verbose_name="shipping method",
            ),
        ),
    ]
