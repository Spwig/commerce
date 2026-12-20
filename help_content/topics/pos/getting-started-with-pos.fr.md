---
title: Démarrage avec le POS
---

<!-- screenshots-needed:
- url: /en/admin/pos/
  filename: getting-started-dashboard.webp
  description: POS dashboard as it appears on a fresh install with no terminals registered
  save-to: core/static/core/admin/img/help/pos/
- url: /en/admin/pos/terminal-provider/wizard/step1/
  filename: getting-started-provider-wizard-step1.webp
  description: Payment provider wizard first step showing available provider options
  save-to: core/static/core/admin/img/help/pos/
- url: /en/admin/catalog/warehouse/
  filename: getting-started-store-location.webp
  description: Warehouse list showing a store location with the POS toggle enabled
  save-to: core/static/core/admin/img/help/pos/
-->

Spwig POS transforme n'importe quelle tablette ou navigateur en caisse enregistreuse complète en magasin — connectée à votre catalogue de produits, à votre inventaire et à votre historique de commandes. Cette liste de contrôle vous guide depuis une installation neuve jusqu'à l'enregistrement de votre première vente. Chaque étape est liée à un sujet dédié si vous souhaitez obtenir tous les détails.

![Tableau de bord POS](/static/core/admin/img/help/pos/getting-started-dashboard.webp)

## Étape 1 : Activer le POS pour un emplacement de magasin

Les terminaux POS sont liés à un emplacement de magasin physique. Dans Spwig, les emplacements de magasin sont des entrepôts marqués comme des emplacements de détail.

1. Accédez à **Catalogue > Entrepôts** dans la barre latérale d'administration.
2. Ouvrez l'entrepôt que vous souhaitez utiliser comme magasin, ou créez-en un nouveau.
3. Cochez l'option **Emplacement de détail** et saisissez un **Nom d'affichage POS** (par exemple, "Magasin High Street"). Ce nom apparaît sur les reçus et dans le sélecteur de terminaux.
4. Enregistrez l'entrepôt.

Si vous avez plusieurs magasins ou souhaitez les regrouper pour des rapports régionaux, créez d'abord un **Groupe de magasins** dans **POS > Groupes de magasins**, puis assignez chaque entrepôt à ce groupe. Les groupes de magasins vous permettent de définir une devise, un fuseau horaire et un modèle de reçu partagés que tous les emplacements du groupe hériteront.

## Étape 2 : Créer ou vérifier au moins un compte de personnel avec accès POS

Votre personnel se connecte au POS en utilisant les mêmes identifiants que ceux utilisés pour l'administration Spwig. Tout compte de personnel avec le statut **Actif** et au moins la permission `pos_admin` peut accéder au POS.

Pour vérifier ou accorder l'accès, allez dans **Paramètres > Gestion du personnel**, ouvrez le compte du membre du personnel et confirmez qu'il a le rôle POS approprié assigné. Aucun compte POS séparé n'est nécessaire.

> **Connexion à deux facteurs à la caisse :** si un compte utilise la connexion à deux facteurs, la caisse demande le code de l'application d'authentification après le mot de passe. Un code de récupération fonctionne également.

## Étape 3 : Enregistrer votre premier terminal POS

Un terminal représente une caisse ou un appareil unique. Vous l'enregistrez dans l'administration, puis associez un appareil physique à l'aide d'un code d'association à usage unique.

1. Accédez à **POS > Terminaux POS** et cliquez sur **+ Ajouter un terminal POS**.
2. Donnez un nom au terminal (par exemple, "Caisse avant") et assignez-le à l'emplacement de magasin activé à l'étape 1.
3. Enregistrez le terminal. Spwig génère un **code d'association de 8 caractères** — vous le verrez sur la page de détails du terminal.
4. Sur l'appareil que vous souhaitez utiliser comme caisse, ouvrez un navigateur et accédez à `/pos/`.
5. Saisissez le code d'association lorsqu'il est demandé. L'appareil est maintenant lié à ce terminal.

Le code d'association est à usage unique. Si vous devez réassocier un appareil, ouvrez le terminal dans l'administration et cliquez sur **Régénérer le code d'association**.

Pour les options de configuration matérielle (imprimante de reçus, lecteur de code-barres, tiroir-caisse), consultez [Configuration du terminal POS](pos-terminal-setup).

## Étape 4 : Configurer un fournisseur de paiement

Le fournisseur de paiement connecte vos lecteurs de cartes à un réseau de paiement tel que Stripe Terminal ou Square. Utilisez l'assistant de configuration en 5 étapes pour saisir vos identifiants.

1. Accédez à **POS > Fournisseurs de paiement** et cliquez sur **Configurer le fournisseur**.
2. L'assistant s'ouvre à `/admin/pos/terminal-provider/wizard/step1/`.

![Assistant de fournisseur de paiement](/static/core/admin/img/help/pos/getting-started-provider-wizard-step1.webp)

3.

Sélectionnez votre fournisseur (par exemple, **Stripe Terminal**) et suivez les instructions à l'écran au cours des cinq étapes : sélection du fournisseur → instructions de configuration → saisie des identifiants → test de la connexion → configuration de l'emplacement.
4.

Un badge vert **Connecté** confirme que l'intégration est active.

Si vous n'avez besoin que de paiements en espèces et de saisie manuelle de cartes, sélectionnez **Manuel** en tant que fournisseur — aucun identifiant n'est requis.

Pour les champs d'identifiants détaillés de chaque fournisseur pris en charge, consultez [Configuration du fournisseur de paiement POS](pos-payment-provider-setup).

## Étape 5 : Appairer un lecteur de carte

Avec un fournisseur de paiement connecté, vous pouvez appairer un lecteur de carte physique à l'un de vos terminaux à l'aide de l'assistant de lecteur en 3 étapes.

1. Accédez à **POS > Lecteurs de cartes** et cliquez sur **Ajouter un lecteur**.
2. L'assistant de lecteur démarre à `/admin/pos/reader/wizard/step1/`.
3. Sélectionnez votre fournisseur, puis choisissez **Enregistrer un nouvel appareil** (saisissez le code affiché sur l'écran du lecteur) ou **Découvrir les existants** (Spwig récupère les lecteurs déjà enregistrés auprès du fournisseur).
4. À l'étape finale, affectez le lecteur au terminal que vous avez créé à l'étape 3.

Chaque terminal prend en charge un lecteur de carte affecté. Vous pouvez réaffecter les lecteurs à tout moment depuis la liste des lecteurs de cartes.

## Étape 6 : Concevoir votre reçu (facultatif pour le premier jour)

Spwig crée automatiquement un modèle de reçu par défaut. Vous pouvez commencer à vendre immédiatement sans y toucher — le modèle par défaut imprime le nom de votre magasin, l'adresse, la vente détaillée, le mode de paiement et un pied de page « Merci pour votre achat ! ».

Lorsque vous êtes prêt à personnaliser, accédez à **POS > Modèles de reçus**. Les options incluent votre logo, le numéro d'identification fiscale, la promotion par code QR, la politique de retour et la largeur du papier (58 mm ou 80 mm pour les imprimantes thermiques). Vous pouvez créer des modèles distincts par magasin ou par groupe de magasins.

## Étape 7 : Ouvrir votre première caisse

Les caisses suivent qui a traité les ventes et combien d'espèces doivent se trouver dans le tiroir-caisse. Les caissiers ouvrent et ferment les caisses directement sur le POS.

1. Sur l'appareil appairé, accédez à `/pos/` et connectez-vous avec vos identifiants de personnel.
2. Sélectionnez le terminal et l'emplacement du magasin.
3. Spwig vous invite à **compter la caisse d'ouverture** — saisissez le montant d'espèces déjà présent dans le tiroir (saisissez `0` si le tiroir est vide).
4. Appuyez sur **Ouvrir la caisse**. La caisse est maintenant prête à vendre.

Pour une explication complète des caisses, des mouvements d'espèces et des rapports de rapprochement, consultez [Gestion des caisses POS](pos-shifts).

## Étape 8 : Encaisser votre première vente

Une fois la caisse ouverte, la vente est simple :

1. Recherchez des produits par nom, scannez un code-barres ou parcourez les catégories pour ajouter des articles au panier.
2. Appliquez une remise ou un code de bon si nécessaire.
3. Appuyez sur **Encaisser** pour commencer le paiement. Choisissez le mode de paiement (espèces, carte via lecteur, ou paiement fractionné).
4. Pour les paiements par carte, le lecteur invite le client à approcher ou insérer sa carte.
5. Le reçu s'imprime automatiquement (ou affiche une option de reçu numérique). La commande est enregistrée dans votre historique des commandes en temps réel.

## Étape 9 : Fermer la caisse en fin de journée

La fermeture d'une caisse verrouille le registre et génère un résumé de rapprochement.

1. Depuis le menu du POS, appuyez sur **Fermer la caisse**.
2. Comptez les espèces dans le tiroir et saisissez le total lorsqu'on vous le demande.
3. Spwig calcule les espèces attendues sur la base de la caisse d'ouverture, des ventes en espèces et de tout mouvement d'espèces pendant la caisse, et vous affiche l'écart.
4. Confirmez pour fermer. Le rapport de caisse est enregistré et visible dans **POS > Caisses** dans votre administration.

Enregistrez tout retrait ou ajout d'espèces dans le tiroir pendant la journée en tant que **mouvements d'espèces** (via le menu de la caisse) plutôt que d'ajuster le comptage de clôture — cela permet de maintenir votre rapprochement précis.

## Conseils

- Terminez les étapes 1 à 5 avant votre premier jour d'activité.

Les étapes 6 à 9 peuvent être effectuées le jour même.
- Utilisez un mot de passe fort mais mémorable — les employés du POS saisissent leurs identifiants au comptoir, donc des mots de passe trop complexes les ralentissent.
- Si le lecteur de cartes n'apparaît pas en ligne, cliquez sur **Synchroniser les lecteurs** sur la page Lecteurs de cartes pour obtenir le statut le plus récent auprès de votre fournisseur.
- Testez le processus complet (ouverture de tournée → vente → facture → fermeture de tournée) avec une transaction de test de 0,01 $ avant votre période de trading chargée.
- Le POS fonctionne en mode hors ligne pour les ventes en espèces basiques.

Les paiements par terminaux de carte nécessitent une connexion internet pour l'autorisation.
- Vous pouvez avoir plusieurs terminaux au même endroit de magasin — ajoutez un nouvel enregistrement de terminal dans l'administration et associez-le à un appareil différent.