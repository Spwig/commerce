"""Who may use the media library API.

The API backs the admin media picker and gallery. It is not a customer API:
``IsAuthenticated`` alone let any registered shopper edit and permanently delete
the store's media.
"""

from rest_framework import permissions

from staff_roles.permissions import staff_has_category
from staff_roles.storefront_tokens import acts_as_staff

# Admin areas whose forms upload through the media picker.
MEDIA_PICKER_CATEGORIES = (
    "media",
    "catalog",
    "orders",  # shipping method images
    "content",
    "design",
    "marketing",
    "email",
    "settings",
    "membership",
    "pos_admin",
)

# What the picker does to an asset while a form is being filled in. Everything
# else that writes (editing, moving, deleting, restoring) needs the media area.
_PICKER_ACTIONS = frozenset(
    {
        "create",
        "track_usage",
        "set_poster",
        "regenerate_thumbnails",
        "regenerate_webp",
        "cancel",  # a user's own processing job
    }
)


class MediaLibraryPermission(permissions.BasePermission):
    """Staff may browse; uploading and managing need "full" access to a category."""

    def has_permission(self, request, view):
        user = request.user
        if request.method in permissions.SAFE_METHODS:
            return acts_as_staff(user)
        if getattr(view, "action", None) in _PICKER_ACTIONS:
            return staff_has_category(user, *MEDIA_PICKER_CATEGORIES, level="full")
        return staff_has_category(user, "media", level="full")
