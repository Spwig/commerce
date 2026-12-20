"""``sanitize_stored_rich_text`` cleans rich text saved before 1.9.2, and only that."""

import os
from io import StringIO

import pytest
from django.core.management import CommandError, call_command

from announcements.models import Announcement
from blog.models import BlogPost
from catalog.models import Product
from form_builder.models import Form, FormField
from page_builder.models import Element

pytestmark = pytest.mark.django_db

DIRTY = '<p>Hi</p><script>alert(1)</script><img src=x onerror="alert(2)">'
CLEAN = '<p>Hi</p><img src="x">'
ALREADY_CLEAN = "<p>Fine <b>text</b></p>"


def _run(*args):
    out = StringIO()
    call_command("sanitize_stored_rich_text", "--batch-size", "2", *args, stdout=out)
    return out.getvalue()


def _plant(obj, **values):
    """Store values as an older version would have (save() now cleans, update() does not)."""
    type(obj)._base_manager.filter(pk=obj.pk).update(**values)
    obj.refresh_from_db()


def test_stored_text_in_every_cleaned_field_is_cleaned(simple_product):
    _plant(simple_product, full_description=DIRTY, translations={"es": {"full_description": DIRTY}})
    post = BlogPost.objects.create(title="P", slug="p-wp28", simple_content="x")
    _plant(post, simple_content=DIRTY)
    element = Element.objects.create(
        element_type="text", name="t", content={"text": "x", "allow_html": True}
    )
    _plant(element, content={"text": DIRTY, "allow_html": True})
    form = Form.objects.create(name="C", slug="c-wp28", title="C")
    field = FormField.objects.create(
        form=form, field_name="intro", field_type="paragraph", label="x"
    )
    _plant(field, label=DIRTY)
    announcement = Announcement.objects.create(title="A", body="x")
    _plant(announcement, body="<b>x</b><script>y()</script>")

    _run("--apply")

    simple_product.refresh_from_db()
    assert simple_product.full_description == CLEAN
    assert simple_product.translations["es"]["full_description"] == CLEAN
    post.refresh_from_db()
    assert post.simple_content == CLEAN
    element.refresh_from_db()
    assert element.content["text"] == CLEAN
    field.refresh_from_db()
    assert field.label == CLEAN
    announcement.refresh_from_db()
    assert announcement.body == "<b>x</b>"


def test_clean_records_are_left_untouched_and_a_second_run_changes_nothing(simple_product):
    _plant(simple_product, full_description=ALREADY_CLEAN)
    clean_post = BlogPost.objects.create(title="C", slug="c2-wp28", simple_content=ALREADY_CLEAN)
    dirty_post = BlogPost.objects.create(title="D", slug="d-wp28", simple_content="x")
    _plant(dirty_post, simple_content=DIRTY)
    stamp = BlogPost.objects.get(pk=clean_post.pk).updated_at
    dirty_stamp = BlogPost.objects.get(pk=dirty_post.pk).updated_at

    first = _run("--apply")
    second = _run("--apply")

    assert "blog posts: 1 cleaned" in first
    assert "blog posts: 0 cleaned" in second
    assert BlogPost.objects.get(pk=clean_post.pk).updated_at == stamp
    assert BlogPost.objects.get(pk=dirty_post.pk).updated_at == dirty_stamp
    assert Product.objects.get(pk=simple_product.pk).full_description == ALREADY_CLEAN


def test_a_text_block_that_does_not_allow_html_is_left_as_typed():
    element = Element.objects.create(element_type="text", name="t", content={"text": "x"})
    _plant(element, content={"text": DIRTY})

    _run("--apply")

    element.refresh_from_db()
    assert element.content["text"] == DIRTY


def test_output_lists_counts_and_never_the_text(simple_product):
    _plant(simple_product, full_description=DIRTY)

    output = _run("--apply")

    assert "products: 1 cleaned" in output
    assert "alert" not in output


def test_start_up_run_reports_the_count_and_writes_nothing(simple_product, settings, tmp_path):
    settings.COMPONENT_SIGNING_DIR = tmp_path / "signing"
    _plant(simple_product, full_description=DIRTY)
    out = StringIO()

    call_command("sanitize_stored_rich_text", "--once-per-version", stdout=out)

    assert "products: 1 would change" in out.getvalue()
    simple_product.refresh_from_db()
    assert simple_product.full_description == DIRTY
    assert not list(tmp_path.glob("rich-text-originals-*"))


def test_start_up_run_never_applies_even_if_asked(simple_product, settings, tmp_path):
    settings.COMPONENT_SIGNING_DIR = tmp_path / "signing"
    _plant(simple_product, full_description=DIRTY)

    call_command("sanitize_stored_rich_text", "--once-per-version", "--apply", stdout=StringIO())

    simple_product.refresh_from_db()
    assert simple_product.full_description == DIRTY


def test_a_second_start_on_the_same_version_skips_the_scan(simple_product, settings, tmp_path):
    settings.COMPONENT_SIGNING_DIR = tmp_path / "signing"
    _plant(simple_product, full_description=DIRTY)

    def start():
        out = StringIO()
        call_command("sanitize_stored_rich_text", "--once-per-version", stdout=out)
        return out.getvalue()

    assert "products: 1 would change" in start()
    assert "skipped" in start()
    assert "products: 1 would change" in _run()  # run by hand it always scans


def test_a_new_version_scans_again(simple_product, settings, tmp_path, monkeypatch):
    from design.management.commands import sanitize_stored_rich_text as cmd

    settings.COMPONENT_SIGNING_DIR = tmp_path / "signing"
    call_command("sanitize_stored_rich_text", "--once-per-version", stdout=StringIO())
    monkeypatch.setattr(cmd, "__version__", "99.0.0")
    _plant(simple_product, full_description=DIRTY)
    out = StringIO()

    call_command("sanitize_stored_rich_text", "--once-per-version", stdout=out)

    assert "products: 1 would change" in out.getvalue()


def test_a_run_without_apply_writes_nothing(simple_product):
    _plant(simple_product, full_description=DIRTY)

    output = _run()

    assert "products: 1 would change" in output
    simple_product.refresh_from_db()
    assert simple_product.full_description == DIRTY


def test_apply_saves_the_originals_to_a_file_and_restore_puts_them_back(
    simple_product, settings, tmp_path
):
    settings.COMPONENT_SIGNING_DIR = tmp_path / "signing"
    _plant(simple_product, full_description=DIRTY, translations={"es": {"full_description": DIRTY}})

    output = _run("--apply")

    simple_product.refresh_from_db()
    assert simple_product.full_description == CLEAN
    files = list(tmp_path.glob("rich-text-originals-*.json"))
    assert len(files) == 1
    assert str(files[0]) in output

    restored = StringIO()
    call_command("sanitize_stored_rich_text", "--restore", str(files[0]), stdout=restored)

    simple_product.refresh_from_db()
    assert simple_product.full_description == DIRTY
    assert simple_product.translations["es"]["full_description"] == DIRTY
    assert "restored 1 records" in restored.getvalue()


def test_saved_originals_can_be_read_only_by_the_app(simple_product, settings, tmp_path):
    settings.COMPONENT_SIGNING_DIR = tmp_path / "signing"
    _plant(simple_product, full_description=DIRTY)

    _run("--apply")

    (saved,) = tmp_path.glob("rich-text-originals-*.json")
    assert saved.stat().st_mode & 0o777 == 0o600


def _owned_by(owners):
    """A stand-in for os.stat that reports the given (uid, gid) for the given paths."""
    real_stat = os.stat

    def stat(path, *args, **kwargs):
        result = real_stat(path, *args, **kwargs)
        owner = owners.get(os.fspath(path))
        if owner is None:
            return result
        fields = list(result)
        fields[4:6] = owner  # st_uid, st_gid
        return os.stat_result(fields)

    return stat


def test_run_as_root_the_saved_originals_go_to_the_app_user_not_the_volume_owner(
    simple_product, settings, tmp_path, monkeypatch
):
    # On a backups volume the folder that holds the file stays root's; the container
    # start gives only the signing folder inside it to the app's user.
    signing = tmp_path / "signing"
    signing.mkdir()
    settings.COMPONENT_SIGNING_DIR = signing
    _plant(simple_product, full_description=DIRTY)
    owners = {os.fspath(tmp_path): [0, 0], os.fspath(signing): [4321, 4322]}
    monkeypatch.setattr("os.stat", _owned_by(owners))
    handed = []
    monkeypatch.setattr("os.geteuid", lambda: 0)
    monkeypatch.setattr("os.fchown", lambda fd, uid, gid: handed.append((uid, gid)))
    monkeypatch.setattr("os.chown", lambda *args: pytest.fail("chown by path can follow a link"))

    _run("--apply")

    assert handed == [(4321, 4322)]


def test_without_a_signing_folder_the_saved_originals_go_to_the_backup_folder_owner(
    simple_product, settings, tmp_path, monkeypatch
):
    settings.COMPONENT_SIGNING_DIR = tmp_path / "signing"  # never made
    _plant(simple_product, full_description=DIRTY)
    monkeypatch.setattr("os.stat", _owned_by({os.fspath(tmp_path): [4321, 4322]}))
    handed = []
    monkeypatch.setattr("os.geteuid", lambda: 0)
    monkeypatch.setattr("os.fchown", lambda fd, uid, gid: handed.append((uid, gid)))

    _run("--apply")

    assert handed == [(4321, 4322)]


def test_a_backup_folder_that_a_new_container_would_lose_is_flagged(
    simple_product, settings, tmp_path, monkeypatch
):
    settings.COMPONENT_SIGNING_DIR = tmp_path / "signing"
    _plant(simple_product, full_description=DIRTY)
    monkeypatch.setattr("os.path.ismount", lambda path: False)

    output = _run("--apply")

    assert "copy the file somewhere safe" in output


def test_a_backup_folder_on_its_own_volume_needs_no_warning(
    simple_product, settings, tmp_path, monkeypatch
):
    settings.COMPONENT_SIGNING_DIR = tmp_path / "signing"
    _plant(simple_product, full_description=DIRTY)
    volume = str(tmp_path.resolve())
    monkeypatch.setattr("os.path.ismount", lambda path: str(path) == volume)

    output = _run("--apply")

    assert "originals saved to" in output
    assert "somewhere safe" not in output


def test_a_failed_backup_write_leaves_every_record_unchanged(simple_product, monkeypatch):
    from design.management.commands import sanitize_stored_rich_text as command

    _plant(simple_product, full_description=DIRTY)

    def fail(originals):
        raise OSError("disk full")

    monkeypatch.setattr(command, "save_originals", fail)

    with pytest.raises(CommandError, match="nothing was changed"):
        _run("--apply")

    simple_product.refresh_from_db()
    assert simple_product.full_description == DIRTY


def test_a_record_edited_while_apply_runs_keeps_the_edit(
    simple_product, monkeypatch, settings, tmp_path
):
    from design.management.commands import sanitize_stored_rich_text as command

    settings.COMPONENT_SIGNING_DIR = tmp_path / "signing"
    _plant(simple_product, full_description=DIRTY)
    save_originals = command.save_originals

    def save_while_staff_edit(originals):
        # Staff save the product between the scan and the rewrite.
        _plant(simple_product, full_description="<p>Edited by staff</p>")
        return save_originals(originals)

    monkeypatch.setattr(command, "save_originals", save_while_staff_edit)

    output = _run("--apply")

    simple_product.refresh_from_db()
    assert simple_product.full_description == "<p>Edited by staff</p>"
    assert "left as they are" in output
