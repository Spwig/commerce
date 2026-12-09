---
title: Gestion des commissions
---

La gestion des commissions est le processus de vérification et d'approbation des revenus des affiliés pour s'assurer que seules les ventes légales sont créditées. Ce guide vous montre comment examiner les commissions en attente, approuver les valides, rejeter les commandes frauduleuses ou retournées, et gérer les commissions de manière efficace à l'aide d'actions en vrac.

## Tableau de bord des commissions

Accédez à **Marketing > Commissions** pour accéder au tableau de bord de gestion des commissions.

Le tableau de bord vous donne un aperçu de l'activité des commissions sur l'ensemble des programmes d'affiliation :

| Statistiques | Description |
|-----------|-------------|
| **Commissions en attente** | Nombre de commissions attendant votre examen |
| **Commissions approuvées** | Commissions confirmées et prêtes pour le paiement |
| **Commissions payées** | Commissions qui ont été payées aux affiliés |
| **Commissions rejetées** | Commissions déclinées en raison de fraude, de retours ou de violations des règles |
| **Montant des paiements en attente** | Valeur totale des commissions approuvées mais non payées |

Ces statistiques vous aident à suivre votre charge de travail de vérification et à surveiller l'impact financier de votre programme d'affiliation.

![Tableau de bord des commissions](/static/core/admin/img/help/commission-management/commission-dashboard.webp)

## Affichage des commissions

La liste des commissions affiche toutes les commissions dans l'ordre chronologique.

### Colonnes de la liste

| Colonne | Description |
|--------|-------------|
| **Affilié** | Nom de l'affilié et code unique |
| **Programme** | Le programme d'affiliation qui a généré cette commission |
| **Commande** | Numéro de commande (cliquez pour voir les détails complets de la commande) |
| **Montant** | Valeur de la commission dans la devise de votre magasin |
| **Statut** | En attente, Approuvé, Rejeté ou Payé |
| **Créé** | Date à laquelle la commission a été générée |

### Filtre des commissions

Utilisez la barre latérale de filtre pour réduire les commissions :

- **Par statut** — Afficher uniquement les commissions en attente, approuvées, rejetées ou payées
- **Par clic de l'utilisateur lui-même** — Afficher les commissions avec ou sans enregistrement de clic par le client ayant commandé
- **Par affilié** — Afficher les commissions pour un partenaire spécifique
- **Par programme** — Voir les commissions provenant d'un programme d'affiliation particulier
- **Par plage de dates** — Filtrez par date de création

### Recherche des commissions

Utilisez la barre de recherche pour trouver des commissions spécifiques :

- Entrez un **numéro de commande** pour trouver une commission pour une vente spécifique
- Entrez un **code affilié** pour voir toutes les commissions pour un partenaire

## Détails des commissions

Cliquez sur n'importe quelle commission dans la liste pour afficher ses détails complets.

### Champs de détail

La vue détaillée affiche :

- **Informations sur la commande** — Cliquez sur le numéro de commande pour afficher la commande complète dans un nouvel onglet, y compris les articles, l'adresse de livraison, le statut de paiement et les coordonnées du client
- **Informations sur l'affilié** — Nom de l'affilié, code, courriel de paiement et statut d'adhésion au programme
- **Détails du programme** — Nom du programme, type de commission (pourcentage ou montant fixe) et taux de commission
- **Horodatages** — Date de création, date d'approbation/rejet et date de paiement
- **Section des notes** — Notes internes visibles uniquement par les marchands (expliquées ci-dessous)

Ces informations vous aident à vérifier la légitimité de la commission avant de l'approbier.

## Approbation des commissions

Approuver une commission confirme qu'elle est valide et l'ajoute au solde disponible de l'affilié, la rendant éligible au paiement.

### Quand approuver

Approuvez les commissions lorsque :

- **Commande livrée avec succès** — Produit expédié ou biens numériques livrés
- **Aucun retour ou remboursement** — Le client n'a pas demandé de retour (pensez à attendre 14 à 30 jours après la livraison)
- **Les normes de qualité sont respectées** — La vente répond aux termes de votre programme (par exemple, pas de renvoi personnel, le client a utilisé une méthode de paiement authentique)
- **Aucune fraude détectée** — La commande passe le test de détection de fraude (vérifiez l'IP, le désaccord entre l'adresse de facturation et de livraison, les modèles d'commande inhabituels)

### Comment approuver

**Approbation d'une commission unique :**

1. Accédez à **Marketing > Commissions**
2. Cliquez sur la commission que vous souhaitez approuver
3. Cliquez sur le bouton **Approuver** en haut de la page de détail
4. Conservez toutes les formattages markdown, les chemins d'images, les blocs de code et les termes techniques.

Ajouter facultativement une note (par exemple, "Approuvé après livraison réussie")
5.

Le statut passe à **Approuvé** et la commission est ajoutée au solde de l'affilié

**Approbation en vrac :**

1. Accédez à **Marketing > Commissions**
2. Cochez les cases à côté des commissions que vous souhaitez approuver
3. Sélectionnez **Approuver les sélectionnés** dans le menu déroulant **Actions**
4. Cliquez sur **Go**
5. Toutes les commissions sélectionnées passent au statut **Approuvé**

Les commissions approuvées apparaissent dans le tableau de bord de l'affilié en tant que solde disponible et peuvent être incluses dans le prochain envoi de paiement.

## Refus de commissions

Le refus d'une commission la retire du solde de l'affilié et la marque comme inéligible au paiement.

### Quand refuser

Refusez les commissions lorsque :

- **Commande frauduleuse** — La commande présente des signes de fraude (méthode de paiement volée, adresse IP non conforme, l'affilié utilise son propre lien)
- **Produit retourné par le client** — Le client a retourné des articles pour un remboursement intégral
- **Problèmes de qualité** — La vente ne répond pas aux termes du programme (exemple : l'affilié a enfreint les directives de publicité)
- **Violation des conditions** — L'affilié a utilisé des méthodes de promotion interdites (spam, enchères sur des marques déposées, collecte de cookies)
- **Commande annulée** — Le client a annulé avant l'expédition

### Comment refuser

**Refus d'une seule commission :**

1. Accédez à **Marketing > Commissions**
2. Cliquez sur la commission que vous souhaitez refuser
3. Cliquez sur le bouton **Refuser** en haut de la page de détail
4. **Ajoutez une note** expliquant la raison (recommandé pour la résolution des litiges)
5. Le statut passe à **Refusé**

**Refus en vrac :**

1. Accédez à **Marketing > Commissions**
2. Cochez les cases à côté des commissions que vous souhaitez refuser
3. Sélectionnez **Refuser les sélectionnés** dans le menu déroulant **Actions**
4. Cliquez sur **Go**
5. Toutes les commissions sélectionnées passent au statut **Refusé**

Les commissions refusées sont retirées du solde de l'affilié et ne peuvent pas être payées. Elles restent visibles dans l'historique des commissions pour des raisons de conservation.

### Commissions sans clic de la part du client

Avant la version 1.9.1, Spwig pouvait créditer un affilié pour une commande effectuée par un client n'ayant jamais utilisé son lien. Pour trouver ces commissions : 

1. Ouvrez **Marketing > Commissions**
2. Filtrez par **Statut : En attente** et **Clic du client : Non enregistré**
3. Vérifiez les commandes avec votre affilié si vous n'êtes pas sûr, car les vrais appels d'offres avant la version 1.9.1 n'ont pas non plus de clic enregistré
4. Refusez celles que l'affilié n'a pas gagnées

Les commissions que vous avez déjà approuvées ou payées ne sont pas modifiées par la mise à jour.

## Actions en vrac

Les actions en vrac vous permettent d'approuver ou de refuser plusieurs commissions à la fois, ce qui vous fait gagner du temps lorsque vous traitez de grands lots.

### Utilisation des actions en vrac

1. Accédez à **Marketing > Commissions**
2. Filtrez la liste pour n'afficher que les commissions que vous souhaitez traiter (par exemple, filtrez par statut **En attente**)
3. Cochez la case à côté de chaque commission, ou cliquez sur la case à cocher de l'en-tête pour sélectionner toutes les commissions de la page actuelle
4. Choisissez une action dans le menu déroulant **Actions** : 
   - **Approuver les sélectionnés** — Cochez toutes les commissions sélectionnées comme approuvées
   - **Refuser les sélectionnés** — Cochez toutes les commissions sélectionnées comme refusées
5. Cliquez sur **Go**
6. Consultez le message de confirmation indiquant le nombre de commissions mis à jour

### Traitement efficace en vrac

- **Filtrer par programme** — Approuvez toutes les commissions d'un affilié fiable à performances élevées en une fois
- **Filtrer par plage de dates** — Traitez les commissions plus anciennes de 14 jours (après votre fenêtre de retour)
- **Revoir les hautes valeurs séparément** — Utilisez les actions en vrac pour les petites commissions, mais faites un examen manuel des grosses commissions

## Notes sur les commissions

Le champ des notes vous permet de documenter vos décisions et de communiquer avec votre équipe.

### Ajout de notes

Les notes peuvent être ajoutées : 

- **Pendant l'approbation** — Cliquez sur la commission, ajoutez une note dans le champ des notes, puis cliquez sur **Approuver**
- **Pendant le refus** — Ajoutez une note expliquant la raison du refus
- **À tout moment** — Cliquez sur la commission, ajoutez ou modifiez la note dans le champ des notes, puis enregistrez

- **Commission refusée** — Documentez toujours la raison ("Client a retourné la commande #12345 le 10/02/26")
- **Commission à haut montant** — Notez les étapes de vérification effectuées ("Livraison vérifiée via le suivi #ABC123")
- **Commission contestée** — Documentez la communication avec l'affilié
- **Schémas de fraude** — Notez les activités suspectes pour référence future

Les notes sont **exclusivement internes** — les affiliés ne peuvent pas y accéder. Elles servent d'outil de gestion de dossiers.

## Flux des commissions

Voici la procédure complète pour la gestion des commissions :

```
Commande passée → Commission créée (en attente)
                      ↓
              Vérification par le marchand
                      ↓
                ┌─────┴─────┐
                ↓           ↓
            Approuvée     Refusée
                ↓           ↓
        Préparée pour le paiement  Non remboursable
                ↓
        Incluse dans le paiement
                ↓
              Payée
```

**Exemple de chronologie :**

- **Jour 1 :** Le client passe une commande de 100 $ via le lien affilié → 10 $ de commission créée (en attente)
- **Jour 15 :** La commande est livrée et la période de retour est passée → Le marchand approuve la commission
- **Jour 20 :** Le marchand traite le lot de paiement mensuel → Le statut de la commission passe à Payée
- **Jour 21 :** L'affilié reçoit le paiement via PayPal

## Bonnes pratiques

### Période de revue

Établissez un calendrier de revue cohérent :

- **Revue quotidienne** — Traitez les commissions en attente tous les matins (recommandé pour les programmes à haut volume)
- **Revue hebdomadaire** — Prévoyez du temps chaque lundi pour approuver les commissions de la semaine précédente
- **Revue bi-mensuelle** — Alignez-vous sur votre calendrier de paiement (approuvez les commissions au milieu du mois, traitez les paiements à la fin du mois)

### Vérifications de la qualité

Avant d'approuver les commissions, vérifiez :

1. **La commande est livrée** — Vérifiez le statut de la commande dans l'administration
2. **Le paiement est confirmé** — Vérifiez que le mode de paiement a été traité avec succès
3. **La période de retour est passée** — Attendez 14 à 30 jours après la livraison pour tenir compte des retours
4. **Aucun drapeau de fraude** — Examinez la commande pour des schémas suspects (adresses non conformes, pays à risque élevé, plusieurs commandes provenant de la même adresse IP)
5. **L'affilié est en règle** — Vérifiez l'historique de l'affilié pour des fraudes ou violations antérieures

### Prévention de la fraude

Faites attention à ces drapeaux rouges :

- **Auto-référencement** — L'affilié passe des commandes en utilisant son propre lien de suivi
- **Collage de cookies** — Taux de conversion anormalement élevé avec des montants de commande faibles
- **Commandes en double** — Plusieurs commandes provenant du même client/IP via le même lien affilié
- **Désynchronisation géographique** — L'affilié du pays A génère des ventes exclusivement dans le pays B
- **Remboursements** — Taux de remboursement élevé sur les commandes provenant des affiliés

Si vous détectez une fraude, **refusez les commissions** et envisagez de supprimer l'adhésion de l'affilié au programme.

### Communication avec les affiliés

- **Fixez des attentes claires** — Documentez clairement votre politique d'approbation des commissions dans les termes du programme
- **Soyez transparent** — Si vous refusez des commissions, envoyez à l'affilié un courriel expliquant pourquoi (utilisez les notes comme référence)
- **Répondez aux litiges** — Si un affilié remet en question un rejet, relisez les notes et les détails de la commande
- **Publiez des directives** — Créez une page "Politique d'approbation des commissions" sur votre portail affilié pour éviter les malentendus

## Conseils

Préservez toutes les formattages markdown, les chemins d'images, les blocs de code et les termes techniques.

- Approuvez les commissions **après la fermeture de votre délai de retour** (généralement 14 à 30 jours) afin d'éviter d'approuver des commandes que les clients retournent ensuite
- Utilisez les **actions groupées avec filtres** pour traiter efficacement les commissions des affiliés de confiance tout en examinant manuellement les nouveaux partenaires ou ceux à haut risque
- Documentez les motifs de rejet dans le **champ de notes** — cela vous protège si un affilié conteste la décision et vous aide à identifier des schémas
- Surveillez les **auto-référencements** — il s'agit d'une violation courante où les affiliés utilisent leurs propres liens pour gagner des commissions sur des achats personnels
- Définissez un **seuil d'approbation minimum** — par exemple, approuvez automatiquement les commissions inférieures à 10 $, mais examinez manuellement tout ce qui dépasse 50 $ pour équilibrer l'efficacité et le risque
- Créez une **liste de contrôle de fraude** — standardisez votre processus d'examen avec une liste de signaux d'alerte (incohérences d'IP, schémas de commandes suspects, méthodes de paiement à haut risque)
- Surveillez les **taux de rejet par affilié** — si un affilié a de nombreux rejets, cela peut indiquer une fraude ou un besoin de formation supplémentaire sur les conditions du programme