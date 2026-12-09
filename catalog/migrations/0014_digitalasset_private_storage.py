from django.db import migrations, models

import core.storage


class Migration(migrations.Migration):
    """Record the private storage on DigitalAsset.file. No database change."""

    dependencies = [
        ("catalog", "0013_salesregion_slug_salesregion_unique_market_slug"),
    ]

    operations = [
        migrations.AlterField(
            model_name="digitalasset",
            name="file",
            field=models.FileField(
                help_text="Digital file stored in MinIO (S3-compatible storage)",
                storage=core.storage.digital_assets_storage,
                upload_to="digital-assets/%Y/%m/",
                verbose_name="File",
            ),
        ),
    ]
