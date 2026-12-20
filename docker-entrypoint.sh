#!/bin/bash
set -e

# Default Gunicorn workers (can be overridden by env var for fleet deployments)
export GUNICORN_WORKERS="${GUNICORN_WORKERS:-4}"

# Wait for database/connection pooler to be ready
if [ -n "${PGBOUNCER_HOST:-}" ]; then
    echo "Waiting for PgBouncer at ${PGBOUNCER_HOST}:${PGBOUNCER_PORT:-6432}..."
    while ! nc -z "$PGBOUNCER_HOST" "${PGBOUNCER_PORT:-6432}"; do
        sleep 0.1
    done
    echo "PgBouncer is ready!"
elif [ -n "${DB_HOST:-}" ]; then
    echo "Waiting for database at ${DB_HOST}:${DB_PORT:-5432}..."
    while ! nc -z "${DB_HOST}" "${DB_PORT:-5432}"; do
        sleep 0.1
    done
    echo "Database is ready!"
fi

# Ensure media directories exist and are writable
echo "Ensuring media directories exist and are writable..."
mkdir -p /app/media/media_library/thumbnails
mkdir -p /app/media/design
mkdir -p /app/media/themes
chown -R spwig:spwig /app/media 2>/dev/null || true

# Set setgid bit on media directories so new subdirectories created by any
# user (e.g. root via docker exec) inherit the spwig group and remain
# writable by the spwig user running gunicorn.
find /app/media -type d -exec chmod g+ws {} + 2>/dev/null || true

# Backups go in a private folder on a persistent volume, which the web server doesn't
# serve. core/settings.py picks the same folder (BACKUP_DIR): keep the two in step.
if [ -z "${BACKUP_DIR:-}" ]; then
    if mountpoint -q /app/backups; then
        BACKUP_DIR=/app/backups/store
    elif mountpoint -q /app/logs; then
        BACKUP_DIR=/app/logs/backups
    else
        BACKUP_DIR=/app/backups
    fi
fi
mkdir -p "$BACKUP_DIR"
chown spwig:spwig "$BACKUP_DIR" 2>/dev/null || true
chmod 700 "$BACKUP_DIR" 2>/dev/null || true

# Component signing keys, and uploads that must never be served (developers'
# packages on Spwig's marketplace), go beside the backups on the same private
# volume, never in the public media folder. core/settings.py picks the same
# folders (COMPONENT_SIGNING_DIR, PRIVATE_UPLOADS_DIR): keep the two in step. The
# volume's root belongs to root, so the app (spwig) can't create them itself.
if mountpoint -q /app/backups; then
    PRIVATE_VOLUME_DIR=/app/backups
elif mountpoint -q /app/logs; then
    PRIVATE_VOLUME_DIR=/app/logs
else
    PRIVATE_VOLUME_DIR=/app/backups
fi
COMPONENT_SIGNING_DIR="${COMPONENT_SIGNING_DIR:-$PRIVATE_VOLUME_DIR/component-signing}"
PRIVATE_UPLOADS_DIR="${PRIVATE_UPLOADS_DIR:-$PRIVATE_VOLUME_DIR/private-uploads}"
for private_dir in "$COMPONENT_SIGNING_DIR" "$PRIVATE_UPLOADS_DIR"; do
    mkdir -p "$private_dir"
    chown -R spwig:spwig "$private_dir" 2>/dev/null || true
    chmod 700 "$private_dir" 2>/dev/null || true
done
if [ -f "$COMPONENT_SIGNING_DIR/private_key.pem" ]; then
    chmod 600 "$COMPONENT_SIGNING_DIR/private_key.pem" 2>/dev/null || true
fi

# Database dumps used to be written to the public media folder. Close the folder to
# the web server, then move them out, but only to a place that outlives this container.
if [ -d /app/media/backups ]; then
    chmod 700 /app/media/backups || true
    if [ "$(df --output=target "$BACKUP_DIR" | tail -1)" = "/" ]; then
        echo "WARNING: there is no volume for backups, so old database dumps stay in /app/media/backups. Visitors can't open that folder any more. Add a volume at /app/backups."
    else
        echo "Moving database dumps out of the public media folder..."
        find /app/media/backups -maxdepth 1 -type f -exec mv --backup=numbered -t "$BACKUP_DIR" {} + || true
        rmdir /app/media/backups 2>/dev/null || echo "WARNING: could not move everything out of /app/media/backups. Please check it."
    fi
fi

# Ensure license directory exists and is writable
echo "Ensuring license directory exists and is writable..."
mkdir -p /opt/shop-platform/license
# Not recursive over /opt/shop-platform: the secrets volume there belongs to root.
chown spwig:spwig /opt/shop-platform 2>/dev/null || true
chown -R spwig:spwig /opt/shop-platform/license 2>/dev/null || true

# Verify the spwig user can actually write to the media directory
# (entrypoint runs as root, so we must test as spwig explicitly)
if ! su -s /bin/sh spwig -c "touch /app/media/.write_test" 2>/dev/null; then
    echo "Media directory not writable by spwig, attempting to fix permissions..."
    chown -R spwig:spwig /app/media 2>/dev/null || true
    find /app/media -type d -exec chmod g+ws {} + 2>/dev/null || true
fi
rm -f /app/media/.write_test

# Final verification as spwig user
if ! su -s /bin/sh spwig -c "touch /app/media/.write_test" 2>/dev/null; then
    echo "ERROR: Media directory /app/media is not writable by spwig user!"
    echo "Please ensure the volume has correct permissions for user 'spwig'"
    exit 1
fi
rm -f /app/media/.write_test
echo "✓ Media directory is ready"

# Setup component volume structure and symlinks
if [ -f /docker/setup-component-volume.sh ]; then
    /docker/setup-component-volume.sh
fi

# Clean up broken symlinks in persistent volume (e.g. "current" symlinks
# pointing to version directories that don't exist yet in the image)
find /app/components_data -xtype l -delete 2>/dev/null || true

# Fix components_data ownership if needed (volume may have been created by root)
if [ -d "/app/components_data" ]; then
    if ! touch /app/components_data/.write_test 2>/dev/null; then
        echo "Components data directory not writable, attempting to fix permissions..."
        chown -R spwig:spwig /app/components_data 2>/dev/null || true
    fi
    rm -f /app/components_data/.write_test

    # Final verification
    if ! touch /app/components_data/.write_test 2>/dev/null; then
        echo "WARNING: Components data directory /app/components_data is not writable!"
        echo "Provider installations from marketplace may fail."
        echo "Please ensure the volume has correct permissions for user 'spwig'"
    else
        rm -f /app/components_data/.write_test
        echo "✓ Components data directory is ready"
    fi
fi

# Grant Docker socket access to spwig user (for log viewer container status)
# The Docker socket GID varies across hosts, so detect it dynamically
if [ -S /var/run/docker.sock ]; then
    DOCKER_GID=$(stat -c '%g' /var/run/docker.sock)
    if ! getent group "$DOCKER_GID" > /dev/null 2>&1; then
        groupadd -g "$DOCKER_GID" docker_host 2>/dev/null || true
    fi
    DOCKER_GROUP=$(getent group "$DOCKER_GID" | cut -d: -f1)
    if [ -n "$DOCKER_GROUP" ]; then
        usermod -aG "$DOCKER_GROUP" spwig 2>/dev/null || true
        echo "✓ Docker socket access configured for log viewer"
    fi
fi

# Apply pending hotfixes (before any Python code runs)
# Hotfixes are compiled files (.pyc/.so) overlaid onto /app from a persistent volume.
# This must run for both web and celery containers so all processes use patched code.
if [ -f /docker/apply-hotfixes.sh ]; then
    /docker/apply-hotfixes.sh
fi

# Detect if we're running as a celery worker (not the web server)
IS_CELERY=false
if echo "$@" | grep -q "celery"; then
    IS_CELERY=true
    echo "Running as Celery worker - skipping web-only setup steps"
fi

# Two keys protect what the store saves: the secret key signs links and sessions and encrypts
# saved passwords, and the email encryption key encrypts email, SMS and social account
# passwords and SSO client secrets. Each comes from the environment when it is set
# (SPWIG_SECRET_KEY or DJANGO_SECRET_KEY; EMAIL_ENCRYPTION_KEY). Otherwise the web container
# makes it on first start and keeps it in a file on a volume, where core/settings.py reads
# it. Before 1.9.2, docker-compose.yml put a published secret key here and no email key, so
# the first start of an existing store also moves its data off the published key and
# encrypts secrets that were saved in plain text.
SECRET_KEY_FILE="${SPWIG_SECRET_KEY_FILE:-/opt/shop-platform/secrets/secret_key}"
EMAIL_KEY_FILE="${SPWIG_EMAIL_ENCRYPTION_KEY_FILE:-/opt/shop-platform/secrets/email_encryption_key}"
SECRETS_DIR="$(dirname "$SECRET_KEY_FILE")"
PUBLISHED_ROTATED="$SECRETS_DIR/.published_rotated"
PLAINTEXT_ENCRYPTED="$(dirname "$EMAIL_KEY_FILE")/.plaintext_encrypted"
NEW_SECRET_KEY='import secrets; print(secrets.token_urlsafe(64))'
NEW_EMAIL_KEY='from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'

on_volume() {
    mkdir -p "$1" 2>/dev/null || true
    [ -d "$1" ] && [ "$(df --output=target "$1" | tail -1)" != "/" ]
}

own_key_file() {  # <file>: root writes it, the store (group spwig) reads it
    chown -h root:spwig "$1" 2>/dev/null || true
    chmod 0640 "$1"
}

secure_dir() {  # <dir>: only root writes keys; the store (group spwig) reads them
    chown -h root:spwig "$1" 2>/dev/null || true
    chmod 0750 "$1"
    for kept in "$SECRET_KEY_FILE" "$EMAIL_KEY_FILE"; do
        if [ -f "$kept" ] && [ ! -L "$kept" ]; then own_key_file "$kept"; fi
    done
}

warn_if_other_key() {  # <key from env> <file> <name>
    if [ -s "$2" ] && [ "$1" != "$(cat "$2")" ]; then
        echo "WARNING: $3 is not the key this store made on first start ($2)."
        echo "What the store encrypted with that key can't be read with this one."
    fi
}

wait_for_key() {  # <file>
    echo "Waiting for the web container to make $(basename "$1")..."
    waited=0
    until [ -s "$1" ]; do
        if [ "$waited" -ge 600 ]; then
            echo "ERROR: no key in $1. Is the same volume mounted in the web container?"
            exit 1
        fi
        sleep 2
        waited=$((waited + 2))
    done
}

keep_key() {  # <pending> <key file>: gives the pending key its name, never replacing a key
    if ln "$1" "$2" 2>/dev/null; then
        rm -f "$1"
    elif [ ! -e "$2" ] && [ ! -L "$2" ]; then
        mv "$1" "$2"  # the volume has no hard links; the lock keeps others out meanwhile
    elif cmp -s "$1" "$2"; then
        rm -f "$1"
    else
        echo "ERROR: $2 already holds a different key, and is not replaced. Remove $1 if"
        echo "that key is the right one."
        exit 1
    fi
    sync -f "$2"
}

# make_key <file> <python code that prints a new key> <settings variable naming the file>
#          <manage.py command and arguments to run with the new key before it is kept>
make_key() {
    key_file=$1; new_key=$2; file_variable=$3; shift 3
    key_dir=$(dirname "$key_file")
    pending="$key_file.new"
    secure_dir "$key_dir"
    # Empty files never held a key that was used: a crash while one was being written.
    [ -s "$key_file" ] || rm -f "$key_file"
    [ -s "$pending" ] || rm -f "$pending"

    # The key must be on disk before anything is encrypted with it. An unfinished earlier
    # start leaves its key in $pending: use that one, never a second one.
    if [ ! -e "$pending" ]; then
        echo "Making this store's $(basename "$key_file")..."
        tmp=$(mktemp "$key_dir/.new_key.XXXXXX")
        python -c "$new_key" > "$tmp"
        if [ ! -s "$tmp" ]; then
            rm -f "$tmp"
            echo "ERROR: could not make $(basename "$key_file")."
            exit 1
        fi
        own_key_file "$tmp"
        sync "$tmp"
        ln "$tmp" "$pending" 2>/dev/null || mv "$tmp" "$pending"
        rm -f "$tmp"
        sync -f "$pending"
    fi
    if [ ! -s "$pending" ]; then
        echo "ERROR: $pending is empty; nothing was changed."
        exit 1
    fi

    # Safe to repeat: what is already done is left alone. Does nothing on a new store.
    if ! env "$file_variable=$pending" python manage.py "$@"; then
        echo "ERROR: manage.py $1 failed. Nothing was changed; the next start tries again"
        echo "with the same key."
        exit 1
    fi
    keep_key "$pending" "$key_file"
    echo "✓ Key kept in $key_file"
}

# One web container at a time makes keys and moves data: every check below runs with the
# lock held, so a second start sees what the first one did. Images without the secrets
# volume (installer, hosted) have their keys in the environment and nothing to lock.
KEYS_LOCKED=false
if [ "$IS_CELERY" = false ] && on_volume "$SECRETS_DIR"; then
    secure_dir "$SECRETS_DIR"
    if [ -L "$SECRETS_DIR/.lock" ]; then rm -f "$SECRETS_DIR/.lock"; fi
    exec 9>>"$SECRETS_DIR/.lock"
    if ! flock -w 600 9; then
        echo "ERROR: another start has been making the keys for 10 minutes."
        exit 1
    fi
    KEYS_LOCKED=true
fi

if [ -n "${SPWIG_SECRET_KEY:-}${DJANGO_SECRET_KEY:-}" ]; then
    warn_if_other_key "${SPWIG_SECRET_KEY:-$DJANGO_SECRET_KEY}" "$SECRET_KEY_FILE" SPWIG_SECRET_KEY
    # A store that ran on the published key and was then given a key in .env: move its data
    # to that key once. Only values the published key can read are moved. The mark on the
    # volume records it was done; images without the volume (installer, hosted) skip this.
    if [ "$KEYS_LOCKED" = true ] && [ ! -e "$PUBLISHED_ROTATED" ]; then
        if python manage.py rotate_secret_key --from-published --resign; then
            touch "$PUBLISHED_ROTATED"
        else
            echo "WARNING: could not move data off the published key; it stays as it was."
            echo "The next start tries again, or run: docker compose exec web ./manage.py rotate_secret_key --from-published --resign"
        fi
    fi
elif [ ! -s "$SECRET_KEY_FILE" ]; then
    if ! on_volume "$SECRETS_DIR"; then
        echo "ERROR: there is no secret key, and no volume at $SECRETS_DIR to keep one in."
        echo "Set SPWIG_SECRET_KEY in .env, or mount a volume there."
        exit 1
    elif [ "$IS_CELERY" = true ]; then
        wait_for_key "$SECRET_KEY_FILE"
    else
        make_key "$SECRET_KEY_FILE" "$NEW_SECRET_KEY" SPWIG_SECRET_KEY_FILE \
            rotate_secret_key --from-published --resign
        touch "$PUBLISHED_ROTATED"
    fi
fi

if [ -n "${EMAIL_ENCRYPTION_KEY:-}" ]; then
    warn_if_other_key "$EMAIL_ENCRYPTION_KEY" "$EMAIL_KEY_FILE" EMAIL_ENCRYPTION_KEY
    # Docker didn't pass a key from .env before 1.9.2, so secrets saved then are in plain
    # text. Encrypt them once with this key; the mark on the volume records it was done.
    if [ "$KEYS_LOCKED" = true ] && [ ! -e "$PLAINTEXT_ENCRYPTED" ]; then
        if python manage.py encrypt_plaintext_secrets; then
            touch "$PLAINTEXT_ENCRYPTED"
        else
            echo "WARNING: could not encrypt secrets saved in plain text; the next start tries again."
        fi
    fi
elif [ ! -s "$EMAIL_KEY_FILE" ]; then
    if ! on_volume "$(dirname "$EMAIL_KEY_FILE")"; then
        echo "WARNING: there is no EMAIL_ENCRYPTION_KEY, so email, SMS and social accounts and"
        echo "SSO client secrets can't be saved. Set it in .env."
    elif [ "$IS_CELERY" = true ]; then
        wait_for_key "$EMAIL_KEY_FILE"
    else
        make_key "$EMAIL_KEY_FILE" "$NEW_EMAIL_KEY" SPWIG_EMAIL_ENCRYPTION_KEY_FILE \
            encrypt_plaintext_secrets
    fi
fi

if [ "$KEYS_LOCKED" = true ]; then
    flock -u 9
    exec 9>&-
fi

# Run migrations (web server only - celery should not race with migrations)
if [ "$IS_CELERY" = false ]; then
    echo "Running migrations..."
    python manage.py migrate --noinput

    # Auto-activate from SETUP_TOKEN env var (cloud/automated installs)
    if [ -n "${SETUP_TOKEN:-}" ] && [ ! -f /opt/shop-platform/license/license.json ]; then
        echo "Activating with setup token..."
        ACTIVATION_DOMAIN="${ALLOWED_HOSTS%%,*}"  # First entry from ALLOWED_HOSTS
        ACTIVATION_DOMAIN="${ACTIVATION_DOMAIN:-localhost}"
        python manage.py activate_with_token "$SETUP_TOKEN" --domain "$ACTIVATION_DOMAIN" || {
            echo "WARNING: Auto-activation failed. Visit http://your-domain/activate/ to activate manually."
        }
    fi

    # Setup default data (idempotent - safe to run on every startup)
    # Runs all seed commands in dependency order with version tracking.
    # Individual seeds skip automatically if already at current version.
    echo "Setting up system defaults..."
    python manage.py seed

    # Uploads (/media/): keep the web server's rules for them current, and include
    # them in this store's nginx config if it doesn't yet (core/nginx_media.py).
    python manage.py ensure_media_rules || echo "WARNING: could not check the web server's rules for /media/"

    # Media stored by earlier versions: re-sanitise SVGs in place and move a signing
    # key out of the media folder. Anything that needs review is left for
    # "python manage.py sanitize_stored_media" (a report) and its --apply.
    python manage.py sanitize_stored_media --boot || echo "WARNING: could not check stored media"

    # Rich text stored by earlier versions: report only (nothing is written; text is
    # cleaned whenever it is shown). Runs once per Spwig version. To rewrite it by
    # hand, with the originals saved first: manage.py sanitize_stored_rich_text --apply
    python manage.py sanitize_stored_rich_text --once-per-version || echo "WARNING: could not check stored rich text"

    # Theme links that lead outside their theme, and files a theme may not publish
    # (both left by earlier versions), are removed before static files are
    # collected, which follows links. Run as the app user, which owns those folders:
    # root must not act on a tree the app can rearrange.
    su -s /bin/sh spwig -c "python manage.py check_theme_links" || echo "WARNING: could not check theme links"

    # Collect static files
    if [ -f /app/staticfiles/.prebaked ]; then
        echo "Static files pre-baked at build time"
        # Components (themes, providers, utilities) install static files into
        # the components_data/ volume which is NOT pre-baked. After a container
        # restart or upgrade the writable layer is gone, so we must re-collect
        # component statics into /app/staticfiles/ for WhiteNoise to serve them.
        component_statics=$(find /app/components_data/static /app/components_data/integrations \
            -type f \( -name "*.css" -o -name "*.js" -o -name "*.png" -o -name "*.jpg" \
            -o -name "*.svg" -o -name "*.woff2" -o -name "*.woff" -o -name "*.ico" \) \
            2>/dev/null | head -1)
        if [ -n "$component_statics" ]; then
            echo "Syncing component static files (incremental)..."
            python manage.py collect_component_statics || {
                echo "Incremental sync failed, falling back to full collectstatic..."
                python manage.py collectstatic --noinput
            }
            chown -R spwig:spwig /app/staticfiles 2>/dev/null || true
        fi
        # Self-heal: the fast path must still end with a COMPLETE manifest. If
        # the pre-baked layer shipped an incomplete core manifest (or its hashed
        # files are missing), WhiteNoise 404s every core CSS/JS/favicon and the
        # storefront renders unstyled. Detect that and repair with a full
        # collectstatic (which also re-collects component assets).
        if ! python manage.py verify_static_manifest; then
            echo "Static manifest incomplete — running full collectstatic to repair..."
            python manage.py collectstatic --noinput
            chown -R spwig:spwig /app/staticfiles 2>/dev/null || true
        fi
    else
        echo "Clearing old static files..."
        rm -rf /app/staticfiles/* 2>/dev/null || true
        echo "Collecting static files..."
        python manage.py collectstatic --noinput
        chown -R spwig:spwig /app/staticfiles 2>/dev/null || true
    fi

    # Create superuser if specified (supports both SPWIG_ADMIN_* and legacy DJANGO_SUPERUSER_* env vars)
    ADMIN_USERNAME="${SPWIG_ADMIN_USERNAME:-$DJANGO_SUPERUSER_USERNAME}"
    ADMIN_EMAIL="${SPWIG_ADMIN_EMAIL:-$DJANGO_SUPERUSER_EMAIL}"
    ADMIN_PASSWORD="${SPWIG_ADMIN_PASSWORD:-$DJANGO_SUPERUSER_PASSWORD}"

    if [ "$ADMIN_USERNAME" ] && [ "$ADMIN_EMAIL" ] && [ "$ADMIN_PASSWORD" ]; then
        export DJANGO_SUPERUSER_PASSWORD="$ADMIN_PASSWORD"
        python manage.py createsuperuser \
            --noinput \
            --username "$ADMIN_USERNAME" \
            --email "$ADMIN_EMAIL" \
            2>/dev/null || echo "Superuser already exists"
        unset DJANGO_SUPERUSER_PASSWORD
    fi

    # Wait for Postfix to start (managed by supervisor)
    echo "Waiting for Postfix to start..."
    for i in {1..15}; do
        if supervisorctl status postfix 2>/dev/null | grep -q RUNNING; then
            echo "✓ Postfix is running"
            break
        fi
        if [ $i -eq 15 ]; then
            echo "⚠ Warning: Postfix may not have started"
            echo "Check logs with: supervisorctl tail postfix stderr"
        fi
        sleep 1
    done
else
    # Celery workers just need to wait for the database
    echo "Waiting for migrations to complete..."
    sleep 5
fi

# Execute the main command
exec "$@"
