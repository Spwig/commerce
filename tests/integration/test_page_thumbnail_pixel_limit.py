"""
A page thumbnail's pixel limit applies to that image only.

The thumbnail view used to lower Pillow's process-wide MAX_IMAGE_PIXELS to 25
million. After it ran once, every later upload in the same worker between 25
and 40 million pixels (the media library's own limit) was refused.
"""

import base64
import io
import json

import pytest
from django.urls import reverse
from PIL import Image

from tests.auth.conftest import MODEL_BACKEND
from tests.factories import PageFactory, UserFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration]


def _png_data_url(width, height):
    buffer = io.BytesIO()
    Image.new("RGB", (width, height), "white").save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


def _capture(client, page, image_data):
    url = reverse("page_builder_api:capture_thumbnail", args=[page.pk])
    return client.post(url, json.dumps({"image_data": image_data}), content_type="application/json")


@pytest.fixture
def owner_client(client):
    owner = UserFactory(is_staff=True, is_superuser=True)
    client.force_login(owner, backend=MODEL_BACKEND)
    return client


def test_capturing_a_thumbnail_leaves_the_process_wide_pixel_limit_alone(owner_client):
    before = Image.MAX_IMAGE_PIXELS

    _capture(owner_client, PageFactory(), _png_data_url(800, 600))

    assert before == Image.MAX_IMAGE_PIXELS


def test_a_thumbnail_over_twenty_five_million_pixels_is_refused_from_its_header(owner_client):
    response = _capture(owner_client, PageFactory(), _png_data_url(5001, 5000))

    assert response.status_code == 400
