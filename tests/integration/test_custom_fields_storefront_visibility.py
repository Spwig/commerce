"""Which custom field definitions the API shows to whom.

A signed-in customer reads only what the storefront shows: active fields marked
"show on storefront", in an active group that is itself shown on the storefront.
Staff who may work with custom fields read every active definition. Anyone not
signed in is turned away.
"""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.contenttypes.models import ContentType
from django.core.cache import cache
from rest_framework.test import APIClient

from custom_fields.models import CustomFieldDefinition, CustomFieldGroup
from staff_roles.models import StaffRole
from staff_roles.services import invalidate_user_cache
from tests.factories import UserFactory

pytestmark = [pytest.mark.django_db, pytest.mark.integration, pytest.mark.custom_fields]

DEFINITIONS = "/api/custom-fields/definitions/"


@pytest.fixture(autouse=True)
def _clean_cache():
    """Role lookups are cached by user id in the shared cache."""
    cache.clear()
    yield
    cache.clear()


def _group(product_ct, slug, **fields):
    return CustomFieldGroup.objects.create(
        name=slug.replace("-", " ").title(), slug=slug, content_type=product_ct, **fields
    )


def _field(group, slug, **fields):
    fields.setdefault("show_on_storefront", True)
    return CustomFieldDefinition.objects.create(
        group=group,
        content_type=group.content_type,
        name=slug.replace("_", " ").title(),
        slug=slug,
        field_type="text",
        **fields,
    )


@pytest.fixture
def fields(db):
    """One field the storefront shows, and one for each way a field can be hidden."""
    product_ct = ContentType.objects.get(app_label="catalog", model="product")
    shown = _group(product_ct, "cfvis-shown", show_on_storefront=True)
    hidden = _group(product_ct, "cfvis-hidden", show_on_storefront=False)
    inactive = _group(product_ct, "cfvis-inactive", show_on_storefront=True, is_active=False)
    deleted = _group(product_ct, "cfvis-deleted", show_on_storefront=True)
    CustomFieldGroup.objects.filter(pk=deleted.pk).update(is_deleted=True)
    return {
        "public": _field(shown, "cfvis_care_instructions"),
        "private_field": _field(shown, "cfvis_supplier_cost_code", show_on_storefront=False),
        "inactive_field": _field(shown, "cfvis_retired_code", is_active=False),
        "in_hidden_group": _field(hidden, "cfvis_warehouse_bin"),
        "in_inactive_group": _field(inactive, "cfvis_old_import_id"),
        "in_deleted_group": _field(deleted, "cfvis_deleted_group_field"),
    }


def _client(user=None):
    client = APIClient()
    if user is not None:
        client.force_authenticate(user=user)
    return client


def _listed_slugs(client):
    answer = client.get(DEFINITIONS, {"model": "product"})
    assert answer.status_code == 200
    return {row["slug"] for row in answer.json()["results"] if row["slug"].startswith("cfvis_")}


def _staff_with_role(username, categories):
    user = get_user_model().objects.create_user(
        username, f"{username}@staff.test.invalid", "not-a-real-password", is_staff=True
    )
    group = Group.objects.create(name=f"cfvis-{username}")
    StaffRole.objects.create(
        group=group,
        display_name=f"Custom fields test role: {username}",
        can_access_admin=True,
        permission_categories=categories,
    )
    user.groups.add(group)
    invalidate_user_cache(user)
    return user


class TestCustomerSeesOnlyStorefrontFields:
    def test_customer_list_has_only_the_field_the_storefront_shows(self, fields):
        assert _listed_slugs(_client(UserFactory())) == {fields["public"].slug}

    def test_customer_can_read_a_field_the_storefront_shows(self, fields):
        answer = _client(UserFactory()).get(f"{DEFINITIONS}{fields['public'].pk}/")

        assert answer.status_code == 200
        assert answer.json()["slug"] == fields["public"].slug

    @pytest.mark.parametrize(
        "hidden",
        [
            "private_field",
            "inactive_field",
            "in_hidden_group",
            "in_inactive_group",
            "in_deleted_group",
        ],
    )
    def test_customer_gets_404_for_a_hidden_field(self, fields, hidden):
        answer = _client(UserFactory()).get(f"{DEFINITIONS}{fields[hidden].pk}/")

        assert answer.status_code == 404
        assert fields[hidden].slug not in answer.content.decode()

    def test_staff_without_custom_fields_access_see_what_customers_see(self, fields):
        content_editor = _staff_with_role("cfvis-content", {"content": "full"})

        assert _listed_slugs(_client(content_editor)) == {fields["public"].slug}
        answer = _client(content_editor).get(f"{DEFINITIONS}{fields['private_field'].pk}/")
        assert answer.status_code == 404


class TestStaffSeeEveryActiveField:
    EVERY_ACTIVE = {"public", "private_field", "in_hidden_group", "in_inactive_group"}

    def test_staff_with_custom_fields_access_list_every_active_field(self, fields):
        staff = _staff_with_role("cfvis-fields", {"custom_fields": "view"})

        listed = _listed_slugs(_client(staff))

        assert {fields[key].slug for key in self.EVERY_ACTIVE} <= listed
        assert fields["inactive_field"].slug not in listed

    def test_staff_with_custom_fields_access_read_a_field_hidden_from_the_storefront(self, fields):
        staff = _staff_with_role("cfvis-fields-detail", {"custom_fields": "view"})

        answer = _client(staff).get(f"{DEFINITIONS}{fields['private_field'].pk}/")

        assert answer.status_code == 200
        assert answer.json()["slug"] == fields["private_field"].slug

    def test_store_owner_lists_every_active_field(self, fields):
        owner = get_user_model().objects.create_superuser(
            "cfvis-owner", "cfvis-owner@staff.test.invalid", "not-a-real-password"
        )

        listed = _listed_slugs(_client(owner))

        assert {fields[key].slug for key in self.EVERY_ACTIVE} <= listed


class TestVisitorsMustSignIn:
    def test_visitor_listing_definitions_gets_401(self, fields):
        answer = _client().get(DEFINITIONS)

        assert answer.status_code == 401
        assert fields["public"].slug not in answer.content.decode()

    def test_visitor_reading_a_definition_gets_401(self, fields):
        answer = _client().get(f"{DEFINITIONS}{fields['public'].pk}/")

        assert answer.status_code == 401


class TestDeletedFieldsStayInTheRecycleBin:
    """A deleted field, or a field in a deleted group, is in the recycle bin.
    Nobody reads it through the API, the store owner included."""

    @pytest.fixture
    def binned(self, fields):
        product_ct = ContentType.objects.get(app_label="catalog", model="product")
        binned_group = _group(product_ct, "cfvis-binned", show_on_storefront=True)
        in_binned_group = _field(binned_group, "cfvis_binned_group_field")
        binned_field = _field(fields["public"].group, "cfvis_binned_field")
        binned_group.delete()  # soft delete: the recycle bin
        binned_field.delete()
        return {"in_deleted_group": in_binned_group, "deleted_field": binned_field}

    @pytest.fixture(params=["owner", "custom_fields_staff"])
    def staff(self, request, db):
        if request.param == "owner":
            return get_user_model().objects.create_superuser(
                "cfvis-bin-owner", "cfvis-bin-owner@staff.test.invalid", "not-a-real-password"
            )
        return _staff_with_role("cfvis-bin-staff", {"custom_fields": "full"})

    def test_staff_list_leaves_out_deleted_fields_and_fields_of_deleted_groups(
        self, fields, binned, staff
    ):
        listed = _listed_slugs(_client(staff))

        assert {fields["public"].slug, fields["private_field"].slug} <= listed
        assert binned["in_deleted_group"].slug not in listed
        assert binned["deleted_field"].slug not in listed
        assert fields["in_deleted_group"].slug not in listed

    @pytest.mark.parametrize("which", ["in_deleted_group", "deleted_field"])
    def test_staff_get_404_reading_a_binned_field(self, binned, staff, which):
        answer = _client(staff).get(f"{DEFINITIONS}{binned[which].pk}/")

        assert answer.status_code == 404
        assert binned[which].slug not in answer.content.decode()
