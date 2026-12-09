"""
Revoke headless API tokens held by accounts with 2FA.

Until now ``/api/accounts/login/`` issued these for a password alone, even when
the account had 2FA. The login now asks for a 2FA code first, so tokens issued
before cannot be told apart from ones obtained with only a stolen password.
Affected customers and staff sign in again on headless storefronts.
"""

from django.db import migrations

CODE_AUTHENTICATOR_TYPES = ["totp", "webauthn"]


def revoke_tokens(apps, schema_editor):
    Token = apps.get_model("authtoken", "Token")
    Authenticator = apps.get_model("mfa", "Authenticator")
    user_ids = Authenticator.objects.filter(type__in=CODE_AUTHENTICATOR_TYPES).values("user_id")
    Token.objects.filter(user_id__in=user_ids).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0002_initial"),
        ("authtoken", "0003_tokenproxy"),
        ("mfa", "0002_authenticator_timestamps"),
    ]

    operations = [
        migrations.RunPython(revoke_tokens, migrations.RunPython.noop, elidable=True),
    ]
