---
title: Programme de fidélité
---

Le programme de fidélité vous permet de récompenser les clients pour leurs achats et leur implication via un système de points. Les clients gagnent des points, passent à des niveaux supérieurs et échangent des récompenses. Accédez à **Marketing > Programme de fidélité** dans la barre latérale d'administration.

![Tableau de bord de fidélité](/static/core/admin/img/help/loyalty-program/loyalty-dashboard.webp)

## Tableau de bord de fidélité

Le tableau de bord vous offre un aperçu complet de votre programme de fidélité :

### Métriques clés

- **Membres totaux** — Nombre total de clients inscrits
- **Membres actifs (30j)** — Membres ayant gagné ou échangé des points au cours des 30 derniers jours
- **Points non réclamés** — Total des points non échangés de tous les membres
- **Taux d'échange** — Pourcentage des points gagnés qui ont été échangés
- **Points gagnés (30j)** — Points gagnés au cours des 30 derniers jours
- **Points échangés (30j)** — Points échangés au cours des 30 derniers jours
- **Moyenne de points/membre** — Solde moyen de points par membre
- **Règles actives** — Nombre de règles de gain actives en ce moment

### Actions rapides

Le tableau de bord dispose de cartes de raccourci pour gérer tous les aspects du programme :
- **Membres** — Afficher et gérer les membres de fidélité
- **Niveaux** — Configurer les niveaux de membre
- **Récompenses** — Configurer le catalogue de récompenses
- **Échanges** — Afficher l'historique des échanges
- **Règles** — Configurer la manière dont les points sont gagnés
- **Badges** — Gérer les badges d'accomplissement
- **Campagnes** — Lancer des campagnes de fidélité spéciales
- **Segments** — Créer des segments de membres pour cibler

### Graphiques et analyse

- **Tendance d'inscription des membres** — Inscriptions de nouveaux membres au fil du temps
- **Points gagnés vs échangés** — Suivre le solde du flux de points
- **Répartition des niveaux** — Voir comment les membres sont répartis entre les niveaux

## Configuration du programme

### Étape 1 : Créer des niveaux

Les niveaux définissent les niveaux de membre avec des avantages croissants :

1. Accédez à **Fidélité > Niveaux**
2. Créez des niveaux tels que Bronze, Argent, Or, Platine
3. Pour chaque niveau, définissez :
   - **Nom** — Nom d'affichage du niveau
   - **Classement** — Ordre de tri (plus petit classement = niveau inférieur, par exemple, Bronze = 1, Argent = 2)
   - **Couleur** — Couleur d'accentuation visuelle affichée sur les badges des membres
   - **Points minimum gagnés** — Points de vieillardise à gagner pour obtenir ce niveau
   - **Montant minimum de dépenses** — Montant total des dépenses pour obtenir ce niveau
   - **Nombre minimum de commandes** — Nombre de commandes pour obtenir ce niveau
   - **Multiplicateur de points** — Taux de gain supplémentaire pour les membres de ce niveau (par exemple, 2,0 = 2x de points)

Un membre est éligible à un niveau si **l'une** des trois seuils est remplie. Vous pouvez utiliser un seul seuil ou les combiner tous les trois.

### Étape 2 : Configurer les règles de gain

Les règles définissent comment les clients gagnent des points :

1. Accédez à **Fidélité > Règles**
2. Créez des règles en utilisant l'une des quatre sortes de règles :

| Type de règle | Description | Exemple |
|-----------|-------------|---------|
| **Achats** | Points par montant dépensé | 1 point par $1 |
| **Article** | Points par article acheté | 50 points par produit dans une catégorie spécifique |
| **Action** | Points pour une action spécifique | 200 points pour la souscription |
| **Événement** | Points pour un événement calendrier | Points de bonus pour anniversaire |

3. Configurez les paramètres supplémentaires de la règle :
   - **Portée / Filtres de portée** — Limiter la règle à des produits, catégories ou niveaux de clients spécifiques
   - **Montant minimum de commande** — Valeur minimale du panier pour que la règle s'applique
   - **Niveaux autorisés** — Restreindre la règle à des niveaux de membre spécifiques
   - **Est exclusif** — Lorsqu'activé, cette règle ne peut pas être cumulée avec d'autres règles
   - **Jours de points en attente** — Nombre de jours avant que les points gagnés ne deviennent disponibles (utile pour tenir compte de la fenêtre de retour)
   - **Jours d'expiration des points** — Nombre de jours après la génération avant que les points ne expirent (laissez vide pour pas d'expiration)
   - **Date de début / de fin** — Restreindre la règle à une plage de dates

### Étape 3 : Configurer les récompenses

Les récompenses sont ce que les clients peuvent échanger contre des points :

1. Accédez à **Fidélité > Récompenses**
2. Créez des récompenses comme :
   - **Coupon de $5 de réduction** — 500 points
   - **Livraison gratuite** — 300 points
   - **Remise de 10 %** — 1000 points

> **Les récompenses de code promo ne peuvent pas être utilisées pour le moment.** Une récompense dont le **Type de récompense** est défini sur **Code promo** — comme les exemples de coupon de 5 $ de réduction ou de 10 % de réduction ci-dessus — échoue actuellement lors de la rédemption.

Le membre voit un message d'erreur clair et ses points sont automatiquement restitués à son solde, donc rien n'est perdu, mais la récompense n'est pas encore utilisable.

Il s'agit d'une correction délibérée : la rédemption signalait auparavant un succès tout en déduisant silencieusement les points et sans rien émettre.

Si des membres mentionnent qu'une rédemption « ne fonctionne pas », c'est cela — ce n'est pas un nouveau problème.

Les récompenses de remise recommenceront à fonctionner dans une prochaine version.

Cela n'affecte pas les récompenses de livraison gratuite, de produit gratuit ou d'expérience/avantage.

### Étape 4 : Créer des badges (Facultatif)

Les badges reconnaissent les réalisations des clients :

1. Accédez à **Fidélité > Badges**
2. Créez des badges pour les jalons :
   - **Premier achat** — Attribué après la première commande
   - **Grand dépensier** — Attribué après avoir dépensé 500 $ ou plus
   - **Client fidèle** — Attribué après 10 commandes

Les badges peuvent inclure des attributions de points bonus lorsqu'ils sont obtenus.

## Gestion des membres

### Liste des membres

Affichez tous les membres du programme de fidélité avec leurs :
- Niveau et statut actuels
- Solde de points
- Date d'inscription
- Activité récente

### Meilleurs gagnants de points

Le tableau de bord met en avant vos membres les plus actifs avec un classement affichant le rang, le nom, le niveau et les points gagnés sur la période.

### Transactions récentes

Un journal des transactions affiche toutes les activités de points récentes. Les types de transactions incluent :

| Type | Signification |
|------|---------|
| **Gain** | Points crédités suite à un achat éligible ou à une règle |
| **Rédemption** | Points dépensés pour une récompense |
| **Bonus** | Points supplémentaires issus d'un badge, d'une campagne ou d'une attribution manuelle |
| **Ajustement** | Correction manuelle des points effectuée par un membre du personnel |
| **Révocation** | Points retirés (par exemple, après l'annulation d'une commande) |
| **Expiration** | Points dont la date d'expiration est dépassée |

### Ajustements manuels des points

Vous pouvez ajouter ou déduire manuellement des points pour n'importe quel membre :

1. Ouvrez la page de détails du membre
2. Cliquez sur **Ajuster les points**
3. Saisissez le montant des points (positif pour ajouter, négatif pour déduire)
4. Saisissez une raison pour l'ajustement
5. Cliquez sur **Enregistrer**

L'ajustement est enregistré en tant que transaction et est visible dans l'historique des transactions du membre.

## Campagnes

Les campagnes de fidélité vous permettent de lancer des promotions spéciales :
- **Week-ends à points doubles** — Augmentation temporaire des taux de gain
- **Événements de points bonus** — Attribution de points supplémentaires pour des actions spécifiques
- **Promotions de montée de niveau** — Abaissement du seuil pour l'avancement de niveau

## Conseils

- Commencez par des règles de gain simples (1 point par 1 $ dépensé) et élargissez-les au fil du temps.
- Fixez des seuils de récompense atteignables pour maintenir l'engagement des membres — si les récompenses semblent inaccessibles, les membres perdent leur intérêt.
- Utilisez les badges pour gamifier l'expérience et encourager des comportements spécifiques.
- Surveillez le Taux de rédemption — un programme sain a un taux de rédemption de 10 à 30 %.
- Lancez des campagnes pendant les périodes creuses pour stimuler l'engagement.
- Utilisez le graphique des Points gagnés par rapport aux Points rédimés pour vous assurer que votre programme est durable.