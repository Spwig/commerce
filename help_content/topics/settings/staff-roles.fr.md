---
title: Rôles et autorisations du personnel
---

Les rôles du personnel vous permettent de contrôler exactement ce que chaque membre de l'équipe peut voir et faire, à la fois dans le panneau d'administration et dans le terminal de point de vente. Définissez des rôles avec des autorisations spécifiques, puis attribuez-les aux membres du personnel. Un utilisateur peut occuper plusieurs rôles, et ses autorisations effectives sont la combinaison de tous les rôles attribués.

![Rôles du personnel](/static/core/admin/img/help/staff-roles/role-list.webp)

## Comment ça marche

1. Vous créez des **rôles** qui définissent un ensemble d'autorisations (par exemple, « Gestionnaire de commandes », « Caissier »)
2. Chaque rôle contrôle deux types d'accès : les **autorisations du panneau d'administration** et les **autorisations du point de vente**
3. Vous **attribuez des rôles** aux membres du personnel depuis leur page de profil
4. Les autorisations effectives d'un membre du personnel sont l'**union** de tous ses rôles : si un rôle accorde l'accès, l'utilisateur en bénéficie
5. Les autorisations sont **mises en cache** pour des raisons de performance et sont automatiquement actualisées lorsqu'un rôle change

## Rôles prédéfinis

Spwig inclut 7 rôles intégrés qui couvrent les structures d'équipe les plus courantes. Ces rôles ne peuvent pas être supprimés, mais vous pouvez créer des rôles personnalisés pour des besoins plus spécifiques.

| Rôle | Accès | Description |
|------|--------|-------------|
| **Propriétaire de magasin** | Administration + Point de vente | Accès complet à tout. Pour l'administrateur principal du magasin. |
| **Gérant de magasin** | Administration + Point de vente | Opérations quotidiennes - accès complet aux produits, commandes, clients, marketing et recherche. Accès en lecture seule pour la conception, le courrier électronique, les paiements et les paramètres. |
| **Éditeur de contenu** | Administration | Gère les pages, les articles de blog, la conception et les médias. Accès en lecture seule pour les produits. |
| **Gestionnaire de commandes** | Administration | Gère les commandes, l'expédition, les retours et le service client. Accès en lecture seule pour les produits. |
| **Responsable marketing** | Administration | Gère les promotions, les bons, les affiliés, les programmes de fidélité et de recommandation. Accès en lecture seule pour les produits, les clients et les médias. |
| **Caissier** | Uniquement point de vente | Personnel du point de vente de première ligne. Peut traiter les ventes et vérifier les soldes des cartes-cadeaux. Aucun rabais, remboursement ou gestion de trésorerie. |
| **Caissier expérimenté** | Uniquement point de vente | Personnel du point de vente expérimenté. Peut traiter les remboursements, appliquer des rabais (jusqu'à 25 %), gérer l'argent comptant et fermer les tournées. |

## Créer un rôle personnalisé

Accédez à **Paramètres > Rôles du personnel** et cliquez sur **Ajouter un rôle**.

### Paramètres généraux

| Paramètre | Description |
|---------|-------------|
| **Nom affiché** | Le nom du rôle affiché dans l'administration (par exemple, « Personnel entrepôt ») |
| **Description** | Une brève explication de ce à quoi ce rôle sert |
| **Ordre de tri** | Contrôle l-ordre d'affichage dans la liste des rôles |
| **Icône** | Choisissez parmi 20 icônes pour identifier visuellement le rôle |
| **Couleur de badge** | Couleur utilisée pour les badges de rôle (Bleu, Vert, Orange, Rouge, Turquoise, Gris) |
| **Panneau d'administration** | Activez ou désactivez si ce rôle accorde l'accès au backend administratif |
| **Points de vente** | Activez ou désactivez si ce rôle accorde l'accès aux terminaux de point de vente |

### Catégories d'autorisations d'administration

L'onglet des autorisations d'administration organise toutes les fonctionnalités de la plateforme en 13 catégories. Pour chaque catégorie, vous définissez l'un des trois niveaux d'accès :

- **Aucun** - Aucun accès à cette zone (les éléments de menu sont masqués)
- **Vue** - Accès en lecture seule (vous pouvez voir les données mais pas les modifier)
- **Plein** - Accès complet (vous pouvez consulter, créer, éditer et supprimer)

![Catégories d'autorisation](/static/core/admin/img/help/staff-roles/permission-categories.webp)

| Catégorie | Ce qu'il contrôlne |
|----------|-----------------|
| **Catalogue de produits** | Produits, catégories, marques, attributs, stock, entrepôts, actifs numériques |
| **Commandes et livraisons** | Commandes, remboursements, retours, envois, configuration d'expédition |
| **Clients** | Profils clients, segments, analyse |
| **Contenu et pages** | Pages, articles de blog, annonces, formulaires |
| **Conception et thème** | Thèmes, modèles de tête/pied de page, menus, jetons de conception, CSS personnalisée |
| **Marketing et promotions** | Promotions, codes promo, affiliés, fidélité, recommandations, flux de produits |
| **Bibliothèque multimédia** | Images, vidéos, dossiers, balises |
| **Système de courriel** | Comptes courriel, modèles, file d'attente d'envoi |
| **Paiements et facturation** | Fournisseurs de paiement, transactions, webhooks, abonnements, taux de change |
| **Recherche** | Paramètres de recherche, synonymes, redirections, analyse |
| **Paramètres de magasin** | Paramètres du site, géolocalisation, mappages de pays, règles commerciales |
| **Gestion des points de vente (POS)** | Terminaux POS, tournes, mouvements de trésorerie, modèles de reçu |
| **Utilisateurs et rôles** | Comptes d'utilisateurs, rôles, jetons API |

Lorsqu'un utilisateur possède plusieurs rôles, le niveau d'accès **le plus élevé** l'emporte. Par exemple, si le Rôle A accorde la possibilité de "Voir" les produits et le Rôle B accorde la possibilité de "Plein", l'utilisateur obtient l'accès "Plein".

### Drapeaux de permission pour le point de vente (POS)

Si le rôle accorde l'accès au POS, l'onglet **Permissions du POS** vous permet de configurer précisément ce que peut faire un opérateur de POS. Ce sont des permissions séparées des autorisations d'administration et sont vérifiées au niveau du terminal POS.

![Permissions du POS](/static/core/admin/img/help/staff-roles/pos-permissions.webp)

| Groupe | Permission | Description |
|-------|-----------|-------------|
| **Général** | Accès au POS | Peut utiliser le système de POS |
| **Ventes et remises** | Remises manuelles | Peut appliquer des remises manuelles sur les articles ou le panier |
| | Pourcentage de remise maximum | Le pourcentage de remise le plus élevé autorisé (0–100) |
| | Remplacement de prix | Peut remplacer les prix des produits au guichet |
| **Remboursements et annulations** | Traiter les remboursements | Peut traiter les remboursements des commandes POS |
| | Annuler les commandes | Peut annuler les commandes POS de la tranche en cours |
| **Cartes-cadeaux** | Émettre des cartes-cadeaux | Peut émettre de nouvelles cartes-cadeaux au guichet |
| | Vérifier le solde de la carte-cadeau | Peut consulter le solde des cartes-cadeaux |
| **Gestion de l'argent** | Gestion de l'argent | Peut effectuer des opérations de versement et de retrait |
| | Ouvrir le tiroir-caisse | Peut ouvrir le tiroir-caisse sans achat |
| | Fermer les tranches | Peut fermer les tranches et effectuer la conciliation de trésorerie |
| **Rapports** | Voir les rapports du POS | Peut voir les rapports de tranche et les résumés de ventes |
| **Inventaire** | Ajustements de stock | Peut ajuster les niveaux de stock (réception, dommages, recompte, retour) |

Pour les autorisations booléennes, si **n'importe quel** rôle de l'utilisateur l'active, l'utilisateur en bénéficie. Pour le pourcentage de remise maximum, la valeur **la plus élevée** parmi tous les rôles s'applique.

## Gestion des membres du personnel

Accédez à **Paramètres > Gestion du personnel** pour afficher et gérer votre équipe.

### Liste des employés

La liste des employés affiche tous les utilisateurs ayant un accès au personnel. Pour chaque membre, vous pouvez voir : 
- **Nom et courriel**
- **Rôles attribués** (affichés sous forme de badges colorés)
- **Type d'accès** — Administration uniquement, POS uniquement ou Les deux
- **Statut 2FA** — Si l'authentification à deux facteurs est activée
- **Statut Actif/Désactivé**

Utilisez les filtres pour affiner par rôle, type d'accès ou statut 2FA.

### Attribution des rôles aux employés

1. Cliquez sur un employé pour ouvrir son profil
2. Dans la section **Rôles**, vous verrez des cartes pour chaque rôle disponible
3. Cliquez sur la bascule de n'importe quelle carte de rôle pour l'attribuer ou la supprimer
4. Les modifications s'appliquent immédiatement — pas besoin de bouton Enregistrer
5. Le résumé **Permissions efficaces** ci-dessous affiche le résultat combiné de tous les rôles attribués

### Ajout d'un nouvel employé

1. Accédez à **Paramètres > Gestion du personnel** et cliquez sur **Ajouter un employé**
2. Entrez l'e-mail, le prénom et le nom de l'utilisateur
3. Définissez un mot de passe temporaire
4. Attribuez un ou plusieurs rôles
5. L'utilisateur peut désormais se connecter avec l'accès fourni par ses rôles

## Duplication des rôles

Pour créer un nouveau rôle basé sur un existant : 

1.

Ouvrez le rôle que vous souhaitez copier
2.

Cliquez sur **Cloner le rôle** en bas de la page
3.

Un nouveau rôle est créé avec toutes les mêmes autorisations
4.

Renommez-le et ajustez les autorisations si nécessaire
5.

Enregistrez le nouveau rôle

C'est utile lorsque vous avez besoin d'un rôle similaire à un rôle existant avec de légères différences — par exemple, un « Junior Manager » basé sur « Store Manager » mais avec moins d'autorisations.

## Comment les autorisations sont appliquées

### Panneau d'administration

- **Visibilité du menu** — Les sections de la barre latérale sont masquées pour les catégories où l'utilisateur a un accès « Aucun »
- **Accès aux pages** — Toute tentative d'accès à une page restreinte affiche une erreur d'autorisation
- **Restrictions d'action** — Avec un accès « Lecture », les boutons de modification et de suppression sont masqués et les actions d'enregistrement sont bloquées
- **Contournement par le superutilisateur** — Les comptes superutilisateur ont toujours un accès complet, indépendamment des affectations de rôle
- **Paramètres réservés au propriétaire** — Seuls les comptes superutilisateur peuvent utiliser ces fonctions, quelle que soit l'autorisation accordée par un rôle :
  - Domaine et SSL (l'adresse web de votre boutique et le certificat de sécurité)
  - Navigateur de base de données, exécuteur de requêtes, sauvegardes et destinations de sauvegarde
  - Gestionnaire de fichiers et journaux système
  - Migration de données et synchronisation de la boutique
  - L'adresse du serveur de mise à jour
- **Les comptes propriétaires sont protégés** — Le personnel ayant un accès « Complet » à Utilisateurs et Rôles peut gérer d'autres membres du personnel et leur affecter des rôles, mais ils ne peuvent pas modifier un compte superutilisateur ni promouvoir quiconque en superutilisateur
- **Bibliothèque multimédia** — Tout membre du personnel peut parcourir les images. Le téléversement nécessite un accès « Complet » à une zone qui utilise des images, comme Catalogue ou Contenu. La modification ou la suppression d'images nécessite un accès « Complet » à Multimédia.
- **Assistant de configuration** — Nécessite un accès « Complet » aux Paramètres. Le personnel n'ayant pas cet accès ne voit ni la bannière de l'assistant ni le lien du menu.

### Rôles à n'accorder qu'à des personnes en qui vous avez une confiance absolue

Certaines catégories sont puissantes avec un accès « Complet », en raison de ce qu'elles permettent à quelqu'un de faire :

- **Utilisateurs et Rôles** — Peut créer des rôles et les affecter à n'importe qui, y compris à lui-même, ce qui lui permet d'accéder à toutes les autres catégories
- **Contenu** et **Design** — Peut ajouter du HTML et du JavaScript personnalisés à votre vitrine, ce qui s'exécute pour tous les visiteurs, y compris vous
- **Système et Mises à jour** — Peut installer des composants et des mises à jour de la plateforme

Pour tous les autres, accordez le niveau le plus bas qui leur permet d'accomplir leur travail.

### Terminal de point de vente

- **Contrôle d'accès à la connexion** — Seuls les utilisateurs ayant au moins un rôle avec « Terminaux de point de vente » activé peuvent se connecter au point de vente
- **Basculer les fonctionnalités** — Les boutons et actions du point de vente (remboursement, remise, annulation, etc.) sont affichés ou masqués en fonction des autorisations de point de vente fusionnées de l'utilisateur
- **Plafond de remise** — Le Pourcentage de remise maximum impose une limite stricte sur la taille de la remise qu'un opérateur de point de vente peut appliquer
- **Application par l'API** — Toutes les autorisations du point de vente sont vérifiées côté serveur au niveau de l'API, et non seulement dans l'interface utilisateur

## Conseils

- **Commencez par les rôles prédéfinis** — Les 7 rôles intégrés couvrent la plupart des structures d'équipe. Créez des rôles personnalisés uniquement lorsque vous avez besoin de contrôles d'accès plus spécifiques.
- **Utilisez la fonction de clonage** — Lorsque vous avez besoin d'un rôle similaire à un rôle existant, clonez-le et ajustez-le plutôt que de le créer à partir de zéro.
- **Affectez plusieurs rôles si nécessaire** — Un membre du personnel qui gère à la fois les commandes et le marketing peut se voir affecter les rôles « Order Manager » et « Marketing Manager ». Les autorisations sont combinées automatiquement.
- **Séparez l'accès à l'administration et au point de vente** — Les caissiers n'ont généralement pas besoin d'accès à l'administration, et le personnel de bureau n'a pas besoin d'accès au point de vente. Utilisez les bascules d'accès pour garder les choses propres.
- **Fixez des limites de remise pour le personnel du point de vente** — Le Pourcentage de remise maximum empêche les caissiers d'appliquer des remises excessives. Réglez-le sur 0 pour aucune remise, ou sur une limite raisonnable comme 10–25 % pour le personnel senior.
- **Examinez les rôles périodiquement** — À mesure que votre équipe grandit, auditez les affectations de rôles pour vous assurer que le personnel a l'accès minimal nécessaire pour son travail. Supprimez les rôles lorsque les personnes changent de poste.
- **Activez la 2FA pour les rôles sensibles** — Le personnel ayant accès aux paiements, aux paramètres ou à la gestion des utilisateurs doit avoir l'authentification à deux facteurs activée pour la sécurité.