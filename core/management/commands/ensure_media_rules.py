"""Keep the web server's rules for uploads (/media/) current. See core/nginx_media.py.

Run by docker-entrypoint.sh on every start of the web container and by
upgrade.sh. Safe to run at any time; it never stops the store from starting.
"""

from django.core.management.base import BaseCommand

from core.nginx_media import DEFAULT_CONF_DIR, ensure_media_rules, media_snippet


class Command(BaseCommand):
    help = (
        "Write Spwig's nginx rules for /media/ and include them in the store's nginx "
        "config if it doesn't yet (backup kept, checked by nginx, undone if rejected)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--conf-dir",
            default=DEFAULT_CONF_DIR,
            help="The nginx config folder as mounted in this container.",
        )
        parser.add_argument(
            "--no-reload", action="store_true", help="Don't ask nginx to check and reload."
        )
        parser.add_argument(
            "--print-snippet",
            action="store_true",
            help="Only print the rules, to add them to a config by hand.",
        )

    def handle(self, *args, **options):
        if options["print_snippet"]:
            self.stdout.write(media_snippet(), ending="")
            return
        status, messages = ensure_media_rules(options["conf_dir"], reload=not options["no_reload"])
        style = self.style.SUCCESS if status == "ok" else self.style.WARNING
        for message in messages:
            self.stdout.write(style(message) if status != "ok" else message)
        if status == "ok":
            self.stdout.write(self.style.SUCCESS("Web server media rules: up to date"))
        else:
            self.stdout.write(style(f"WARNING: web server media rules: {status}"))
