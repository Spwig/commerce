---
title: Création de programmes d'affiliation
---

Les programmes d'affiliation définissent la manière dont vos partenaires gagnent des commissions lorsqu'ils recommandent des clients à votre boutique. Chaque programme possède sa propre structure de commissions, ses règles de suivi et ses seuils de paiement. Vous pouvez créer plusieurs programmes pour servir différents segments d'affiliés — tels que des influenceurs, des créateurs de contenu ou des partenaires de recommandation en volume.

![Liste des programmes](/static/core/admin/img/help/creating-affiliate-programs/programs-list.webp)

## Composants du programme

Chaque programme d'affiliation se compose de :

- **Nom et description** — Identifie le programme et l'explique aux affiliés
- **Structure des commissions** — Ce que les affiliés gagnent par vente (pourcentage ou montant fixe)
- **Durée de vie du cookie** — Durée du suivi des recommandations après un clic (1 à 365 jours)
- **Approbation automatique** — Indique si les nouveaux affiliés rejoignent automatiquement ou nécessitent une revue manuelle
- **Seuil de paiement minimum** — Montant que les affiliés doivent gagner avant de pouvoir demander un paiement
- **Statut** — Actif, en pause ou archivé

## Types de commissions

Choisissez entre deux modèles de commissions lors de la création de votre programme :

| Type | Fonctionnement | Quand l'utiliser | Exemple de calcul |
|------|-------------|-------------|---------------------|
| **Pourcentage** | L'affilié gagne un pourcentage de ce que le client a payé pour les marchandises, après toutes les réductions | Récompenses évolutives qui augmentent avec la valeur de la commande | 10 % d'une commande de 150 $ = 15 $ de commission |
| **Montant fixe** | L'affilié gagne un montant forfaitaire par vente | Coûts prévisibles ; idéal pour les produits à fort volume et faible marge | 25 $ par vente, indépendamment de la valeur de la commande |

**Les commissions en pourcentage** évoluent naturellement — les affiliés gagnent davantage lorsqu'ils recommandent des clients à forte valeur. Cela aligne leurs incitations avec les vôtres et c'est le modèle le plus courant (généralement 5 à 15 %).

Le pourcentage est calculé sur la valeur de la vente, et non sur le prix de détail : après application des prix de vente, des prix membres et des bons, et sans inclure les frais de livraison, les taxes et les cartes cadeaux dans la commande. Par exemple, un client achète des marchandises pour 150 $ avec un bon de 50 %. Une commission de 10 % est alors de 7,50 $. Le paiement par carte cadeau ou crédit boutique ne modifie pas la commission.

**Les commissions fixes** fonctionnent bien pour les services, les abonnements ou les programmes de recommandation en volume où vous souhaitez des coûts prévisibles par vente. Elles sont faciles à comprendre et à budgéter, mais peuvent sous-rémunérer les affiliés qui apportent de grandes commandes.

## Création d'un programme

Accédez à **Marketing > Programmes d'affiliation** et cliquez sur **+ Ajouter un programme**.

### Configuration étape par étape

1. **Nom du programme**
   Saisissez un nom descriptif visible par les affiliés (par ex., « Programme partenaires » ou « Niveau influenceur »).

2. **Slug**
   Un identifiant compatible avec les URL, généré automatiquement à partir du nom. Utilisé dans les URL et les références internes. Vous pouvez le personnaliser si nécessaire.

3. **Description**
   Texte facultatif expliquant les avantages et les conditions du programme. Les affiliés voient ceci lorsqu'ils examinent les programmes auxquels ils peuvent adhérer.

4. **Type de commission**
   Sélectionnez **Pourcentage** ou **Montant fixe**.

5. **Valeur de la commission**
   - Pour le pourcentage : Saisissez une valeur entre 0 et 100 (par ex., `10` pour 10 %)
   - Pour le montant fixe : Saisissez le montant en dollars par vente (par ex., `25.00` pour 25 $)

6. **Durée de vie du cookie (jours)**
   Nombre de jours pendant lesquels le cookie de suivi est actif (1 à 365). Consultez la section ci-dessous pour des conseils.

7. **Approbation automatique des affiliés**
   - **Coché** — Les nouveaux affiliés rejoignent automatiquement
   - **Non coché** — Vous examinez et approuvez manuellement chaque demande

8. **Paiement minimum**
   Le solde minimum qu'un affilié doit accumuler avant de demander un paiement (par ex., `50.00` pour 50 $).

9. **Statut**
   Définissez sur **Actif** pour accepter de nouveaux affiliés et suivre les recommandations.

10. **Enregistrez** le programme.

## Explication de la durée de vie du cookie

La durée de vie du cookie détermine combien de temps Spwig se souvient qu'un client a cliqué sur le lien de recommandation d'un affilié.

### Fonctionnement

1.

Un client clique sur le lien d'un affilié
2.

Spwig définit un cookie de suivi dans le navigateur du client
3.

Si le client finalise un achat **dans la durée de vie du cookie**, la commande est attribuée à l'affilié
4.

Si le cookie expire avant l'achat, l'affilié ne perçoit pas de commission

### Choix de la durée

| Durée | Cas d'usage | Scénario typique |
|----------|----------|------------------|
| **1 à 7 jours** | Achats d'impulsion, ventes flash | Produits de grande consommation, offres à durée limitée |
| **30 jours** | E-commerce standard | Commerce en ligne général, recommandation par défaut |
| **60 à 90 jours** | Achats réfléchis | Articles à prix élevé, B2B, services |
| **180 jours et plus** | Cycles de vente longs | Logiciels d'entreprise, abonnements, produits de luxe |

**La norme de l'industrie est de 30 jours.** Cela équilibre une attribution équitable pour les affiliés avec des limites pratiques de suivi. Des durées plus courtes favorisent les clients qui convertissent rapidement ; des durées plus longues donnent aux clients le temps de faire des recherches et de revenir pour finaliser leur achat.

### Note technique

La durée de vie du cookie n'affecte que l'**attribution**. Les commissions approuvées restent valides indéfiniment — la durée de vie du cookie détermine simplement si une commande est créditée à l'affilié en premier lieu.

## Paramètres d'approbation automatique

Le paramètre d'approbation automatique contrôle si les nouvelles demandes d'affiliation nécessitent une revue manuelle.

### Quand activer l'approbation automatique

- **Programmes publics** — Vous souhaitez développer rapidement votre base d'affiliés sans goulot d'étranglement
- **Produits à faible risque** — Le risque de fraude ou pour la marque est minimal
- **Programmes à fort volume** — Vous vous attendez à de nombreuses demandes et ne pouvez pas les examiner manuellement une par une

### Quand exiger une revue manuelle

- **Programmes sur invitation** — Vous n'acceptez que des partenaires pré-qualifiés
- **Programmes premium** — Taux de commission élevés ou avantages exclusifs
- **Produits sensibles pour la marque** — Vous devez vous assurer que les affiliés sont alignés avec les valeurs de votre marque
- **Prévention de la fraude** — Vous souhaitez filtrer les comptes suspects

### Considérations de sécurité

L'examen manuel des affiliés aide à prévenir :
- Les schémas d'auto-référencement (des affiliés créant de faux comptes pour percevoir des commissions)
- Les violations de marques déposées (des affiliés enchérissant sur les termes de votre marque dans la recherche payante)
- Le désalignement de marque (des affiliés promouvant vos produits dans des contextes inappropriés)

Pour la plupart des boutiques, commencer avec l'**approbation manuelle** est plus sûr. Vous pouvez toujours activer l'approbation automatique plus tard une fois que vous avez établi des modèles de confiance.

## Seuil minimal de paiement

Le seuil minimal de paiement empêche les frais administratifs liés au traitement de nombreux petits paiements.

### Pourquoi définir un minimum

- **Réduit les frais de transaction** — Les processeurs de paiement facturent par transaction, donc regrouper les paiements fait économiser de l'argent
- **Simplifie la comptabilité** — Moins d'événements de paiement signifie moins de travail de rapprochement
- **Norme de l'industrie** — La plupart des programmes d'affiliation ont des minimums (25 $ à 100 $)

### Seuils typiques

| Seuil | Cas d'usage |
|-----------|----------|
| **25 $ à 50 $** | Programmes à fort volume où les affiliés atteignent le minimum rapidement |
| **50 $ à 100 $** | Seuil standard pour la plupart des programmes |
| **100 $ à 200 $** | Programmes premium ou paiements internationaux avec des frais de traitement élevés |

### Équilibrer la satisfaction des affiliés

Définir le seuil **trop haut** frustre les affiliés qui peuvent attendre des mois pour recevoir leur premier paiement. Le définir **trop bas** crée une charge administrative et réduit vos marges en raison des frais.

**Recommandation :** Commencez à 50 $. C'est assez bas pour que les affiliés actifs l'atteignent lors de leurs premières ventes, mais assez haut pour regrouper efficacement les paiements.

### Pas de maximum

Il n'y a pas de solde maximal — les affiliés peuvent accumuler leurs gains indéfiniment avant de demander un paiement. Certains affiliés préfèrent regrouper leurs demandes trimestriellement ou annuellement pour la planification fiscale.

## Gestion de l'état du programme

Les programmes peuvent être dans l'un des trois états suivants :


| Statut | Description | Comportement |
|--------|-------------|----------|
| **Actif** | Le programme est en cours d'exécution | Accepte de nouveaux affiliés, suit les parrainages et calcule les commissions |
| **En pause** | Désactivé temporairement | Les affiliés existants restent inscrits mais aucun nouvel enregistrement n'est possible ; les cookies de parrainage existants fonctionnent toujours |
| **Archivé** | Clôturé définitivement | Aucun nouvel affilié, aucun nouveau parrainage suivi ; les données historiques sont conservées pour les rapports |

### Quand mettre un programme en pause

- Vous révisiez les taux de commission ou les conditions
- Vous dépassez le budget prévu pour les paiements aux affiliés ce trimestre
- Vous testez une nouvelle structure de programme et souhaitez empêcher les nouveaux affiliés de rejoindre l'ancien

Les programmes en pause respectent toujours les cookies de suivi existants et les commissions en attente — vous empêchez simplement les nouveaux affiliés de rejoindre.

### Quand archiver un programme

- Vous avez remplacé le programme par une nouvelle structure
- Le programme était limité dans le temps (par exemple, une campagne saisonnière)
- Vous fusionnez plusieurs programmes en un seul

Les programmes archivés restent dans la base de données pour les rapports historiques mais sont retirés des vues de gestion active.

## Exemples de programmes

### Exemple 1 : Programme d'influenceurs (Pourcentage)

| Champ | Valeur |
|-------|-------|
| Nom | Programme d'influenceurs |
| Type de commission | Pourcentage |
| Valeur de la commission | 10 |
| Durée de vie du cookie (jours) | 30 |
| Approbation automatique | Non coché (examen manuel) |
| Paiement minimum | 50.00 |
| Statut | Actif |

**Cas d'utilisation :** Recruter des influenceurs sur les réseaux sociaux et des créateurs de contenu. La commission de 10 % évolue avec la valeur de la commande, récompensant les affiliés qui attirent des clients à forte dépense. L'approbation manuelle permet de vérifier l'audience et l'alignement de marque de chaque influenceur.

### Exemple 2 : Programme de parrainage en volume (Montant fixe)

| Champ | Valeur |
|-------|-------|
| Nom | Programme de partenaires de parrainage |
| Type de commission | Montant fixe |
| Valeur de la commission | 25.00 |
| Durée de vie du cookie (jours) | 7 |
| Approbation automatique | Coché |
| Paiement minimum | 100.00 |
| Statut | Actif |

**Cas d'utilisation :** Collaborer avec des sites de bonnes affaires, des agrégateurs de coupons et des réseaux de parrainage qui génèrent un volume élevé. La commission fixe de 25 $ permet de maintenir les coûts prévisibles, et la courte durée de vie du cookie (7 jours) cible les convertisseurs rapides. L'approbation automatique est activée car ces partenaires gèrent généralement eux-mêmes leur inscription.

### Exemple 3 : Partenaire premium (Forte commission en pourcentage)

| Champ | Valeur |
|-------|-------|
| Nom | Niveau Partenaire Premium |
| Type de commission | Pourcentage |
| Valeur de la commission | 15 |
| Durée de vie du cookie (jours) | 90 |
| Approbation automatique | Non coché |
| Paiement minimum | 200.00 |
| Statut | Actif |

**Cas d'utilisation :** Programme exclusif pour les affiliés les plus performants ou les partenaires stratégiques. La commission plus élevée (15 %) récompense la qualité de leur trafic, et la durée de vie du cookie de 90 jours s'adapte aux cycles de réflexion plus longs. Approbation manuelle uniquement — il s'agit d'un niveau sur invitation.

## Conseils

- Commencez par une **commission en pourcentage** (5–15 %) pour la plupart des programmes — c'est plus facile à expliquer aux affiliés et évolue naturellement avec la valeur de la commande.
- Utilisez une **durée de vie du cookie de 30 jours** comme référence — c'est la norme de l'industrie et elle équilibre une attribution équitable avec des limites pratiques de suivi.
- Activez l'**approbation manuelle** initialement pour vérifier les affiliés, puis passez à l'approbation automatique une fois que vous avez établi des modèles de confiance et des contrôles anti-fraude.
- Fixez votre **paiement minimum** entre 50 $ et 100 $ pour équilibrer la satisfaction des affiliés (pas trop élevé pour être atteint) et l'efficacité administrative (pas trop de petits paiements).
- Créez des **programmes séparés** pour différents segments d'affiliés (influenceurs, sites de contenu, agrégateurs de bonnes affaires) afin de pouvoir suivre les performances et ajuster les commissions indépendamment.
- Surveillez le **tableau de bord analytique** régulièrement pour identifier les affiliés les plus performants et ajuster les taux de commission pour retenir les meilleurs partenaires.