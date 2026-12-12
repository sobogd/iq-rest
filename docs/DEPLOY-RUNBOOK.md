# Deploy runbook — deploys run from the dev device

There is no CI deploy. `deploy.sh` in the repo root builds **on the dev device**
(android/arm64) and ships only compiled output to prod. The GitHub Actions workflow
was deleted (commit `b5e5e5bd`); `ci.yml` (typecheck on push) stays.

```
landing          /home/deploy/apps/iq-rest                 pm2 iq-rest        Next :8123   nginx iq-rest.com
dashboard-api    /home/deploy/apps/iq-rest-dashboard-api   pm2 dashboard-api  Nest :8130
public-menu-api  /home/deploy/apps/iq-rest-public-menu-api pm2 public-menu-api Nest :8131  cluster x2
dashboard-web    /home/deploy/apps/iq-rest-dashboard       nginx static (current -> releases/<sha>)
public-menu      /home/deploy/apps/iq-rest-public-menu     nginx static (current -> releases/<sha>)
```

Server: `deployer@46.225.143.221`, linux/**arm64**, nginx + pm2. The device is also
arm64, but with bionic libc — so **`node_modules` and `.env` are never shipped**:
the server keeps its own linux/glibc tree (argon2, sharp, prisma engines) and its own
per-app `.env`. Only `dist/` and `.next/` cross the wire.

## Usage

```bash
bash deploy.sh                              # every service that lags behind HEAD
bash deploy.sh landing                      # one service
SKIP_BUILD=1 bash deploy.sh dashboard-api   # ship the dist/ that is already built
MIGRATE=1    bash deploy.sh landing         # + prisma migrate deploy through an SSH tunnel
FORCE=1      bash deploy.sh X               # dirty worktree / changed lockfile
```

Run it as `bash deploy.sh`, not `./deploy.sh`: this box has neither `/bin/bash` nor
`/usr/bin/env`, so the shebang cannot execute, and every node CLI inside the script is
invoked as `node node_modules/<pkg>/...` for the same reason.

## Prereqs on the device (one-time)

```bash
pnpm install --frozen-lockfile --ignore-scripts
```

`--ignore-scripts` is required: `argon2` and `sharp` are in `onlyBuiltDependencies`
and have no android build, and there is no compiler here. Prisma `generate` still
works (it fetches engines on demand and warns `unknown OS "android"` — harmless).

Build-time env files live on the device permanently (gitignored, mode `600`):

| File | Used for |
| --- | --- |
| `apps/landing/.env` | `NEXT_PUBLIC_*` at build time |
| `apps/dashboard-web/.env` | `VITE_API_URL`, `VITE_APP_URL`, maps key, … |
| `apps/public-menu/.env` | `VITE_GOOGLE_MAPS_KEY` |
| `apps/dashboard-api/.env`, `apps/public-menu-api/.env` | prod runtime secrets, kept for reference; Nest build does not read them |

All five were copied from the server's `/home/deploy/apps/*/.env` once; the `VITE_*`
ones were extracted from the deployed bundles.

## Guards

- **Per-service state** in `~/.local/state/iq-rest/applied` (`<service> <sha> <lockhash>`),
  so deploying one target does not block the others; a lock dir prevents overlap.
- **Dirty worktree** blocks a deploy. `*.tsbuildinfo` is excluded — it is tracked in
  this repo but rewritten by every build.
- **Dependency drift**: `$APPS/.iq-rest-lockhash` on the server is compared with the
  local `pnpm-lock.yaml` hash. If deps changed, the script refuses, because the
  server's `node_modules` would be stale. Either install deps on the server first, or
  pass `FORCE=1` and accept the drift.
- **A failed build never touches prod**: files are copied only after the build
  succeeds, pm2 restarts only after the copy succeeds.

## What is shipped, and how it is applied

| Target | Artifact | Apply | Rollback |
| --- | --- | --- | --- |
| dashboard-web | `apps/dashboard-web/dist` | `releases/<sha>` + atomic `mv -Tf current`, last 5 kept | repoint `current` to the previous release |
| public-menu | `apps/public-menu/dist` | same | same |
| landing | `.next` without `cache/` (~210 MB of 735 MB) | overwrite, old tree kept as `.next.prev`, then `pm2 reload iq-rest` | `cp -a .next.prev .next && pm2 reload iq-rest` |
| dashboard-api | `apps/dashboard-api/dist` | overwrite, old kept as `dist.prev`, `pm2 reload dashboard-api` | `cp -a dist.prev dist && pm2 reload dashboard-api` |
| public-menu-api | `apps/public-menu-api/dist` | same, `pm2 reload public-menu-api` (cluster x2) | same |

Every target also gets a `DEPLOYED_SHA` file with the deployed commit.

## Migrations

Prod Postgres listens on localhost only, so `MIGRATE=1` opens
`ssh -L 5433:localhost:5432` and runs `prisma migrate deploy` from the device through
the tunnel. Keep schema changes expand/contract: during a rolling reload old and new
workers run against the same DB.

## Health

`deploy.sh` polls the public URLs after each target (`iq-rest.com`,
`dashboard.iq-rest.com`, `love-breakfast.com`, `dashboard-api.iq-rest.com/api/health`).
Manually: those endpoints, `pm2 ls`, and for static targets that `current` points at
the intended release.

## Gotchas

- **File modes**: tar from android carries `700/600`, and nginx runs as `www-data` —
  without `--no-same-permissions` + `chmod -R a+rX` the static sites return 403.
- **landing runtime is `next@15.5.12`** while the lockfile pins `15.5.19`. Builds and
  boots fine today; if a build ever needs a 15.5.19-only API, sync `next` and
  `@next/swc-linux-arm64-gnu` on the server first.
- `next build` on the device falls back to WASM swc and takes ~2 min — expected.
- The `caniuse-lite is 6 months old` vite warning is noise; `npm run env:check`
  refreshes it.
- The five legacy repos are untouched and keep their own history (SEO redirects).

## History

The monorepo cutover from the five legacy repos is complete: the nginx `current`
symlinks and the pm2 cluster layout are already in place, and the last GitHub Actions
deploy ran 2026-11-11. Since `b5e5e5bd` all deploys go through `deploy.sh`.