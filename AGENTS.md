# AGENTS.md — iq-rest monorepo

Five services in `apps/`, three shared libs in `packages/` (`db` = Prisma schema and
generated client, `entitlements`, `pricing`). pnpm workspaces + turbo, `node-linker=hoisted`.

## Commands

```bash
pnpm typecheck          # turbo run typecheck — the only check CI runs
pnpm lint
pnpm build              # turbo run build (all five apps)
```

Local dev is `./scripts/dev.sh` (root README). Prod deploys are described below and in
[`docs/DEPLOY-RUNBOOK.md`](docs/DEPLOY-RUNBOOK.md).

## Environment files — do not clobber

`apps/*/.env` on this machine are **prod-derived and kept permanently** (git-ignored,
mode `600`): the three server `.env` files copied from prod, plus the `VITE_*` build
vars extracted from the deployed bundles (`dashboard-web`, `public-menu`). They are what
makes a local build produce prod-correct output.

`./scripts/dev.sh` runs `scripts/gen-env.mjs`, which **rewrites all five `apps/*/.env`
from the root `.env`** — i.e. it would overwrite them with local dev values. Before
running local dev, copy them aside (`cp -a apps /tmp/apps-env-backup`) and restore
afterwards, or set the root `.env` to the prod values you need.

## Deploying

No CI deploy — the GitHub Actions workflow was removed. Deploys are built here and
shipped by `deploy.sh`:

```bash
bash deploy.sh                 # every service that lags behind HEAD
bash deploy.sh landing         # one service
SKIP_BUILD=1 bash deploy.sh dashboard-api
MIGRATE=1    bash deploy.sh landing    # prisma migrate deploy via SSH tunnel
```

Rules that matter when changing deploy behaviour:

- **Never ship `node_modules` or `.env` to prod.** The server keeps its own linux/arm64
  tree and its own secrets; only `dist/` and `.next/` are transferred.
- On this device `pnpm run <script>` cannot execute node shebangs (no `/usr/bin/env`),
  so `deploy.sh` calls CLIs as `node node_modules/<pkg>/...` — follow that pattern.
- A failing build must never reach prod: copy only after a successful build, restart
  pm2 only after a successful copy.
- Tar from android carries `700/600` modes — anything nginx serves must be unpacked
  with `--no-same-permissions` and `chmod -R a+rX`, or the site returns 403.

Rollback: static apps repoint `current` to the previous `releases/<sha>`; Node apps
`cp -a dist.prev dist` (or `.next.prev`) and `pm2 reload <name>`.

## Docs map

`docs/DEPLOY-RUNBOOK.md` — deployment. `apps/landing/docs/` — landing reference
(i18n, SEO, infra). `apps/dashboard-api/README.md`, `apps/dashboard-web/README.md`.