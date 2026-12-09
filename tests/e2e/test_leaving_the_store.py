"""
"Continue with Google" gets to Google, in Chromium and in WebKit.

The security policy blocked it in every browser, see core.off_site. The provider is a
stand-in, so this needs no internet.
"""

import pytest
from allauth.socialaccount.models import SocialApp

pytestmark = [pytest.mark.django_db(transaction=True), pytest.mark.e2e]

PROVIDERS = {
    "google": "https://accounts.google.com/",
    "microsoft": "https://login.microsoftonline.com/",
    "apple": "https://appleid.apple.com/",
}


@pytest.mark.parametrize("browser_engine", ["chromium", "webkit"], indirect=True)
@pytest.mark.parametrize("provider", PROVIDERS)
def test_social_sign_in_reaches_the_provider(desktop_page, site_settings, provider, browser_engine):
    page, host = desktop_page, PROVIDERS[provider]
    app = SocialApp.objects.create(provider=provider, name=provider, client_id="id", secret="s")
    app.sites.add(1)
    page.route(f"{host}**", lambda route: route.fulfill(body="<h1>Provider</h1>"))

    page.goto(page._live_server_url + "/accounts/login/")
    page.locator(f"a[href*='{provider}/login']").first.click()
    page.get_by_role("button", name="Continue").last.click()

    page.wait_for_url(f"{host}**")
    assert "client_id=id" in page.url and "state=" in page.url
    page.go_back()  # past the page in between, not into a loop
    assert page.url.startswith(page._live_server_url)
