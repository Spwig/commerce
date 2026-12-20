"""The legacy environment token for the help metadata API is compared in constant time."""

import pytest
from django.test import RequestFactory, override_settings

from core.api.help_views import _check_api_token

pytestmark = [pytest.mark.django_db, pytest.mark.integrity]


def _request(token):
    return RequestFactory().get("/", HTTP_AUTHORIZATION=f"Bearer {token}")


@override_settings(ADMIN_METADATA_API_TOKEN="legacy-token-for-tests")
def test_the_legacy_environment_token_is_accepted_and_a_wrong_one_is_not():
    assert _check_api_token(_request("legacy-token-for-tests")) is True
    assert _check_api_token(_request("legacy-token-for-tests-x")) is False
    assert _check_api_token(_request("legacy-tokén")) is False


@override_settings(ADMIN_METADATA_API_TOKEN="")
def test_no_environment_token_set_accepts_nothing():
    assert _check_api_token(_request("")) is False
