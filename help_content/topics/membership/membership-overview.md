---
slug: membership-overview
title_i18n_key: Membership Overview
category: promotions
component: membership
keywords:
  - membership
  - members club
  - membership tiers
  - member pricing
  - VIP program
  - paid membership
  - members only
  - membership dashboard
  - customer tiers
  - loyalty vs membership
  - members only pricing
  - exclusive access
url_patterns:
  - /admin/membership/
  - /admin/membership/membershiptier/
  - /admin/membership/membership/
  - /admin/membership/membershipinvitation/
  - /admin/membership/membershiprequest/
related:
  - membership-tiers
  - membership-gates
  - managing-members
  - membership-invitations
  - membership-requests
published: true
---

Membership lets you run a members club on top of your store. Create one or more **tiers** — such as a free "Friends & Family" tier or a paid "VIP" tier — and give the customers in each tier lower prices, exclusive access to certain products, or both. Unlike the loyalty program (which customers earn into by spending), a membership is **granted**: by you, by a self-serve signup, or by subscribing to a paid plan.

![Membership dashboard](/static/core/admin/img/help/membership-overview/membership-dashboard.webp)

## Where to Find Membership

Membership has its own group in the admin sidebar, with six areas underneath it:

| Sidebar item | What it's for |
|---|---|
| **Membership** (the group itself) | Opens the dashboard — an at-a-glance view of your membership program |
| **Members** | The list of every customer who has ever held a membership, and their current status |
| **Tiers** | Create and configure the tiers customers can belong to |
| **Member Prices** | Explicit per-product prices for tiers that use a price list instead of a percentage discount |
| **Product Gates** | Per-product rules for what non-members can see or buy |
| **Invitations** | Invite people into a tier by email, and see invitations your members have sent |
| **Requests** | The approval queue for customers who asked to join a tier that requires approval |

Click **Membership** in the sidebar to land on the dashboard shown above. The four stat cards show your total member count, how many are currently **Active**, how many are **Pending**, and how many tiers you have enabled. Below that, the **Tiers** section lists each tier with its pricing mode and member count, and **Recent Members** shows the latest grants with their status. The **New Tier** and **All Members** buttons at the top are shortcuts into the two admin lists you'll use most.

## How a Tier Is Chosen

A customer can only belong to one membership at a time, but your tiers themselves are independent — you might have a free tier and several paid ones. Each tier has a **Rank**: if you ever design a scenario where a customer could qualify for more than one tier, the tier with the higher rank is the one Spwig treats as authoritative. In practice, since a customer holds a single membership record, rank mostly matters for your own planning — give your best, most exclusive tier the highest rank number.

A membership's effect on pricing and visibility is never based on a stored "is a member" flag — Spwig always re-checks the live record (its status and expiry date, and the linked subscription for paid tiers) at the moment a price is shown or a purchase is attempted. That means a lapsed subscription or a cancelled membership stops unlocking member pricing immediately, with nothing left over to clean up.

## The Four Things a Membership Program Controls

1. **Pricing** — members can pay less than the public price. See [Setting Up Membership Tiers](membership-tiers) for how to configure this per tier, and [Members-Only Pricing](member-pricing) for how the discount is actually calculated and charged.
2. **Visibility and purchase access** — you can hide a price, block a purchase, or hide a product entirely from non-members. See [Members-Only Gates](membership-gates).
3. **Who becomes a member** — you grant it from the Customers list, the customer joins themselves, you or your members send an invitation, or the customer asks to join and you approve. See [Converting Customers to Members](managing-members), [Inviting People to a Membership Tier](membership-invitations) and [Approving Membership Requests](membership-requests).
4. **Paid membership via subscription** — a tier can be sold as a recurring subscription plan, with the membership granted and revoked automatically as the subscription's status changes.

## Tips

- Start with one free tier before building out paid ones — it's the fastest way to confirm your pricing and gating choices look right to a real customer before any money changes hands.
- Want a selective club? Tick **Requires approval to join** on a tier and review applicants under **Membership > Requests**, or invite people directly under **Membership > Invitations**.
- Disabling a tier (unchecking **Enabled**) is reversible and immediately stops it from granting its discount or gates — use it to pause a tier without deleting its history.
- If you also run the loyalty points program, the optional **Linked loyalty tier** field on a membership tier is just a cross-reference for your own records; it doesn't sync points or status automatically.
- Grant access to this whole area to specific staff members via **Staff Roles**, under the **Membership** permission category, without making them full admins.
