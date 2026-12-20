"""
File Handler

Handles FileField/ImageField export (base64 encoding) and import for settings sync.
For small files like logos, favicons, and preview images.
For large media files, use media_transfer.py instead.
"""

import base64
import logging
import mimetypes
import os

from django.core.files.base import ContentFile
from django.core.validators import FileExtensionValidator
from django.db import models

logger = logging.getLogger(__name__)

# Maximum file size for inline base64 transfer (10MB)
MAX_INLINE_FILE_SIZE = 10 * 1024 * 1024


def export_file_field(instance, field_name):
    """
    Export a FileField/ImageField value as base64-encoded data.

    Args:
        instance: Model instance
        field_name: Name of the FileField/ImageField

    Returns:
        dict: {
            'filename': str,
            'content_type': str,
            'data': str (base64),
            'size': int,
        } or None if field is empty
    """
    field_file = getattr(instance, field_name, None)
    if not field_file or not field_file.name:
        return None

    try:
        # Check file size
        try:
            file_size = field_file.size
        except Exception:
            file_size = 0

        if file_size > MAX_INLINE_FILE_SIZE:
            logger.warning(
                f"File too large for inline transfer: {field_file.name} "
                f"({file_size} bytes > {MAX_INLINE_FILE_SIZE})"
            )
            return None

        # Read and encode
        field_file.open("rb")
        try:
            content = field_file.read()
        finally:
            field_file.close()

        content_type = mimetypes.guess_type(field_file.name)[0] or "application/octet-stream"

        return {
            "filename": field_file.name,
            "content_type": content_type,
            "data": base64.b64encode(content).decode("ascii"),
            "size": len(content),
        }

    except Exception as e:
        logger.error(f"Failed to export file {field_name} from {instance}: {e}")
        return None


# What a file from another store may be, by field (checked by content). Files in
# MEDIA_ROOT are served from this store's own domain.
_IMAGE_TYPES = frozenset({"image/jpeg", "image/png", "image/gif", "image/webp"})
_FAVICON_TYPES = _IMAGE_TYPES | {"image/x-icon"}


def _allowed_types(instance, field):
    """The MIME types ``field`` takes, or None for whatever the media library takes."""
    if instance._meta.label == "shipping.CarrierPreset" and field.name == "logo":
        from shipping.models import CARRIER_LOGO_TYPES

        return frozenset(CARRIER_LOGO_TYPES)
    if isinstance(field, models.ImageField):
        return _FAVICON_TYPES if field.name == "favicon" else _IMAGE_TYPES
    return None


def _zip_only(field):
    return any(
        isinstance(validator, FileExtensionValidator)
        and list(validator.allowed_extensions or ()) == ["zip"]
        for validator in field.validators
    )


def checked_file(instance, field_name, content, filename):
    """Check a file from another store against what its field takes.

    Returns ``(name to store it under, bytes to store, MIME type or None)``. The type
    comes from the content, not the name the sender gave: an image field takes JPEG,
    PNG, GIF or WebP (and ICO for a favicon), a carrier logo the carrier logo types,
    a package field a ZIP, and any other field what the media library takes; an SVG
    is stored sanitised. Files kept in private storage (digital products) are never
    served, so they are taken as they are. Raises ``InvalidMedia``.
    """
    from django.core.files.storage import default_storage

    from media_library.upload_validation import InvalidMedia, check_media_content

    field = instance._meta.get_field(field_name)
    filename = os.path.basename(filename or "") or "imported_file"
    if field.storage is not default_storage:
        return filename, content, None
    stem = os.path.splitext(filename)[0] or field_name
    if _zip_only(field):
        if not content.startswith(b"PK\x03\x04"):
            raise InvalidMedia("not a ZIP package")
        return f"{stem}.zip", content, "application/zip"
    name, content, mime_type = check_media_content(content, filename)
    allowed = _allowed_types(instance, field)
    if allowed is not None and mime_type not in allowed:
        raise InvalidMedia(f"{mime_type} isn't a type {field_name} takes")
    return name, content, mime_type


def import_file_field(instance, field_name, file_data):
    """
    Import a base64-encoded file into a FileField/ImageField.

    The content is checked against what the field takes (``checked_file``); a file
    that doesn't fit is not imported.

    Args:
        instance: Model instance
        field_name: Name of the FileField/ImageField
        file_data: dict from export_file_field()

    Returns:
        bool: True if import was successful
    """
    if not file_data or not file_data.get("data"):
        return False

    try:
        content = base64.b64decode(file_data["data"])
        filename, content, mime_type = checked_file(
            instance, field_name, content, file_data.get("filename", "imported_file")
        )

        if instance._meta.label == "media_library.MediaAsset" and field_name == "original_file":
            instance.mime_type = mime_type
            instance.file_size = len(content)

        content_file = ContentFile(content, name=filename)
        field = getattr(instance, field_name)
        field.save(filename, content_file, save=False)

        return True

    except Exception as e:
        logger.error(f"Failed to import file {field_name} to {instance}: {e}")
        return False


def export_model_files(instance, file_fields):
    """
    Export all file fields from a model instance.

    Args:
        instance: Model instance
        file_fields: list of field names that are FileField/ImageField

    Returns:
        dict: field_name -> file_data dict
    """
    files = {}
    for field_name in file_fields:
        file_data = export_file_field(instance, field_name)
        if file_data:
            files[field_name] = file_data
    return files


def import_model_files(instance, files_data, file_fields):
    """
    Import all file fields into a model instance.

    Args:
        instance: Model instance
        files_data: dict of field_name -> file_data from export
        file_fields: list of field names to import

    Returns:
        dict: {imported: int, failed: int}
    """
    imported = 0
    failed = 0

    for field_name in file_fields:
        file_data = files_data.get(field_name)
        if file_data:
            if import_file_field(instance, field_name, file_data):
                imported += 1
            else:
                failed += 1

    return {"imported": imported, "failed": failed}
