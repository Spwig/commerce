---
title: Transformer les clients en membres
---

Un client devient membre de cinq manières différentes : vous lui accordez ce statut depuis la liste des clients, il s'inscrit lui-même à un niveau gratuit, il s'abonne à un plan d'un niveau payant, il accepte une invitation, ou il demande l'accès et vous l'appelez. Ce guide couvre en détail les trois premières méthodes et résume les autres, ainsi que la lecture du statut d'un membre.

## Accorder un statut de membre depuis l'administration

Accédez à **Clients > Tous les clients**, sélectionnez un ou plusieurs clients à l'aide des cases à cocher, choisissez **Convertir en membre** dans le menu déroulant **Action**, puis cliquez sur **Aller**.

![Convertir les clients en membres](/static/core/admin/img/help/managing-members/convert-to-member.webp)

Sur l'écran de confirmation, sélectionnez le **Niveau de membre** à accorder, puis cliquez sur **Accorder le statut de membre**. Quelques éléments à noter :

- **Les niveaux payants peuvent être accords en tant que "gratuits" (comp).** En choisissant un niveau payant, il est accorde directement, sans que le client n'ait à passer par la caisse ou un abonnement : cela est indiqué dans le sélecteur de niveau comme "accorder en tant que gratuit". Utilisez-le pour les abonnements promotionnels, les échantillons de presse ou les gestes de bonne volonté.
- **Les membres déjà actifs du niveau choisi sont ignorés.** Si vous sélectionnez un client qui possède déjà un statut de membre actif pour le niveau choisi, Spwig ne modifie pas son enregistrement, mais le laisse inchangé, sans le dupliquer ou le réinitialiser : vous verrez un résumé du nombre de membres accordés par rapport à ceux ignorés.
- **Accorder un autre niveau déplace le client vers ce niveau.** Si un client sélectionné appartient déjà à un autre niveau, cette action le déplace vers le niveau choisi.

Tout accord effectué de cette manière est enregistré dans le journal de surveillance de l'administration, y compris qui l'a accordé et à quelle date.

## Gestion autonome des abonnements

Les clients gèrent eux-mêmes leur abonnement à **Compte > Mon abonnement** (`/account/membership/`), accessible depuis leur tableau de bord une fois connectés.

- **Les niveaux gratuits** affichent un bouton **Rejoignez gratuitement**. En cliquant dessus, l'abonnement est activé immédiatement : pas d'étape de validation, pas de paiement.
- **Les niveaux gratuits nécessitant une validation** affichent un bouton **Demandez l'accès**. Après avoir cliqué dessus, le client voit **Demande en attente** jusqu'à ce que vous preniez une décision. Voir [Approuver les demandes d'abonnement](membership-requests).
- **Les niveaux payants** affichent un bouton **S'abonner**, qui envoie le client vers le produit lié au plan d'abonnement de ce niveau. Ils effectuent une souscription normale ; une fois que Spwig marque cet abonnement **Actif** (ou **Essai**), l'abonnement est accordé automatiquement : vous n'avez pas besoin de faire quoi que ce soit de votre côté.
- Si le client possède déjà un abonnement, la page affiche son niveau actuel et un badge **Plan en cours** au lieu d'un bouton d'inscription ou d'abonnement pour ce niveau.
- Les membres dont le niveau dispose d'un quota d'invitations et qui ont des invitations disponibles voient également une case **Invitez un ami**. Voir [Inviter des personnes à un niveau d'abonnement](membership-invitations).

## Invitations

Vous pouvez également inviter quelqu'un par courriel depuis **Abonnements > Invitations**. Ils reçoivent un lien à usage unique (valable pendant 14 jours) vers la page d'acceptation de **Compte > Mon abonnement**, et deviennent membre lorsqu'ils l'acceptent. Voir [Inviter des personnes à un niveau d'abonnement](membership-invitations).

## Comment les abonnements payants restent synchronisés avec les abonnements

Un abonnement payant est une copie de son statut d'abonnement lié :

- L'abonnement devient **Actif** ou entre en **Essai** → l'abonnement est accordé (ou réactivé) automatiquement.
- L'abonnement est **Annulé** ou **Expiré** → l'abonnement expire automatiquement.

Cette synchronisation s'exécute à chaque enregistrement du registre d'abonnement, donc il n'y a pas de démarche séparée pour "synchroniser" les abonnements : un abonnement annulé arrête immédiatement l'accès aux prix de membre et aux accès verrouillés dès que l'annulation prend effet.

## Comprendre le statut d'abonnement

Chaque abonnement (**Abonnements > Membres**, ou le lien **Membres** sur le tableau de bord) affiche l'un des cinq statuts suivants :

| Statut | Signification |
|---|---|
| **Libre** | Aucun niveau attribué — état par défaut du client |
| **En attente** | Réservé ; rien ne produit actuellement ce statut. Un client en attente d'approbation a une *demande* (voir **Adhésion > Demandes**), pas d'adhésion en attente. Ils deviennent **Actif** une fois que vous l'avez approuvé |
| **Actif** | L'adhésion est active — le client bénéficie des tarifs réservés aux membres et franchit toutes les étapes pour son niveau |
| **Expiré** | La date d'expiration de l'adhésion est passée, ou son abonnement lié s'est terminé |
| **Annulé** | L'adhésion a été explicitement annulée |

Seuls les abonnements **Actifs** (qui n'ont pas dépassé leur date d'expiration) comptent pour les tarifs réservés aux membres et les portes — un client avec un autre statut est traité exactement comme un non-membre.

## Conseils

- Utilisez **Convertir en membre** pour l'inscription en masse — par exemple, octroyez à vos clients les plus dépensiers un abonnement VIP gratuit en une fois en filtrant d'abord la liste des clients, puis en sélectionnant l'ensemble des résultats.
- Un abonnement payant gratuit fonctionne exactement comme un abonnement pour les tarifs et les portes — la seule différence est qu'il n'y a pas d'abonnement qui entraîne son expiration, donc il reste actif jusqu'à ce que vous le modifiiez.
- Dirigez les clients vers **Compte > Mon abonnement** dans vos e-mails d'onboarding ou vos bannières de site — c'est l'endroit où ils peuvent voir leur statut et rejoindre ou s'abonner sans avoir à vous contacter.
- Si un client dit que son prix de membre n'apparaît pas, vérifiez d'abord son statut sur **Adhésion > Membres** — un enregistrement en **Expiré** ou **Annulé** en est la cause la plus courante.
- Déléguer cette zone entière au personnel de support sans en faire un administrateur complet — accordez la catégorie de permission **Adhésion** sous **Rôles du personnel**.