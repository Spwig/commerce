"""Every store's /.well-known/security.txt names a working contact and the published policy."""

import pytest

pytestmark = pytest.mark.django_db


def test_security_reports_go_to_spwig_support_under_the_published_policy(client):
    response = client.get("/.well-known/security.txt")

    assert response.status_code == 200
    lines = response.content.decode().splitlines()
    assert "Contact: mailto:support@spwig.com" in lines
    assert "Policy: https://github.com/Spwig/commerce/blob/main/SECURITY.md" in lines
