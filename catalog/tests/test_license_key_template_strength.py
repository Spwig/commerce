"""
A licence key template must give keys with at least 60 random bits.

Keys are bearer secrets checked by an anonymous API, and a template could be
saved with, say, {RANDOM:4}: keys anyone could guess.
"""

import pytest
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.test import RequestFactory

from catalog.models import LicenseKeyTemplate
from tests.factories import UserFactory

pytestmark = [pytest.mark.django_db]

DEFAULT_SET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # 32 characters: 5 bits each


def _template(pattern, character_set=DEFAULT_SET, **fields):
    fields.setdefault("min_length", 1)
    fields.setdefault("max_length", 200)
    return LicenseKeyTemplate(
        name="App licence", pattern=pattern, character_set=character_set, **fields
    )


@pytest.mark.parametrize(
    ("pattern", "character_set"),
    [
        pytest.param("KEY-{RANDOM:4}-{CHECKSUM:2}", DEFAULT_SET, id="4-random-characters"),
        pytest.param("{RANDOM:11}", DEFAULT_SET, id="55-bits"),
        pytest.param("{RANDOM:6}-{RANDOM:5}", DEFAULT_SET, id="55-bits-in-two-groups"),
        pytest.param("{PREFIX}-{YYYY}-{SEQUENCE}", DEFAULT_SET, id="no-random-characters"),
        pytest.param("{RANDOM:40}", "AB", id="40-bits-from-two-characters"),
        pytest.param("{RANDOM:40}", "AAAAAAAAAA", id="one-distinct-character"),
    ],
)
def test_a_template_with_under_60_random_bits_is_refused(pattern, character_set):
    with pytest.raises(ValidationError) as refused:
        _template(pattern, character_set).full_clean()

    assert "pattern" in refused.value.message_dict
    assert "60" in " ".join(refused.value.message_dict["pattern"])


@pytest.mark.parametrize(
    ("pattern", "character_set"),
    [
        pytest.param("{RANDOM:12}", DEFAULT_SET, id="12-random-characters"),
        pytest.param("{RANDOM:6}-{RANDOM:6}", DEFAULT_SET, id="12-in-two-groups"),
        pytest.param("{RANDOM:60}", "AB", id="60-bits-from-two-characters"),
    ],
)
def test_a_template_with_60_random_bits_or_more_is_accepted(pattern, character_set):
    _template(pattern, character_set).full_clean()


def test_the_default_template_is_accepted():
    LicenseKeyTemplate(name="Default").full_clean()


def _admin_form(data):
    request = RequestFactory().post("/")
    request.user = UserFactory(staff=True)
    model_admin = admin.site._registry[LicenseKeyTemplate]
    return model_admin.get_form(request)(data=data)


def _admin_data(pattern):
    return {
        "name": "App licence",
        "description": "",
        "is_active": "on",
        "pattern": pattern,
        "prefix": "",
        "suffix": "",
        "separator": "-",
        "character_set": DEFAULT_SET,
        "min_length": 4,
        "max_length": 50,
    }


def test_saving_a_weak_template_in_the_admin_is_refused():
    form = _admin_form(_admin_data("{RANDOM:4}"))

    assert not form.is_valid()
    assert "pattern" in form.errors
    assert not LicenseKeyTemplate.objects.filter(name="App licence").exists()


def test_saving_a_strong_template_in_the_admin_works():
    form = _admin_form(_admin_data("{RANDOM:6}-{RANDOM:6}"))

    assert form.is_valid(), form.errors
    form.save()
    assert LicenseKeyTemplate.objects.filter(name="App licence").exists()
