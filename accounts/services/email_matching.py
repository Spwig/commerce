"""Finding accounts by email address, in any letter case."""


def same_email(first, second) -> bool:
    """Tell whether two addresses are the same, ignoring letter case and surrounding spaces."""
    return (first or "").strip().lower() == (second or "").strip().lower()


def accounts_with_email(queryset, email):
    """
    List the accounts in ``queryset`` whose address is ``email`` in any letter case.

    The database's case-insensitive match (UPPER) also pairs characters that only
    become alike once upper-cased: "ı" with "i" and "ſ" with "s". So every row it
    finds is checked again here, and the list keeps the queryset's order.
    """
    email = (email or "").strip()
    if not email:
        return []
    return [user for user in queryset.filter(email__iexact=email) if same_email(user.email, email)]
