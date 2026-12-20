"""Every file upload in the Django admin is checked before it is stored.

Uploads land under MEDIA_ROOT, which the web server serves from the store's own
domain. An admin form that takes any file lets a member of staff store a web
page there. Each FileField/ImageField of an admin-registered model (and of its
inlines) must therefore be one of:

- a Django ``forms.ImageField`` (Pillow must decode it, and its extension must be
  an image one);
- a ``media_library.forms.CheckedUploadField`` (checked by content, SVG
  sanitised, named by its detected type);
- not uploadable in the admin (excluded or read-only);
- on ALLOWED_UNCHECKED below, with the reason it is safe.
"""

import pytest
from django import forms
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db import models
from django.test import RequestFactory
from django.urls import ResolverMatch

from media_library.forms import CheckedUploadField

# "app_label.Model.field": why an unchecked upload is acceptable there.
ALLOWED_UNCHECKED = {
    "catalog.DigitalAsset.file": (
        "Merchant's downloadable product files, any type by design. Stored in the "
        "private digital-assets bucket and handed out through signed downloads, not "
        "served from MEDIA_ROOT."
    ),
    "design.ComponentStore.package_file": (
        "Component packages for Spwig's marketplace. Only a superuser can change them "
        "(the design category can only view), and the component installer validates them."
    ),
    "design.Theme.package_file": (
        "Theme packages come from the signed marketplace. Only a superuser can upload or "
        "replace one (read-only for the design category). Activating a theme publishes "
        "its files as static files, so extraction refuses paths outside the theme folder "
        "and keeps only the theme's file types (CSS, JS, JSON, images, fonts), and static "
        "HTML/XML/SVG are served with a sandbox Content-Security-Policy."
    ),
}


def _request():
    request = RequestFactory().get("/admin/")
    request.user = get_user_model()(is_staff=True, is_superuser=True, is_active=True)
    request.resolver_match = ResolverMatch(lambda r: None, (), {})
    return request


def _checked(form_field):
    return isinstance(form_field, forms.ImageField | CheckedUploadField)


def _upload_fields():
    request = _request()
    for model, model_admin in admin.site._registry.items():
        targets = [(model, model_admin.get_form(request))]
        for inline in model_admin.get_inline_instances(request):
            targets.append((inline.model, inline.get_formset(request).form))
        for target_model, form in targets:
            for field in target_model._meta.get_fields():
                if isinstance(field, models.FileField):
                    key = f"{target_model._meta.app_label}.{target_model.__name__}.{field.name}"
                    yield key, form.base_fields.get(field.name)


@pytest.mark.django_db
def test_every_admin_file_upload_is_checked():
    unchecked = sorted(
        {
            f"{key} ({type(form_field).__name__})"
            for key, form_field in _upload_fields()
            if form_field is not None and not _checked(form_field) and key not in ALLOWED_UNCHECKED
        }
    )
    assert unchecked == [], (
        "These admin uploads take any file and store it where the web server serves it. "
        "Use media_library.forms.CheckedUploadField (or a Django ImageField), or add the "
        "field to ALLOWED_UNCHECKED with the reason it is safe:\n  " + "\n  ".join(unchecked)
    )


@pytest.mark.django_db
def test_the_allowlist_has_no_stale_entries():
    seen = {key for key, form_field in _upload_fields() if form_field is not None}
    assert set(ALLOWED_UNCHECKED) <= seen


# ---------------------------------------------------------------------------
# Carrier logos (Orders staff can add carrier presets)
# ---------------------------------------------------------------------------


def _logo_field():
    from shipping.models import CarrierPreset

    return admin.site._registry[CarrierPreset].get_form(_request()).base_fields["logo"]


def _png():
    import io

    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", (4, 4), "red").save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.mark.django_db
def test_a_carrier_logo_svg_is_stored_as_its_clean_copy():
    from django.core.files.uploadedfile import SimpleUploadedFile

    svg = (
        b'<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"><script>x</script><rect/></svg>'
    )

    stored = _logo_field().clean(SimpleUploadedFile("dhl.svg", svg))

    content = stored.read()
    assert stored.name == "dhl.svg"
    assert b"onload" not in content and b"script" not in content and b"<rect" in content


@pytest.mark.django_db
def test_a_carrier_logo_is_named_by_its_real_type():
    from django.core.files.uploadedfile import SimpleUploadedFile

    stored = _logo_field().clean(SimpleUploadedFile("dhl.png", _png()))

    assert stored.name == "dhl.png"


@pytest.mark.django_db
@pytest.mark.parametrize(
    "name, data",
    [
        ("dhl.html", b"<html><script>alert(1)</script></html>"),
        ("dhl.png", b"<html><script>alert(1)</script></html>"),
        ("dhl.gif", b"GIF89a" + b"\x00" * 30),
        ("dhl.mp4", b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 64),
    ],
    ids=["web page", "web page named .png", "broken GIF", "video"],
)
def test_anything_else_is_refused_as_a_carrier_logo(name, data):
    from django.core.files.uploadedfile import SimpleUploadedFile

    with pytest.raises(forms.ValidationError):
        _logo_field().clean(SimpleUploadedFile(name, data))
