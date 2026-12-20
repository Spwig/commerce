"""
Give every store an SMS template for verification codes.

Verifying a phone number sends this template, and without one no code can go out. A store
that already has a verification code template keeps its own: this only adds one where there
is none, and running it again changes nothing.
"""

from django.db import migrations

# Whole sentences with named placeholders, so the text can be translated as it stands
DEFAULT_MESSAGE = (
    "Your verification code is {code}. It expires in {expiry_minutes} minutes. "
    "Don't share it with anyone."
)


def add_verification_code_template(apps, schema_editor):
    SMSTemplate = apps.get_model("sms_system", "SMSTemplate")
    SMSTemplate.objects.get_or_create(
        template_type="verification_code",
        defaults={"name": "Verification code", "message": DEFAULT_MESSAGE, "is_active": True},
    )


class Migration(migrations.Migration):
    dependencies = [
        ("sms_system", "0002_sandbox_logged_status"),
    ]

    operations = [
        migrations.RunPython(add_verification_code_template, migrations.RunPython.noop),
    ]
