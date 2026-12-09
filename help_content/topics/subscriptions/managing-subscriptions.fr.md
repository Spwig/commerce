---
title: Gestion des abonnements clients
---

La section des abonnements clients vous offre une vue d'ensemble de tous les abonnements récurrents actifs, en pause et annulés dans votre boutique. Depuis cet espace, vous pouvez surveiller la santé de la facturation, consulter les détails de chaque abonnement et prendre des mesures en cas de problème.

## Consultation des abonnements clients

Accédez à **Abonnements > Abonnements clients** pour afficher la liste complète des abonnements de tous les clients.

![Liste des abonnements clients](/static/core/admin/img/help/managing-subscriptions/subscription-list.webp)

La liste affiche le client, le nom du plan, le statut actuel, la prochaine date de facturation et le nombre de cycles de facturation terminés pour chaque abonnement.

### Filtrage et recherche

Utilisez le panneau de filtres à droite pour restreindre les abonnements selon :

- **Statut** — Filtrer par Actif, Essai, En retard, En pause, Annulé ou Expiré
- **Plan** — Afficher les abonnements d'un plan spécifique
- **Mode de fournisseur** — Natif (géré par Stripe/PayPal) ou Repli (facturation interne)
- **Première commande : Jamais payée** — Abonnements dont la première commande est impayée ou annulée

Les abonnements démarrent lorsque leur première commande est payée. En cas de virement bancaire ou de paiement en espèces, c'est lorsque vous marquez la commande comme payée. Avant la version 1.9.1, un abonnement pouvait démarrer sans paiement. Après la mise à jour, vérifiez une fois les abonnements **Actifs** avec le filtre **Première commande : Jamais payée**. Si l'argent est bien arrivé, par exemple par virement bancaire, marquez la commande comme payée. Sinon, annulez l'abonnement, car son prochain renouvellement sera débité sur la carte enregistrée du client.

Le remboursement ou l'annulation d'une commande ne met pas fin à un abonnement qui a déjà démarré. Annulez également l'abonnement s'il doit prendre fin.

Utilisez la barre de recherche pour trouver des abonnements par adresse e-mail du client.

## Statuts des abonnements

Comprendre chaque statut vous aide à identifier les abonnements qui nécessitent une attention particulière :

| Statut | Signification |
|--------|---------------|
| **Essai** | Le client est en période d'essai gratuite ou à prix réduit |
| **Actif** | L'abonnement est en bonne santé — la facturation est à jour et l'accès est actif |
| **En retard** | Une tentative de paiement a échoué — le système réessaie. Le client conserve l'accès pendant la période de grâce |
| **En pause** | L'abonnement est temporairement suspendu — aucune facturation, aucun accès |
| **Annulé** | Une demande d'annulation a été effectuée. Le client peut encore avoir accès jusqu'à la date de fin de période |
| **Expiré** | L'abonnement a complètement pris fin — essai expiré, nombre maximal de cycles de facturation atteint ou période d'annulation écoulée |

Les abonnements **En retard** nécessitent le plus d'attention — si le paiement continue d'échouer et que la période de grâce s'écoule, l'abonnement sera suspendu.

## Consultation des détails d'un abonnement

Cliquez sur n'importe quel abonnement pour ouvrir la vue détaillée. Celle-ci affiche :

### Période de facturation actuelle

- **Début / Fin de la période actuelle** — Les dates de la fenêtre de facturation active
- **Prochaine date de facturation** — Quand la prochaine charge sera tentée
- **Dernière date de facturation** et **Dernier statut de facturation** — Résultat de la tentative de facturation la plus récente
- **Nombre de cycles de facturation** — Nombre de cycles de facturation réussis terminés

### Informations sur l'abonnement

- **Plan** et **Niveau de tarification** — Le plan et la fréquence de facturation auxquels le client est abonné
- **Produit / Variante** — Le produit du catalogue lié à cet abonnement (le cas échéant)
- **Quantité** — Nombre de places ou d'unités (pour les plans basés sur la quantité)
- **Jeton de paiement** — Le moyen de paiement stocké utilisé pour la facturation récurrente

### Détails de l'essai

Si l'abonnement est en période d'essai, la **Date de fin de l'essai** indique quand l'essai du client expire et que la facturation complète commence.

### Détails de l'annulation

Pour les abonnements annulés, vous pouvez voir :

- **Type d'annulation** — Si l'annulation était immédiate, en fin de période ou planifiée
- **Annulé le** — Quand la demande d'annulation a été effectuée
- **Motif de l'annulation** — Notes sur la raison pour laquelle le client a annulé (si enregistrées)
- **Délai de réactivation** — La dernière date à laquelle le client peut réactiver sans se réabonner depuis le début

### Période de grâce et engagements

- **Date de fin de la période de grâce** — Si un paiement a échoué, cela indique la date limite avant la suspension de l'accès
- **Date de fin de l'engagement minimum** — Pour les plans avec engagement minimum, la date d'annulation la plus précoce

## Mise en pause d'un abonnement

Un abonnement en pause suspend temporairement la facturation tout en suspendant également l'accès. C'est utile pour les clients qui souhaitent faire une pause sans annuler complètement.

Pour afficher les abonnements en pause, filtrez par **Statut : En pause**. La vue détaillée affiche :

- **Date de mise en pause** — Le moment où la pause a commencé
- **Raison de la pause** — Notes sur la raison de la pause
- **Date de reprise automatique** — Si définie, la date à laquelle l'abonnement reprendra automatiquement la facturation et l'accès

Les abonnements reprennent soit à la date de reprise automatique, soit lorsque le client réactive manuellement.

## Journaux des cycles de facturation

Chaque tentative de facturation — réussie ou échouée — est enregistrée dans le journal des cycles de facturation. Accédez à **Abonnements > Journaux des cycles de facturation** pour consulter cet historique.

![Liste des journaux des cycles de facturation](/static/core/admin/img/help/managing-subscriptions/billing-cycle-log.webp)

### Lecture d'une entrée du journal des cycles de facturation

Chaque entrée du journal enregistre :

- **Abonnement** — L'abonnement client auquel appartient cette tentative de facturation
- **Numéro de cycle** — Cycle de facturation séquentiel (Cycle 1 = premier prélèvement après l'essai)
- **Date de facturation** — Le moment où le prélèvement a été tenté
- **Statut** — En attente, En cours de traitement, Réussi, Échoué ou En cours de nouvelle tentative
- **Détail du montant** :
  - **Montant de base** — Le prix du plan avant tout ajustement
  - **Montant de la quantité** — Prélèvement supplémentaire pour la quantité de sièges/unités
  - **Montant des options** — Coût total des options actives
  - **Montant de la remise** — Total des remises appliquées
  - **Montant total** — Le montant final prélevé (ou tenté)
- **Moyen de paiement** — La carte ou le moyen de paiement utilisé
- **ID de transaction du fournisseur** — Le numéro de référence du fournisseur de paiement (utile pour les recherches de remboursements)
- **Raison de l'échec** — Si la facturation a échoué, la raison de l'échec (par ex., carte refusée, fonds insuffisants)

### Diagnostic des échecs de paiement

Si un client vous contacte au sujet d'un problème de facturation, trouvez son abonnement et consultez les journaux des cycles de facturation. Le champ **Raison de l'échec** explique ce qui s'est passé. Les raisons d'échec courantes incluent :

- **Carte refusée** — La carte du client a été rejetée par sa banque
- **Fonds insuffisants** — Le solde du compte était trop faible au moment de la facturation
- **Carte expirée** — Le moyen de paiement enregistré a expiré
- **Erreur réseau** — Un problème de connexion temporaire avec le fournisseur de paiement — se résout généralement lors d'une nouvelle tentative

Pour les échecs persistants, demandez au client de mettre à jour son moyen de paiement dans les paramètres de son compte.

## Comment les renouvellements sont exécutés

Chaque prélèvement de renouvellement réussi crée une nouvelle commande payée pour ce cycle de facturation — ce n'est pas simplement un enregistrement de paiement. Cette commande suit votre processus d'exécution normal exactement comme une commande passée lors de l'achat :

- **Produits physiques** — La commande de renouvellement entre dans votre file d'exécution régulière pour le picking, l'emballage et l'expédition. Elle n'est pas automatiquement allouée en stock dès que la carte est débitée, donc une pénurie temporaire de stock ne bloque jamais un prélèvement qui a déjà réussi — vous verrez toujours la commande et pourrez l'exécuter selon les stocks disponibles.
- **Produits numériques** — L'accès (liens de téléchargement, clés de licence) est automatiquement réattribué dès la création de la commande de renouvellement, de la même manière que pour un premier achat.

Les commandes de renouvellement copient les détails d'expédition et de facturation de la commande qui a démarré l'abonnement, vous n'avez donc pas besoin de ressaisir quoi que ce soit. Elles ne portent pas de badge spécial dans votre liste **Commandes**, mais vous pouvez toujours retracer un cycle spécifique jusqu'à sa commande : ouvrez **Abonnements > Journaux des cycles de facturation**, cliquez sur l'entrée du journal pour ce cycle, et le champ **Commande** y mène directement.

## E-mails automatiques d'abonnement

Spwig envoie automatiquement les e-mails du cycle de vie des abonnements — vous n'avez pas besoin de les déclencher manuellement. Ceux dont les marchands demandent le plus souvent :

| Email | Quand il est envoyé |
|-------|------------------|
| **Rappel de renouvellement** | Avant un paiement de renouvellement imminent |
| **Fin de l'essai** | Avant qu'un essai gratuit ou à prix réduit ne passe à la facturation complète |
| **Échec du paiement** | Immédiatement après un échec de paiement de renouvellement, puis à nouveau en tant que rappel final si la période de grâce approche (dunning) |
| **Confirmation de désistement** | Lorsqu'une souscription est annulée |

Spwig envoie également des courriels de bienvenue, de réussite du paiement, de mise en pause/réactivation, d'expiration, de réactivation, de changement de forfait et de fin de validité des modes de paiement aux moments appropriés dans le cycle de vie d'une souscription. Tous ces courriels sont des modèles de courriel ordinaires - consultez [Modèles de courriel](/help/email-templates) pour consulter ou personnaliser leur contenu et vous assurer qu'ils sont actifs.

## Gestion par les clients

Les clients n'ont pas besoin de vous contacter pour des modifications de souscription courantes - ils peuvent gérer leurs propres souscriptions depuis leur compte : consulter les détails et l'historique des factures, mettre en pause, reprendre, annuler et mettre à jour le mode de paiement enregistré. Cela couvre la plupart des demandes qui aboutiraient autrement dans votre file d'attente de support, donc lorsqu'un client contacte concernant sa souscription, il est utile de vérifier d'abord s'il a déjà essayé la page de son compte avant de modifier cela pour lui dans l'administration.

## Conseils

- Vérifiez la filtre **Impayé** hebdomadairement pour repérer les souscriptions à risque de désabonnement. Un court courriel au client résout souvent les problèmes de paiement avant la fin de la période de grâce.
- Les journaux de cycle de facturation sont en lecture seule - ils sont créés automatiquement et ne peuvent pas être modifiés. Cela garantit une trace d'audit fiable.
- Si une souscription d'un client affiche **Impayé** mais qu'ils ont déjà mis à jour leur mode de paiement, le prochain essai automatique prendra en compte la nouvelle carte. Les essais suivent le calendrier de la période de grâce configuré dans le forfait.
- Les souscriptions **Expirées** ne sont pas supprimées - elles restent visibles pour les rapports. Utilisez les filtres de date pour vous concentrer sur les souscriptions actives en ce moment.
- Pour les souscriptions en **Essai**, vérifiez la **Date de fin de l'essai** pour anticiper les premières factures imminentes et résoudre activement tout problème lié aux modes de paiement.
- Si un client dit qu'un renouvellement physique « n'est pas parti », vérifiez votre file de traitement habituelle plutôt que le registre de souscription - les commandes de renouvellement sont traitées de la même manière qu'une autre commande et ne passent pas devant la file.