---
slug: managing-members
title_i18n_key: Converting Customers to Members
category: promotions
component: membership
keywords:
  - convert to member
  - grant membership
  - add member
  - self serve membership
  - join membership
  - my membership
  - membership status
  - active member
  - cancel membership
  - comp membership
  - free membership
  - paid membership signup
url_patterns:
  - /admin/accounts/customerprofile/
  - /admin/membership/membership/
  - /account/membership/
  - /admin/membership/membershipinvitation/
  - /admin/membership/membershiprequest/
related:
  - membership-overview
  - membership-tiers
  - membership-invitations
  - membership-requests
  - managing-customer-accounts
  - staff-roles
published: true
---

A customer becomes a member in one of five ways: you grant it to them from the Customers list, they join a free tier themselves, they subscribe to a paid tier's plan, they accept an invitation, or they request access and you approve. This guide covers the first three in detail and summarises the others, plus how to read a membership's status.

## Granting a Membership From the Admin

Navigate to **Customers > All Customers**, select one or more customers using the checkboxes, choose **Convert to member** from the **Action** dropdown, and click **Go**.

![Convert customers to members](/static/core/admin/img/help/managing-members/convert-to-member.webp)

On the confirmation screen, choose the **Membership tier** to grant and click **Grant Membership**. A few things to know:

- **Paid tiers can be granted as a comp.** Choosing a paid tier here grants it directly, without the customer going through checkout or a subscription — it's flagged in the tier picker as "grants it as a comp." Use this for promotional memberships, press samples, or goodwill gestures.
- **Already-active members of the chosen tier are skipped.** If you select a customer who already holds an active membership in the tier you pick, Spwig leaves their record untouched rather than duplicating or resetting it — you'll see a summary of how many were granted versus skipped.
- **Granting a different tier moves the customer into it.** If a selected customer already belongs to a different tier, this action moves them into the newly chosen tier.

Every grant made this way is recorded in the admin audit log, including who granted it and when.

## Self-Serve Membership

Customers manage their own membership at **Account > My Membership** (`/account/membership/`), reachable from their account dashboard once they're logged in.

- **Free tiers** show a **Join Free** button. Clicking it activates the membership immediately — no approval step, no payment.
- **Free tiers that require approval** show a **Request access** button instead. After clicking it, the customer sees **Request pending** until you decide. See [Approving Membership Requests](membership-requests).
- **Paid tiers** show a **Subscribe** button, which takes the customer to the product tied to that tier's subscription plan. They complete a normal subscription checkout; once Spwig marks that subscription **Active** (or **Trial**), the membership is granted automatically — you don't need to do anything on your end.
- If the customer already holds a membership, the page shows their current tier and a **Current Plan** badge instead of a join/subscribe button for that tier.
- Members whose tier has an invite quota and who have invitations left also see an **Invite a friend** box. See [Inviting People to a Membership Tier](membership-invitations).

## Invitations

You can also invite someone by email from **Membership > Invitations**. They get a single-use link (valid for 14 days) to **Account > My Membership**'s accept page, and become a member when they accept. See [Inviting People to a Membership Tier](membership-invitations).

## How Paid Memberships Stay in Sync With Subscriptions

A paid tier's membership is a mirror of its linked subscription's status:

- The subscription becomes **Active** or enters a **Trial** → the membership is granted (or re-activated) automatically.
- The subscription is **Cancelled** or **Expired** → the membership expires automatically.

This reconciliation runs every time the subscription record is saved, so there's no separate step to "sync" memberships — a cancelled subscription stops unlocking member pricing and gated access as soon as the cancellation takes effect.

## Understanding Membership Status

Every membership (**Membership > Members**, or the **Members** link on the dashboard) shows one of five statuses:

| Status | Meaning |
|---|---|
| **Free** | No tier granted — the customer's default state |
| **Pending** | Reserved; nothing currently produces this status. A customer waiting for approval has a *request* (see **Membership > Requests**), not a pending membership. They become **Active** once you approve |
| **Active** | The membership is live — the customer gets member pricing and passes any gates for their tier |
| **Expired** | The membership's expiry date has passed, or its linked subscription ended |
| **Cancelled** | The membership was explicitly cancelled |

Only **Active** memberships (that haven't passed their expiry date) count toward member pricing and gates — a customer with any other status is treated exactly like a non-member.

## Tips

- Use **Convert to member** for bulk onboarding — for example, granting your existing top-spending customers a VIP comp membership all at once by filtering the Customers list first, then selecting all the results.
- A comped paid membership behaves identically to a subscribed one for pricing and gating purposes — the only difference is there's no subscription driving its expiry, so it stays active until you change it.
- Point customers to **Account > My Membership** in your own onboarding emails or site banners — it's the one place they can see their status and join or subscribe without contacting you.
- If a customer says their member price isn't showing, check their status on **Membership > Members** first — an **Expired** or **Cancelled** record is the most common cause.
- Delegate this whole area to support staff without making them full admins — grant the **Membership** permission category under **Staff Roles**.
