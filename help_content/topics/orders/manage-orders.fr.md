---
title: Gestion des commandes
---

Ce guide couvre tout ce que vous avez besoin pour gérer les commandes clients : des commandes nouvelles à l'examen jusqu'au traitement des envois et à la gestion des remboursements.

## Liste des commandes

Accédez à **Commandes > Toutes les commandes** dans la barre latérale pour voir toutes les commandes. La liste affiche le numéro de chaque commande, son statut, le client, le montant total et la date.

![Liste des commandes](/static/core/admin/img/help/manage-orders/order-list.webp)

Utilisez les filtres en haut pour réduire les commandes par statut, plage de dates, ou chercher par numéro de commande ou nom du client.

## Détail de la commande

Cliquez sur n'importe quelle commande pour ouvrir sa page de détail. Ici, vous trouverez tout ce qui concerne la commande organisé en sections claires.

![Détail de la commande](/static/core/admin/img/help/manage-orders/order-detail.webp)

### Informations sur la commande

La section supérieure affiche :

- **Numéro de commande** — L'identifiant unique de cette commande
- **Statut** — Statut actuel de la commande (En attente, En cours, Expédiée, Livrée, Annulée, Remboursée)
- **Paiement** — Statut de paiement (Non payé, Partiellement payé, Payé, Remboursé, Partiellement remboursé, Échoué, En attente)
- **Source** — Comment le client est arrivé : Direct, Partenariat, Email, Réseaux sociaux, Programme de fidélité, Recherche organique, Campagne UTM
- **Test** — Une étiquette **TEST** apparaît sur les commandes passées via des comptes de paiement de test/sandboxes
- **Client** — Nom et courriel du client ayant passé la commande
- **Créé** — Quand la commande a été passée

### Articles de commande

La section des articles liste tout ce que le client a commandé :

- Nom du produit et SKU
- Quantité commandée
- Prix unitaire et total de la ligne
- Toute remise appliquée

### Détails du paiement

Affiche la méthode de paiement utilisée, l'ID de transaction et le statut de paiement. Pour les commandes en attente de paiement, vous pouvez surveiller ici le statut du fournisseur de paiement.

#### Commandes partiellement payées

Une commande est **Partiellement payée** lorsqu'un paiement est arrivé mais ne couvre pas le montant total. Cela signifie généralement qu'une carte-cadeau ou un crédit magasin utilisé pour la commande n'est plus disponible, par exemple parce que le client a modifié son panier et l'a utilisé pour une commande plus récente. **Montant payé** affiche ce que vous avez reçu.

Ne faites pas encore l'expédition de la commande. Ouvrez ses notes pour voir combien reste dû, puis faites l'une des actions suivantes :

- **Récupérez le reste** — Organisez le montant manquant avec le client. Lorsque vous l'avez, cliquez sur **Marquer comme payé** et enregistrez comment il a été payé.
- **Remboursez le paiement** — Remboursez-le dans l'application Marchand Spwig.

Vous trouverez ces commandes sous **En attente de paiement** en haut de la liste des commandes.

#### Notes sur les paiements atypiques

Spwig ajoute une note privée à une commande lorsqu'un paiement a besoin de votre attention. Les clients ne peuvent pas voir ces notes. Vous en obtenez une lorsque :

- une commande n'est payée qu'en partie
- un paiement arrive pour une commande déjà annulée
- un paiement arrive pour une commande que le client a remplacée par une commande plus récente
- un deuxième paiement arrive pour une commande déjà payée. Remboursez-y ce paiement dans le tableau de bord de votre fournisseur de paiement, car il n'en fait pas partie des paiements de la commande dans Spwig.

### Adresse de livraison

L'adresse de livraison du client. Si l'adresse de facturation est différente, les deux sont affichées.

Le mode d'expédition choisi par le client, comme la livraison express ou le retrait en magasin, est indiqué à côté du coût d'expédition dans les totaux de la commande. Les commandes passées avant Spwig 1.9.1 n'affichent pas cela.

## Cycle de vie des commandes

Les commandes passent généralement par ces statuts :

1. **En attente** — Nouvelle commande reçue, en attente de confirmation de paiement
2. **En cours** — Paiement confirmé, préparation pour l'expédition
3. **Expédiée** — Commande envoyée avec des informations de suivi
4. **Livré** — Le client a reçu la commande
5. **Annulé** — Commande annulée avant l'exécution
6. **Remboursé** — La commande a été remboursée

## Traitement d'une commande

### 1. Vérifiez la commande

Vérifiez que :

- Les articles et quantités sont corrects
- L'adresse de livraison est complète
- Le paiement a été reçu
- Toutes les notes du client ont été traitées

### 2. Créez un envoi

Pour expédier la commande :

1.

Cliquez sur **Créer un envoi** sur la page de détail de la commande
2.

Sélectionnez quels articles inclure (pour des envois partiels, sélectionnez uniquement certains articles)
3.

Choisissez le transporteur et le service d'expédition
4.

Saisissez le numéro de suivi
5.

Cliquez sur **Enregistrer l'expédition**

Le statut de la commande est automatiquement mis à jour en **Expédiée** et le client reçoit un e-mail de notification d'expédition avec les informations de suivi.

### 3. Marquer comme Livrée

Une fois que le client confirme la livraison ou que le suivi indique que la livraison a été effectuée, mettez à jour le statut en **Livrée**.

## Actions sur les commandes

### Ajouter des notes

Ajoutez des notes internes ou des messages visibles par le client :

1. Faites défiler jusqu'à la section **Notes** sur la page de détail de la commande
2. Saisissez votre message
3. Choisissez s'il s'agit d'une note interne (réservée au personnel) ou d'une notification au client
4. Cliquez sur **Ajouter une note**

Les notes visibles par le client déclenchent une notification par e-mail.

### Traitement d'un remboursement

Vous pouvez rembourser une commande en trois endroits :

- **Dans l'application Spwig Merchant** — Ouvrez la commande et remboursez-la intégralement ou partiellement. L'argent est restitué par le même moyen de paiement : d'abord sur les cartes cadeaux et le crédit en magasin, puis sur la carte bancaire ou le fournisseur de paiement.
- **En caisse** — Remboursez la commande entière ou des articles individuels. Le caissier peut remettre de l'espèce, ou renvoyer l'argent sur la carte bancaire, la carte cadeau ou le fournisseur de paiement d'origine.
- **Dans l'administration** — Allez dans **Commandes > Remboursements**. Utilisez cette option pour finaliser les remboursements et pour enregistrer ceux que vous avez effectués vous-même.

Spwig additionne tous les remboursements, de sorte que vous ne pouvez pas rembourser plus que le montant payé par le client. Le client reçoit un e-mail pour chaque remboursement. Si vous remboursez l'intégralité d'une commande avant son expédition, son statut passe à **Remboursée** et ses articles peuvent être revendus.

Effectuez les remboursements des paiements en ligne dans Spwig, et non dans le tableau de bord de votre fournisseur de paiement. Spwig ne détecte pas les remboursements effectués là-bas.

#### Enregistrer un remboursement effectué par vos soins

Effectuez cette opération si vous avez remboursé le client en dehors de Spwig, par exemple par virement bancaire ou sur un terminal de paiement séparé :

1. Allez dans **Commandes > Remboursements** et cliquez sur **Ajouter un remboursement**
2. Choisissez la commande, la raison et le montant
3. Définissez le statut sur **Terminé**
4. Enregistrez

#### Si le fournisseur de paiement ne répond pas

Parfois, il n'est pas clair si le fournisseur a effectué le remboursement, par exemple en raison d'une interruption de connexion. Le remboursement reste alors en cours de traitement (**Processing**), et Spwig vous indique quoi faire :

- **Rembourser le même montant à nouveau.** Spwig finalise le même remboursement, et le client n'est pas payé deux fois. Cela fonctionne pendant 20 heures avec la plupart des fournisseurs.
- **Ou consultez le tableau de bord du fournisseur.** Puis allez dans **Commandes > Remboursements**, sélectionnez le remboursement et choisissez l'action indiquant si le fournisseur l'a effectué.

En attendant, vous ne pouvez pas effectuer un autre remboursement pour cette commande.

### Annulation d'une commande

Pour annuler :

1. Cliquez sur **Annuler la commande**
2. Sélectionnez une raison d'annulation
3. Choisissez si vous souhaitez réapprovisionner les articles
4. Confirmez

Le client est notifié automatiquement et un remboursement est initié si le paiement a déjà été effectué.

Les articles qui n'ont pas encore été expédiés peuvent être revendus immédiatement. Si vous avez annulé par erreur, remettez la commande au statut **En attente** ou **En traitement**, et Spwig réserve à nouveau ses articles. S'il n'en reste pas assez à ce moment-là, la commande reçoit une note privée.

Si la commande n'est pas payée, Spwig annule également le paiement auprès de votre fournisseur de paiement, de sorte que le client ne peut plus la payer. Les articles retournent en stock, et les cartes cadeaux peuvent être réutilisées. Les codes de réduction peuvent être réutilisés une fois que le fournisseur a confirmé l'annulation du paiement. Si le paiement est arrivé juste avant l'annulation, Spwig vous en informe et conserve la commande.

### Commandes qui ne sont jamais payées

Certains clients commencent un paiement en ligne et ne le terminent pas. Spwig annule ces commandes environ 24 heures après le début du paiement, afin que les articles et les codes de réduction soient de nouveau disponibles. Il ne le fait que lorsque le fournisseur de paiement confirme que la commande ne peut plus être payée. Les commandes en attente de paiement en espèces ou par virement bancaire ne sont jamais annulées automatiquement.

## Actions groupées

Depuis la liste des commandes, vous pouvez sélectionner plusieurs commandes et appliquer des actions groupées :


- **Marquer comme en traitement / Expédié / Livré / Annulé** — Passer des commandes à un statut sélectionné en une fois
- **Marquer comme payé / Non payé / Paiement en attente** — Mettre à jour le statut de paiement sur plusieurs commandes en même temps
- **Générer des bons de livraison** — Créer des bons de livraison imprimables pour les commandes sélectionnées
- **Générer des factures commerciales** — Créer des factures commerciales (utile pour les envois internationaux)
- **Générer des formulaires douaniers** — Créer des formulaires de déclaration douanière pour les commandes transfrontalières
- **Générer des licences** — Déclencher manuellement la génération de clés de licence pour les produits numériques

## Documents de livraison

Une fois qu'un envoi a été créé pour une commande, les documents de livraison deviennent disponibles dans la section **Documents** de la page de détail de la commande :

- **Bons de livraison** — Liste imprimable des articles de l'envoi
- **Facture commerciale** — Obligatoire pour les commandes internationales
- **Formulaire douanier** — Déclaration douanière pour les envois transfrontaliers

Les documents peuvent être téléchargés au format PDF depuis la page de détail de la commande, ou générés par lots depuis la liste des commandes.

## Notifications de commande

Les clients reçoivent automatiquement des e-mails à des étapes clés :

- **Confirmation de commande** — Immédiatement après la passation de la commande
- **Réception du paiement** — Lorsque le paiement est confirmé
- **Notification d'expédition** — Lorsqu'un envoi est créé (comprend un lien de suivi)
- **Confirmation de livraison** — Lorsque la commande est marquée comme livrée

Configurer les modèles d'e-mails dans **Paramètres > Configuration de l'e-mail**.

## Conseils

- Traiter les commandes quotidiennement pour maintenir des délais d'expédition rapides.
- Utiliser les filtres de statut pour vous concentrer sur les commandes nécessitant de l'attention (En attente et En traitement).
- Ajouter des notes internes pour suivre les besoins de traitement spéciaux.
- Pour les périodes à fort volume, utiliser les actions en vrac pour mettre à jour plusieurs commandes en même temps.
- Configurer des règles d'expédition pour automatiser le choix du transporteur en fonction du poids de la commande et de la destination.