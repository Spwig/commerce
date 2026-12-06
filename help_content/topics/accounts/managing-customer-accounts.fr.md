---
title: Gestion des comptes clients
---

Les comptes clients permettent aux commerçants de suivre les informations des clients, l'historique des commandes et leurs préférences. Accédez à **Clients > Tous les clients** dans la barre latérale d'administration pour gérer les comptes clients.

![Ajouter un client](/static/core/admin/img/help/managing-customer-accounts/add-customer.webp)

## Comprendre les comptes clients et les profils clients

**Comptes clients** sont les identifiants de connexion (email/mot de passe) stockés dans le modèle Utilisateur. **Profils clients** stockent des informations supplémentaires sur les clients comme le numéro de téléphone, la date de naissance, les préférences et les analyses. Chaque compte client dispose d'un profil correspondant qui stocke ces données étendues.

Lorsque vous gérez les clients dans l'administration, vous travaillez sur des profils clients qui sont liés à des comptes Utilisateurs en arrière-plan.

## Affichage de tous les clients

La liste des clients affiche tous les clients enregistrés avec des indicateurs clés :

| Colonne | Description |
|--------|-------------|
| **Utilisateur** | Nom et adresse e-mail du client |
| **Statut d'affiliate** | Si le client est également partenaire d'affiliate |
| **Valeur client** | Montant total que le client a dépensé (codé par couleur) |
| **Segment client** | Segment RFM (Champion, Fidèle, Risqué, etc.) |
| **Nombre de commandes** | Nombre de commandes terminées |
| **Jours depuis la dernière commande** | Récente de la dernière commande |
| **Client VIP** | Badge si le client est marqué comme VIP |

### Filtrage des clients

Utilisez la barre latérale de filtre pour réduire la liste :

- **Type de compte** — Invité ou Enregistré
- **Statut d'affiliate** — Affiliate, Pas d'affiliate, Affiliate en attente, Actif, Suspens, Rejeté
- **Disposition du tableau de bord** — Disposition préférée du tableau de bord du client
- **Créé le** — Filtrez par date d'inscription

### Recherche des clients

Utilisez la barre de recherche pour trouver des clients par : 
- Nom d'utilisateur
- Adresse e-mail
- Prénom
- Nom de famille
- Numéro de téléphone

### Actions en bloc

Sélectionnez un ou plusieurs clients et utilisez le menu déroulant **Action** pour appliquer des opérations en bloc : 

- **Rafraîchir les indicateurs clients** — Recalcule les analyses, la valeur à vie (LTV) et les scores RFM pour les clients sélectionnés
- **Exporter les données clients** — Télécharge un fichier CSV contenant les données de profil, de commande et d'analyse
- **Convertir en Affiliate** — Crée un profil affiliate pour les clients sélectionnés (en attente de validation)
- **Envoyer un e-mail d'invitation d'activation** — Envoie un e-mail de conversion invité-en-enregistré aux comptes invités sélectionnés

## Affichage des détails du client

Cliquez sur le nom d'un client pour afficher son profil complet. La page de détail du client affiche : 

![Détail du client](/static/core/admin/img/help/managing-customer-accounts/customer-detail.webp)

### Section des informations du client

Coordonnées de base et statut du compte : 
- **Utilisateur** — Lien vers le compte Utilisateur sous-jacent 
- **Téléphone** — Numéro de téléphone du client 
- **Date de naissance** — Pour la vérification d'âge et les promotions de fête d'anniversaire 

### Informations B2B / Société

Pour les clients professionnels, vous pouvez enregistrer : 
- **Nom de l'entreprise** — Nom de l'entreprise ou de l'entreprise 
- **ID fiscal / Numéro de TVA** — Numéro d'enregistrement fiscal ou TVA de l'entreprise 
- **Client B2B** — Cochez cette case pour classer le compte comme B2B 

Ces champs vous aident à gérer les clients de détail séparément des clients de gros et de la distribution.

### Préférences du tableau de bord

Comment le client a-t-il personnalisé son tableau de bord ? 
- **Disposition du tableau de bord** — Vue en grille, en liste ou en mode compact 
- **Afficher l'historique des commandes** — Si l'historique des commandes apparaît sur le tableau de bord 
- **Afficher la liste de souhaits** — Si la liste de souhaits apparaît sur le tableau de bord 
- **Afficher les produits récents** — Si les produits récemment consultés apparaissent 
- **Afficher les recommandations** — Si les recommandations de produits apparaissent 

### Préférences de communication

Statut d'opt-in du client pour diverses communications : 
- **Abonné à la newsletter** — Opté pour les newsletters générales 
- **E-mails marketing** — Opté pour les e-mails promotionnels 
- **Notifications de commande** — Opté pour les mises à jour sur l'état des commandes 

### Analyse client

Conservez toutes les formattages markdown, les chemins d'images, les blocs de code et les termes techniques.

Résumés en lecture seule du comportement et de la valeur des clients :
- **Résumé de l'analyse des clients** — Scores RFM, segment, valeur à vie
- **Résumé du comportement d'achat** — Fréquence des commandes, valeur moyenne des commandes, catégories préférées
- **Résumé de l'engagement** — Dernière connexion, taux d'ouverture des e-mails, activité sur le site

Ces champs d'analyse sont calculés automatiquement et ne peuvent pas être modifiés manuellement. Consultez [Comprendre l'analyse des clients](customer-analytics.md) pour plus de détails.

## Création d'un compte client

Les marchands peuvent créer manuellement des comptes clients pour les commandes téléphoniques, les retraits en magasin ou pour pré-enregistrer des clients en gros.

1. Cliquez sur **+ Ajouter un profil client** en haut à droite
2. Remplissez les champs obligatoires et facultatifs :

| Champ | Obligatoire | Description |
|-------|----------|-------------|
| **Utilisateur** | Oui | Sélectionnez un compte Utilisateur existant ou créez-en un nouveau |
| **Téléphone** | Non | Numéro de téléphone du client |
| **Date de naissance** | Non | Pour la vérification de l'âge et les campagnes d'anniversaire |
| **Nom de l'entreprise** | Non | Nom de l'entreprise pour les clients B2B |
| **Identifiant fiscal / Numéro de TVA** | Non | Numéro d'identification fiscale de l'entreprise |
| **Client professionnel** | Non | Cochez pour marquer comme compte B2B |

### Création d'un nouvel utilisateur lors de l'ajout d'un profil

Si le client n'a pas encore de compte Utilisateur :
1. Cliquez sur l'icône **+** à côté du champ Utilisateur
2. Saisissez l'**adresse e-mail** du client (cela deviendra son nom d'utilisateur)
3. Saisissez facultativement le **prénom** et le **nom**
4. Définissez facultativement un **mot de passe**
5. Cochez **Envoyer un e-mail de réinitialisation du mot de passe** si vous n'avez pas défini de mot de passe
6. Enregistrez le compte Utilisateur
7. Complétez les champs du profil client
8. Cliquez sur **Enregistrer**

### E-mails de bienvenue

Après la création d'un compte client :
- Si vous avez défini un mot de passe, le client peut se connecter immédiatement avec ce mot de passe
- Si vous n'avez pas défini de mot de passe, le système envoie un e-mail de réinitialisation du mot de passe afin que le client puisse définir son propre mot de passe
- Vous pouvez déclencher manuellement un e-mail de bienvenue via le système d'e-mails dans **Marketing > Campagnes e-mail**

## Modification des informations client

Pour mettre à jour les détails du client :
1. Accédez à **Clients > Tous les clients**
2. Cliquez sur le nom du client
3. Modifiez les champs que vous souhaitez mettre à jour
4. Cliquez sur **Enregistrer**

### Ce que vous pouvez modifier

**Coordonnées :**
- Nom (via le compte Utilisateur)
- Adresse e-mail (via le compte Utilisateur)
- Numéro de téléphone
- Date de naissance

**Informations B2B :**
- Nom de l'entreprise
- Identifiant fiscal / Numéro de TVA
- Indicateur de client professionnel

**Préférences :**
- Disposition du tableau de bord et paramètres de visibilité

### Ce que vous ne pouvez pas modifier

Ces champs sont calculés automatiquement en fonction du comportement du client :
- Total dépensé / Valeur du client
- Nombre de commandes
- Segment du client (Champion, Fidèle, À risque, etc.)
- Scores RFM
- Prévisions de valeur à vie
- Date de la dernière commande
- Résumés d'analyse

Si ces champs semblent incorrects, vérifiez les données de commande sous-jacentes ou déclenchez un recalcul manuel dans **Clients > Analyse** → **Recalculer les métriques**.

## Notes client

Ajoutez des notes internes sur les clients pour suivre les problèmes de support, les demandes VIP ou les tâches de suivi.

### Ajout d'une note

1. Ouvrez le profil d'un client
2. Faites défiler jusqu'à la section **Notes client** (peut être un onglet séparé)
3. Cliquez sur **+ Ajouter une note**
4. Remplissez les détails de la note :

| Champ | Description |
|-------|-------------|
| **Type de note** | Général, Problème de support, Plainte, Éloge, Service VIP, Suivi requis, Problème de paiement, Problème d'expédition |
| **Titre** | Résumé court de la note |
| **Contenu** | Contenu détaillé de la note |
| **Suivi requis** | Cochez si cela nécessite une action |
| **Date de suivi** | Date limite pour le suivi |
| **Terminé** | Cochez lorsque le suivi est terminé |

### Types de notes


| Type | Use Case |
|------|----------|
| **Note générale** | Toute observation générale sur le client |
| **Problème de support** | Enregistrement d'un ticket de support ou d'un problème |
| **Réclamation** | Réclamation du client pour un suivi et une résolution |
| **Éloges** | Retour positif sur le client ou son avis sur vous |
| **Service VIP** | Demandes de traitement spécial pour les clients VIP |
| **Suivi requis** | Tâches nécessitant une action avant une date donnée |
| **Problème de paiement** | Notes concernant des problèmes de paiement ou des litiges |
| **Problème d'expédition** | Notes concernant des problèmes d'expédition ou des demandes de livraison spéciales |

### Visualisation de l'historique des notes

Toutes les notes s'affichent dans l'ordre chronologique sur le profil du client. Chaque note affiche : 
- Date et heure de création 
- Nom du membre du personnel qui a créé la note 
- Badge de type de note 
- Titre et contenu 
- Statut de suivi s'il y a lieu 

### Notes internes vs notes visibles par le client

Toutes les notes clients sont par défaut **exclusivement internes** — les clients ne les voient jamais. Elles sont réservées aux communications de l'équipe marchande.

Si vous avez besoin de communiquer avec le client, utilisez le système de courriels à **Marketing > Campagnes par courriel** ou ajoutez un commentaire de commande sur la commande spécifique.

## Conversion d'un client invité en client enregistré

Les clients invités sont créés automatiquement lorsqu'une personne termine la caisse sans créer de compte. Leur nom d'utilisateur suit le modèle `invité_10374` où le nombre est un ID unique.

Pour convertir un client invité en client enregistré : 

1. Accédez à **Clients > Tous les clients** 
2. Recherchez l'invité par son adresse e-mail de commande 
3. Cliquez sur le profil du client invité 
4. Cliquez sur le lien **Utilisateur** pour modifier le compte Utilisateur sous-jacent 
5. Modifiez le **nom d'utilisateur** de `invité_10374` en l'adresse e-mail réelle du client 
6. Modifiez l'**adresse e-mail** pour qu'elle soit identique 
7. Ajoutez éventuellement le **prénom** et le **nom de famille** 
8. Cochez **Envoyer un e-mail de réinitialisation du mot de passe** afin que le client puisse définir un mot de passe 
9. Cliquez sur **Enregistrer** 

Le client peut désormais se connecter avec son adresse e-mail et voir ses anciennes commandes en tant qu'invité dans son historique de commandes.

### Pourquoi convertir les clients invités ?

- Les commandes des invités ne comptent pas dans les analyses ou les segments de clients 
- Les invités ne peuvent pas suivre les commandes ou accéder à l'historique des commandes 
- Convertir les invités augmente le nombre de clients enregistrés et améliore la précision des analyses 
- Les clients enregistrés ont plus de chances de faire des achats répétés 

## Désactivation vs suppression de comptes

### Désactivation d'un compte client

La désactivation empêche la connexion tout en préservant toutes les données : 

1. Ouvrez le profil du client 
2. Cliquez sur le lien **Utilisateur** pour modifier le compte Utilisateur 
3. **Décochez « Actif »** 
4. Cliquez sur **Enregistrer** 

**Ce qui se passe :** 
- Le client ne peut plus se connecter 
- L'historique des commandes est préservé 
- Le client peut être réactivé ultérieurement en cochant à nouveau « Actif » 
- Les analyses et indicateurs restent intacts 

**Utilisez la désactivation pour :** 
- Désactiver temporairement les comptes en cas de litige de paiement 
- Bloquer les clients abusifs 
- Les clients ayant demandé à cesser de recevoir l'accès sans supprimer les données 

### Suppression d'un compte client

La suppression supprime le compte et peut laisser des commandes orphelines : 

1. Ouvrez le profil du client 
2. Descendez jusqu'en bas et cliquez sur **Supprimer** 
3. Confirmez la suppression 

**Ce qui se passe :** 
- Le compte client est supprimé de manière permanente 
- Le profil du client est supprimé 
- L'historique des commandes peut être orphelin (les commandes existent mais ne sont plus liées à un client) 
- Ne peut pas être annulé 

**Utilisez la suppression pour :** 
- Demandes de suppression de données GDPR/CCPA (exportez d'abord les données) 
- Comptes de test qui n'auraient jamais dû exister 
- Des comptes en double créés par erreur 

### Conformité GDPR

Avant de supprimer un compte client suite à une demande GDPR : 

1. Accédez à **Clients > Tous les clients** 
2. Sélectionnez le client 
3. Utilisez l'action **Exporter les données** pour générer une exportation complète des données 
4. Envoyez l'export au client s'il l'a demandé 
5. Puis procédez à la suppression 

L'export comprend : profil du client, historique des commandes, adresses, notes et données d'analyse.

## Conseils

Préservez toutes les formattages markdown, les chemins d'images, les blocs de code et les termes techniques.

- **Utilisez les filtres pour identifier les clients à haut valeur** — Filtrez par la valeur client pour trouver vos champions et vos VIP
- **Consultez régulièrement les notes des clients** — Vérifiez s'il y a des tâches de suivi ouvertes au moins une fois par semaine
- **Ne modifiez pas manuellement les analyses** — Laissez le système calculer les scores RFM et les segments automatiquement
- **Transformez les invités de manière proactive** — Après qu'un invité ait effectué un deuxième achat, contactez-le et proposez-lui de créer un compte correct
- **Utilisez la désactivation au lieu de la suppression** — La désactivation préserve les données et peut être annulée si nécessaire
- **Ajoutez des notes lors des appels de support** — Documentez les interactions de support afin que les autres membres de l'équipe en aient le contexte
- **Fixez des dates de suivi** — Utilisez le système de tâches de suivi dans les notes pour vous assurer qu'aucune tâche ne passe inaperçue
- **Respectez les préférences de communication** — Ne envoyez jamais de courriels marketing aux clients ayant opté pour le retrait