"""
Regression tests: "Users & Roles: Full" manages staff, it is not ownership.

The category grants ``auth.change_user`` and ``core.add_apitoken`` so that a manager
can run the staff list and hand out integration tokens. It does not let them raise
anyone's privileges, touch the owner's account, or export the store:

* ``ProtectSuperusersAdminMixin`` (staff_roles/admin_gates.py) makes the privilege
  fields read-only and superuser accounts untouchable for everyone but superusers,
* ``APITokenAdmin`` keeps "sync" tokens to superusers, and shows the value of any other
  token only to the person who created it and to superusers.

The forms are sent as the browser would send them, with every field filled in, and
each privilege test also changes a harmless field. That field being saved proves
the form was accepted, so the privilege was ignored and not merely lost to a
validation error.
"""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.urls import reverse

from core.models import APIToken
from staff_roles.models import StaffRole

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work"),
]

User = get_user_model()

NEW_PASSWORD = "c0rrect-horse-battery"
# The two admin pages that edit a staff account: Users and Staff Members.
USER_ADMINS = ["auth_user", "accounts_staffmember"]


def _filled_in(response, **changes):
    """The POST data a browser would send for an admin form, plus ``changes``."""
    data = {}
    for field in response.context["adminform"].form:
        value = field.value()
        if value is None or value is False:
            continue
        if hasattr(value, "strftime"):
            data[f"{field.html_name}_0"] = value.strftime("%Y-%m-%d")
            data[f"{field.html_name}_1"] = value.strftime("%H:%M:%S")
        else:
            data[field.html_name] = "on" if value is True else value
    for inline in response.context["inline_admin_formsets"]:
        prefix = inline.formset.prefix
        data |= {f"{prefix}-TOTAL_FORMS": 0, f"{prefix}-INITIAL_FORMS": 0}
    return data | changes


def _submit_change(client, url_name, obj, **changes):
    url = reverse(f"admin:{url_name}_change", args=[obj.pk])
    return client.post(url, _filled_in(client.get(url), **changes))


def _set_password(client, user):
    return client.post(
        reverse("admin:auth_user_password_change", args=[user.pk]),
        {"password1": NEW_PASSWORD, "password2": NEW_PASSWORD, "usable_password": "true"},
    )


@pytest.fixture
def manager(staff_with_role):
    """Holds "Users & Roles: Full" and nothing else."""
    return staff_with_role("hr-manager", {"users": "full"})


@pytest.fixture
def colleague(staff_with_role):
    return staff_with_role("colleague", {"orders": "view"})


@pytest.fixture
def sql_permission(db):
    """A permission no role grants: running SQL against the store database."""
    return Permission.objects.get(content_type__app_label="management", codename="add_queryhistory")


# ---------------------------------------------------------------------------
# Raising privileges
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("target", ["themselves", "a colleague"])
def test_users_full_role_cannot_make_anyone_superuser(signed_in, manager, colleague, target):
    user = manager if target == "themselves" else colleague

    response = _submit_change(
        signed_in(manager), "auth_user", user, is_superuser="on", first_name="Renamed"
    )

    user.refresh_from_db()
    assert user.is_superuser is False
    assert (response.status_code, user.first_name) == (302, "Renamed"), "the form was not saved"


@pytest.mark.parametrize("target", ["themselves", "a colleague"])
def test_users_full_role_cannot_grant_raw_permissions(
    signed_in, manager, colleague, sql_permission, target
):
    user = manager if target == "themselves" else colleague

    response = _submit_change(
        signed_in(manager),
        "auth_user",
        user,
        user_permissions=[sql_permission.pk],
        first_name="Renamed",
    )

    user.refresh_from_db()
    assert not user.user_permissions.exists()
    assert (response.status_code, user.first_name) == (302, "Renamed"), "the form was not saved"


def test_users_full_role_cannot_create_a_superuser_through_the_staff_form(signed_in, manager):
    client = signed_in(manager)
    url = reverse("admin:accounts_staffmember_add")
    role = StaffRole.objects.get(group__in=manager.groups.all())

    response = client.post(
        url,
        _filled_in(
            client.get(url),
            username="newcomer",
            email="newcomer@staff.test.invalid",
            password1=NEW_PASSWORD,
            password2=NEW_PASSWORD,
            roles=[role.pk],
            is_superuser="on",
        ),
    )

    assert response.status_code == 302
    newcomer = User.objects.get(username="newcomer")
    assert (newcomer.is_staff, newcomer.is_superuser) == (True, False)


# ---------------------------------------------------------------------------
# Touching the owner's account
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("user_admin", USER_ADMINS)
def test_users_full_role_cannot_change_a_superusers_email(
    signed_in, manager, owner, colleague, user_admin
):
    client = signed_in(manager)
    # The form as it looks for an ordinary account, sent to the owner's URL.
    template = client.get(reverse(f"admin:{user_admin}_change", args=[colleague.pk]))
    email_before = owner.email

    response = client.post(
        reverse(f"admin:{user_admin}_change", args=[owner.pk]),
        _filled_in(template, username=owner.username, email="other@staff.test.invalid"),
    )

    owner.refresh_from_db()
    assert owner.email == email_before
    assert response.status_code == 403


def test_users_full_role_cannot_set_a_superusers_password(signed_in, manager, owner):
    response = _set_password(signed_in(manager), owner)

    owner.refresh_from_db()
    assert not owner.check_password(NEW_PASSWORD)
    assert response.status_code == 403


@pytest.fixture
def deletion_manager(manager):
    """Also holds every other delete permission, so that the related rows of an
    account (profile, sign-in records, ...) are no obstacle to deleting it."""
    manager.user_permissions.set(Permission.objects.filter(codename__startswith="delete_"))
    return manager


def _delete_selected(client, user_admin, user):
    return client.post(
        reverse(f"admin:{user_admin}_changelist"),
        {"action": "delete_selected", "_selected_action": [user.pk], "post": "yes"},
    )


def _delete_page(client, user_admin, user):
    return client.post(reverse(f"admin:{user_admin}_delete", args=[user.pk]), {"post": "yes"})


@pytest.mark.parametrize("user_admin", USER_ADMINS)
@pytest.mark.parametrize("delete", [_delete_page, _delete_selected])
def test_users_full_role_cannot_delete_a_superuser(
    signed_in, deletion_manager, owner, user_admin, delete
):
    response = delete(signed_in(deletion_manager), user_admin, owner)

    assert User.objects.filter(pk=owner.pk).exists()
    assert response.status_code == 403


@pytest.mark.parametrize("user_admin", USER_ADMINS)
@pytest.mark.parametrize("delete", [_delete_page, _delete_selected])
def test_the_same_user_can_delete_an_ordinary_staff_account(
    signed_in, deletion_manager, colleague, user_admin, delete
):
    """The control for the test above."""
    response = delete(signed_in(deletion_manager), user_admin, colleague)

    assert response.status_code == 302
    assert not User.objects.filter(pk=colleague.pk).exists()


# ---------------------------------------------------------------------------
# What must keep working
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("user_admin", USER_ADMINS)
def test_users_full_role_can_still_edit_ordinary_staff(signed_in, manager, colleague, user_admin):
    response = _submit_change(
        signed_in(manager), user_admin, colleague, email="new@staff.test.invalid"
    )

    colleague.refresh_from_db()
    assert response.status_code == 302
    assert colleague.email == "new@staff.test.invalid"


def test_users_full_role_can_still_set_a_colleagues_password_and_roles(
    signed_in, manager, colleague
):
    client = signed_in(manager)
    role = StaffRole.objects.get(group__in=manager.groups.all())

    assert _set_password(client, colleague).status_code == 302
    assert _submit_change(client, "auth_user", colleague, groups=[role.group_id]).status_code == 302

    colleague.refresh_from_db()
    assert colleague.check_password(NEW_PASSWORD)
    assert list(colleague.groups.values_list("pk", flat=True)) == [role.group_id]


def test_superuser_can_still_grant_privileges_and_manage_other_superusers(
    signed_in, owner, colleague, sql_permission
):
    client = signed_in(owner)

    granted = _submit_change(
        client,
        "auth_user",
        colleague,
        is_superuser="on",
        user_permissions=[sql_permission.pk],
    )
    colleague.refresh_from_db()
    assert granted.status_code == 302
    assert colleague.is_superuser is True
    assert list(colleague.user_permissions.all()) == [sql_permission]

    # The colleague is a superuser now, and so under the mixin's protection.
    edited = _submit_change(client, "auth_user", colleague, email="partner@staff.test.invalid")
    password = _set_password(client, colleague)
    colleague.refresh_from_db()
    assert [edited.status_code, password.status_code] == [302, 302]
    assert colleague.email == "partner@staff.test.invalid"
    assert colleague.check_password(NEW_PASSWORD)

    assert _delete_selected(client, "auth_user", colleague).status_code == 302
    assert not User.objects.filter(pk=colleague.pk).exists()


# ---------------------------------------------------------------------------
# API tokens
# ---------------------------------------------------------------------------


def _create_token(client, token_type):
    url = reverse("admin:core_apitoken_add")
    return client.post(url, _filled_in(client.get(url), name="Integration", token_type=token_type))


def test_users_full_role_cannot_create_a_sync_token(signed_in, manager):
    client = signed_in(manager)

    refused = _create_token(client, "sync")
    assert not APIToken.objects.exists()
    assert "token_type" in refused.context["adminform"].form.errors

    allowed = _create_token(client, "custom")
    assert allowed.status_code == 302
    assert APIToken.objects.get().token_type == "custom"


def test_users_full_role_cannot_turn_an_existing_token_into_a_sync_token(signed_in, manager):
    token = APIToken.objects.create(
        name="Integration", token="i" * 64, token_type="custom", created_by=manager
    )

    response = _submit_change(signed_in(manager), "core_apitoken", token, token_type="sync")

    token.refresh_from_db()
    assert token.token_type == "custom"
    assert "token_type" in response.context["adminform"].form.errors


def test_superuser_can_create_a_sync_token(signed_in, owner):
    response = _create_token(signed_in(owner), "sync")

    assert response.status_code == 302
    assert APIToken.objects.get().token_type == "sync"


# A token acts as the person who created it, so reading one is as good as being them.

TOKEN_VALUE = "abcd" + "q" * 56 + "wxyz"
MASKED_VALUE = "abcd...wxyz"


@pytest.fixture
def owners_token(owner):
    return APIToken.objects.create(
        name="Owner's integration", token=TOKEN_VALUE, token_type="custom", created_by=owner
    )


def _token_page(client, token):
    return client.get(reverse("admin:core_apitoken_change", args=[token.pk]))


def _token_list(client, **query):
    """The HTML of the token list."""
    response = client.get(reverse("admin:core_apitoken_changelist"), query)
    assert response.status_code == 200
    return response.content.decode()


@pytest.mark.parametrize("level", ["view", "full"])
def test_another_persons_token_is_shown_masked(signed_in, staff_with_role, owners_token, level):
    client = signed_in(staff_with_role("hr", {"users": level}))

    page = _token_page(client, owners_token)
    html = page.content.decode()

    assert page.status_code == 200
    assert TOKEN_VALUE not in html
    assert MASKED_VALUE in html
    listing = _token_list(client)
    assert TOKEN_VALUE not in listing
    assert MASKED_VALUE in listing


def test_saving_another_persons_token_neither_shows_nor_changes_its_value(
    signed_in, manager, owner, owners_token
):
    client = signed_in(manager)
    url = reverse("admin:core_apitoken_change", args=[owners_token.pk])

    response = client.post(
        url, _filled_in(client.get(url), name="Renamed", token="x" * 64), follow=True
    )

    assert TOKEN_VALUE not in response.content.decode()
    owners_token.refresh_from_db()
    assert (owners_token.name, owners_token.token) == ("Renamed", TOKEN_VALUE)
    assert owners_token.created_by == owner


def test_a_superuser_can_read_every_token(signed_in, owner, manager):
    token = APIToken.objects.create(
        name="Manager's integration", token=TOKEN_VALUE, token_type="custom", created_by=manager
    )

    assert TOKEN_VALUE in _token_page(signed_in(owner), token).content.decode()


def test_users_full_role_can_create_a_token_and_read_their_own(signed_in, manager):
    client = signed_in(manager)

    assert _create_token(client, "custom").status_code == 302

    token = APIToken.objects.get()
    assert token.created_by == manager
    token.token = TOKEN_VALUE  # a known value to look for
    token.save(update_fields=["token"])
    assert TOKEN_VALUE in _token_page(client, token).content.decode()


def test_tokens_are_found_by_name_and_only_by_a_superuser_by_value(
    signed_in, manager, owner, owners_token
):
    def finds(client, text):
        return MASKED_VALUE in _token_list(client, q=text)

    assert finds(signed_in(manager), "integration")
    assert not finds(signed_in(manager), TOKEN_VALUE)
    assert not finds(signed_in(manager), TOKEN_VALUE[:5])
    assert finds(signed_in(owner), TOKEN_VALUE)


def test_sync_tokens_do_not_exist_for_anyone_but_a_superuser(signed_in, staff_with_role, owner):
    """Not even for the person who created it, should they have lost that status."""
    manager = staff_with_role("hr-manager", {"users": "full"})
    tokens = [
        APIToken.objects.create(
            name=f"Production sync {n}", token=str(n) * 64, token_type="sync", created_by=creator
        )
        for n, creator in enumerate([owner, manager])
    ]
    client = signed_in(manager)

    listing = _token_list(client)
    for token in tokens:
        assert token.name not in listing
        page = _token_page(client, token)
        assert (page.status_code, token.token in page.content.decode()) == (302, False)
        client.post(reverse("admin:core_apitoken_delete", args=[token.pk]), {"post": "yes"})
    client.post(
        reverse("admin:core_apitoken_changelist"),
        {
            "action": "delete_selected",
            "_selected_action": [token.pk for token in tokens],
            "post": "yes",
        },
    )
    assert APIToken.objects.count() == 2

    owner_client = signed_in(owner)
    assert tokens[0].name in _token_list(owner_client)
    assert tokens[0].token in _token_page(owner_client, tokens[0]).content.decode()
