---
title: Configuration des paiements
---

Les fournisseurs de paiement connectent votre boutique aux passerelles de paiement afin que vous puissiez accepter les cartes de crédit, les portefeuilles numériques et d'autres méthodes de paiement lors de la validation de la commande. Spwig prend en charge plusieurs fournisseurs simultanément, offrant ainsi à vos clients des options de paiement flexibles.

![Fournisseurs de paiement](/static/core/admin/img/help/payment-setup/payment-dashboard.webp)

## Fournisseurs disponibles

| Fournisseur | Description |
|----------|-------------|
| **Stripe** | Cartes de crédit, Apple Pay, Google Pay et plus de 135 devises |
| **PayPal** | Solde PayPal, cartes de crédit/débit et options de paiement différé |
| **Airwallex** | Paiements multi-devises optimisés pour le commerce transfrontalier |
| **Square** | Paiements en personne et en ligne avec prise en charge intégrée du POS |
| **Revolut** | Paiements européens rapides avec des taux de change compétitifs |

## Connexion d'un fournisseur

Accédez à **Paramètres > Fournisseurs de paiement** et cliquez sur **Connecter un fournisseur** pour lancer l'assistant de configuration.

### Étape 1 : Sélection du fournisseur

Choisissez parmi les fournisseurs de paiement disponibles. Chaque carte affiche les fonctionnalités et les régions prises en charge par le fournisseur.

### Étape 2 : Instructions de configuration

Consultez le guide de configuration spécifique au fournisseur. Il comprend :
- Comment créer un compte auprès du fournisseur (si vous n'en avez pas)
- Où trouver vos identifiants API dans le tableau de bord du fournisseur
- Les prérequis éventuels (par exemple, vérification de l'entreprise)

### Étape 3 : Saisie des identifiants

Saisissez vos identifiants API :
- **Clé API / Clé secrète** — Vos identifiants d'authentification depuis le tableau de bord du fournisseur
- **Mode de validation de la commande** — Choisissez comment les clients interagissent avec le formulaire de paiement :

| Mode | Description |
|------|-------------|
| **Hébergé** | Les clients sont redirigés vers la page de paiement du fournisseur (par exemple, Stripe Checkout). Configuration la plus simple, la conformité PCI est gérée par le fournisseur. |
| **Intégré** | Le formulaire de paiement est intégré directement dans votre page de validation de la commande. Expérience fluide, mais nécessite le SDK JavaScript du fournisseur. |

- **Mode test** — Commencez avec des clés de test, ou désactivez le mode test et saisissez vos clés en production. Vous n'avez besoin que des clés du mode activé.
- **Secret Webhook** — Facultatif ici. Vous pouvez l'ajouter plus tard, voir [Webhooks](#webhooks).

### Étape 4 : Test de la connexion

Cliquez sur **Tester la connexion** pour vérifier que vos identifiants sont valides. L'assistant vérifie :
- L'authentification de la clé API
- Les autorisations du compte

### Étape 5 : Configuration et enregistrement

Finalisez les paramètres du fournisseur :
- **Actif** — Activer ou désactiver le fournisseur
- **Fournisseur par défaut** — Définir comme méthode de paiement principale lors de la validation de la commande
- **Nom d'affichage** — Le nom affiché aux clients lors de la validation de la commande
- **Ordre de tri** — Contrôle l'ordre d'apparition des fournisseurs lors de la validation de la commande (les numéros plus bas apparaissent en premier)

## Modification des clés d'un compte

Vous pouvez modifier un fournisseur connecté à tout moment, par exemple pour renouveler une clé, ajouter un secret webhook ou passer des paiements de test aux paiements en production :

1. Accédez à **Paramètres > Fournisseurs de paiement** et ouvrez le compte
2. Cliquez sur **Reconfigurer les identifiants**
3. Saisissez ce qui a changé. Les clés enregistrées ne sont pas affichées. Laissez un champ vide pour conserver la clé enregistrée.
4. Cliquez sur **Continuer**, testez la connexion et enregistrez vos modifications

Les commandes, les remboursements et les méthodes de paiement que vous avez choisies restent associés au compte.

> **Note :** N'utilisez que des clés du même compte fournisseur. Pour passer à un autre compte, connectez-le en tant que nouveau fournisseur et désactivez l'ancien. Vous pourrez alors toujours rembourser les commandes plus anciennes.

## Tableau de bord des paiements

Accédez à **Paramètres > Tableau de bord des paiements** pour un aperçu de votre activité de paiement :

### Actions requises

Les cartes d'alerte en haut mettent en évidence les problèmes nécessitant une attention :
- **Transactions échouées** — Paiements qui n'ont pas pu être traités
- **Captures en attente** — Paiements autorisés en attente de capture
- **Erreurs de connexion** — Fournisseurs ayant des problèmes de connectivité

### Analyse des revenus

- **Graphique des revenus** — Répartition visuelle du volume de paiements au fil du temps, groupé par jour, semaine ou mois
- **Indicateurs de performance** — Revenu total, taux de réussite, valeur moyenne des transactions et taux de remboursement
- **Comparaison des fournisseurs** — Cartes de performance côte à côte pour chaque fournisseur connecté

### Répartition des transactions

- **Répartition par statut** — Nombre de transactions terminées, en attente, échouées et remboursées
- **Mix des moyens de paiement** — Les moyens de paiement les plus utilisés par les clients (carte de crédit, PayPal, portefeuilles numériques)

## Gestion des moyens de paiement

Chaque fournisseur prend en charge différents moyens de paiement. Vous pouvez activer ou désactiver des méthodes spécifiques par pays :

1. Accédez à la page de configuration du fournisseur
2. Faites défiler jusqu'à la section **Moyens de paiement**
3. Activez ou désactivez les méthodes individuelles
4. Utilisez les contrôles au niveau du pays pour restreindre les méthodes à des marchés spécifiques

Cela est utile lorsqu'un moyen de paiement est populaire dans une région mais pas dans une autre (par exemple, iDEAL aux Pays-Bas, Bancontact en Belgique).

## Webhooks

Les webhooks maintiennent votre boutique synchronisée avec le fournisseur de paiement en temps réel. Ils gèrent des événements tels que :
- Paiement terminé ou échoué
- Remboursements traités
- Litiges et chargebacks ouverts
- Renouvellements d'abonnements

### Configuration du webhook

Vous configurez le webhook dans le tableau de bord de votre fournisseur :

1. Copiez l'**URL du webhook** affichée à la dernière étape de l'assistant de configuration
2. Créez un webhook dans le tableau de bord de votre fournisseur et collez l'URL
3. Si le fournisseur vous fournit un secret de signature, copiez-le
4. Ouvrez le compte sous **Paramètres > Fournisseurs de paiement**, cliquez sur **Reconfigurer les identifiants** et saisissez-le en tant que **secret du webhook**

Le mode test et les paiements en production nécessitent chacun leur propre webhook.

### Surveillance des webhooks

Chaque webhook entrant est journalisé avec :
- **Type d'événement** (par exemple, payment_intent.succeeded)
- **Horodatage** et statut de traitement
- **Charge utile** pour le débogage

Si un webhook échoue lors du traitement, il est journalisé en tant qu'erreur afin que vous puissiez l'examiner.

## Utilisation de plusieurs fournisseurs

Vous pouvez connecter plusieurs fournisseurs de paiement simultanément :

- **Fournisseur par défaut** — Le fournisseur sélectionné par défaut lors du paiement. Marquez un fournisseur comme par défaut dans sa configuration.
- **Ordre de tri** — Contrôle l'ordre d'affichage lors du paiement. Les clients voient tous les fournisseurs actifs et peuvent choisir leur préféré.
- **Repli (Failover)** — Si un fournisseur connaît une interruption de service, les clients peuvent toujours payer en utilisant un fournisseur alternatif.

## Conseils

- Commencez par **Stripe** ou **PayPal** — ils couvrent la plus large gamme de moyens de paiement et de régions.
- Utilisez le **mode bac à sable/test** pour traiter des transactions de test avant de passer en production. Chaque fournisseur dispose de numéros de carte de test dans sa documentation.
- Activez **plusieurs fournisseurs** pour que les clients aient une option de paiement de secours si un fournisseur rencontre des problèmes.
- Définissez un **ordre de tri faible** pour votre fournisseur préféré afin qu'il apparaisse en premier lors du paiement.
- Surveillez le tableau de bord des paiements chaque semaine pour détecter rapidement les transactions échouées et les problèmes de connexion.
- Gardez vos identifiants API sécurisés — ils sont stockés de manière chiffrée dans la base de données mais ne doivent jamais être partagés.