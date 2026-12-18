# Decision register and dependency baseline

Reviewed 18 December 2026. Requirements are fixed by the brief. Choices below are the recommended implementation baseline for future authorized phases. They are neither an installation record nor a tested compatibility matrix.

## Decisions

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
| 01 | Developer | Can this machine run the locked stack with containers? Prove clean setup or document a native path. |
| 02 | Data owner / student | Verify both manifests, source keys, dates, currency, tax, discount, reversal and cost semantics. Keep unsupported capabilities off. |
| 02 | Student | Freeze labelled simulation scale, units, seed, demand assumptions and expense coverage after sizing. No company calibration assumed. |
| 03–07 | Developer | Confirm movement history and event cost attribution. With incomplete inputs suppress actual profitability and stock valuation. |
| 08–09 | Analyst | Freeze eligibility thresholds and selection rules before looking at holdout outcomes. Permit baseline or no segmentation. |
| 11–13 | Student | Confirm Desktop availability and whether remote access is needed. Default to offline files and local review. |
| Each gate | Codex and user | Codex verifies the work, updates traceability and checks Git synchronization. Stop for explicit user approval before the next phase. |
| After 12, before 13 | Antigravity and Codex | Complete the independent audit after integration and system testing, resolve blocking findings and verify fixes before deployment. Earlier investigations are optional. |
