"""Element-side signals that invalidate cached visibility configuration.

A page's cached "has temporal visibility rules" flag also depends on element
state (activation/deactivation, moving an element between pages/parents) and on
the Element↔RuleGroup links. Those changes bump the shared version stamp defined
in ``visibility`` so a time-sensitive page can't be cached for its full timeout.
The rule/group/membership receivers live in ``visibility.signals``.
"""

from django.db import transaction
from django.db.models.signals import m2m_changed, post_delete, post_save
from django.dispatch import receiver

from visibility.models import bump_visibility_config_version

from . import public_cache
from .models import Element, Page


# Element activation/deactivation or moving an element between pages/parents
# changes which page a (possibly temporal) rule affects. Element edits happen at
# authoring time, so the extra invalidations are cheap.
@receiver(post_save, sender=Element)
@receiver(post_delete, sender=Element)
def _bump_on_element_change(sender, using, **kwargs):
    transaction.on_commit(bump_visibility_config_version, using=using)


@receiver(m2m_changed, sender=Element.visibility_rules.through)
def _bump_on_element_rule_link_change(sender, action, using, **kwargs):
    if action in ("post_add", "post_remove", "post_clear"):
        transaction.on_commit(bump_visibility_config_version, using=using)


# The public page API caches a rule-free page's element tree for a minute
# (page_builder.public_cache). Any change to the page, its elements or their
# visibility-rule links drops it, so the next request sees the change: a rule
# added to an element hides that element at once.
@receiver(post_save, sender=Page)
@receiver(post_delete, sender=Page)
def _forget_public_tree_on_page_change(sender, instance, using, **kwargs):
    public_cache.forget(instance.pk, using)


@receiver(post_save, sender=Element)
@receiver(post_delete, sender=Element)
def _forget_public_tree_on_element_change(sender, instance, using, **kwargs):
    public_cache.forget(instance.page_id, using)


@receiver(m2m_changed, sender=Element.visibility_rules.through)
def _forget_public_tree_on_rule_link_change(
    sender, instance, action, reverse, pk_set, using, **kwargs
):
    if not reverse:
        # element.visibility_rules.add/remove/clear(...): instance is the element
        if action in ("post_add", "post_remove", "post_clear"):
            public_cache.forget(instance.page_id, using)
        return
    # group.elements.add/remove/clear(...): instance is the rule group
    if action in ("post_add", "post_remove"):
        page_ids = Element.objects.filter(pk__in=pk_set or ()).values_list("page_id", flat=True)
    elif action == "pre_clear":
        page_ids = instance.elements.values_list("page_id", flat=True)
    else:
        return
    for page_id in set(page_ids):
        public_cache.forget(page_id, using)
