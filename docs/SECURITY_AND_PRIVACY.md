# Security and privacy plan

These are proposed controls and verification obligations from the first relevant phase. No security audit has been performed. Threats include accidental source mixing, unauthorized operational edits, hostile spreadsheets, sensitive payment records and misleading exports.

| Boundary | Control | Evidence to require |
|---|---|---|
| Local demo | Bind services to loopback by default, separate operator from reviewer and use restricted application credentials. No public database exposure. | Reviewer can read permitted aggregates only. Unauthenticated and unauthorized mutations fail. |
| Browser and API | Prefer same-origin access, authenticated sessions with HttpOnly, SameSite and Secure over TLS, CSRF protection for state changes and explicit origin allowlist. Validate typed input, bound queries and allowlisted sort keys. | Test forged requests, mismatched sessions, expired grants, forbidden origins and parameter validation. |
| PostgreSQL | Separate migration, application and read-only roles. Enforce scoped keys, row policies, transaction-local ID and invoker-rights views. Restrict catalogue and artifact access independently. | Test missing context and pooled connection reuse, cross-scope foreign keys, downloads and run lookup. See [PostgreSQL row security](https://www.postgresql.org/docs/17/ddl-rowsecurity.html). |
| Files | Allow only CSV and XLSX with verified structure. Reject macros, links, executable content, spreadsheet formulas, nested archives and unsafe paths. Use generated storage names outside the web root, hardened XML handling, bounded parsing, time and expanded-size limits. | Exercise malformed, oversized and compressed inputs without promoting a row. Size limits must accommodate verified A1 files through the local path. See [OWASP upload guidance](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html). |
| Exports | Authorize the exact scope again. For free text with formula prefixes, control characters or delimiter tricks, neutralize as text and verify with target readers. Use typed numeric cells where possible. Omit unsafe fields when safe round trips cannot be assured. | Test spreadsheet open and re-open, delimiters and newlines. Quoting alone is inadequate. See [OWASP CSV injection](https://owasp.org/www-community/attacks/CSV_Injection). |
| Privacy | Use pseudonyms only. Exclude names, phone numbers, card data, tender identifiers and unnecessary demographic fields. No customer reidentification. Mask samples, errors, logs and screenshots. | Inspect exported files, browser responses, logs and error messages for forbidden fields. Suppress identifiable groups in shared reports. |
| Secrets and artifacts | Environment-based configuration, ignored local secrets, least privilege, secret scanning, no public client secrets. Load only trusted, checksummed local models. | Check tracked files, bundles, configuration failures, checksum mismatch and sanitized exceptions. |
| Recovery | Protect backups, separate credentials and test logical restore into an isolated database. Ensure retained manifests match restored revisions. | Compare record and reconciliation counts, permissions and current model status after restore. |

## Proposed retention and response

Keep preview payloads only until confirmation or a proposed 24-hour expiry. Purge abandoned staging files. Retain licensed, minimized source evidence, configuration and checksums locally through independent review, then review retention with the owner. Avoid sensitive inputs in the first place. Record actor, scope, time, action, revision and outcome without payloads. Do not log credentials. If scope leakage or an incorrect report is found, suspend affected access, invalidate exports and runs, identify impacted revisions, correct and rerun isolation and reconciliation checks before resuming.

Remote demonstration requires explicit authorization, TLS, restricted authentication, rate and resource limits, provider terms review and a tested rollback. Keep a local-only fallback. No private Chinar records are authorized.

## Implemented storage boundaries and verification

The migration forces PostgreSQL row security for every mapped table, with matching read and write predicates. Missing or cleared transaction scope cannot match a release. Composite keys independently restrict references even during foreign-key checks. The application role can set its own context. This protects against accidental mixing and cannot authenticate a principal. Authenticate and check dataset grants before creating a scoped session in future services. Do not expose arbitrary SQL or direct database logins to reviewers.

An offline limited owner manages DDL, dataset registration and grants. The runtime receives SELECT, inserts on all except dataset and dataset_access, and column updates only for revision and import state. No deletes, ownership, broad updates or schema creation. The separate reader can select non-private tables only. It cannot read the customer, access, file, row, issue, command, audit or batch tables. Keep this role unassigned until the approved reporting interface restricts output. It is not an aggregate-only end user.

Compose remains on loopback. The [isolated fixture](../backend/tests/disposable.py) requires the existing bootstrap secret for local provisioning only, creates random limited logins using SCRAM verifiers and drops only its own objects on exit. Alembic uses a separate owner login. Keep its secret out of API startup, command arguments, Git and CI logs. Use bound values, restrict identifier construction and do not log query parameters or raw database errors. The [Windows host checks](PHASE_03_REPORT.md#successful-windows-host-verification) verified limited runtime and reader privileges, cross-release reference rejection, transaction rollback and scope clearing on reuse in a disposable database. End-user authorization and other access paths remain future work.

## ETL controls

Offline registration binds an operator to a fixed release. Ordinary ingestion checks limited login flags, database, registry identity, operator grant and active forced row policies. TEMP is needed only for transaction-local tables. The new observation tables are private to the importer and owner. Registration does not grant administrative rights. A database login is trusted local infrastructure, never an end-user credential.

Staff fields are removed before row fingerprinting or staging. No payment file is acquired. Keep the trusted manifests, original files, private temporary directory and database under local access controls. Files are hashed before mapping and rechecked afterward. Use a directory with no concurrent or untrusted writers. No original values are needed for logged diagnostics. Aggregate reports may still contain role names and query literals. Keep local JSON out of Git. Share only the reviewed aggregates in the report. The [reader limits and recovery guide](ETL.md) covers workbook restrictions and cleanup after interruption.

## Local operator access

Run one loopback worker from the repository root with access logging disabled. Business routes default to denied. Configure OPERATOR_SHA256 with the lowercase SHA-256 hex digest of a random token and OPERATOR_RELEASES with a JSON array of allowed codes. Example for one private development session in PowerShell follows.

~~~powershell
$token = & .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
if ($LASTEXITCODE -ne 0) { throw 'Token generation failed' }
$env:OPERATOR_SHA256 = $token | .\.venv\Scripts\python.exe -c "import hashlib,sys; print(hashlib.sha256(sys.stdin.buffer.read().strip()).hexdigest())"
if ($LASTEXITCODE -ne 0) { throw 'Token digest failed' }
$env:OPERATOR_RELEASES = '["B-small"]'
$headers = @{Authorization = "Bearer $token"}
~~~

Keep the token private. Set the variables before starting the server. Pass the header only to the local server. Close the session and restart with a fresh token to rotate. No cookies, anonymous business reads or reviewer detail access. Credentials do not override PostgreSQL permissions. The development mechanism is disabled in production. A future shared service needs separate identities, TLS and audited session controls.

Structured events contain request ID, route pattern, method, status, duration and, where available, validated release, outcome, batch and failure code. Never enable raw payload, URL or authorization logging. Tokens, file contents and source business keys stay out of diagnostics.

## Analytical access

Overview, insights, sales, profitability and redacted orders follow the existing operator boundary. Request values are bound and SQL dimensions come from closed enums. Reads never switch principals or clear row policies. No customer identifier appears in ticket detail. The verification server binds an ephemeral loopback port with a temporary operator credential and prints aggregate timing and plan fields only. The bootstrap login handles inspection and initial role provisioning only. Keep the owner password private. No secret belongs in a transcript.

## Simulation operator

The four reference codes alone grant no operational write access. After [explicit initialization](TESTING.md#operational-verification), include B-work in OPERATOR_RELEASES only for the authorized local operator. For a workspace-only session use `$env:OPERATOR_RELEASES = '["B-work"]'` before starting the API and keep the existing private token procedure. Verification uses a temporary server credential. Anonymous business access is disabled. The database runtime principal identifies the single operator. This does not provide individual identities for a shared deployment.

The [migration](DATABASE_SCHEMA.md#revision-0003_operations) adds restrictive policies alongside forced RLS. Reject other releases, unknown fields and duplicate key headers. Bind all values. Hash request keys and payloads. The successful command audit stores operation, request identifier, affected IDs, revision, timestamp and database role. Failed requests retain sanitized HTTP diagnostics only. Never enter real guest or supplier data. Review credentials, source inputs and test artifacts before any future publication.

## Forecast access

Forecast reads inherit the local bearer, release allowlist, scoped keys and forced RLS. The trusted local CLI uses the configured database operator, a committed release and fixed scope fields. No HTTP fitting, arbitrary SQL, upload, model path or deserialization is accepted. The runtime cannot update or delete registry history. An advisory lock, revision check and unique successful fingerprint guard persistence. A fit exception stores a bounded reason without payloads. Database errors abort the transaction.

Keep private run evidence, per-date prediction arrays and aggregate history inside the scoped database. Publish only reviewed aggregate summaries. No pickle or joblib loader. Refit from pinned code, inputs and dependency versions and compare predictions before publishing a run. Fingerprints identify the environment without guaranteeing cross-platform equality. Never paste owner credentials, bearer values or raw tracebacks containing connection details into a report.

## Customer intelligence

Only the authenticated local operator can inspect simulated RFM pages and small cohorts. Aggregate segment evidence excludes individual assignments. No contact details or executable artifacts. Do not share private pages or identifiable small cells. Any later shared reporting requires suppression. [Customer controls](CUSTOMER_INTELLIGENCE.md#api-and-storage).

## Administrator authentication, cookie sessions & RBAC (Phase 10)

Manual client-side 64-character token entry is removed from the frontend. Browser authentication now uses server-side sessions persisted in PostgreSQL (`admin_user`, `auth_session` under forced RLS in `0006_workspace_auth`):

- **Password hashing**: Salted `hashlib.scrypt` (`N=16384`, `r=8`, `p=1`), verified in constant time via `hmac.compare_digest`. Plaintext passwords are never stored in source control, logs, or PostgreSQL. Minimum length 12 characters enforced by `scripts/init_admin.py`.
- **Sessions & CSRF**: `POST /api/v1/auth/login` sets an `HttpOnly`, `SameSite=Lax`, `Path=/api/v1` session cookie (`chinar_session`) and returns an in-memory per-session 64-hex `csrf_token`. Every state-changing cookie-authenticated request (`POST`/`PATCH`/`DELETE`) requires a matching `X-CSRF-Token` header; zero auth credentials are stored in `localStorage`. `POST /api/v1/auth/logout` revokes the DB session row and clears the cookie.
- **Brute-force protection**: In-memory sliding-window IP throttling combined with transactional per-account `failed_attempts` increment and timed lockout (`locked_until`) committed outside rolled-back login failures.
- **RBAC permissions**: Roles (`administrator`, `manager`, `analyst`, `reviewer`) restrict write, import, and export routes server-side (`has_permission()`), while programmatic test/CLI integration keeps the existing bearer token path cleanly isolated from the web login UI.
- **Excel safety**: Both `.xlsx` upload parsing (value-only XML scan blocking formulas, external refs, macros, DTDs) and live `.xlsx` snapshot export (`safe_excel_text` OWASP neutralization of leading `=`, `+`, `-`, `@`, tab/CR) prevent spreadsheet formula injection.

## Power BI reader isolation & analytical export controls (Phase 11)

- **Restricted `chinar_reader` boundary**: PostgreSQL migration `0007_bi_reporting_views` creates 19 reporting views with `WITH (security_invoker = true)`, ensuring Row-Level Security (`chinar.dataset_id`) always binds caller sessions. `chinar_reader` receives `SELECT` exclusively on 17 non-private BI views and non-PII ML tables (`model_run`, `forecast_run`, aggregate `segment_run`), while `v_bi_dim_customer`, `v_bi_fact_customer_rfm`, `customer`, and `segment_assignment` stay blocked from `chinar_reader`.
- **Allowlisted & formula-safe exports**: `GET /exports/{export_table}` permits only 11 closed analytical view names (rejecting private customer/RFM paths with HTTP `422`), requires explicit `export` RBAC authorization, streams full filtered unpaginated rows in `REPEATABLE READ`, and neutralizes OWASP CSV formula prefixes (`=`, `+`, `-`, `@`, `\t`, `\r`) via `safe_excel_text`. PDF reports (`/reports/business`) exclude customer PII and include dataset revision, currency, generation timestamp, and simulated-data disclosure.

## Phase 12 Security Review Report

Security audit and automated adversarial verification (`backend/tests/test_security_phase12.py`) conducted across authentication, RBAC, PostgreSQL isolation, OWASP top risks, and dependency advisories:

### Resolved High/Medium Findings & Hardening Applied

1. **Expense Workbook Upload Size Middleware Alignment (Medium)**: `request_context` in [backend/app/main.py](../backend/app/main.py) previously capped all non-`/imports/preview` POST routes at `32,768` bytes while `/imports/expenses` documented a `1,000,000` byte upload limit for `.csv`/`.xlsx` files. Updated middleware bound cleanly (`4,096` for `/commit`, `1,000,000` for `/imports/expenses`, `32,768` for other JSON endpoints) and verified with a `> 32 KB` `.xlsx` upload preview + `> 1 MB` `413` rejection.
2. **Import Endpoint RBAC Defense-in-Depth (Low/Medium)**: Added explicit server-side `has_permission(role, "import")` enforcement on `/imports/preview` and `/imports/commit` in [backend/app/imports.py](../backend/app/imports.py) (`manager`, `analyst`, `reviewer` rejected `403`).
3. **Production HTTPS Cookie & Proxy Detection + Session Rotation (Medium)**: Updated [backend/app/auth.py](../backend/app/auth.py) so `APP_ENV=production` and `X-Forwarded-Proto: https` enforce `Secure` on both `Set-Cookie` and cookie deletion, `POST /login` revokes any prior active session cookie token to rotate session IDs, and missing/inactive accounts execute constant-work `scrypt` dummy verification to avoid identifier timing enumeration.
4. **ZIP Member Bounds & Path-Traversal Defense (Low/Medium)**: `_parse_expense_xlsx` in [backend/app/workspace.py](../backend/app/workspace.py) now validates archive member count (`1..100`) and rejects `..`, absolute leading `/`/`\`, or drive-prefixed member paths alongside DTD blocking and formula-node rejection (`422` verified via adversarial `../evil.xml` ZIP test).
5. **Security Headers (Low/Medium)**: FastAPI ([backend/app/main.py](../backend/app/main.py)) and Next.js ([frontend/next.config.ts](../frontend/next.config.ts)) emit `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Permissions-Policy: camera=(), microphone=(), geolocation=()`, plus `Strict-Transport-Security: max-age=31536000; includeSubDomains` when `APP_ENV=production`.

### Negative Verification Coverage (`test_security_phase12.py` & Existing Suites)

- Confirmed `APP_ENV=production` disables `/docs` and `/openapi.json` (`404`), refuses static `Bearer` tokens (`401`), and sets HSTS + `HttpOnly; Secure; SameSite=Lax`.
- Confirmed session rotation invalidates prior tokens in `auth_session`, expired tokens return `401`, missing CSRF returns `403`, cross-dataset IDOR returns `404`, immutable `B-small`/`A1`/`A2` writes fail both API (`403`) and PostgreSQL RLS/trigger (`23514`/`42501`), `chinar_reader` is blocked from `admin_user`, `auth_session`, `customer`, `segment_assignment`, `v_bi_dim_customer`, and `v_bi_fact_customer_rfm`, SQL injection search inputs are safely parameterized/autoescaped, malformed JSON returns `400`, oversized requests return `413`, and failing multi-line orders roll back atomically without advancing `revision`.

### Documented Dependency Exceptions & Residual Risks

- **`npm audit --omit=dev` on `next@16.3.4`**: Reports upstream Next.js advisories (`imageOptimization`, `use cache`, `next/og`, Edge runtime, Server Actions) and dev-only transitive advisories (`vitest`/`@vitest/mocker`/`jsdom`/`eslint`). This application disables remote `images` optimization, uses no `use cache`, Server Actions, Edge runtime routes, or `next/og` endpoints (static App Router client UI communicating over API routes). Blindly major-upgrading Next.js without upstream ecosystem validation is avoided per Phase 12 policy and logged as a controlled risk for post-submission maintenance.
- **Process-local rate limiting**: `_LOGIN_RATE_LOCKOUT` in `auth.py` tracks IP attempt windows per FastAPI process; adequate for single-worker deployment and documented in [Deployment Readiness](DEPLOYMENT_READINESS.md).
