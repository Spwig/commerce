---
slug: upgrades-maintenance
title_i18n_key: Upgrades & Maintenance
category: getting-started
component: management
keywords:
  - upgrade
  - update
  - maintenance
  - version
  - doctor
  - diagnostics
  - health check
  - rollback
  - backup before upgrade
  - system upgrade
  - what's new
  - release notes
  - changelog
  - pre-upgrade checks
url_patterns:
  - /admin/management/systemmetrics/upgrade/
  - /admin/management/systemmetrics/check-updates/
related:
  - database-backups
  - maintenance-mode
  - installation-guide
  - system-requirements
  - platform-updates
published: true
---

Spwig receives regular updates with new features, performance improvements, and security fixes. This guide covers how to upgrade your installation, use the diagnostic tool, and handle maintenance tasks.

## Upgrading Spwig

### Before you upgrade

1. **Create a backup** — go to **Management > System Metrics > Create Full Backup** or run the backup script from the command line. This is your safety net if anything goes wrong.
2. **Check current version** — visible in **Management > System Metrics** or on the admin dashboard footer.
3. **Review what's changed** — open the **System Upgrade** page to read the full release notes for the new version before you install it, including any extra steps the release calls out (see below).

### Reviewing what's new on the System Upgrade page

When Spwig detects a newer version, **System Dashboard** shows an **Update Available** quick action. Click it — or navigate to **System Dashboard > Platform Updates** first to preview the changelog, then continue — to open the **System Upgrade** page.

The page shows:

- **Current Version** and **Available Version** cards, so you can confirm exactly which versions you're moving between
- A **What's New in {version}** section — a short summary of the release, followed by the full release notes formatted with headings and bullet lists, exactly as the maintainers wrote them
- **Pre-Upgrade Checks** — disk space, database connection, a recent backup, write permissions, and connectivity to the Spwig update server. Click **Run Pre-flight Checks**; the **Start Upgrade** button stays disabled until every check passes
- A **Before You Upgrade** banner reminding you that a backup is created automatically, your store enters maintenance mode briefly during the upgrade, and you shouldn't close the page or navigate away while it runs

Read the **Upgrade notes** in the What's New section carefully — some releases call out steps you need to take yourself after upgrading. For example, a release that adds a new image format might ask you to regenerate your product thumbnails from **Media Library > Image Processing** so images already in your library pick up the improvement; new uploads get it automatically, but your existing catalog needs a manual refresh.

Once the pre-flight checks pass, click **Start Upgrade** to begin from the browser. A progress bar tracks each stage, and the page reloads automatically once the upgrade completes. This is the recommended path for most merchants — use the SSH-based script below if you need more direct control over the process.

### Running an upgrade

SSH into your server and navigate to your Spwig installation directory (typically `/opt/spwig`):

```bash
./upgrade.sh
```

The upgrade script:

1. **Pre-flight checks** — verifies disk space, Docker health, and service status
2. **Dry-run database migrations** — tests that database changes will apply cleanly without actually changing anything
3. **Enters maintenance mode** — your store shows a maintenance page to visitors during the upgrade
4. **Creates a backup** — automatic safety backup before making changes
5. **Drains background workers** — waits for in-progress tasks (email sends, translations) to finish gracefully
6. **Pulls new images** — downloads the updated application from the Spwig registry
7. **Applies database migrations** — updates your database schema for the new version
8. **Restarts services** — brings up the application with the new version
9. **Health check** — verifies all services are running correctly
10. **Exits maintenance mode** — your store is back online

If the health check fails after the upgrade, the script **automatically rolls back** to the previous version and restores the backup.

### Upgrade options

```bash
./upgrade.sh              # Standard upgrade with maintenance mode
./upgrade.sh --dry-run    # Check what would change without applying
```

### After upgrading to 1.9.2

Spwig 1.9.2 is a security release. After it is installed, work through this list. Commands run on the server, in the same way as `docker exec spwig_shop python manage.py maintenance on` below (on a store installed from source, use `docker compose exec web ./manage.py ...` from the store's folder).

1. **Run `sync_ui_string_registry`** (`docker exec spwig_shop python manage.py sync_ui_string_registry`). It registers new storefront texts, such as the **Confirm subscription** page, so you can translate them under UI translations.
2. **Run `find_suspect_guest_accounts`** and look at what it lists. See [Managing Customer Accounts](managing-customer-accounts).
3. **If you sell licence keys, run `recount_license_activations` once.** See [License Key Management](license-key-management).
4. **If you use Microsoft Entra ID for single sign-on, turn on "My identity provider only issues verified email addresses"** (single-tenant directory without guest users only), or staff sign-ins are refused. See [Admin Single Sign-On (SSO)](sso-overview).
5. **If you use AI Shopping,** tick **Allow digital goods** for assistants that sell digital products, and enter spending limits in your store's currency. See [AI Shopping](ai-shopping).
6. **Look at webhook addresses and remote backup destinations that point at your own network.** Webhooks must now use public HTTPS addresses. Backups and migrations to a private-network host need `SPWIG_BACKUP_ALLOW_PRIVATE_HOSTS=1` or `SPWIG_MIGRATION_ALLOW_PRIVATE_HOSTS=1` in your `.env` file. See [Webhooks](webhooks-overview), [Database Backups](database-backups) and [Migration Troubleshooting](migration-troubleshooting).

**Stores installed from source with the shipped `docker-compose.yml`.** If your `.env` has no `SPWIG_SECRET_KEY`, the first start of 1.9.2 makes the store its own secret key (and an `EMAIL_ENCRYPTION_KEY`), keeps them in a new `secrets` volume, and moves your saved passwords and keys over to them. Staff and customers sign in again once, and links sent before the upgrade (such as password reset links) stop working. Spwig refuses to start on a key that was published with the software. If your store ran on that published key, a new key stops new forgeries, but it can't take back what someone who saw your database or a backup could already read. So you should also:

- make new API keys at your payment, payout, shipping and other providers, enter them in the admin, and revoke the old ones; make a new client secret at your SSO identity provider too
- if AI Shopping was on, ask your server administrator to run `docker compose exec web ./manage.py agentic_rotate_keys --overlap-days 0`
- delete or lock away database dumps and Spwig backups made before 1.9.2, including copies on remote storage, because they contain the published key
- if Celery containers from before the upgrade were still running during that first start, run `docker compose exec web ./manage.py rotate_secret_key --from-published` again; it is safe to repeat
- if you later restore a backup made before 1.9.2, keep the store's current key, as described in [Database Backups](database-backups)

If you go back to a version before 1.9.2, save the new keys into `.env` first, as the upgrading notes describe, and re-enter SSO client secrets and any email, SMS or social accounts saved since the upgrade. Stores installed with the Spwig installer and hosted stores aren't affected by the published key.

## The diagnostic tool

Spwig includes a built-in diagnostic tool that checks your entire installation for issues:

```bash
./doctor.sh
```

The doctor checks:

| Category | What it checks |
|----------|---------------|
| **System** | Disk space, RAM usage, CPU load |
| **Docker** | Docker engine health, container states, image versions |
| **Database** | PostgreSQL connectivity, migration status, connection pool health |
| **Cache** | Redis connectivity, memory usage |
| **Object storage** | MinIO connectivity, bucket accessibility |
| **Network** | DNS resolution, port accessibility, SSL certificate validity |
| **Application** | Service health endpoints, background worker status |

Each check shows a pass/fail result with details if something is wrong.

### Auto-fix mode

For common issues, the doctor can attempt automatic repairs:

```bash
./doctor.sh --fix
```

Auto-fix can resolve:

- Stopped containers (restarts them)
- Stale database connections (recycles the connection pool)
- Expired SSL certificates (triggers renewal)
- Full disk from old Docker images (prunes unused images)

The doctor always explains what it will fix before taking action.

## Maintenance mode

Maintenance mode shows visitors a "store is temporarily unavailable" page while you make changes. Your admin panel remains accessible.

### Enabling maintenance mode

From the admin panel: **Store Settings > Maintenance > Enable Maintenance Mode**

Or from the command line:

```bash
docker exec spwig_shop python manage.py maintenance on
```

### Disabling maintenance mode

From the admin panel: toggle the maintenance mode switch off.

Or from the command line:

```bash
./go-live.sh
```

### Bypass access during maintenance

While maintenance mode is active, you can access the store normally by adding a secret parameter to the URL. The bypass secret is shown in your `.env` configuration file under `MAINTENANCE_SECRET`.

## Managing services

### Viewing service status

Check the status of all Spwig services:

```bash
docker compose ps
```

This shows each service, its state (running, stopped, restarting), and its health status.

### Viewing logs

Check logs for a specific service:

```bash
docker logs spwig_shop          # Application logs
docker logs spwig_celery         # Background worker logs
docker logs spwig_nginx          # Web server access logs
docker logs spwig_db             # Database logs
```

Add `--tail 100` to see the last 100 lines, or `--follow` to watch logs in real time.

### Restarting a service

If a specific service needs restarting:

```bash
docker compose restart shop      # Restart the application
docker compose restart celery    # Restart background workers
docker compose restart nginx     # Restart the web server
```

To restart all services:

```bash
docker compose restart
```

## Component updates

Spwig features a component marketplace where you can install themes, payment providers, shipping integrations, and other extensions. Components update independently from the core platform.

Navigate to **Management > Component Updates** to check for available component updates. Updates are downloaded and applied automatically when you approve them.

## Tips

- **Upgrade regularly** — staying on the latest version ensures you have security fixes and access to new features
- **Read the What's New section before you click Start Upgrade** — it's the fastest way to spot a required database migration, a security fix, or an **Upgrade notes** callout you need to act on afterward
- **Always backup first** — even though the upgrade script creates an automatic backup, having your own gives extra safety
- **Run doctor after issues** — if your store behaves unexpectedly, `./doctor.sh` is the fastest way to identify problems
- **Schedule upgrades for low-traffic times** — maintenance mode briefly interrupts customer access, so upgrade during quiet hours
- **Keep disk space available** — upgrades need temporary space for new images and backups. Maintain at least 5 GB free.
