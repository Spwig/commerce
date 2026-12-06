---
slug: membership-invitations
title_i18n_key: Inviting People to a Membership Tier
category: promotions
component: membership
keywords:
  - membership invitation
  - invite to membership
  - invite a member
  - member invite quota
  - invite a friend
  - invitation link
  - invitation email
  - member to member invite
  - accept invitation
  - invite expired
  - refer a friend
  - exclusive membership
url_patterns:
  - /admin/membership/membershipinvitation/
  - /admin/membership/membershipinvitation/add/
  - /account/membership/
related:
  - membership-overview
  - membership-tiers
  - membership-requests
  - managing-members
published: true
---

An invitation lets you (or your members) bring a specific person into a membership tier by email. It is the best way to build an exclusive circle, such as a VIP club that people can only join if they are asked. The person receives an email with a personal link, signs in to their account, and accepts.

## How Invitations Work

![Invitations list](/static/core/admin/img/help/membership-invitations/invitations-list.webp)

- Each invitation is tied to one **email address** and one **tier**.
- The email contains a **single-use link** that **expires after 14 days**.
- The link only works for the account that uses the **same email address** the invitation was sent to. If someone forwards the email, the person who receives it cannot claim the invitation unless they sign in with the invited address.
- Once accepted, an invitation cannot be used again.

## Sending an Invitation From the Admin

![New invitation form](/static/core/admin/img/help/membership-invitations/new-invitation-form.webp)

1. Go to **Membership > Invitations** and click **Add Membership Invitation**.
2. Enter the person's **Email**. **First name** and **Last name** are optional, but a first name makes the email feel more personal.
3. Choose the **Tier** they are invited to.
4. Click **Save**.

Spwig creates the invitation and emails the link straight away, and you will see a confirmation, "Invitation sent to ...". If the email cannot be queued, you will see a warning instead. In that case, check your email settings before trying again.

The **Invitations** list shows each invitation's email, tier, source (**Admin** or **Member**), whether it has been accepted, and when it expires. Use the filters to find accepted invitations, or to see only those sent by members. Open an invitation to see who sent it, when it was accepted, and its expiry date. These details are read-only.

> **Note:** An invitation sent by an admin counts as approval. Even if the tier is set to **Requires approval to join**, the invitee becomes a member as soon as they accept. Inviting someone to a paid tier grants it directly without a subscription, in the same way as a comp (see [Converting Customers to Members](managing-members)).

## Letting Members Invite Others

You can let your members invite their friends. Open the tier (**Membership > Tiers**) and, in the **Joining & invites** section, set **Member invite quota** to the number of invitations each member of that tier may have outstanding at once. The default of `0` turns member invites off for that tier.

- An invitation counts against a member's quota until it is **accepted** or **expires**. After that, the member gets that invitation back and can send another.
- A member can only invite people into **their own tier**.
- Only members with an active membership can send invitations.

Members send invitations from **Account > My Membership**. If they have invitations left, an **Invite a friend** box appears, telling them how many remain. They type their friend's email and click **Send invitation**.

### Should Member Invites Need Your Approval?

In the same **Joining & invites** section, tick **Member invites require approval** if you want to review friends before they get in. When the invited friend accepts, they don't become a member straight away. Instead their acceptance appears in your [approval queue](membership-requests) for you to approve or reject. Without this setting, a member's invitation grants membership as soon as it is accepted. The only exception is a tier set to **Requires approval to join**, where member-sourced invitations also go to the queue.

## What the Invitee Sees

1. They open the link in the email. If they are not signed in, they sign in to their account first (or create one with the invited email address).
2. A page says "You're invited" and names the tier. They click **Accept invitation**, or **Not now** to leave it for later.
3. They see a welcome message, or "Your membership is pending approval" if the invitation needs your approval.

If the link has expired or was already used, the invitee sees "This invitation is no longer valid". If they are signed in with a different email address, the page asks them to sign in with the address the invitation was sent to.

An invitee who is already an active member of the same tier (or a higher-ranked one) is not downgraded. The invitation is simply marked as used.

## Tips

- Invitations expire after 14 days. If someone missed theirs, send a new one from **Membership > Invitations**.
- Ask invitees to sign in with the same email address you invited. Most "this invitation doesn't work" reports come from a mismatch with the address on their account.
- Check that your store can send email before inviting people (see your email account settings). Without it, admin invitations cannot be delivered.
- A small member quota (such as 3 invitations) makes your membership feel exclusive and keeps the community manageable.
- Every invitation sent or accepted is recorded in the admin audit log.
