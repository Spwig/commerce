"""Publishing a page: the one path every Publish control goes through."""

from django.db import transaction


def page_has_unpublished_changes(page):
    """Whether publishing the page would change what visitors see.

    A published page's elements and settings are live as soon as they are saved,
    so only a page that is not published yet has changes waiting to go live.
    """
    return page.status != "published"


def refresh_page_draft(page, user=None, description=""):
    """Bring the page's working draft up to date with the page, creating one if needed."""
    draft = page.get_draft_version()
    if draft:
        draft.create_snapshot()
        return draft
    return page.create_draft_version(user=user, description=description)


def publish_page_changes(page, user=None, notes=""):
    """Publish the page as it is now, recording a version, published_at and publish history."""
    with transaction.atomic():
        refresh_page_draft(page, user=user, description="Auto-created for publish")
        return page.publish_current_draft(user=user, notes=notes)
