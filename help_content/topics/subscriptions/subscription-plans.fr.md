---
title: Plans d'abonnement
---

Les plans d'abonnement vous permettent d'offrir une facturation récurrente pour vos produits — idéal pour les consommables, les services, les coffrets sélectionnés ou tout produit que les clients achètent de manière répétée. Ce guide explique comment créer et configurer des plans, définir des paliers de prix, ajouter des périodes d'essai et attacher des options facultatives.

## Démarrage

Accédez à **Abonnements > Plans d'abonnement** dans la barre latérale d'administration. La liste des plans affiche tous vos plans avec leur modèle de tarification, le nombre d'abonnés actifs et leur statut de visibilité.

![Liste des plans d'abonnement](/static/core/admin/img/help/subscription-plans/plan-list.webp)

Pour créer un nouveau plan, cliquez sur le bouton **Créer avec l'assistant** — cela ouvre l'assistant de création de plan, qui vous guide à travers la configuration étape par étape. Le bouton **+ Ajouter un plan** à côté ouvre un formulaire vierge pour les marchands qui préfèrent configurer tout manuellement.

Un plan à lui seul n'est pas achetable — c'est un modèle. Une fois que vous l'avez construit ici, attachez-le à un ou plusieurs produits depuis l'onglet **Abonnements** du produit (uniquement pour les produits Simples, Variables et Numériques) afin que les clients puissent réellement s'abonner. Consultez [Vendre des produits en abonnement](/help/selling-products-as-subscriptions) pour cette étape.

## L'éditeur de plan

L'ouverture d'un plan existant (cliquez sur son nom, ou sur l'icône de crayon, depuis la liste) vous mène à l'éditeur de plan. L'en-tête affiche le nom du plan, son modèle de tarification, les badges de statut **Actif**/**Inactif** et **Public**/**Privé**, ainsi que la date de création. Les deux boutons dans le coin supérieur droit de l'en-tête enregistrent vos modifications — l'icône de cercle avec une coche enregistre et retourne à la liste, l'icône de coche simple enregistre et vous garde sur la page afin que vous puissiez continuer à éditer.

Sous l'en-tête, une bande de statistiques résume le plan d'un coup d'œil : **Abonnements actifs**, **Paliers de prix**, **Options** et **Revenu total**.

Le reste du formulaire est organisé en cinq onglets :

| Onglet | Contenu |
|--------|---------|
| **Général** | Informations du plan (nom, slug, description) et Statut (actif/public) |
| **Tarification** | Configuration de la tarification, Période d'essai et Limites & Restrictions |
| **Paliers & Options** | Les éditeurs de Paliers de prix et d'Options |
| **Cycle de vie** | Politique d'annulation et Comportement de changement de plan |
| **Avancé** | Intégration du fournisseur et Statistiques |

Les sections ci-dessous détaillent les paramètres de chaque onglet. Lorsque vous créez un tout nouveau plan directement depuis **+ Ajouter un plan** (plutôt que l'assistant), les mêmes champs apparaissent dans un formulaire unique défilable au lieu d'onglets — enregistrez le plan une fois et rouvrez-le pour obtenir l'éditeur complet avec onglets.

## Informations du plan (onglet Général)

La carte **Informations du plan** capture l'identité de base de votre plan.

- **Nom du plan** — Le nom que les clients voient lors de l'abonnement. Cliquez sur l'icône de globe pour ajouter des traductions pour d'autres langues de la boutique.
- **Slug** — Un identifiant compatible avec les URL généré automatiquement à partir du nom (par exemple, `premium-plan`). Il est utilisé en interne et dans les intégrations.
- **Description** — Texte facultatif décrivant ce que le plan inclut. Prend en charge les traductions.

La carte **Statut** sur le même onglet contrôle les bascules **Actif** et **Public** — voir [Visibilité et statut](#visibility-and-status) ci-dessous.

![Onglet Général de l'éditeur de plan](/static/core/admin/img/help/subscription-plans/edit-form-general-tab.webp)

## Modèle de tarification (onglet Tarification)

La carte **Configuration de la tarification** contrôle la structure de la tarification pour ce plan :

| Modèle de tarification | Idéal pour |
|------------------------|------------|
| **Tarification par paliers** | Offrir des options d'engagement mensuelles, trimestrielles et annuelles avec des remises pour les durées plus longues |
| **Basé sur la quantité** | Tarification par siège ou par utilisateur où le total évolue avec la quantité (par exemple, licences d'équipe) |
| **Tarif fixe** | Un prix fixe unique sans variations |

Pour les plans **Basés sur la quantité**, cochez **Autoriser la quantité** et définissez la **Quantité minimale** (nombre minimal de sièges requis) et éventuellement une **Quantité maximale** pour limiter le nombre de sièges qu'un abonné peut acheter.

[![](https://www.spwig.com/static/core/admin/img/help/subscription-plans/edit-form-pricing-tab.webp)](/static/core/admin/img/help/subscription-plans/edit-form-pricing-tab.webp)

## Tarifs par tranches (onglet Tranches & Accessoires)

Les tranches de tarification définissent la fréquence de facturation et les options de remise disponibles pour les clients sur ce plan. Ajoutez-les dans la carte **Tranches de tarification** de l'onglet **Tranches & Accessoires**, à côté de l'éditeur d'accessoires.

Chaque tranche comporte les champs suivants :

- **Nom de la tranche** — Étiquette affichée aux clients (par exemple, `Mensuel`, `Annuel - Économisez 20 %`). Prise en charge des traductions.
- **Cycle de facturation** — Fréquence à laquelle le client est facturé : Journalier, Hebdomadaire, Mensuel, Trimestriel, Semestriel ou Annuel.
- **Intervalle de facturation** — Multiplicateur du cycle de facturation. Défini sur `2` avec Mensuel pour facturer tous les 2 mois.
- **Pourcentage de remise** — La remise appliquée au prix du produit pour cette tranche. Défini sur `0` pour le prix plein, ou `20` pour une remise de 20 %. Cette remise s'ajoute à toute remise en cours sur le produit lui-même.
- **Tranche par défaut** — Cochez une tranche comme par défaut pour la sélectionner automatiquement pour les clients lorsqu'ils consultent les options d'abonnement.

La remise s'applique dès le tout premier cycle de facturation du client, et non seulement lors des renouvellements — une tranche avec une remise de 20 % facture 20 % de moins dès le premier jour (ou dès la première facture après un essai, si le plan en comporte un).

### Exemple : plan à tranches avec trois options

Pour un plan d'abonnement "Café Club" : 

| Nom de la tranche | Cycle de facturation | Remise |
|-----------|---------------|----------|
| Mensuel | Mensuel | 0 % |
| Trimestriel - Économisez 10 % | Trimestriel | 10 % |
| Annuel - Économisez 20 % | Annuel | 20 % |

## Accessoires du plan (onglet Tranches & Accessoires)

Les accessoires sont des options supplémentaires que les abonnés peuvent ajouter à leur plan. Ajoutez-les dans la carte **Accessoires**, directement sous les tranches de tarification sur le même onglet : 

- **Nom de l'accessoire** — Nom affiché aux clients. Prise en charge des traductions.
- **Description** — Ce que l'accessoire fournit.
- **Prix** — Coût de l'accessoire.
- **Fréquence de facturation** — Indiquez si l'accessoire est facturé **par cycle de facturation** (récurrent) ou **une fois** au début de l'abonnement.
- **Autoriser la quantité** — Activez pour permettre aux clients d'acheter plusieurs unités de l'accessoire.
- **Obligatoire** — Cochez pour inclure automatiquement l'accessoire sur tous les nouveaux abonnements. Les accessoires obligatoires ne peuvent pas être supprimés par le client.

[![](https://www.spwig.com/static/core/admin/img/help/subscription-plans/edit-form-tiers-addons-tab.webp)](/static/core/admin/img/help/subscription-plans/edit-form-tiers-addons-tab.webp)

## Période d'essai (onglet Tarifs)

Une période d'essai permet aux clients d'essayer votre abonnement avant leur première facture complète. Configurez-la dans la carte **Période d'essai**, sous la configuration de tarification : 

- **Durée de la période d'essai (jours)** — Nombre de jours d'essai gratuits. Définissez sur `0` pour désactiver les essais. La limite est de 365 jours.
- **Prix d'essai** — Prix réduit optionnel pendant l'essai (par exemple, 1 $ pour le premier mois). Laissez vide pour un essai totalement gratuit.

## Limites et restrictions (onglet Tarifs)

La carte **Limites & Restrictions**, également sur l'onglet Tarifs, contient : 

- **Nombre maximum de cycles de facturation** — Nombre total de cycles de facturation avant la fin automatique de l'abonnement. Laissez vide pour une facturation illimitée. Utile pour les plans à plusieurs versements ou les abonnements à durée limitée.

**Frais de mise en service** et **Ordre de tri** ne font pas partie de cette carte — ils sont définis une fois, lors de la création initiale du plan via le **Processus de création**, et ne peuvent pas être modifiés à partir de l'écran de modification par la suite. Si vous avez besoin d'ajuster l'une de ces valeurs, désactivez le plan et recréez-le avec le processus plutôt que d'éditer le plan existant. Notez que les frais de mise en service ne sont pas encore facturés automatiquement lors de la validation dans cette version — traitez le champ comme réservé à une mise à jour future plutôt qu'en tant que frais fonctionnels.

## Politique de désabonnement (onglet Cycle de vie)

Contrôlez comment les clients peuvent désabonner leur abonnement dans la carte **Politique de désabonnement** :

| Politique | Description |
|--------|-------------|
| **Annulation à tout moment** | Les clients peuvent annuler immédiatement à tout moment |
| **Annulation à la fin de la période** | L'annulation prend effet à la fin de la période payée — les clients conservent l'accès jusqu'à l'expiration |
| **Engagement minimum requis** | Les clients doivent compléter un nombre minimum de cycles de facturation avant d'annuler |

Paramètres supplémentaires :

- **Engagement minimum (Cycles)** — Lors de l'utilisation de la politique d'engagement, définissez le nombre de cycles de facturation requis (par exemple, `3` pour un minimum de 3 mois).
- **Délai de grâce (Jours)** — Nombre de jours d'accès continu après un échec de paiement avant que l'abonnement ne soit suspendu. Définissez sur `0` pour une suspension immédiate.
- **Période de réactivation (Jours)** — Nombre de jours après l'annulation pendant lesquels un client peut réactiver son abonnement sans avoir à s'abonner à nouveau depuis le début.

## Comportement lors du changement de plan (Onglet Cycle de vie)

La carte **Comportement lors du changement de plan**, située sous la Politique d'annulation, contrôle ce qui se passe lorsque les clients passent d'un plan à un autre (mise à niveau ou rétrogradation) :

- **Comportement lors de la mise à niveau** — Définissez sur **Immédiat** (facturation du montant prorata maintenant) ou **Au renouvellement** (changement à la prochaine date de facturation).
- **Comportement lors de la rétrogradation** — Définissez sur **Immédiat** (application d'un avoir à la prochaine facture) ou **Au renouvellement** (changement à la prochaine date de facturation).

![Onglet Cycle de vie de l'éditeur de plans](/static/core/admin/img/help/subscription-plans/edit-form-lifecycle-tab.webp)

## Onglet Avancé

L'onglet **Avancé** contient des paramètres dont vous aurez rarement besoin au quotidien :

- **Intégration du fournisseur** — Associez ce plan aux identifiants de plan/prix de vos fournisseurs de paiement (par exemple, `{"stripe": "price_xxx", "paypal": "P-xxx"}`), pour les magasins qui gèrent les abonnements nativement via le fournisseur plutôt que via le moteur de facturation de Spwig.
- **Statistiques** — Chiffres en lecture seule : **Abonnements actifs**, **Revenu total** et les horodatages **Créé le** / **Mis à jour le** du plan. Ces éléments reflètent la bande de statistiques en haut de la page.

![Onglet Avancé de l'éditeur de plans](/static/core/admin/img/help/subscription-plans/edit-form-advanced-tab.webp)

## Visibilité et statut (Onglet Général)

- **Actif** — Décochez pour désactiver un plan afin qu'aucun nouvel abonnement ne puisse être créé. Les abonnements existants ne sont pas affectés.
- **Public** — Décochez pour masquer le plan des pages destinées aux clients (utile pour les plans internes ou anciens sur lesquels les abonnés existants restent inscrits).

## Conseils

- Utilisez une **période d'essai** pour réduire l'hésitation — même une courte période d'essai gratuite de 7 jours peut améliorer considérablement les taux de conversion sur les produits d'abonnement.
- Mettez en place **trois niveaux de tarification** (mensuel, trimestriel, annuel) avec des remises croissantes pour encourager les engagements annuels et améliorer votre trésorerie.
- Pour les abonnements basés sur des services, définissez la **Politique d'annulation** sur **Annulation à la fin de la période** afin que les clients conservent l'accès pendant leur période payée — cela semble équitable et réduit les litiges de paiement.
- Maintenez le **Délai de grâce** à 3–7 jours en cas d'échec de paiement. Cela donne aux clients le temps de mettre à jour leur moyen de paiement avant de perdre l'accès.
- Utilisez l'indicateur **Requis** sur les options supplémentaires avec parcimonie — n'utilisez-le que pour les éléments véritablement obligatoires (par exemple, un accord de service), et non comme un moyen d'augmenter les prix.
- Désactivez les plans sans abonnés plutôt que de les supprimer — cela préserve les données historiques pour les clients qui se sont abonnés précédemment.