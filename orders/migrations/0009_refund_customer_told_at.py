from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("orders", "0008_orderplacement"),
    ]

    operations = [
        migrations.AddField(
            model_name="refund",
            name="customer_told_at",
            field=models.DateTimeField(
                blank=True, editable=False, null=True, verbose_name="customer told at"
            ),
        ),
    ]
