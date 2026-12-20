"""Review moderation through the storefront reviews API.

A customer's review is published only once the merchant approves it, unless the
store auto-approves reviews. These tests pin that down for new reviews and for
edits, and the rules around them:

* an edit to what shoppers read (rating, title, comment, images) sends an
  approved review back for approval; an edit that changes nothing does not;
* a review stays on the product it was written for;
* the author keeps seeing, editing and deleting their own pending review, and
  nobody else can find it;
* staff who may moderate reviews edit without un-approving them;
* image links are limited to the store's own media;
* the storefront's thank-you message only promises moderation when there is some.

The original report: an approved review could be rewritten and moved to another
product while it stayed approved and public.
"""

from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser, Group
from django.contrib.sessions.backends.db import SessionStore
from django.contrib.sites.models import Site
from django.core.cache import cache
from django.core.files.storage import default_storage
from django.template import engines
from django.test import RequestFactory
from django.utils import timezone
from rest_framework.test import APIClient

from catalog.models import ProductReview
from catalog.services.review_moderation import store_media_hosts
from core.models import SiteSettings
from domain_ssl.models import DomainConfiguration
from domain_ssl.services.domain_service import DOMAIN_CACHE_KEY
from staff_roles.models import StaffRole
from staff_roles.services import invalidate_user_cache
from tests.factories import ProductFactory, UserFactory

pytestmark = [pytest.mark.django_db]

REVIEWS = "/api/catalog/reviews/"
STORE_IMAGE = "http://testserver/media/reviews/kettle.jpg"
PUBLISHED = {"rating": 4, "title": "Solid kettle", "comment": "Boils fast and pours cleanly."}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _clean_cache():
    """Throttle counters and role lookups live in the shared cache, which a test
    database rollback does not undo."""
    cache.clear()
    yield
    cache.clear()


@pytest.fixture(autouse=True)
def _store_domain(db):
    """The store's domain is the test client's host, so STORE_IMAGE is store media.
    Image links are checked against the store's configured domains, not the host a
    request came in on."""
    Site.objects.update_or_create(pk=1, defaults={"domain": "testserver", "name": "Shop"})


def _set_auto_approve(on):
    # update() rather than save(): save() runs full_clean on the whole settings row.
    SiteSettings.objects.filter(pk=1).update(auto_approve_reviews=on)


@pytest.fixture
def moderated_store():
    """Reviews wait for the merchant's approval (the default)."""
    _set_auto_approve(False)


@pytest.fixture
def auto_approving_store():
    """The store publishes reviews without approval."""
    _set_auto_approve(True)


def _client(user=None):
    client = APIClient()
    if user is not None:
        client.force_authenticate(user=user)
    return client


def _detail(review):
    return f"{REVIEWS}{review.pk}/"


def _review(author, product=None, approved=True, **fields):
    data = {**PUBLISHED, **fields}
    return ProductReview.objects.create(
        product=product or ProductFactory(), user=author, is_approved=approved, **data
    )


def _put_payload(review, **changes):
    payload = {
        "product": review.product_id,
        "rating": review.rating,
        "title": review.title,
        "comment": review.comment,
        "images": list(review.images),
    }
    payload.update(changes)
    return payload


def _public_ids(product):
    answer = _client().get(REVIEWS, {"product_id": product.pk})
    assert answer.status_code == 200
    return {row["id"] for row in answer.json()["results"]}


def _staff_with_role(username, categories):
    """A staff user who may enter the admin and holds exactly one role."""
    user = get_user_model().objects.create_user(
        username, f"{username}@staff.test.invalid", "not-a-real-password", is_staff=True
    )
    group = Group.objects.create(name=f"reviews-{username}")
    StaffRole.objects.create(
        group=group,
        display_name=f"Reviews test role: {username}",
        can_access_admin=True,
        permission_categories=categories,
    )
    user.groups.add(group)
    invalidate_user_cache(user)
    return user


# ---------------------------------------------------------------------------
# New reviews
# ---------------------------------------------------------------------------


class TestNewReviewsFollowAutoApprove:
    def test_new_review_waits_for_approval_when_the_store_moderates(self, moderated_store):
        product = ProductFactory()

        answer = _client(UserFactory()).post(
            REVIEWS, {"product": product.pk, **PUBLISHED}, format="json"
        )

        assert answer.status_code == 201
        assert answer.json()["is_approved"] is False
        review = ProductReview.objects.get(pk=answer.json()["id"])
        assert review.is_approved is False
        assert review.pk not in _public_ids(product)

    def test_new_review_is_published_at_once_when_the_store_auto_approves(
        self, auto_approving_store
    ):
        product = ProductFactory()

        answer = _client(UserFactory()).post(
            REVIEWS, {"product": product.pk, **PUBLISHED}, format="json"
        )

        assert answer.status_code == 201
        assert answer.json()["is_approved"] is True
        assert ProductReview.objects.get(pk=answer.json()["id"]).is_approved is True
        assert answer.json()["id"] in _public_ids(product)

    def test_customer_cannot_approve_their_own_new_review(self, moderated_store):
        product = ProductFactory()

        answer = _client(UserFactory()).post(
            REVIEWS, {"product": product.pk, **PUBLISHED, "is_approved": True}, format="json"
        )

        assert answer.status_code == 201
        assert ProductReview.objects.get(pk=answer.json()["id"]).is_approved is False


# ---------------------------------------------------------------------------
# Author edits
# ---------------------------------------------------------------------------


class TestAuthorEditsOfAnApprovedReview:
    @pytest.mark.parametrize(
        "change",
        [
            {"rating": 1},
            {"title": "Broke after a week"},
            {"comment": "Stopped heating after a week."},
            {"images": [STORE_IMAGE]},
        ],
        ids=["rating", "title", "comment", "images"],
    )
    def test_edit_to_published_content_goes_back_for_approval(self, moderated_store, change):
        author = UserFactory()
        review = _review(author)

        answer = _client(author).patch(_detail(review), change, format="json")

        assert answer.status_code == 200
        assert answer.json()["is_approved"] is False
        review.refresh_from_db()
        assert review.is_approved is False
        field, value = next(iter(change.items()))
        assert getattr(review, field) == value
        assert review.pk not in _public_ids(review.product)
        assert _client().get(_detail(review)).status_code == 404

    def test_full_put_with_a_new_comment_goes_back_for_approval(self, moderated_store):
        author = UserFactory()
        review = _review(author)

        answer = _client(author).put(
            _detail(review), _put_payload(review, comment="Rewritten."), format="json"
        )

        assert answer.status_code == 200
        review.refresh_from_db()
        assert review.is_approved is False
        assert review.comment == "Rewritten."

    def test_unchanged_put_keeps_the_review_approved(self, moderated_store):
        author = UserFactory()
        review = _review(author, images=[STORE_IMAGE])

        answer = _client(author).put(_detail(review), _put_payload(review), format="json")

        assert answer.status_code == 200
        assert answer.json()["is_approved"] is True
        review.refresh_from_db()
        assert review.is_approved is True
        assert review.pk in _public_ids(review.product)

    def test_edit_stays_approved_when_the_store_auto_approves(self, auto_approving_store):
        author = UserFactory()
        review = _review(author)

        answer = _client(author).patch(
            _detail(review), {"comment": "Even better after a month."}, format="json"
        )

        assert answer.status_code == 200
        review.refresh_from_db()
        assert review.is_approved is True
        assert review.comment == "Even better after a month."

    def test_edit_never_approves_a_pending_review_even_with_auto_approve_on(
        self, auto_approving_store
    ):
        author = UserFactory()
        review = _review(author, approved=False)

        answer = _client(author).patch(
            _detail(review), {"comment": "Edited", "is_approved": True}, format="json"
        )

        assert answer.status_code == 200
        review.refresh_from_db()
        assert review.is_approved is False


# ---------------------------------------------------------------------------
# A review stays on its product
# ---------------------------------------------------------------------------


class TestReviewStaysOnItsProduct:
    def test_moving_a_review_to_another_product_is_refused(self, moderated_store):
        author = UserFactory()
        review = _review(author)
        original_product = review.product
        other = ProductFactory()

        answer = _client(author).patch(_detail(review), {"product": other.pk}, format="json")

        assert answer.status_code == 400
        assert "product" in answer.json()
        review.refresh_from_db()
        assert review.product_id == original_product.pk
        assert review.is_approved is True

    def test_moving_onto_a_product_the_author_already_reviewed_is_a_400_not_a_500(
        self, moderated_store
    ):
        author = UserFactory()
        first = _review(author)
        second = _review(author, title="The other one")

        answer = _client(author).put(
            _detail(first), _put_payload(first, product=second.product_id), format="json"
        )

        assert answer.status_code == 400
        assert "product" in answer.json()
        first.refresh_from_db()
        assert first.product_id != second.product_id
        assert ProductReview.objects.filter(user=author).count() == 2


# ---------------------------------------------------------------------------
# Pending reviews: the author keeps them, nobody else sees them
# ---------------------------------------------------------------------------


class TestAuthorKeepsTheirPendingReview:
    def test_author_sees_own_pending_review_in_the_list_and_detail(self, moderated_store):
        author = UserFactory()
        review = _review(author, approved=False)

        listed = _client(author).get(REVIEWS, {"product_id": review.product_id})
        detail = _client(author).get(_detail(review))

        assert review.pk in {row["id"] for row in listed.json()["results"]}
        assert detail.status_code == 200
        assert detail.json()["is_approved"] is False

    def test_author_can_edit_own_pending_review(self, moderated_store):
        author = UserFactory()
        review = _review(author, approved=False)

        answer = _client(author).patch(_detail(review), {"title": "Fixed typo"}, format="json")

        assert answer.status_code == 200
        review.refresh_from_db()
        assert review.title == "Fixed typo"
        assert review.is_approved is False

    def test_author_can_delete_own_pending_review(self, moderated_store):
        author = UserFactory()
        review = _review(author, approved=False)

        answer = _client(author).delete(_detail(review))

        assert answer.status_code == 204
        assert not ProductReview.objects.filter(pk=review.pk).exists()

    @pytest.mark.parametrize("method", ["get", "patch", "put", "delete"])
    def test_another_customer_gets_404_for_a_pending_review(self, moderated_store, method):
        review = _review(UserFactory(), approved=False)
        snooper = _client(UserFactory())

        if method in ("patch", "put"):
            payload = _put_payload(review, comment="Hijacked")
            answer = getattr(snooper, method)(_detail(review), payload, format="json")
        else:
            answer = getattr(snooper, method)(_detail(review))

        assert answer.status_code == 404
        review.refresh_from_db()
        assert review.comment == PUBLISHED["comment"]

    def test_another_customer_does_not_see_a_pending_review_in_the_list(self, moderated_store):
        review = _review(UserFactory(), approved=False)

        listed = _client(UserFactory()).get(REVIEWS, {"product_id": review.product_id})

        assert review.pk not in {row["id"] for row in listed.json()["results"]}

    def test_visitor_gets_404_and_an_empty_list_for_a_pending_review(self, moderated_store):
        review = _review(UserFactory(), approved=False)

        assert _client().get(_detail(review)).status_code == 404
        assert review.pk not in _public_ids(review.product)

    def test_another_customer_cannot_edit_an_approved_review(self, moderated_store):
        review = _review(UserFactory())

        answer = _client(UserFactory()).patch(
            _detail(review), {"comment": "Hijacked"}, format="json"
        )

        assert answer.status_code == 403
        review.refresh_from_db()
        assert review.comment == PUBLISHED["comment"]
        assert review.is_approved is True


# ---------------------------------------------------------------------------
# Staff moderation
# ---------------------------------------------------------------------------


class TestStaffEdits:
    def test_staff_with_full_catalog_access_edit_keeps_the_approval(self, moderated_store):
        moderator = _staff_with_role("review-moderator", {"catalog": "full"})
        review = _review(UserFactory())

        answer = _client(moderator).patch(
            _detail(review), {"comment": "Profanity removed by the shop."}, format="json"
        )

        assert answer.status_code == 200
        review.refresh_from_db()
        assert review.comment == "Profanity removed by the shop."
        assert review.is_approved is True

    def test_store_owner_edit_keeps_the_approval(self, moderated_store):
        owner = get_user_model().objects.create_superuser(
            "review-owner", "review-owner@staff.test.invalid", "not-a-real-password"
        )
        review = _review(UserFactory())

        answer = _client(owner).patch(_detail(review), {"rating": 3}, format="json")

        assert answer.status_code == 200
        review.refresh_from_db()
        assert review.rating == 3
        assert review.is_approved is True

    def test_staff_who_may_only_view_the_catalog_cannot_edit_a_customer_review(
        self, moderated_store
    ):
        viewer = _staff_with_role("catalog-viewer", {"catalog": "view"})
        review = _review(UserFactory())

        answer = _client(viewer).patch(_detail(review), {"comment": "Changed"}, format="json")

        assert answer.status_code == 403
        review.refresh_from_db()
        assert review.comment == PUBLISHED["comment"]
        assert review.is_approved is True


# ---------------------------------------------------------------------------
# Images: store media only
# ---------------------------------------------------------------------------


def _patch_images(review, images):
    return _client(review.user).patch(_detail(review), {"images": images}, format="json")


class TestReviewImagesAreStoreMediaOnly:
    @pytest.mark.parametrize(
        "url",
        [
            "http://testserver/media/reviews/kettle.jpg",
            "https://testserver/media/reviews/kettle.webp",
        ],
    )
    def test_store_media_link_is_accepted(self, moderated_store, url):
        review = _review(UserFactory(), approved=False)

        answer = _patch_images(review, [url])

        assert answer.status_code == 200
        review.refresh_from_db()
        assert review.images == [url]

    def test_link_on_the_stores_own_domain_is_accepted(self, moderated_store):
        Site.objects.update_or_create(pk=1, defaults={"domain": "shop.example.com", "name": "Shop"})
        review = _review(UserFactory(), approved=False)
        url = "https://shop.example.com/media/reviews/kettle.jpg"

        answer = _patch_images(review, [url])

        assert answer.status_code == 200
        review.refresh_from_db()
        assert review.images == [url]

    def test_link_on_an_external_media_host_is_accepted(self, moderated_store, settings):
        settings.MEDIA_URL = "https://media.shop-cdn.example/media/"
        review = _review(UserFactory(), approved=False)
        url = "https://media.shop-cdn.example/media/reviews/kettle.jpg"

        answer = _patch_images(review, [url])

        assert answer.status_code == 200
        review.refresh_from_db()
        assert review.images == [url]

    @pytest.mark.parametrize(
        "bad",
        [
            "javascript:alert(document.cookie)",
            "JaVaScRiPt:alert(1)//http://testserver/media/a.jpg",
            "data:image/svg+xml;base64,PHN2Zz48c2NyaXB0PmFsZXJ0KDEpPC9zY3JpcHQ+PC9zdmc+",
            "https://evil.example/media/reviews/kettle.jpg",
            "https://testserver.evil.example/media/reviews/kettle.jpg",
            "https://user:secret@testserver/media/reviews/kettle.jpg",
            "https://testserver@evil.example/media/reviews/kettle.jpg",
            "https://testserver/media/../core/settings.py",
            "https://testserver/media/%2e%2e/%2e%2e/etc/passwd",
            "https://testserver/static/admin/img/icon.svg",
            "ftp://testserver/media/reviews/kettle.jpg",
            "//testserver/media/reviews/kettle.jpg",
            "/media/reviews/kettle.jpg",
            "http://testserver/media/reviews/kettle .jpg",
            "http:\\\\evil.example\\media\\kettle.jpg",
            "",
            42,
            {"src": "http://testserver/media/reviews/kettle.jpg"},
        ],
        ids=[
            "javascript",
            "javascript-mixed-case",
            "data-uri",
            "off-site-host",
            "lookalike-host",
            "userinfo",
            "userinfo-host-swap",
            "dot-dot",
            "encoded-dot-dot",
            "outside-media-path",
            "ftp",
            "scheme-relative",
            "relative-path",
            "whitespace",
            "backslashes",
            "empty",
            "number",
            "object",
        ],
    )
    def test_link_outside_the_store_media_is_refused(self, moderated_store, bad):
        review = _review(UserFactory(), approved=False)

        answer = _patch_images(review, [bad])

        assert answer.status_code == 400
        assert "images" in answer.json()
        review.refresh_from_db()
        assert review.images == []

    def test_a_new_review_with_a_javascript_image_is_refused(self, moderated_store):
        product = ProductFactory()

        answer = _client(UserFactory()).post(
            REVIEWS,
            {"product": product.pk, **PUBLISHED, "images": ["javascript:alert(1)"]},
            format="json",
        )

        assert answer.status_code == 400
        assert "images" in answer.json()
        assert not ProductReview.objects.filter(product=product).exists()

    def test_images_must_be_a_list(self, moderated_store):
        review = _review(UserFactory(), approved=False)

        answer = _patch_images(review, STORE_IMAGE)

        assert answer.status_code == 400
        assert "images" in answer.json()

    def test_five_images_are_accepted_and_a_sixth_is_refused(self, moderated_store):
        review = _review(UserFactory(), approved=False)
        five = [f"http://testserver/media/reviews/{n}.jpg" for n in range(5)]

        assert _patch_images(review, five).status_code == 200
        answer = _patch_images(review, [*five, "http://testserver/media/reviews/5.jpg"])

        assert answer.status_code == 400
        assert "images" in answer.json()
        review.refresh_from_db()
        assert review.images == five

    def test_a_link_of_500_characters_is_accepted_and_501_is_refused(self, moderated_store):
        review = _review(UserFactory(), approved=False)
        prefix, suffix = "http://testserver/media/reviews/", ".jpg"
        at_limit = prefix + "a" * (500 - len(prefix) - len(suffix)) + suffix
        over_limit = prefix + "a" * (501 - len(prefix) - len(suffix)) + suffix
        assert (len(at_limit), len(over_limit)) == (500, 501)

        assert _patch_images(review, [at_limit]).status_code == 200
        answer = _patch_images(review, [over_limit])

        assert answer.status_code == 400
        review.refresh_from_db()
        assert review.images == [at_limit]


class TestExistingImageLinks:
    """Links already on a review (an import from another platform) may stay or go,
    but no new off-site link can be added next to them."""

    IMPORTED = [
        "https://cdn.oldshop.example/reviews/1.jpg",
        "https://cdn.oldshop.example/reviews/2.jpg",
    ]

    def test_existing_links_may_be_sent_back_unchanged(self, moderated_store):
        review = _review(UserFactory(), approved=False, images=list(self.IMPORTED))

        answer = _patch_images(review, list(self.IMPORTED))

        assert answer.status_code == 200
        review.refresh_from_db()
        assert review.images == self.IMPORTED

    def test_existing_links_may_be_removed(self, moderated_store):
        review = _review(UserFactory(), approved=False, images=list(self.IMPORTED))

        answer = _patch_images(review, self.IMPORTED[:1])

        assert answer.status_code == 200
        review.refresh_from_db()
        assert review.images == self.IMPORTED[:1]

    def test_a_new_off_site_link_next_to_existing_ones_is_refused(self, moderated_store):
        review = _review(UserFactory(), approved=False, images=list(self.IMPORTED))

        answer = _patch_images(review, [*self.IMPORTED, "https://cdn.oldshop.example/3.jpg"])

        assert answer.status_code == 400
        review.refresh_from_db()
        assert review.images == self.IMPORTED

    def test_an_imported_review_over_the_limit_may_shrink_but_not_grow(self, moderated_store):
        seven = [f"https://cdn.oldshop.example/reviews/{n}.jpg" for n in range(7)]
        review = _review(UserFactory(), approved=False, images=list(seven))

        assert _patch_images(review, seven[:6]).status_code == 200
        answer = _patch_images(review, [*seven[:6], STORE_IMAGE])

        assert answer.status_code == 400
        review.refresh_from_db()
        assert review.images == seven[:6]


# ---------------------------------------------------------------------------
# Images: which hosts and ports count as the store's
# ---------------------------------------------------------------------------


def _set_store_domain(domain):
    Site.objects.update_or_create(pk=1, defaults={"domain": domain, "name": "Shop"})


def _set_configured_domain(domain):
    """The domain set in the store's domain settings (domain_ssl)."""
    DomainConfiguration.objects.update_or_create(pk=1, defaults={"domain": domain})
    cache.delete(DOMAIN_CACHE_KEY)


class TestReviewImagePorts:
    @pytest.mark.parametrize(
        "url",
        [
            "https://testserver:443/media/reviews/kettle.jpg",
            "http://testserver:80/media/reviews/kettle.jpg",
        ],
        ids=["https-443", "http-80"],
    )
    def test_the_schemes_default_port_written_out_is_accepted(self, moderated_store, url):
        review = _review(UserFactory(), approved=False)

        answer = _patch_images(review, [url])

        assert answer.status_code == 200
        review.refresh_from_db()
        assert review.images == [url]

    @pytest.mark.parametrize(
        "url",
        [
            "https://testserver:6379/media/reviews/kettle.jpg",
            "http://testserver:6379/media/reviews/kettle.jpg",
            "http://testserver:443/media/reviews/kettle.jpg",
            "https://testserver:80/media/reviews/kettle.jpg",
            "https://testserver:8443/media/reviews/kettle.jpg",
            "http://testserver:99999/media/reviews/kettle.jpg",
        ],
        ids=["https-6379", "http-6379", "http-443", "https-80", "https-8443", "out-of-range"],
    )
    def test_any_other_port_on_the_store_host_is_refused(self, moderated_store, url):
        review = _review(UserFactory(), approved=False)

        answer = _patch_images(review, [url])

        assert answer.status_code == 400
        assert "images" in answer.json()
        review.refresh_from_db()
        assert review.images == []

    def test_a_port_named_in_media_url_is_accepted_on_the_media_host_only(
        self, moderated_store, settings
    ):
        settings.MEDIA_URL = "https://media.shop-cdn.example:8443/media/"
        review = _review(UserFactory(), approved=False)
        on_media_host = "https://media.shop-cdn.example:8443/media/reviews/kettle.jpg"

        assert _patch_images(review, [on_media_host]).status_code == 200
        for elsewhere in (
            "https://testserver:8443/media/reviews/kettle.jpg",
            "https://media.shop-cdn.example:9443/media/reviews/kettle.jpg",
        ):
            answer = _patch_images(review, [on_media_host, elsewhere])
            assert answer.status_code == 400, elsewhere

        review.refresh_from_db()
        assert review.images == [on_media_host]


# Loopback names and private IP literals (IPv6 in URL brackets).
LOCAL_HOSTS = [
    "localhost",
    "shop.localhost",
    "127.0.0.1",
    "[::1]",
    "10.0.0.5",
    "192.168.1.20",
    "172.16.4.2",
]
LOCAL_HOST_IDS = [
    "localhost",
    "sub-localhost",
    "ipv4-loopback",
    "ipv6-loopback",
    "10",
    "192",
    "172",
]


class TestReviewImageHostsAreTheStoresOwnDomains:
    @pytest.mark.parametrize("host", LOCAL_HOSTS, ids=LOCAL_HOST_IDS)
    def test_a_local_or_ip_host_is_refused_even_as_the_store_domain(self, moderated_store, host):
        _set_store_domain(host)
        review = _review(UserFactory(), approved=False)

        answer = _patch_images(review, [f"http://{host}/media/reviews/kettle.jpg"])

        assert answer.status_code == 400
        review.refresh_from_db()
        assert review.images == []

    @pytest.mark.parametrize("host", LOCAL_HOSTS, ids=LOCAL_HOST_IDS)
    def test_a_local_or_ip_host_is_refused_even_as_the_configured_domain(
        self, moderated_store, host
    ):
        _set_configured_domain(host)
        review = _review(UserFactory(), approved=False)

        answer = _patch_images(review, [f"https://{host}/media/reviews/kettle.jpg"])

        assert answer.status_code == 400
        review.refresh_from_db()
        assert review.images == []

    def test_a_local_ip_media_host_is_refused(self, moderated_store, settings):
        settings.MEDIA_URL = "http://127.0.0.1:9000/media/"
        review = _review(UserFactory(), approved=False)

        answer = _patch_images(review, ["http://127.0.0.1:9000/media/reviews/kettle.jpg"])

        assert answer.status_code == 400

    @pytest.mark.parametrize("domain", ["localhost", "localhost:8000"])
    def test_a_localhost_store_domain_gives_no_store_host(self, moderated_store, settings, domain):
        settings.MEDIA_URL = "/media/"
        _set_store_domain(domain)
        _set_configured_domain("")
        review = _review(UserFactory(), approved=False)

        assert store_media_hosts() == set()
        answer = _patch_images(review, [f"http://{domain}/media/reviews/kettle.jpg"])
        assert answer.status_code == 400

    def test_the_configured_domain_is_accepted(self, moderated_store):
        _set_configured_domain("www.real-shop.example")
        review = _review(UserFactory(), approved=False)
        url = "https://www.real-shop.example/media/reviews/kettle.jpg"

        answer = _patch_images(review, [url])

        assert answer.status_code == 200
        review.refresh_from_db()
        assert review.images == [url]
        assert Site.objects.get(pk=1).domain == "testserver"

    def test_the_requests_own_host_does_not_count_by_itself(self, moderated_store):
        _set_store_domain("shop.example.com")
        _set_configured_domain("")
        review = _review(UserFactory(), approved=False)

        # The API client's requests come in on "testserver", an allowed host.
        refused = _patch_images(review, [STORE_IMAGE])
        assert refused.status_code == 400

        _set_store_domain("testserver")
        accepted = _patch_images(review, [STORE_IMAGE])
        assert accepted.status_code == 200
        review.refresh_from_db()
        assert review.images == [STORE_IMAGE]


class TestReviewImagesOnTheStorageBackend:
    """Where the storage backend really serves files (S3 and the like) is store media."""

    @pytest.fixture
    def storage_at(self, monkeypatch):
        """Make the storage backend hand out URLs like ``url_for(name)``.

        Patched on the backend's class: Django swaps the default_storage instance
        whenever STATIC_URL or STORAGES change, which would drop an instance patch.
        """

        def serve_from(url_for):
            backend = default_storage.__class__  # the configured backend's class
            monkeypatch.setattr(backend, "url", lambda storage, name: url_for(name))

        return serve_from

    @pytest.mark.parametrize(
        ("url_for", "accepted", "refused"),
        [
            (
                lambda name: f"https://shop-media.s3.eu-west-1.amazonaws.com/{name}",
                "https://shop-media.s3.eu-west-1.amazonaws.com/reviews/kettle.jpg",
                "https://other-shop.s3.eu-west-1.amazonaws.com/reviews/kettle.jpg",
            ),
            (
                lambda name: f"https://shop-media.s3.amazonaws.com/{name}?X-Amz-Signature=abc",
                "https://shop-media.s3.amazonaws.com/reviews/kettle.jpg",
                "https://shop-media.s3.amazonaws.com.evil.example/reviews/kettle.jpg",
            ),
            (
                lambda name: f"https://cdn.shop-files.example/store-files/{name}",
                "https://cdn.shop-files.example/store-files/reviews/kettle.jpg",
                "https://cdn.shop-files.example/somewhere-else/kettle.jpg",
            ),
            (
                lambda name: f"https://minio.shop-files.example:9000/media/{name}",
                "https://minio.shop-files.example:9000/media/reviews/kettle.jpg",
                "https://minio.shop-files.example:9001/media/reviews/kettle.jpg",
            ),
        ],
        ids=["bucket-root", "signed-url", "path-prefix", "own-port"],
    )
    def test_links_on_the_storage_host_under_its_prefix_are_accepted(
        self, moderated_store, storage_at, url_for, accepted, refused
    ):
        storage_at(url_for)
        review = _review(UserFactory(), approved=False)

        assert _patch_images(review, [accepted]).status_code == 200
        answer = _patch_images(review, [accepted, refused])

        assert answer.status_code == 400
        review.refresh_from_db()
        assert review.images == [accepted]

    def test_static_files_on_the_storage_host_are_refused(
        self, moderated_store, storage_at, settings
    ):
        storage_at(lambda name: f"https://cdn.shop-files.example/{name}")
        settings.STATIC_URL = "https://cdn.shop-files.example/static/"
        review = _review(UserFactory(), approved=False)

        answer = _patch_images(review, ["https://cdn.shop-files.example/static/admin/img/x.svg"])

        assert answer.status_code == 400
        assert (
            _patch_images(review, ["https://cdn.shop-files.example/reviews/a.jpg"]).status_code
            == 200
        )

    def test_static_files_on_the_store_domain_are_refused(self, moderated_store, settings):
        settings.MEDIA_URL = "/"
        settings.STATIC_URL = "/static/"
        review = _review(UserFactory(), approved=False)

        answer = _patch_images(review, ["http://testserver/static/admin/img/icon.svg"])

        assert answer.status_code == 400
        review.refresh_from_db()
        assert review.images == []

    @pytest.mark.parametrize("scheme", ["http", "https"])
    def test_an_explicit_port_0_is_refused(self, moderated_store, scheme):
        review = _review(UserFactory(), approved=False)

        answer = _patch_images(review, [f"{scheme}://testserver:0/media/reviews/kettle.jpg"])

        assert answer.status_code == 400
        review.refresh_from_db()
        assert review.images == []


# ---------------------------------------------------------------------------
# Review dates are the store's, not the customer's
# ---------------------------------------------------------------------------

LONG_AGO = "2001-01-01T00:00:00Z"
FAR_AHEAD = "2099-01-01T00:00:00Z"


class TestCustomersCannotSetReviewDates:
    def test_a_new_review_is_dated_when_it_is_written(self, moderated_store):
        product = ProductFactory()
        before = timezone.now()

        answer = _client(UserFactory()).post(
            REVIEWS,
            {"product": product.pk, **PUBLISHED, "created_at": FAR_AHEAD, "updated_at": LONG_AGO},
            format="json",
        )

        assert answer.status_code == 201
        review = ProductReview.objects.get(pk=answer.json()["id"])
        assert before <= review.created_at <= timezone.now()
        assert before <= review.updated_at <= timezone.now()

    @pytest.mark.parametrize("date", [LONG_AGO, FAR_AHEAD], ids=["back-dated", "forward-dated"])
    def test_an_edit_cannot_move_a_reviews_dates(self, moderated_store, date):
        author = UserFactory()
        review = _review(author)
        written = timezone.now() - timedelta(days=10)
        ProductReview.objects.filter(pk=review.pk).update(created_at=written)
        before = timezone.now()

        answer = _client(author).patch(
            _detail(review), {"created_at": date, "updated_at": date}, format="json"
        )

        assert answer.status_code == 200
        review.refresh_from_db()
        assert review.created_at == written
        assert review.updated_at >= before
        assert not answer.json()["created_at"].startswith(date[:4])


# ---------------------------------------------------------------------------
# Storefront thank-you message
# ---------------------------------------------------------------------------


def _render_reviews_element():
    """Render a reviews_display element with its write-a-review form, the way a
    storefront page renders it (context processors included)."""
    from page_builder.models import Element, Page

    product = ProductFactory()
    page = Page.objects.create(title="Reviews", slug=f"reviews-{product.pk}", status="published")
    element = Element.objects.create(
        page=page,
        name="Reviews",
        element_type="reviews_display",
        content={
            "title": "What customers say",
            "show_write_review": True,
            "product_id": product.pk,
        },
    )
    request = RequestFactory().get("/en/")
    request.user = AnonymousUser()
    request.session = SessionStore()
    template = engines["django"].from_string("{% load element_tags %}{% render_element element %}")
    return template.render({"element": element}, request)


class TestStorefrontThankYouMessage:
    MODERATED = "Thank you for your review! It will be visible once approved."

    def test_message_mentions_approval_when_the_store_moderates(self, moderated_store):
        html = _render_reviews_element()

        assert "reviews-display__form-message--success" in html
        assert self.MODERATED in html

    def test_message_does_not_mention_approval_when_the_store_auto_approves(
        self, auto_approving_store
    ):
        html = _render_reviews_element()

        assert "reviews-display__form-message--success" in html
        assert "Thank you for your review!" in html
        assert "visible once approved" not in html


# ---------------------------------------------------------------------------
# The original report
# ---------------------------------------------------------------------------


class TestApprovedReviewCannotBeRewrittenAndMovedWhileStayingPublic:
    def test_rewrite_and_move_of_an_approved_review_is_refused_and_nothing_changes(
        self, moderated_store
    ):
        author = UserFactory()
        review = _review(author)
        home_product = review.product
        target = ProductFactory()
        rewrite = {"rating": 1, "title": "Do not buy", "comment": "Buy the other brand instead."}

        answer = _client(author).put(
            _detail(review), _put_payload(review, product=target.pk, **rewrite), format="json"
        )

        assert answer.status_code == 400
        review.refresh_from_db()
        assert review.product_id == home_product.pk
        assert (review.rating, review.title, review.comment) == (
            PUBLISHED["rating"],
            PUBLISHED["title"],
            PUBLISHED["comment"],
        )
        assert review.is_approved is True
        assert _public_ids(target) == set()

    def test_rewrite_without_the_move_is_taken_off_the_store_until_approved(self, moderated_store):
        author = UserFactory()
        review = _review(author)
        rewrite = {"rating": 1, "title": "Do not buy", "comment": "Buy the other brand instead."}

        answer = _client(author).patch(_detail(review), rewrite, format="json")

        assert answer.status_code == 200
        review.refresh_from_db()
        assert review.is_approved is False
        public = _client().get(REVIEWS)
        assert "Buy the other brand instead." not in public.content.decode()
        assert review.pk not in _public_ids(review.product)
