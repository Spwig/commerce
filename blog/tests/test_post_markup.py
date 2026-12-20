"""A blog post body shows only the editor's formatting.

The body (and its translations) was printed with |safe on every post page. It is
now cleaned on save and again when shown.
"""

import pytest
from django.template import Context, Template

from blog.models import BlogPost

PAYLOAD = '<h2>News</h2><img src=x onerror="alert(1)"><script>x()</script>'


@pytest.mark.django_db
def test_a_post_body_is_cleaned_when_saved():
    post = BlogPost.objects.create(
        title="News",
        slug="news-markup",
        simple_content=PAYLOAD,
        translations={"es": {"simple_content": '<p onclick="x()">Hola</p>', "title": "<b>T</b>"}},
    )

    post.refresh_from_db()
    assert post.simple_content == '<h2>News</h2><img src="x">'
    assert post.translations["es"] == {"simple_content": "<p>Hola</p>", "title": "<b>T</b>"}


@pytest.mark.django_db
def test_a_stored_post_body_is_inert_when_shown():
    post = BlogPost.objects.create(title="Old", slug="old-markup", simple_content="x")
    BlogPost.objects.filter(pk=post.pk).update(simple_content=PAYLOAD)
    post.refresh_from_db()

    html = Template("{% load rich_text_tags %}{{ post.simple_content|rich_text }}").render(
        Context({"post": post})
    )

    assert "<h2>News</h2>" in html
    assert "onerror" not in html and "<script" not in html
