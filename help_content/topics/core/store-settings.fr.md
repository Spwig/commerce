---
title: Configuration des paramètres de magasin
---

Paramètres du magasin est l'endroit central pour configurer l'identité, la localisation, la marque et les préférences opérationnelles de votre magasin. Accédez à **Paramètres > Paramètres du magasin** pour commencer.

![onglet général des paramètres du magasin](/static/core/admin/img/help/store-settings/store-settings-general.webp)

## Onglet Général

L'onglet **Général** contient les paramètres d'identité de base de votre magasin.

### Identité du magasin

- **Nom du magasin** — Le nom d'affichage affiché dans les titres de page, les courriels et l'en-tête de l'administrateur.
- **Slogan** — Une brève description de votre magasin, utilisée pour le référencement et le partage sur les réseaux sociaux.
- **URL du site** — L'adresse web publique de votre magasin. Cela est utilisé dans les courriels, la génération de la carte du site et la construction de liens.
- **URL du magasin en mode tête nue** — Uniquement pour les magasins dont les clients achètent sur un site séparé connecté via l'API Spwig. Entrez l'adresse de ce site, par exemple `https://shop.example.com`. Lorsque les clients demandent un réinitialisation de mot de passe, le lien dans le courriel ouvre ce site. Laissez-le vide si les clients achètent sur votre magasin Spwig.

### Informations de contact

- **Courriel de contact** — Reçoit les notifications de commande et s'affiche dans les communications clients.
- **Numéro de téléphone** — Numéro de téléphone de support optionnel affiché dans le pied de page et les courriels.

### Adresse entreprise

Entrez votre adresse complète (rue, ville, état, code postal, pays). Cela est utilisé pour :
- Calculs de l'origine des envois
- Calculs d'impôts
- Exigences légales et factures

## Identification de marque

### Logo

Téléversez le logo de votre magasin (PNG ou SVG recommandés, ~200x50px avec arrière-plan transparent). Le logo apparaît dans : 
- L'en-tête du magasin
- Les modèles d'e-mails
- Le panneau d'administration

### Icône de site web (Favicon)

Téléversez une icône carrée (ICO ou PNG, 32x32px). Elle apparaît en tant que : 
- Icône de l'onglet du navigateur
- Icône de signet
- Icône de l'écran d'accueil mobile

## Localisation

### Langue par défaut

Choisissez la langue principale de votre magasin parmi 10 options prises en charge : 

| Langue | Code |
|----------|------|
| Anglais | en |
| Espagnol | es |
| Francais | fr |
| Allemand | de |
| Portugais | pt |
| Japonais | ja |
| Chinois simplifié | zh-hans |
| Chinois traditionnel | zh-hant |
| Russe | ru |
| Arabe | ar |

La langue par défaut détermine la langue de l'interface d'administration et le référent pour le contenu du magasin.

### Fuseau horaire

Sélectionnez le fuseau horaire de votre magasin pour des horodatages de commande précis, des promotions planifiées et des rapports.

### Devise

- **Devise par défaut** — La devise principale pour les prix et la comptabilité.
- **Multiple devises** — Activez pour permettre aux clients d'afficher les prix dans leur devise préférée avec une conversion automatique utilisant des taux de change en temps réel.

Configurez des devises supplémentaires dans **Paramètres > Paramètres du magasin > Devise**.

## Paramètres de commerce électronique

### Achat en tant que client

Autorisez les achats sans création de compte : 
- Flux de paiement plus rapide
- Moins de friction pour les nouveaux clients
- Capture moins de données clients

### Création de compte

Contrôlez quand les clients sont invités à créer un compte : 

| Option | Description |
|--------|-------------|
| **Après achat (recommandé)** | Invitez à la création de compte après une commande réussie — exploitez la bonne volonté post-achat pour une meilleure conversion |
| **Pendant le paiement** | Créez un compte avant le traitement du paiement |
| **Avant le paiement** | Exigez un compte avant d'acheter (non recommandé - réduit la conversion) |

Vous pouvez également définir un message personnalisé **Création de compte** pour expliquer les avantages de l'inscription.

### Valeurs par défaut de stock

- **Suivi du stock** — Activez le suivi des stocks globalement
- **Seuil de stock faible** — Niveau de stock à partir duquel des alertes de stock faible sont envoyées à l'email de l'administrateur (valeur par défaut : 10 unités)

### Intelligence de stock

![carte d'intelligence de stock montrant les champs Temps de réapprovisionnement par défaut, Multiplicateur de stock de sécurité, Fenêtre de calcul de vitesse, Autoriser les commandes en rupture de stock par défaut, et Fréquence des alertes de stock faible](/static/core/admin/img/help/store-settings/ecommerce-inventory-intelligence.webp)

Ces paramètres ajustent les calculs d'approvisionnement automatique, de stock de sécurité et de vitesse de vente, et contrôlent comment les situations de rupture de stock et de stock faible sont gérées.

- **Délai de réapprovisionnement par défaut (jours)** — Nombre de jours qu'il faut généralement pour recevoir le réapprovisionnement de votre fournisseur une fois la commande passée (par défaut : 14).

La prévision utilise cette valeur pour signaler les produits qui nécessitent un réapprovisionnement *maintenant* afin d'éviter une rupture de stock avant l'arrivée des nouvelles marchandises.
- **Multiplicateur de stock de sécurité** — Une marge appliquée en plus de la demande prévue pour absorber les pics de ventes ou les retards des fournisseurs.

Par exemple, un multiplicateur de `1,5` intègre une marge de 50 % au-dessus de votre stock de sécurité calculé ; `2,0` le double.

Augmentez cette valeur pour les produits dont la rupture est coûteuse (meilleures ventes, articles saisonniers) ; réduisez-la pour les stocks à rotation lente que vous ne souhaitez pas surcommander.
- **Fenêtre de calcul de la vélocité (jours)** — La fenêtre de référence que Spwig utilise pour calculer la vélocité de vente de chaque produit, ce qui détermine ensuite les suggestions de réapprovisionnement et les chiffres de jours de stock (par défaut : 30).

Une fenêtre plus courte réagit plus rapidement aux récentes variations de la demande ; une fenêtre plus longue lisse les pics saisonniers afin qu'une seule semaine chargée ne fausse pas la prévision.
- **Autoriser les commandes en attente par défaut** — Le paramètre de commande en attente initial appliqué aux produits nouvellement créés (désactivé par défaut).

Chaque produit peut toujours le modifier individuellement sur sa propre page produit, et les produits existants conservent le paramètre qu'ils ont déjà — modifier cette option ne change que la valeur par défaut avec laquelle les nouveaux produits démarrent, elle ne met pas à jour rétroactivement votre catalogue.
- **Fréquence des alertes de stock faible** — Fréquence à laquelle votre application mobile Spwig est notifiée en cas de stock faible : **Temps réel** envoie une notification push dès qu'un produit franchit son seuil de stock faible ; **Résumé quotidien** et **Résumé hebdomadaire** envoient à la place une seule notification récapitulant tous les produits actuellement en stock faible selon ce calendrier.

Ce paramètre ne prend effet que lorsque les **Alertes de stock faible** (Paramètres de messagerie, ci-dessous) sont activées — avec les alertes désactivées, aucune notification n'est envoyée quelle que soit la fréquence.

### Documents et facturation

![Carte Documents et facturation montrant les champs Identifiant fiscal / Numéro de TVA, Texte de pied de facture, Texte de pied de bon de livraison et Largeur du logo des documents remplis avec des valeurs d'exemple](/static/core/admin/img/help/store-settings/ecommerce-documents-invoicing.webp)

Ces champs alimentent les factures et bons de livraison que Spwig génère pour les commandes — par exemple lorsqu'un marchand télécharge ou envoie par e-mail une facture PDF, ou imprime un bon de livraison pour une expédition.

- **Identifiant fiscal / Numéro de TVA** — Votre numéro d'identification fiscale d'entreprise. Imprimé sur les factures générées afin qu'elles répondent aux exigences de documentation fiscale locales.
- **Texte de pied de facture** — Texte libre affiché en bas de chaque facture générée. Usages courants : conditions de paiement (« Paiement dû sous 30 jours »), un message de remerciement ou les coordonnées bancaires pour virement.
- **Texte de pied de bon de livraison** — Texte libre affiché en bas de chaque bon de livraison généré. Usages courants : instructions de retour ou une note à l'équipe d'entrepôt/acheminement.
- **Largeur du logo des documents (px)** — La largeur de votre logo de boutique tel qu'il apparaît sur les factures PDF et bons de livraison générés (par défaut : 200px). La hauteur est ajustée automatiquement pour correspondre, de sorte que les proportions de votre logo sont préservées. L'image du logo elle-même provient de votre **Logo** (Identité visuelle, ci-dessus) — les logos SVG ne sont pas dessinés sur les documents PDF, donc téléversez une version PNG ou JPG de votre logo si vous utilisez des arts vectoriels sur la boutique en ligne.

## Paramètres de messagerie

Configurez les paramètres de livraison des e-mails dans **Paramètres > Comptes e-mail** et **Paramètres > Modèles d'e-mail**. Voir [Configuration des e-mails](/help/email-configuration) pour tous les détails.

Paramètres e-mail clés disponibles dans les Paramètres de la boutique :

- **E-mails de confirmation de commande** — Activer ou désactiver les e-mails de confirmation automatiques
- **E-mails de notification d'expédition** — Activer ou désactiver les notifications de mise à jour d'expédition
- **Alertes de stock faible** — Envoyer des alertes à l'e-mail administrateur lorsque le stock passe sous le seuil
- **Mode de livraison des e-mails** — En direct (livraison normale), En pause (mettre tous les e-mails en attente) ou Journalisation uniquement (enregistrer mais ne jamais envoyer)
- **E-mail de redirection de test** — Rediriger tous les e-mails sortants vers une seule adresse pour les tests

## Paramètres de sécurité

### Authentification à deux facteurs (2FA)

Contrôler si le personnel doit utiliser l'authentification à deux facteurs :

| Paramètre | Description |
|---------|-------------|
| **Facultatif** | Le personnel peut choisir d'activer l'2FA mais ce n'est pas obligatoire |
| **Recommandé** | Le personnel voit une invite les encourageant à activer l'2FA |
| **Obligatoire** | Le personnel ne peut pas accéder à l'administration tant que l'2FA n'est pas activé |

- **Période de grâce (jours)** — Nombre de jours dont le personnel dispose pour activer l'2FA après l'activation de l'application
- **Autoriser les appareils fiables** — Permettre au personnel de sauter la vérification de l'2FA sur les appareils reconnus pendant un nombre défini de jours

Une fois qu'une personne a l'2FA sur son compte, son mot de passe seul ne l'identifie plus. Jusqu'à ce qu'ils entrent un code, ou utilisent un appareil fiable, ils restent déconnectés partout, y compris le magasin et l'application mobile. Lorsqu'une personne active l'2FA, elles restent connectées sur le navigateur utilisé, et doivent se connecter à nouveau avec un code dans les autres navigateurs et dans l'application mobile.

Le point de vente est une exception : le personnel se connecte à un terminal de point de vente avec juste leur mot de passe, et cette connexion n'ouvre que le point de vente, pas l'administration.

## Consentement aux cookies

Configurez le bannière de consentement aux cookies affichée aux visiteurs du magasin :

- **Consentement aux cookies activé** — Afficher ou cacher la bannière de cookies
- **Position de la bannière** — Emplacement où la bannière apparaît à l'écran (barre inférieure, fenêtre contextuelle, etc.)
- **Mode de consentement** — Avertissement simple, opt-in ou opt-out
- **Titre et texte de la bannière** — Intitulé et description personnalisables affichés aux visiteurs
- **Descriptions des catégories** — Descriptions distinctes pour les cookies analytiques, les cookies marketing et les cookies fonctionnels

Tous les champs de texte de la bannière prennent en charge les traductions pour les magasins multilingues.

## Communications

L'onglet **Communications** gère comment votre magasin obtient, confirme et permet aux clients de gérer le consentement pour les e-mails et SMS de marketing. Ces paramètres influencent votre posture de conformité légale (RGPD pour les e-mails, TCPA pour les SMS), donc veuillez les examiner avec votre propre conseil juridique avant le lancement - Spwig fournit les contrôles, mais pas les conseils.

![Onglet Communications montrant les cartes Email Marketing Consent, Preferences & Unsubscribe, et SMS Consent](/static/core/admin/img/help/store-settings/communications-tab.webp)

### Consentement au marketing par courriel

- **Activer la double validation pour les e-mails de marketing** — Lorsque activé, un client qui s'inscrit au marketing par courriel reçoit un e-mail de confirmation et doit cliquer sur le lien avant que Spwig ne lui envoie un message de marketing. Lorsque désactivé, cocher la case d'opt-in au marketing suffit. Activé par défaut, conformément aux bonnes pratiques RGPD.
- **État par défaut de l'opt-in au marketing** — L'état initial d'opt-in au marketing appliqué aux nouveaux comptes clients. Désactivé par défaut (RGPD opt-out), donc les nouveaux clients commencent non abonnés aux e-mails de marketing jusqu'à ce qu'ils s'abonnent activement.

Lorsque la double validation est activée, l'opt-in déclenche un e-mail de confirmation avec un lien de vérification. Jusqu'à ce que le client clique dessus, ils sont enregistrés comme ayant opté pour mais non confirmé, et les envois de marketing les ignorent - les e-mails transactionnels (confirmations de commande, mises à jour d'expédition, réinitialisations de mot de passe) ne sont jamais affectés par ce paramètre.

### Préférences & Se désabonner

- **Activer le centre de préférences des clients** — Lorsque activé, les clients peuvent gérer leurs préférences e-mail et SMS à partir d'une page de service client lié à leur tableau de bord de compte. Lorsque désactivé, cette page et son API associée renvoient un message d'indisponibilité et le lien du tableau de bord est caché. Les liens de désabonnement à un clic dans vos e-mails fonctionnent toujours - ce dispositif de secours est requis pour la conformité et n'est pas affecté par ce basculement.
- **Collecter les raisons du désabonnement** — Lorsque activé, la page de désabonnement à un clic demande au client une brève raison avant de confirmer : *Je reçois trop d'e-mails*, *Le contenu n'est pas pertinent pour moi*, *Je ne me suis jamais inscrit à cela*, *Je n'ai plus d'intérêt*, ou *Autre*. La raison choisie par le client est enregistrée dans le registre de conformité afin que vous puissiez analyser les schémas de désabonnement au fil du temps.

### Consentement SMS

Préserver toutes les formattages markdown, les chemins d'images, les blocs de code et les termes techniques.

- **Exigence de vérification par SMS** — Lorsque c'est activé (par défaut), le client doit vérifier son numéro de téléphone avec un code à usage unique avant que Spwig ne lui envoie un SMS, y compris les messages publicitaires.

Lorsqu'elle est désactivée, cocher la case d'opt-in SMS suffit à elle seule pour commencer à envoyer des messages.

Cette valeur par défaut a été passée à **activée** pour des raisons de sécurité TCPA — désactivez-la uniquement si vous avez une autre étape de vérification dans votre processus de création de compte.

## Mode maintenance

Activez le mode maintenance pour rendre votre magasin temporairement hors ligne : 
- Affiche un message personnalisé de maintenance aux visiteurs 
- Vous pouvez linker une **Page de maintenance** créée avec le constructeur de pages pour une expérience de maintenance pleinement personnalisée 
- Restreint l'accès aux seuls utilisateurs administrateurs 
- Utile pendant les mises à jour majeures ou les migrations

## Réseaux sociaux

Liez vos profils de réseaux sociaux pour votre magasin. Ils s'affichent dans le pied de page et les modèles d'e-mails :

- **URL Facebook**
- **URL Twitter**
- **URL Instagram**
- **URL LinkedIn**

## Paramètres SEO

Définissez les balises méta par défaut utilisées lorsqu'une page n'a pas de paramètres SEO spécifiques : 

- **Titre méta** — Titre de page par défaut (maximum 60 caractères)
- **Description méta** — Description par défaut affichée dans les résultats de recherche (maximum 160 caractères)
- **Mots-clés méta** — Mots-clés séparés par des virgules par défaut

## Paramètres de taxes

Configurez la collecte d'impôts à **Paramètres > Paramètres des taxes** : 

1. **Méthode de calcul** — Par adresse d'expédition, adresse de facturation ou emplacement du magasin
2. **Taux de taxes** — Définissez les taux par région et classe de produit taxé
3. **Affichage des taxes** — Afficher les prix avec taxes, sans taxes ou les deux

## Conseils

- Configurez correctement votre fuseau horaire avant de traiter toute commande — cela affecte toutes les dates et les rapports.
- Activez le paiement sans compte pour améliorer les taux de conversion.
- Remplissez votre adresse entreprise pour des calculs d'expédition et de taxes précis.
- Téléversez à la fois un logo et un favicon pour une expérience professionnelle et pleinement personnalisée.
- Utilisez le **moment de création de compte après achat** pour les meilleurs taux d'inscription.
- Activez l'obligation d'authentification à deux facteurs pour le personnel afin de protéger votre administration de magasin.
- Testez les flux d'e-mails en utilisant le paramètre **Redirection de test d'e-mail** avant de passer en production.
- Définissez le **Délai de réapprovisionnement par défaut** pour correspondre à votre fournisseur le plus lent — la prévision de réapprovisionnement applique cette valeur unique à l'ensemble de votre catalogue, donc privilégiez les produits à délai le plus long.
- Raccourcissez la **fenêtre de calcul de vitesse** si vous effectuez fréquemment des promotions ou des réapprovisionnements et que vous souhaitez que la prévision réagisse rapidement aux derniers jours de ventes ; prolongez-la pour une vue plus stable et moins sujette aux pics de demande.
- Si vous activez **Autoriser les commandes en attente par défaut**, souvenez-vous qu'elle ne définit qu'un point de départ pour les produits créés *après* le changement — revenez individuellement sur les produits existants si vous souhaitez activer les commandes en attente sur l'ensemble de votre catalogue actuel.
- Adaptez **la fréquence des alertes de stock faible** à l'activité avec laquelle vous gérez le stock : **En temps réel** pour les catalogues à mouvement rapide où chaque risque de rupture de stock nécessite une attention immédiate, **Résumé quotidien** ou **Bilan hebdomadaire** pour éviter la surcharge d'alertes sur un catalogue plus important.
- Remplissez votre **ID de taxe / Numéro de TVA** et le texte du pied de page avant votre première facture réelle envoyée à un client — les deux champs sont vides par défaut.
- Si votre **Logo** est un SVG, téléversez également une version PNG ou JPG — **Largeur du logo de document** n'a aucun effet sur les PDF car Spwig ne peut pas dessiner l'art SVG sur les factures et les feuilles d'expédition générées.
- Laissez **Activer la double confirmation pour les e-mails marketing** activée à moins d'avoir une raison spécifique de la désactiver — c'est le paramètre par défaut plus sûr pour le RGPD et il protège votre réputation d'expéditeur en maintenant les adresses non vérifiées hors de vos envois marketing.
- Laissez **État d'opt-in marketing par défaut** désactivé.

La vérification préalable du consentement marketing pour les nouveaux comptes contrevient à l'exigence d'opt-in du RGPD, même si un client pourrait techniquement décocher la case.
- Ne désactivez pas **Activer le centre de préférences client** uniquement pour simplifier votre tableau de bord de compte — sans cela, les clients peuvent toujours se désabonner d'un seul type de message, mais ils perdent la possibilité d'ajuster finement leurs préférences (par exemple, conserver les mises à jour d'expédition mais supprimer le bulletin d'information).
- Gardez **Exiger la vérification SMS** activé, sauf si votre processus d'inscription confirme déjà les numéros de téléphone par un autre moyen (par exemple, une connexion basée sur SMS) — ce paramètre existe spécifiquement pour vous maintenir dans le respect des règles TCPA.

## Dépannage

**Les modifications n'apparaissent pas sur la boutique :**
- Videz le cache de votre navigateur
- Exécutez un effacement du cache depuis le panneau d'administration
- Vérifiez si le mode maintenance est activé par erreur

**Les e-mails ne sont pas envoyés :**
- Vérifiez les paramètres de votre fournisseur d'e-mails dans la Configuration des e-mails
- Vérifiez que le **Mode de livraison des e-mails** est défini sur **En direct**
- Assurez-vous que le **Redirection de test des e-mails** est vide si vous souhaitez que les e-mails soient envoyés à des destinataires réels

**La conversion de devise ne fonctionne pas :**
- Vérifiez que votre fournisseur de taux de change est connecté
- Vérifiez les identifiants API dans les paramètres des taux de change
- Essayez de mettre à jour les taux manuellement

**Les e-mails marketing n'atteignent pas les clients qui ont opté in :**
- Vérifiez si **Activer le double opt-in pour les e-mails marketing** est activé — si c'est le cas, le client doit cliquer sur le lien de confirmation dans l'e-mail de vérification avant que l'envoi marketing ne reprenne
- Demandez au client de vérifier son dossier spam/indésirables pour l'e-mail de confirmation
- Confirmez que l'opt-in marketing du client est toujours activé dans ses préférences — un clic sur se désabonner le désactive à nouveau

**Les clients disent ne pas pouvoir trouver le centre de préférences :**
- Vérifiez que **Activer le centre de préférences client** est activé — lorsqu'il est désactivé, le lien du tableau de bord est masqué et la page est indisponible par conception
- Le lien de désabonnement dans tout e-mail marketing fonctionne toujours, indépendamment de ce paramètre, donc orientez les clients vers celui-ci en solution de repli