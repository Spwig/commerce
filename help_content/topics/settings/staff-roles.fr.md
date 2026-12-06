---
title: Rôles du personnel et autorisations
---

Les rôles du personnel vous permettent de contrôler précisément ce que chaque membre de l'équipe peut voir et faire — à la fois dans le panneau d'administration et sur le terminal de point de vente. Définissez des rôles avec des autorisations spécifiques, puis attribuez-les aux membres du personnel. Un utilisateur peut détenir plusieurs rôles, et ses autorisations effectives sont la combinaison de tous les rôles qui lui sont attribués.

![Rôles du personnel](/static/core/admin/img/help/staff-roles/role-list.webp)

## Fonctionnement

1. Vous créez des **rôles** qui définissent un ensemble d'autorisations (par exemple, « Gestionnaire de commandes », « Caissier »)
2. Chaque rôle contrôle deux types d'accès : les **autorisations du panneau d'administration** et les **autorisations du point de vente**
3. Vous **attribuez des rôles** aux membres du personnel depuis leur page de profil
4. Les autorisations effectives d'un membre du personnel sont l'**union** de tous ses rôles — si un rôle accorde un accès, l'utilisateur en bénéficie
5. Les autorisations sont **mises en cache** pour des raisons de performance et sont automatiquement actualisées lorsque les rôles changent

## Rôles prédéfinis

Spwig inclut 7 rôles intégrés qui couvrent les structures d'équipe les plus courantes. Ils ne peuvent pas être supprimés, mais vous pouvez créer des rôles personnalisés pour des besoins plus spécifiques.

| Rôle | Accès | Description |
|------|--------|-------------|
| **Propriétaire du magasin** | Admin + POS | Accès complet à tout. Pour l'administrateur principal du magasin. |
| **Gérant du magasin** | Admin + POS | Opérations quotidiennes — accès complet aux produits, commandes, clients, marketing et recherche. Accès en lecture seule pour la conception, les e-mails, les paiements et les paramètres. |
| **Rédacteur de contenu** | Admin | Gère les pages, les articles de blog, la conception et les médias. Accès en lecture seule pour les produits. |
| **Gestionnaire de commandes** | Admin | Gère les commandes, les expéditions, les retours et le service client. Accès en lecture seule pour les produits. |
| **Responsable marketing** | Admin | Gère les promotions, les bons, l'affiliation, la fidélité et les programmes de parrainage. Accès en lecture seule pour les produits, les clients et les médias. |
| **Caissier** | POS uniquement | Personnel de première ligne au point de vente. Peut traiter les ventes et vérifier les soldes des cartes cadeaux. Pas de remises, remboursements ou gestion de caisse. |
| **Caissier senior** | POS uniquement | Personnel expérimenté au point de vente. Peut traiter les remboursements, appliquer des remises (jusqu'à 25 %), gérer la caisse et clôturer les caisses. |

## Création d'un rôle personnalisé

Accédez à **Paramètres > Rôles du personnel** et cliquez sur **Ajouter un rôle**.

### Paramètres généraux

| Paramètre | Description |
|---------|-------------|
| **Nom d'affichage** | Le nom du rôle affiché dans l'administration (par exemple, « Personnel d'entrepôt ») |
| **Description** | Une brève explication de l'objet de ce rôle |
| **Ordre de tri** | Contrôle l'ordre d'affichage dans la liste des rôles |
| **Icône** | Choisissez parmi 20 icônes pour identifier visuellement le rôle |
| **Couleur du badge** | Couleur utilisée pour les badges de rôle (Bleu, Vert, Orange, Rouge, Sarcelle, Gris) |
| **Panneau d'administration** | Active ou désactive l'accès au back-office d'administration pour ce rôle |
| **Terminals de point de vente** | Active ou désactive l'accès aux terminaux de point de vente pour ce rôle |

### Catégories d'autorisations d'administration

L'onglet des autorisations d'administration organise toutes les fonctionnalités de la plateforme en 13 catégories. Pour chaque catégorie, vous définissez l'un des trois niveaux d'accès :

- **Aucun** — Aucun accès à cette zone (les éléments de menu sont masqués)
- **Lecture** — Accès en lecture seule (peut voir les données mais ne peut pas les modifier)
- **Complet** — Accès complet (peut consulter, créer, modifier et supprimer)

![Catégories d'autorisations](/static/core/admin/img/help/staff-roles/permission-categories.webp)

| Catégorie | Ce qu'elle contrôle |
|----------|---------------------|
| **Catalogue produits** | Produits, catégories, marques, attributs, stock, entrepôts, actifs numériques |
| **Commandes et exécution** | Commandes, remboursements, retours, expéditions, configuration de l'expédition |
| **Clients** | Profils clients, segments, analyses |
| **Contenu et pages** | Pages, articles de blog, annonces, formulaires |
| **Design et thème** | Thèmes, modèles d'en-tête/pied de page, menus, jetons de conception, CSS personnalisé |
| **Marketing et promotions** | Promotions, bons, affiliation, fidélité, parrainage, flux produits |
| **Bibliothèque multimédia** | Images, vidéos, dossiers, étiquettes |
| **Système d'e-mails** | Comptes e-mail, modèles, file d'attente de livraison |
| **Paiements et facturation** | Fournisseurs de paiement, transactions, webhooks, abonnements, taux de change |
| **Recherche** | Paramètres de recherche, synonymes, redirections, analyses |
| **Paramètres de la boutique** | Paramètres du site, géolocalisation, correspondances de pays, règles commerciales |
| **Gestion du POS** | Terminaux POS, caisses, mouvements de trésorerie, modèles de reçus |
| **Utilisateurs et rôles** | Comptes utilisateurs du personnel, rôles, jetons API |

Lorsqu'un utilisateur possède plusieurs rôles, le niveau d'accès le **plus élevé** prévaut. Par exemple, si le rôle A accorde « Voir » aux produits et le rôle B accorde « Complet », l'utilisateur obtient un accès « Complet ».

### Drapeaux d'autorisation POS

Si le rôle accorde un accès POS, l'onglet Autorisations POS vous permet d'ajuster précisément ce qu'un opérateur POS peut faire. Ces autorisations sont distinctes des autorisations d'administration et sont vérifiées sur le terminal POS.

![Autorisations POS](/static/core/admin/img/help/staff-roles/pos-permissions.webp)

| Groupe | Autorisation | Description |
|--------|--------------|-------------|
| **Général** | Accès POS | Peut utiliser le système POS |
| **Ventes et remises** | Remises manuelles | Peut appliquer des remises manuelles sur les lignes ou le panier |
| | Pourcentage de remise maximum | Le pourcentage de remise maximal autorisé (0–100) |
| | Remplacement du prix | Peut remplacer les prix des produits à la caisse |
| **Remboursements et annulations** | Traiter les remboursements | Peut traiter les remboursements sur les commandes POS |
| | Annuler les commandes | Peut annuler les commandes POS de la caisse en cours |
| **Cartes cadeaux** | Émettre des cartes cadeaux | Peut émettre de nouvelles cartes cadeaux à la caisse |
| | Vérifier le solde des cartes cadeaux | Peut consulter les soldes des cartes cadeaux |
| **Gestion de la trésorerie** | Gestion de la trésorerie | Peut effectuer des opérations de mise en caisse et de sortie de caisse |
| | Ouvrir le tiroir-caisse | Peut ouvrir le tiroir-caisse sans vente |
| | Clôturer les caisses | Peut clôturer les caisses et effectuer la réconciliation de la trésorerie |
| **Rapports** | Consulter les rapports POS | Peut consulter les rapports de caisse et les résumés des ventes |
| **Inventaire** | Ajustements de stock | Peut ajuster les niveaux de stock (réception, casse, recomptage, retour) |

Pour les autorisations booléennes, si **l'un** des rôles de l'utilisateur l'active, l'utilisateur en dispose. Pour le Pourcentage de remise maximum, la valeur la **plus élevée** parmi tous les rôles s'applique.

## Gestion des membres du personnel

Accédez à **Paramètres > Gestion du personnel** pour afficher et gérer votre équipe.

### Liste du personnel

La liste du personnel affiche tous les utilisateurs ayant un accès au personnel. Pour chaque membre, vous pouvez voir :
- **Nom et e-mail**
- **Rôles attribués** (affichés sous forme de badges colorés)
- **Type d'accès** — Admin uniquement, POS uniquement, ou les deux
- **Statut 2FA** — Indique si l'authentification à deux facteurs est activée
- Statut **Actif/Inactif**

Utilisez les filtres pour restreindre par rôle, type d'accès ou statut 2FA.

### Attribution de rôles au personnel

1. Cliquez sur un membre du personnel pour ouvrir son profil
2. Dans la section **Rôles**, vous verrez des cartes pour chaque rôle disponible
3. Cliquez sur l'interrupteur de toute carte de rôle pour l'attribuer ou la retirer
4. Les modifications prennent effet immédiatement — aucun bouton d'enregistrement n'est nécessaire
5. Le résumé des **Autorisations effectives** ci-dessous montre le résultat combiné de tous les rôles attribués

### Ajout d'un nouveau membre du personnel

1. Accédez à **Paramètres > Gestion du personnel** et cliquez sur **Ajouter un membre du personnel**
2. Saisissez l'e-mail, le prénom et le nom de l'utilisateur
3. Définissez un mot de passe temporaire
4. Attribuez un ou plusieurs rôles
5. L'utilisateur peut maintenant se connecter avec l'accès fourni par ses rôles

## Clonage des rôles

Pour créer un nouveau rôle basé sur un rôle existant :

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

## Application des autorisations

### Panneau d'administration

- **Visibilité du menu** — Les sections de la barre latérale sont masquées pour les catégories où l'utilisateur a un accès « Aucun »
- **Accès aux pages** — Toute tentative d'accès à une page restreinte affiche une erreur d'autorisation
- **Restrictions d'actions** — Avec un accès « Lecture », les boutons de modification et de suppression sont masqués et les actions d'enregistrement sont bloquées
- **Contournement par superutilisateur** — Les comptes superutilisateur ont toujours un accès complet, indépendamment des attributions de rôle
- **Paramètres réservés au propriétaire** — Domaine & SSL (l'adresse web de votre boutique et son certificat de sécurité) ne peuvent être gérés que par les comptes superutilisateur. Aucun rôle n'accorde cet accès, quel que soit son niveau d'autorisation.
- **Assistant de configuration** — Nécessite un accès « Complet » aux Paramètres. Le personnel n'ayant pas cet accès ne voit ni la bannière de l'assistant ni le lien du menu.

### Terminal de caisse (POS)

- **Contrôle d'accès à la connexion** — Seuls les utilisateurs disposant d'au moins un rôle avec « Terminals POS » activé peuvent se connecter au POS
- **Basculer les fonctionnalités** — Les boutons et actions du POS (remboursement, remise, annulation, etc.) sont affichés ou masqués en fonction des autorisations POS fusionnées de l'utilisateur
- **Plafond de remise** — Le pourcentage de remise maximum impose une limite stricte sur l'ampleur de la remise qu'un opérateur POS peut appliquer
- **Application par l'API** — Toutes les autorisations POS sont vérifiées côté serveur au niveau de l'API, et non uniquement dans l'interface utilisateur

## Conseils

- **Commencez par les rôles prédéfinis** — Les 7 rôles intégrés couvrent la plupart des structures d'équipe. Créez des rôles personnalisés uniquement si vous avez besoin de contrôles d'accès plus spécifiques.
- **Utilisez la fonction de clonage** — Lorsque vous avez besoin d'un rôle similaire à un rôle existant, clonez-le et ajustez-le plutôt que de le créer à partir de zéro.
- **Attribuez plusieurs rôles si nécessaire** — Un membre du personnel qui gère à la fois les commandes et le marketing peut se voir attribuer les rôles « Order Manager » et « Marketing Manager ». Les autorisations sont combinées automatiquement.
- **Séparez l'accès à l'administration et au POS** — Les caissiers n'ont généralement pas besoin d'accès à l'administration, et le personnel de bureau n'a pas besoin d'accès au POS. Utilisez les interrupteurs d'accès pour garder les choses organisées.
- **Définissez des limites de remise pour le personnel POS** — Le pourcentage de remise maximum empêche les caissiers d'appliquer des remises excessives. Réglez-le sur 0 pour aucune remise, ou sur une limite raisonnable comme 10–25 % pour le personnel senior.
- **Examinez les rôles périodiquement** — À mesure que votre équipe grandit, auditez les attributions de rôles pour vous assurer que le personnel dispose de l'accès minimal nécessaire à son poste. Supprimez les rôles lorsque les personnes changent de poste.
- **Activez la 2FA pour les rôles sensibles** — Le personnel ayant accès aux paiements, aux paramètres ou à la gestion des utilisateurs doit avoir l'authentification à deux facteurs activée pour des raisons de sécurité.