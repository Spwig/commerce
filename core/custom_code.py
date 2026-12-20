"""Custom code that only the store owner may add or change.

Some settings hold JavaScript that runs on storefront pages: a custom widget's
script (on the widget or on one of its placements) and a page's custom script.
That code runs with every visitor's session, the owner's included, so only a
superuser may set it. Every path that writes these settings calls
``keep_stored_value`` for anyone else: their write keeps the stored value as it
is, so they can neither add, change nor remove a script, and an owner's
existing script keeps working.
"""


def can_edit_custom_code(user) -> bool:
    """Only an active superuser (the store owner) may add or change storefront code."""
    return bool(user is not None and getattr(user, "is_active", False) and user.is_superuser)


def keep_stored_value(new_config, stored_config, key) -> dict:
    """``new_config`` with ``key`` set as in ``stored_config`` (removed if it has none)."""
    result = dict(new_config) if isinstance(new_config, dict) else {}
    stored = stored_config if isinstance(stored_config, dict) else {}
    if key in stored:
        result[key] = stored[key]
    else:
        result.pop(key, None)
    return result


def guard_custom_code(new_config, stored_config, key, user) -> dict:
    """The config to save: as sent for the owner, with the stored ``key`` kept for anyone else."""
    if can_edit_custom_code(user):
        return dict(new_config) if isinstance(new_config, dict) else {}
    return keep_stored_value(new_config, stored_config, key)
