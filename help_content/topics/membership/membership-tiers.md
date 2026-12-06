---
slug: membership-tiers
title_i18n_key: Setting Up Membership Tiers
category: promotions
component: membership
keywords:
  - membership tier
  - create tier
  - VIP tier
  - membership pricing mode
  - percentage discount
  - price list
  - paid membership
  - subscription plan
  - member invite quota
  - tier rank
  - trade pricing
  - wholesale pricing
  - members club setup
url_patterns:
  - /admin/membership/membershiptier/
  - /admin/membership/membershiptier/add/
related:
  - membership-overview
  - member-pricing
  - membership-invitations
  - membership-requests
  - subscription-plans
published: true
---

A tier is the building block of your membership program. It defines what members in that tier pay, whether joining costs anything, whether customers join instantly or need your approval, and how many invites a member can hand out. This guide walks through every field on the tier form.

Navigate to **Membership > Tiers** and click **Add Membership Tier** (or **New Tier** from the dashboard).

![Membership tier form](/static/core/admin/img/help/membership-tiers/membership-tier-form.webp)

## Basic Details

| Field | Description |
|---|---|
| **Name** | What the tier is called, shown to customers (e.g. `VIP`, `Trade`, `Friends & Family`) |
| **Slug** | URL-friendly identifier, auto-filled from the name |
| **Description** | Optional notes shown to customers on the My Membership page |
| **Rank** | Higher numbers take precedence — see [Membership Overview](membership-overview) for why this matters |
| **Icon** | A Font Awesome icon class (e.g. `fa-crown`) used on the tier's badge |
| **Color** | A hex color (e.g. `#C9A227`) used for the tier's badge |
| **Enabled** | Untick to pause the tier — members keep their status, but no one can newly join and its discount stops being offered |

## Pricing

The **Pricing mode** field decides how (and whether) this tier gets a better price than everyone else:

| Mode | What it does |
|---|---|
| **No member pricing** | The tier exists purely for gated access — no price change |
| **Percentage off regular price** | Every eligible product is discounted by the **Discount percentage** you set (0–100) |
| **Per-product price list** | You set an explicit price for each product individually, under **Membership > Member Prices** |

If you choose **Percentage off regular price**, fill in **Discount percentage** — for example, `15` for 15% off. If you choose **Per-product price list**, the discount percentage field is ignored; instead, go to [Members-Only Pricing](member-pricing) to set prices product by product.

A tier controls **pricing** and who qualifies — it does not carry its own visibility settings. Whether a non-member can see or buy a product is configured separately, per product (or store-wide) under **Membership > Product Gates**, and can optionally require a specific tier — see [Members-Only Gates](membership-gates).

## Paid Membership

Tick **Paid membership** to sell this tier as a recurring subscription instead of granting it for free. Once ticked, choose a **Subscription plan** from the dropdown — this is the same subscription plan engine used elsewhere in Spwig (see [Subscription Plans](subscription-plans)). A customer joins a paid tier by subscribing to that plan; Spwig then grants and revokes the membership automatically as the subscription's status changes — you don't need to do anything else to keep them in sync. See [Converting Customers to Members](managing-members) for exactly how that works, and how to still comp a paid tier to a customer manually.

Leave **Paid membership** unticked for a free tier — customers can join it themselves with one click.

## Joining & Invites

This section controls how customers get into the tier.

| Field | Description |
|---|---|
| **Requires approval to join** | Customers can't join a free tier directly. They click **Request access** and you approve or reject them under **Membership > Requests**. Leave it unticked to let customers join free tiers instantly. It has no effect on paid tiers, which are joined by subscribing. |
| **Member invite quota** | How many invitations each member of this tier can have outstanding at once. `0` (the default) means members can't invite anyone. |
| **Member invites require approval** | When ticked, a friend who accepts a member's invitation goes to your approval queue instead of becoming a member immediately. |

See [Approving Membership Requests](membership-requests) and [Inviting People to a Membership Tier](membership-invitations) for the full workflows.

## Links and Meta

The collapsed **Links** section holds an optional **Linked loyalty tier** — a cross-reference to a tier in your loyalty points program, for your own bookkeeping only; it doesn't sync automatically. The collapsed **Meta** section shows the tier's internal reference UUID and timestamps, which you won't normally need to touch.

## Tips

- Give a paid tier's subscription plan a billing interval that matches how you'd actually want to retain members — monthly is easiest to start with and easiest to cancel if the pricing needs adjusting.
- A tier with **Pricing mode** set to **No member pricing** is still useful on its own — use it for a pure access tier, like "Early Access," gated through Product Gates rather than through price.
- Pick rank numbers with gaps (10, 20, 30) rather than consecutive ones, so you can slot a new tier in between two existing ones later without renumbering everything.
- Changing a tier's pricing mode or discount percentage takes effect immediately for every existing member of that tier — there's no need to re-save individual memberships.
- A disabled tier's existing members keep their membership status, but [Members-Only Pricing](member-pricing) and [Members-Only Gates](membership-gates) both stop treating them as qualifying — disable a tier only when you're ready for that.
