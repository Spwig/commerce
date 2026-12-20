"""
Component signing and verification system.

Uses RSA-2048 + SHA256 to sign component packages, ensuring:
- Package integrity (checksum verification)
- Authenticity (signed by trusted authority)
- Tamper detection (signature verification fails if modified)

The signing process:
1. Calculate SHA256 checksum of the component package file
2. Sign the checksum with RSA private key
3. Store signature and checksum in ComponentStore model
4. Verification checks both signature validity and checksum match

Key Management:
- Keys live in settings.COMPONENT_SIGNING_DIR (private_key.pem, public_key.pem):
  a private folder on a persistent volume, never inside MEDIA_ROOT, which the web
  server serves. Keys found at the old location, MEDIA_ROOT/component_signing,
  are moved there on first use.
- Only signing creates a key pair (and only if there is none). Verifying never
  does: it needs the public key only.
- IMPORTANT: Keep private key secure and backed up
"""

import fcntl
import hashlib
import logging
import os
import re
from contextlib import contextmanager
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.files.base import File
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .models import ComponentStore

logger = logging.getLogger(__name__)

PRIVATE_KEY_NAME = "private_key.pem"
PUBLIC_KEY_NAME = "public_key.pem"
# Where keys used to be kept: inside the publicly served media folder.
LEGACY_KEYS_FOLDER = "component_signing"
# Left in the private folder when a private key is taken out of the media folder:
# that key may have been downloaded, so it is replaced (rotate_exposed_key).
EXPOSED_MARKER = ".moved-from-media"


def legacy_keys_dir() -> Path:
    return Path(settings.MEDIA_ROOT) / LEGACY_KEYS_FOLDER


def _app_owner():
    """The (uid, gid) of the app's own folder: who key files must belong to."""
    info = os.stat(settings.BASE_DIR)
    return info.st_uid, info.st_gid


def _private_dir(path: Path) -> Path:
    """Create the keys folder (0700, owned like the app) if needed.

    In the container docker-entrypoint.sh creates it, because the volume it is on
    belongs to root and the app runs as another user.
    """
    path.mkdir(parents=True, exist_ok=True)
    if os.geteuid() == 0:
        os.chown(path, *_app_owner())
    if os.stat(path).st_uid == os.geteuid():
        os.chmod(path, 0o700)
    return path


def write_key_file(path: Path, data: bytes, mode: int) -> None:
    """Write a key file atomically, with ``mode`` and the app's owner.

    The data goes to a new file in the same folder, opened with ``mode`` from the
    start, and is renamed over ``path``, so a reader sees the old file or the
    whole new one, never a partly written or briefly wider-open key.
    """
    _private_dir(path.parent)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(temporary, mode)
        if os.geteuid() == 0:
            os.chown(temporary, *_app_owner())
        os.replace(temporary, path)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise


def _inside(path: Path, folder: Path) -> bool:
    return path == folder or folder in path.parents


def move_legacy_keys(keys_dir: Path | None = None) -> list[str]:
    """Move a key pair out of MEDIA_ROOT/component_signing into the private folder.

    A key already in the private folder is never overwritten: the media copy is
    removed only if it is identical, and only if it is a different file. Nothing
    changes if the private folder is (through links or not) inside MEDIA_ROOT or
    the old folder itself. Returns what was done, one line per file.
    """
    keys_dir = Path(keys_dir or settings.COMPONENT_SIGNING_DIR)
    legacy = legacy_keys_dir()
    done = []
    if not legacy.is_dir():
        return done

    real_keys_dir = Path(os.path.realpath(keys_dir))
    real_legacy = Path(os.path.realpath(legacy))
    real_media = Path(os.path.realpath(settings.MEDIA_ROOT))
    if _inside(real_keys_dir, real_media) or _inside(real_keys_dir, real_legacy):
        logger.error(
            "Component signing keys were not moved: COMPONENT_SIGNING_DIR (%s) is inside "
            "MEDIA_ROOT, which the web server serves. Point it at a private folder.",
            keys_dir,
        )
        return [f"refused: {keys_dir} is inside MEDIA_ROOT; nothing was moved"]

    for name, mode in ((PRIVATE_KEY_NAME, 0o600), (PUBLIC_KEY_NAME, 0o644)):
        source = legacy / name
        if not source.is_file():
            continue
        destination = keys_dir / name
        if os.path.realpath(source) == os.path.realpath(destination):
            done.append(f"left {source} (it is the same file as {destination})")
            continue
        data = source.read_bytes()
        if destination.exists():
            if destination.read_bytes() != data:
                logger.warning(
                    "A different %s is in %s and in the served media folder %s; "
                    "the media copy was left in place. Remove it by hand.",
                    name,
                    keys_dir,
                    legacy,
                )
                done.append(f"left {source} (differs from {destination})")
                continue
        else:
            write_key_file(destination, data, mode)
        if name == PRIVATE_KEY_NAME:
            write_key_file(keys_dir / EXPOSED_MARKER, b"", 0o600)
        source.unlink(missing_ok=True)
        done.append(f"moved {source} -> {destination}")
        logger.warning(
            "Moved component signing key %s out of the media folder to %s", name, keys_dir
        )
    try:
        legacy.rmdir()
    except OSError:
        pass
    return done


class ComponentSigner:
    """
    Signs and verifies component packages using RSA-2048 + SHA256.

    Usage:
        # Sign a component (creates the key pair if there is none)
        signer = ComponentSigner(create_keys=True)
        success = signer.sign_component(component)

        # Verify a component (needs the public key only; never creates keys)
        is_valid = signer.verify_component(component)
    """

    KEY_SIZE = 2048
    HASH_ALGORITHM = hashes.SHA256()

    def __init__(self, create_keys: bool = False):
        """Load the keys, moving them out of the media folder first if they are there."""
        self.keys_dir = Path(settings.COMPONENT_SIGNING_DIR)
        media_root = Path(settings.MEDIA_ROOT).resolve()
        resolved = self.keys_dir.resolve()
        if resolved == media_root or media_root in resolved.parents:
            raise ImproperlyConfigured(
                "COMPONENT_SIGNING_DIR must not be inside MEDIA_ROOT: the web server serves it."
            )
        self.private_key_path = self.keys_dir / PRIVATE_KEY_NAME
        self.public_key_path = self.keys_dir / PUBLIC_KEY_NAME
        self.private_key = None
        self.public_key = None

        self.key_error = None
        try:
            move_legacy_keys(self.keys_dir)
        except OSError:
            # Keep working with whatever is in place; the error says what to fix.
            logger.exception("Could not move the component signing keys out of the media folder")
        if create_keys:
            self.ensure_keys()
        else:
            try:
                self._load_keys()
            except OSError as exc:
                logger.exception("Could not read the component signing keys in %s", self.keys_dir)
                self.key_error = str(exc)

    def ensure_keys(self):
        """Create the key pair if there is no private key. Only signing calls this."""
        try:
            if not self.private_key_path.exists():
                self.generate_keypair()
            self._load_keys()
        except OSError as exc:
            logger.exception(
                "Could not create or read the component signing keys in %s", self.keys_dir
            )
            self.key_error = str(exc)

    def _load_keys(self):
        if self.private_key_path.exists():
            self.private_key = self._load_private_key()
            if not self.public_key_path.exists():
                # Recreate the public half; signatures stay valid.
                write_key_file(self.public_key_path, self._public_pem(self.private_key), 0o644)
        if self.public_key_path.exists():
            self.public_key = self._load_public_key()

    @staticmethod
    def _public_pem(private_key) -> bytes:
        return private_key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )

    def sign_component(self, component: ComponentStore) -> tuple[bool, str]:
        """
        Sign a component package.

        Args:
            component: ComponentStore instance to sign

        Returns:
            Tuple of (success: bool, message: str)

        Process:
            1. Calculate SHA256 checksum of package_file
            2. Sign checksum with private key
            3. Update component.signature and component.checksum_sha256
            4. Update component.signed_at and component.signed_by
            5. Save component
        """
        if not component.package_file:
            return False, str(_("Component has no package file"))

        if self.private_key is None:
            if self.key_error:
                return False, str(
                    _("The signing key folder %(folder)s can't be used: %(error)s")
                    % {"folder": self.keys_dir, "error": self.key_error}
                )
            return False, str(_("There is no signing key. Signing a component creates one."))

        try:
            # Calculate checksum
            checksum = self._calculate_checksum(component.package_file)

            # Sign the checksum
            signature = self._sign_data(checksum.encode("utf-8"))

            # Update component
            component.checksum_sha256 = checksum
            component.signature = signature.hex()
            component.signed_at = timezone.now()
            component.signed_by = "Spwig"  # System signing authority

            # Don't save here - let caller save to allow additional updates

            return True, str(_("Component signed successfully"))

        except Exception as e:
            return False, str(_("Signing failed: %(error)s") % {"error": str(e)})

    def verify_component(self, component: ComponentStore) -> tuple[bool, str]:
        """
        Verify component signature and integrity.

        Args:
            component: ComponentStore instance to verify

        Returns:
            Tuple of (is_valid: bool, message: str)

        Checks:
            1. Component has signature and checksum
            2. Package file exists
            3. Calculated checksum matches stored checksum
            4. Signature is valid for checksum
        """
        # Check prerequisites
        if not component.signature:
            return False, str(_("Component has no signature"))

        if not component.checksum_sha256:
            return False, str(_("Component has no checksum"))

        if not component.package_file:
            return False, str(_("Component has no package file"))

        if self.public_key is None:
            if self.key_error:
                return False, str(
                    _("The signing key folder %(folder)s can't be used: %(error)s")
                    % {"folder": self.keys_dir, "error": self.key_error}
                )
            return False, str(_("There is no public key to check signatures with."))

        try:
            # Calculate current checksum
            current_checksum = self._calculate_checksum(component.package_file)

            # Check if checksum matches stored value
            if current_checksum != component.checksum_sha256:
                return False, str(_("Checksum mismatch - package has been modified"))

            # Verify signature
            signature_bytes = bytes.fromhex(component.signature)
            is_valid = self._verify_signature(
                data=current_checksum.encode("utf-8"), signature=signature_bytes
            )

            if is_valid:
                return True, str(_("Signature valid - component is authentic and unmodified"))
            else:
                return False, str(_("Invalid signature - component may be tampered"))

        except Exception as e:
            return False, str(_("Verification failed: %(error)s") % {"error": str(e)})

    def _calculate_checksum(self, file_field: File) -> str:
        """
        Calculate SHA256 checksum of a file.

        Args:
            file_field: Django FileField instance

        Returns:
            Hex string of SHA256 checksum
        """
        sha256_hash = hashlib.sha256()

        # Read file in chunks to handle large files
        file_field.seek(0)
        for chunk in file_field.chunks(chunk_size=8192):
            sha256_hash.update(chunk)
        file_field.seek(0)  # Reset file pointer

        return sha256_hash.hexdigest()

    def _sign_data(self, data: bytes) -> bytes:
        """
        Sign data with private key.

        Args:
            data: Bytes to sign

        Returns:
            Signature bytes
        """
        signature = self.private_key.sign(
            data,
            padding.PSS(mgf=padding.MGF1(self.HASH_ALGORITHM), salt_length=padding.PSS.MAX_LENGTH),
            self.HASH_ALGORITHM,
        )
        return signature

    def _verify_signature(self, data: bytes, signature: bytes) -> bool:
        """
        Verify signature with public key.

        Args:
            data: Original data that was signed
            signature: Signature bytes to verify

        Returns:
            True if signature is valid, False otherwise
        """
        try:
            self.public_key.verify(
                signature,
                data,
                padding.PSS(
                    mgf=padding.MGF1(self.HASH_ALGORITHM), salt_length=padding.PSS.MAX_LENGTH
                ),
                self.HASH_ALGORITHM,
            )
            return True
        except Exception:
            return False

    def _load_private_key(self):
        """Load private key from file."""
        with open(self.private_key_path, "rb") as key_file:
            private_key = serialization.load_pem_private_key(
                key_file.read(), password=None, backend=default_backend()
            )
        return private_key

    def _load_public_key(self):
        """Load public key from file."""
        with open(self.public_key_path, "rb") as key_file:
            public_key = serialization.load_pem_public_key(
                key_file.read(), backend=default_backend()
            )
        return public_key

    def generate_keypair(self) -> tuple[str, str]:
        """
        Generate new RSA keypair for signing.

        Returns:
            Tuple of (private_key_path, public_key_path)

        IMPORTANT: This should only be called once during initial setup.
        If you regenerate keys, all previously signed components will fail verification.
        """
        private_key = rsa.generate_private_key(
            public_exponent=65537, key_size=self.KEY_SIZE, backend=default_backend()
        )

        # Serialize private key (no password for simplicity - secure via file permissions
        # in a private folder the web server doesn't serve)
        private_pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )

        write_key_file(self.private_key_path, private_pem, 0o600)  # owner only
        write_key_file(self.public_key_path, self._public_pem(private_key), 0o644)
        self.private_key = private_key
        self.public_key = private_key.public_key()

        return str(self.private_key_path), str(self.public_key_path)


ROTATION_LOCK = ".rotation.lock"


@contextmanager
def _rotation_lock(keys_dir: Path):
    """One rotation at a time: several containers, or upgrade.sh's second run, may start one."""
    _private_dir(keys_dir)
    fd = os.open(keys_dir / ROTATION_LOCK, os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        if os.geteuid() == 0:
            os.fchown(fd, *_app_owner())  # so that the app can take it later
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)  # releases the lock


_EXPOSED_NAME = re.compile(r"^(?:private|public)_key\.pem\.exposed-(\d{14})$")


def _marker_state(marker: Path) -> tuple[str, str | None]:
    """How far a rotation got: ("", None) not started, ("retiring", time) or ("retired", time).

    The time names the retired files, ``*.exposed-<time>``.
    """
    words = marker.read_text(errors="replace").split()
    if len(words) == 2 and words[0] in ("retiring", "retired") and words[1].isdigit():
        return words[0], words[1]
    return "", None


def _newest_exposed_stamp(keys_dir: Path) -> str | None:
    """The time of the newest retired key pair in the folder, if any."""
    stamps = [m.group(1) for p in keys_dir.iterdir() if (m := _EXPOSED_NAME.match(p.name))]
    return max(stamps, default=None)


def _exposed_public_key(keys_dir: Path, stamp: str):
    """The retired key's public half (from either retired file), or None if unreadable."""
    try:
        public = keys_dir / f"{PUBLIC_KEY_NAME}.exposed-{stamp}"
        if public.is_file():
            return serialization.load_pem_public_key(public.read_bytes(), backend=default_backend())
        private = keys_dir / f"{PRIVATE_KEY_NAME}.exposed-{stamp}"
        if private.is_file():
            key = serialization.load_pem_private_key(
                private.read_bytes(), password=None, backend=default_backend()
            )
            return key.public_key()
    except (OSError, ValueError, TypeError):
        logger.exception("Could not read the retired component signing key")
    return None


def _signed_by(public_key, component: ComponentStore, checksum: str) -> bool:
    """Whether the component's stored checksum and signature are this key's, for these bytes."""
    if public_key is None or checksum != component.checksum_sha256:
        return False
    try:
        public_key.verify(
            bytes.fromhex(component.signature),
            checksum.encode("utf-8"),
            padding.PSS(
                mgf=padding.MGF1(ComponentSigner.HASH_ALGORITHM),
                salt_length=padding.PSS.MAX_LENGTH,
            ),
            ComponentSigner.HASH_ALGORITHM,
        )
        return True
    except (InvalidSignature, ValueError):
        return False


def rotate_exposed_key() -> list[str]:
    """Replace a private key that was found in the media folder, and re-sign with the new one.

    The web server may have served the old key, so it can't be trusted. It is kept
    in the private folder as ``*.exposed-<time>``. If any approved component was
    signed, a new key pair is made and those components are signed again;
    otherwise the next signing makes one. Returns what was done, one line each.

    A package is signed again only if its bytes still match the checksum and the
    old signature: one that doesn't is left unsigned by the new key, and logged.
    The marker records the retirement time before any key moves, and stays until
    every component that verified with the old key is signed with the new one (or
    can't be checked, because the old key can't be read), so the next run (at the
    next start) finishes the work without replacing the new key.
    """
    keys_dir = Path(settings.COMPONENT_SIGNING_DIR)
    marker = keys_dir / EXPOSED_MARKER
    if not marker.exists():
        return []
    with _rotation_lock(keys_dir):
        if not marker.exists():  # another process did it while this one waited
            return []
        done = _rotate(keys_dir, marker)
    for line in done:
        logger.warning("Component signing key rotation: %s", line)
    return done


def _rotate(keys_dir: Path, marker: Path) -> list[str]:
    global _signer_instance

    done = []
    state, stamp = _marker_state(marker)
    if state != "retired":
        if stamp is None:
            current = [keys_dir / n for n in (PRIVATE_KEY_NAME, PUBLIC_KEY_NAME)]
            if not any(path.exists() for path in current):
                # A run retired the keys but stopped before it could say so.
                stamp = _newest_exposed_stamp(keys_dir)
            stamp = stamp or timezone.now().strftime("%Y%m%d%H%M%S")
        # The time is recorded before any key moves, so a run stopped half way is
        # finished under the same name by the next one.
        write_key_file(marker, f"retiring {stamp}\n".encode(), 0o600)
        for name in (PRIVATE_KEY_NAME, PUBLIC_KEY_NAME):
            path = keys_dir / name
            retired = keys_dir / f"{name}.exposed-{stamp}"
            if path.exists() and not retired.exists():
                os.replace(path, retired)
                os.chmod(retired, 0o600)
                done.append(f"retired {path} (it was in the media folder) -> {retired}")
        write_key_file(marker, f"retired {stamp}\n".encode(), 0o600)

    signed = ComponentStore.objects.filter(review_status="approved").exclude(signature="")
    if not signed.exists():
        _signer_instance = None
        done.append("no signed components: a new key is made when one is next signed")
        marker.unlink(missing_ok=True)
        return done

    old_key = _exposed_public_key(keys_dir, stamp)
    signer = ComponentSigner(create_keys=True)
    _signer_instance = signer
    resigned = failed = unchecked = 0
    for component in signed.iterator():
        try:
            if signer.verify_component(component)[0]:
                continue  # re-signed by an earlier run that didn't finish
            if old_key is None:
                unchecked += 1  # it may well be genuine: never give up on it
                continue
            checksum = signer._calculate_checksum(component.package_file)
            if not _signed_by(old_key, component, checksum):
                logger.error(
                    "Component %s (%s) was not signed again: its package doesn't match its "
                    "checksum and signature from before the key was replaced. Check it and "
                    "sign it again by hand.",
                    component.pk,
                    component.component_type,
                )
                done.append(
                    f"left {component.component_type} unsigned: its package doesn't match "
                    "the old signature"
                )
                continue
            ok, message = signer.sign_component(component)
        except Exception as exc:  # one component must not stop the others
            ok, message = False, str(exc)
        if ok:
            component.save(update_fields=["signature", "checksum_sha256", "signed_at", "signed_by"])
            resigned += 1
        else:
            logger.error("Component %s could not be signed again: %s", component.pk, message)
            failed += 1
    done.append(f"made a new signing key and re-signed {resigned} approved components")
    if unchecked:
        logger.error(
            "The retired signing key (%s) can't be read, so %s approved components could "
            "not be checked against it and were not signed again.",
            stamp,
            unchecked,
        )
        done.append(
            f"{unchecked} approved components could not be checked against the old key "
            "(it can't be read); the next start tries again"
        )
    if failed:
        done.append(
            f"{failed} approved components could not be re-signed (see the log); "
            "the next start tries again"
        )
    if not failed and not unchecked:
        marker.unlink(missing_ok=True)
    return done


# Singleton instance for easy access
_signer_instance = None


def get_component_signer(create_keys: bool = False) -> ComponentSigner:
    """
    Get singleton ComponentSigner instance.

    Args:
        create_keys: Create the key pair if there is none. Only signing passes
            True; verification must never create a private key.

    Returns:
        ComponentSigner instance
    """
    global _signer_instance
    if _signer_instance is None or _signer_instance.keys_dir != Path(
        settings.COMPONENT_SIGNING_DIR
    ):
        _signer_instance = ComponentSigner(create_keys=create_keys)
    elif create_keys:
        _signer_instance.ensure_keys()
    return _signer_instance
