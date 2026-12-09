---
title: Présentation du programme d'affiliation
---

La fonctionnalité de programme d'affiliation de Spwig vous permet de recruter des partenaires qui promeuvent vos produits en échange de commissions. Ce canal marketing élargit votre portée grâce à des influenceurs, des blogueurs, des créateurs de contenu et des ambassadeurs de marque qui partagent des liens de suivi uniques avec leur audience. Lorsqu'une personne clique sur le lien d'un affilié et effectue un achat, l'affilié gagne une commission et vous gagnez un client.

Cette présentation explique ce qu'est le programme d'affiliation, à qui il s'adresse et comment les marchands l'utilisent pour construire un réseau de partenaires qui génère des ventes.

![Tableau de bord du marchand](/static/core/admin/img/help/affiliate-program-overview/merchant-dashboard.webp)

## Concepts clés

La compréhension de ces termes fondamentaux vous aidera à configurer et à gérer votre programme d'affiliation :

| Terme | Définition |
|------|------------|
| **Affilié** | Un partenaire qui promeut vos produits et gagne des commissions sur les ventes référées |
| **Programme** | Une structure de commissions avec des taux, des règles et des paramètres (vous pouvez créer plusieurs programmes) |
| **Lien de suivi** | Une URL unique contenant le code de l'affilié (par ex., `yourstore.com/?ref=CODE`) |
| **Commission** | Le paiement qu'un affilié gagne pour une vente référée, calculé en fonction des règles du programme |
| **Durée de vie du cookie** | La durée (en jours) pendant laquelle le cookie de suivi persiste après qu'un client a cliqué sur un lien d'affilié |
| **Paiement** | Un paiement groupé qui règle plusieurs commissions approuvées d'un seul coup |
| **Tableau de bord du marchand** | Votre interface d'administration pour gérer les programmes, les affiliés, les commissions et les paiements |
| **Portail affilié** | Le tableau de bord public où les affiliés consultent leurs gains, obtiennent des liens de suivi et demandent des paiements |

## Fonctionnement

Le flux de travail d'affiliation suit quatre étapes principales :

### 1. Candidature
Les affiliés découvrent votre programme et soumettent des candidatures via le portail public d'affiliation situé à `/affiliate/` sur votre boutique. Vous pouvez activer l'**approbation automatique** pour les programmes ouverts ou la **révision manuelle** pour les partenariats sur invitation uniquement.

### 2. Approbation
Vous examinez les candidatures en attente dans **Marketing > Affiliés**. Vérifiez le site web, la présence sur les réseaux sociaux et l'adéquation de l'audience de chaque candidat avant de l'approuver. Une fois approuvé, l'affilié reçoit ses identifiants de connexion et peut accéder à son tableau de bord.

### 3. Promotion
Les affiliés approuvés obtiennent des liens de parrainage uniques depuis leur portail. Ils partagent ces liens dans des articles de blog, sur les réseaux sociaux, dans des newsletters par e-mail ou partout où ils interagissent avec leur audience. Spwig définit un cookie de suivi lorsqu'une personne clique sur le lien.

### 4. Gains
Lorsqu'un client passe commande dans la durée de vie du cookie, dans le navigateur dans lequel il a cliqué sur le lien, Spwig associe l'affilié à la commande. S'il a cliqué sur les liens de plusieurs affiliés, le dernier compte. Spwig crée la commission lorsque la commande est livrée. Les ventes en caisse, les renouvellements d'abonnement et les commandes que vous créez vous-même ne génèrent pas de commission. Vous examinez et approuvez les commissions dans **Marketing > Commissions**, puis traitez les paiements lorsque les affiliés atteignent le seuil de paiement minimum.

## Présentation du flux de travail du marchand

En tant que marchand, vous gérez tout le cycle de vie du programme depuis votre panneau d'administration :

### Création de programmes
Commencez par créer un ou plusieurs programmes d'affiliation dans **Marketing > Programmes d'affiliation**. Chaque programme a sa propre structure de commissions, sa durée de vie de cookie et ses paramètres d'approbation. Vous pourriez créer des programmes distincts pour les influenceurs (commission plus élevée) par rapport aux partenaires généraux (commission plus faible).

### Examen des candidatures
Les nouvelles candidatures d'affiliés apparaissent dans **Marketing > Affiliés** avec un statut **En attente**. Examinez chaque candidature pour vérifier que le partenaire est adapté à votre marque. Approuvez pour activer leur compte ou rejetez avec une raison.

### Approbation des commissions
Lorsque les affiliés génèrent des ventes, les commissions apparaissent dans **Marketing > Commissions** avec un statut **En attente**. Examinez la commande liée pour vérifier qu'elle est légitime (pas une auto-référence, pas une commande retournée), puis approuvez ou rejetez en conséquence.

### Traitement des paiements
Une fois que les affiliés accumulent des commissions approuvées supérieures à votre seuil de paiement minimum, traitez les paiements en vrac sur **Marketing > Paiements**. Spwig s'intègre à PayPal et Airwallex pour les paiements automatisés, ou vous pouvez enregistrer des virements bancaires manuels.

## Aperçu du processus d'affiliation

Comprendre comment les affiliés expérimentent votre programme vous aide à concevoir un onboarding et un soutien meilleurs :

### Postuler
Les affiliés visitent votre portail d'affiliation, lisent les détails du programme (taux de commission, durée de validité des cookies, conditions de paiement) et soumettent une demande avec leurs coordonnées et leurs canaux de promotion.

### Créer des liens
Après approbation, les affiliés se connectent à leur tableau de bord pour générer des liens de suivi. Ils peuvent créer des liens généraux vers le magasin ou des liens vers des produits/catégories spécifiques qu'ils souhaitent promouvoir.

### Promouvoir
Les affiliés partagent leurs liens de suivi partout où ils interagissent avec des clients potentiels — articles de blog, vidéos YouTube, histoires Instagram, newsletters par courriel ou sites de comparaison.

### Demander des paiements
Les affiliés surveillent leurs revenus en temps réel via le tableau de bord du portail d'affiliation. Lorsque leur solde approuvé atteint le seuil de paiement minimum, ils peuvent demander un paiement.

## Où trouver chaque fonctionnalité

| Fonction | Emplacement Admin | Description |
|---------|---------------|-------------|
| **Programmes** | Marketing > Programmes d'affiliation | Créer et configurer les structures de commission |
| **Affiliés** | Marketing > Affiliés | Examiner les demandes, gérer les comptes d'affiliation |
| **Commissions** | Marketing > Commissions | Examiner et approuver les commissions en attente |
| **Paiements** | Marketing > Paiements | Traiter les paiements en vrac aux affiliés |
| **Paramètres** | Marketing > Paramètres d'affiliation | Paramètres globaux, fournisseurs de paiement, personnalisation du portail |
| **Tableau de bord** | Marketing > Tableau de bord d'affiliation | Aperçu des statistiques avec les clics, les commandes et les totaux de commission |

Le portail accessible aux affiliés est automatiquement disponible à `/affiliate/` sur l'URL publique de votre magasin.

## Cas d'utilisation courants

Voici quatre façons éprouvées dont les commerçants utilisent le programme d'affiliation Spwig pour faire croître leur entreprise :

### Partenariats avec des influenceurs
Collaborez avec des influenceurs des réseaux sociaux ayant un public engagé dans votre niche. Proposez des taux de commission plus élevés (15 à 20 %) pour attirer des influenceurs de qualité qui peuvent générer un trafic important. Utilisez des liens de suivi pour mesurer le ROI de chaque partenariat.

### Ambassadeurs de marque
Créez un réseau de clients fidèles qui deviennent des ambassadeurs de marque. Offrez ces comptes d'affiliation à des clients répétés afin qu'ils puissent gagner des commissions lorsqu'ils recommandent des amis et des proches. Cela fonctionne particulièrement bien pour les produits de niche ayant des communautés passionnées.

### Créateurs de contenus
Recrutez des blogueurs, des YouTubeurs et des podcasters qui créent des guides d'achat, des critiques ou des contenus de comparaison. Les affiliés ayant des contenus éternels peuvent générer des recommandations constantes chaque mois.

### Réseaux de recommandation
Permettez aux clients existants de rejoindre votre programme et de gagner des commissions en partageant les produits qu'ils aiment. Cela crée un cercle viral où les clients satisfaits deviennent des promoteurs, apportant de nouveaux clients qui pourraient devenir des affiliés.

## Conseils

- **Commencez par un seul programme** — Créez un programme général avec un taux de commission de 10 % et une durée de validité des cookies de 30 jours.

Vous pouvez ajouter des programmes spécialisés plus tard une fois que vous connaissez les partenaires les plus performants.
- **Fixez des attentes claires** — Documentez votre processus d'approbation, les délais de commission et le calendrier de paiement dans le portail d'affiliation.

La transparence renforce la confiance et réduit les demandes d'aide.
- **Surveillez les fraudes** — Examinez soigneusement les commissions pour repérer des signes d'alerte comme les auto-références (les affiliés achetant à partir de leurs propres liens), des taux de retours anormalement élevés ou des schémas de clics suspects.

Rejetez immédiatement les commissions frauduleuses.
- **Communiquez régulièrement** — Envoyez des mises à jour mensuelles à vos affiliés avec les nouvelles du programme, les points forts du calendrier promotionnel et la reconnaissance des meilleurs performeurs.

Préservez toutes les formattages markdown, les chemins d'images, les blocs de code et les termes techniques.

La communication active maintient les affiliés engagés et motivés à promouvoir.
- **Optimiser pour mobile** — La plupart des affiliés partagent des liens sur les réseaux sociaux où la majorité des clics proviennent d'appareils mobiles.

Testez votre processus de paiement sur les téléphones pour vous assurer d'une expérience fluide pour les clients recommandés.
- **Fournir des ressources créatives** — Rendez plus facile pour les affiliés de promouvoir vos produits en leur fournissant des images bannières, des photos de produits et du texte prédéfini qu'ils peuvent utiliser dans leur contenu.