"""List stored page builder elements whose type the builder doesn't know."""

from django.core.management.base import BaseCommand

from page_builder.element_registry import find_elements_with_unknown_types


def _where(element):
    """The page an element is on, following its parents; or the custom element tree."""
    node = element
    while node is not None:
        if node.page_id:
            return f"page {node.page.slug!r}"
        node = node.parent_element
    return "no page (custom element tree, or detached)"


class Command(BaseCommand):
    help = (
        "List stored page builder elements whose element type is not a registered "
        "element or an active custom element. The builder can't render them, and "
        "new ones are refused. Nothing is changed or deleted."
    )

    def handle(self, *args, **options):
        elements = list(find_elements_with_unknown_types())
        if not elements:
            self.stdout.write("No stored elements have an unknown element type.")
            return

        self.stdout.write(f"{len(elements)} stored element(s) have an unknown element type:")
        for element in elements:
            self.stdout.write(
                f"  element {element.pk}: type {element.element_type!r}, "
                f"name {element.name!r}, on {_where(element)}"
            )
        self.stdout.write(
            "Nothing was changed. Replace or delete these elements in the builder, "
            "or reinstall the component that provided the type."
        )
