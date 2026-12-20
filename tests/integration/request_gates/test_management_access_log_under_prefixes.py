"""Visits to the management tools are logged under a market or subpath too.

The access log only recognised ``/<lang>/admin/management/``; under ``/nz/`` or a
subpath install the visits went unrecorded. The log keeps the full path visited.
"""

import pytest

from management.models import AccessLog

pytestmark = pytest.mark.django_db


def _logged_paths():
    return list(AccessLog.objects.values_list("path", flat=True))


def test_a_management_visit_under_a_market_is_logged_with_its_full_path(market, signed_in, owner):
    signed_in(owner).get("/nz/en/admin/management/")

    assert _logged_paths() == ["/nz/en/admin/management/"]


def test_a_management_visit_under_a_subpath_is_logged_with_its_full_path(subpath, signed_in, owner):
    signed_in(owner).get("/en/admin/management/")

    assert _logged_paths() == ["/shop/en/admin/management/"]


def test_a_management_visit_on_the_plain_path_is_logged(signed_in, owner):
    signed_in(owner).get("/en/admin/management/")

    assert _logged_paths() == ["/en/admin/management/"]


def test_other_admin_pages_under_a_market_are_not_logged(market, signed_in, owner):
    signed_in(owner).get("/nz/en/admin/")

    assert _logged_paths() == []
