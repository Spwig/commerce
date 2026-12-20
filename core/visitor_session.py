"""Which requests should get a session of their own, and clearing up old sessions."""

from urllib.parse import urlsplit

from django.utils import timezone


def can_keep_session(request):
    """Whether whoever sent the request can send a session cookie back.

    A storefront's own server, or a crawler, asks without any cookie and never returns one,
    so each of its requests would leave a session behind that nobody can use. The same goes
    for pages of another site: their browser keeps no cookie from here (CORS_ALLOW_CREDENTIALS).
    """
    if request.session.session_key or request.COOKIES:
        return True
    site = request.headers.get("Sec-Fetch-Site")
    if site:
        return site in ("same-origin", "none")
    # Browsers leave it out for stores without HTTPS, so see which page is asking
    page = request.headers.get("Origin") or request.headers.get("Referer") or ""
    try:
        return urlsplit(page).netloc == request.get_host()
    except ValueError:  # Not an address
        return False


def delete_expired_sessions(batch_size=5000):
    """Delete the sessions that have expired, and return how many there were.

    In batches, because a store that has never cleared them can have hundreds of thousands.
    """
    from django.contrib.sessions.models import Session

    deleted = 0
    while True:
        expired = Session.objects.filter(expire_date__lt=timezone.now())
        keys = list(expired.values_list("pk", flat=True)[:batch_size])
        if not keys:
            return deleted
        # Checked again: a visitor may have come back since the keys were read
        count, _ = expired.filter(pk__in=keys).delete()
        deleted += count
        if not count:
            return deleted
