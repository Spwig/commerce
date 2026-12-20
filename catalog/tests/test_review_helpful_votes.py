"""Helpful votes on reviews: one per customer per review, counted atomically.

Votes used to be remembered in the session, so a token client (a new session
every request) or a cleared cookie could vote without limit, and the count was
incremented in Python, so racing votes were lost.
"""

import threading

import pytest
from django.contrib.auth.models import AnonymousUser
from django.core.cache import cache
from django.db import IntegrityError, connection, transaction
from rest_framework.test import APIClient

from catalog.models import ProductReview, ReviewVote
from catalog.services.review_votes import VoteRefused, mark_review_helpful
from tests.factories import ProductFactory, UserFactory

REVIEWS = "/api/catalog/reviews/"


def _review(author=None, helpful_count=0):
    return ProductReview.objects.create(
        product=ProductFactory(),
        user=author or UserFactory(),
        rating=5,
        title="Lovely",
        comment="Would buy again.",
        is_approved=True,
        helpful_count=helpful_count,
    )


def _vote_url(review):
    return f"{REVIEWS}{review.pk}/mark_helpful/"


def _client(user=None):
    client = APIClient()
    if user is not None:
        client.force_authenticate(user=user)
    return client


def _count(review):
    return ProductReview.objects.values_list("helpful_count", flat=True).get(pk=review.pk)


@pytest.mark.django_db
class TestOneVotePerCustomer:
    @pytest.fixture(autouse=True)
    def _clean_cache(self):
        cache.clear()
        yield
        cache.clear()

    def test_a_customer_vote_counts_once_and_is_recorded(self):
        review = _review(helpful_count=3)
        voter = UserFactory()

        answer = _client(voter).post(_vote_url(review))

        assert answer.status_code == 200
        assert answer.json() == {"success": True, "helpful_count": 4}
        assert _count(review) == 4
        assert ReviewVote.objects.filter(review=review, user=voter).count() == 1

    def test_a_repeat_vote_is_refused_even_from_a_fresh_session(self):
        review = _review()
        voter = UserFactory()
        assert _client(voter).post(_vote_url(review)).status_code == 200

        # A new client is a new session: what a token client or a cleared cookie looks like.
        answer = _client(voter).post(_vote_url(review))

        assert answer.status_code == 400
        assert "error" in answer.json()
        assert _count(review) == 1
        assert ReviewVote.objects.filter(review=review).count() == 1

    def test_the_author_cannot_vote_for_their_own_review(self):
        author = UserFactory()
        review = _review(author=author)

        answer = _client(author).post(_vote_url(review))

        assert answer.status_code == 400
        assert _count(review) == 0
        assert not ReviewVote.objects.filter(review=review).exists()

    def test_a_visitor_cannot_vote(self):
        review = _review()

        answer = _client().post(_vote_url(review))

        assert answer.status_code == 401
        assert _count(review) == 0
        assert not ReviewVote.objects.exists()

    def test_the_vote_service_refuses_a_visitor(self):
        review = _review()

        with pytest.raises(VoteRefused):
            mark_review_helpful(review, AnonymousUser())

        assert _count(review) == 0

    def test_the_database_allows_one_vote_per_customer_per_review(self):
        review = _review()
        voter = UserFactory()
        ReviewVote.objects.create(review=review, user=voter)

        with pytest.raises(IntegrityError), transaction.atomic():
            ReviewVote.objects.create(review=review, user=voter)

    def test_a_vote_leaves_the_reviews_updated_at_alone(self):
        review = _review()
        updated_at = ProductReview.objects.get(pk=review.pk).updated_at

        _client(UserFactory()).post(_vote_url(review))

        assert ProductReview.objects.get(pk=review.pk).updated_at == updated_at


def _vote_at_the_same_time(review, voters):
    """Each voter votes from its own thread and connection, all released together."""
    barrier = threading.Barrier(len(voters), timeout=20)
    outcomes, lock = [], threading.Lock()

    def vote(voter):
        try:
            barrier.wait()
            try:
                outcome = ("ok", mark_review_helpful(review, voter))
            except VoteRefused as refused:
                outcome = ("refused", refused)
            with lock:
                outcomes.append(outcome)
        finally:
            connection.close()

    threads = [threading.Thread(target=vote, args=(voter,)) for voter in voters]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)
    assert not any(thread.is_alive() for thread in threads), "a vote never finished"
    return outcomes


@pytest.mark.django_db(transaction=True)
class TestVotesRacingEachOther:
    """Real threads and connections, so the votes are committed and can race."""

    def test_two_customers_voting_at_once_both_count(self):
        review = _review(helpful_count=10)

        outcomes = _vote_at_the_same_time(review, [UserFactory(), UserFactory()])

        assert sorted(kind for kind, _ in outcomes) == ["ok", "ok"]
        assert _count(review) == 12
        assert ReviewVote.objects.filter(review=review).count() == 2

    def test_one_customer_voting_twice_at_once_counts_once(self):
        review = _review(helpful_count=10)
        voter = UserFactory()

        outcomes = _vote_at_the_same_time(review, [voter, voter])

        assert sorted(kind for kind, _ in outcomes) == ["ok", "refused"]
        assert _count(review) == 11
        assert ReviewVote.objects.filter(review=review).count() == 1
