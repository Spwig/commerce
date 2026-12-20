import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("affiliate", "0016_payout_unlinked_commission_ids"),
        ("payout_providers", "0002_payoutprovideraccount_unique_default_payout_provider_per_type"),
    ]

    operations = [
        migrations.AlterField(
            model_name="payout",
            name="provider_account",
            field=models.ForeignKey(
                blank=True,
                help_text="Payout provider account used to process this payment",
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="payouts",
                to="payout_providers.payoutprovideraccount",
                verbose_name="provider account",
            ),
        ),
    ]
