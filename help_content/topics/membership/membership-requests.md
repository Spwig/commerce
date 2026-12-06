---
slug: membership-requests
title_i18n_key: Approving Membership Requests
category: promotions
component: membership
keywords:
  - membership request
  - request access
  - approve membership
  - reject membership
  - membership approval
  - requires approval to join
  - pending request
  - approval queue
  - application to join
  - vet members
  - request pending
  - approve selected requests
url_patterns:
  - /admin/membership/membershiprequest/
  - /admin/membership/membershiptier/
  - /account/membership/
related:
  - membership-overview
  - membership-tiers
  - membership-invitations
  - managing-members
  - staff-roles
published: true
---

Some tiers work best when you choose who gets in: a trade programme for verified businesses, a founders' club, or a members area you want to keep selective. Mark a tier as **Requires approval to join**, and customers ask for access instead of joining on the spot. You then review each request.

## Turning on Approval for a Tier

![Joining and invites section of the tier form](/static/core/admin/img/help/membership-tiers/membership-tier-form.webp)

1. Go to **Membership > Tiers** and open the tier (or add a new one).
2. In the **Joining & invites** section, tick **Requires approval to join**.
3. Click **Save**.

How a customer joins each kind of tier:

| Tier setup | What the customer sees on My Membership |
|---|---|
| Free, no approval | **Join Free**, which makes them a member immediately |
| Free, **Requires approval to join** | **Request access**, which goes to your queue |
| Paid | **Subscribe**, which takes them to the subscription checkout |

> **Note:** Paid tiers are joined by subscribing, so **Requires approval to join** only affects free tiers. Tiers that are not enabled are not shown to customers.

## What Customers Do

On **Account > My Membership**, the customer clicks **Request access** on the tier. The button then changes to a **Request pending** badge, and they cannot file a second request for the same tier while the first is waiting. They are not a member, and get no member pricing or access, until you approve.

## Reviewing Requests

![Requests queue](/static/core/admin/img/help/membership-requests/requests-queue.webp)

Open **Membership > Requests**. Each row shows the customer, the tier, the status (**Pending**, **Approved** or **Rejected**), when it was filed, and who reviewed it. Filter by **Status** to see only **Pending** requests, or by tier if you run several. You can search by the customer's username or email.

1. Tick the requests you want to decide on.
2. Choose an action from the **Action** dropdown:
   - **Approve selected requests (grants membership)** makes each customer a member of the tier and emails them to say so.
   - **Reject selected requests** declines them and emails the customer a decline notice.
3. Click **Go**. A message tells you how many requests were approved or rejected.

Only **Pending** requests are processed. If you select a request that has already been decided, it is left unchanged, so two staff members reviewing at once will not double-process anything. The **Reviewed by** and **Reviewed at** columns record who decided and when.

> **Note:** You need permission to change memberships to approve or reject. If you do not see the actions, ask the store owner to give your role access under **Staff Roles > Membership** (see [Staff Roles](staff-roles)).

## Requests That Come From Invitations

When a member invites a friend into a tier that requires approval (or when **Member invites require approval** is ticked), the friend's acceptance also lands in this queue as a pending request. The note on it reads "Accepted a member invitation." Approve it in exactly the same way. See [Inviting People to a Membership Tier](membership-invitations).

## Tips

- Check the queue regularly. Customers only see a **Request pending** badge until you decide, so a quick turnaround makes a good first impression. The **Requests** item in the **Membership** sidebar group takes you straight there.
- Filter the list to **Pending** first, then select all and review the rest at a glance.
- Rejecting does not block the customer permanently. They can see **Request access** again afterwards and ask again, so let them know separately if there is a reason they should not.
- If you want to let a particular person in without any request, use **Convert to member** on the Customers list (see [Converting Customers to Members](managing-members)), or send an [invitation](membership-invitations).
- Approvals and rejections are recorded in the admin audit log.
