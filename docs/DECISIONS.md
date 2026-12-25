# Decision register and dependency baseline

Reviewed 18 December 2026. Requirements are fixed by the brief. Choices below are the recommended implementation baseline for future authorized phases. They are neither an installation record nor a tested compatibility matrix.

## Decisions

### 20 December 2026 · Local dashboard client

Retain the pinned Next, React and Tailwind dependencies. The registry was unreachable in this environment. Use the shared SVG and CSS charts in [the workspace](DASHBOARD.md) in place of the planned Recharts addition for these bounded line and ranking views. This keeps one plotting implementation with gap handling, zero baselines, a native keyboard range and table views. Review scaling and labels on live results before accepting. Geist uses the installed Next distribution and a pinned internal font asset path, which needs checking on Next upgrades. Use system Georgia for offline editorial text. No additional font acquisition, tracker, motion package or theme switch.

Keep the local development operator protocol. A short-lived scoped in-memory cache shares active requests. Since one bearer can authorize multiple releases, navigation requires an explicit catalogue choice. Credentials are cleared from the input on submission and never written to browser storage.


| ID | Selected approach | Reason and reconsideration trigger |
|---|---|---|
| D01 | Modular FastAPI service, synchronous SQLAlchemy and local batch commands | Reuse domain rules and transactions. Consider workers only if measured jobs block interactive use. |
| D02 | One PostgreSQL instance, explicit release scope, composite keys and row policies | Makes cross-source mistakes testable. Separate databases if permissions later demand physical isolation. |
| D03 | All-or-nothing imports and append-only financial/stock corrections | Easier audit and replay. Require explicit design review for partial acceptance. |
| D04 | Service-date sales cohorts and later refunds restating those cohorts | AOV and customer behaviour stay aligned. Cash flow and statutory accounting are out of scope. |
| D05 | Per-lot actual food cost, earliest expiry first, separate waste expense | A unit can be served or discarded once. Recipe-only estimates must carry a separate label. |
| D06 | Capability gates and no implicit conversion | An incomplete source cannot silently acquire customer IDs, currency, costs or zero losses. |
| D07 | Seasonal baseline first and reproducible validation | Do not add a forecasting framework unless a measured gain and packaging cost justify it. |
| D08 | Local-first demonstration, optional remote read-only review | Reliable offline operation matters more than a public URL. |
| D09 | Power BI Desktop import from scoped reporting snapshots | Reproducible parity without depending on hosted refresh or sharing. |

## Recommended version lines

Choose supported patched releases within these targets when available. Check upstream security notices and revise the target with evidence if a line is unsuitable. Links establish release families and documentation. No joint dependency resolution, build, browser check, database connection or package installation occurred in Phase 00.

| Layer | Targets and references | Rationale and compatibility check |
|---|---|---|
| Web runtime | [Node 24 LTS](https://nodejs.org/en/about/previous-releases), [Next.js 16](https://nextjs.org/blog/next-16), [React and React DOM 19.2](https://react.dev/versions), [TypeScript 5.9](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-9.html) | Typed App Router. Node target exceeds the [20.9 minimum](https://nextjs.org/docs/app/getting-started/installation). Match React pair and types, check peer ranges, build and hydration. Preserve the project's AGENTS.md during initialization. |
| UI | [Tailwind CSS 4](https://tailwindcss.com/docs/upgrade-guide), [Recharts 3](https://github.com/recharts/recharts/releases) | Responsive chart client components, accessible tabular fallback. Verify PostCSS, React peers, resizing and modern browser support. |
| API | [Python 3.12](https://devguide.python.org/versions/), [FastAPI 0.168](https://fastapi.tiangolo.com/release-notes/), [Pydantic 2](https://docs.pydantic.dev/latest/) | Typed validation and generated OpenAPI. Python 3.12 is in security maintenance. Verify patched interpreter availability, server dependencies, multipart support and decimal serialization. |
| Storage | [PostgreSQL 17](https://www.postgresql.org/support/versioning/), [SQLAlchemy 2.0](https://docs.sqlalchemy.org/en/20/), [Alembic 1.x](https://pypi.org/project/alembic/), [psycopg 3](https://pypi.org/project/psycopg/) | Relational constraints and transactional writes. Check driver wheels, dialect, policy behaviour and migrations against actual PostgreSQL. Reassess 2.0 maintenance before locking. |
| Analysis | [pandas 2.3](https://pypi.org/project/pandas/2.3.3/), [NumPy 2.x](https://pypi.org/project/numpy/), [SciPy 1.x](https://pypi.org/project/scipy/), [openpyxl 3.1](https://pypi.org/project/openpyxl/) | Tabular processing, scientific functions and XLSX reading. Check common NumPy bounds and binary wheels on Windows and target Linux. Keep money in decimal arithmetic. Harden XML parsing. |
| Models | [scikit-learn 1.x](https://pypi.org/project/scikit-learn/), [Statsmodels 0.15](https://www.statsmodels.org/stable/install.html) | Clustering, preprocessing, tree regression and exponential smoothing. Test fits against resolved pandas, SciPy and NumPy together. |
| Verification | [pytest 8.x](https://pypi.org/project/pytest/8.4.2/), [Vitest 4](https://vitest.dev/blog/vitest-4), [Playwright 1.x](https://playwright.dev/docs/release-notes) | Python checks, browser component tests and end-to-end flows. Resolve Vite peers separately from Next builds. Pin browser binaries to test package. |
| Local workflow | Git 2.x, [Docker Desktop 4.x](https://docs.docker.com/desktop/release-notes/), [Compose CLI v2 or v5](https://docs.docker.com/compose/intro/history/) | Prefer the supported bundled Compose plugin and current specification. Verify virtualization, persistent storage and available RAM. Use native PostgreSQL if containers are unavailable. |
| BI | [Power BI Desktop November 2026 baseline](https://learn.microsoft.com/en-us/power-bi/fundamentals/desktop-latest-update), [PostgreSQL connector](https://learn.microsoft.com/en-us/power-query/connectors/postgresql) | Record the actual Windows build and connectivity mode. Prefer file snapshot Import for review, verify refresh from a second clean location. |

Phase 01 should record runtime versions, select one package manager per ecosystem, resolve exact transitive versions with lockfiles, check peers and wheels, audit dependencies and prove a clean reinstall in an isolated environment. Keep environment-specific URLs, secrets, storage paths, origins, size limits and seeds outside source. Document safe defaults and fail on missing required settings. Pin container image digests when selected.

## Phase 01 environment findings

The following observations supersede recommendations for this checkpoint only. They do not establish cross-platform compatibility.

| Area | Evidence and decision |
|---|---|
| Host | Windows PowerShell 5.1.26100.10248, Git 2.55.0.windows.3, Python 3.12.10, pip 25.0.1, Node 24.18.0, npm 11.16.0, Docker CLI 29.9.2, Compose v5.6.1. The user verified the Linux engine and image pull in Windows PowerShell. The restricted shell lacks Docker pipe permission. No native PostgreSQL tools were found on PATH or in the standard installation directory. |
| Backend | Project venv installed FastAPI 0.141.1, Uvicorn 0.52.4, Pydantic 2.13.4, pydantic-settings 2.15.0, HTTPX 0.28.1 and pytest 8.4.2 from cached wheels. FastAPI was chosen from the available wheels and tested with this installed set. Starlette 1.8.0 still supports HTTPX 0.28.1 through a deprecated TestClient fallback when httpx2 is absent. The warning is non-blocking. Test migration to httpx2 before upgrading Starlette. |
| Database driver and tooling | Confirmed SQLAlchemy 2.0.45, psycopg and psycopg-binary 3.3.2, Alembic 1.17.2 and Ruff 0.14.10. The application uses psycopg 3. The earlier diagnostic psycopg2-binary 2.9.13 remains unused. Direct pins are recorded in [requirements](../backend/requirements.txt). A complete transitive Python lock still needs an online solve and clean verification. |
| Web | Next 16.3.4, React and React DOM 19.2.8, TypeScript 5.9.3, Tailwind and its PostCSS adapter 4.3.3, PostCSS 8.5.32 and ESLint 9.39.5 with matching Next lint config 16.3.4. npm reports ESLint 9 is unsupported. Reassess a compatible supported release before release. Use the tested webpack production build. |
| Browser and unit tests | Vitest 3.2.7 with Vite 7.3.7, jsdom 26.1.0, Testing Library React 16.3.3, DOM 10.4.2 and Playwright 1.64.1. The local cache had a complete Vitest 3 set, not the planned 4 set. Unit tests passed. See the [phase record](PHASE_STATUS.md) for live Chrome results. |
| Lock and deferred packages | [npm lock](../frontend/package-lock.json) resolved from cached registry metadata with optional platform entries reconciled from published package records. Offline npm ci succeeded on Windows. Linux CI, online audit and fresh network install remain unverified. Cached Recharts 3.10.1 metadata admits React 19 peers. Charting, analytics, ML and reporting packages are deferred until needed. |

Use the official postgres:17 image for local development. Record the resolved image digest when the engine can pull it. No cloud service or global configuration change is part of this checkpoint.

## Hosting alternatives

| Option | Benefit | Decision boundary |
|---|---|---|
| Local Next.js, FastAPI and PostgreSQL | No hosting bill, locally retained inputs, no network dependency after setup | Primary. Check laptop capacity, ports, offline fonts, backups and startup before review. |
| [Vercel Hobby](https://vercel.com/docs/plans/hobby) frontend | Convenient Next.js preview if usage qualifies | Check usage terms, build limits, origins and secret separation first. No upload proxy for large files without capacity tests. |
| [Render web service](https://render.com/docs/free) API | Candidate for a small demonstration | Cold starts and temporary local storage make long imports and training poor fits. Keep persistent data elsewhere. |
| [Neon PostgreSQL](https://neon.com/docs/introduction/plans) | Managed database candidate | Compare actual indexed size, idle behaviour, compute, connection limits, backups and data region to current plan. |

No price, eligibility or availability guarantee. Recheck limits and terms in Phase 13. If any constraint fails, use the local deployment. No provisioning or publishing is approved.

## Open decisions and risk owners

| When | Owner | Question and default until resolved |
|---|---|---|
| 01 | Developer | Windows container verification and automatic recovery passed. Git publication approved. Remote CI pending publication. |
| 12 | Developer | Verify installation on a fresh machine before the Antigravity audit. |
| 02 | Data owner / student | Verify both manifests, source keys, dates, currency, tax, discount, reversal and cost semantics. Keep unsupported capabilities off. |
| 02 | Student | Freeze labelled simulation scale, units, seed, demand assumptions and expense coverage after sizing. No company calibration assumed. |
| 03–07 | Developer | Confirm movement history and event cost attribution. With incomplete inputs suppress actual profitability and stock valuation. |
| 08–09 | Analyst | Freeze eligibility thresholds and selection rules before looking at holdout outcomes. Permit baseline or no segmentation. |
| 11–13 | Student | Confirm Desktop availability and whether remote access is needed. Default to offline files and local review. |
| Each gate | Codex and user | Codex verifies changes, updates traceability and reviews Git read-only. The user handles publication through PowerShell. Require successful publication, CI and separate authorization before further work. |
| After 12, before 13 | Antigravity and Codex | Complete the independent audit after integration and system testing, resolve blocking findings and verify fixes before deployment. Earlier investigations are optional. |

## Phase 02 decisions on 18 December 2026

- D10 selects two independently pinned Mendeley releases. A1 supports structural investigation with incomplete line linkage. A2 supports a separate servings benchmark. Keep staff columns restricted and all raw and generated records out of Git. Retain aggregate inspection evidence and attribution. See the [source review](PHASE_02_REPORT.md).
- D11 uses standard-library Python, deterministic streams, local CSVs and JSON evidence. No new package or ML framework. Freeze [scenario assumptions](../data/README.md) for this release. Data IDs include a digest of generator source, configuration and version. Record the tested Git base separately from the approved publication commit.
- D12 preserves lot costing and exact rational disposition of batch value. One-line purchasing and one-bill events simplify this offline exercise. No architecture or KPI definition changed. Physical representation remains a separate decision.

## Database decisions on 18 December 2026

- D13 keeps the release identifier from each manifest as text. Composite keys and forced row policies cover metadata and facts. The application selects one authorized scope per transaction. The offline owner manages the registry and grants. A dedicated reader has no write rights. See [security boundaries](SECURITY_AND_PRIVACY.md).
- D14 stores a purchase document with one or more lines and each receipt as a lot. An opening lot has no purchase line. Movements carry a lot and signed base quantity. Closing observations are reconciliation inputs. There is no independent stock balance. Raw and prepared waste retain exact cost fractions.
- D15 keeps current menu prices separate from immutable line prices. A completed catering ticket references a delivered event for the same outlet and date. Multiple bills can refer to that event. K03 still comes only from eligible lines.
- D16 uses one frozen PostgreSQL migration with typed ORM metadata and separate offline and live drift tests. No extension, trigger, new dependency or KPI change. [Physical mapping](DATA_DICTIONARY.md#physical-source-mapping) records omitted conceptual structures.
- D17 assigns manual staging, commit and push exclusively to the user after technical approval. This overrides the historical Git handoff from earlier phases. No publication script before approval.

## ETL decisions on 18 December 2026

- D18 freezes one immutable initial business revision per approved release. Input metadata and hashes bind the mapping. Corrections require a separately reviewed release. A1 has one atomic disposition per source occurrence including withheld evidence. No partial operational promotion is allowed.
- D19 adds two scoped observation relations because A1 lacks a safe required status and line identity. Preserving evidence separately prevents accidental revenue attribution.
- D20 uses transaction-local COPY staging with regular constrained inserts, a release lock and a separate attempt receipt. The client streams data in bounded blocks. Expensive full runs remain opt-in.
- D21 keeps the original generator dependency fingerprint stable. The ETL overlay pins defusedxml for a limited value-only workbook reader. No arbitrary upload route or workbook execution.

## 19 December 2026 - Local API boundary

The approved Phase 05 brief adds read-only operational inspection. Keep the later sales views and operational commands in their assigned phases. Existing releases are immutable. Import promotion is the only canonical write. A single local operator uses a token digest, a release allowlist and PostgreSQL grants. Anonymous clients retain service checks only. Use a bounded synchronous HTTP adapter for B-small and A2. Keep A1 and B-full on the existing local CLI because full simulation took over twenty minutes in prior verification. A process-local signature is sufficient for expiring previews and cursors. PostgreSQL retains actual execution and recovery evidence. No new infrastructure or schema changes.

## Historical reporting

Use validated immutable release evidence and outlet-day coverage together for complete B windows. The as-of boundary is the committed revision. No historical reconstruction of earlier snapshots. Product counts are qualifying tickets, so AOV and whole-ticket refund states are unavailable. Shared expense rows remain visible at outlet and total scope. No segment operating profit while common charges lack allocation. Use [calendar and rounding rules](ANALYTICS.md) consistently across reads.

## 19 December 2026 — Phase 07

The user explicitly approved a separate writable simulation with audited operations and four immutable references. Reuse the B-small validator and mapper under a distinct identity. Keep the exercise on the last covered business day so new records cannot alter earlier physical history. Use the [documented posting convention](OPERATIONS.md#simulation-commands) and distinguish database audit time. No implied new calendar coverage. Keep recipe inputs in matched base units. K16 uses 28 complete local dates ending at the selected close. A supplied review interval is labelled as an assumption. No default reorder quantity, estimated supplier reliability, invented conversion, new accounting basis or forecast. Migration and host verification passed on 20 December 2026.

## 20 December 2026 - Forecasting

The user confirmed Phase 07 publication and CI, and authorized Phase 08 only. Preserve immutable releases and use the existing scoped PostgreSQL service for derived records. Choose small independent CPU fits because the local series are short and differ in units, availability and purpose. Compare fixed smoothing and seeded regression trees with four baselines. Freeze the [comparison protocol](FORECASTING.md) before the final block. Withhold intervals for insufficient calibration.

Keep full-precision evaluation and rounded point estimates separate. Use same-day maturity only in the validated simulation, conservative revision invalidation, synchronous local CLI training outside HTTP and append-only evaluation evidence. Avoid executable model artifacts. Recipe and lead-time scenarios remain read-only. No later-phase or publication approval.

## Customer intelligence

Use dedicated private segmentation tables because customer memberships have no forecast horizon. Retain all explicit fits, invalidate on any same-release revision change and never retrain on writes. Use the existing ML selection protocol and publish no assignments on abstention. [Decision details](CUSTOMER_INTELLIGENCE.md).

## 21 December 2026 — Phase 10 product redesign, auth & 1-year workspace

- Replace manual 64-character bearer token UI with `scrypt` + `HttpOnly` cookie session authentication + per-session `X-CSRF-Token` validation and DB account lockout (`admin_user`, `auth_session` in migration `0006_workspace_auth`), enforced with RBAC (`administrator`, `manager`, `analyst`, `reviewer`).
- Remove client-facing `/status` screen and technical release selectors (`A1`, `A2`, `B-small`, `B-full`, `B-work`) from ordinary business views while keeping `/api/v1/health`, `/api/v1/ready`, and separated Settings provenance intact.
- Introduce dedicated 1-year writable Chinar workspace `B-chinar-513d6eeeaacf52` (`2025-12-01`–`2026-11-30`) with unmodified `B-small`/`B-full` generators (preserving pinned `generator_sha256` manifests) and emit a reconciled 30-sheet reviewer `.xlsx` workbook + manifest (`artifacts/Chinar_Hospitality_Business_Data.xlsx`).
- Add `AS MATERIALIZED` hints on `current_policy`, `received`, and `pending` CTEs in `backend/app/operations/replenishment.py` after measuring a `12.779s` un-analyzed disposable PostgreSQL nested-loop plan (`0.039s` after fix) without inflating query timeouts or pool limits.
- Provide `npm run dev` root launcher (`scripts/dev.mjs`) starting/attaching PostgreSQL `5433`, FastAPI `8001`, and Next.js `3001` cleanly without resetting or reimporting persisted data.

## Phase 11 — Power BI star schema, PDF reporting & analytical CSV exports

- Keep `backend/requirements.txt` pinned identically to Phase 10 (`digest = f3958e68...`) and place `reportlab==4.4.1`, `pillow==13.0.0`, and `chardet==7.8.0` into `backend/requirements-etl.txt` (inherited by `requirements-forecast.txt` in CI) so simulated baseline provenance checks (`validate.py`, `chinar_validate.py`) and existing `dataset.manifest_hash` identities remain invariant.
- Create 19 `WITH (security_invoker = true)` star-schema views in migration `0007_bi_reporting_views` separated by grain (`v_bi_fact_sales_orders` vs `v_bi_fact_sales_lines`) to eliminate fan-out double counting and enforce `chinar.dataset_id` RLS for `chinar_reader`. Grant `SELECT` on non-private `model_run`, `forecast_run`, and aggregate `segment_run` to `chinar_reader` while denying `v_bi_dim_customer`, `v_bi_fact_customer_rfm`, `customer`, and `segment_assignment`.
- Bundle `8` WOFF2 files (`Cormorant Garamond` and `Plus Jakarta Sans`) locally in `frontend/app/fonts/` under **SIL Open Font License Version 1.1 (OFL-1.1)** with attribution documented in [LICENSE.txt](../frontend/app/fonts/LICENSE.txt) so Next.js `npm run build` operates cleanly offline.
- Generate multi-page management PDFs dynamically from PostgreSQL via `reportlab` with Unicode `₹` TTF font lookup (and clean ASCII `"INR "` fallback if system TTFs are absent on minimal Linux images), plus unpaginated allowlisted CSVs and checksummed Power BI `.zip` packages. Deliver an editable PBIP/PBIR/TMDL project (`powerbi/Chinar_Hospitality_Analytics.pbip`) with dual `ConnectionMode` (`PostgreSQL` via an `OFFSET 0` `CROSS JOIN LATERAL` RLS fence for `chinar_reader`, and portable `SnapshotFolder` CSVs), `11` report pages (`149` visuals including native `pageNavigator` and `Back` `actionButton`), and `66` `K01`–`K34` DAX measures, validated against official Microsoft JSON schemas (`168` files, `0` errors) and Power BI Desktop `2.161.851.0` (`TmdlSerializer`), documented in [Power BI guide](POWER_BI_GUIDE.md).

## Phase 12 — Integration, Security & Performance Optimization

- **Inventory Query Refactor without Caching Stale Balances**: Eliminated `46×` NestedLoop row multiplication (`1.45M` rows, `27.2 MB` temp spill) in [inventory.py](../backend/app/operations/inventory.py) by splitting movement aggregation into pre-window (`< :start`) and in-window (`[start, end)`) CTEs and grouping to `(outlet_id, ingredient_id)` in `by_pos AS MATERIALIZED` before joining `ingredient` and `unit`. Preserves exact FIFO ledger calculations with zero stale cache risk.
- **Single-Transaction `access()` & Local JIT Disable**: Collapsed double connection checkouts in [access.py](../backend/app/access.py) into a single `REPEATABLE READ` `storage.runtime()` session (mapping `NoResultFound` -> HTTP `404`) with transaction-local `SET LOCAL jit=off` (eliminating `457–766 ms` LLVM JIT compilation overhead on multi-CTE RLS plans) and sized FastAPI pool cleanly (`pool_size=6, max_overflow=4`) in [database.py](../backend/app/database.py).
- **Security Hardening**: Aligned `/imports/expenses` body limit (`1 MB`) in [main.py](../backend/app/main.py), enforced explicit `import` RBAC on `/imports/preview` & `/commit` ([imports.py](../backend/app/imports.py)), added ZIP member/traversal guards in `_parse_expense_xlsx` ([workspace.py](../backend/app/workspace.py)), added constant-work `scrypt` dummy checks, `login()` session rotation, proxy-aware `Secure` cookies ([auth.py](../backend/app/auth.py)), and OWASP security headers across FastAPI and [next.config.ts](../frontend/next.config.ts).
- **Self-Contained CI Fixtures**: Added `disposable_work()` in [disposable.py](../backend/tests/disposable.py) so integration tests generate `B-small`/`B-work` in `tmp_path` whenever gitignored `data/generated/small/` is absent in GitHub Actions or clean checkouts.
