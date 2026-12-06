---
title: Aperçu des abonnements
---

Les abonnements vous permettent de gérer un club de membres sur votre magasin. Créez un ou plusieurs **niveaux** - par exemple, un niveau gratuit "Amis & Famille" ou un niveau payant "VIP" - et offrez aux clients de chaque niveau des prix plus bas, un accès exclusif à certains produits, ou les deux. Contrairement au programme de fidélité (que les clients accumulent en dépensant), un abonnement est **accordé** : par vous, par un enregistrement autonome, ou par l'abonnement à un plan payant.

![Tableau de bord des abonnements](/static/core/admin/img/help/membership-overview/membership-dashboard.webp)

## Où trouver les abonnements

Les abonnements disposent d'un groupe dédié dans la barre latérale de l'administration, avec six zones sous-jacentes :

| Élément de la barre latérale | À quoi sert-il |
|---|---|
| **Abonnements** (le groupe lui-même) | Ouvre le tableau de bord - aperçu rapide de votre programme d'abonnements |
| **Membres** | La liste de chaque client ayant jamais eu un abonnement, et leur statut actuel |
| **Niveaux** | Créez et configurez les niveaux auxquels les clients peuvent appartenir |
| **Prix des membres** | Des prix explicites par produit pour les niveaux utilisant une liste de prix au lieu d'une remise en pourcentage |
| **Portes des produits** | Des règles par produit sur ce que les non-membres peuvent voir ou acheter |
| **Invitations** | Invitez des personnes dans un niveau par courriel, et voyez les invitations que vos membres ont envoyées |
| **Demandes** | File d'attente d'approbation pour les clients ayant demandé à rejoindre un niveau nécessitant une approbation |
| 
Cliquez sur **Abonnements** dans la barre latérale pour accéder au tableau de bord ci-dessus. Les quatre cartes statistiques affichent votre nombre total de membres, combien sont actuellement **Actifs**, combien sont **En attente**, et combien de niveaux vous avez activés. En dessous, la section **Niveaux** liste chaque niveau avec son mode de tarification et le nombre de membres, et **Nouveaux membres** montre les dernières attributions avec leur statut. Les boutons **Nouveau niveau** et **Tous les membres** en haut sont des raccourcis vers les deux listes d'administrateurs que vous utiliserez le plus.

## Comment un niveau est-il choisi

Un client ne peut appartenir qu'à un seul abonnement à la fois, mais vos niveaux sont indépendants - vous pouvez avoir un niveau gratuit et plusieurs niveaux payants. Chaque niveau a une **Note** : si vous concevez un scénario où un client pourrait prétendre à plus d'un niveau, le niveau avec la note la plus élevée est celui que Spwig considère comme autoritaire. En pratique, puisqu'un client ne possède qu'un seul enregistrement d'abonnement, la note n'a d'importance que pour votre planification - attribuez le niveau le plus exclusif et le plus élevé à la note la plus élevée.

L'effet d'un abonnement sur les prix et la visibilité n'est jamais basé sur un indicateur "est un membre" stocké - Spwig vérifie toujours le registre en temps réel (son statut et sa date d'expiration, et l'abonnement lié pour les niveaux payants) au moment où un prix est affiché ou une commande est tentée. Cela signifie qu'un abonnement expiré ou un abonnement annulé arrête immédiatement l'accès aux prix des membres, sans laisser de reste à nettoyer.

## Les quatre choses qu'un programme d'abonnements gère

1. **Prix** - les membres paient moins que le prix public. Consultez [Configuration des niveaux d'abonnement](membership-tiers) pour savoir comment configurer cela par niveau, et [Prix réservés aux membres](member-pricing) pour savoir comment la remise est calculée et facturée.
2. **Visibilité et accès aux achats** - vous pouvez cacher un prix, bloquer un achat, ou cacher un produit entièrement des non-membres. Consultez [Portes réservées aux membres](membership-gates).
3. **Qui devient un membre** - vous l'attribuez depuis la liste des clients, le client s'inscrit lui-même, vous ou vos membres envoyez une invitation, ou le client demande à rejoindre et vous l'appelez. Consultez [Conversion des clients en membres](managing-members), [Inviter des personnes à un niveau d'abonnement](membership-invitations) et [Approbation des demandes d'abonnement](membership-requests).
4. **Abonnement payant via un abonnement** - un niveau peut être vendu en tant que plan d'abonnement récurrent, avec l'abonnement accordé et révoqué automatiquement en fonction du statut de l'abonnement.

## Conseils

Conservez tous les formats markdown, les chemins d'images, les blocs de code et les termes techniques.

- Commencez par un niveau gratuit avant de créer des niveaux payants — c'est la façon la plus rapide de vérifier que vos choix de tarification et de restriction correspondent aux attentes d'un véritable client avant tout échange d'argent.
- Vous souhaitez un club sélectif ?

Cochez **Exige une approbation pour rejoindre** sur un niveau et examinez les demandes sous **Adhésion > Demandes**, ou invitez directement des personnes sous **Adhésion > Invitations**.
- La désactivation d'un niveau (en décochant **Activé**) est réversible et cesse immédiatement d'octroyer sa remise ou ses restrictions — utilisez-la pour mettre un niveau en pause sans supprimer son historique.
- Si vous exploitez également le programme de points de fidélité, le champ facultatif **Niveau de fidélité lié** sur un niveau d'adhésion n'est qu'une référence croisée pour vos propres enregistrements ; il ne synchronise pas automatiquement les points ou le statut.
- Accordez l'accès à cette zone entière à des membres du personnel spécifiques via **Rôles du personnel**, sous la catégorie de permission **Adhésion**, sans en faire des administrateurs complets.