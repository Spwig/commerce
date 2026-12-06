---
title: Portes réservées aux membres
---

Une porte contrôle ce que ne peut voir ou faire un non-membre sur un produit spécifique, indépendamment du prix. Utilisez une porte lorsque vous souhaitez qu'un produit soit réservé aux membres - que cela signifie cacher son prix, bloquer le bouton d'achat, ou cacher le produit entièrement.

## Les trois modes de porte

Accédez à **Abonnements > Portes de produits**, trouvez (ou ajoutez) le produit que vous souhaitez restreindre, puis choisissez un **mode réservé aux membres** : 

| Mode | Ce que voit un non-membre |
|---|---|
| **Ouvert à tous** | Aucune restriction - la valeur par défaut pour chaque produit |
| **Cacher le prix aux non-membres** | La page produit et les listes affichent le produit, mais le prix est caché jusqu'à ce que le client en soit un membre qualifié |
| **Afficher le prix, bloquer l'achat par les non-membres** | Le prix est visible, mais l'ajout au panier et la caisse sont bloqués pour les non-membres |
| **Cacher le produit entièrement aux non-membres** | Le produit n'apparaît nulle part où un non-membre le verrait - listes, recherche, ou un lien direct |

Définissez éventuellement un **niveau requis** - laissez-le vide pour permettre à *tous* les membres actifs de passer la porte, ou choisissez un niveau spécifique (par exemple, uniquement VIP) afin que les autres membres soient traités comme des non-membres pour ce produit.

## Choix d'un mode : le compromis SEO

**Cacher le prix** et **Afficher le prix, bloquer l'achat** conservent le produit découvrable - il est indexé par les moteurs de recherche, apparaît dans votre sitemap et vos flux de produits, et peut générer du trafic organique et un intérêt "extrait" même de personnes qui n'en sont pas encore des membres. C'est généralement le meilleur choix si vous souhaitez que l'exclusivité fasse partie de votre marketing.

**Cacher le produit entièrement** retire le produit des listes du magasin, de la recherche et (puisqu'il n'est pas rendu aux visiteurs anonymes) efficacement de l'indexation par les moteurs de recherche. Choisissez-le uniquement lorsque le produit ne devrait pas être découvrable du tout par le public - par exemple, un catalogue de vente au détail interne, ou une gamme de produits sous embargo jusqu'à un lancement.

Si vous hésitez, commencez par **Cacher le prix** ou **Afficher le prix, bloquer l'achat** - vous pouvez toujours resserrer vers **Cacher entièrement** plus tard, mais récupérer la visibilité SEO après avoir caché un produit est plus lent.

## Valeur par défaut pour l'ensemble du magasin

Par défaut, chaque produit est **Ouvert à tous**. Pour rendre *l'ensemble du magasin* réservé aux membres en un seul endroit, définissez **Mode réservé aux membres pour l'ensemble du magasin** sous **Paramètres du site > Commerce électronique** (optionnellement en associant un **niveau requis pour l'ensemble du magasin**). Chaque produit hérite alors de cette porte - sauf les produits qui disposent de leur propre porte, qui remplace toujours la valeur par défaut de l'ensemble du magasin (y compris en réinitialisant un produit individuel sur **Ouvert à tous**).

## Comment fonctionne la qualification

Un visiteur "qualifie" une porte lorsqu'il possède un abonnement actif (voir [Aperçu des abonnements](membership-overview) pour ce qui compte comme actif) et, si la porte spécifie un **niveau requis**, son abonnement est dans ce niveau exact. Un visiteur qualifié voit le produit exactement comme un produit non restreint - prix plein, pleinement achetable, pleinement visible.

## Exemple : Une mise en vente anticipée

**Scénario :** Une nouvelle gamme de produits ne doit être visible et achetable que par votre niveau VIP pendant ses deux premières semaines.

1. Publiez le produit normalement.
2. Accédez à **Abonnements > Portes de produits**, sélectionnez le produit, puis définissez le **mode réservé aux membres** sur **Cacher le produit entièrement aux non-membres**.
3. Définissez le **niveau requis** sur `VIP`.
4. Après la période d'accès anticipé, changez le mode en **Ouvert à tous** pour le rendre disponible dans l'ensemble du magasin.

## Conseils

Préservez tous les formats markdown, les chemins d'images, les blocs de code et les termes techniques.

- Une porte d'accès est indépendante de la [Tarification réservée aux membres](member-pricing) — vous pouvez restreindre la visibilité d'un produit sans lui accorder de réduction membre, et inversement.
- Si un produit doit rester entièrement visible mais simplement récompenser les membres avec un prix inférieur, vous n'avez pas besoin de porte d'accès — la Tarification réservée aux membres gère cela à elle seule.
- Combinez **Niveau requis** avec votre niveau le plus élevé pour créer une gamme véritablement « exclusive VIP », distincte des niveaux inférieurs qui ne reçoivent qu'une réduction.
- Examinez périodiquement les produits restreints — un produit laissé sur **Masquer entièrement** après la fin d'une période promotionnelle est invisible pour les clients que vous souhaitez peut-être maintenant le consulter.
- Les portes d'accès s'appliquent par produit, et non par catégorie — pour restreindre une catégorie entière, appliquez le même mode à chaque produit qu'elle contient.