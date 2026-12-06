---
title: メンバーシップティアへの招待
---

招待機能を使用すると、あなた（またはあなたのメンバー）が特定の人物をメール経由でメンバーシップティアに招待できます。これは、招待された人だけが参加できるVIPクラブのような排他的なコミュニティを構築する最適な方法です。招待された人物は、個人用リンク付きのメールを受け取り、アカウントにサインインして招待を承諾します。

## 招待の仕組み

![招待一覧](/static/core/admin/img/help/membership-invitations/invitations-list.webp)

- 各招待は1つの**メールアドレス**と1つの**ティア**に紐付けられます。
- メールには**1回限り使用可能なリンク**が含まれており、**14日後に期限切れ**になります。
- リンクは、招待が送信された**同じメールアドレス**を使用するアカウントでのみ機能します。メールが転送された場合、受信者が招待されたアドレスでサインインしない限り、招待を引き受けることはできません。
- 一度承諾された招待は、再度使用できません。

## 管理画面から招待を送信する

![新規招待フォーム](/static/core/admin/img/help/membership-invitations/new-invitation-form.webp)

1. **メンバーシップ > 招待** に移動し、**メンバーシップ招待を追加** をクリックします。
2. 相手の**メールアドレス**を入力します。**名**と**姓**は任意ですが、名を入力するとメールがよりパーソナルな印象になります。
3. 招待する**ティア**を選択します。
4. **保存** をクリックします。

Spwigは招待を作成し、すぐにリンクをメールで送信します。その後、「招待を ... に送信しました」という確認メッセージが表示されます。メールのキューに入れられない場合は、代わりに警告が表示されます。その場合は、再試行する前にメール設定を確認してください。

**招待**一覧には、各招待のメールアドレス、ティア、送信元（**管理者**または**メンバー**）、承諾の有無、期限が表示されます。フィルターを使用して、承諾済みの招待を検索したり、メンバーが送信した招待のみを表示したりできます。招待を開くと、送信者、承諾日時、期限を確認できます。これらの詳細は読み取り専用です。

> **注:** 管理者が送信した招待は承認とみなされます。

Even if the tier is set to **Requires approval to join**, the invitee becomes a member as soon as they accept.

Inviting someone to a paid tier grants it directly without a subscription, in the same way as a comp (see [Converting Customers to Members](managing-members)).

## Letting Members Invite Others

You can let your members invite their friends. Open the tier (**Membership > Tiers**) and, in the **Joining & invites** section, set **Member invite quota** to the number of invitations each member of that tier may have outstanding at once. The default of `0` turns member invites off for that tier.

- An invitation counts against a member's quota until it is **accepted** or **expires**. After that, the member gets that invitation back and can send another.
- A member can only invite people into **their own tier**.
- Only members with an active membership can send invitations.

Members send invitations from **Account > My Membership**. If they have invitations left, an **Invite a friend** box appears, telling them how many remain. They type their friend's email and click **Send invitation**.

### Should Member Invites Need Your Approval?

In the same **Joining & invites** section, tick **Member invites require approval** if you want to review friends before they get in. When the invited friend accepts, they don't become a member straight away. Instead their acceptance appears in your [approval queue](membership-requests) for you to approve or reject. Without this setting, a member's invitation grants membership as soon as it is accepted. The only exception is a tier set to **Requires approval to join**, where member-sourced invitations also go to the queue.

## What the Invitee Sees

1.

They open the link in the email.

If they are not signed in, they sign in to their account first (or create one with the invited email address).
2.

A page says "You're invited" and names the tier.

They click **Accept invitation**, or **Not now** to leave it for later.
3.

ウェルカムメッセージが表示されます。招待が承認を必要とする場合は、「メンバーシップの承認が保留中です」と表示されます。

リンクが期限切れになっているか、すでに使用済みの場合は、招待されたユーザーには「この招待は無効になりました」と表示されます。別のメールアドレスでサインインしている場合、ページは招待が送信されたアドレスでサインインするよう求めます。

すでに同じティア（またはより上位のティア）のアクティブメンバーである招待されたユーザーは、ティアが引き下げられることはありません。招待は単に使用済みとしてマークされます。

## ヒント

- 招待は14日後に期限切れになります。期限を過ぎた場合は、**メンバーシップ > 招待** から新しい招待を送信してください。
- 招待されたユーザーには、招待に使用した同じメールアドレスでサインインするよう依頼してください。「この招待が機能しない」という報告の多くは、アカウントのアドレスとの不一致が原因です。
- 人を招待する前に、ストアがメールを送信できることを確認してください（メールアカウント設定を参照）。これがないと、管理者からの招待を配信できません。
- 小さなメンバークォータ（例：3件の招待）を設定することで、メンバーシップの特別感を高め、コミュニティの管理を容易に保つことができます。
- 送信または承認されたすべての招待は、管理者の監査ログに記録されます。