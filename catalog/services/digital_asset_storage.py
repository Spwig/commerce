"""Keep paid digital files out of the public media folder."""

import hashlib
import logging
from uuid import uuid4

from django.core.files import File
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage

from catalog.models import DigitalAsset

logger = logging.getLogger(__name__)


def _sha256(storage, name):
    digest = hashlib.sha256()
    with storage.open(name, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _owns_public_copy(asset, public_hash):
    """Whether the public file, rather than a private one of the same name, is ``asset``'s.

    The two storages choose names independently, so two assets can share a name.
    """
    if asset.file_hash:
        return asset.file_hash == public_hash
    public_size = default_storage.size(asset.file.name)
    return asset.file_size == public_size != asset.file.storage.size(asset.file.name)


def _is_public_storage_separate(private):
    """Whether public and private storage are really two places.

    A store can point both at one bucket, under different addresses. The "public
    copy" would then be the only copy, so settings aren't compared: a marker is
    written to private storage and looked for in public storage.
    """
    marker = private.save(f"digital-assets/storage-check-{uuid4().hex}", ContentFile(b"check"))
    try:
        return not default_storage.exists(marker)
    finally:
        private.delete(marker)


def move_public_digital_assets():
    """Move digital product files from public media to private storage.

    Before 1.9.1 the first file each server process saved went to the public media
    folder, where anyone with the address could download it and the buyer's signed
    link could not find it. A public copy is deleted only once the private one has
    the same content, and never when both storages are the same place. Safe to run
    repeatedly.

    Returns the number of public copies removed.
    """
    private = DigitalAsset.file.field.storage
    removed = 0
    is_separate = None

    for asset in DigitalAsset.objects.exclude(file="").iterator():
        name = asset.file.name
        try:
            if not default_storage.exists(name):
                continue

            if is_separate is None:
                is_separate = _is_public_storage_separate(private)
            if not is_separate:
                logger.error(
                    "Digital products and public media share one storage location, so "
                    "files can't be moved. Give digital products a private bucket of "
                    "their own (MINIO_DIGITAL_ASSETS_BUCKET)."
                )
                return 0

            public_hash = _sha256(default_storage, name)
            is_copied = False
            if private.exists(name):
                is_copied = _sha256(private, name) == public_hash
                if not is_copied and not _owns_public_copy(asset, public_hash):
                    continue

            if not is_copied:
                with default_storage.open(name, "rb") as stream:
                    stored_as = private.save(name, File(stream))
                if _sha256(private, stored_as) != public_hash:
                    raise OSError(f"private copy {stored_as} does not match")
                # Every asset that shares this file, such as a duplicated product's.
                DigitalAsset.objects.filter(
                    file=name, file_size=asset.file_size, file_hash=asset.file_hash
                ).update(file=stored_as)

            default_storage.delete(name)
            removed += 1
            logger.warning(
                "Moved digital asset %s out of public media (%s). Its old address was public.",
                asset.pk,
                name,
            )
        except Exception:
            # One unreadable file, or storage being down, must not leave the rest public.
            logger.exception("Could not move digital asset %s out of public media", asset.pk)

    return removed
