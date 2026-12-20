"""Remove theme links that lead outside their theme folder, and files a theme may not
publish (runs at every start, before static files are collected).

Earlier versions let the theme activation endpoint take any version string, so a
theme's ``current`` link could be pointed at any folder (for example the backups),
and copied every file of a theme package into the static folder, HTML included.
Static file collection follows links and re-publishes those files, so this runs
first. docker-entrypoint.sh runs it as the app user, and it never follows a link.
"""

from django.core.management.base import BaseCommand

from design.theme_version_manager import (
    EXPOSED_SECRETS_WARNING,
    remove_escaping_theme_links,
    remove_unexpected_theme_files,
)


class Command(BaseCommand):
    help = (
        "Remove links in theme folders that point outside their theme, and theme files "
        "that are not CSS, JS, JSON, images or fonts; report each one"
    )

    def handle(self, *args, **options):
        links = remove_escaping_theme_links()
        for path in links:
            self.stdout.write(
                self.style.WARNING(f"Removed theme link {path}: it pointed outside its theme.")
            )
        if links:
            self.stdout.write(self.style.WARNING(EXPOSED_SECRETS_WARNING))

        files = remove_unexpected_theme_files()
        for path in files:
            self.stdout.write(
                self.style.WARNING(
                    f"Removed theme file {path}: not a file type a theme may publish."
                )
            )

        if not links and not files and options["verbosity"] >= 2:
            self.stdout.write("Theme folders: no outside links and no unexpected files")
