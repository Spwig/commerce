"""What the visual form builder saves is complete, or nothing is saved."""

import json

import pytest
from django.urls import reverse

from form_builder.models import Form, FormAction, FormConditionalRule, FormField, FormStep

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.form_builder]


@pytest.fixture
def post(client, admin_user, site_settings):
    client.force_login(admin_user, backend="django.contrib.auth.backends.ModelBackend")

    def _post(name, data, *args):
        return client.post(
            reverse(f"form_builder:{name}", args=args),
            json.dumps(data),
            content_type="application/json",
            headers={"X-Requested-With": "XMLHttpRequest"},
        )

    return _post


@pytest.fixture
def form(db):
    return Form.objects.create(name="Contact", slug="contact", title="Contact us")


def _field(form, name):
    return FormField.objects.create(form=form, field_name=name, field_type="text", label=name)


def _rule(form, **kwargs):
    source, target = _field(form, "color"), _field(form, "details")
    values = {"operator": "equals", "value": {"value": "x"}, "action": "show_field"}
    return FormConditionalRule.objects.create(
        form=form, source_field=source, **(values | {"target_field": target} | kwargs)
    )


def test_a_new_field_never_reuses_the_name_of_another_one(post, form):
    for _ in range(3):
        assert post("add_field", {"field_type": "text"}, form.pk).status_code == 200
    form.fields.get(field_name="text_field_2").delete()
    assert post("add_field", {"field_type": "text"}, form.pk).status_code == 200
    names = list(form.fields.values_list("field_name", flat=True))
    assert len(names) == len(set(names)) == 3


def test_steps_can_swap_places(post, form):
    first, second = (
        FormStep.objects.create(form=form, title=t, order=i) for i, t in enumerate("AB")
    )
    steps = [
        {"id": first.pk, "title": "A", "order": 1},
        {"id": second.pk, "title": "B", "order": 0},
    ]
    answer = post("save_form_builder", {"steps": steps}, form.pk)
    assert answer.status_code == 200, answer.content
    assert list(form.steps.order_by("order").values_list("title", flat=True)) == ["B", "A"]


def test_a_restored_step_keeps_its_fields(post, form):
    step = FormStep.objects.create(form=form, title="A", order=0)
    field = _field(form, "color")
    old_id = step.pk
    step.delete()
    answer = post(
        "save_form_builder",
        {
            "steps": [{"id": old_id, "title": "A", "order": 0}],
            "fields": [{"id": field.pk, "field_name": "color", "label": "C", "step_id": old_id}],
        },
        form.pk,
    )
    assert answer.status_code == 200, answer.content
    field.refresh_from_db()
    assert field.step == form.steps.get()
    saved = answer.json()
    assert saved["steps"][0]["id"] == saved["fields"][0]["step_id"] == field.step_id

    # Saving the answer again changes nothing.
    again = {"steps": saved["steps"], "fields": saved["fields"]}
    assert post("save_form_builder", again, form.pk).status_code == 200
    field.refresh_from_db()
    assert field.step == form.steps.get()


def test_a_mistake_in_one_field_saves_nothing(post, form):
    field = _field(form, "color")
    fields = [
        {"id": field.pk, "field_name": "renamed", "label": "C"},
        {"field_name": "size", "label": "S", "min_value": "not a number"},
    ]
    answer = post("save_form_builder", {"form": {"title": "New"}, "fields": fields}, form.pk)
    assert answer.status_code == 400
    form.refresh_from_db()
    field.refresh_from_db()
    assert (form.title, field.field_name, form.fields.count()) == ("Contact us", "color", 1)


def test_a_request_that_is_not_an_object_is_refused(post, form, client):
    assert post("save_form_builder", [], form.pk).status_code == 400
    url = reverse("form_builder:save_form_builder", args=[form.pk])
    ajax = {"X-Requested-With": "XMLHttpRequest"}
    answer = client.post(url, b'"\xff"', content_type="application/json", headers=ajax)
    assert answer.status_code == 400


def test_text_in_a_form_cannot_run_as_a_script_in_the_builder(post, form, client):
    text = "</script><script>alert(1)</script>"
    step = FormStep.objects.create(form=form, title=text, order=0)
    field = _field(form, "color")
    FormField.objects.filter(pk=field.pk).update(label=text, step=step)
    Form.objects.filter(pk=form.pk).update(title=text)
    _rule(form, name=text)
    page = client.get(reverse("form_builder:visual_builder", args=[form.pk])).content.decode()
    assert text not in page
    data = page.split('<script id="fb-fields-data" type="application/json">')[1]
    assert text in [f["label"] for f in json.loads(data.split("</script>")[0])]


def test_a_rule_cannot_lose_the_field_it_acts_on(post, form):
    rule = _rule(form)
    answer = post("update_rule", {"target_field_id": None}, form.pk, rule.pk)
    assert answer.status_code == 400
    rule.refresh_from_db()
    assert rule.target_field is not None


def test_a_broken_rule_can_be_switched_off_but_not_on(post, form):
    rule = _rule(form, target_field=None)
    assert post("update_rule", {"is_active": False}, form.pk, rule.pk).status_code == 200
    rule.refresh_from_db()
    assert rule.is_active is False
    assert post("update_rule", {"is_active": True}, form.pk, rule.pk).status_code == 400


def test_an_unknown_action_type_is_refused(post, form):
    action = FormAction.objects.create(form=form, action_type="email")
    answer = post("update_action", {"action_type": "fax"}, form.pk, action.pk)
    assert answer.status_code == 400
    action.refresh_from_db()
    assert action.action_type == "email"
