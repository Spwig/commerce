from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("affiliate", "0015_payout_resolved_report"),
    ]

    operations = [
        migrations.AddField(
            model_name="payout",
            name="unlinked_commission_ids",
            field=models.JSONField(
                blank=True,
                default=list,
                editable=False,
                help_text=(
                    "Commissions staff took out of this payout, linked to it by mistake. It is "
                    "never matched to commissions automatically again; its unmatched part is for "
                    "staff to settle."
                ),
                verbose_name="commissions taken out by staff",
            ),
        ),
    ]
