---
title: Configuration des niveaux d'adhésion
---

Un niveau est le bloc de construction de votre programme d'adhésion. Il définit ce que paient les membres de ce niveau, si l'adhésion est payante, si les clients rejoignent instantanément ou s'ils ont besoin de votre approbation, et combien d'invitations un membre peut distribuer. Ce guide passe en revue chaque champ du formulaire de niveau.

Accédez à **Adhésions > Niveaux** et cliquez sur **Ajouter un niveau d'adhésion** (ou **Nouveau niveau** depuis le tableau de bord).

![Formulaire de niveau d'adhésion](/static/core/admin/img/help/membership-tiers/membership-tier-form.webp)

## Détails de base

| Champ | Description |
|---|---|
| **Nom** | Le nom du niveau, affiché aux clients (par ex. `VIP`, `Trade`, `Friends & Family`) |
| **Slug** | Identifiant compatible avec les URL, rempli automatiquement à partir du nom |
| **Description** | Notes facultatives affichées aux clients sur la page Ma carte d'adhésion |
| **Rang** | Les nombres plus élevés ont la priorité — voir [Aperçu des adhésions](membership-overview) pour comprendre pourquoi c'est important |
| **Icône** | Une classe d'icône Font Awesome (par ex. `fa-crown`) utilisée sur le badge du niveau |
| **Couleur** | Une couleur hexadécimale (par ex. `#C9A227`) utilisée pour le badge du niveau |
| **Activé** | Décochez pour mettre le niveau en pause — les membres conservent leur statut, mais personne ne peut rejoindre le niveau et sa remise cesse d'être proposée |

## Tarification

Le champ **Mode de tarification** détermine comment (et si) ce niveau bénéficie d'un meilleur prix que les autres :

| Mode | Ce qu'il fait |
|---|---|
| **Pas de tarification membre** | Le niveau existe purement pour un accès restreint — pas de changement de prix |
| **Pourcentage de réduction sur le prix normal** | Chaque produit éligible est réduit du **Pourcentage de réduction** que vous définissez (0–100) |
| **Liste de prix par produit** | Vous définissez un prix explicite pour chaque produit individuellement, sous **Adhésions > Prix des membres** |

Si vous choisissez **Pourcentage de réduction sur le prix normal**, remplissez **Pourcentage de réduction** — par exemple, `15` pour 15 % de réduction. Si vous choisissez **Liste de prix par produit**, le champ pourcentage de réduction est ignoré ; allez plutôt à [Tarification réservée aux membres](member-pricing) pour définir les prix produit par produit.

Un niveau contrôle la **tarification** et qui est éligible — il ne contient pas ses propres paramètres de visibilité. Si un non-membre peut voir ou acheter un produit est configuré séparément, par produit (ou pour tout le magasin) sous **Adhésions > Restrictions de produits**, et peut éventuellement exiger un niveau spécifique — voir [Restrictions réservées aux membres](membership-gates).

## Adhésion payante

Cochez **Adhésion payante** pour vendre ce niveau en tant qu'abonnement récurrent au lieu de l'accorder gratuitement. Une fois coché, choisissez un **Plan d'abonnement** dans le menu déroulant — c'est le même moteur de plans d'abonnement utilisé ailleurs dans Spwig (voir [Plans d'abonnement](subscription-plans)). Un client rejoint un niveau payant en s'abonnant à ce plan ; Spwig accorde ensuite et révoque l'adhésion automatiquement lorsque le statut de l'abonnement change — vous n'avez rien d'autre à faire pour les garder synchronisés. Voir [Conversion des clients en membres](managing-members) pour savoir exactement comment cela fonctionne, et comment accorder manuellement un niveau payant à un client.

Laissez **Adhésion payante** décoché pour un niveau gratuit — les clients peuvent le rejoindre eux-mêmes en un clic.

## Adhésion et invitations

Cette section contrôle la manière dont les clients rejoignent le niveau.

| Champ | Description |
|---|---|
| **Approbation requise pour rejoindre** | Les clients ne peuvent pas rejoindre un niveau gratuit directement. Ils cliquent sur **Demander l'accès** et vous les approuvez ou les rejetez sous **Adhésions > Demandes**. Laissez-le décoché pour permettre aux clients de rejoindre les niveaux gratuits instantanément. Il n'a aucun effet sur les niveaux payants, qui sont rejoints par abonnement. |
| **Quota d'invitations des membres** | Le nombre d'invitations que chaque membre de ce niveau peut avoir en attente à la fois. `0` (la valeur par défaut) signifie que les membres ne peuvent inviter personne. |
| **Les invitations des membres nécessitent une approbation** | Lorsque coché, un ami qui accepte l'invitation d'un membre passe dans votre file d'approbation au lieu de devenir membre immédiatement. |

Voir [Approbation des demandes d'adhésion](membership-requests) et [Invitation de personnes à un niveau d'adhésion](membership-invitations) pour les flux de travail complets.

## Liens et métadonnées

La section repliée **Liens** contient un **Niveau de fidélité lié** facultatif — une référence croisée vers un niveau de votre programme de points de fidélité, uniquement pour votre propre comptabilité ; il ne se synchronise pas automatiquement.

La section repliée **Méta** affiche l'UUID de référence interne du niveau et les horodatages, dont vous n'aurez normalement pas besoin de vous occuper.

## Conseils

- Donnez au plan d'abonnement d'un niveau payant une période de facturation qui correspond à la manière dont vous souhaitez réellement fidéliser les membres — le mensuel est le plus simple pour commencer et le plus facile à annuler si les prix doivent être ajustés.
- Un niveau dont le **Mode de tarification** est défini sur **Pas de tarification membre** reste utile en soi — utilisez-le pour un niveau d'accès pur, comme « Accès anticipé », contrôlé par des Portes de produit plutôt que par le prix.
- Choisissez des numéros de rang avec des écarts (10, 20, 30) plutôt que des numéros consécutifs, afin de pouvoir insérer un nouveau niveau entre deux niveaux existants plus tard sans avoir à renuméroter tout.
- La modification du mode de tarification ou du pourcentage de remise d'un niveau prend effet immédiatement pour tous les membres existants de ce niveau — il n'est pas nécessaire de réenregistrer les adhésions individuelles.
- Les membres existants d'un niveau désactivé conservent leur statut de membre, mais [Tarification réservée aux membres](member-pricing) et [Portes réservées aux membres](membership-gates) cessent tous deux de les considérer comme éligibles — désactivez un niveau uniquement lorsque vous êtes prêt pour cela.