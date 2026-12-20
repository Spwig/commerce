"""Asking the address search service without a key of its own."""

import logging
from types import SimpleNamespace

import pytest
from django.core.cache import cache

from address_autocomplete.services import AutocompleteClient

pytestmark = pytest.mark.django_db


def test_a_store_without_a_key_asks_without_a_token(settings, monkeypatch, caplog):
    settings.GEOCODER_JWT_SECRET_KEY = ""
    cache.clear()
    client = AutocompleteClient()
    sent = []

    def post(url, json=None, headers=None):
        sent.append(headers)
        return SimpleNamespace(
            status_code=200, raise_for_status=lambda: None, json=lambda: {"suggestions": ["x"]}
        )

    monkeypatch.setattr(client.client, "post", post)
    with caplog.at_level(logging.WARNING, logger="address_autocomplete"):
        assert client.autocomplete("1 Orchard Road")["suggestions"] == ["x"]
    assert "Authorization" not in sent[0]
    assert not caplog.records


def test_the_store_tells_caches_not_to_keep_address_answers(client):
    response = client.get("/api/address/autocomplete/?q=ab")
    assert "no-store" in response["Cache-Control"]
