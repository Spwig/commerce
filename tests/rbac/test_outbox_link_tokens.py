"""Staff read an email in the outbox, but can't act as its recipient through its links.

Staff other than the owner may read the body of a newsletter, which carries the
recipient's unsubscribe and preferences links, and its headers carry List-Unsubscribe.
For them the outbox leaves out the headers and shows each body read-only, with the token
of every link that acts for the recipient hidden. The owner sees everything.
"""

import pytest
from django.urls import reverse

from tests.factories import EmailOutboxFactory

pytestmark = [
    pytest.mark.django_db,
    pytest.mark.integrity,
    pytest.mark.usefixtures("no_background_work"),
]

# path of a link that acts for the recipient -> its token
TOKENS = {
    "/marketing/unsubscribe/": "tok-unsubscribe-1a2b3c",
    "/blog/preferences/": "tok-preferences-4d5e6f",
    "/newsletter/confirm/": "tok-confirm-7a8b9c",
    "/blog/verify/": "tok-verify-0d1e2f",
    "/staff/accept/": "tok-accept-3a4b5c",
    "/downloads/download/": "tok-download-6d7e8f",
    "/pos/receipt/": "tok-receipt-9a0b1c",
}
LIST_UNSUBSCRIBE = "https://shop.test/marketing/unsubscribe/tok-header-2d3e4f/"


def _links(separator):
    return separator.join(f"https://shop.test{path}{token}/" for path, token in TOKENS.items())


@pytest.fixture
def newsletter():
    """A newsletter, whose body staff may read."""
    html = "".join(
        f'<a href="https://shop.test{path}{token}/">link</a>' for path, token in TOKENS.items()
    )
    return EmailOutboxFactory(
        template_type="newsletter",
        to_email="jane@customer.test.invalid",
        html_body=f"<p>Spring sale on now</p>{html}",
        text_body=f"Spring sale on now\n{_links(chr(10))}",
        headers={"List-Unsubscribe": f"<{LIST_UNSUBSCRIBE}>", "X-Campaign": "spring"},
    )


def _page(client, message):
    response = client.get(reverse("admin:email_system_emailoutbox_change", args=[message.pk]))
    assert response.status_code == 200
    html = response.content.decode()
    assert message.subject in html
    return response, html


@pytest.mark.parametrize("level", ["view", "full"])
def test_staff_read_the_body_with_every_acting_token_hidden(
    signed_in, staff_with_role, newsletter, level
):
    _response, html = _page(signed_in(staff_with_role("mail", {"email": level})), newsletter)

    assert "Spring sale on now" in html, "the body itself is shown"
    for path, token in TOKENS.items():
        assert token not in html, path
        assert f"{path}********" in html, path


@pytest.mark.parametrize("level", ["view", "full"])
def test_staff_see_no_headers(signed_in, staff_with_role, newsletter, level):
    _response, html = _page(signed_in(staff_with_role("mail", {"email": level})), newsletter)

    assert "tok-header" not in html
    assert "X-Campaign" not in html


def test_staff_with_full_access_see_the_bodies_read_only(signed_in, staff_with_role, newsletter):
    _response, html = _page(signed_in(staff_with_role("mail", {"email": "full"})), newsletter)

    assert 'name="html_body"' not in html and 'name="text_body"' not in html


def test_the_owner_sees_everything(signed_in, owner, newsletter):
    _response, html = _page(signed_in(owner), newsletter)

    for token in TOKENS.values():
        assert token in html
    assert "tok-header" in html
    assert "********" not in html
