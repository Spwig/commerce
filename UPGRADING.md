# Upgrading Spwig

Two paths exist depending on how you installed Spwig. Pick the one
that matches your setup.

---

## 1. Installer-based install (recommended)

If you installed Spwig with the
[Spwig/spwig installer](https://github.com/Spwig/spwig), your host
runs pre-built signed container images pulled from Spwig's registry.
Upgrades happen through the platform admin.

**In the admin:**

1. Navigate to **Admin → Platform → Updates**.
2. Click *Check for updates*.
3. Review the release notes for the version offered.
4. Click *Install update*.

The upgrader service (running in your compose stack as
`docker compose --profile upgrader up -d`) pulls the new signed images
from `registry.spwig.com`, runs a database migration, and restarts the
containers. Zero-downtime rolling is not currently supported —
downtime during the upgrade is typically 15–30 seconds.

**Command line equivalent** (if you prefer):

```bash
docker compose pull
docker compose up -d
docker compose exec web ./manage.py migrate --noinput
docker compose exec web ./manage.py collectstatic --noinput
```

**⚠ Do not use this path if you've modified the code.** The signed
images are built from a specific commit on `Spwig/commerce`; any
edits you've made to Python, templates, or static files inside the
container filesystem are replaced. Custom components installed
through the marketplace live in a separate volume (`components_data`)
and survive upgrades.

---

## 2. Source-form install (git clone + build)

If you cloned this repo and built the images yourself (`docker compose
build`), you own the upgrade path. Standard git workflow:

```bash
# From the repo root
git pull origin main
docker compose build
docker compose up -d
docker compose exec web ./manage.py migrate --noinput
docker compose exec web ./manage.py collectstatic --noinput
```

Read the release notes at
[github.com/Spwig/commerce/releases](https://github.com/Spwig/commerce/releases)
before pulling — some releases include breaking migrations or config
changes that need attention.

**Upgrading to 1.9.2 or later:** if `.env` doesn't set `SPWIG_SECRET_KEY`,
the first start makes the store its own secret key, keeps it in the
`secrets` volume, and moves saved passwords off the key that older
versions of `docker-compose.yml` used. Staff and customers sign in again
once. In the same way it makes an `EMAIL_ENCRYPTION_KEY` if `.env` has none,
and encrypts SSO client secrets that were saved in plain text.

If you set `SPWIG_SECRET_KEY` in `.env` yourself instead, the first start
with it moves the data off the published key once, in the same way.

If Celery containers from before the upgrade were still running during that
first start, run `docker compose exec web ./manage.py rotate_secret_key
--from-published` again. It re-encrypts what they saved with the old key and
is safe to repeat.

If you restore a backup made before 1.9.2, keep the store's current key: the
backup holds the published key in `config/keys.env`, so don't copy that line
into `.env` (Spwig won't start with it). Right after the restore, run
`docker compose exec web ./manage.py rotate_secret_key --from-published
--resign`. `--resign` also re-signs the records signed with the old key (the
installation date and the agent activity log). Use it only then: anyone who
holds the published key can make records it would accept.

**If your store ran on the published key**, a new key stops new forgeries,
but anything encrypted with the old key could be read by anyone who saw the
database or a backup. That is every store installed from source with the
shipped `docker-compose.yml` and no `SPWIG_SECRET_KEY` in `.env` before
1.9.2. After upgrading:

- Make new API keys and secrets at your payment, payout, shipping, exchange
  rate, product feed, SEO, translation, backup storage and POS terminal
  providers, enter them in the admin, and revoke the old ones. Make a new
  client secret at your SSO identity provider too: it was saved in plain text.
- If agentic commerce was on, replace its signing keys now:
  `docker compose exec web ./manage.py agentic_rotate_keys --overlap-days 0`.
- Delete database dumps and Spwig backups made before 1.9.2, including
  copies on remote storage, or keep them where nobody else can read them.
  They hold the published key in `config/keys.env` next to the encrypted
  passwords.

**If you've forked with local changes**, rebase or merge your fork
against `Spwig/commerce/main` before rebuilding. Standard git conflict
resolution applies.

**Do NOT enable the `--profile upgrader` compose profile on a
source-form install.** The upgrader replaces containers with signed
images from `registry.spwig.com` — it will overwrite the local build
you produced from your own source.

---

## Component updates (both paths)

Themes, providers, widgets, and other marketplace components install
into `components_data/` in a separate Docker volume. They never touch
core code and can be upgraded independently at any time via the
**Admin → Marketplace** UI, regardless of which install path you're on.

---

## Data migrations

Both paths run `./manage.py migrate` as part of the upgrade. The
Django ORM handles schema changes idempotently — safe to re-run if
interrupted. Take a database backup before upgrading in production:

```bash
# umask 077: the dump holds saved passwords (encrypted) and customer data
(umask 077 && mkdir -p backups && docker compose exec -T db \
  pg_dump -U ${DB_USER:-shop_user} ${DB_NAME:-shop_db} \
  | gzip > backups/pre-upgrade-$(date +%Y%m%d-%H%M%S).sql.gz)
```

Restoring:

```bash
gunzip -c backups/pre-upgrade-YYYYMMDD-HHMMSS.sql.gz \
  | docker compose exec -T db psql -U ${DB_USER:-shop_user} ${DB_NAME:-shop_db}
```

---

## Rollback

**Installer-based**: Admin → Platform → Updates → *Rollback to previous
version* (available for 7 days after each upgrade; the upgrader keeps
the previous image tagged locally).

**Source-form**: `git checkout` the previous tag, `docker compose
build`, restart. Restore the pre-upgrade database backup if the new
version had migrations that don't rollback cleanly.

Going back to a version before 1.9.2 and keeping the current database? Before
`git checkout`, while the new version still runs, save the keys it made into
`.env` (skip any that `.env` already sets), or the older version can't read
saved passwords. Each line says FAILED if the key was not saved:

```bash
sed -i '/^SPWIG_SECRET_KEY=$/d; /^EMAIL_ENCRYPTION_KEY=$/d' .env
key=$(docker compose exec -T web cat /opt/shop-platform/secrets/secret_key) && [ -n "$key" ] \
  && printf 'SPWIG_SECRET_KEY=%s\n' "$key" >> .env && chmod 600 .env || echo "FAILED: secret key not saved"
key=$(docker compose exec -T web cat /opt/shop-platform/secrets/email_encryption_key) && [ -n "$key" ] \
  && printf 'EMAIL_ENCRYPTION_KEY=%s\n' "$key" >> .env && chmod 600 .env || echo "FAILED: email key not saved"
unset key
```

A pre-upgrade database backup still uses the old key: skip this if you restore
one. Older versions don't pass the email encryption key on, so SSO client
secrets, and email, SMS and social accounts saved since the upgrade, must be
entered again there.

---

## Support

Bug reports and questions:
[github.com/Spwig/commerce/issues](https://github.com/Spwig/commerce/issues).
Security-related issues: see [SECURITY.md](SECURITY.md).
