---
title: Inventaire & entrepôts
---

Le système d'entrepôt vous permet de gérer l'inventaire à travers plusieurs emplacements, de définir les priorités de traitement des commandes et de suivre les niveaux de stock en temps réel. Accédez à **Produits > Entrepôts** dans la barre latérale d'administration pour gérer vos emplacements d'entrepôt.

![Liste des entrepôts](/static/core/admin/img/help/inventory-warehouses/warehouse-list.webp)

## Entrepôts

### Liste des entrepôts

La page des entrepôts affiche tous vos emplacements d'inventaire sous forme de cartes avec :

- **Nom et code** — Identifiant de l'entrepôt (par exemple, « Entrepôt principal », code « MAIN-WH»)
- **Région de vente** — Attribution de la région géographique
- **Badges de statut** — Actif/inactif, emplacement de vente au détail
- **Statistiques** — Produits stockés, priorité de traitement, pourcentage de marge de stock
- **Emplacement** — Ville et pays
- **Dernière mise à jour** — Lorsque les niveaux de stock ont été modifiés

### Création d'un entrepôt

1. Cliquez sur **+ Ajouter un entrepôt**
2. Remplissez les **Informations de base** : 
   - **Nom** — Étiquette descriptive (par exemple, « Entrepôt Est des États-Unis »)
   - **Code** — Identifiant unique court (par exemple, « US-EAST ») — doit être unique par rapport à tous les entrepôts
   - **Région de vente** — Attribuez-le à une région géographique pour le routage des commandes
   - **Actif** — Activez-le pour l'inclure dans le traitement des commandes
3. Remplissez la section **Adresse** avec l'adresse complète de l'entrepôt
4. Configurez les **Paramètres de traitement** : 
   - **Priorité de traitement** — Les numéros plus élevés = priorité plus élevée pour le traitement des commandes
   - **Pourcentage de marge de stock** — Pourcentage de stock à réserver en tant que marge de sécurité (0–100)
   - **Emplacement d'expédition** — Lien optionnel vers un emplacement de retrait si cet entrepôt prend en charge le retrait client
5. Configurez l'**Affichage client** (optionnel) : 
   - **Nom d'affichage** — Étiquette visible par le client (par exemple, « Expédié d'Australie »). Laissez vide pour utiliser le nom de l'entrepôt.
   - **Afficher sur le site web** — Affichez l'origine de cet entrepôt aux clients sur les pages de produit
6. Configurez le **Point de vente / Magasin de vente au détail** (optionnel) : 
   - **Emplacement de vente au détail** — Cochez si cet entrepôt sert également de magasin physique avec des terminaux de point de vente
   - **Nom d'affichage du point de vente** — Nom court affiché dans l'interface du point de vente
   - **Groupe de magasins** — Attribuez-le à un groupe de magasins de point de vente pour hériter des paramètres
7. Ajoutez des **Coordonnées** si nécessaire (nom, courriel, téléphone)
8. Cliquez sur **Enregistrer**

### Priorité de traitement

Lorsqu'une commande arrive, le système sélectionne le meilleur entrepôt en fonction de : 

1. **Valeur de priorité** — Les entrepôts à priorité plus élevée sont privilégiés
2. **Disponibilité du stock** — Doit avoir suffisamment de stock
3. **Correspondance de région** — Les entrepôts situés dans la région du client sont privilégiés

Par exemple, si vous avez un entrepôt aux États-Unis (priorité 100) et un entrepôt en Europe (priorité 60), les commandes américaines seront traitées par l'entrepôt américain en premier.

### Marge de stock

La marge de stock réserve un pourcentage d'inventaire qui ne sera pas vendu en ligne. Cela est utile pour : 

- Les magasins physiques qui ont besoin de stock sur le sol
- Le stock de sécurité pour éviter la survente
- L'inventaire réservé pour les commandes de gros

Un pourcentage de 10 % sur 100 unités signifie qu'il n'y a que 90 unités disponibles pour les commandes en ligne.

## Articles de stock

Les articles de stock représentent l'inventaire réel d'un produit spécifique dans un entrepôt spécifique.

### Affichage des niveaux de stock

1. Cliquez sur l'**icône de stock** sur n'importe quelle carte d'entrepôt pour voir ses articles de stock
2. Ou accédez à l'onglet **Inventaire** d'un produit pour voir le stock à travers tous les entrepôts

Chaque article de stock affiche : 

- **Nom du produit** et variante (le cas échéant)
- **En main** — Inventaire physique total
- **Alloué** — Quantité réservée pour les commandes en attente
- **Disponible** — En main moins alloué (ce qui peut être vendu)

### Comment les commandes modifient votre stock

Spwig maintient ces chiffres en conformité avec le statut de chaque commande : 

| Quelque chose se produit | En main | Alloué | Disponible |
|---|---|---|---|
| Un client passe une commande | Reste inchangé | Augmente | Diminue |
| Vous marquez la commande comme Expédiée ou Livrée | Diminue | Diminue | Reste inchangé |
| Vous annulez la commande avant l'expédition | Reste inchangé | Diminue | Augmente |
| Vous remettez une commande expédiée en traitement | Augmente | Augmente | Reste inchangé |

Si vous annulez une commande après son expédition, les marchandises ne sont pas remises en stock.

Ajoutez-les vous-même lorsqu'elles reviennent et peuvent être revendues.

Lorsque vous comptez votre stock, comptez également les marchandises des commandes que vous n'avez pas encore expédiées. Elles sont toujours **en main**.

### Ajout de stock

1. Accédez à **Produits > Articles de stock** et cliquez sur **+ Ajouter un article de stock**, ou
2. Ouvrez le formulaire d'édition d'un produit et utilisez la section en ligne **Articles de stock** en bas
3. Sélectionnez le **produit** et l'**entrepôt** (et éventuellement une **variante** pour les produits variables)
4. Saisissez la quantité **en main**
5. Définissez le **seuil de stock faible** — ce seuil par article déclenche une alerte de stock faible
6. Enregistrer

### Mouvements de stock

Chaque modification de l'inventaire est suivie en tant que **mouvement de stock** :

| Type de mouvement | Description |
|--------------|-------------|
| **Réception** | Nouveau stock reçu du fournisseur |
| **Vente** | Stock déduit pour une commande exécutée |
| **Retour** | Stock retourné par un client |
| **Ajustement** | Correction manuelle (écart de comptage) |
| **Transfert** | Déplacé entre les entrepôts |
| **Réservation** | Temporairement retenu pour un panier actif |
| **Dégât** | Passé en perte en raison d'un dommage ou d'une perte |
| **Recomptage** | Corrigé pour correspondre à un comptage physique du stock |

Les mouvements de stock fournissent une piste d'audit complète des modifications de l'inventaire. En plus de l'action **Ajuster les niveaux de stock**, Spwig propose également des actions groupées sur la liste des Articles de stock pour transférer, passer en perte et recompter le stock de nombreux articles à la fois — voir [Actions groupées de stock](/help/stock-bulk-actions).

## Suivi de l'inventaire sur les produits

### Activation du suivi de l'inventaire

Dans la section **Inventaire** d'un produit :

1. Activez **Suivre l'inventaire** pour activer la gestion du stock pour ce produit
2. Définissez le **Seuil de stock faible** — déclenche des alertes sur le tableau de bord lorsque le stock dans n'importe quel entrepôt passe en dessous de ce niveau
3. Configurez **Autoriser les commandes en attente** si vous souhaitez accepter des commandes lorsque le stock est épuisé
4. Définissez éventuellement une **Action en cas de rupture de stock** pour remplacer le comportement global du site ou de la catégorie pour ce produit spécifique

Après avoir activé le suivi, gérez les quantités de stock réelles en utilisant la section en ligne **Articles de stock** en bas du formulaire du produit, ou via **Produits > Articles de stock**.

### Stock multi-entrepôts

Lorsque le suivi de l'inventaire est activé, l'onglet Inventaire affiche les niveaux de stock dans tous les entrepôts dans un tableau récapitulatif :

- Total en main dans tous les emplacements
- Répartition par entrepôt
- Quantités disponibles après réservations et allocations

## Alertes de stock faible

Le système surveille automatiquement les niveaux de stock et vous alerte lorsque :
- Un produit passe en dessous de son **seuil de stock faible**
- Un produit atteint un **stock disponible nul**

Les alertes de stock faible apparaissent sur :
- Le **Tableau de bord de la boutique** dans la section Actions requises
- La liste des produits avec un indicateur visuel

## Conseils

- Commencez avec un seul entrepôt et ajoutez-en d'autres à mesure que votre entreprise se développe.
- Définissez les priorités d'exécution en fonction de la vitesse et du coût d'expédition vers chaque région.
- Utilisez des tampons de stock pour les points de vente au détail afin d'assurer la disponibilité du stock en rayon.
- Examinez régulièrement les mouvements de stock pour identifier les pertes ou les écarts.
- Définissez les seuils de stock faible en fonction de votre délai de réapprovisionnement — s'il faut 2 semaines pour réapprovisionner, définissez le seuil pour couvrir 2 semaines de ventes.
- Activez le suivi de l'inventaire avant de passer en production pour éviter les surventes.