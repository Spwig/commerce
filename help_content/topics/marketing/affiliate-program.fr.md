---
title: Programme d'affiliation
---

Le programme d'affiliation vous permet de recruter des partenaires qui promeuvent vos produits et gagnent des commissions sur les ventes qu'ils génèrent. Les affiliés partagent des liens de parrainage uniques, et Spwig suit automatiquement les clics, attribue les commandes et calcule les commissions.

![Programmes d'affiliation](/static/core/admin/img/help/affiliate-program/program-list.webp)

## Fonctionnement

1. Vous créez un ou plusieurs **programmes d'affiliation** avec des taux de commission et des règles
2. Les affiliés **s'inscrivent** via un portail public ou sont ajoutés manuellement
3. Chaque affilié reçoit un **lien de parrainage unique** avec un code de suivi
4. Lorsqu'un client clique sur le lien et effectue un achat, une **commission** est enregistrée
5. Vous examinez et approuvez les commissions, puis traitez les **paiements**

## Création d'un programme

Accédez à **Marketing > Programmes d'affiliation** et cliquez sur **Ajouter un programme**.

### Paramètres du programme

| Paramètre | Description |
|---------|-------------|
| **Nom** | Nom du programme visible par les affiliés (ex. : « Programme partenaires ») |
| **Type de commission** | **Pourcentage** de la valeur de la vente ou montant **Fixe** par vente |
| **Taux de commission** | Le pourcentage ou le montant fixe gagné par les affiliés |
| **Durée de vie du cookie** | Nombre de jours pendant lesquels le cookie de suivi de parrainage reste actif (par défaut : 30 jours) |
| **Paiement minimum** | Gains minimaux requis avant qu'un affilié puisse demander un paiement |
| **Approbation automatique des affiliés** | Accepter automatiquement les nouvelles demandes d'affiliation ou exiger une approbation manuelle |
| **Statut** | Actif, en pause ou fermé |

### Types de commission

- **Pourcentage** — Les affiliés gagnent un pourcentage de ce que le client a payé pour les marchandises, après toutes les remises et sans les frais de livraison ni la taxe (ex. : 10 % des marchandises vendues pour 100 $ = 10 $ de commission)
- **Fixe** — Les affiliés gagnent un montant forfaitaire par vente, quel que soit le montant de la commande (ex. : 5 $ par vente)

## Gestion des affiliés

Accédez à **Marketing > Affiliés** pour afficher et gérer les comptes d'affiliés.

### Détails de l'affilié

Chaque affilié possède :
- **Code d'affilié** — Un code unique utilisé dans les URL de parrainage (généré automatiquement ou personnalisé)
- **Lien de parrainage** — L'URL de suivi complète partagée par l'affilié (ex. : `yourstore.com/?ref=CODE`)
- **Statut** — En attente, approuvé ou rejeté
- **Méthode de paiement** — La manière dont l'affilié reçoit ses paiements (PayPal ou virement bancaire)
- **Appartenance au programme** — Les programmes auxquels l'affilié appartient

### Ajout manuel d'affiliés

1. Cliquez sur **Ajouter un affilié**
2. Sélectionnez un compte client existant ou créez-en un nouveau
3. Attribuez l'affilié à un ou plusieurs programmes
4. Définissez le code d'affilié (ou laissez vide pour une génération automatique)

### Portail des affiliés

Les affiliés accèdent à un portail public où ils peuvent :
- Consulter leur tableau de bord avec les gains et les statistiques de clics
- Copier leurs liens de parrainage
- Suivre l'historique des commissions
- Demander des paiements

L'URL du portail est automatiquement disponible à l'adresse `/affiliate/` sur votre boutique.

## Suivi et commissions

### Fonctionnement du suivi

1. Un client clique sur le lien de parrainage d'un affilié
2. Un cookie de suivi est défini dans le navigateur du client (valable pendant la durée de vie du cookie configurée)
3. Si le client passe une commande dans le délai de validité du cookie, la commande est attribuée à l'affilié
4. Un enregistrement de commission est créé avec le statut **En attente**

### Statuts des commissions

| Statut | Description |
|--------|-------------|
| **En attente** | Commission enregistrée, en attente d'examen |
| **Approuvée** | Vérifiée et prête pour le paiement |
| **Rejetée** | Commission refusée (ex. : commande frauduleuse ou article retourné) |
| **Payée** | Commission incluse dans un paiement terminé |

### Examen des commissions

Accédez à **Marketing > Commissions** pour examiner les commissions en attente :

1. Vérifiez les détails de la commande pour confirmer que la vente est légitime
2. Cliquez sur **Approuver** pour confirmer, ou **Rejeter** avec une raison
3. Les commissions approuvées s'accumulent dans le solde de paiement de l'affilié

## Paiements

Lorsque le solde de commissions approuvées d'un affilié atteint le seuil de paiement minimum, vous pouvez traiter un paiement.

### Traitement des paiements

1.

Accédez à **Marketing > Paiements**
2.

Sélectionnez les affiliés ayant un solde disponible
3.

Choisissez le mode de paiement : 
  - **PayPal** — Envoyez des fonds directement à l'e-mail PayPal de l'affiliate 
  - **Virement bancaire** — Enregistrez un virement bancaire manuel 
4.

Confirmez et traitez le paiement 
5.

Le statut du paiement passe à **Terminé** et les commissions sont marquées comme **Payées**

### Fournisseurs de paiement

Spwig s'intègre avec des fournisseurs de paiement pour des paiements automatisés : 
- **PayPal** — Paiements de masse automatisés via l'API PayPal 
- **Airwallex** — Paiements internationaux avec des taux de change compétitifs 
- **Manuel** — Enregistrez les paiements effectués en dehors de Spwig

## Liens de parrainage

Le lien de parrainage de chaque affilié suit ce modèle : 

```
https://votreboutique.com/?ref=CODE_AFFILIÉ
```

Les affiliés peuvent également créer des liens vers des produits ou catégories spécifiques : 

```
https://votreboutique.com/products/nom-de-baskets/?ref=CODE_AFFILIÉ
```

Le paramètre `ref` fonctionne sur n'importe quelle page : le cookie de suivi est défini indépendamment de la page d'atterrissage.

## Analyse des performances

Le tableau de bord du programme d'affiliation affiche : 
- **Clics totaux** — Le nombre de fois où les liens de parrainage ont été cliqués 
- **Commandes totales** — Les commandes attribuées aux affiliés 
- **Commission totale** — Somme de toutes les commissions (en attente, approuvées et payées) 
- **Affiliés actifs** — Nombre d'affiliés approuvés en train de générer des parrainages

## Conseils

- Commencez par une **commission basée sur un pourcentage** (5 à 15 %) — cela s'échelonne naturellement avec la valeur de la commande et est facile à comprendre pour les affiliés. 
- Fixez une **durée de vie du cookie de 30 jours** en tant que base — cela donne aux clients le temps de revenir et de finaliser leur achat tout en attribuant la vente à l'affiliate. 
- Activez la **soumission automatique** pour les programmes publics afin de réduire les frottements, ou utilisez l'approbation manuelle pour les programmes réservés aux invitations où vous souhaitez vérifier chaque affiliate. 
- Fixez un **montant minimum de paiement** raisonnable (par exemple, 25 à 50 $) pour éviter de traiter de nombreuses petites transactions. 
- Personnalisez le **portail d'affiliate** pour qu'il corresponde à votre marque — les affiliates sont plus enclins à promouvoir votre boutique lorsqu'expérience semble professionnelle. 
- Surveillez régulièrement les commissions pour repérer des **schémas de fraude** tels que des parrainages en propre, des taux de retour anormalement élevés ou des volumes de clics suspects.