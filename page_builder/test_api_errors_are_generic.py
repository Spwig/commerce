"""When a builder request fails, the error text stays in the log.

The page builder's API used to answer a failure with ``str(e)``: database
errors, file paths and the like went to the browser. Each endpoint now logs the
exception with its traceback and answers 500 with a short message of its own.
"""

import json
from unittest import mock

import pytest
from django.urls import reverse

from page_builder.models import Element, Page
from visibility.models import RuleGroup, VisibilityRule

pytestmark = pytest.mark.django_db

SECRET = "relation page_builder_element at /srv/spwig/db.sock"


@pytest.fixture
def objects(merchant):
    page = Page.objects.create(title="Spring sale", slug="spring-sale", status="draft")
    element = Element.objects.create(page=page, element_type="text", name="Intro", order=0)
    version = page.publish_current_draft(user=merchant, notes="Launch")
    group = RuleGroup.objects.create(name="Shoppers in NZ", logic_operator="AND")
    rule = VisibilityRule.objects.create(
        name="In NZ", rule_type="geo_country", operator="equals", value={"value": "NZ"}
    )
    return {"page": page, "element": element, "version": version, "group": group, "rule": rule}


def _fails(target, attribute=None):
    """Patch ``target`` (or ``target.attribute``) to raise an error carrying SECRET."""
    error = RuntimeError(SECRET)
    if attribute:
        return mock.patch.object(target, attribute, side_effect=error)
    return mock.patch(target, side_effect=error)


def _lookup_fails():
    return _fails("page_builder.api_views.get_object_or_404")


# (label, method, route, args, JSON body or None, how to make it fail)
CASES = [
    ("element GET", "GET", "element_detail", lambda o: [o["element"].pk], None,
     lambda: mock.patch.object(Element, "page", new_callable=mock.PropertyMock,
                               side_effect=RuntimeError(SECRET))),
    ("element PATCH", "PATCH", "element_detail", lambda o: [o["element"].pk], {"name": "x"},
     lambda: _fails(Element.objects, "get")),
    ("element DELETE", "DELETE", "element_detail", lambda o: [o["element"].pk], None,
     _lookup_fails),
    ("reorder", "POST", "reorder_elements", lambda o: [],
     {"element_orders": [{"id": 1, "order": 2}]}, lambda: _fails(Element.objects, "filter")),
    ("page settings GET", "GET", "page_settings_config", lambda o: [o["page"].pk], None,
     _lookup_fails),
    ("page settings PATCH", "PATCH", "update_page_settings", lambda o: [o["page"].pk],
     {"meta_title": "x"}, _lookup_fails),
    ("save draft", "POST", "save_draft", lambda o: [o["page"].pk], {"description": "x"},
     _lookup_fails),
    ("publish", "POST", "publish", lambda o: [o["page"].pk], {"notes": "x"}, _lookup_fails),
    ("revert", "POST", "revert", lambda o: [o["page"].pk, o["version"].pk], None,
     _lookup_fails),
    ("rule group GET", "GET", "rule_group_detail", lambda o: [o["group"].pk], None,
     _lookup_fails),
    ("rule group POST", "POST", "rule_groups", lambda o: [], {"name": "x"},
     lambda: _fails(RuleGroup.objects, "create")),
    ("rule group PATCH", "PATCH", "rule_group_detail", lambda o: [o["group"].pk], {"name": "x"},
     _lookup_fails),
    ("rule group DELETE", "DELETE", "rule_group_detail", lambda o: [o["group"].pk], None,
     _lookup_fails),
    ("rule group structure", "PUT", "rule_group_structure", lambda o: [o["group"].pk],
     {"name": "x"}, _lookup_fails),
    ("rule GET", "GET", "rule_detail", lambda o: [o["rule"].pk], None, _lookup_fails),
    ("rule POST", "POST", "rules", lambda o: [], {"rule_type": "geo_country"},
     lambda: _fails(VisibilityRule.objects, "create")),
    ("rule PATCH", "PATCH", "rule_detail", lambda o: [o["rule"].pk], {"name": "x"},
     _lookup_fails),
    ("rule DELETE", "DELETE", "rule_detail", lambda o: [o["rule"].pk], None, _lookup_fails),
]  # fmt: skip


@pytest.mark.parametrize(
    "method, route, args, body, failure",
    [pytest.param(*case[1:], id=case[0]) for case in CASES],
)
def test_a_failed_builder_request_logs_the_error_and_answers_without_it(
    merchant_browser, builder_csrf_token, objects, method, route, args, body, failure
):
    url = reverse(f"page_builder_api:{route}", args=args(objects))
    kwargs = {"headers": {"X-CSRFToken": builder_csrf_token}}
    if body is not None:
        kwargs.update(data=json.dumps(body), content_type="application/json")

    with failure(), mock.patch("page_builder.api_views.logger") as logger:
        response = merchant_browser.generic(method, url, **kwargs)

    assert response.status_code == 500
    assert SECRET not in response.content.decode()
    assert "Traceback" not in response.content.decode()
    assert response.json()["error"]
    logger.exception.assert_called_once()


def test_reordering_prints_nothing(merchant_browser, builder_csrf_token, objects, capsys):
    element = objects["element"]

    response = merchant_browser.post(
        reverse("page_builder_api:reorder_elements"),
        json.dumps(
            {
                "element_id": element.pk,
                "new_parent_id": element.pk,
                "new_parent_type": "container",
                "element_orders": [{"id": element.pk, "order": 3}],
            }
        ),
        content_type="application/json",
        headers={"X-CSRFToken": builder_csrf_token},
    )

    assert response.status_code == 200, response.content
    assert capsys.readouterr().out == ""
