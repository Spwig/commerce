# Records the moment this store started expiring loyalty points and referral
# store credit automatically. Balances whose expiry date passed before this
# moment are the backlog: the scheduled sweeps leave them alone, and the
# merchant decides about them with `manage.py expiry_backlog --apply`.

from django.db import migrations, models
from django.utils import timezone


def stamp_upgrade_moment(apps, schema_editor):
    """Record now as the start of automatic expiry for each balance type."""
    ExpiryEnforcement = apps.get_model("loyalty", "ExpiryEnforcement")
    now = timezone.now()
    for kind in ("loyalty_points", "referral_credit"):
        ExpiryEnforcement.objects.get_or_create(kind=kind, defaults={"enforced_from": now})


class Migration(migrations.Migration):
    dependencies = [
        ("loyalty", "0005_add_reversal_uniqueness"),
    ]

    operations = [
        migrations.CreateModel(
            name="ExpiryEnforcement",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True, primary_key=True, serialize=False, verbose_name="ID"
                    ),
                ),
                (
                    "kind",
                    models.CharField(
                        choices=[
                            ("loyalty_points", "Loyalty points"),
                            ("referral_credit", "Referral store credit"),
                        ],
                        max_length=40,
                        unique=True,
                        verbose_name="Balance type",
                    ),
                ),
                (
                    "enforced_from",
                    models.DateTimeField(
                        help_text=(
                            "Balances whose expiry date falls after this moment expire "
                            "automatically. Earlier ones are left alone until the backlog is "
                            "applied by hand."
                        ),
                        verbose_name="Expiry enforced from",
                    ),
                ),
                (
                    "processed_through",
                    models.DateTimeField(
                        blank=True,
                        help_text=(
                            "Expiry dates up to this moment have been handled by the scheduled "
                            "sweep."
                        ),
                        null=True,
                        verbose_name="Processed through",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "verbose_name": "Expiry enforcement",
                "verbose_name_plural": "Expiry enforcement",
            },
        ),
        migrations.RunPython(stamp_upgrade_moment, migrations.RunPython.noop),
    ]
