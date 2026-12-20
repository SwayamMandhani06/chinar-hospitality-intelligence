# Phase 08 verification record

20 December 2026 | Chinar Hospitality Intelligence

## Final Windows verification, 20 December 2026

**Technical PASS for the Phase 08 backend scope.** The user supplied the completed Windows PowerShell 5.1 run with -Install -Upgrade -Full. It supersedes the earlier restricted-environment results below. The user approved technical acceptance and manual publication on 20 December 2026. Actual publication and matching remote CI remain pending.

- PostgreSQL 17.12 passed the disposable migration cycle and schema checks. Development advanced from 0003_operations to 0004_forecasts. All five releases were active at revision 1 with one committed import each. The four reference counts matched the table below. B-work retained 659 lines and remained separate.
- All 258 backend tests passed in 167.09 s with one Starlette warning. These include all 12 new cases, the disposable lifecycle, duplicate fitting, failed fit isolation, restart, explicit retraining, stale rejection and historical lookup. Six frontend tests, Chrome, dependency consistency, Ruff, ESLint, TypeScript, build and Git whitespace checks passed.
- Runtime and dependency fingerprints matched the reviewed workspace. Python 3.12.10 on Windows AMD64 used the pinned stack listed below. All 156 scoped series produced new persisted runs. The selected refits passed replay checks. Validation matched independent A2 baselines and both smoothing recurrences. Daily B-full volume and revenue matched independent source controls.
- The scripts measured 16 A2 runs (5 baseline, 3 smoothing, 8 tree) and 140 B-full runs (83 baseline, 19 smoothing, 38 tree). Daily restaurant dishes 7 and 59 at simulated outlet 1 qualified only for baselines. No generalization to unevaluated combinations.

### Outlet comparison and first forecast step

Each row gives validation MAE for all candidates followed by the selected model's held-out MAE and the lowest baseline test MAE for comparison. Last, seasonal, mean and moving are baselines. S2 and S6 are smoothing levels 0.2 and 0.6. T3 and T5 are tree depths. Series keys give target, grain and outlet. The first step is a refit estimate beyond source coverage. Weekly dates are Sunday labels. All B-full estimates are simulations.

| Release | Series | Last | Seasonal | Mean | Moving | S2 | S6 | T3 | T5 | Selected | Test | Best baseline | Baseline test | First estimate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A2 | demand/day/1 | 90.619 | 28.714 | 29.410 | 32.592 | 38.047 | 66.510 | 18.491 | 19.338 | tree_3 | 44.580 | moving | 25.490 | 2015-11-08 75.136364 servings |
| A2 | demand/week/1 | 51.417 | 72.917 | 52.283 | 40.417 | 40.881 | 52.617 | 35.971 | 81.896 | tree_3 | 157.320 | mean | 102.624 | 2015-11-08 882.080000 servings |
| B-full | demand/day/1 | 31.190 | 33.619 | 33.369 | 34.041 | 32.707 | 32.233 | 61.041 | 84.949 | last | 25 | moving | 17.469 | 2026-01-01 85.000000 portions |
| B-full | revenue/day/1 | 3756.012 | 4074.357 | 3650.987 | 3976.017 | 3827.904 | 3756.312 | 7933.418 | 10876.580 | mean | 3080.000 | moving | 2436.570 | 2026-01-01 13984.82 INR |
| B-full | demand/day/2 | 161.667 | 99.238 | 65.553 | 98.558 | 97.552 | 122.218 | 62.374 | 87.969 | tree_3 | 27.828 | last | 25.714 | 2026-01-01 122.374150 portions |
| B-full | revenue/day/2 | 18906.929 | 11067.643 | 7002.554 | 10815.388 | 10792.903 | 13936.999 | 8380.217 | 8314.547 | mean | 3444.005 | last | 2405.107 | 2026-01-01 15534.81 INR |
| B-full | demand/day/3 | 83.238 | 122.571 | 81.000 | 111.633 | 100.728 | 80.263 | 92.081 | 122.546 | ses_06 | 73.945 | last | 72.714 | 2026-01-01 109.246362 portions |
| B-full | revenue/day/3 | 8453.071 | 12302.262 | 8036.140 | 10163.544 | 9018.176 | 8018.684 | 8263.494 | 8557.048 | ses_06 | 10529.811 | mean | 10526.538 | 2026-01-01 15955.86 INR |
| B-full | demand/week/1 | 260.167 | 296.250 | 272.098 | 290.500 | 280.710 | 276.862 | 304.961 | 388.678 | last | 101.250 | last | 101.250 | 2026-01-04 574.000000 portions |
| B-full | revenue/week/1 | 26590.708 | 28608.365 | 26593.707 | 29320.943 | 27982.385 | 28247.798 | 36820.849 | 36018.132 | last | 10336.717 | last | 10336.717 | 2026-01-04 75216.38 INR |
| B-full | demand/week/2 | 178.333 | 183.667 | 194.393 | 164.292 | 185.063 | 181.694 | 184.784 | 209.276 | moving | 393.500 | mean | 393.500 | 2026-01-04 1018.000000 portions |
| B-full | revenue/week/2 | 19231.260 | 18783.125 | 19256.136 | 17771.390 | 19113.325 | 19444.215 | 19635.670 | 22295.520 | moving | 45678.625 | mean | 45678.625 | 2026-01-04 127843.88 INR |
| B-full | demand/week/3 | 388.333 | 403.250 | 262.375 | 256.375 | 250.806 | 289.587 | 371.617 | 371.617 | ses_02 | 318.513 | seasonal | 250.250 | 2026-01-04 1144.619896 portions |
| B-full | revenue/week/3 | 43712.979 | 45547.697 | 28761.857 | 29600.145 | 28638.675 | 32280.462 | 33404.500 | 33404.500 | ses_02 | 29351.373 | seasonal | 22425.470 | 2026-01-04 143796.35 INR |

Both public site trees won validation but lost to simpler methods on the final block. The daily moving average scored 25.490 against 44.580 for the tree. The weekly historical mean scored 102.624 against 157.320. Across all 14 outlet comparisons, the selected model had a higher error than the best test baseline in ten cases and tied in four. The retrospectively best baseline was unknown at selection time. No holdout-based substitution or retuning was made. A single short test block cannot establish stable superiority.

### Pooled held-out errors

The scope tuple gives target, grain, segment, dish-level flag and unit. None means no segment filter. Each dish group has seven public products or 64 simulated restaurant dishes. Equal horizon lengths make macro MAE equal to pooled MAE within each group.

| Scope | n | MAE | RMSE | Bias | WAPE % | MASE |
| --- | --- | --- | --- | --- | --- | --- |
| A2 (demand, day, None, False, servings) | 7 | 44.580 | 59.616 | 4.401 | 32.439 | 1.677 |
| A2 (demand, day, None, True, servings) | 49 | 8.347 | 11.026 | 1.105 | 42.514 | 1.253 |
| A2 (demand, week, None, False, servings) | 4 | 157.320 | 161.315 | 157.320 | 16.102 | 1.730 |
| A2 (demand, week, None, True, servings) | 28 | 30.195 | 41.430 | 23.479 | 21.634 | 1.351 |
| B-full (demand, day, None, False, portions) | 21 | 42.258 | 76.959 | 8.994 | 37.381 | 0.495 |
| B-full (revenue, day, None, False, INR) | 21 | 5684.605 | 11388.969 | -12.121 | 37.029 | 0.609 |
| B-full (demand, day, restaurant, True, portions) | 448 | 1.152 | 1.524 | -0.008 | 81.035 | 0.934 |
| B-full (demand, week, None, False, portions) | 12 | 271.088 | 338.128 | 89.925 | 27.181 | 0.871 |
| B-full (revenue, week, None, False, INR) | 12 | 28455.572 | 35511.894 | 10355.634 | 22.781 | 0.850 |
| B-full (demand, week, restaurant, True, portions) | 256 | 3.598 | 4.816 | 0.563 | 35.409 | 1.017 |

Simulated daily dish WAPE of 81.035% and weekly public site underprediction warrant caution. Use these forecasts for demonstration and scenario analysis only. There is insufficient calibration for intervals.

### Local timings and planning

Summed per-series elapsed times were 6.497 s for A2 and 34.567 s for B-full, including 0.964 and 5.942 s respectively for persistence. These exclude surrounding verification. The table reports milliseconds. Backtesting includes candidate feature preparation, fitting, prediction and scoring. First-run library imports affect timing. No peak memory or production capacity claim.

| Release | Series | Extract | Backtest | Refit | Predict | Persist |
| --- | --- | --- | --- | --- | --- | --- |
| A2 | demand/day/1 | 84.868 | 2389.100 | 15.857 | 1.103 | 64.968 |
| A2 | demand/week/1 | 48.120 | 50.164 | 3.027 | 0.682 | 98.594 |
| B-full | demand/day/1 | 83.344 | 187.028 | 0.092 | 0.005 | 32.332 |
| B-full | revenue/day/1 | 109.602 | 232.331 | 0.124 | 0.899 | 34.266 |
| B-full | demand/day/2 | 52.974 | 262.496 | 15.285 | 0.871 | 54.541 |
| B-full | revenue/day/2 | 73.445 | 294.969 | 0.287 | 2.546 | 49.364 |
| B-full | demand/day/3 | 98.671 | 181.521 | 2.593 | 0.141 | 47.418 |
| B-full | revenue/day/3 | 91.003 | 290.279 | 1.669 | 0.017 | 76.373 |
| B-full | demand/week/1 | 104.253 | 42.311 | 0.031 | 0.005 | 42.617 |
| B-full | revenue/week/1 | 120.626 | 60.005 | 0.034 | 0.005 | 47.284 |
| B-full | demand/week/2 | 105.672 | 46.376 | 0.041 | 0.054 | 46.365 |
| B-full | revenue/week/2 | 92.296 | 30.912 | 0.017 | 0.020 | 23.054 |
| B-full | demand/week/3 | 54.744 | 24.245 | 0.373 | 0.005 | 23.531 |
| B-full | revenue/week/3 | 81.424 | 39.164 | 0.701 | 0.008 | 39.221 |

A2 and B-full history took 82.80 and 112.92 ms, respective first current reads 87.95 and 75.87 ms and run detail 58.53 and 71.10 ms. All eight mixed reads returned 200 in 42.16-111.70 ms. Expected 409 and 422 responses, A1 restrictions and both short simulation histories passed. No 503 appeared in these requests. The earlier cause remains open.

Simulated restaurant ingredient conversion took 141.37 ms and planning took 3574.66 ms for 104 materials. Ingredient 1 needed 953.06607 g over one day plus 360 g safety. The resulting 1313.06607 g threshold exceeded the 999 g position by 314.06607 g. One 360 g pack was suggested. The historical threshold was 1131.428571429 g. Movement, purchase, command and revision controls were unchanged. Reassess latency in Phase 10 and sustained load in Phase 12.

## Starting point and authority

The user confirmed Phase 07 publication and successful Actions, then explicitly authorized Phase 08 only. Local main started clean at 3347247a4fae2a1c67edb4c5634b57a534d185eb on the designated origin. The parent e35fd0555afa3ddcace18a1fb03e73acc613c5c8 differs by 26 modified and 23 added files. The committed snapshot passed the CI lint command and whitespace review. No independent live GitHub verification is inferred from tracking refs.

Reviewed the working agreement, roadmap, status, Phase 02-07 records, requirements and supporting data, finance, operational, security, API, ML and testing contracts. Checked the existing catalogue, validation and promotion, revision and command boundaries, entity mappings, permission model, analytical queries, migrations, tests, CI and host scripts. [Phase 07](PHASE_07_REPORT.md) reported PostgreSQL 17.12, 246 backend tests, six frontend tests, live Chrome, a migration cycle, 416 inventory positions, catering, financial and waste controls, public restrictions, eight mixed reads, 55 measurements, 38 B-full plans plus one B-work plan, 275 links and 57 accounted checklist entries. Scope restrictions remain restrictions.

Nine plans used temporary disk. The local medians for inventory and reorder were 3597.561 and 3714.852 ms. Reassess real dashboard use in Phase 10 and sustained load, resource use, isolation, recovery and intermittent 503s in Phase 12. The earlier 503 cause remains unresolved. No timeout, pool, memory, PostgreSQL or Docker tuning. Independent review after Phase 12 remains mandatory.

## Persistent state and experiment scope

The Windows run reconfirmed the following counts after migration. No development reset or reimport was required.

| Release | ID | Last evidence | Forecast policy |
|---|---|---|---|
| A1 public | bfkvybtpj6.2 | 1,123,846 canonical rows, revision 1 | Incomplete receipts and lines, no reliable forecasting target |
| A2 public | xv5kp6mxv7.1 | 5,328 canonical rows, revision 1 | Site and seven serving series. No revenue or supply |
| B-small simulated | B-a8c70231b2443961 | 12,115 canonical rows, revision 1 | 28 calendar days, insufficient |
| B-full simulated | B-503be444d015d7d5 | 2,113,354 canonical rows, revision 1 | Three outlets, direct INR and first-outlet ordinary dish sample |
| B-work simulated | B-work-a8c70231b2443961 | Revision 1, 104 positions matched its source | Separate writable simulation. Same 28 dates. No training substitution |

[H01-H07 matrix, features, model selection and lifecycle](FORECASTING.md) and [architecture](ARCHITECTURE.md#forecasting-and-model-evaluation) define the experiment. SQL aggregates a release at its business dates. Local fits use exact source quantities before conversion to floating point. Four simple baselines compete with two fixed smoothing levels and two regression tree depths. Three expanding validation origins use matched dates. Selection minimizes MAE, then WAPE and fixed simple-first order. Only the winner and baselines see final scoring. New refits use earlier plus final history solely for future steps. Forecast grains and series are independent. No reconciliation by adding estimates.

## Public A2 source controls

The [independent calculator](../scripts/forecast_reference.py) verified the pinned source, classified all 293 columns and reconstructed 760 observed dates, 5,320 product observations and 56 observed product zeros. From 4 October 2013 to 7 November 2015 there are 765 calendar dates. Missing dates are 25 December 2013 and 24, 25, 26 and 31 December 2014. The weekly calendar has 108 whole Monday-Sunday blocks, 105 fully observed. Three incomplete weeks end on 29 December 2013, 28 December 2014 and 4 January 2015. Boundary fragments are excluded.

| Grain | Initial observed / elapsed | Validation origins inclusive | Validation n per series | Test origin and reserved labels |
|---|---|---|---:|---|
| Daily | 732 / 737 | 10, 17, 24 Oct 2015 | 21 | 31 Oct, then 1-7 Nov 2015 |
| Weekly | 89 / 92 | 12 Jul, 9 Aug, 6 Sep 2015 | 12 | 4 Oct, then 11, 18, 25 Oct and 1 Nov 2015 |

The initial daily site mean was 125.08 servings, median 118.5 and population standard deviation 42.65. The linear slope was -0.0115 servings per elapsed day. Correlations at lags 1, 7, 28 and 365 were 0.021, 0.640, 0.595 and 0.013. Twelve observations exceeded three standard deviations from the mean and were retained. Weekly lag-four correlation was 0.240. This motivates testing short seasonal baselines and avoiding a strong annual assumption. Calendar gaps and outliers do not establish causes.

### Validation MAE in servings

The first four columns of errors matched independent arithmetic within 1e-9 for all 16 series. SES columns are independently computed level recurrences, verified against Statsmodels on Windows. Zeros refer to observed labels across the covered history. Mean, median, SD and seasonal correlation describe initial training observations. Statistics never choose the winner using final targets.

| Grain | Series | Zeros | Last | Seasonal | Mean model | Moving | SES .2 | SES .6 | Mean | Median | SD | Corr |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| day | CALAMARI | 32 | 1.81 | 2.429 | 1.564 | 1.381 | 1.349 | 1.503 | 4.31 | 4.0 | 2.88 | 0.257 |
| day | FISCH | 21 | 3.333 | 2.095 | 1.552 | 1.565 | 1.736 | 2.612 | 4.72 | 4.0 | 2.76 | 0.197 |
| day | GARNELEN | 1 | 8.476 | 4.333 | 3.407 | 3.599 | 3.778 | 6.026 | 10.06 | 10.0 | 4.63 | 0.285 |
| day | HAEHNCHEN | 1 | 26.81 | 10.857 | 10.209 | 9.796 | 10.813 | 19.062 | 30.05 | 28.0 | 11.78 | 0.489 |
| day | KOEFTE | 0 | 18.81 | 10.333 | 9.889 | 9.231 | 10.527 | 15.729 | 21.76 | 21.0 | 9.06 | 0.455 |
| day | LAMM | 1 | 17.381 | 10.19 | 6.845 | 6.844 | 8.062 | 13.037 | 31.7 | 30.0 | 12.63 | 0.54 |
| day | STEAK | 0 | 21.429 | 8.476 | 10.57 | 9.796 | 10.727 | 15.487 | 22.48 | 21.0 | 9.84 | 0.528 |
| day | site | 0 | 90.619 | 28.714 | 29.41 | 32.592 | 38.047 | 66.51 | 125.08 | 118.5 | 42.65 | 0.64 |
| week | CALAMARI | 0 | 5.833 | 4.25 | 7.438 | 4.292 | 4.496 | 5.067 | 30.89 | 30.0 | 6.74 | 0.157 |
| week | FISCH | 0 | 11.833 | 8.833 | 7.818 | 7.625 | 7.095 | 9.55 | 33.9 | 34.0 | 7.87 | 0.068 |
| week | GARNELEN | 0 | 13.667 | 14.25 | 13.09 | 14.708 | 14.423 | 12.948 | 71.19 | 70.0 | 12.74 | 0.236 |
| week | HAEHNCHEN | 0 | 24.083 | 36 | 18.404 | 18.5 | 18.286 | 22.16 | 210.9 | 212.0 | 29.66 | 0.245 |
| week | KOEFTE | 0 | 39 | 38.75 | 26.382 | 33.417 | 30.36 | 33.602 | 150.69 | 156.0 | 22.21 | 0.121 |
| week | LAMM | 0 | 29.583 | 35.75 | 20.724 | 24.375 | 21.543 | 29.27 | 221.08 | 220.0 | 33.63 | 0.385 |
| week | STEAK | 0 | 14.25 | 19.583 | 35.693 | 16.25 | 14.222 | 15.971 | 161.28 | 160.0 | 28.92 | 0.363 |
| week | site | 0 | 51.417 | 72.917 | 52.283 | 40.417 | 40.881 | 52.617 | 879.92 | 875.0 | 96.97 | 0.24 |

Equal-weight product macro MAE excludes the site total to avoid counting the same activity twice. In column order from last through SES .6, daily errors were 14.007, 6.959, 6.291, 6.030, 6.713 and 10.494 over seven products with 21 scored dates each. Weekly errors were 19.750, 22.488, 18.507, 17.024, 15.775 and 18.367 over seven products with 12 dates each.

| Site and baseline | MAE | RMSE | Bias | WAPE % | MASE |
|---|---:|---:|---:|---:|---:|
| Daily last | 90.619 | 98.645 | -82.333 | 65.350 | 3.413 |
| Daily seasonal | 28.714 | 34.515 | -1.190 | 20.707 | 1.081 |
| Daily mean | 29.410 | 44.729 | 13.410 | 21.210 | 1.108 |
| Daily moving | 32.592 | 43.877 | -1.190 | 23.504 | 1.227 |
| Weekly last | 51.417 | 63.430 | 41.917 | 6.171 | 0.545 |
| Weekly seasonal | 72.917 | 102.729 | 4.583 | 8.751 | 0.775 |
| Weekly mean | 52.283 | 64.140 | -44.765 | 6.275 | 0.554 |
| Weekly moving | 40.417 | 46.996 | 4.583 | 4.851 | 0.428 |

Among these four baselines, seasonal was best for daily site volume. MAE for leads one through seven was 49.000, 20.667, 26.000, 19.667, 16.667, 14.667 and 54.333. The weekly moving mean led with 32.667, 53.333, 57.000 and 18.667. Each lead has just three validation observations. No calibrated uncertainty interval is supported. The host subsequently scored the reserved block as reported above. These comparisons establish no predictive accuracy for Chinar.

## Simulated B-full source controls

The checksum-verified scenario covers 1 January 2024 to 31 December 2025. Source inspection found 2,187 complete outlet-days, six closed outlet-days, 64,509 completed orders and 2,755 posted line keys with no late credits on completed lines. Independent line extensions in integer paise used quantity times price less allocated discount and posted credits. Sales tax is excluded. These are historical simulated totals.

| Outlet | Fulfilled portions | K03 INR |
|---|---:|---:|
| 1 | 84,491 | 10,222,905.93 |
| 2 | 92,871 | 11,355,949.19 |
| 3 | 97,570 | 12,097,048.44 |

The host checks these series by day before comparison. Daily initial training spans 703 periods through 3 December 2025. The next validation origins are 10 and 17 December. The 24 December origin precedes seven test days. Weekly training spans 88 complete weeks through 7 September 2025. Next validation origins are 5 October and 2 November. The 30 November origin precedes four test weeks ending 28 December. The final three days do not form a full week.

All 64 ordinary outlet 1 dishes sold on 168-661 initial training dates. Sixty-two reached 25% daily activity. The remaining two receive baselines only. Weekly activity ranged from 74 to 88 periods, so all 64 clear that activity test. This is source eligibility evidence only. The host verified 140 simulated series, including the six outlet-grain pairs each for revenue and volume. Other outlets' dish experiments are outside this sample. See the separate simulated scores above.

H03 models mature daily or weekly net history directly. No assumed prices or future credits enter as features. H04 uses all daily ordinary menu estimates, effective yield and unit relationships and separate event reservations. Tests converted 2.5 portions at 80 g per four portions to 50 g. Lead requirements of 10 and 11 with safety 7 gave a threshold of 28. Position 15 and pack size 10 required two packs. These are deterministic test controls. The host results above include refit and planning examples.

## Registry, security and lifecycle

[Migration 0004](DATABASE_SCHEMA.md#revision-0004_forecasts) adds forced RLS, append-only runtime access, scoped keys, revision checks and a unique completed fingerprint. [Forecast reads](API_SPEC.md#forecast-reads) use the shared operator and dataset authorization. [Security boundaries](SECURITY_AND_PRIVACY.md#forecast-access) exclude executable model files. The environment, input, release identity, configuration, validation evidence, separate refit ID, run dates and estimates support replay and historical review. No claim of bitwise portability across dependency versions.

The [disposable scenario](../backend/tests/test_forecast_db.py) uses a temporary generated 126-day calendar. It covers a failed fit without predictions, concurrent duplicate training, isolation, deletion denial, API restart, a supplier command advancing only the test workspace revision, stale rejection, historical lookup and explicit regeneration. The change tests conservative invalidation without assuming a numerical change. The two test manifests verified locally. The first attempt stopped before database setup. The Windows run subsequently passed. No mutation tests against development data.

## Earlier restricted environment and reproduction commands

Windows Python 3.12.10, FastAPI 0.141.1, SQLAlchemy 2.0.45, Psycopg 3.3.2, Alembic 1.17.2 and Ruff 0.14.10. Development endpoints remain loopback 5433, 8001 and 3001. [Requirements](../backend/requirements-forecast.txt) request NumPy 2.2.6, SciPy 1.15.3 and pandas 2.2.3 for the CPU numerical stack, Statsmodels 0.14.5 for smoothing and scikit-learn 1.6.1 for regression trees. Wheels could not be obtained here. Version compatibility and performance must be demonstrated on the host.

| Check | Result |
|---|---|
| docker compose config --quiet | Exit 0. Service inspection denied access to Docker Desktop's named pipe |
| python -m scripts.api_data | Connection timeout on loopback port 5433. Live state unknown |
| Binary-only package installation | Failed resolving NumPy from the restricted package source. No new packages installed |
| python -m pip check | Exit 0 for existing packages only |
| python -m ruff check . ../scripts from backend | Exit 0 after formatting and import ordering |
| python -m alembic heads and upgrade head --sql | Exit 0, one head 0004_forecasts. Frozen metadata, forced policy and reverse SQL tests passed. Live upgrade, downgrade, re-upgrade and drift pending |
| python -m pytest -q tests/test_forecasting.py --tb=short | Initial run 10 passed, one failed on absent Statsmodels. The later Windows run resolved the missing dependency |
| python -m pytest -q tests/test_forecasting.py tests/test_schema.py -k "not test_fitted_models" | 12 passed, one deselected. Overlaps regression totals |
| python -m pytest -q tests/test_forecast_db.py | Targeted lifecycle blocked by database access. No live assertion counted |
| python -m pytest -q --tb=short -k "not integration and not test_fitted_models or test_public_fixture_validation" | Exit 0, 208 passed, 50 deselected, one existing Starlette warning, 17.25 s. 258 collected, including 12 new tests, 10 new local passes |
| python -m scripts.forecast_reference | Exit 0. All 64 baseline MAE comparisons matched. No holdout score computed |
| OpenAPI and CLI | Version 0.8.0, 75 paths, 77 operations and 155 schemas. Six protected GETs. A local response serialization check with an isolated sparse fixture returned two requested values and retained the stored seven-day horizon. CLI help and Windows PowerShell 5.1 syntax passed |
| npm.cmd --prefix frontend run lint, typecheck, test and build | Passed, six tests. Live Chrome, stack readiness and forecast HTTP pending |

At the earlier restricted checkpoint there were no live fit, inference, persistence, HTTP or planning timings. The completed Windows measurements supersede that checkpoint. Peak memory, sustained capacity and production performance remain unverified. Timers cover extraction, window preparation, fit, prediction, backtesting, persistence and HTTP. Feature time is included in tree fit time. Reused evaluations retain original timing. Host console output reports per-series and grouped results including model failures and horizons. No standalone binary artifact size. The Windows procedure checks repeated and concurrent requests, including both sources with Full. No claim about the absence of 503s.

[Exact Windows commands](TESTING.md#forecast-verification) cover source inspection, profile, baseline replay, comparison, training, generation, storage, lifecycle and host verification. The primary procedure is below. Use the existing chinar_owner password only at the local migration prompt. The full source controls also require the existing generated B-full files.

```powershell
Set-Location D:\Projects\chinar-hospitality-intelligence
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\verify_forecasting.ps1 -Install -Upgrade -Full
```

## Acceptance checklist

[Requirement mapping](TRACEABILITY.md) records H05 as verified. Multi-phase obligations remain partial for downstream delivery. Restrictions and deferred production checks are identified separately.

| # | Check | Requirements | Evidence or gate |
|---:|---|---|---|
| 1 | Actual forecasting requirements are reviewed. | H01-H07 | Reviewed against strategy and contracts |
| 2 | Forecasting implementation matrix is documented. | H01-H07 | Documented in the forecast guide |
| 3 | Persistent dataset state is verified. | I07 N06 | Five active scopes and committed receipts checked |
| 4 | Forecasting architecture is implemented. | H01 H07 N04 | Implemented in the modular backend |
| 5 | Forecast target definitions are correct. | H01 H03 | A2 histories and B-full daily totals reconciled |
| 6 | Dataset-specific capabilities are enforced. | H01 H03 | Local and HTTP restrictions passed |
| 7 | Historical demand extraction is verified. | H01 H02 | PostgreSQL and source comparisons passed |
| 8 | Time-series grain is consistent. | H01 | Calendar and grain tests passed |
| 9 | Missing observations remain distinct from observed zero demand. | H01 | Gaps, closure and zero controls passed |
| 10 | Exploratory analysis uses actual observations. | H01 H02 | A2 and simulated source profiles measured |
| 11 | Chronological training and validation splits are implemented. | H05 | Split and minimum history tests passed |
| 12 | Final held-out test data is protected from model selection. | H05 | Mutation checks passed. Selection frozen before scoring |
| 13 | Lag features are leakage-safe. | H05 | Manual lag vector passed |
| 14 | Rolling features are leakage-safe. | H05 | Window excludes target, manual vector passed |
| 15 | Preprocessing uses training-only information. | H05 | Training-prefix construction reviewed |
| 16 | Future feature availability is verified. | H05 | 293 headers classified, future covariates excluded |
| 17 | Multi-step inference does not use future actual demand. | H05 | Fitted recursive checks passed |
| 18 | Meaningful baseline models are implemented. | H05 | Four baselines reconciled |
| 19 | Suitable statistical forecasting is evaluated. | H05 | Both smoothing recurrences matched A2 controls |
| 20 | Genuine machine learning model fitting is implemented. | H05 | Both regression tree depths fitted |
| 21 | Hyperparameter selection is temporally valid. | H05 | Frozen grid and selection reviewed |
| 22 | Rolling-origin backtesting is implemented. | H05 | Three validation folds exercised on baselines |
| 23 | MAE calculations are verified. | H06 | Hand control passed |
| 24 | RMSE calculations are verified. | H06 | Hand control passed |
| 25 | WAPE calculations and denominator handling are verified. | H06 | Hand and zero tests passed |
| 26 | Forecast bias is evaluated. | H06 | Signed error and A2 values checked |
| 27 | Candidate models are compared fairly against baselines. | H05 | Matched validation blocks completed |
| 28 | Model selection uses actual validation evidence. | H05 | 156 validation selections checked |
| 29 | Final held-out test results are reported honestly. | H05 H06 | Final scores and baseline losses reported above |
| 30 | Forecast uncertainty is justified or explicitly unavailable. | H06 | Explicit insufficient calibration restriction |
| 31 | Future forecasts are genuinely generated. | H01 H02 | 156 new runs with refit and replay |
| 32 | Supported forecast horizons work. | H01 | Daily and weekly stored horizons verified |
| 33 | Insufficient-history and model-failure handling work. | H02 H05 | Short histories, sparse series and failed fit verified |
| 34 | Forecast hierarchy semantics are documented. | H01 H02 | Independent grains and coverage documented |
| 35 | Revenue projections respect verified financial inputs. | H03 G03 | Net daily totals reconciled and both grains scored |
| 36 | Ingredient demand projections use authoritative recipes. | H04 C04 | All 64 sampled dishes covered for seven days |
| 37 | Missing recipes and incompatible units are handled correctly. | H04 C04 | Missing and incompatible inputs tested |
| 38 | Forecast-assisted inventory planning is transparent. | H04 C05 | 104 simulated materials, pack control checked |
| 39 | Forecast planning does not mutate inventory. | H04 D04 | Read-only planning and state checks passed |
| 40 | Model registry is implemented. | H07 | Live scoped registration passed |
| 41 | Model artifact handling is secure where applicable. | H07 N07 | Reconstruction strategy, no executable artifacts |
| 42 | Forecast persistence works. | H07 | Persistence and restart passed |
| 43 | Historical forecast runs remain traceable. | H07 | Historical lookup after restart and retraining passed |
| 44 | Dataset revision tracking is correct. | H07 I08 | Disposable revision advanced, reference unchanged |
| 45 | Forecast invalidation is verified. | H07 I08 | Stale rejection and explicit retraining passed |
| 46 | Training and forecast failure states are handled correctly. | H07 | Failed fit produced no forecast, concurrent reuse passed |
| 47 | Dataset isolation and authorization are preserved. | N03 N07 | Bearer, scoped reads and database isolation passed |
| 48 | Immutable reference source records remain protected. | I07 N07 | Reference regression passed, revision 1 retained |
| 49 | Training and inference are reproducible. | H07 N06 | Pinned environment and refit replay passed |
| 50 | Independent forecasting calculations reconcile. | H04 H06 | Hand, public and simulated controls reconciled |
| 51 | Real-world A2 evaluation is completed. | H01 H02 | 16 A2 series evaluated |
| 52 | Approved B-full simulated evaluation is completed. | H01 H03 | 140 B-full series evaluated within declared sample |
| 53 | Real-world and simulated results remain separate. | H01 N03 | Separate source checks and results verified |
| 54 | Dynamic forecast lifecycle behaviour is demonstrated. | H07 | Disposable lifecycle passed |
| 55 | Training and inference performance are measured. | N08 | Fit, prediction and persistence timed. Capacity deferred |
| 56 | Representative live HTTP verification passes. | N08 | Eight mixed reads and sequential checks passed |
| 57 | Forecast API schemas and OpenAPI documentation are accurate. | N09 | OpenAPI and live response checks passed |
| 58 | New automated tests and existing regression checks pass. | N08 | 258 backend, six frontend and Chrome passed |
| 59 | CI includes appropriate bounded ML verification. | N08 | Bounded CI checks configured, remote execution pending |
| 60 | Windows training and verification procedures are reproducible. | N06 | PowerShell 5.1 full run passed |
| 61 | Documentation and requirement traceability are updated. | N01 N09 | Updated matrix and partial traceability |
| 62 | Restricted data and generated artifacts are excluded from publication. | N07 | Working files reviewed, no publication |
| 63 | No later-phase functionality has started. | N01 | Phase 08 only |

## File inventory and decision

Read-only Git review on main shows 20 modified paths and 19 new paths. The index is empty. Both Git whitespace checks passed. Git reported line-ending normalization warnings. All 320 local Markdown references resolved, 63 numbered checklist rows were verified and no sensitive-pattern or extra whitespace hits appeared in the reviewed set.

- Modified root and CI files include README.md and .github/workflows/ci.yml. The workflow installs forecast requirements and requires both bounded new model tests. No production data in CI.
- Modified backend files include app/etl/storage.py, app/main.py, app/models/__init__.py, tests/test_schema.py and tests/test_storage.py. Updated scripts/api_data.py.
- Modified docs include API_SPEC, ARCHITECTURE, DATABASE_SCHEMA, DATASET_STRATEGY, DATA_DICTIONARY, DECISIONS, KPI_DEFINITIONS, ML_STRATEGY, PHASE_STATUS, SECURITY_AND_PRIVACY, TESTING and TRACEABILITY.
- New backend files include alembic/versions/0004_forecasts.py and its SQL companion, requirements-forecast.txt, app/models/forecast.py, app/forecast modules __init__, series, extract, models, evaluation, registry, router and supply, plus tests/test_forecasting.py and tests/test_forecast_db.py.
- New scripts include forecast_reference.py, forecasting.py and verify_forecasting.ps1. New documentation includes FORECASTING.md and this record.

No source datasets, generated workspaces, private evidence, trained binaries, secret files, uploads, dependencies or builds belong in this set. No Git staging, commit, push, remote CI assertion or later phase. Approved subject is **Add demand forecasting and model evaluation**. Manual publication and matching remote CI remain pending.

## Final publication review

Read-only Git inspection confirmed main and live origin/main at 3347247a4fae2a1c67edb4c5634b57a534d185eb. The 39-file scope is unchanged. The Windows runtime and lock fingerprints match the current forecasting package and dependency overlay. No implementation, schema, test or dependency change was needed after successful verification. The prior full run remains the technical evidence.

Independent recount of the 156 run summaries confirms 88 baseline selections, 22 statistical smoothing selections and 46 fitted regression-tree selections. The two A2 site trees won validation and lost the final comparison to simpler baselines. Do not interpret 100 minus WAPE as accuracy. The final holdout remains a historical assessment; future improvements must freeze a new chronological protocol and use appropriately protected evaluation data. The public serving series does not establish predictive accuracy on Chinar operations. All simulated estimates retain their separate scope and unit. No calibrated interval is available.

- Phase 10: expose observed, predicted and simulated labels, model family, forecast origin, evaluation training cutoff, selected horizon, validation and held-out metrics, revision and stale status. Distinguish forecast origin from evaluation cutoffs. Show unavailable interval reasons and avoid presenting high-error scenarios as operational guarantees. Check ingredient and reorder planning latency in representative dashboard journeys. Preserve the earlier inventory and reorder latency concerns.
- Phase 12: verify leakage, reproducibility, permissions, revision invalidation, historical lookup, immutable references, concurrent access, failure and recovery, end-to-end reconciliation and sustained workloads. Monitor PostgreSQL temporary disk use, slow full inventory/reorder and planning queries, the earlier unexplained intermittent 503 and the Starlette deprecation warning. Document any evidence-based fixes, then complete the independent audit before deployment. No speculative model or infrastructure change.

The 63 checklist entries cover implemented and tested backend functionality, verified restrictions, explicit unavailable capabilities, and later verification obligations. They do not close dashboard, reporting, production capacity, customer intelligence or deployment requirements. The user alone stages, commits and pushes.
