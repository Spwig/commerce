from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("affiliate", "0014_payout_legacy_batch_id"),
    ]

    operations = [
        migrations.AddField(
            model_name="payout",
            name="reported_taken_back",
            field=models.CharField(
                blank=True,
                editable=False,
                help_text=(
                    "What the payout provider last reported when it said this payout's money "
                    "was refunded, reversed or returned, while it awaits staff"
                ),
                max_length=20,
                verbose_name="reported taken back",
            ),
        ),
        migrations.AddField(
            model_name="payout",
            name="resolved_report",
            field=models.CharField(
                blank=True,
                editable=False,
                help_text=(
                    "The provider's report staff already resolved. The same report again does "
                    "not hold the payout a second time."
                ),
                max_length=20,
                verbose_name="report staff resolved",
            ),
        ),
    ]
