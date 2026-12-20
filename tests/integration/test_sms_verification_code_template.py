"""
Every store has an SMS template for verification codes.

Verifying a phone number sends the "verification_code" template, so a data migration adds
one where there is none. A store that already has its own keeps it, active or not, and
running the migration again changes nothing.

The migration's function runs here against the current models. Tests that flush the
database (TransactionTestCase) remove the row the migration made, so these tests set up the
state they need themselves.
"""

import importlib

import pytest
from django.apps import apps

from sms_system.models import SMSTemplate

pytestmark = [pytest.mark.django_db, pytest.mark.integration]

MIGRATION = "sms_system.migrations.0003_default_verification_code_template"


def _run_the_migration():
    importlib.import_module(MIGRATION).add_verification_code_template(apps, None)


def test_store_without_a_verification_code_template_gets_one():
    SMSTemplate.objects.filter(template_type="verification_code").delete()

    _run_the_migration()

    template = SMSTemplate.objects.get(template_type="verification_code")
    assert template.is_active is True
    assert template.render({"code": "482913", "expiry_minutes": 15}) == (
        "Your verification code is 482913. It expires in 15 minutes. Don't share it with anyone."
    )


def test_store_keeps_its_own_verification_code_template():
    SMSTemplate.objects.update_or_create(
        template_type="verification_code",
        defaults={"name": "Our code text", "message": "Code: {code}", "is_active": False},
    )

    _run_the_migration()

    [template] = SMSTemplate.objects.filter(template_type="verification_code")
    assert (template.name, template.message, template.is_active) == (
        "Our code text",
        "Code: {code}",
        False,
    )


def test_running_the_template_migration_again_changes_nothing():
    SMSTemplate.objects.filter(template_type="verification_code").delete()
    _run_the_migration()
    first = SMSTemplate.objects.get(template_type="verification_code")

    _run_the_migration()

    [again] = SMSTemplate.objects.filter(template_type="verification_code")
    assert (again.pk, again.message, again.updated_at) == (
        first.pk,
        first.message,
        first.updated_at,
    )


def test_other_sms_templates_are_left_alone():
    SMSTemplate.objects.filter(template_type="verification_code").delete()
    SMSTemplate.objects.update_or_create(
        template_type="shipping_update",
        defaults={"name": "Shipping", "message": "Shipped: {order}", "is_active": True},
    )
    before = set(SMSTemplate.objects.values_list("template_type", "message"))

    _run_the_migration()

    after = set(SMSTemplate.objects.values_list("template_type", "message"))
    assert after - before == {
        (
            "verification_code",
            "Your verification code is {code}. It expires in {expiry_minutes} minutes. "
            "Don't share it with anyone.",
        )
    }
