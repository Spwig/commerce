---
title: Sauvegardes de la base de données
---

Les sauvegardes régulières protègent les données de votre boutique — commandes, clients, produits et configuration — contre les pannes matérielles, les suppressions accidentelles et d'autres événements imprévus. Le système de sauvegarde de Spwig vous permet de créer des sauvegardes à la demande, de définir des plannings automatiques, de télécharger les sauvegardes localement, de restaurer à partir de n'importe quelle sauvegarde enregistrée et de copier les sauvegardes vers des destinations de stockage distantes telles qu'Amazon S3 ou Google Drive.

Accédez à **Gestion > Métriques du système** et utilisez les liens de la barre d'outils pour accéder aux outils de sauvegarde.

![Tableau de bord du système avec les outils de sauvegarde](/static/core/admin/img/help/database-backups/system-dashboard.webp)

## Création d'une sauvegarde manuelle

Lancez une sauvegarde à tout moment avant d'apporter des modifications importantes — telles qu'une importation de produits, une mise à jour de thème ou une mise à niveau de la plateforme.

1. Accédez à **Gestion > Métriques du système**
2. Cliquez sur **Créer une sauvegarde complète** dans la barre d'outils
3. Saisissez un **Nom** descriptif pour la sauvegarde (par exemple, `before-july-import`)
4. Choisissez un **Type de sauvegarde** :
   - **Système complet** — la base de données, tous les fichiers multimédias et les fichiers des produits téléchargeables (recommandé). Si elle est chiffrée, également les paramètres et les clés du serveur
   - **Base de données uniquement** — uniquement les données de la boutique, sans les images et fichiers téléversés. Utilisez cette option si votre boutique conserve ses fichiers multimédias dans S3 : les autres sauvegardes ne les incluent pas
5. Activez éventuellement **Chiffrer la sauvegarde** (voir [Chiffrement des sauvegardes](#encrypting-backups))
6. Cliquez sur **Démarrer la sauvegarde**

Spwig crée la sauvegarde en arrière-plan. Un indicateur de progression affiche l'étape actuelle. Une fois terminée, la sauvegarde apparaît sur la page **Restauration** avec sa taille de fichier. S'il n'y a pas assez d'espace disque libre, la sauvegarde s'arrête avant de commencer et vous indique combien d'espace est nécessaire.

## Téléchargement d'une sauvegarde

Vous pouvez télécharger toute sauvegarde terminée pour conserver une copie locale sur votre ordinateur.

1. Accédez à **Gestion > Métriques du système**
2. Cliquez sur **Restauration** dans la barre d'outils
3. Cliquez sur le bouton de téléchargement à côté de la sauvegarde

Le fichier de sauvegarde est téléchargé sous forme d'archive compressée. Conservez-le dans un endroit sûr — sur un appareil séparé ou un stockage cloud — afin d'avoir une copie indépendante de votre serveur. Il contient les détails de vos clients, gardez-le donc privé.

## Planification de sauvegardes automatiques

Les sauvegardes automatiques s'exécutent en arrière-plan sans aucune action de votre part, de sorte que vos données sont protégées même si vous oubliez de créer des sauvegardes manuelles.

1. Accédez à **Gestion > Métriques du système**
2. Cliquez sur **Planification des sauvegardes**
3. Cochez **Activer les sauvegardes automatiques**
4. Définissez la **Fréquence** :
   - **Quotidienne** — s'exécute une fois par jour à l'heure que vous spécifiez
   - **Hebdomadaire** — s'exécute une fois par semaine le jour que vous choisissez
   - **Mensuelle** — s'exécute un jour spécifique du mois
5. Définissez l'**Heure** à laquelle la sauvegarde doit s'exécuter (heure du serveur, généralement UTC — 03:00 est une bonne heure de faible trafic)
6. Choisissez le **Type de sauvegarde** (Système complet ou Base de données uniquement)
7. Définissez les **Jours de rétention** — les sauvegardes plus anciennes que ce nombre de jours sont supprimées automatiquement (par défaut : 30 jours). La dernière bonne sauvegarde est toujours conservée. Une sauvegarde complète est environ aussi grande que vos fichiers multimédias, donc 30 d'entre elles peuvent remplir un petit serveur
8. Cochez éventuellement **Chiffrer la sauvegarde** pour chiffrer le fichier de sauvegarde au repos
9. Si vous avez configuré des destinations de stockage distantes, sélectionnez-les sous **Destinations distantes** pour téléverser automatiquement les sauvegardes planifiées
10. Cliquez sur **Enregistrer la planification**

L'horodatage de la **Prochaine exécution** est mis à jour immédiatement et indique quand la prochaine sauvegarde automatique aura lieu.

## Chiffrement des sauvegardes

Une sauvegarde chiffrée ne peut être ouverte qu'avec votre phrase de passe de sauvegarde. Nous le recommandons, et d'autant plus si vous téléchargez des sauvegardes ou les envoyez vers un stockage distant. Seules les sauvegardes chiffrées contiennent les paramètres et les clés du serveur, dont un nouveau serveur a besoin pour lire vos mots de passe de paiement et d'e-mail enregistrés.

1.

Ajoutez une ligne au fichier `.env` sur votre serveur : `BACKUP_PASSPHRASE=` suivi d'une longue phrase de passe
2.

Appliquez la modification.

Dans le dossier qui contient le fichier `.env`, généralement `/opt/spwig`, exécutez `docker compose up -d && docker compose restart nginx`.

Redémarrer uniquement le magasin ne suffit pas, car il ne relit pas le fichier `.env`.

Le magasin est indisponible pendant une ou deux minutes
3. **Conservez une copie de la phrase de passe à un autre endroit que le serveur.** Sans elle, personne ne peut ouvrir vos sauvegardes chiffrées, y compris le support Spwig

Vous pouvez ouvrir une sauvegarde chiffrée sans Spwig : `gpg --decrypt backup.tar.gz.gpg > backup.tar.gz`

## Restauration à partir d'une sauvegarde

La restauration remplace les données actuelles de votre magasin par le contenu d'une sauvegarde. Utilisez cette fonction pour récupérer des données perdues ou annuler des modifications indésirables.

> **Important :** La restauration remplacera toutes les données actuelles par celles de la sauvegarde. Votre magasin sera placé en mode maintenance pendant la restauration. Informez votre équipe avant d'exécuter une restauration.

1. Accédez à **Gestion > Métriques du système**
2. Cliquez sur **Restaurer** dans la barre d'outils
3. La liste de restauration affiche toutes les sauvegardes disponibles avec leurs dates et tailles
4. Cliquez sur **Restaurer** à côté de la sauvegarde que vous souhaitez utiliser
5. Choisissez si vous souhaitez ignorer la base de données ou les fichiers multimédias
6. Tapez `RESTORE`, puis cliquez sur **Démarrer la restauration**

Spwig ferme le magasin, y compris son API et ses tâches en arrière-plan, afin qu'aucune nouvelle commande ou aucun nouveau paiement ne soit reçu. Il effectue une sauvegarde de sécurité du magasin actuel, afin que vous puissiez annuler la restauration. Il charge ensuite votre sauvegarde dans une seconde base de données et ne bascule dessus que si cela a fonctionné. Si un échec se produit avant la bascule, les données de votre magasin restent inchangées et le magasin rouvre.

Bon à savoir :

- Les commandes passées après la création de la sauvegarde ne figurent pas dans le magasin restauré. Elles se trouvent dans la sauvegarde de sécurité
- Les paiements effectués depuis la sauvegarde ne figurent pas non plus dans le magasin restauré, et votre prestataire de paiement ne les signalera pas à nouveau. Comparez les paiements dans le tableau de bord de votre prestataire avec vos commandes, à partir de la date de la sauvegarde
- Les images ajoutées après la sauvegarde sont conservées
- Tout le monde doit se reconnecter
- **Les tâches automatiques restent en pause** jusqu'à ce que vous les repreniez : paiements d'abonnement, virements, campagnes planifiées, parcours clients, e-mails de cartes cadeaux et rappels. Le magasin restauré ne sait pas ce qu'il a fait après la création de la sauvegarde et le refait. Chaque page d'administration affiche un avis avec un lien qui vous indique ce qu'il faut vérifier en premier. Les abonnements restent tels qu'ils sont aujourd'hui, et non tels qu'ils étaient dans la sauvegarde : ceux qui ont été payés, mis en pause ou annulés depuis ne sont pas facturés à nouveau. L'avis liste ceux qui ont été annulés ou mis en pause, afin que vous puissiez réactiver ceux qui ont été arrêtés par erreur. Si un client a changé sa carte ou ses options après la sauvegarde, vérifiez son abonnement avant de reprendre
- Quelques e-mails peuvent être envoyés une seconde fois : ceux qui étaient en attente d'envoi au moment de la sauvegarde, et les messages de réapprovisionnement
- Les paramètres du serveur dans la sauvegarde ne sont pas appliqués. Ils sont là pour configurer un nouveau serveur
- La base de données remplacée reste sur le serveur pendant 7 jours au maximum, au cas où quelque chose manquerait. Le support Spwig peut vous aider à y chercher
- La page Restauration indique comment s'est terminée la dernière restauration. S'il est indiqué de redémarrer le magasin, exécutez `docker compose restart` dans le dossier du magasin

### Restauration sur un nouveau serveur

1. Installez la même version de Spwig, ou une version plus récente
2. Si la sauvegarde est chiffrée, ouvrez-la et trouvez `config/keys.env`. Utilisez ses lignes pour remplacer les mêmes lignes dans le `.env` du nouveau serveur, puis exécutez `docker compose up -d && docker compose restart nginx`. Sans elles, les mots de passe de paiement et d'e-mail enregistrés ne peuvent pas être lus
3. Copiez le fichier de sauvegarde dans le conteneur `celery`, par exemple `docker cp backup.tar.gz spwig_celery:/tmp/`
4. Exécutez `docker exec -it spwig_celery python manage.py restore_backup /tmp/backup.tar.gz`. Les abonnements supprimés après la création de la sauvegarde sont à nouveau actifs : annulez-les avant de reprendre les tâches automatiques
5. Redémarrez le magasin avec `docker compose restart`
6. Comparez les paiements, remboursements et virements depuis la sauvegarde avec votre prestataire de paiement, puis reprenez les tâches automatiques dans l'administration
7. Réactivez votre licence et réinstallez vos modules de paiement, de livraison et de thème depuis le marketplace

Ne restaurez qu'un fichier de sauvegarde auquel vous faites confiance.

Un fichier créé par une autre personne pourrait modifier n'importe quoi dans votre boutique.

## Configuration du stockage distant

Le stockage distant copie automatiquement vos sauvegardes vers une destination externe — Amazon S3, Google Drive, Dropbox ou un serveur SFTP. Cela vous protège contre les pannes au niveau du serveur.

1. Accédez à **Gestion > Métriques du système**
2. Cliquez sur **Stockage distant**
3. Cliquez sur **Ajouter une destination**
4. L'assistant de configuration vous guide à travers trois étapes :
   - **Étape 1** : Choisissez votre type de stockage (S3, Google Drive, Dropbox ou SFTP)
   - **Étape 2** : Saisissez les identifiants de votre fournisseur choisi (voir les détails ci-dessous)
   - **Étape 3** : Nommez la destination et testez la connexion
5. Une fois le test de connexion réussi, cliquez sur **Enregistrer**

### Amazon S3 (et services compatibles S3)

Vous aurez besoin de :
- **Access Key ID** et **Secret Access Key** de votre utilisateur IAM AWS
- **Bucket Name** — le bucket S3 vers lequel les sauvegardes seront téléversées
- **Region** — la région AWS où se trouve le bucket (par ex. `us-east-1`)
- Facultativement, un **Prefix** (chemin de dossier à l'intérieur du bucket, par ex. `spwig-backups/`)

Les services compatibles S3 (Backblaze B2, Wasabi, MinIO, etc.) fonctionnent de la même manière — saisissez l'URL de point de terminaison personnalisée lorsqu'elle est demandée.

### Google Drive

Cliquez sur **Connect with Google** à l'étape des identifiants. Spwig ouvre une fenêtre Google OAuth — connectez-vous et accordez l'autorisation de téléverser des fichiers. Aucun identifiant à copier manuellement.

### Dropbox

Cliquez sur **Connect with Dropbox** à l'étape des identifiants. Connectez-vous à Dropbox et approuvez l'accès. Les sauvegardes sont téléversées dans un dossier `Apps/Spwig` de votre Dropbox.

### SFTP

Vous aurez besoin de :
- **Hostname** de votre serveur SFTP
- **Port** (par défaut : 22)
- **Username** et **Password** (ou clé privée SSH)
- **Remote Path** — le répertoire sur le serveur vers lequel les sauvegardes seront téléversées

### Définir une destination par défaut

Sur la page **Stockage distant**, cliquez sur l'interrupteur à côté de n'importe quelle destination pour en faire la **destination par défaut**. La destination par défaut reçoit automatiquement chaque sauvegarde — manuelle ou planifiée — sans avoir besoin de la sélectionner à chaque fois.

## Conseils

- Effectuez une sauvegarde manuelle avant chaque modification importante : importations de produits, modifications de thème, mises à niveau de la plateforme ou campagnes de remises
- Planifiez des sauvegardes quotidiennes à une heure de faible trafic (par ex. 03:00) pour minimiser tout impact sur les performances
- Configurez au moins une destination de stockage distant pour que les sauvegardes survivent même si le serveur lui-même rencontre un problème
- Le paramètre **Retention Days** contrôle la durée de conservation des sauvegardes locales — 30 jours est une valeur par défaut raisonnable pour la plupart des boutiques, mais augmentez-la si l'espace de stockage le permet
- Après une restauration, vérifiez quelques commandes et produits pour confirmer que les données sont correctes