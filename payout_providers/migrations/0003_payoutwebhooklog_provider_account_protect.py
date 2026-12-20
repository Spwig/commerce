import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("payout_providers", "0002_payoutprovideraccount_unique_default_payout_provider_per_type"),
    ]

    operations = [
        migrations.AlterField(
            model_name="payoutwebhooklog",
            name="provider_account",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="webhook_logs",
                to="payout_providers.payoutprovideraccount",
            ),
        ),
    ]
