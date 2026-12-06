---
title: Ajout d'un produit
---

Ce guide vous guide à travers la création d'un nouveau produit dans votre boutique. Le formulaire de produit est organisé en sections couvrant les informations de base, les médias, les prix, l'inventaire, le SEO et plus encore — vous pouvez donc tout remplir d'un coup ou revenir plus tard pour compléter les sections.

## Démarrage

Depuis la barre latérale, accédez à **Produits > Tous les produits** pour voir votre catalogue de produits. Cliquez sur le bouton **+ Ajouter un produit** dans le coin supérieur droit pour ouvrir le formulaire de création de produit.

![Page de liste des produits](/static/core/admin/img/help/add-product/product-list-page.webp)

## Informations de base

La section **Informations de base** est l'endroit où vous définissez l'identité principale de votre produit.

![Formulaire d'ajout de produit](/static/core/admin/img/help/add-product/add-product-form.webp)

### Champs obligatoires

- **Nom** — Le nom du produit affiché aux clients. Cliquez sur l'icône de globe pour ajouter des traductions pour d'autres langues.
- **Slug** — Version du nom adaptée aux URL (générée automatiquement). Personnalisez-le si nécessaire.
- **SKU** — Votre code interne de gestion des stocks.
- **Type de produit** — Choisissez parmi : Simple, Variable, Numérique, Pack, Carte Cadeau, Personnalisable, Configurable ou Réservation.
- **Catégorie** — Assignez le produit à une catégorie pour l'organisation et la navigation de la boutique.

### Statut et visibilité

Trouvé dans la section **Statut** en bas du formulaire :

- **Statut** — Défini sur **Brouillon** pendant le travail, **Publié** quand prêt à vendre, ou **Arrêté** pour les produits que vous n'offrez plus.
- **En vedette** — Cochez pour mettre en avant ce produit sur votre boutique.
- **Produit numérique** — Cochez si ce produit inclut des téléchargements numériques (fichiers, licences). Peut être combiné avec n'importe quel type de produit.
- **Masquer de la boutique** — Masque le produit des listes de catalogue tout en le gardant disponible comme option de configurateur ou composant de pack.

### Champs optionnels

- **Marque** — Associez à une marque si applicable.
- **Étiquettes** — Assignez une ou plusieurs étiquettes dans la carte **Étiquettes** plus bas dans cet onglet. Les étiquettes sont distinctes des Collections — ce sont des libellés rapides et libres pour organiser et filtrer les produits plutôt qu'un regroupement de merchandising. Commencez à taper pour rechercher une étiquette existante, ou tapez un nouveau nom pour en créer une sur le vol. Voir le sujet d'aide **Étiquettes de produit** pour créer, renommer et supprimer en masse des étiquettes directement.

![La carte Étiquettes sur l'onglet Informations de base, avec deux étiquettes appliquées dans le sélecteur d'étiquettes](/static/core/admin/img/help/add-product/tags-card.webp)

### Descriptions de produit

- **Description courte** — Apparaît dans les listes de produits et les cartes. Gardez-la brève et convaincante.
- **Description complète** — Description détaillée du produit affichée sur la page de détail du produit. Utilisez l'éditeur de texte enrichi pour ajouter des formats, des images, des vidéos et des tableaux.

Les deux champs de description prennent en charge la fonction de traduction — cliquez sur l'icône de globe pour fournir du contenu dans d'autres langues.

### Caractéristiques et spécifications

La section **Détails du produit** contient deux champs de données structurées :

- **Caractéristiques** — Paires clé-valeur pour les points forts du produit (ex. : "Autonomie de la batterie : 20 heures").
- **Spécifications** — Détails techniques pour l'onglet des spécifications sur la page du produit (ex. : "Processeur : Intel i7").

## Médias

La section **Médias** vous permet de gérer les images de produit en utilisant la Bibliothèque de médias intégrée.

![Onglet Médias](/static/core/admin/img/help/add-product/media-tab.webp)

1. Cliquez sur **+ Ajouter des images depuis la Bibliothèque de médias** pour ouvrir le sélecteur de médias.
2. Sélectionnez des images existantes ou téléchargez-en de nouvelles directement.
3. Faites glisser les images pour les réorganiser — la **première image** devient l'image principale du produit affichée dans les listes et les cartes.

Le champ **Type de galerie**, dans la carte **Paramètres de galerie** sous la liste des images, contrôle la manière dont les images sont affichées sur la boutique : Galerie standard, Carrousel, Disposition en grille, Galerie avec zoom ou Vue 360°.

## Prix

Définissez les prix de votre produit et configurez les ventes.

![Onglet Prix](/static/core/admin/img/help/add-product/pricing-tab.webp)

### Prix régulier

- **Prix régulier** — Le prix de vente standard que les clients verront.

La devise est définie en même temps que le montant du prix.
- **Coût** — Votre coût des marchandises, utilisé pour les calculs de profit.

Ceci n'est jamais affiché aux clients.

### Paramètres de vente

Configurez des remises temporaires :

- **Type de vente** — Choisissez parmi : Pas de vente, Prix de vente fixe, Réduction en montant, ou Réduction en pourcentage.
- **Valeur de la vente** — Le montant de la remise ou le pourcentage.
- **Date de début de la vente / Date de fin de la vente** — Planifiez quand la vente s'active et expire. Laissez vide pour un démarrage immédiat ou sans date de fin.

### Tarification multi-devises

Si la multi-devises est activée sur votre boutique, un champ **Stratégie de tarification** apparaît :

- **Tarification dynamique** — Les prix dans d'autres devises sont calculés automatiquement en utilisant vos taux de change configurés.
- **Tarification fixe** — Définissez un prix spécifique pour chaque devise indépendamment en utilisant la section **Tarification multi-devises** qui apparaît ci-dessous.

## Inventaire

Gérez les niveaux de stock, le comportement d'expédition et les attributs physiques du produit.

![Onglet Inventaire](/static/core/admin/img/help/add-product/inventory-tab.webp)

### Gestion du stock

- **Suivre l'inventaire** — Activez pour suivre les quantités de stock (activé par défaut).
- **Seuil de stock faible** — Recevez des alertes lorsque le stock passe en dessous de ce nombre (défaut : 5).
- **Autoriser les commandes en rupture de stock** — Activez pour accepter les commandes même en cas de rupture de stock. Les nouveaux produits démarrent avec la valeur **Autoriser les commandes en rupture de stock par défaut** de **Paramètres > Paramètres de la boutique > Commerce**, mais vous pouvez la remplacer par produit ici à tout moment.
- **Action en cas de rupture de stock** — Remplacez le comportement global du site ou de la catégorie lorsque ce produit est épuisé : le masquer, l'afficher comme indisponible, afficher un bouton « M'avertir », ou autoriser les commandes en rupture de stock.

Les quantités de stock sont gérées par entrepôt. Après avoir enregistré le produit, utilisez la section **Articles de stock** en bas du formulaire (ou naviguez vers **Produits > Articles de stock**) pour définir les quantités dans chaque emplacement d'entrepôt.

### Attributs physiques

Saisissez le poids (kg) et les dimensions (longueur, largeur, hauteur en cm) du produit pour des calculs d'expédition précis.

### Expédition

- **Exige une expédition** — Indique si ce produit doit être expédié au client. Activé par défaut pour les produits physiques ; votre vitrine et votre processus de paiement l'utilisent pour décider s'il faut collecter une adresse d'expédition et calculer les frais de port pour la commande. Spwig le désactive automatiquement pour les produits Numériques, Réservations et Cartes Cadeaux, car ceux-ci ne sont jamais expédiés — vous n'avez pas besoin (et ne pouvez pas) le réactiver pour ces types de produits. Laissez-le coché pour un produit physique qui ressemble à un produit numérique, tel qu'une carte cadeau imprimée expédiée dans une boîte.
- **Colis d'expédition préféré** — Choisissez optionnellement l'un de vos colis d'expédition configurés. Lorsque défini, les dimensions propres au colis sont utilisées pour les calculs des tarifs d'expédition au lieu du poids et des dimensions de ce produit ci-dessus — utile lorsqu'un produit est toujours expédié dans la même boîte ou enveloppe standard. Laissez vide pour utiliser les attributs physiques propres au produit. Gérez les colis disponibles sous **Expédition > Colis**.

### Précommande

Utilisez la carte **Précommande** pour vendre un produit avant qu'il n'ait de stock — utile pour les prochaines sorties pour lesquelles vous souhaitez commencer à prendre des commandes avant le lancement :

- **Est une précommande** — Activez pour permettre aux clients d'acheter ce produit même s'il est en rupture de stock.
- **Date de disponibilité de la précommande** — La date de disponibilité prévue, affichée aux clients.
- **Message de précommande** — Un court message personnalisé affiché aux clients, jusqu'à 200 caractères (par ex., « Expédié en mars 2026 »).

### Identifiants de produit

Codes produit standard pour les listings sur les marketplaces et les systèmes d'inventaire :

- **GTIN** — Global Trade Item Number
- **EAN** — European Article Number
- **UPC** — Universal Product Code (US)
- **ISBN** — Pour les livres
- **ASIN** — Identifiant Amazon
- **MPN** — Manufacturer Part Number

### Expédition internationale / Douanes

Requis pour les expéditions internationales (dépliez la section **Expédition internationale / Douanes**) :

- **Code HS** — Code de classification de la Système harmonisé
- **Pays d'origine** — Lieu de fabrication du produit
- **Prix unitaire douanier** — Valeur déclarée par unité pour les douanes
- **Numéro de licence d'exportation** — Obligatoire uniquement pour les articles contrôlés ou restreints
- **Date d'expiration de la licence d'exportation** — Date d'expiration de la licence d'exportation

## SEO

Optimisez la visibilité de votre produit sur les moteurs de recherche.

![onglet SEO](/static/core/admin/img/help/add-product/seo-tab.webp)

- **Titre méta** — Le titre affiché dans les résultats des moteurs de recherche. Cliquez sur l'icône du globe pour traduire.
- **Description méta** — Une brève description pour les résultats de recherche (max 160 caractères). Cliquez sur l'icône du globe pour traduire.
- **Génération SEO automatique** — Cochez pour générer automatiquement le contenu SEO lorsque le produit est enregistré.

Une **prévisualisation des résultats de recherche** en direct montre exactement comment votre produit apparaîtra dans les résultats de recherche Google.

## Paramètres de la page produit

Sur l'onglet **Avancé**, la carte **Paramètres de la page produit** vous permet de contrôler l'apparence de la page du magasin de ce produit :

- **Modèle de page** — Remplacer le modèle de mise en page de la page produit du site pour ce produit unique : Classique, Pleine largeur, Focus sur la galerie, ou Numérique. Laissez-le défini sur **Utiliser le modèle du site** pour hériter de la mise en page spécifiée dans vos paramètres de conception — la plupart des produits devraient rester sur le modèle par défaut afin que les modifications de modèle s'appliquent automatiquement.
- **Afficher les produits associés** — Afficher les produits associés en bas de la page.
- **Afficher les avis** — Afficher les avis clients.
- **Afficher les spécifications** — Afficher l'onglet des spécifications.

Le champ **Type de galerie** — qui détermine comment les images du produit s'affichent (Galerie standard, Diapos, disposition en grille, galerie zoom, ou vue 360°) — est défini séparément, sur l'onglet **Médias**.

![Onglet Avancé affichant la carte Paramètres de la page produit avec une liste déroulante de modèle de page, et la carte Détails techniques ci-dessous](/static/core/admin/img/help/add-product/advanced-tab.webp)

## Canal de vente

Le champ **Canal de vente** (dans la section Statut) contrôle où le produit peut être vendu :

- **Tous les canaux** — Disponible en ligne et en magasin (POS).
- **Seulement en ligne** — Non disponible via les terminaux POS.
- **Seulement en magasin** — Non listé en ligne ; uniquement disponible dans votre magasin physique.

Un champ **Code-barres** est également disponible pour la lecture des codes-barres POS.

## Enregistrement de votre produit

Lorsque vous êtes prêt, utilisez les boutons d'enregistrement dans le coin supérieur droit. Votre produit sera visible sur le magasin une fois que son statut est défini sur **Publié**.

## Conseils

- Commencez avec le statut **Brouillon** afin de perfectionner le produit avant que les clients ne le voient.
- Téléversez plusieurs images — les produits avec plusieurs photos convertissent mieux.
- Remplissez les champs **SEO** pour améliorer la découverte dans les moteurs de recherche.
- Utilisez les **Catégories**, **Marques** et **Mots-clés** pour aider les clients à naviguer dans votre catalogue.
- Pour les produits variables (par exemple, différentes tailles ou couleurs), choisissez le type de **Produit variable** et ajoutez des variantes après avoir enregistré.
- Utilisez les **Fonctionnalités** et les **Spécifications** pour ajouter des données structurées sur le produit qui s'affichent dans des onglets dédiés sur la page produit.
- Si **Nécessite l'expédition** ne reste pas coché, regardez **Type de produit** — Spwig désactive automatiquement l'expédition pour les produits Numériques, Réservations et Chèques-cadeaux, car aucun de ceux-ci n'est physiquement envoyé.
- Définissez un **Colis de livraison préféré** pour les produits qui expédiennent toujours dans la même boîte - cela vous évite d'avoir à synchroniser le poids et les dimensions de ce produit avec la boîte que vous utilisez réellement.