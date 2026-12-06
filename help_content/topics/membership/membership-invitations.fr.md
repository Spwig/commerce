---
title: Inviter des personnes vers une tranche de membre
---

Une invitation vous permet à vous ou à vos membres d'ajouter une personne spécifique à une tranche de membre par courriel. C'est le meilleur moyen de créer un cercle exclusif, comme un club VIP dont l'accès n'est possible que si l'on est invité. La personne reçoit un courriel contenant un lien personnel, se connecte à son compte, puis accepte l'invitation.

## Comment fonctionnent les invitations

![Liste des invitations](/static/core/admin/img/help/membership-invitations/invitations-list.webp)

- Chaque invitation est liée à un **adresse e-mail** et une **tranche**.
- Le courriel contient un **lien à usage unique** qui **expire après 14 jours**.
- Le lien ne fonctionne que pour le compte qui utilise la **même adresse e-mail** que celle à laquelle l'invitation a été envoyée. Si quelqu'un transfère le courriel, la personne qui le reçoit ne peut pas réclamer l'invitation à moins de se connecter avec l'adresse invitée.
- Une fois acceptée, une invitation ne peut plus être utilisée.

## Envoi d'une invitation depuis l'administration

![Formulaire de nouvelle invitation](/static/core/admin/img/help/membership-invitations/new-invitation-form.webp)

1. Accédez à **Membres > Invitations** et cliquez sur **Ajouter une invitation de membre**.
2. Saisissez l'**email** de la personne. Les **prénom** et **nom** sont facultatifs, mais un prénom rend le courriel plus personnel.
3. Choisissez la **tranche** à laquelle la personne est invitée.
4. Cliquez sur **Enregistrer**.

Spwig crée l'invitation et envoie le lien par courriel immédiatement, vous verrez une confirmation, "L'invitation a été envoyée à ...". Si le courriel ne peut pas être mis en file d'attente, vous verrez une alerte à la place. Dans ce cas, vérifiez vos paramètres de courriel avant de réessayer.

La liste des **Invitations** affiche l'e-mail, la tranche, la source (**Administrateur** ou **Membre**), si elle a été acceptée, et sa date d'expiration. Utilisez les filtres pour trouver les invitations acceptées, ou pour n'afficher que celles envoyées par des membres. Ouvrez une invitation pour voir qui l'a envoyée, quand elle a été acceptée, et sa date d'expiration. Ces détails sont en lecture seule.

> **Remarque :** Une invitation envoyée par un administrateur compte comme une approbation. Même si la tranche est définie sur **Exige une approbation pour rejoindre**, l'invité devient membre dès qu'il accepte. Inviter quelqu'un vers une tranche payante lui est octroyé directement sans abonnement, de la même manière qu'un comp (voir [Converting Customers to Members](managing-members)).

## Autoriser les membres à inviter d'autres personnes

Vous pouvez permettre à vos membres d'inviter leurs amis. Ouvrez la tranche (**Membres > Tranches**) et, dans la section **Rejoindre & invitations**, définissez **Quota d'invitation des membres** sur le nombre d'invitations qu'un membre de cette tranche peut avoir en même temps. La valeur par défaut de `0` désactive les invitations des membres pour cette tranche.

- Une invitation compte contre le quota d'un membre jusqu'à ce qu'elle soit **acceptée** ou **expirée**. Après cela, le membre récupère cette invitation et peut en envoyer une autre.
- Un membre ne peut inviter que des personnes dans sa propre tranche.
- Seuls les membres ayant une adhésion active peuvent envoyer des invitations.

Les membres envoient des invitations depuis **Compte > Mon adhésion**. S'ils ont des invitations disponibles, une case **Inviter un ami** s'affiche, leur indiquant combien il en reste. Ils tapent l'e-mail de leur ami et cliquent sur **Envoyer l'invitation**.

### Les invitations des membres ont-elles besoin de votre approbation ?

Dans la même section **Rejoindre & invitations**, cochez **Les invitations des membres nécessitent une approbation** si vous souhaitez examiner les amis avant leur entrée. Lorsque l'ami invité accepte, il ne devient pas membre immédiatement. À la place, son acceptation apparaît dans votre [file d'attente d'approbation](membership-requests) pour que vous puissiez l'approver ou le rejeter. Sans ce paramétrage, une invitation d'un membre accorde la membre dès qu'elle est acceptée. La seule exception est une tranche définie sur **Exige une approbation pour rejoindre**, où les invitations provenant des membres y sont également envoyées.

## Ce que l'invité voit

1.

Ils ouvrent le lien dans le courriel.

S'ils ne sont pas connectés, ils se connectent d'abord à leur compte (ou en créent un avec l'adresse e-mail invitée).
2.

Une page indique "Vous êtes invité" et nomme la tranche.

Ils cliquent sur **Accepter l'invitation**, ou **Plus tard** pour la laisser pour plus tard.
3.

Ils voient un message de bienvenue, ou « Votre adhésion est en attente d'approbation » si l'invitation nécessite votre approbation.

Si le lien a expiré ou a déjà été utilisé, l'invité voit « Cette invitation n'est plus valide ». S'ils sont connectés avec une autre adresse e-mail, la page leur demande de se connecter avec l'adresse à laquelle l'invitation a été envoyée.

Un invité qui est déjà un membre actif du même niveau (ou d'un niveau supérieur) n'est pas rétrogradé. L'invitation est simplement marquée comme utilisée.

## Conseils

- Les invitations expirent après 14 jours. Si quelqu'un a manqué la sienne, envoyez-en une nouvelle depuis **Adhésions > Invitations**.
- Demandez aux invités de se connecter avec la même adresse e-mail que celle que vous avez invitée. La plupart des rapports « cette invitation ne fonctionne pas » proviennent d'une incohérence avec l'adresse de leur compte.
- Vérifiez que votre boutique peut envoyer des e-mails avant d'inviter des personnes (voir les paramètres de votre compte e-mail). Sans cela, les invitations administrateur ne peuvent pas être livrées.
- Une petite quota de membres (par exemple 3 invitations) donne à votre adhésion un sentiment d'exclusivité et permet de garder la communauté gérable.
- Chaque invitation envoyée ou acceptée est enregistrée dans le journal d'audit de l'administrateur.