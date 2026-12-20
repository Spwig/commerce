"""Rich text cleaning removes non-text elements with their contents and keeps video embeds."""

from design.content_sanitizer import (
    ContentSanitizer,
    sanitize_basic_text,
    sanitize_rich_text,
)

VIDEOPRESS = (
    '<iframe src="https://videopress.com/embed/AbCd1234" width="640" height="360"></iframe>'
)

ELEMENTOR_POST = (
    '<style id="loop-5567">.elementor-5567 .x{color:red}</style>'
    "<p>Intro</p>"
    "<template><span>View cart</span></template>"
    f"{VIDEOPRESS}"
    "<p>Outro</p>"
)


def test_elementor_post_keeps_no_css_or_template_text_and_keeps_the_video():
    out = sanitize_rich_text(ELEMENTOR_POST)

    assert "elementor" not in out
    assert "color:red" not in out
    assert "View cart" not in out
    assert "<p>Intro</p>" in out and "<p>Outro</p>" in out
    assert 'src="https://videopress.com/embed/AbCd1234"' in out
    assert 'sandbox="allow-scripts allow-same-origin allow-presentation allow-popups"' in out
    assert "allowfullscreen" in out


def test_non_text_elements_are_removed_with_their_contents():
    for tag in (
        "script",
        "style",
        "template",
        "noscript",
        "title",
        "textarea",
        "select",
        "object",
        "svg",
    ):
        out = sanitize_rich_text(f"<p>a</p><{tag}>SECRET</{tag}><p>b</p>")
        assert "SECRET" not in out, tag
        assert out == "<p>a</p><p>b</p>", tag


def test_select_options_and_nested_same_name_elements_leave_no_text():
    out = sanitize_rich_text(
        "<p>a</p><select><option>ONE</option></select><svg><svg>IN</svg>OUT</svg><p>b</p>"
    )

    assert out == "<p>a</p><p>b</p>"


def test_void_embed_is_removed_and_following_text_stays():
    assert sanitize_rich_text('<embed src="x.swf"><p>after</p>') == "<p>after</p>"


def test_basic_text_drops_style_and_script_contents_too():
    out = sanitize_basic_text("<b>Sale</b><style>.a{color:red}</style><script>evil()</script>")

    assert out == "<b>Sale</b>"


def test_every_listed_video_host_embed_is_kept():
    for host in (
        "www.youtube.com",
        "youtube.com",
        "www.youtube-nocookie.com",
        "player.vimeo.com",
        "videopress.com",
        "video.wordpress.com",
    ):
        out = sanitize_rich_text(f'<iframe src="https://{host}/embed/1"></iframe>')
        assert f"https://{host}/embed/1" in out, host


def test_an_embed_gets_the_standard_sandbox_replacing_a_weaker_or_missing_one():
    out = sanitize_rich_text(
        '<iframe src="https://player.vimeo.com/video/1" sandbox="allow-forms">'
    )

    assert out.count("sandbox=") == 1
    assert 'sandbox="allow-scripts allow-same-origin allow-presentation allow-popups"' in out


def test_iframe_from_a_host_that_is_not_allowed_is_removed():
    out = sanitize_rich_text('<p>a</p><iframe src="https://evil.example/x"></iframe><p>b</p>')

    assert "iframe" not in out and out == "<p>a</p><p>b</p>"


def test_same_origin_javascript_and_odd_frames_are_removed():
    for src in (
        "/account/",
        "javascript:alert(1)",
        "http://videopress.com/embed/1",
        "https://user@videopress.com/embed/1",
        "https://evil.example\\@videopress.com/embed/1",
        "data:text/html,<script>1</script>",
    ):
        out = sanitize_rich_text(f'<iframe src="{src}"></iframe>')
        assert "iframe" not in out, src


def test_a_video_embed_asking_to_navigate_the_top_window_is_removed():
    out = sanitize_rich_text(
        '<iframe src="https://videopress.com/embed/1" sandbox="allow-top-navigation"></iframe>'
    )

    assert "iframe" not in out


def test_tier_c_keeps_a_cross_origin_video_frame_with_both_script_tokens_only():
    sanitizer = ContentSanitizer(tier="C")
    both = "allow-scripts allow-same-origin"

    video = f'<iframe src="https://videopress.com/embed/1" sandbox="{both}"></iframe>'
    other = f'<iframe src="https://example.com/x" sandbox="{both}"></iframe>'

    assert sanitizer.validate_iframe_sandbox(video) is True
    assert sanitizer.validate_iframe_sandbox(other) is False


def test_content_security_policy_lets_the_storefront_frame_the_video_hosts(settings):
    frame_src = settings.CONTENT_SECURITY_POLICY["DIRECTIVES"]["frame-src"]

    for host in (
        "https://youtube.com",
        "https://www.youtube.com",
        "https://youtube-nocookie.com",
        "https://player.vimeo.com",
        "https://videopress.com",
        "https://video.wordpress.com",
    ):
        assert host in frame_src


def test_every_kept_video_host_keeps_its_shape_on_the_storefront():
    """The storefront gives every video frame the cleaner keeps a 16:9 shape.

    The global iframe rule sets height: auto, which flattens a frame to 150px.
    Players the cleaner keeps lose the script some editors used to resize them,
    so without this rule they show as thin strips.
    """
    import re
    from pathlib import Path

    from django.conf import settings as django_settings

    from design.content_sanitizer import VIDEO_EMBED_HOSTS

    css = (Path(django_settings.BASE_DIR) / "static" / "css" / "base.css").read_text()
    rule = re.search(r":where\(([^)]*)\)\s*\{\s*aspect-ratio:\s*16\s*/\s*9;", css)
    assert rule, "base.css has no 16:9 rule for embedded video players"
    styled = set(re.findall(r"iframe\[src\^='https://([^/']+)/'\]", rule.group(1)))

    assert styled == set(VIDEO_EMBED_HOSTS)


def test_a_fake_src_inside_another_attribute_does_not_unlock_the_sandbox_escape():
    from design.content_sanitizer import ContentSanitizer

    html = (
        '<iframe title=" src=\'https://videopress.com/embed/1\'" src="/account/" '
        'sandbox="allow-scripts allow-same-origin"></iframe>'
    )
    assert ContentSanitizer("C").sanitize_html(html).count("<iframe") == 0


def test_concurrent_cleaning_gives_the_same_output_in_every_thread():
    from concurrent.futures import ThreadPoolExecutor

    from design.content_sanitizer import sanitize_basic_text, sanitize_rich_text

    rich = '<p onclick="x()">Hi <b>there</b><script>bad()</script></p>'
    basic = '<b>Sale</b><i onclick="x()">now</i>'
    expected_rich, expected_basic = sanitize_rich_text(rich), sanitize_basic_text(basic)

    def work(_):
        return sanitize_rich_text(rich), sanitize_basic_text(basic)

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(work, range(400)))
    assert all(r == (expected_rich, expected_basic) for r in results)
