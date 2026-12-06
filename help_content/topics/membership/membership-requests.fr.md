---
title: Approbation des demandes de membre
---

Certaines catégories fonctionnent mieux lorsque vous choisissez qui y accède : un programme de commerce pour les entreprises vérifiées, un club de fondateurs, ou une zone de membres que vous souhaitez garder sélective. Marquez une catégorie comme **Requiert une approbation pour rejoindre**, et les clients demandent l'accès au lieu de s'inscrire sur place. Vous examinez ensuite chaque demande.

## Activation de l'approbation pour une catégorie

![Section d'inscription et d'invitations du formulaire de catégorie](/static/core/admin/img/help/membership-tiers/membership-tier-form.webp)

1. Accédez à **Abonnements > Catégories** et ouvrez la catégorie (ou ajoutez-en une nouvelle).
2. Dans la section **Inscription et invitations**, cochez **Requiert une approbation pour rejoindre**.
3. Cliquez sur **Enregistrer**.

Comment un client rejoint chaque type de catégorie :

| Configuration de la catégorie | Ce que le client voit sur Mon abonnement |
|---|---|
| Gratuit, pas d'approbation | **Rejoignez gratuitement**, ce qui le rend membre immédiatement |
| Gratuit, **Requiert une approbation pour rejoindre** | **Demandez l'accès**, ce qui est envoyé dans votre file d'attente |
| Payant | **Souscrivez**, ce qui vous amène à la caisse de souscription |

> **Remarque :** Les catégories payantes sont rejointes en souscrivant, donc **Requiert une approbation pour rejoindre** n'affecte que les catégories gratuites. Les catégories non activées ne sont pas affichées aux clients.

## Ce que les clients font

Sur **Compte > Mon abonnement**, le client clique sur **Demandez l'accès** pour la catégorie. Le bouton devient alors un badge **Demande en attente**, et ils ne peuvent pas soumettre une deuxième demande pour la même catégorie tant que la première est en attente. Ils ne sont pas membres, et n'ont pas de tarifs de membre ou d'accès, jusqu'à ce que vous les approuviez.

## Examen des demandes

![File d'attente des demandes](/static/core/admin/img/help/membership-requests/requests-queue.webp)

Ouvrez **Abonnements > Demandes**. Chaque ligne affiche le client, la catégorie, le statut (**En attente**, **Approuvé** ou **Rejeté**), la date à laquelle elle a été soumise, et qui l'a examinée. Filtrez par **Statut** pour n'afficher que les **En attente**, ou par catégorie si vous en gérez plusieurs. Vous pouvez chercher par le nom d'utilisateur ou l'e-mail du client.

1. Cochez les demandes que vous souhaitez traiter.
2. Choisissez une action dans le menu déroulant **Action** : 
   - **Approuver les demandes sélectionnées (accordez l'accès)** rend chaque client membre de la catégorie et lui envoie un e-mail pour l'informer.
   - **Rejeter les demandes sélectionnées** les refuse et envoie un e-mail de refus au client.
3. Cliquez sur **Go**. Un message vous indique combien de demandes ont été approuvées ou rejetées.

Seules les demandes **En attente** sont traitées. Si vous sélectionnez une demande déjà traitée, elle reste inchangée, donc deux employés examinant en même temps ne traiteront pas deux fois la même chose. Les colonnes **Approuvé par** et **Approuvé le** enregistrent qui a décidé et à quelle date.

> **Remarque :** Vous avez besoin d'une permission pour modifier les abonnements pour approuver ou rejeter. Si vous ne voyez pas les actions, demandez au propriétaire du magasin de donner à votre rôle un accès sous **Rôles du personnel > Abonnements** (voir [Rôles du personnel](staff-roles)).

## Demandes provenant d'invitations

Lorsqu'un membre invite un ami dans une catégorie nécessitant une approbation (ou lorsqu'**Les invitations de membres nécessitent une approbation** est cochée), l'acceptation de l'ami atterrit également dans cette file d'attente en tant que demande en attente. La note y est "A accepté une invitation de membre." Approuvez-la de la même manière. Voir [Inviter quelqu'un à rejoindre une catégorie d'abonnement](membership-invitations).

## Conseils

- Vérifiez régulièrement la file d'attente. Les clients ne voient qu'un badge **Demande en attente** jusqu'à ce que vous prenez une décision, donc une réponse rapide crée une bonne première impression. L'élément **Demandes** dans le groupe de barre latérale **Abonnements** vous y amène directement.
- Filtrez d'abord la liste sur **En attente**, puis sélectionnez l'ensemble et examinez le reste d'un coup d'œil.
- Le rejet n'empêche pas le client de manière permanente. Ils peuvent voir à nouveau **Demandez l'accès** et demander à nouveau, donc dites-leur séparément s'il y a une raison pour laquelle ils ne devraient pas le faire.
- Si vous souhaitez laisser entrer une personne particulière sans demande, utilisez **Convertir en membre** sur la liste des clients (voir [Transformer les clients en membres](managing-members)), ou envoyez une [invitation](membership-invitations).
- Les approuvations et rejets sont enregistrés dans le journal de surveillance de l'administration.

Souvenez-vous : préservez tous les formats markdown, les chemins d'images, les blocs de code et les termes techniques exactement comme indiqué dans les règles de préservation.