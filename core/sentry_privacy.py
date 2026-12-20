"""Keep keys and decrypted passwords out of the error reports sent to Sentry.

Sentry attaches each stack frame's local variables to an error. In the code that encrypts,
decrypts and rotates keys, those locals are the keys and the passwords themselves, under
names Sentry's own scrubber doesn't know (``new_key``, ``old_keys``, ``plain``, ``stored``).
Scrubbing by variable name would miss the next rename, so this drops every local variable
of the frames that run in those modules. Frames anywhere else keep theirs, so reports from
the rest of the store are as useful as before.
"""

# Modules that hold keys or decrypted secrets in their local variables.
PRIVATE_MODULES = frozenset(
    {
        "core.secret_key",
        "core.services.secret_key_rotation",
        "core.services.plaintext_secrets",
        "core.management.commands.rotate_secret_key",
        "core.management.commands.encrypt_plaintext_secrets",
        "enterprise_sso.models",
        "migration.sync.credential_handler",
        "agentic.identity.keys",
        "form_builder.fields",
    }
)
# Every app's encryption helpers (payment_providers.utils.encryption, ...).
PRIVATE_MODULE_SUFFIXES = (".utils.encryption",)
# Libraries that hold keys and plain text while they encrypt.
PRIVATE_MODULE_PREFIXES = ("cryptography.",)


def is_private_module(module) -> bool:
    """Whether the local variables of a frame in ``module`` may hold keys or secrets."""
    if not module:
        return False
    return (
        module in PRIVATE_MODULES
        or module.endswith(PRIVATE_MODULE_SUFFIXES)
        or module.startswith(PRIVATE_MODULE_PREFIXES)
    )


def drop_private_frame_variables(event, hint):
    """Sentry ``before_send``: remove the local variables of frames in private modules."""
    for container in ("exception", "threads"):
        for value in (event.get(container) or {}).get("values") or ():
            for frame in (value.get("stacktrace") or {}).get("frames") or ():
                if is_private_module(frame.get("module")):
                    frame.pop("vars", None)
    return event
