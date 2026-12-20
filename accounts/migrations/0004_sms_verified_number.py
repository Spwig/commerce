"""
Tie SMS verification to a number.

A code is now kept with the number it was sent to, and a verified customer with the
number they verified; texts go only to that number. Customers already marked verified
keep their verification for the number on their profile today.
"""

from django.db import migrations, models


def keep_verified_numbers(apps, schema_editor):
    CommunicationPreference = apps.get_model("accounts", "CommunicationPreference")
    CustomerProfile = apps.get_model("accounts", "CustomerProfile")

    verified = CommunicationPreference.objects.filter(sms_verified=True)
    phones = dict(
        CustomerProfile.objects.filter(user_id__in=verified.values("user_id"))
        .exclude(phone="")
        .values_list("user_id", "phone")
    )
    for pref in verified.filter(user_id__in=phones):
        pref.sms_verified_phone = phones[pref.user_id]
        pref.save(update_fields=["sms_verified_phone"])


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0003_revoke_api_tokens_of_2fa_accounts"),
    ]

    operations = [
        migrations.AddField(
            model_name="communicationpreference",
            name="sms_verification_phone",
            field=models.CharField(
                blank=True,
                default="",
                help_text="The number the verification code was sent to",
                max_length=20,
                verbose_name="SMS verification number",
            ),
        ),
        migrations.AddField(
            model_name="communicationpreference",
            name="sms_verified_phone",
            field=models.CharField(
                blank=True,
                default="",
                help_text="The number the customer verified. Texts go only to this number.",
                max_length=20,
                verbose_name="Verified SMS number",
            ),
        ),
        migrations.RunPython(keep_verified_numbers, migrations.RunPython.noop),
    ]
