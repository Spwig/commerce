---
slug: member-pricing
title_i18n_key: Members-Only Pricing
category: promotions
component: membership
keywords:
  - member pricing
  - members only price
  - percentage discount
  - price list
  - wholesale pricing
  - trade pricing
  - VIP discount
  - member price list
  - product variant pricing
  - sale price vs member price
  - digital product pricing
  - membership discount
url_patterns:
  - /admin/membership/memberproductprice/
  - /admin/membership/membershiptier/
related:
  - membership-tiers
  - membership-overview
  - add-product
  - subscription-plans
published: true
---

Members-only pricing means a logged-in member of a qualifying tier sees — and pays — a lower price than everyone else on an eligible product. How that lower price is calculated depends on the tier's **Pricing mode**, set on the [membership tier](membership-tiers) itself.

## The Two Pricing Modes

**Percentage off regular price** — set once on the tier (e.g. `15` for 15% off) and applied automatically to every eligible product's regular price. This is the simplest option: no per-product setup required.

**Per-product price list** — you set an explicit member price for each product (or even each variant) individually, under **Membership > Member Prices**. Use this when a flat percentage doesn't fit — for example, trade/wholesale pricing that varies by product margin rather than by a single discount rate.

## Setting Up a Price List

If a tier's pricing mode is **Per-product price list**, navigate to **Membership > Member Prices** and add a row for each product you want to price for that tier:

| Field | Description |
|---|---|
| **Tier** | Which tier this price applies to |
| **Product** | The product being priced |
| **Variant** | Leave blank to price the whole product; set it to price one specific variant instead |
| **Member price** | The price a member of this tier pays |
| **Active** | Untick to disable this row without deleting it |

A product can have at most one price-list row per tier (plus, optionally, further rows for specific variants) — Spwig prevents duplicates for the same tier/product/variant combination. The **Member price** must be entered in your store's base currency (set in Site Settings); Spwig converts it automatically when a member is shopping in a different currency.

If a price-list tier has no row for a product, that product simply isn't discounted for that tier — there's no fallback discount.

## The Rule That Protects Your Margins and Your Sales

Whichever pricing mode a tier uses, a member is only ever charged **the lower of the regular sale price and the member price** — the member discount never stacks on top of an active sale, and a member is never worse off than a non-member. Concretely:

- If a product isn't on sale, the member sees and pays their discounted price.
- If a product is on a deeper sale than the member discount would give them, the member simply gets the sale price — same as everyone else.
- If a product's sale is shallower than the member discount, the member still gets their member price.

This comparison — and the price a member is actually charged at checkout — is resolved the same way everywhere it's shown: product pages, cart, checkout, and order confirmations always agree.

## Which Products Get Member Pricing

Member pricing applies to **Simple**, **Variable**, and **Digital** products. It does **not** apply to Product Bundles, Gift Cards, Customizable Products, Configurable Products, or Booking Products — those product types are charged through their own pricing paths that don't currently support a member discount. If you need a members-only benefit on one of those product types, consider gating access to it instead (see [Members-Only Gates](membership-gates)) rather than relying on a discounted price.

## Example: A Trade Tier With Price-List Pricing

**Scenario:** Your "Trade" tier gets wholesale pricing that varies by product, not a flat percentage.

1. On the Trade tier, set **Pricing mode** to **Per-product price list**.
2. Go to **Membership > Member Prices** and add a row: Tier = `Trade`, Product = `Ceramic Planter — Large`, Member price = `18.00`.
3. Repeat for each product you want to wholesale. Products you don't add a row for keep their regular price for Trade members.

## Example: A VIP Tier With a Flat Discount

**Scenario:** Your "VIP" tier gets 15% off everything, no per-product setup.

1. On the VIP tier, set **Pricing mode** to **Percentage off regular price**.
2. Set **Discount percentage** to `15`.
3. Every simple, variable, and digital product in your catalog is now 15% off for VIP members, unless a live sale already beats that discount.

## Tips

- Use a price list for a small, curated set of products you actively manage (like a wholesale catalog); use a percentage for a broad, store-wide perk that's easy to reason about.
- Member prices for variants let you price, say, the small size differently from the large size — set the product-level row as a fallback and add variant rows only where the price genuinely differs.
- Remember that member pricing and a live sale don't stack — if you're not seeing the expected member discount, check whether an active sale price is already lower.
- Test a member price by logging in as (or impersonating) a real member and viewing the product page — it's the fastest way to confirm a price-list row is wired up correctly.
- Bundle, gift card, customizable, configurable, and booking products won't show a member price — don't spend time troubleshooting a price list entry on one of these; add a Members-Only Gate instead if you want to restrict who can buy it.
