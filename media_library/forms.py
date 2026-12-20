import os

from django import forms
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import UploadedFile
from django.utils.translation import gettext_lazy as _

from .models import MediaAsset


class CheckedUploadField(forms.FileField):
    """A file upload checked by content, for files served from the store's domain.

    Runs the media library's check (``check_media_upload``): the extension must
    match the content, an SVG is replaced by its sanitised copy, and only the MIME
    types in ``allowed_types`` are taken. The file is stored under the detected
    type's extension.
    """

    def __init__(self, *args, allowed_types, **kwargs):
        self.allowed_types = frozenset(allowed_types)
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        value = super().clean(data, initial)
        if not isinstance(value, UploadedFile):
            return value  # unchanged, or cleared

        from .upload_validation import MEDIA_LIBRARY_TYPES, InvalidMedia, check_media_upload

        try:
            media_type = check_media_upload(value)
        except InvalidMedia as exc:
            raise forms.ValidationError(exc.message) from exc
        if media_type.mime_type not in self.allowed_types:
            labels = sorted(
                {
                    ext.upper()
                    for ext, entry in MEDIA_LIBRARY_TYPES.items()
                    if entry[1] in self.allowed_types
                }
                - {"JPE", "JFIF"}
            )
            raise forms.ValidationError(
                _("This file type isn't accepted here. Allowed: %(types)s.")
                % {"types": ", ".join(labels)}
            )
        stem = os.path.splitext(os.path.basename(value.name))[0] or "upload"
        name = f"{stem}.{media_type.extension}"
        if media_type.content is not None:
            return ContentFile(media_type.content, name=name)
        value.name = name
        return value


class TranslatableCharField(forms.CharField):
    """Custom widget for translatable text fields"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.widget.attrs.update(
            {"data-translatable": "true", "class": "vTextField translatable-field"}
        )


class TranslatableTextField(forms.CharField):
    """Custom widget for translatable textarea fields"""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", forms.Textarea)
        super().__init__(*args, **kwargs)
        self.widget.attrs.update(
            {"data-translatable": "true", "class": "vLargeTextField translatable-field"}
        )


class MediaAssetForm(forms.ModelForm):
    """Form for editing media assets with translation support"""

    title = TranslatableCharField(
        max_length=255, label=_("Title"), help_text=_("The title of the media asset")
    )

    alt_text = TranslatableCharField(
        max_length=255,
        required=False,
        label=_("Alt Text"),
        help_text=_("Alternative text for accessibility"),
    )

    description = TranslatableTextField(
        required=False,
        label=_("Description"),
        help_text=_("Detailed description of the media asset"),
    )

    class Meta:
        model = MediaAsset
        fields = [
            "title",
            "alt_text",
            "description",
            "folder",
            "tags",
            "focal_point_x",
            "focal_point_y",
            "is_public",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Add field names as data attributes for translation editor
        for field_name in ["title", "alt_text", "description"]:
            if field_name in self.fields:
                self.fields[field_name].widget.attrs["data-field-name"] = field_name

        # Add media asset ID for API calls
        if self.instance and self.instance.pk:
            for field in self.fields.values():
                field.widget.attrs["data-media-id"] = str(self.instance.pk)
