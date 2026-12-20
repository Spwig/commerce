"""What visitors submit through a store form exports as text in the responses export."""

import pytest
from django.core.cache import cache
from django.test import Client
from django.urls import reverse
from rest_framework.test import APIClient

from form_builder.models import Form, FormField, FormResponse
from tests.factories import UserFactory

from .sheet_checks import (
    SEMICOLON_VALUE,
    TRIGGER_PREFIXES,
    assert_neutralised,
    assert_no_live_formula,
    assert_semicolon_locale_safe,
    csv_rows,
    hostile,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def contact_form():
    form = Form.objects.create(name="Contact", slug="contact", title="Contact", is_active=True)
    for order, (name, field_type, label) in enumerate(
        [
            ("name", "text", "Name"),
            ("email", "email", "Email"),
            ("message", "textarea", "Message"),
            ("quantity", "number", "Quantity"),
            ("notes", "text", "=Notes"),
        ]
    ):
        FormField.objects.create(
            form=form,
            field_name=name,
            field_type=field_type,
            label=label,
            is_required=False,
            order=order,
        )
    return form


def _submit(form, data):
    """A visitor submits the form through the storefront forms API."""
    response = APIClient().post(f"/api/form-builder/forms/{form.slug}/submit/", data, format="json")
    assert response.status_code == 200, response.content


@pytest.fixture
def submissions(contact_form):
    """Per trigger: one submission with it in every free-text field."""
    cache.clear()
    submitted = []
    for i, prefix in enumerate(TRIGGER_PREFIXES):
        data = {
            "name": hostile(f"name{i}", prefix),
            # "=", "+" and "-" may start an email address; "@" may not.
            "email": f"{prefix.strip().replace('@', '-')}cmd{i}@example.com",
            "message": hostile(f"message{i}", prefix),
            "notes": hostile(f"notes{i}", prefix),
        }
        _submit(contact_form, data)
        submitted.append(data)
    assert FormResponse.objects.filter(form=contact_form).count() == len(TRIGGER_PREFIXES)
    return submitted


@pytest.fixture
def staff_client():
    client = Client()
    client.force_login(UserFactory(staff=True))
    return client


def _export(client, form):
    return client.get(reverse("form_builder:export_responses", args=[form.pk]))


def test_form_response_export_writes_every_submitted_value_as_text(
    staff_client, contact_form, submissions
):
    response = _export(staff_client, contact_form)

    assert response.status_code == 200
    assert response["Content-Type"] == "text/csv"
    assert_no_live_formula(response)
    for data in submissions:
        assert_neutralised(response, data["name"], data["email"], data["message"], data["notes"])
    # A field label the merchant wrote is a header cell, and is kept from running too.
    assert csv_rows(response)[0][-1] == "'=Notes"


def test_form_response_export_keeps_a_semicolon_answer_in_one_cell(staff_client, contact_form):
    cache.clear()
    _submit(contact_form, {"message": SEMICOLON_VALUE})

    response = _export(staff_client, contact_form)

    assert_semicolon_locale_safe(response)


def test_a_number_answer_stays_a_number(staff_client, contact_form):
    cache.clear()
    _submit(contact_form, {"name": "Ada", "quantity": -5})

    response = _export(staff_client, contact_form)

    assert csv_rows(response)[1][-2] == "-5"
    assert ',"",-5,""' in response.content.decode("utf-8")
