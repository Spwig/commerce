"""End till sessions of accounts with two-factor sign-in.

Up to 1.9.1 the till signed these accounts in with their password alone. They sign in
again, and the till now asks for the code.
"""

from django.db import migrations
from django.utils import timezone

POS_DEVICE_PREFIX = "pos-"


def end_till_sessions(apps, schema_editor):
    Authenticator = apps.get_model("mfa", "Authenticator")
    MobileAuthToken = apps.get_model("admin_api", "MobileAuthToken")
    users = Authenticator.objects.filter(type__in=["totp", "webauthn"]).values("user_id")
    MobileAuthToken.objects.filter(
        user_id__in=users, device_id__startswith=POS_DEVICE_PREFIX, is_revoked=False
    ).update(
        is_revoked=True,
        revoked_at=timezone.now(),
        revoked_reason="Till sign-in without the second factor (1.9.2)",
    )


class Migration(migrations.Migration):
    dependencies = [
        ("admin_api", "0005_message_read_receipts"),
        ("mfa", "0001_initial"),
    ]

    operations = [migrations.RunPython(end_till_sessions, migrations.RunPython.noop)]
