#!/usr/bin/env bash
#
# Deploy iq-rest from this device: build here, ship compiled output to prod.
#
# The build runs locally (android/arm64); the server (linux/arm64, user
# deployer) keeps its OWN node_modules and .env — those are linux/glibc and are
# never touched by this script. Only build output crosses the wire, so an
# android-locked binary (argon2, sharp) can never reach prod.
#
# On Android run `bash deploy.sh …`: this box has neither /bin/bash nor
# /usr/bin/env, so the shebang below cannot be executed directly.
#
# Usage:
#   ./deploy.sh [service]      service = all | landing | dashboard-api |
#                               public-menu-api | dashboard-web | public-menu
#   SKIP_BUILD=1 ./deploy.sh X # ship the dist/.next that already exists
#   FORCE=1      ./deploy.sh X # allow a dirty worktree
#   MIGRATE=1    ./deploy.sh X # prisma migrate deploy over an SSH tunnel
#
# State: ~/.local/state/iq-rest/applied = "<sha> <md5 of pnpm-lock.yaml>".
# A deploy runs when either changed. A failed build leaves prod untouched:
# files are copied only after the build succeeds, and pm2 restarts only after
# the copy succeeds.
#
# Rollback: node apps keep dist.prev / .next.prev on the server; static apps
# keep the last 5 releases/<sha> and the previous `current` target.

set -euo pipefail

REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
[ -d "$REPO/.git" ] || { echo "deploy: repo not found at $REPO"; exit 1; }

VPS="${VPS:-deployer@46.225.143.221}"
APPS=/home/deploy/apps
NM="$REPO/node_modules"
SERVICE="${1:-all}"
SSH="ssh -o BatchMode=yes"

STATE_DIR="$HOME/.local/state/iq-rest"
STATE="$STATE_DIR/applied"
LOCK="$STATE_DIR/deploy.lock"
mkdir -p "$STATE_DIR"

if ! mkdir "$LOCK" 2>/dev/null; then
    if [ -n "$(find "$LOCK" -maxdepth 0 -mmin +30 2>/dev/null)" ]; then
        rmdir "$LOCK" 2>/dev/null && mkdir "$LOCK" 2>/dev/null \
            || { echo "deploy: another run in progress — exiting"; exit 0; }
    else
        echo "deploy: another run in progress — exiting"; exit 0
    fi
fi
trap 'rmdir "$LOCK" 2>/dev/null' EXIT

cd "$REPO"

# Android has no /usr/bin/env, so every node shebang fails. Run CLIs via node.
node_cli() { node "$NM/$1" "${@:2}"; }

want() { [ "$SERVICE" = all ] || [ "$SERVICE" = "$1" ]; }

head_sha=$(git rev-parse HEAD)
lock_hash=$(md5sum pnpm-lock.yaml | cut -d' ' -f1)

# State is per service: "<service> <sha> <lockhash>". A service is skipped only
# when its own line matches, so shipping one target does not block the next.
SERVICES="landing dashboard-api public-menu-api dashboard-web public-menu"
record() { # record <service> — mark it applied at the current sha
    local s=$1 tmp="$STATE.tmp"
    grep -v "^$s " "$STATE" 2>/dev/null > "$tmp" || true
    printf '%s %s %s\n' "$s" "$head_sha" "$lock_hash" >> "$tmp"
    mv "$tmp" "$STATE"
}

TODO=""
for s in $SERVICES; do
    rec=$({ grep "^$s " "$STATE" 2>/dev/null || true; } | head -1 | cut -d' ' -f2-)
    [ "$rec" = "$head_sha $lock_hash" ] || TODO="$TODO $s"
done
TODO=${TODO# }

if [ "$SERVICE" != all ]; then
    case " $TODO " in
        *" $SERVICE "*) ;;
        *) [ "${FORCE:-}" = 1 ] && TODO="$SERVICE" || { echo "deploy: $SERVICE up to date — nothing to do"; exit 0; } ;;
    esac
else
    [ -n "$TODO" ] || { echo "deploy: all services up to date (${head_sha:0:8})"; exit 0; }
fi
echo "deploy: will deploy:${TODO// /, }"

# tsbuildinfo is tracked in this repo but rewritten by every build — ignore it.
if [ "${FORCE:-}" != 1 ] && ! git diff --quiet -- . ':(exclude)*.tsbuildinfo'; then
    echo "deploy: worktree dirty — skipping (FORCE=1 to deploy anyway)"; exit 0
fi

# --- dependencies: server node_modules must match this lockfile ---
server_hash=$($SSH "$VPS" "cat $APPS/.iq-rest-lockhash 2>/dev/null" || true)
if [ ! -d "$NM" ]; then
    echo "deploy: installing workspace deps (--ignore-scripts: argon2/sharp have no android build)"
    pnpm install --frozen-lockfile --ignore-scripts
elif [ -n "$server_hash" ] && [ "$server_hash" != "$lock_hash" ]; then
    echo "deploy: pnpm-lock.yaml changed since the server was provisioned ($server_hash != $lock_hash)."
    echo "deploy: the server's linux/arm64 node_modules would be stale — deploy deps first"
    echo "deploy: (FORCE=1 to ship code anyway and re-record the hash)."
    [ "${FORCE:-}" = 1 ] || exit 1
fi

if want dashboard-api || want public-menu-api || want landing; then
    echo "deploy: prisma generate"
    (cd packages/db && node_cli prisma/build/index.js generate > /dev/null)
fi

# Android tarballs carry 700/600 modes; nginx runs as www-data, so every
# extracted tree must be world-readable or the site returns 403.
UNTAR="tar xzf - --no-same-owner --no-same-permissions"

ship() { # ship <local-dir> <remote-dir>
    local src=$1 dst=$2
    tar czf - -C "$src" . | $SSH "$VPS" \
        "set -e; [ -d '$dst' ] && { rm -rf '$dst.prev'; cp -a '$dst' '$dst.prev'; };
         mkdir -p '$dst'; $UNTAR -C '$dst'; chmod -R a+rX '$dst';
         echo '$head_sha' > '$dst/DEPLOYED_SHA'"
}

check_url() { # check_url <url> — 30 tries, 1s apart
    local i
    for i in $(seq 1 30); do
        wget -q -O /dev/null "$1" 2>/dev/null && { echo "deploy: $1 up after ${i}s"; return 0; }
        sleep 1
    done
    echo "deploy: $1 NOT responding — check it"; return 1
}

reload() { # reload <pm2-name> <start-cmd>
    $SSH "$VPS" "cd $2 && pm2 reload '$1' --update-env || $3; pm2 save" > /dev/null
}

ship_static() { # ship_static <app-dir> <remote-base> <local-dist>
    local base=$APPS/$2
    tar czf - -C "$3" . | $SSH "$VPS" "set -e;
        mkdir -p '$base/releases/$head_sha'; $UNTAR -C '$base/releases/$head_sha';
        chmod -R a+rX '$base/releases/$head_sha';
        ln -sfn '$base/releases/$head_sha' '$base/current.tmp'; mv -Tf '$base/current.tmp' '$base/current';
        ls -1dt '$base'/releases/*/ | tail -n +6 | xargs -r rm -rf;
        echo '$head_sha' > '$base/DEPLOYED_SHA'"
}

# --- dashboard-web (static, nginx `current` symlink) ---
if want dashboard-web; then
    if [ "${SKIP_BUILD:-}" != 1 ]; then
        echo "deploy: building dashboard-web"
        (cd apps/dashboard-web \
            && node_cli @tanstack/router-cli/bin/tsr.cjs generate \
            && node_cli typescript/lib/tsc.js -b \
            && node_cli vite/bin/vite.js build)
    fi
    [ -d apps/dashboard-web/dist ] || { echo "deploy: no dist to ship"; exit 1; }
    echo "deploy: shipping dashboard-web"
    ship_static dashboard-web iq-rest-dashboard apps/dashboard-web/dist
    record dashboard-web
fi

# --- public-menu (static) ---
if want public-menu; then
    if [ "${SKIP_BUILD:-}" != 1 ]; then
        echo "deploy: building public-menu"
        (cd apps/public-menu \
            && node_cli @tanstack/router-cli/bin/tsr.cjs generate \
            && node_cli typescript/lib/tsc.js -b \
            && node_cli vite/bin/vite.js build)
    fi
    [ -d apps/public-menu/dist ] || { echo "deploy: no dist to ship"; exit 1; }
    echo "deploy: shipping public-menu"
    ship_static public-menu iq-rest-public-menu apps/public-menu/dist
    record public-menu
fi

# --- landing (Next.js, pm2 iq-rest) ---
if want landing; then
    if [ "${SKIP_BUILD:-}" != 1 ]; then
        echo "deploy: building landing (WASM swc — slow on device)"
        (cd apps/landing && node_cli next/dist/bin/next build)
    fi
    [ -d apps/landing/.next ] || { echo "deploy: no .next to ship"; exit 1; }
    echo "deploy: shipping landing (.next without cache)"
    tar czf - --exclude=cache -C apps/landing/.next . | $SSH "$VPS" "set -e;
        cd $APPS/iq-rest;
        [ -d .next ] && { rm -rf .next.prev; cp -a .next .next.prev; };
        mkdir -p .next; $UNTAR -C .next; chmod -R a+rX .next;
        echo '$head_sha' > DEPLOYED_SHA"
    reload iq-rest "$APPS/iq-rest" "pm2 start npm --name iq-rest -- start"
    record landing
fi

# --- dashboard-api (Nest, pm2 dashboard-api, fork: has @Cron jobs) ---
if want dashboard-api; then
    if [ "${SKIP_BUILD:-}" != 1 ]; then
        echo "deploy: building dashboard-api"
        (cd apps/dashboard-api && node_cli @nestjs/cli/bin/nest.js build)
    fi
    [ -d apps/dashboard-api/dist ] || { echo "deploy: no dist to ship"; exit 1; }
    echo "deploy: shipping dashboard-api"
    ship apps/dashboard-api/dist "$APPS/iq-rest-dashboard-api/dist"
    reload dashboard-api "$APPS/iq-rest-dashboard-api" \
        "pm2 start dist/src/main.js --name dashboard-api --time"
    record dashboard-api
fi

# --- public-menu-api (Nest, pm2 public-menu-api, cluster x2) ---
if want public-menu-api; then
    if [ "${SKIP_BUILD:-}" != 1 ]; then
        echo "deploy: building public-menu-api"
        (cd apps/public-menu-api && node_cli @nestjs/cli/bin/nest.js build)
    fi
    [ -d apps/public-menu-api/dist ] || { echo "deploy: no dist to ship"; exit 1; }
    echo "deploy: shipping public-menu-api"
    ship apps/public-menu-api/dist "$APPS/iq-rest-public-menu-api/dist"
    reload public-menu-api "$APPS/iq-rest-public-menu-api" \
        "pm2 start dist/main.js --name public-menu-api --time"
    record public-menu-api
fi

# --- optional migrations: prod Postgres listens on localhost only ---
if [ "${MIGRATE:-}" = 1 ]; then
    echo "deploy: opening SSH tunnel to prod Postgres"
    $SSH -fN -L 5433:localhost:5432 "$VPS"
    trap 'rmdir "$LOCK" 2>/dev/null; pkill -f "5433:localhost:5432" || true' EXIT
    dsn=$(sed -n 's/^DATABASE_URL=//p' apps/dashboard-api/.env | head -1 \
        | sed -E 's#@[^/]+/#@localhost:5433/#')
    DATABASE_URL="$dsn" node_cli prisma/build/index.js migrate deploy \
        --schema packages/db/prisma/schema.prisma
fi

$SSH "$VPS" "echo '$lock_hash' > $APPS/.iq-rest-lockhash"

# --- health ---
want landing && check_url https://iq-rest.com/ || true
want dashboard-web && check_url https://dashboard.iq-rest.com/ || true
want public-menu && check_url https://love-breakfast.com/ || true
want dashboard-api && check_url https://dashboard-api.iq-rest.com/api/health || true

echo "deploy: done (${head_sha:0:8})"