"""What anonymous visitors type into the store search never runs as a formula in the export."""

import pytest
from django.core.cache import cache
from django.test import Client
from django.urls import reverse

from search.models import SearchQuery
from tests.factories import UserFactory

from .sheet_checks import (
    SEMICOLON_VALUE,
    assert_neutralised,
    assert_no_live_formula,
    assert_semicolon_locale_safe,
    assert_unquoted_number,
    csv_rows,
    hostile_values,
)

pytestmark = pytest.mark.django_db

TERMS = [*hostile_values("search"), SEMICOLON_VALUE]


@pytest.fixture
def searched_terms():
    """Each term searched by a different anonymous visitor through the storefront search API."""
    cache.clear()
    for i, term in enumerate(TERMS):
        visitor = Client(REMOTE_ADDR=f"203.0.113.{i + 1}")
        response = visitor.get(reverse("search_api:autocomplete"), {"q": term})
        assert response.status_code == 200
    assert SearchQuery.objects.count() == len(TERMS)
    return TERMS


@pytest.fixture
def staff_client():
    client = Client()
    client.force_login(UserFactory(staff=True))
    return client


def _stored(term):
    # The store keeps the normalised term (trimmed, lower case); that is what the export lists.
    return term.strip().lower()


def test_search_terms_typed_by_visitors_export_as_text(searched_terms, staff_client):
    response = staff_client.get(reverse("search_admin:export_analytics"))

    assert response.status_code == 200
    assert response["Content-Type"] == "text/csv"
    assert_no_live_formula(response)
    hostile = [_stored(term) for term in searched_terms if term != SEMICOLON_VALUE]
    assert_neutralised(response, *hostile)


def test_a_search_term_with_a_semicolon_stays_in_one_cell(searched_terms, staff_client):
    response = staff_client.get(reverse("search_admin:export_analytics"))

    assert_semicolon_locale_safe(response)


def test_search_counts_and_rates_stay_numbers(staff_client):
    for _ in range(3):
        SearchQuery.objects.create(query="=1+1", result_count=0, response_time_ms=40)

    response = staff_client.get(reverse("search_admin:export_analytics"))

    term, count, avg_results, zero_results, zero_rate, response_ms = csv_rows(response)[1]
    assert (term, count, zero_results) == ("'=1+1", "3", "3")
    assert (avg_results, zero_rate, response_ms) == ("0", "100.0", "40.0")
    for number in ("3", "100.0", "40.0"):
        assert_unquoted_number(response, number)
