# Phase 12 Deployment Readiness, Backup & Restoration Guide

Prepared for Phase 13 handover without deploying infrastructure, creating paid resources, or modifying persistent production data.

## 1. Deployment Readiness Checklist

| Category | Check / Configuration | Verified State | Requirement for Production Host |
| --- | --- | --- | --- |
| Environment Mode | `APP_ENV=production` | Verified in `test_security_phase12.py` | Disable `/docs`, `/openapi.json`, and static `Bearer` tokens; enforce `Secure` cookies & HSTS |
| HTTPS / Cookies | `X-Forwarded-Proto: https` & `Secure; HttpOnly; SameSite=Lax` | Verified via `auth._is_https()` | Terminate TLS in reverse proxy (Nginx/Caddy/ALB) and forward `X-Forwarded-Proto: https` |
| Secrets & Init | No hardcoded credentials or `.env` in Git | Audited repo + Git tracking | Set unique `POSTGRES_PASSWORD`, `DB_PASSWORD` (>= 16 chars), and bootstrap via `scripts/init_admin.py` (>= 12 chars) |
| CORS Origins | `CORS_ORIGINS` exact URL list (no `*`, paths, creds) | Pydantic `Settings` validator | Restrict exclusively to production HTTPS frontend origin |
| Database Roles | `chinar_owner` (migrations), `chinar_app` (runtime), `chinar_reader` (Power BI BI) | Enforced PG `17.12` + `FORCE RLS` | Keep least-privilege `NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS`; rotate passwords separately from `.env` |
| Health / Readiness | `GET /api/v1/health` (no DB), `GET /api/v1/ready` (`SELECT 1`) | Tested healthy & `503` recovery | Bind load-balancer liveness to `/health` and traffic readiness to `/ready` |
| Security Headers | `nosniff`, `DENY`, `strict-origin-when-cross-origin`, `Permissions-Policy`, HSTS | Verified in FastAPI + `next.config.ts` | Keep reverse-proxy headers consistent without weakening `X-Frame-Options` |
| Migrations | Alembic head `0007_bi_reporting_views` | Fresh up/down/up + model match pass | Run `alembic upgrade head` once explicitly before starting app; runtime never auto-migrates |
| Offline Fonts & Assets | 8 local SIL OFL 1.1 `.woff2` fonts + `chinar-logo.png` | `next build --webpack` exits `0` offline | Serve `/_next/static` and `/chinar-logo.png` from Node/CDN; attribute SIL OFL 1.1 (`LICENSE.txt`) |
| Persistent Storage | `pgdata` volume + `artifacts/` workbooks + `powerbi/` | Reconciled against `B-chinar` rev `1` | Mount persistent SSD volume (`~1–2 GB` initial DB dump = `261 MB` compressed, growing with ledger writes) |
| Resource Baseline | 1 Uvicorn worker + 1 Next.js Node 24 server + PG 17 (`pool=6+4`) | Passes `N=16` concurrency cleanly (`0` 503s) | Provision minimum `2 vCPU / 4 GB RAM` host for combined Postgres + API + Next.js workload |

## 2. Realistic Deployment Constraints & Cost Notes

- **Constrained Cloud Free Tiers**: Hosting PostgreSQL 17 with `1.54M+` movement rows (`~261 MB` logical dump; `~1 GB` on disk with B-tree indexes), Next.js SSR/static runtime, and scikit-learn CPU ML dependencies generally exceeds typical free-tier RAM (`512 MB`) or idle connection budgets. Local offline Docker Compose demonstration (`npm run dev`) remains the primary Phase 13 deliverable and avoids paid infrastructure unless separately authorized.
- **Process Concurrency**: Lockout buckets (`_LOGIN_RATE_LOCKOUT`) and upload preview signatures (`app.state.signing_key`) are in-process in single-worker FastAPI (`workers=1`), while sessions (`auth_session`), rate-limit locks (`admin_user`), idempotency keys (`command`), and dataset revisions live authoritatively in PostgreSQL. Scaling beyond 1 API worker requires shared/sticky routing or Redis-backed rate limiting (not needed for local single-laptop demo).
- **Backup Schedule & Off-Box Storage**: Because `B-chinar` accepts live administrator transactions and increments revisions dynamically, schedule logical `pg_dump -Fc` snapshots prior to maintenance windows and after major batch imports. Never commit database dumps or `.env` files to Git.

## 3. Verified Backup & Restoration Procedure

Rehearsed end-to-end against Docker PostgreSQL `17.12` (`chinar_dev` -> `chinar_restore_*` isolated database) on `25 December 2026`:

1. **Take a compressed custom-format logical backup (`27.04s`, `273,103,662 B`)**:

```powershell
$env:PGPASSWORD = '<postgres-superuser-password>'
docker exec -e PGPASSWORD=$env:PGPASSWORD chinar-intelligence-postgres-1 `
  pg_dump -U postgres -d chinar_dev -Fc -f /tmp/chinar_backup.dump
docker cp chinar-intelligence-postgres-1:/tmp/chinar_backup.dump .\tmp\chinar_backup.dump
```

2. **Prepare an isolated target database (never overwrite a live DB without verifying the backup first)**:

```powershell
docker exec -e PGPASSWORD=$env:PGPASSWORD chinar-intelligence-postgres-1 `
  psql -U postgres -d postgres `
  -c "CREATE DATABASE chinar_restore_verify TEMPLATE template0;" `
  -c "REVOKE ALL ON DATABASE chinar_restore_verify FROM PUBLIC;" `
  -c "GRANT CONNECT ON DATABASE chinar_restore_verify TO chinar_app, chinar_reader;"
```

3. **Restore schema, forced RLS policies, roles/grants, BI views, business data, and ML runs (`114.00s`, exit `0`, zero errors)**:

```powershell
docker exec -e PGPASSWORD=$env:PGPASSWORD chinar-intelligence-postgres-1 `
  pg_restore -U postgres -d chinar_restore_verify --exit-on-error /tmp/chinar_backup.dump
```

> [!IMPORTANT]
> If restoring onto a brand-new server where `chinar_owner`, `chinar_app`, and `chinar_reader` roles do not yet exist, run [scripts/init-role.sql](../scripts/init-role.sql) / role creation on the target Postgres cluster *before* `pg_restore` so all `GRANT` and `FORCE ROW LEVEL SECURITY` statements apply cleanly.

4. **Verify Restored State & Financial Reconciliation (`chinar_app` + `postgres` read-only checks)**:

```sql
-- Run against chinar_restore_verify:
SELECT set_config('chinar.dataset_id', 'B-chinar-513d6eeeaacf52', true);
SELECT revision FROM dataset;                                        -- Expected: 1 (or latest rev)
SELECT count(*) FROM forecast_run;                                   -- Expected: 68 (B-chinar) / 224 total
SELECT count(*) FROM segment_run;                                    -- Expected: 1 (B-chinar) / 2 total
SELECT completed_orders, net_revenue_inr, operating_profit_inr
FROM v_bi_reconciliation_summary;                                    -- Expected: 19963 | 39338677.750000 | 7167474.638630
```

Observed rehearsal result: `6` dataset releases, `224` forecast runs, `3,583` segment assignments (`2,356` `B-full` + `1,227` `B-chinar`), `19,963` completed orders, `₹39,338,677.75` net revenue, and `₹7,167,474.64` operating profit reconciled cleanly with `0` errors before dropping the temporary restore database.
