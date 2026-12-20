"""
Keep the mailbox each blog subscriber's address reaches.

Other spellings of an address ("+tags", dots in Gmail addresses) reach the same mailbox, so a
subscribe request with one of them now finds the existing subscriber instead of adding another.
"""

from django.db import migrations, models


def _canonical_address(email):
    # As blog.subscription_limits.canonical_address, copied so this migration doesn't change
    # when that function does
    local, _, domain = email.strip().lower().rpartition("@")
    local = local.split("+", 1)[0]
    if domain in ("gmail.com", "googlemail.com"):
        local = local.replace(".", "")
        domain = "gmail.com"
    return f"{local}@{domain}"


def fill_canonical_emails(apps, schema_editor):
    BlogSubscriber = apps.get_model("blog", "BlogSubscriber")
    for subscriber in BlogSubscriber.objects.only("pk", "email").iterator():
        BlogSubscriber.objects.filter(pk=subscriber.pk).update(
            canonical_email=_canonical_address(subscriber.email)
        )


class Migration(migrations.Migration):
    dependencies = [
        ("blog", "0004_blogpost_page_template"),
    ]

    operations = [
        migrations.AddField(
            model_name="blogsubscriber",
            name="canonical_email",
            field=models.CharField(
                blank=True, db_index=True, default="", editable=False, max_length=254
            ),
        ),
        migrations.RunPython(fill_canonical_emails, migrations.RunPython.noop),
    ]
