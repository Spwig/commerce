---
slug: ai-shopping
title_i18n_key: AI Shopping
category: settings
component: agentic
keywords:
  - ai shopping
  - agentic commerce
  - shopping agents
  - ai assistants
  - ucp
  - universal commerce protocol
  - agent checkout
  - discovery
  - emergency stop
  - kill switch
  - agent visibility
  - agent policy
  - verify assistant
  - spend cap
  - agent trust level
url_patterns:
  - /admin/agentic/agenticsettings/
  - /admin/agentic/agentidentity/
  - /admin/agentic/agentevent/
related:
  - site-settings-overview
  - payment-terminal-providers
published: true
---

AI Shopping lets AI shopping assistants find your products and, when you allow it, buy from your store on a customer's behalf. It is **off by default** — turning it on is a deliberate choice, and until you do, your store exposes nothing to these assistants.

## Turning it on

Open **Settings → AI Shopping** and switch **Agentic commerce enabled** on. From that point, assistants that support the Universal Commerce Protocol can discover your store and read your catalogue. Nothing about your normal storefront changes.

## The readiness dashboard

The top of the AI Shopping page answers one question in a single sentence: **can AI assistants actually buy from your store right now?**

- **"AI assistants can buy from your store"** — everything needed for a purchase is in place.
- **"AI assistants can browse your store, but can't buy yet"** — your store is discoverable, but something is missing before a purchase can complete (usually a connected payment provider).
- **"Emergency stop is on"** or **"Agentic commerce is off"** — nothing is being served to assistants.

Below the verdict you'll see a short checklist — payment provider connected, shipping can be quoted, products are visible to assistants — with a hint next to anything that still needs attention. The counters show how many products assistants can sell, how many you've hidden from them, how many assistants have visited, and how many you've blocked.

The checklist reflects your **live** setup: connect a payment provider or add a shipping method and the verdict updates the next time you open the page.

## The emergency stop

The **Emergency stop** is a separate switch from the main one. Use it to halt all assistant activity immediately — for example if something looks wrong — without unpicking your configuration. Clear it to resume. Think of the main switch as "is this feature configured on" and the emergency stop as "stop everything right now".

## What assistants can do

Two levels of access, controlled separately:

- **Reading** (discovery and browsing) is lower-risk. An assistant can find your store and read product details.
- **Checkout** (actually buying) is higher-stakes and stays closed to unverified assistants unless you allow it.

A store can be discoverable without being purchasable — a useful way to start.

## Hiding specific products

Every product has a **Visible to AI shopping agents** setting (on by default). Switch it off to keep a particular product off assistants while it stays on your storefront — handy for items you'd rather sell only through your own site.

## Managing individual assistants

When an assistant first buys — or tries to — Spwig records it under **AI Shopping → Agent Identities**. Each entry shows the assistant's verified home (the directory it signs with), its trust level, and how many requests it has made. The name and logo an assistant presents are shown only as *claimed* details — treat them as a label, not proof of identity; the verified home is the part that can be trusted.

Every assistant sits in one of three trust levels:

| Trust level | What it means |
|---|---|
| **Capped (verified, limited)** | The default for a new assistant. Spwig has recorded its identity, and it is held to the order-value cap, spend cap, and digital-goods setting from its policy and from your store-wide limits (see below). |
| **Verified (limits removed)** | A deliberate decision by you to trust this assistant fully. None of its limits are applied at checkout. Its policy is kept as it is, so the limits apply again if you later block and unblock it. |
| **Blocked** | The assistant can no longer buy from your store. Open checkouts end, though any payment already taken is left untouched. |

To stop an assistant, select it in the list and choose **Block selected assistants**. **Unblock selected assistants** always returns it to **Capped** — never straight to Verified — because lifting limits is a separate, deliberate step.

To lift an assistant's limits entirely, select it and choose **Promote to verified (remove limits)**. This moves the assistant to the Verified state, and its limits are no longer applied at checkout. A blocked assistant is skipped — unblock it first, then promote it. Treat this as a real trust decision: only promote an assistant you're confident about, since verification removes the guardrails a new assistant starts with.

## Setting an assistant's limits

Open an assistant's detail page and use the **Policy (limits & allowed tenders)** section to set what it's allowed to do:

| Field | What it controls |
|---|---|
| **Max order value** | The largest single order this assistant can place. Leave blank to use your store-wide default (see below). |
| **Daily spend cap** | The most this assistant can spend across all orders in a day, in your store's time zone. Leave blank to use your store-wide default. |
| **Allow discount codes** | Not used yet: assistants can't apply discount codes at checkout. |
| **Allow gift cards** | Not used yet: assistants can't redeem gift cards. |
| **Allow digital goods** | Whether the assistant can buy digital products, including gift cards. |
| **Rate limit (per minute)** | How many signed requests the assistant can make to your store per minute, whether it is verified or not. **0 refuses every request.** |

These limits are enforced at checkout for every assistant that isn't verified. An order over the limits is refused, and the assistant is told why. Change any of these fields and save; every change is written to **Agent Events** with the before and after values, so you always have a record of who changed what, and when.

### Store-wide limits

Under **Settings → AI Shopping → Spending limits** you set limits that apply to every assistant that doesn't have its own:

| Field | What it controls |
|---|---|
| **Daily spend cap for all assistants** | The most all assistants that aren't verified can spend together in one day, however many signing keys they use. Leave blank for no cap. |
| **Default max order value** | The largest single order for an assistant whose own **Max order value** is blank. Also the limit for checkouts without a signature. |
| **Default daily spend cap** | The daily cap for an assistant whose own **Daily spend cap** is blank. |
| **Allow digital goods by default** | Copied into each new assistant's policy. It also decides whether a checkout without a signature can buy digital products, gift cards included. |

A blank field means no cap. An assistant first seen before you set the defaults is still held to them, because a blank cap follows the store-wide value as it is now. Enter every cap in your **store's currency**: an order in a different currency is refused. The readiness panel warns you when a limit is in another currency.

If you **Allow unverified checkout**, a checkout that arrives without a signature is held to the default limits too, and all such checkouts share one daily cap. Caps are checked again against the total of the placed order.

### What your assistants and their developers will notice

A checkout can be refused with one of these answers: the order is over the limit (`order_limit_exceeded`), the daily cap is used up (`daily_limit_exceeded` or `store_daily_limit_exceeded`), digital products aren't allowed (`digital_goods_not_allowed`), or the limit is in a different currency (`limit_currency_mismatch`). Every checkout request has to be signed afresh. Reusing a signature is refused ("signature already used"), a wrong `Content-Digest` is refused, and a request with a query string must sign `@query`. The **Require signed request bodies** switch under **Agent access** makes the body signature mandatory. It is off by default, because many assistants don't send one yet: turn it on once the assistants you work with do. If several checkouts go to the same address within one second, the assistant needs to include a nonce or sign the `Content-Digest`, and has to sign every retry again.

### After upgrading to 1.9.2

- An assistant that was capped before the upgrade is now refused digital products, gift cards included, until you tick **Allow digital goods** on its policy
- If you allow unverified checkout, unsigned digital purchases are refused until you tick **Allow digital goods by default**
- Spending caps must be in your store's currency

## The activity record

**AI Shopping → Agent Events** is a tamper-evident record of what assistants did — every verified request, every blocked attempt, every change you made. It is view-only and cannot be edited or deleted, so it stands as your evidence trail if a purchase an assistant made is ever disputed.

## A note on the assistant platforms

The companies running these assistants (and the rules for appearing in them) are new and change often. Some require you to apply or meet regional conditions before your products can be bought through them. Spwig makes your store ready; whether a given assistant lists you is up to that assistant.
