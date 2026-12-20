"""
The format a till uploads offline sales in.

The time this migration is applied is when the store moved to 1.9.2: an old-format offline
sale made before it, and uploaded within 30 days of it, may count its unrecorded discount
as given (see pos_api.views.sync.offline_format_2_since).
"""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("pos_app", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="posterminal",
            name="offline_format",
            field=models.PositiveSmallIntegerField(
                blank=True,
                help_text=(
                    "The newest format this terminal has uploaded offline sales in. Once it is "
                    "2, a sale in the old format from it is refused."
                ),
                null=True,
                verbose_name="offline upload format",
            ),
        ),
        migrations.AddField(
            model_name="posterminal",
            name="offline_format_since",
            field=models.DateTimeField(
                blank=True,
                help_text="When this terminal first uploaded offline sales in its newest format.",
                null=True,
                verbose_name="offline upload format since",
            ),
        ),
    ]
