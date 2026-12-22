"use client";

import { useState } from "react";
import { format, formatShortDate, label, simulated, type Page, type Row } from "../lib/dashboard";
import {
  CohortHeatmap,
  ForecastSeriesChart,
  GroupedBarComparison,
  HorizontalRankBars,
  type Point,
} from "./charts";
import { Facts, Lookup, Read, Select, Table, Tabs, useWorkspace, Warnings } from "./ui";

type Forecast = {
  run: (Row & { id: number; model: string; status: string; unit: string }) | null;
  evidence: Record<string, Record<string, { scores?: Row }>> | null;
  predictions: Point[];
  reason: string | null;
  assumptions: string[];
  generated_at: string;
  uncertainty: string;
};

export function ForecastResult({ data: d }: { data: Forecast }) {
  if (!d.run) {
    return (
      <div className="notice-banner" role="status">
        Forecast unavailable · {label(d.reason || "NO_RUN")}
      </div>
    );
  }
  const current = d.run.status === "current";
  const evalRows = ["validation", "test"].flatMap((split) =>
    Object.entries(d.evidence?.[split] || {}).map(([model, result]) => ({
      split: label(split),
      model: label(model),
      mae: result.scores?.mae,
      rmse: result.scores?.rmse,
      wape_pct: result.scores?.wape,
    })),
  );

  const chartCompare = Object.keys(d.evidence?.validation || {}).map((model) => ({
    label: label(model),
    validation_mae: Number(d.evidence?.validation?.[model]?.scores?.mae ?? 0),
    test_mae: Number(d.evidence?.test?.[model]?.scores?.mae ?? 0),
  }));

  return (
    <article className="forecast-article">
      <div className="card-header-row">
        <div>
          <span className="card-eyebrow">
            {current ? "Active Model" : "Historical Model"} · Run #{d.run.id}
          </span>
          <h2>{label(d.run.model)}</h2>
        </div>
        <div className="inline-filters">
          <span className="pill-badge neutral">
            Origin {formatShortDate(String(d.run.origin || ""))}
          </span>
          <span className={`pill-badge ${current ? "sage" : "amber"}`}>{label(d.run.status)}</span>
        </div>
      </div>

      {d.reason && <Warnings items={[d.reason]} />}

      {d.predictions.length > 0 && (
        <ForecastSeriesChart
          future
          title={current ? "Projected Horizon" : `Historical Prediction (${label(d.run.status)})`}
          points={d.predictions}
          unit={d.run.unit}
        />
      )}

      <Warnings items={d.assumptions} />

      {chartCompare.length > 0 && (
        <div className="divider-top">
          <h3 className="subhead">Candidate Model Error Comparison (MAE — lower is better)</h3>
          <GroupedBarComparison
            data={chartCompare}
            unit={d.run.unit}
            series={[
              { key: "validation_mae", name: "Validation MAE", color: "var(--brass)" },
              { key: "test_mae", name: "Held-out Test MAE", color: "var(--wine)" },
            ]}
            height={230}
          />
        </div>
      )}

      <div className="divider-top">
        <h3 className="subhead">Chronological Backtest Scores</h3>
        <Table rows={evalRows} />
      </div>

      <details className="inline-details">
        <summary>Model run metadata</summary>
        <Facts data={d.run} />
      </details>
    </article>
  );
}

function Runs({ customers = false }: { customers?: boolean }) {
  const [before, setBefore] = useState("");
  const [id, setId] = useState("");
  const path = customers ? "customers/segments/history" : "model-runs";
  return (
    <Read<Page & { runs: Row[] }> path={path} params={{ before, limit: 30 }}>
      {(data) => {
        const rows = customers ? data.runs : data.items;
        return (
          <>
            <Table rows={rows} select={(r) => setId(String(r.id))} hiddenColumns={["version"]} />
            {(before || rows.length === 30) && (
              <div className="pager-buttons">
                {before && (
                  <button
                    type="button"
                    className="btn-secondary btn-sm"
                    onClick={() => {
                      setBefore("");
                      setId("");
                    }}
                  >
                    Newest runs
                  </button>
                )}
                {rows.length === 30 && (
                  <button
                    type="button"
                    className="btn-secondary btn-sm"
                    onClick={() => {
                      setBefore(String(rows.at(-1)?.id));
                      setId("");
                    }}
                  >
                    Older runs
                  </button>
                )}
              </div>
            )}
            {id &&
              (customers ? (
                <Read<Segments> path={`${path}/${id}`}>{(d) => <Profiles data={d} />}</Read>
              ) : (
                <Read<Forecast> path={`${path}/${id}`}>{(d) => <ForecastResult data={d} />}</Read>
              ))}
          </>
        );
      }}
    </Read>
  );
}

export function Forecasts() {
  const { client } = useWorkspace();
  const sim = simulated(client.scope);
  const [tab, setTab] = useState("series");
  const [outlet_id, setOutlet] = useState("1");
  const [target, setTarget] = useState("demand");
  const [grain, setGrain] = useState("day");
  const [dish, setDish] = useState("");
  const [segment, setSegment] = useState("");
  const [planning, setPlanning] = useState(false);

  const params = {
    target,
    grain,
    outlet_id,
    dish_id: target === "demand" ? dish : "",
    segment: target === "demand" ? segment : "",
  };

  return (
    <div className="module-stack">
      <Tabs
        values={["series", "run history", ...(sim ? ["ingredients"] : [])]}
        value={tab}
        change={setTab}
        labels={{ series: "Demand & Revenue Forecast", "run history": "Run Registry", ingredients: "Ingredient Planning" }}
      />

      {tab === "run history" ? (
        <section className="surface-card">
          <h2>Stored Model Runs</h2>
          <Runs />
        </section>
      ) : (
        <>
          <section className="surface-card">
            <Read<{ restrictions: string[]; targets: string[]; horizons: Record<string, number> }>
              path="forecasts/capabilities"
            >
              {(d) => (
                <>
                  <div className="inline-filters">
                    <Lookup required name="outlet" value={outlet_id} onChange={setOutlet} />
                    {tab === "series" && (
                      <>
                        <Select
                          title="Target"
                          value={target}
                          options={d.targets.filter((t) => t !== "ingredients")}
                          onChange={setTarget}
                        />
                        <Select
                          title="Horizon grain"
                          value={grain}
                          options={Object.keys(d.horizons)}
                          onChange={setGrain}
                        />
                        {target === "demand" && (
                          <Lookup name="dish" value={dish} onChange={setDish} />
                        )}
                        {sim && target === "demand" && (
                          <Select
                            title="Segment"
                            value={segment}
                            options={["", "restaurant", "catering"]}
                            onChange={setSegment}
                          />
                        )}
                      </>
                    )}
                  </div>
                  <Warnings items={d.restrictions} />
                </>
              )}
            </Read>
          </section>

          {!outlet_id ? (
            <section className="surface-card">
              <p className="empty-state">Select a kitchen above to load forecast series.</p>
            </section>
          ) : tab === "series" ? (
            <div className="overview-split">
              <section className="surface-card">
                <Read<Forecast> path="forecasts" params={params}>
                  {(d) => <ForecastResult data={d} />}
                </Read>
              </section>
              <section className="surface-card">
                <Read<{ points: Point[]; unit: string; eligibility: string; profile: Row }>
                  path="forecasts/history"
                  params={params}
                >
                  {(d) => (
                    <>
                      <ForecastSeriesChart
                        title="Historical Series"
                        points={d.points.slice(-60)}
                        unit={d.unit}
                      />
                      <p className="muted">Eligibility: {label(d.eligibility)}</p>
                      <details className="inline-details">
                        <summary>Coverage profile</summary>
                        <Facts data={d.profile} />
                      </details>
                    </>
                  )}
                </Read>
              </section>
            </div>
          ) : (
            <section className="surface-card">
              <div className="card-header-row">
                <h2>Projected Kitchen Ingredient Requirements</h2>
                <label className="checkbox-control">
                  <input
                    type="checkbox"
                    checked={planning}
                    onChange={(e) => setPlanning(e.target.checked)}
                  />
                  Include supplier reorder advice
                </label>
              </div>
              <Read<{ days: Row[]; suggestions: Row[]; label: string; model_ids: number[] }>
                path="forecasts/ingredients"
                params={{ outlet_id, planning: String(planning) }}
              >
                {(d) => (
                  <>
                    <p className="muted">{label(d.label)}</p>
                    <Table rows={d.days} />
                    {planning && (
                      <div className="divider-top">
                        <h3 className="subhead">Suggested Pack Orders</h3>
                        <Table rows={d.suggestions} />
                      </div>
                    )}
                  </>
                )}
              </Read>
            </section>
          )}
        </>
      )}
    </div>
  );
}

type Segments = {
  runs: (Row & { evidence?: Row & { profiles?: Row[]; candidates?: Row[] } })[];
  reason?: string;
};

export function Profiles({ data }: { data: Segments }) {
  return (
    <>
      {data.reason && <Warnings items={[data.reason]} />}
      {data.runs.map((r) => {
        const profiles = r.evidence?.profiles || [];
        const candidates = r.evidence?.candidates || [];
        return (
          <article key={String(r.id)} className="forecast-article">
            <div className="card-header-row">
              <div>
                <span className="card-eyebrow">Segmentation Run #{String(r.id)}</span>
                <h2>{label(String(r.outcome))}</h2>
                <p className="muted">
                  Window {formatShortDate(String(r.start))} – {formatShortDate(String(r.end))}
                </p>
              </div>
              <span className={`pill-badge ${r.status === "current" ? "sage" : "amber"}`}>
                {label(String(r.status))}
              </span>
            </div>

            {profiles.length > 0 && (
              <div className="overview-split">
                <div>
                  <h3 className="subhead">Customer Distribution by Segment</h3>
                  <HorizontalRankBars
                    unit="customers"
                    color="var(--wine)"
                    rows={profiles.map((p) => ({
                      name: `${String(p.label)} (Cluster ${String(p.cluster)})`,
                      value: String(p.count),
                      meta: format(p.revenue, "INR"),
                    }))}
                  />
                </div>
                <div>
                  <h3 className="subhead">Segment Profiles</h3>
                  <Table
                    rows={profiles.map((p) => {
                      const meanArr = Array.isArray(p.mean) ? p.mean : [];
                      return {
                        cluster: `Cluster ${String(p.cluster)}`,
                        profile: label(String(p.label ?? "")),
                        customers: p.count,
                        share_pct: p.share_pct,
                        revenue: p.revenue,
                        aov: p.aov,
                        avg_recency_days: meanArr[0] != null ? format(meanArr[0], "days") : "Unavailable",
                        avg_orders: meanArr[1] != null ? format(meanArr[1], "") : "Unavailable",
                        action: String(p.recommendation ?? ""),
                      };
                    })}
                  />
                </div>
              </div>
            )}

            {candidates.length > 0 && (
              <div className="divider-top">
                <h3 className="subhead">Cluster Separation &amp; Stability Diagnostics</h3>
                <Table
                  rows={candidates.map((cand) => {
                    const sizes = Array.isArray(cand.sizes) ? cand.sizes.join(" / ") : String(cand.sizes ?? "");
                    return {
                      k: cand.k,
                      cluster_sizes: sizes,
                      ari: cand.ari,
                      silhouette: cand.silhouette,
                      davies_bouldin: cand.davies_bouldin,
                      calinski_harabasz: cand.calinski_harabasz,
                      inertia: cand.inertia,
                      status: cand.reason ? label(String(cand.reason)) : "Eligible",
                    };
                  })}
                />
              </div>
            )}
          </article>
        );
      })}
    </>
  );
}

type Audience = {
  totals: Row | null;
  buyers: Row[];
  cohorts: Array<{
    cohort: string;
    month: string;
    initial: number;
    buyers: number;
    retention_pct: string | null;
    complete: boolean;
  }>;
  reason: string | null;
  next_after?: number;
};

export function Customers() {
  const { filters, navigate } = useWorkspace();
  const [tab, setTab] = useState("overview");
  const [after, setAfter] = useState<number>();
  const [buyer, setBuyer] = useState<Row>();

  return (
    <div className="module-stack">
      <div className="module-bar">
        <Tabs
          values={["overview", "rfm", "segments", "run history"]}
          value={tab}
          change={setTab}
          labels={{
            overview: "Retention & Concentration",
            rfm: "RFM Buyer Directory",
            segments: "Customer Segments",
            "run history": "Model History",
          }}
        />
        <button type="button" className="btn-primary btn-sm" onClick={() => navigate("records")}>
          + Add Customer
        </button>
      </div>

      <section className="surface-card">
        {tab === "run history" ? (
          <Runs customers />
        ) : tab === "segments" ? (
          <Read<Segments> path="customers/segments" params={{ end: filters.end }}>
            {(d) => <Profiles data={d} />}
          </Read>
        ) : (
          <Read<Audience>
            path={"customers/" + (tab === "rfm" ? "rfm" : "summary")}
            params={{ ...filters, after: tab === "rfm" ? after : undefined }}
          >
            {(d) => (
              <>
                {d.reason && <Warnings items={[d.reason]} />}
                {tab === "rfm" ? (
                  <>
                    <h2>Recency, Frequency &amp; Monetary Directory</h2>
                    <Table rows={d.buyers} select={setBuyer} />
                    {(after || d.next_after) && (
                      <div className="pager-buttons">
                        {after && (
                          <button
                            type="button"
                            className="btn-secondary btn-sm"
                            onClick={() => {
                              setAfter(undefined);
                              setBuyer(undefined);
                            }}
                          >
                            First buyers
                          </button>
                        )}
                        {d.next_after && (
                          <button
                            type="button"
                            className="btn-secondary btn-sm"
                            onClick={() => {
                              setAfter(d.next_after);
                              setBuyer(undefined);
                            }}
                          >
                            Next buyers
                          </button>
                        )}
                      </div>
                    )}
                    {buyer && (
                      <div className="detail-drawer">
                        <div className="card-header-row">
                          <h3>Customer #{String(buyer.customer_id)} Preferences</h3>
                          <button type="button" className="btn-ghost btn-sm" onClick={() => setBuyer(undefined)}>
                            Close
                          </button>
                        </div>
                        <Facts data={buyer} />
                      </div>
                    )}
                  </>
                ) : (
                  <>
                    {d.totals && (
                      <>
                        <div className="metrics-row">
                          <div className="metric-tile">
                            <span className="metric-label">Active Buyers</span>
                            <strong className="metric-value tabular">{format(d.totals.active, "customers")}</strong>
                          </div>
                          <div className="metric-tile">
                            <span className="metric-label">Repeat Buyer Rate</span>
                            <strong className="metric-value tabular">{format(d.totals.repeat_pct, "%")}</strong>
                          </div>
                          <div className="metric-tile">
                            <span className="metric-label">Identified Revenue</span>
                            <strong className="metric-value tabular">{format(d.totals.identified_revenue, "INR")}</strong>
                          </div>
                          <div className="metric-tile">
                            <span className="metric-label">Ticket Identity Coverage</span>
                            <strong className="metric-value tabular">{format(d.totals.coverage_pct, "%")}</strong>
                          </div>
                          <div className="metric-tile">
                            <span className="metric-label">Top 20% Revenue Share</span>
                            <strong className="metric-value tabular">{format(d.totals.top_pct, "%")}</strong>
                          </div>
                        </div>
                        <Facts data={d.totals} />
                      </>
                    )}
                    <div className="divider-top">
                      <h3 className="subhead">Monthly Cohort Retention Heatmap</h3>
                      <CohortHeatmap cells={d.cohorts} />
                    </div>
                  </>
                )}
              </>
            )}
          </Read>
        )}
      </section>
    </div>
  );
}
