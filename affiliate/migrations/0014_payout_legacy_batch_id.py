from django.db import migrations, models


def mark_payouts_sent_under_their_reference(apps, schema_editor):
    """Payouts already given a request id were sent with it as PayPal's batch id.

    A retry must keep that id: under a new one PayPal would not recognise the
    payout and would pay it again.
    """
    Payout = apps.get_model("affiliate", "Payout")
    Payout.objects.exclude(provider_request_id="").update(legacy_batch_id=True)


class Migration(migrations.Migration):
    dependencies = [
        ("affiliate", "0013_payout_last_status_checked_at"),
    ]

    operations = [
        migrations.AddField(
            model_name="payout",
            name="legacy_batch_id",
            field=models.BooleanField(
                default=False,
                editable=False,
                help_text=(
                    "First sent to PayPal by an earlier version, with its reference itself as "
                    "the batch id. Retries keep that id, so PayPal still recognises the payout."
                ),
                verbose_name="batch id is its reference",
            ),
        ),
        migrations.RunPython(mark_payouts_sent_under_their_reference, migrations.RunPython.noop),
    ]
