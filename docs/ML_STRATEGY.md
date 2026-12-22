# Forecasting and customer modelling plan

The [Phase 08 protocol](FORECASTING.md) freezes forecasting thresholds, folds, models and tie-breaking before holdout scoring. [Current evidence](PHASE_08_REPORT.md) separates independent source checks from the completed Windows library fits and database runs. See the [implemented customer protocol](CUSTOMER_INTELLIGENCE.md) and [verified evaluation](PHASE_09_REPORT.md). Keep all training, validation and output within one release, series definition, revision and currency.

## Targets and eligibility

| Task | Target and grain | Gate |
|---|---|---|
| Demand | K29 fulfilled servings per local day and complete Monday–Sunday week, by outlet and optionally dish | Confirm consistent units, closures, missing days and service coverage. Measure fulfilled demand, flag stockouts and avoid claims about unmet demand. |
| Revenue | K03 per day and complete week in one currency | Use only complete monetary history with point-in-time refunds and known availability. No revenue inference from A2. |
| Ingredients | K31 from future dish portions and recipe versions known at origin | Require mapped dishes, units and yields. Label partial coverage and withhold incomplete totals. These are derived estimates. |
| Customers | K17–K19 per identified customer in a fixed trailing window | No inferred identities or anonymous pseudo-customer. Report selection coverage. |

Start with daily horizons 1–7 and weekly horizons 1–4, evaluated separately. Require at least 84 complete training days or 26 complete training weeks **before** the first validation origin. Require three full validation blocks plus one disjoint final block after that minimum. For a dish also require positive activity in at least one quarter of the initial training periods. Log eligibility and exclusions. Sparse series may use an explicitly labelled baseline if evaluable. Otherwise return unavailable. Do not extrapolate yearly seasonality from a single year.

## Evaluation protocol

1. Freeze source checksum, output grain and business calendar. Split by calendar dates, shared across all series of a pooled experiment. Use the last full horizon as untouched test. Immediately before it use at least three earlier, nonoverlapping horizon blocks for expanding-window validation. At each origin train on past dates only. No shuffled split. See [time-ordered splitting](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html). Construct calendar folds explicitly if rows are irregular.
2. For each historical origin reconstruct what was knowable. Require feature available_at ≤ origin and training labels fully observed by origin. Drop examples whose target window crosses the training boundary. For revenue freeze a documented refund maturity lag, score at that fixed maturity, and include the lag as a gap before validation and test. Exclude immature labels. If availability cannot be reconstructed, disable that experiment. Store score vintage. Do not apply the current restated ledger to past features.
3. Use a full local calendar. Proven closed dates can be zero. Unknown gaps are never imputed as target zero. Skip incomplete evaluation windows with reasons. Recompute weekday, lag and rolling features from prior observations only. Fit imputation, scaling, encoding, outlier rules and feature selection on each training fold. Reject A2 supplied target totals and precomputed flags. No realised future weather, attendance, changes, promotions or bookings unavailable at the origin.
4. Compare last observation and repeat-last-weekday daily predictions, and last-week and trailing-four-week mean weekly predictions. Candidate challengers are Statsmodels exponential smoothing and a small scikit-learn tree regressor with lagged inputs. Use direct horizon models or recursive forecasts fed by predictions only. Clamp negative serving forecasts consistently before scoring. Never use actual intermediate test days in a multi-step prediction.
5. Select lowest validation MAE per target and grain on identical rows, using WAPE then simpler baseline on ties. Freeze model and transformations. Refit on eligible pre-test data and score the test block once, with baselines alongside. Report losses and failures honestly even if test results favour a different method. Any later refit for future dates gets a new run ID. No retuning on the test set.
6. Compute daily and weekly forecasts separately. Label independent weekly forecasts so they cannot be added to daily totals. Use ordinary dish forecasts excluding event orders when adding confirmed event plans. If separation is unsupported, show plans independently. Store assumptions for recipe validity, substitutions and missing coverage.

For actual y and prediction p, error e = y − p. MAE = Σ|e| / n. RMSE = √(Σe² / n). WAPE = 100 × Σ|e| / Σ|y|. MAE and RMSE use target units. No observations means no scores. All-zero actuals disable WAPE. Aggregate from summed components on identical scored rows, never average fold percentages. Report by series, horizon, fold, validation and final test with row counts, exclusions and dates. Avoid pooling currencies or heterogeneous units.

## Customer segmentation

Use a trailing 180 complete days ending at an explicit exclusive as-of boundary. Compute RFM, repeat, preference and ticket measures for the same cohort. Require at least 50 eligible customers and enough distinct feature vectors for candidate counts. If data is inadequate return descriptive measures only. Transform nonnegative skewed inputs with log1p, standardize and compare seeded K-means for k = 2 through min(6, distinct vectors − 1). Discard constant features and stop if fewer than two informative dimensions remain.

Selection checks are minimum cluster size of max(5, 5% rounded up), positive mean silhouette and median adjusted Rand index ≥ 0.70 over ten seeded 80% subsample refits predicting the common evaluation population. Refit preprocessing in each subsample. Choose highest eligible silhouette, then smaller k. Compare profiles and population drift at a later cutoff using the frozen pipeline when history permits. Report diagnostics and limitations. If no candidate passes, publish no cluster assignment. Use descriptive feature summaries with stable run-specific IDs and no sensitive profiling.

## Run evidence

Persist task, seed, code version, dependency lock digest, feature list, hyperparameters, dataset ID and revision, input checksum, cutoff, training time, split boundaries, scoring vintage, model and baseline metrics, artifact digest and failure reasons. Store forecasts separately from observations. Display run age and origin. On revision change mark stale and require fresh evaluation or refit as appropriate. Test feature leakage by modifying future rows and proving earlier features and predictions stay identical under fixed seeds.

## Phase 02 coverage evidence

A2 spans 2013-10-04 through 2015-11-07 with [five unknown dates](../data/evidence/A2.profile.json). Preserve observed zero product counts. Exclude windows with gaps. A1 item-to-receipt and menu coverage fails completeness checks. Do not treat unmatched or repeated observations as true daily demand.

B full covers 731 dates per outlet in 2024–25, including closed 1 May. Daily or complete-week K29 can use fulfilled portions by outlet or dish, with rejected demand flagged. Isolate ordinary service from event plans. B revenue uses K03 after same-day 23:30 credits and day close. No earlier origin knows those credits. Derive calendar effects and lagged history within each fold. Only use plans after booking and decisions after the decision date. Actual attendance, terminal reservations, filled quantities, waste, expenses and realised promotions are unavailable ahead of time. No promotion announcement time is recorded. Avoid row IDs encoding future order. This is a bounded window without carry-in bookings or future service beyond its end. No training, preprocessing fit or scoring occurred.

## Operational input boundary

K23 supplies dated restaurant and catering issues separately. Outlet, coverage, K29 fulfilled demand, rejected dish requests, recipe validity, lead policy, decision dates and K31 portions remain release scoped. At a historical origin admit only information then available. Terminal attendance, receipts, cancellations and later credits cannot become earlier features. Exclude B-work from reference evaluation. Any later artifact must match dataset, revision and cutoff. A changed revision invalidates it. K31 accepts current daily ordinary restaurant dish estimates. Forecasts have no posting authority. The registry stores evaluation evidence and predictions without executable model files.

## Phase 10 B-chinar workspace models

- **Forecasting (`B-chinar-513d6eeeaacf52`)**: `68` scoped forecast runs trained via `scripts/forecasting.py` (`demand/day` total across 3 outlets, `revenue/day` total across 3 outlets, `demand/week` total, `revenue/week` total, plus `28` `demand/day` and `28` `demand/week` restaurant dish series). Evaluated on chronological holdout blocks (`2025-12-01`..`2026-11-30`): outlet daily demand achieved macro MAE `21.24` (`WAPE 32.16%`, `MASE 0.3224`); dish weekly demand achieved macro MAE `4.97` (`WAPE 27.99%`).
- **Customer segmentation (`B-chinar-513d6eeeaacf52`)**: `1` 180-day behavioral `KMeans` run ending `2026-12-01` (`population: 1227`, selected `k = 2`, `ARI = 0.9822`, `silhouette = 0.4357`, `Davies-Bouldin = 0.8677`, `Calinski-Harabasz = 1306.91`). Cluster 0 (`563` guests, `45.88%`) drives `88.14%` of identified spend; Cluster 1 (`664` guests, `54.12%`) represents `11.86%`.
- **Preserved historical evidence**: All `156` historical forecast runs (`16` on `A2`, `140` on `B-full`) and `1` `B-full` segment run (`2,356` assignments) remain untouched and cleanly separated in PostgreSQL.
