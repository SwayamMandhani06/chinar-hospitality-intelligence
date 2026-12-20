# Phase 09 verification record

20 December 2026 | **Technical PASS on Windows. Publication approved; execution and matching remote CI pending.**

## Final Windows verification, 20 December 2026

**Technical PASS for the Phase 09 backend scope.** The user supplied the complete Windows PowerShell 5.1 run of the documented `verify_customers.ps1 -Upgrade -Full` procedure. It finished with Customer verification completed. The evidence below supersedes the earlier restricted-environment results. The user approved technical acceptance and manual publication on 20 December 2026, subject to the final lightweight review. Actual publication and matching remote CI for Phase 09 remain pending. After updating the documentation, Codex rechecked all 341 current local links and anchors, the 63 checklist rows, exact CI Ruff command and both Git whitespace checks.

- PostgreSQL 17.12 was healthy. Disposable upgrade, downgrade, re-upgrade and both Alembic comparisons succeeded. The persistent development schema advanced from 0004_forecasts to 0005_customers, and Alembic reported no new upgrade operations.
- All 270 backend tests passed in 77.39 s, including 12 new customer cases and 51 integration tests in total. No skips reported. This includes independent SQL refund timing checks, immutable seed protection, the disposable failed-fit and revision-invalidation scenario, historical lookup, explicit refit and reference isolation. Six frontend tests, Chrome connectivity, HTTP health/readiness, lint, typecheck, build, dependency and Git whitespace checks passed. The Starlette deprecation warning remains.
- The reported customer code fingerprint (70bc3767d34587d8332e7af793eb65889f0390d9b1cd907ceeea14a97cc6fd29) and dependency lock fingerprint (06b4ce17fcf445bb89e7227cb0513e2b48f15a170e05e51055f34c771ae72616) match the reviewed local workspace. Python 3.12.10 on Windows AMD64, scikit-learn 1.6.1. The review uses the supplied host log as execution evidence, without claiming a new local live database run.

| Release | State / revision | Committed imports | Canonical rows | Customers | Preserved forecast runs |
| --- | --- | ---: | ---: | ---: | ---: |
| A1 | Active / 1 | 1 | 1,123,846 | 0 | 0 |
| A2 | Active / 1 | 1 | 5,328 | 0 | 16 |
| B-small | Active / 1 | 1 | 12,115 | 80 | 0 |
| B-full | Active / 1 | 1 | 2,113,354 | 3,000 | 140 |
| B-work | Active / 1 | 1 | Not printed; 659 order lines | 80 | 0 |

The four reference releases and separate B-work remain intact. No development reset or reimport, and all 156 prior forecasts remain persisted. B-small and B-work independently reconciled 54 active buyers, 43 repeat buyers, 205 identified and 73 anonymous completed tickets, INR 185,562.88 identified and INR 25,403.00 anonymous net. Their 28-day coverage is insufficient for clustering; neither borrowed B-full assignments.

The persisted B-full revision 1 analysis matched the source-based counts, revenue, all 2,356 feature vectors and all 129 cohort cells below. Phase 06 net revenue and order totals also reconciled at the release close. The run ID 1 was selected and persisted with 2,356 assignments. Reopening connections and independently refitting matched the stored features, cluster counts, original monetary totals and labels (permutation-invariant ARI = 1). Candidate indices and reasons matched within the replay tolerance. The input hash is aed50d992e1a320bd7dc9d4cc436b1266fb33a9baaecb4479e704f0ee150dbba. The historical 90-day ARI stayed 0.3009; high subsample stability does not establish long-term membership stability.

| Candidate k | Host fit (s) | Host evaluation (s) |
| --- | ---: | ---: |
| 2 | 0.032 | 0.384 |
| 3 | 0.034 | 0.512 |
| 4 | 0.055 | 0.601 |
| 5 | 0.052 | 0.661 |
| 6 | 0.054 | 0.790 |

All other candidate metrics, sizes, selection and profiles matched the table below. Preprocessing took 0.007 s; extraction within the instrumented fit took 1.710 s. Persistence took 0.383 s, with 89,920,603 bytes of traced peak Python allocations (about 85.75 MiB, excluding native allocations).

| Release | Analysis extraction and aggregation (ms) | SQL execution plan (ms) | Plan |
| --- | ---: | ---: | --- |
| B-small | 14.64 | 6.260 | Nested Loop |
| B-work | 27.94 | 23.559 | Nested Loop |
| B-full | 286.91 | 60.843 | Hash Join |

No temporary blocks were written in these three measured plans. These are local timings, not production service guarantees.

| Scope | Summary HTTP (ms) | RFM HTTP (ms) | Current segments (ms) | History (ms) |
| --- | ---: | ---: | ---: | ---: |
| A1 | 21.91 | 20.66 | 19.21 | 18.74 |
| A2 | 21.99 | 20.68 | 18.88 | 16.27 |
| B-small | 32.60 | 32.59 | 19.55 | 23.28 |
| B-work | 47.66 | 53.78 | 21.26 | 24.62 |
| B-full | 474.06 | 343.40 | 21.57 | 18.61 |

All 21 representative sequential customer reads and eight mixed concurrent reads returned HTTP 200. The B-full run detail took 22.24 ms; the concurrent B-full summary took 361.83 ms. The expected invalid bearer denial, public capability restrictions, scoped context, response privacy checks and history equality passed. No HTTP 503 occurred in these checks. The prior intermittent 503 cause and sustained production load remain unverified. Downstream UI, shared-report suppression and system-level audit remain outstanding.

## Scope and baseline

The user confirmed successful publication and CI for Phase 08 and explicitly authorized Phase 09 only. Initial main was clean at 7650deb64523d752458e7b8d57a7caa10a295e86. No live remote check here. The [previous Windows evidence](PHASE_08_REPORT.md) remains authoritative for PostgreSQL 17.12, five active releases at revision 1, 258 backend tests, six frontend tests, Chrome and 156 forecast series (16 A2, 140 B-full). Preserve the reported 88 baseline, 22 smoothing and 46 tree selections. Daily/weekly WAPE was 32.44/16.10% for A2 demand, 37.38/27.18% for simulated demand and 37.03/22.78% for simulated revenue. Daily simulated dish WAPE was 81.04%. A2 generalization, absent intervals, 3.57 s planning, inventory/reorder latency, temporary disk work, unexplained intermittent 503 and sustained load remain limitations. No development forecasting retraining.

[Requirements matrix and implementation](CUSTOMER_INTELLIGENCE.md) covers F01-F04, definitions, filters, API, model selection, privacy and storage. [Windows verification](TESTING.md#customer-verification) has passed. No later phase, deployment or publication.

## Measured simulation results

**Initial B-full simulated source-file evaluation.** The development database was initially inaccessible; subsequent Windows verification matched these results using persisted revision 1. SHA-256 checked customer, orders, line and refund files against the pinned manifest. These measurements describe the source simulation, without a verified live revision. Never use them as runtime defaults. The 180-day window runs from 5 July through 31 December 2025 inclusive, exclusive reference 1 January 2026. A separate in-memory pass through the application aggregator agreed with integer-paise controls for all 2,356 feature vectors and 129 cohort cells, including revenue and buyer counts. This initial pass excluded SQL extraction and persistence, which the final Windows run subsequently verified.

| Measure | Observed result |
| --- | ---: |
| Registry / active / without window purchase | 3,000 / 2,356 / 644 |
| Prior only / never observed | 513 / 131 |
| First observed / returning / repeat | 71 / 2,285 / 1,785 |
| Repeat rate | 75.7640% |
| Identified / anonymous completed tickets | 12,076 / 4,685 |
| Order / revenue coverage | 72.0482% / 78.9032% |
| Identified / anonymous net INR | 6,664,241.04 / 1,781,857.13 |
| Total net INR | 8,446,098.17 |
| Mean / median buyer INR | 2,828.63 / 1,225.25 |
| Identified ticket AOV INR | 551.86 |
| Top 472 buyers | INR 4,547,638.77 or 68.2394% of identified revenue |
| January 2024 cohort returning December 2025 | 664 / 1,130 or 58.7611%, INR 716,848.25 |

The 2,356 x 3 matrix had zero missing features and six duplicate vectors beyond first occurrences. Recency ranged 1 to 180 days, frequency 1 to 121 orders and monetary INR 54 to 58,441.50. Medians were 30 days, 3 orders and INR 1,225.25. Skew was 1.18, 6.98 and 5.47 respectively. Counts outside 1.5 IQR fences were 86, 194 and 226. Retain these buyers and compress tails before scaling. Correlations were -0.357 for R/F, -0.185 for R/M and 0.474 for F/M. No constant dimensions.

### Eligibility reconciliation

Persisted B-full revision 1 covers 3,000 registered simulated customers. The counts below come from the verified aggregate fields `active`, `inactive` and `never_observed`, using complete service coverage and all outlets and business segments.

| Eligibility category | Customers | Share of registry |
| --- | ---: | ---: |
| Eligible identified completed-ticket purchasers in the trailing window | 2,356 | 78.5333% |
| Prior observed completed-ticket purchasers with none in the window | 513 | 17.1000% |
| No observed qualifying completed purchase through the cutoff | 131 | 4.3667% |
| Total registered | 3,000 | 100.0000% |

The 644 excluded customers account for 21.4667% of the registry. There were no missing features or additional excluded feature rows among window purchasers. All 2,356 eligible buyers received persisted assignments (100% assignment coverage). The 4,685 anonymous completed tickets remain outside the identified population; they contribute to totals and coverage measures. The never-observed category may include customers with only cancelled or open orders; it makes no claim about activity beyond the source.

### Measured K-means comparison

scikit-learn 1.6.1 KMeans uses Lloyd's algorithm, k-means++ initialization, 10 starts, max_iter=300, tol=0.0001, seed 9127 and one numerical thread. The actual 2,356 x 3 raw RFM matrix is transformed using signed log1p then standardized, with all three varying columns retained. The 10 stability repetitions each use 1,884 buyers sampled without replacement (floor of 80%); seeds 9128-9137. Each refit predicts all 2,356 buyers, and the median permutation-invariant ARI measures agreement. Replay uses identical inputs, code, dependency lock and seed; candidate indices use rtol=1e-7 and atol=1e-9, assignments use ARI=1, and customer monetary values reconcile exactly. Timings in seconds from one local run, including first-fit startup. The minimum group size was 118. DB and CH denote Davies-Bouldin and Calinski-Harabasz.

| k | Sizes | Silhouette | DB | CH | Inertia | Median ARI | Fit / evaluate | Decision |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 2 | 1355, 1001 | .4365 | .8696 | 2484.47 | 3438.74 | .9941 | 1.094 / .240 | Highest eligible silhouette |
| 3 | 876, 550, 930 | .3497 | 1.0218 | 2097.45 | 2539.90 | .9857 | .011 / .242 | Eligible |
| 4 | 636, 482, 416, 822 | .3566 | .9760 | 1909.90 | 2056.99 | .9857 | .028 / .309 | Eligible |
| 5 | 60, 650, 471, 793, 382 | .3667 | .8904 | 1762.08 | 1767.91 | .7844 | .035 / .347 | Undersized |
| 6 | 668, 441, 341, 60, 268, 578 | .3421 | .9101 | 1754.54 | 1493.33 | .8541 | .027 / .345 | Undersized |

| Group | Buyers | Mean days / orders / INR | Median days / orders / INR | Net INR | Share of identified INR | AOV INR |
| --- | ---: | --- | --- | ---: | ---: | ---: |
| 0 less recent, less frequent, lower spend | 1,355 | 69.76 / 1.99 / 811.68 | 59 / 2 / 670 | 1,099,833.01 | 16.5035% | 407.19 |
| 1 recent, more frequent, higher spend | 1,001 | 16.59 / 9.37 / 5,558.85 | 12 / 7 / 2,967.50 | 5,564,408.03 | 83.4965% | 593.54 |

Group 0 represents 57.512733% and group 1 represents 42.487267% of eligible buyers. Both groups sum to 2,356 buyers and INR 6,664,241.04. Review repeat visits for group 0 and assess loyalty benefits for group 1. No causal effect or classification accuracy is implied.

Subsample agreement does not imply stable membership over time. With the model frozen 90 days earlier, sizes shifted from 958 / 1,334 to 1,050 / 1,306. Of the two populations 182 appeared only earlier and 246 only later. ARI was **0.3009** across 2,110 shared buyers. The windows overlap. Treat labels as temporary summaries. The frozen model and latest refit have separate identifiers.

CSV line iteration plus aggregation took 0.540 s after loading orders and credits. Profiling and preprocessing took 0.008 s. No production performance conclusions. An isolated 185-day generated test fixture produced 77 active buyers and selected five groups in a source-only check.

## Initial restricted-environment execution record

Windows Python 3.12, FastAPI 0.141.1, SQLAlchemy 2.0.45, psycopg 3.3.2, Alembic 1.17.2, NumPy 2.2.6, scikit-learn 1.6.1, Ruff 0.14.10, Next.js 16.3.4. Existing pinned dependencies retained.

- Exit 0 for python -m pip check, docker compose config --quiet, backend python -m ruff check . ../scripts, python -m alembic heads (0005_customers), python -m alembic upgrade head --sql and git diff --check. Offline schema tests compare forward and reverse DDL, constraints and forced policies for 43 tables.
- Backend python -m pytest -q -m "not integration" --tb=short exited 0 with 219 passed and 51 deselected. Includes 11 customer cases. The new disposable lifecycle test is among those deselected. CI requires it and the bounded fit case. Starlette deprecation persists and joblib fell back to logical CPU count. An initial fixture assumed k=2 but selected 4. The corrected test computes the winning candidate independently from measured metrics. Fixed a Ruff ambiguous variable. Reruns passed.
- npm.cmd --prefix frontend run lint, typecheck, test and build each exited 0. Six tests passed.
- python -m scripts.customers --full --source-only exited 0. Development docker compose ps was denied on the Docker Desktop pipe. TCP 127.0.0.1 port 5433 timed out (10060). No development migrations, changes, resets or imports. No live PostgreSQL or Chrome results claimed.
- Windows checks initially pending included migration cycle and consistency, release and import state, Phase 06 SQL reconciliation, historical refund cutoffs, assignment integrity, row isolation, revision invalidation, full refit replay, plans, peak memory, live HTTP timings and concurrency, Chrome and full regression. The disposable test exercises a forbidden seed refund then appends an isolated fixture credit through the command transaction because production orders cannot bind customer identities. It checks stale history, unaffected reference and a one-rupee feature change. No production permission changes.

## Change inventory and handoff

New backend/app/customers package (__init__, analytics, clustering, registry, router), backend/app/models/customers.py, backend/alembic/versions/0005_customers.py and .sql, backend/tests/test_customers.py and test_customers_db.py, scripts/customer_reference.py, customers.py and verify_customers.ps1. Updated backend/app/main.py, models/__init__.py, etl/storage.py, backend/tests/test_schema.py, test_storage.py, test_forecast_db.py, scripts/api_data.py and .github/workflows/ci.yml. Documentation includes README, customer guide, this report, status, traceability, architecture, API, KPI, ML, dataset strategy, schema, dictionary, privacy, testing and decisions.

Reviewed 36 unstaged paths on main (21 modified and 15 new). The local link check resolved 342 targets including anchors. Windows PowerShell 5.1 parsed the verification script. Both Git whitespace checks passed. An extension and secret-pattern scan flagged no generated data or credentials. Git ignore checks covered the generated orders file, local environment, virtual environment, dependencies and frontend build. The user has approved manual publication. Approved subject is "Add customer analytics and segmentation". No source data, feature rows, assignment exports or binary models intended for publication.

## Final publication preparation

Review of all 36 intended paths (21 modified, 15 new) confirmed source, SQL and Alembic migration, CI, tests, verification scripts and aggregate-only documentation. No dependency lock or schema implementation changed after host verification, so no repeat database migration, fitting, benchmark or entire regression suite was required. The code and dependency fingerprints matched the verified run, and the pinned forecast requirements already include the clustering stack. The documented workflow can be reproduced after checkout with the existing setup, authorized dataset generation/acquisition/import instructions and verification procedure; a fresh-machine installation and the production audit remain Phase 12 scope. Explicit publication allowlist and final staged inspection are provided for user execution. No staged files or Git mutations were performed by Codex. The live remote hash and matching CI must be verified from the user's host. Phase 10 and later remain unauthorized.

## Acceptance checklist

All 63 entries are accounted for. Verified means the Phase 09 backend requirement is satisfied by local and/or supplied Windows evidence. Scope restrictions and publication conditions remain explicit. Later-phase UI, shared reporting, production deployment and sustained load are outside this gate.

| # | Criterion | Evidence status |
| --- | --- | --- |
| 1 | Actual customer intelligence requirements are reviewed. | Verified |
| 2 | Customer intelligence requirements matrix is documented. | Verified |
| 3 | Persistent dataset state is verified. | Verified |
| 4 | Customer intelligence architecture is implemented. | Verified |
| 5 | Customer identity semantics are correct. | Verified |
| 6 | Anonymous transactions are handled correctly. | Verified |
| 7 | Dataset-specific customer capabilities are enforced. | Verified |
| 8 | Customer financial calculations reconcile. | Verified |
| 9 | Customer overview analytics are verified. | Verified |
| 10 | Distinct customer counting is correct. | Verified |
| 11 | Customer behavioural analytics are implemented. | Verified |
| 12 | New versus returning customer definitions are correct. | Verified |
| 13 | Historical lookback is verified. | Verified |
| 14 | Repeat purchase calculations are verified. | Verified |
| 15 | Retention methodology is documented and verified. | Verified |
| 16 | Cohort membership is correct. | Verified |
| 17 | Incomplete and future cohort periods are handled correctly. | Verified |
| 18 | Revenue concentration calculations reconcile. | Verified |
| 19 | RFM reference date is explicit and reproducible. | Verified |
| 20 | Recency calculations are verified. | Verified |
| 21 | Frequency calculations are verified. | Verified |
| 22 | Monetary calculations are verified. | Verified |
| 23 | Rule-based RFM scoring is transparent. | Verified |
| 24 | Customer eligibility and exclusions are documented. | Verified |
| 25 | Exploratory customer analysis uses actual records. | Verified |
| 26 | Customer feature engineering is implemented. | Verified |
| 27 | Feature preprocessing is justified. | Verified |
| 28 | Genuine unsupervised model fitting is implemented. | Verified |
| 29 | Suitable candidate clustering configurations are evaluated. | Verified |
| 30 | Cluster count selection uses actual evidence. | Verified |
| 31 | Silhouette score is correctly evaluated where applicable. | Verified |
| 32 | Davies–Bouldin index is correctly evaluated where applicable. | Verified |
| 33 | Calinski–Harabasz score is correctly evaluated where applicable. | Verified |
| 34 | Cluster stability is evaluated. | Verified |
| 35 | Invalid clustering configurations are handled correctly. | Verified |
| 36 | Model selection rationale is documented. | Verified |
| 37 | Cluster profiles use original business units. | Verified |
| 38 | Cluster population counts reconcile. | Verified |
| 39 | Cluster revenue totals reconcile. | Verified |
| 40 | Segment labels derive from actual cluster characteristics. | Verified |
| 41 | Segment recommendations are transparent. | Verified |
| 42 | Segmentation persistence is implemented. | Verified |
| 43 | Historical segmentation runs remain traceable. | Verified |
| 44 | Model artifact handling is secure where applicable. | Verified - metadata and assignments only; no binary loader |
| 45 | Dataset revision tracking is correct. | Verified |
| 46 | Segment invalidation is verified. | Verified |
| 47 | Dataset isolation and authorization are preserved. | Verified |
| 48 | Customer privacy restrictions are enforced. | Verified |
| 49 | Immutable reference source records remain protected. | Verified |
| 50 | Segmentation reproducibility is verified. | Verified |
| 51 | Independent customer analytics calculations reconcile. | Verified |
| 52 | Approved B-full full-scale evaluation is completed. | Verified |
| 53 | Dynamic segmentation lifecycle behaviour is demonstrated. | Verified |
| 54 | Customer analytics and fitting performance are measured. | Verified |
| 55 | Representative live HTTP verification passes. | Verified |
| 56 | Customer API schemas and OpenAPI documentation are accurate. | Verified |
| 57 | Existing forecasting functionality remains intact. | Verified |
| 58 | New automated tests and existing regressions pass. | Verified |
| 59 | CI includes appropriate bounded customer intelligence verification. | Verified configuration; remote run pending publication |
| 60 | Windows verification procedures are reproducible. | Verified |
| 61 | Documentation and requirement traceability are updated. | Verified |
| 62 | Restricted data and generated artifacts are excluded from publication. | Reviewed intended paths and ignore boundaries; actual staged review pending manual execution |
| 63 | No later-phase functionality has started. | Verified |
