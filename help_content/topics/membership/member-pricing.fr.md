---
title: Tarifs réservés aux membres
---

Les tarifs réservés aux membres signifient qu'un membre connecté d'un niveau éligible voit — et paie — un prix inférieur à celui de tous les autres sur un produit éligible. La manière dont ce prix réduit est calculée dépend du **Mode de tarification** du niveau, défini sur le [niveau d'adhésion](membership-tiers) lui-même.

## Les deux modes de tarification

**Pourcentage de réduction sur le prix normal** — défini une seule fois sur le niveau (par exemple `15` pour 15 % de réduction) et appliqué automatiquement au prix normal de chaque produit éligible. C'est l'option la plus simple : aucune configuration par produit n'est requise.

**Liste de prix par produit** — vous définissez un prix membre explicite pour chaque produit (ou même pour chaque variante) individuellement, sous **Adhésions > Prix des membres**. Utilisez cette option lorsqu'un pourcentage fixe ne convient pas — par exemple, des prix de gros qui varient selon la marge du produit plutôt que selon un taux de réduction unique.

## Configuration d'une liste de prix

Si le mode de tarification d'un niveau est **Liste de prix par produit**, accédez à **Adhésions > Prix des membres** et ajoutez une ligne pour chaque produit que vous souhaitez tarifer pour ce niveau :

| Champ | Description |
|---|---|
| **Niveau** | Le niveau auquel ce prix s'applique |
| **Produit** | Le produit qui est tarifié |
| **Variante** | Laissez vide pour tarifer l'ensemble du produit ; définissez-le pour tarifer une variante spécifique à la place |
| **Prix membre** | Le prix payé par un membre de ce niveau |
| **Actif** | Décochez pour désactiver cette ligne sans la supprimer |

Un produit peut avoir au plus une ligne de liste de prix par niveau (plus, éventuellement, des lignes supplémentaires pour des variantes spécifiques) — Spwig empêche les doublons pour la même combinaison niveau/produit/variante. Le **Prix membre** doit être saisi dans la devise de base de votre boutique (définie dans les Paramètres du site) ; Spwig le convertit automatiquement lorsqu'un membre effectue ses achats dans une devise différente.

Si un niveau avec liste de prix n'a pas de ligne pour un produit, ce produit tout simplement n'est pas réduit pour ce niveau — il n'y a pas de réduction de repli.

## La règle qui protège vos marges et vos ventes

Quel que soit le mode de tarification utilisé par un niveau, un membre ne paie jamais que **le plus bas entre le prix de vente normal et le prix membre** — la réduction membre ne s'ajoute jamais à une promotion active, et un membre n'est jamais dans une situation moins favorable qu'un non-membre. Concrètement :

- Si un produit n'est pas en promotion, le membre voit et paie son prix réduit.
- Si un produit est en promotion plus profonde que la réduction membre ne le permettrait, le membre obtient simplement le prix promotionnel — comme tout le monde.
- Si la promotion d'un produit est moins profonde que la réduction membre, le membre obtient toujours son prix membre.

Cette comparaison — et le prix réellement facturé à un membre lors du paiement — est résolue de la même manière partout où il est affiché : les pages produit, le panier, le paiement et les confirmations de commande sont toujours cohérents.

## Quels produits bénéficient des tarifs membres

Les tarifs membres s'appliquent aux produits **Simples**, **Variables** et **Numériques**. Ils ne s'appliquent **pas** aux Bundles de produits, aux Cartes cadeaux, aux Produits personnalisables, aux Produits configurables ou aux Produits de réservation — ces types de produits sont facturés via leurs propres chemins de tarification qui ne prennent pas actuellement en charge une réduction membre. Si vous avez besoin d'un avantage réservé aux membres sur l'un de ces types de produits, envisagez plutôt de restreindre l'accès à celui-ci (voir [Accès réservé aux membres](membership-gates)) plutôt que de vous fier à un prix réduit.

## Exemple : Un niveau de gros avec une tarification par liste de prix

**Scénario :** Votre niveau « Trade » bénéficie de prix de gros qui varient selon le produit, et non d'un pourcentage fixe.

1. Sur le niveau Trade, définissez le **Mode de tarification** sur **Liste de prix par produit**.
2. Accédez à **Adhésions > Prix des membres** et ajoutez une ligne : Niveau = `Trade`, Produit = `Ceramic Planter — Large`, Prix membre = `18.00`.
3. Répétez pour chaque produit que vous souhaitez vendre en gros. Les produits pour lesquels vous n'ajoutez pas de ligne conservent leur prix normal pour les membres Trade.

## Exemple : Un niveau VIP avec une réduction fixe

**Scénario :** Votre niveau « VIP » bénéficie de 15 % de réduction sur tout, sans configuration par produit.

1.

Sur le niveau VIP, définissez le **Mode de tarification** sur **Pourcentage de réduction sur le prix normal**.
2.

Définissez le **Pourcentage de réduction** sur `15`.
3.

Chaque produit simple, variable et numérique de votre catalogue est désormais à 15 % de réduction pour les membres VIP, à moins qu'une vente en direct ne propose déjà une remise plus élevée.

## Conseils

- Utilisez une liste de prix pour un petit ensemble de produits soigneusement sélectionnés que vous gérez activement (comme un catalogue de gros) ; utilisez un pourcentage pour une offre large qui est facile à comprendre.
- Les prix réservés aux membres vous permettent de fixer, par exemple, le prix de la taille petite différemment de celui de la taille grande - définissez la ligne de prix au niveau du produit comme sauvegarde et ajoutez des lignes de variantes uniquement lorsque le prix diffère réellement.
- Souvenez-vous que les prix réservés aux membres et une vente en direct ne s'additionnent pas - si vous ne voyez pas la remise membre attendue, vérifiez si un prix de vente actif est déjà plus bas.
- Testez un prix membre en vous connectant en tant que (ou en imitant) un membre réel et en visualisant la page produit - c'est le moyen le plus rapide de confirmer qu'une ligne de liste de prix est correctement configurée.
- Les produits regroupés, les cartes-cadeaux, les produits personnalisables, les produits configurables et les produits de réservation ne montrent pas de prix réservés aux membres - ne perdez pas de temps à résoudre un problème lié à une ligne de liste de prix pour l'un de ceux-ci ; ajoutez une barrière "Réservé aux membres" si vous souhaitez limiter l'accès à ces produits.

