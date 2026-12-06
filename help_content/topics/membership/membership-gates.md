---
slug: membership-gates
title_i18n_key: Members-Only Gates
category: promotions
component: membership
keywords:
  - members only
  - product gate
  - hide price
  - hide product
  - block purchase
  - exclusive products
  - required tier
  - members only access
  - gated products
  - VIP exclusive
  - restrict purchase
  - product visibility
url_patterns:
  - /admin/membership/productmembershippolicy/
related:
  - membership-tiers
  - membership-overview
  - managing-members
  - add-product
published: true
---

A gate controls what a non-member can see or do on a specific product, independently of pricing. Use a gate when you want a product reserved for members — whether that means hiding its price, blocking the purchase button, or hiding the product altogether.

## The Three Gate Modes

Navigate to **Membership > Product Gates**, find (or add) the product you want to restrict, and choose a **Members-only mode**:

| Mode | What a non-member sees |
|---|---|
| **Open to everyone** | No restriction — the default for every product |
| **Hide price from non-members** | The product page and listings show the product, but the price is hidden until the customer is a qualifying member |
| **Show price, block purchase by non-members** | The price is visible, but add-to-cart and checkout are blocked for non-members |
| **Hide product entirely from non-members** | The product doesn't appear anywhere a non-member would see it — listings, search, or a direct link |

Optionally set a **Required tier** — leave it blank to let *any* active member through the gate, or choose a specific tier (e.g. only VIP) so other members are treated the same as non-members for this one product.

## Choosing a Mode: The SEO Trade-Off

**Hide price** and **Show price, block purchase** both keep the product discoverable — it's indexed by search engines, appears in your sitemap and product feeds, and can drive organic traffic and "teaser" interest even from people who aren't members yet. This is usually the better choice if you want the exclusivity itself to be part of your marketing.

**Hide product entirely** removes the product from storefront listings, search, and (because it's not rendered to anonymous visitors) effectively from search engine indexing too. Choose this only when a product genuinely shouldn't be discoverable by the public at all — for example, an internal trade catalog, or a product line under embargo until a launch.

If you're unsure, start with **Hide price** or **Show price, block purchase** — you can always tighten to **Hide entirely** later, but recovering lost search visibility after hiding a product is slower.

## Store-Wide Default

By default every product is **Open to everyone**. To make the *whole store* members-only in one place, set **Store-wide members-only mode** under **Site Settings > E-Commerce** (optionally pairing it with a **Store-wide required tier**). Every product then inherits that gate — except products that carry their own gate, which always overrides the store-wide default (including setting an individual product back to **Open to everyone**).

## How Qualification Works

A visitor "qualifies" for a gate when they hold an active membership (see [Membership Overview](membership-overview) for what counts as active) and, if the gate specifies a **Required tier**, their membership is in that exact tier. A qualifying visitor sees the product exactly as a non-gated product — full price, fully purchasable, fully visible.

## Example: An Early-Access Drop

**Scenario:** A new product line should only be visible and purchasable by your VIP tier for its first two weeks.

1. Publish the product as normal.
2. Go to **Membership > Product Gates**, select the product, and set **Members-only mode** to **Hide product entirely from non-members**.
3. Set **Required tier** to `VIP`.
4. After the early-access window ends, change the mode back to **Open to everyone** to make it available storewide.

## Tips

- A gate is independent of [Members-Only Pricing](member-pricing) — you can gate a product's visibility without giving it a member discount, and vice versa.
- If a product should stay fully visible but just reward members with a lower price, you don't need a gate at all — Members-Only Pricing handles that on its own.
- Combine **Required tier** with your highest tier to create a genuine "VIP exclusive" range, distinct from lower tiers that only get a discount.
- Review gated products periodically — a product left on **Hide entirely** after a promotional window closes is invisible to the customers you may now want browsing it.
- Gates apply per product, not per category — to gate an entire category, apply the same mode to each product in it.
