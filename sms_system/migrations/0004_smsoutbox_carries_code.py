from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("sms_system", "0003_default_verification_code_template"),
    ]

    operations = [
        migrations.AddField(
            model_name="smsoutbox",
            name="carries_code",
            field=models.BooleanField(
                default=True,
                help_text="Whether this text may carry a sign-in or verification code",
                verbose_name="carries a code",
            ),
        ),
    ]
