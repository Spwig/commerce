"""Small leaks from the WP21 review.

- The cookie consent log took the visitor's address from the left-most
  X-Forwarded-For entry, which the visitor chooses. It now records
  REMOTE_ADDR, which ClientIPMiddleware sets from the trusted proxy.
- The element builder's preview answered a failure with the exception text and
  a traceback. It now logs them and shows a plain message.
"""

import json
import logging
from unittest import mock

import pytest
from django.test import Client
from django.urls import reverse

from core.models import CookieConsentLog
from element_builder.models import CustomElement
from page_builder.models import Element

pytestmark = pytest.mark.django_db

MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"
SECRET = "TemplateSyntaxError in /srv/spwig/templates/secret.html"


def test_the_consent_log_ignores_a_forwarded_for_header_the_visitor_sent():
    response = Client().post(
        reverse("cookie_consent"),
        json.dumps({"analytics": True}),
        content_type="application/json",
        HTTP_X_FORWARDED_FOR="203.0.113.9, 10.0.0.1",
        REMOTE_ADDR="198.51.100.7",
    )

    assert response.status_code == 200
    assert CookieConsentLog.objects.get().ip_address == "198.51.100.7"


def test_a_failed_preview_shows_a_plain_message_and_logs_the_error(django_user_model):
    user = django_user_model.objects.create_superuser("builder", "b@example.invalid", "pw")
    client = Client()
    client.force_login(user, backend=MODEL_BACKEND)
    root = Element.objects.create(element_type="container", name="Card root")
    custom = CustomElement.objects.create(name="Deal card", slug="deal-card", root_element=root)

    with (
        mock.patch("django.template.loader.get_template", side_effect=RuntimeError(SECRET)),
        mock.patch.object(logging.getLogger("element_builder.api_views"), "exception") as log,
    ):
        response = client.get(reverse("element_builder_api:element_preview", args=[custom.pk]))

    assert response.status_code == 200
    html = response.json()["html"]
    assert SECRET not in html
    assert "Traceback" not in html
    assert "could not be shown" in html
    log.assert_called_once()
