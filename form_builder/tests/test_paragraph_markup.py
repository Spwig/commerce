"""A form's "Descriptive Text" field shows only the editor's formatting.

Its label is editor HTML and was printed with |safe on the storefront form and
in the admin preview. It is now cleaned on save and when shown. Other fields'
labels are plain text and are left as typed.
"""

import pytest
from django.template.loader import render_to_string

from form_builder.models import Form, FormField

PAYLOAD = '<p>Read <a href="/terms/">the terms</a></p><img src=x onerror="alert(1)">'


def _form():
    return Form.objects.create(name="Contact", slug="contact-markup", title="Contact")


@pytest.mark.django_db
def test_a_paragraph_label_is_cleaned_when_saved():
    field = FormField.objects.create(
        form=_form(),
        field_name="intro",
        field_type="paragraph",
        label=PAYLOAD,
        translations={"es": {"label": "<script>x()</script><b>Lea</b>"}},
    )

    field.refresh_from_db()
    assert field.label == '<p>Read <a href="/terms/">the terms</a></p><img src="x">'
    # A script is removed with its contents.
    assert field.translations["es"]["label"] == "<b>Lea</b>"


@pytest.mark.django_db
def test_other_field_labels_are_kept_as_typed():
    field = FormField.objects.create(
        form=_form(), field_name="name", field_type="text", label="Name & <surname>"
    )

    field.refresh_from_db()
    assert field.label == "Name & <surname>"


@pytest.mark.django_db
def test_a_long_paragraph_label_still_fits_after_cleaning():
    field = FormField.objects.create(
        form=_form(), field_name="long", field_type="paragraph", label="&" * 200
    )

    field.refresh_from_db()
    assert len(field.label) <= 255


@pytest.mark.django_db
@pytest.mark.parametrize(
    "template", ["form_builder/fields/paragraph.html", "form_builder/admin/field_preview.html"]
)
def test_a_stored_paragraph_label_is_inert_when_shown(template):
    field = FormField.objects.create(
        form=_form(), field_name="intro", field_type="paragraph", label="x"
    )
    FormField.objects.filter(pk=field.pk).update(label=PAYLOAD + "<script>y()</script>")
    field.refresh_from_db()

    html = render_to_string(template, {"field": field})

    assert 'href="/terms/"' in html
    # (The admin preview also shows the label as escaped text, which is inert.)
    assert 'onerror="' not in html and "<script" not in html
