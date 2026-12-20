---
slug: database-backups
title_i18n_key: Database Backups
category: getting-started
component: management
keywords:
  - database backup
  - create backup
  - backup schedule
  - automatic backup
  - download backup
  - restore backup
  - remote storage
  - Amazon S3
  - Google Drive
  - Dropbox
  - SFTP backup
  - backup encryption
  - data protection
  - backup retention
url_patterns:
  - /admin/management/systemmetrics/create-full-backup/
  - /admin/management/systemmetrics/backup-schedule/
  - /admin/management/systemmetrics/restore/
  - /admin/management/systemmetrics/remote-storage/
related:
  - maintenance-mode
  - shop-dashboard
published: true
---

Regular backups protect your store's data — orders, customers, products, and configuration — against hardware failures, accidental deletions, and other unexpected events. Spwig's backup system lets you create on-demand backups, set automatic schedules, download backups locally, restore from any saved backup, and copy backups to remote storage destinations like Amazon S3 or Google Drive.

Navigate to **Management > System Metrics** and use the toolbar links to access the backup tools.

![System Dashboard with backup tools](/static/core/admin/img/help/database-backups/system-dashboard.webp)

## Creating a manual backup

Run a backup any time before making significant changes — such as a product import, a theme update, or a platform upgrade.

1. Navigate to **Management > System Metrics**
2. Click **Create Full Backup** from the toolbar
3. Enter a descriptive **Name** for the backup (e.g., `before-july-import`)
4. Choose a **Backup Type**:
   - **Full System** — the database, all media files and the files of downloadable products (recommended). If it is encrypted, also the server's settings and keys
   - **Database Only** — store data only, without uploaded images and files. Use this if your store keeps its media files in S3: other backups don't include those
5. Optionally turn on **Encrypt Backup** (see [Encrypting backups](#encrypting-backups))
6. Click **Start Backup**

Spwig creates the backup in the background. A progress indicator shows the current stage. When it is complete, the backup appears on the **Restore** page with its file size. If there isn't enough free disk space, the backup stops before it starts and tells you how much it needs.

## Downloading a backup

You can download any completed backup to keep a local copy on your computer.

1. Navigate to **Management > System Metrics**
2. Click **Restore** from the toolbar
3. Click the download button next to the backup

The backup file downloads as a compressed archive. Store it in a safe place — on a separate device or cloud storage — so you have a copy independent of your server. It contains your customers' details, so keep it private.

## Scheduling automatic backups

Automatic backups run in the background without any action from you, so your data is protected even if you forget to create manual backups.

1. Navigate to **Management > System Metrics**
2. Click **Backup Schedule**
3. Check **Enable Automatic Backups**
4. Set the **Frequency**:
   - **Daily** — runs once per day at the time you specify
   - **Weekly** — runs once per week on the day you choose
   - **Monthly** — runs on a specific day of the month
5. Set the **Time** the backup should run (server time, typically UTC — 03:00 AM is a good low-traffic time)
6. Choose the **Backup Type** (Full System or Database Only)
7. Set **Retention Days** — backups older than this many days are deleted automatically (default: 30 days). The newest good backup is always kept. A full backup is about as large as your media files, so 30 of them can fill a small server
8. Optionally check **Encrypt Backup** to encrypt the backup file at rest
9. If you have remote storage destinations configured, select them under **Remote Destinations** to automatically upload scheduled backups
10. Click **Save Schedule**

The **Next Run** timestamp updates immediately and shows when the next automatic backup will occur.

Backups made from 1.9.2 on also include your **private uploads**, such as files customers sent that aren't public, so restoring one brings those back too.

## Encrypting backups

An encrypted backup can only be opened with your backup passphrase. We recommend it, and more so if you download backups or send them to remote storage. Only encrypted backups contain the server's settings and keys, which a new server needs to read your saved payment and email passwords. The same goes for the keys that sign your components: an unencrypted backup never contains any keys.

1. Add a line to the `.env` file on your server: `BACKUP_PASSPHRASE=` followed by a long passphrase
2. Apply the change. In the folder that has the `.env` file, usually `/opt/spwig`, run `docker compose up -d && docker compose restart nginx`. Only restarting the store is not enough, because it doesn't read the `.env` file again. The store is unavailable for a minute or two
3. **Keep a copy of the passphrase somewhere other than the server.** Without it, nobody can open your encrypted backups, including Spwig support

You can open an encrypted backup without Spwig: `gpg --decrypt backup.tar.gz.gpg > backup.tar.gz`

## Restoring from a backup

Restoring replaces your current store data with the contents of a backup. Use this to recover from data loss or to undo unwanted changes.

> **Important:** Restoring will replace all current data with the backup's data. Your store will be placed in maintenance mode during the restore. Inform your team before running a restore.

1. Navigate to **Management > System Metrics**
2. Click **Restore** from the toolbar
3. The restore list shows all available backups with their dates and sizes
4. Click **Restore** next to the backup you want to use
5. Choose whether to skip the database or the media files
6. Type `RESTORE`, then click **Start Restore**

Spwig closes the store, including its API and background jobs, so that no new orders or payments come in. It makes a safety backup of the current store, so you can undo the restore. It then loads your backup into a second database and only switches to it when that has worked. If something fails before the switch, your store's data is unchanged, and the store opens again.

Good to know:

- Orders placed after the backup was made are not in the restored store. They are in the safety backup
- Payments taken since the backup are not in the restored store either, and your payment provider won't report them again. Compare the payments in your provider's dashboard with your orders, starting from the date of the backup
- Images added after the backup are kept
- Everyone has to sign in again
- **Automatic jobs stay paused** until you resume them: subscription payments, payouts, scheduled campaigns, customer journeys, gift card emails and reminders. The restored store doesn't know what it did after the backup was made, and would do it again. Every admin page shows a notice with a link that tells you what to check first. Subscriptions stay as they are today, not as they were in the backup: one that was paid, paused or cancelled since is not charged again. The notice lists those that were cancelled or paused, so you can reactivate any that were stopped by mistake. If a customer changed their card or add-ons after the backup, check their subscription before you resume
- A few emails can go out a second time: ones that were waiting to be sent when the backup was made, and back-in-stock messages
- The server's settings in the backup are not applied. They are there for setting up a new server
- The replaced database stays on the server for up to 7 days, in case anything is missing. Spwig support can help you look in it
- The Restore page shows how the last restore ended. If it says to restart the store, run `docker compose restart` in the store's folder

### Restoring on a new server

1. Install the same version of Spwig, or a newer one
2. If the backup is encrypted, open it and find `config/keys.env`. Use its lines to replace the same ones in the new server's `.env`, then run `docker compose up -d && docker compose restart nginx`. Without them, saved payment and email passwords can't be read. **Exception for backups made before Spwig 1.9.2:** a store installed from source that never set its own `SPWIG_SECRET_KEY` ran on a key that was published with Spwig. Its backups hold that key in `keys.env`. Don't copy the `SPWIG_SECRET_KEY` line from such a backup: Spwig refuses to start with a published key. Keep the new server's own key, and after the restore in step 4 run `docker compose exec web ./manage.py rotate_secret_key --from-published --resign`, which moves the saved passwords to the current key. Run it only for that case. Stores installed with the Spwig installer, and hosted stores, have their own keys and copy them as described
3. Copy the backup file into the `celery` container, for example `docker cp backup.tar.gz spwig_celery:/tmp/`
4. Run `docker exec -it spwig_celery python manage.py restore_backup /tmp/backup.tar.gz`. Subscriptions that were deleted after the backup was made are active again: cancel them before you resume automatic jobs
5. Restart the store with `docker compose restart`
6. Compare payments, refunds and payouts since the backup with your payment provider, then resume automatic jobs in the admin
7. Activate your licence again, and reinstall your payment, shipping and theme add-ons from the marketplace

Only restore a backup file you trust. A file made by someone else could change anything in your store.

## Setting up remote storage

Remote storage automatically copies your backups to an external destination — Amazon S3, Google Drive, Dropbox, or an SFTP server. This protects you against server-level failures.

1. Navigate to **Management > System Metrics**
2. Click **Remote Storage**
3. Click **Add Destination**
4. The setup wizard guides you through three steps:
   - **Step 1**: Choose your storage type (S3, Google Drive, Dropbox, or SFTP)
   - **Step 2**: Enter credentials for your chosen provider (see details below)
   - **Step 3**: Name the destination and test the connection
5. After the connection test passes, click **Save**

### Amazon S3 (and S3-compatible services)

You will need:
- **Access Key ID** and **Secret Access Key** from your AWS IAM user
- **Bucket Name** — the S3 bucket to upload backups to
- **Region** — the AWS region where the bucket is located (e.g., `us-east-1`)
- Optionally a **Prefix** (folder path inside the bucket, e.g., `spwig-backups/`)

S3-compatible services (Backblaze B2, Wasabi, MinIO, etc.) work the same way — enter the custom endpoint URL when prompted.

The endpoint must be a public internet address. To back up to a MinIO or other S3-compatible server on your own private network, your server administrator has to add `SPWIG_BACKUP_ALLOW_PRIVATE_HOSTS=1` to the `.env` file and apply it as described under [Encrypting backups](#encrypting-backups). Addresses used by cloud providers to describe the machine itself (link-local and metadata addresses) are always refused.

### Google Drive

Click **Connect with Google** on the credentials step. Spwig opens a Google OAuth window — sign in and grant permission to upload files. No credentials to copy manually.

### Dropbox

Click **Connect with Dropbox** on the credentials step. Sign in to Dropbox and approve access. Backups are uploaded to an `Apps/Spwig` folder in your Dropbox.

### SFTP

You will need:
- **Hostname** of your SFTP server
- **Port** (default: 22)
- **Username** and **Password** (or SSH private key)
- **Remote Path** — the directory on the server to upload backups to

Like S3, the SFTP host must be a public internet address unless `SPWIG_BACKUP_ALLOW_PRIVATE_HOSTS=1` is set in the store's `.env` file, which a NAS or other server on your own network needs. If the connection test is refused, the message names this setting. For any other failure the test shows a general message, and the details are in the server log.

### Setting a destination as default

On the **Remote Storage** page, click the toggle next to any destination to make it the **default**. The default destination automatically receives every backup — manual and scheduled — without needing to select it each time.

## Tips

- Run a manual backup before every significant change: product imports, theme edits, platform upgrades, or discount campaigns
- Schedule daily backups at a low-traffic time (e.g., 03:00 AM) to minimise any performance impact
- Set up at least one remote storage destination so backups survive even if the server itself has a problem
- The **Retention Days** setting controls how long local backups are kept — 30 days is a reasonable default for most stores, but increase it if storage space allows
- After a restore, check a few orders and products to confirm the data looks correct
