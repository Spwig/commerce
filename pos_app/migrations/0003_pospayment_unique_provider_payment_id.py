"""
One card reader payment pays for one sale.

Before the constraint, a payment id recorded on more than one sale is kept on its first
payment only; the later ones keep it with "#replayed-<their pk>" appended, so nothing is
lost and the constraint can hold.
"""

from django.db import migrations, models


def mark_replayed_payments(apps, schema_editor):
    POSPayment = apps.get_model("pos_app", "POSPayment")
    seen = set()
    for payment in (
        POSPayment.objects.exclude(provider_payment_id="")
        .order_by("pk")
        .only("pk", "provider_payment_id")
    ):
        if payment.provider_payment_id in seen:
            replayed = f"{payment.provider_payment_id}#replayed-{payment.pk}"[:255]
            POSPayment.objects.filter(pk=payment.pk).update(provider_payment_id=replayed)
        else:
            seen.add(payment.provider_payment_id)


class Migration(migrations.Migration):
    dependencies = [
        ("pos_app", "0002_terminal_offline_format"),
    ]

    operations = [
        migrations.RunPython(mark_replayed_payments, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name="pospayment",
            constraint=models.UniqueConstraint(
                condition=models.Q(("provider_payment_id", ""), _negated=True),
                fields=("provider_payment_id",),
                name="uniq_pospayment_provider_payment_id",
            ),
        ),
    ]
