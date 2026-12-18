# Project specification

**AI-Powered Sales, Revenue, Inventory & Business Intelligence System for Restaurant & Catering Services**

Chinar Intelligence · Chinar Hospitality and Catering Services · Data Analytics Intern

The internship has concluded. The audience is an independent college reviewer. The deliverable will be a reproducible end-to-end application. Commercial rollout, company endorsement, access to private company books and any claim of business impact are outside scope.

## Confirmed requirements

The [matrix](TRACEABILITY.md) assigns one ID to each verifiable requirement. A through J follow the brief. N covers cross-cutting constraints. The user requires all ten areas, with individual results conditional on source evidence.

| Area | Reviewer question | Required behaviour |
|---|---|---|
| A · Overview | What changed for the selected business? | Date and segment filters control revenue, orders, ticket size, costs, profit and waste. Insights identify the measure, comparison and evidence. |
| B · Sales | Which products and periods drive sales? | Day through year trends, category and dish ranking, restaurant versus catering, growth, peaks and separate concessions where available. |
| C · Inventory | What can we serve and when should we buy? | Maintain ingredients, suppliers and recipes. Reconcile receipts, issues, waste and adjustments to valued stock, expiry and replenishment. |
| D · Catering | Was an event profitable? | Track booking, type, planned and actual guests, recipe plan, billed lines, direct costs and per-guest economics. |
| E · Waste | What was discarded and why? | Separate raw losses from prepared waste, track preparation and serving, value losses and produce evidence-based suggestions. |
| F · Customers | Who returns and what do they buy? | Identity coverage, spending, frequency, repeats, preferences, RFM and validated segments. |
| G · Profit | How much of revenue remains? | Net sales, food COGS, margin, expenses, operating result and dish and event economics with completeness checks. |
| H · Forecasts | What demand and ingredients should we expect? | Daily and weekly demand and revenue, eligible dishes, recipe conversion, baselines and dated out-of-sample errors. |
| I · Data management | Can new input change results safely? | CSV and Excel preview, validation, duplicate resolution, atomic import, history and provenance. |
| J · Reports | Can another person reproduce a number? | Interactive views, downloadable business report, analytical exports and repeatable Power BI workflow. |

## Proposed user journeys and release test

1. An operator selects a source release, reviews its coverage and previews a batch. Invalid rows show precise reasons. A successful commit survives restart. Replaying the same records leaves totals unchanged.
2. A reviewer selects a period and segment, traces a KPI to a source line and reconciles the same filter and revision across API, browser, export and Power BI. Unsupported calculations display a reason.
3. In simulation an operator plans a booking, receives stock, prepares food and records consumption and loss. The reviewer reconciles movement, waste and profitability without duplicated costs.
4. A reviewer inspects model origins, baseline errors and a dated prediction. New data invalidates the current prediction until a compatible run succeeds.

Proposed defaults cover one operator and a read-only reviewer on one laptop, one active release per request, offline local demonstration and English labels. A selected release may have multiple revisions. Dataset A is for public evidence and B for controlled operating scenarios. No fixed accuracy target, user-count target or cloud commitment was supplied. Open decisions and owners are in [decisions](DECISIONS.md).

## Authority

The project brief establishes scope and the approval boundary. The matrix governs coverage, the dictionary governs representation and the KPI document governs calculations. All implementation choices below that level are proposed baselines until tested. Reconcile conflicting evidence before changing a definition. A missing source field disables its dependent calculation for that scope. It does not remove the project requirement.
