"""
Permission resolution, merge logic, and caching services.
"""

import logging

from django.contrib.auth.models import Permission
from django.core.cache import cache

from staff_roles.categories import PERMISSION_CATEGORIES
from staff_roles.pos_permissions import POS_PERMISSION_FLAGS
from staff_roles.storefront_tokens import is_storefront_token_sign_in

logger = logging.getLogger(__name__)

# Cache timeout for merged POS permissions (5 minutes)
POS_PERM_CACHE_TIMEOUT = 300


def resolve_category_permissions(category_settings):
    """
    Resolve a permission_categories dict to a set of Django Permission objects.

    Args:
        category_settings: Dict like {"catalog": "full", "orders": "view", ...}

    Returns:
        Set of Permission objects
    """
    all_perms = set()

    for category_key, access_level in category_settings.items():
        category = PERMISSION_CATEGORIES.get(category_key)
        if not category:
            continue

        perm_strings = []
        if access_level in ("view", "full"):
            perm_strings.extend(category["permissions"]["view"])
        if access_level == "full":
            perm_strings.extend(category["permissions"]["full"])

        for perm_string in perm_strings:
            try:
                app_label, codename = perm_string.split(".")
                perm = Permission.objects.get(
                    content_type__app_label=app_label,
                    codename=codename,
                )
                all_perms.add(perm)
            except Permission.DoesNotExist:
                logger.debug(f"Permission not found: {perm_string}")
            except ValueError:
                logger.warning(f"Invalid permission format: {perm_string}")

    return all_perms


def get_user_roles(user):
    """
    Get all StaffRole objects for a user.

    Args:
        user: Django User instance

    Returns:
        QuerySet of StaffRole objects
    """
    from staff_roles.models import StaffRole

    # Memoize the resolved queryset on the user instance so repeated calls
    # within a single request (e.g. the admin sidebar invokes the has_category
    # tag once per category) reuse the same evaluated queryset instead of
    # issuing an identical role query each time.
    cached_roles = getattr(user, "_staff_roles_cache", None)
    if cached_roles is not None:
        return cached_roles

    cache_key = f"user_roles_{user.pk}"
    role_ids = cache.get(cache_key)

    if role_ids is None:
        roles = StaffRole.objects.filter(group__in=user.groups.all()).select_related("group")
        role_ids = list(roles.values_list("id", flat=True))
        cache.set(cache_key, role_ids, timeout=POS_PERM_CACHE_TIMEOUT)
    else:
        roles = StaffRole.objects.filter(id__in=role_ids).select_related("group")

    user._staff_roles_cache = roles
    return roles


def get_roles_for_users(users):
    """
    Bulk-resolve StaffRole objects for many users in a fixed number of queries.

    Maps each user's assigned groups to their StaffRoles so a paginated list can
    be serialized without a per-user role query (avoids N+1). Callers should
    prefetch ``groups`` on the user queryset so reading each user's groups does
    not itself issue a query.

    Args:
        users: Iterable of Django User instances.

    Returns:
        Dict mapping user pk to a list of that user's StaffRole objects.
    """
    from staff_roles.models import StaffRole

    users = list(users)
    if not users:
        return {}

    user_group_ids = {}
    all_group_ids = set()
    for user in users:
        gids = [group.id for group in user.groups.all()]
        user_group_ids[user.pk] = gids
        all_group_ids.update(gids)

    roles_by_group = {}
    if all_group_ids:
        for role in StaffRole.objects.filter(group_id__in=all_group_ids).select_related("group"):
            roles_by_group.setdefault(role.group_id, []).append(role)

    # Preserve StaffRole.Meta.ordering ("sort_order", "display_name") so each
    # user's role list matches the order the per-user get_user_roles() queryset
    # would produce, rather than following the user's group order.
    return {
        pk: sorted(
            (role for gid in gids for role in roles_by_group.get(gid, [])),
            key=lambda role: (role.sort_order, role.display_name),
        )
        for pk, gids in user_group_ids.items()
    }


def invalidate_user_cache(user):
    """Clear cached permissions for a user."""
    cache.delete(f"user_roles_{user.pk}")
    cache.delete(f"pos_perms_{user.pk}")
    cache.delete(f"admin_access_{user.pk}")
    cache.delete(f"read_only_{user.pk}")
    # Also drop the per-instance memoized queryset so subsequent role
    # lookups on this same user object re-read from the (now cleared)
    # cache/DB instead of returning stale roles.
    try:
        del user._staff_roles_cache
    except AttributeError:
        pass


def get_pos_permission(user, permission_key):
    """
    Check if a user has a specific POS permission via any of their roles.

    Uses OR logic: if any role grants the permission, it's granted.
    For integer values (like max discount %), takes the maximum.

    Args:
        user: Django User instance
        permission_key: String key from POS_PERMISSION_FLAGS

    Returns:
        bool or int depending on permission type
    """
    if user.is_superuser:
        flag_def = POS_PERMISSION_FLAGS.get(permission_key, {})
        if flag_def.get("type") == "integer":
            return flag_def.get("max", 100)
        return True

    perms = _get_merged_pos_permissions(user)
    flag_def = POS_PERMISSION_FLAGS.get(permission_key, {})
    default = flag_def.get("default", False)
    return perms.get(permission_key, default)


def _get_merged_pos_permissions(user):
    """
    Get merged POS permissions across all of a user's roles.

    Cached for POS_PERM_CACHE_TIMEOUT seconds.
    """
    cache_key = f"pos_perms_{user.pk}"
    perms = cache.get(cache_key)

    if perms is not None:
        return perms

    perms = {}
    for role in get_user_roles(user):
        for key, value in role.pos_permissions.items():
            flag_def = POS_PERMISSION_FLAGS.get(key, {})
            if flag_def.get("type") == "integer":
                # Take the maximum value across roles
                current = perms.get(key, 0)
                perms[key] = max(current, value) if isinstance(value, (int, float)) else current
            else:
                # OR logic: any role granting = granted
                perms[key] = perms.get(key, False) or bool(value)

    cache.set(cache_key, perms, timeout=POS_PERM_CACHE_TIMEOUT)
    return perms


def get_user_pos_permissions_summary(user):
    """
    Get a complete POS permissions summary for a user.

    Used in POS login response to send permissions to the frontend.

    Returns:
        Dict of permission flags and their values
    """
    if user.is_superuser:
        summary = {}
        for key, flag_def in POS_PERMISSION_FLAGS.items():
            if flag_def.get("type") == "integer":
                summary[key] = flag_def.get("max", 100)
            else:
                summary[key] = True
        return summary

    summary = {}
    for key, flag_def in POS_PERMISSION_FLAGS.items():
        if flag_def.get("type") == "integer":
            summary[key] = flag_def.get("default", 0)
        else:
            summary[key] = flag_def.get("default", False)
    summary.update(_get_merged_pos_permissions(user))
    return summary


def can_access_admin(user):
    """
    Check if a user can access the admin panel.

    Deny-by-default: superusers always can; every other staff user must have
    at least one role that grants ``can_access_admin``. A staff user with no
    role (or only roles without admin access) is denied — single-owner stores
    are unaffected because the owner is a superuser.
    """
    if user.is_superuser:
        return True

    cache_key = f"admin_access_{user.pk}"
    result = cache.get(cache_key)

    if result is not None:
        return result

    roles = get_user_roles(user)
    result = any(role.can_access_admin for role in roles)

    cache.set(cache_key, result, timeout=POS_PERM_CACHE_TIMEOUT)
    return result


def can_access_pos(user):
    """
    Check if a user can access the POS system.

    Superusers always can. For other staff, checks if any of their
    roles have can_access_pos=True.
    """
    if user.is_superuser:
        return True

    roles = get_user_roles(user)
    return any(role.can_access_pos for role in roles)


def can_act_on_model(user, opts):
    """
    Check if a user may run an admin action that changes ``opts``' model.

    Normally that is the model's "change" permission. Some models are in a
    category only to be viewed (webhook deliveries, abandoned carts, referral
    rewards), so no role can hold "change" on them even though the category is
    where their actions belong. For those, "full" access to the category is it.
    """
    if user.has_perm(f"{opts.app_label}.change_{opts.model_name}"):
        return True

    change = f"{opts.app_label}.change_{opts.model_name}"
    view = f"{opts.app_label}.view_{opts.model_name}"
    viewable_in = []
    for key, category in PERMISSION_CATEGORIES.items():
        granted = [*category["permissions"]["view"], *category["permissions"]["full"]]
        if change in granted:
            return False
        if view in granted:
            viewable_in.append(key)
    return any(has_category_access(user, key, "full") for key in viewable_in)


def is_effectively_read_only(user):
    """
    Determine if a user is effectively read-only across the admin.

    Deny-by-default: a user is read-only unless they are a superuser or have a
    role granting 'full' on some permission category. A staff user with no role
    assigned is read-only (they have been granted no write access).
    """
    if user.is_superuser:
        return False

    cache_key = f"read_only_{user.pk}"
    result = cache.get(cache_key)
    if result is not None:
        return result

    roles = get_user_roles(user)

    # No roles assigned = read-only (deny-by-default; no write access granted)
    if not roles.exists():
        cache.set(cache_key, True, timeout=POS_PERM_CACHE_TIMEOUT)
        return True

    # Check if ANY role grants "full" on ANY category
    for role in roles:
        for level in role.permission_categories.values():
            if level == "full":
                cache.set(cache_key, False, timeout=POS_PERM_CACHE_TIMEOUT)
                return False

    cache.set(cache_key, True, timeout=POS_PERM_CACHE_TIMEOUT)
    return True


def has_category_access(user, category_key, level="view"):
    """
    Check if a user has at least the specified access level for a permission category.

    Used by template tags to control sidebar visibility.

    Args:
        user: Django User instance
        category_key: Key from PERMISSION_CATEGORIES
        level: 'view' or 'full'

    Returns:
        bool
    """
    # A storefront API token never acts as staff, the owner's included.
    if is_storefront_token_sign_in(user):
        return False

    if user.is_superuser:
        return True

    for role in get_user_roles(user):
        role_level = role.permission_categories.get(category_key, "none")
        if level == "view" and role_level in ("view", "full"):
            return True
        if level == "full" and role_level == "full":
            return True

    return False
