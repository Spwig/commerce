"""
Limits on subscribing to the blog.

Anyone may subscribe any address, from the storefront form or the API, and each request can
send a verification email. These limits keep the store from being used to mail someone again
and again.
"""

import hashlib

from django.core.cache import cache

# How often one visitor address (REMOTE_ADDR) may subscribe; the form and the API share the
# counts. For django-ratelimit.
SUBSCRIBE_RATE = "5/m"
SUBSCRIBE_RATE_GROUP = "blog.subscribe"
LONGER_SUBSCRIBE_LIMITS = (  # (group, rate, seconds to wait past it)
    ("blog.subscribe.hour", "20/h", 60 * 60),
    ("blog.subscribe.day", "50/d", 24 * 60 * 60),
)

# A verification email goes to one address at most once in this many seconds, and at most
# this many times a day; and the store sends at most this many an hour, and a day, to all
# addresses (the owner hears when the daily limit is reached)
VERIFICATION_EMAIL_INTERVAL = 10 * 60
VERIFICATION_EMAILS_PER_ADDRESS_PER_DAY = 3
VERIFICATION_EMAILS_PER_HOUR = 100
VERIFICATION_EMAILS_PER_DAY = 500

# Addresses at one organisation's domain could be many spellings of one mailbox (a catch-all
# domain takes any name), so its addresses get this many verification emails an hour and a
# day, all together. Free mail providers, whose addresses are separate people, are left out.
VERIFICATION_EMAILS_PER_DOMAIN_PER_HOUR = 10
VERIFICATION_EMAILS_PER_DOMAIN_PER_DAY = 30
FREE_MAIL_DOMAINS = frozenset(
    {
        "gmail.com",
        "googlemail.com",
        "outlook.com",
        "hotmail.com",
        "live.com",
        "msn.com",
        "yahoo.com",
        "ymail.com",
        "icloud.com",
        "me.com",
        "mac.com",
        "aol.com",
        "proton.me",
        "protonmail.com",
        "gmx.com",
        "gmx.de",
        "gmx.net",
        "web.de",
        "mail.com",
        "yandex.com",
        "yandex.ru",
        "mail.ru",
        "qq.com",
        "163.com",
        "126.com",
        "naver.com",
        "zoho.com",
        "fastmail.com",
        "tutanota.com",
    }
)
# Second-level labels under which organisations register (example.co.uk, example.com.au)
_SHARED_SECOND_LEVELS = frozenset({"co", "com", "org", "net", "ac", "gov", "edu", "ne", "or"})

# Country domains under which organisations register directly (example.de)
_DIRECT_COUNTRY_DOMAINS = frozenset(
    {"de", "fr", "nl", "it", "es", "ch", "at", "be", "se", "no", "dk", "fi", "pl", "cz", "ie"}
    | {"pt", "ru", "ca", "eu", "io", "co", "me", "tv", "ai", "ly", "to", "sh"}
)

TOO_MANY_REQUESTS = "Too many requests. Please try again in a minute."

# The one answer to every subscribe request that is let through, so it doesn't tell anyone
# whether an address is subscribed, pending or unsubscribed
SUBSCRIBE_ANSWER = "Thank you! If your address needs confirming, we have sent you an email."
TOO_MANY_REQUESTS_TODAY = "Too many requests. Please try again later."


def wait_before_subscribing(request):
    """Count a subscribe request against the hourly and daily limits per visitor address.

    Returns 0, or the seconds to wait when one is reached. The 5-a-minute limit is a
    decorator on the views (SUBSCRIBE_RATE).
    """
    from django_ratelimit.core import is_ratelimited

    for group, rate, wait in LONGER_SUBSCRIBE_LIMITS:
        if is_ratelimited(request, group=group, key="ip", rate=rate, method="POST", increment=True):
            return wait
    return 0


def is_plain_address(email):
    """Whether an address is written plainly: in ASCII, its name neither quoted nor escaped.

    Quoted names ("v\\ictim"@example.com) and look-alike characters reach the same mailbox as
    the plain spelling but would count as other addresses, so subscribing refuses them.
    """
    return email.isascii() and '"' not in email and "\\" not in email


def mail_domain(email):
    """The domain an organisation registered, for an address: subdomains fold into it.

    Country domains register under many different suffixes (example.co.uk, example.id.au,
    school.k12.ca.us) and this has no list of them all. An address under a country domain
    that isn't known to register directly or under a known second level counts as its full
    domain, so strangers are never grouped as one organisation.
    """
    labels = email.strip().lower().rpartition("@")[2].split(".")
    tld = labels[-1]
    if len(tld) != 2:  # com, org, shop: registered directly under it
        keep = 2
    elif len(labels) >= 3 and labels[-2] in _SHARED_SECOND_LEVELS:
        keep = 3
    elif tld in _DIRECT_COUNTRY_DOMAINS:
        keep = 2
    else:
        keep = len(labels)
    return ".".join(labels[-keep:])


def canonical_address(email):
    """The mailbox an address reaches, so its other spellings count as the same address.

    Without "+tags", which most providers deliver to the same mailbox, and for Gmail without
    dots, which Gmail ignores.
    """
    local, _, domain = email.strip().lower().rpartition("@")
    local = local.split("+", 1)[0]
    if domain in ("gmail.com", "googlemail.com"):
        local = local.replace(".", "")
        domain = "gmail.com"
    return f"{local}@{domain}"


def _counted(key_part, now, per_hour, per_day):
    return [
        (f"blog:verification_mails:{key_part}:{now:%Y%m%d%H}", 2 * 60 * 60, per_hour),
        (f"blog:verification_mails:{key_part}:{now:%Y%m%d}", 2 * 24 * 60 * 60, per_day),
    ]


def _claim_verification_email(email):
    """Claim a verification email for an address, within the limits above.

    Returns the claim, to give back if the email isn't queued after all; None when the
    address, its domain or the store has had as many as it may for now.
    """
    from django.utils import timezone

    now = timezone.now()
    digest = hashlib.sha256(canonical_address(email).encode()).hexdigest()
    store_day = f"blog:verification_mails:store:{now:%Y%m%d}"
    counters = [
        (
            f"blog:verification_mails:{digest}:{now:%Y%m%d}",
            2 * 24 * 60 * 60,
            VERIFICATION_EMAILS_PER_ADDRESS_PER_DAY,
        ),
        *_counted("store", now, VERIFICATION_EMAILS_PER_HOUR, VERIFICATION_EMAILS_PER_DAY),
    ]
    domain = mail_domain(email)
    if domain not in FREE_MAIL_DOMAINS:
        domain_digest = hashlib.sha256(domain.encode()).hexdigest()[:32]
        counters += _counted(
            f"domain:{domain_digest}",
            now,
            VERIFICATION_EMAILS_PER_DOMAIN_PER_HOUR,
            VERIFICATION_EMAILS_PER_DOMAIN_PER_DAY,
        )

    used = cache.get_many([key for key, _, _ in counters])
    if any(used.get(key, 0) >= limit for key, _, limit in counters):
        if used.get(store_day, 0) >= VERIFICATION_EMAILS_PER_DAY:
            _tell_owner_daily_limit_reached(now)
        return None
    interval_key = f"blog:verification_mail:{digest}"
    if not cache.add(interval_key, 1, VERIFICATION_EMAIL_INTERVAL):
        return None
    # The counts read above may be out of date: another request may have taken the last
    # email since. What the atomic increment returns decides.
    claim = (interval_key, [key for key, _, _ in counters])
    over = False
    for key, lifetime, limit in counters:
        cache.add(key, 0, lifetime)
        try:
            count = cache.incr(key)
        except ValueError:  # Its window ended in between
            cache.set(key, 1, lifetime)
            count = 1
        over = over or count > limit
    if over:
        _give_back(claim)
        return None
    return claim


def _tell_owner_daily_limit_reached(now):
    """Email the store owner that today's verification emails are used up; once a day."""
    key = f"blog:verification_mails:limit_notice:{now:%Y%m%d}"
    if not cache.add(key, 1, 2 * 24 * 60 * 60):
        return
    try:
        from blog.tasks import notify_verification_email_limit_reached

        notify_verification_email_limit_reached.delay(VERIFICATION_EMAILS_PER_DAY)
    except Exception:
        cache.delete(key)  # Not queued, so a later request may try again


def _give_back(claim):
    interval_key, counter_keys = claim
    cache.delete(interval_key)
    for key in counter_keys:
        try:
            cache.decr(key)
        except ValueError:
            pass


def _queue_verification_email(subscriber, claim, renew=False):
    try:
        if renew:
            subscriber.renew_verification_link()
        subscriber.queue_verification_email()
    except Exception:
        _give_back(claim)  # Not queued, so the next request may try again
        raise


def queue_verification_email(subscriber, renew=False):
    """Queue the verification email, unless the address or the store has had enough for now.

    ``renew``: give the subscriber a new link first, only when an email may go out, so the
    link in an email sent a moment ago keeps working when none does.
    """
    claim = _claim_verification_email(subscriber.email)
    if claim:
        _queue_verification_email(subscriber, claim, renew=renew)
