"use client";

import { useState } from "react";
import {
  ArrowDownRight,
  ArrowRight,
  ArrowUpRight,
  CalendarClock,
  Layers,
  PackageCheck,
  ReceiptIndianRupee,
  TrendingUp,
  UtensilsCrossed,
} from "lucide-react";
import {
  format,
  formatCompactINR,
  formatShortDate,
  label,
  simulated,
  type ActivityItem,
  type Measure,
  type Period,
  type Report,
  type Row,
} from "../lib/dashboard";
import {
  GroupedBarComparison,
  HorizontalRankBars,
  MenuScatterChart,
  PeakHeatmapGrid,
  ProfitWaterfallChart,
  RevenueAreaChart,
  Sparkline,
} from "./charts";
import { Facts, Lookup, Read, Records, Select, Table, Tabs, useWorkspace, Warnings } from "./ui";

export function Metric({ item }: { item: Measure }) {
  return (
    <div className="metric-tile" title={`${item.id} · ${item.status}`}>
      <span className="metric-label">{label(item.id)}</span>
      <strong className="metric-value tabular">{format(item.value, item.unit)}</strong>
      {item.reason && <span className="metric-reason">{label(item.reason)}</span>}
    </div>
  );
}

function measures(p: Period) {
  return Object.fromEntries(p.measures.map((m) => [m.id, m]));
}

function Details({ report }: { report: Report }) {
  const { client } = useWorkspace();
  return (
    <>
      {report.truncated && <p className="muted">Showing first {report.periods.length} groups.</p>}
      <Warnings items={report.warnings.filter((w) => w !== client.scope.limitations)} />
    </>
  );
}

export function Overview() {
  const { client, filters, through, navigate } = useWorkspace();
  const sim = simulated(client.scope);
  const [compare, setCompare] = useState("previous");
  const spanKey = `${filters.start ?? ""}:${filters.through ?? ""}`;
  const spanDays =
    filters.start && filters.through
      ? Math.round(
          (new Date(filters.through + "T00:00:00Z").getTime() -
            new Date(filters.start + "T00:00:00Z").getTime()) /
            86_400_000,
        ) + 1
      : 30;
  const autoGrain = spanDays > 180 ? "month" : spanDays > 45 ? "week" : "day";
  const [grainOverride, setGrainOverride] = useState<{ spanKey: string; value: string } | null>(null);
  const grain = grainOverride?.spanKey === spanKey ? grainOverride.value : autoGrain;
  const setGrain = (value: string) => setGrainOverride({ spanKey, value });

  return (
    <div className="overview-grid">
      {/* Row 1: Asymmetric Hero Revenue Card + Secondary Performance Callouts */}
      <Read<Report> path={sim ? "insights" : "overview"} params={{ ...filters, compare: sim ? compare : undefined }}>
        {(d) => {
          const p = d.periods[0];
          const comp = d.comparison;
          if (!p) return <p className="empty-state">No business activity in this date range.</p>;
          const m = measures(p);
          const revVal = m.K03?.value ?? null;
          const revCompact = formatCompactINR(revVal);
          const growthNum = comp?.growth?.value != null ? Number(comp.growth.value) : null;
          const isUp = growthNum != null && growthNum >= 0;

          const changeVal = comp?.change?.value ?? null;
          const changeNum = changeVal != null ? Number(changeVal) : null;
          const compareReason = comp?.growth?.reason ?? comp?.change?.reason ?? null;
          const priorStart = comp?.prior?.start ? formatShortDate(comp.prior.start) : null;
          const priorEnd = comp?.prior?.end ? formatShortDate(comp.prior.end) : null;
          const compareStatusLabel =
            compareReason === "INCOMPLETE_PERIOD"
              ? "Prior data unavailable before Dec 2025"
              : compareReason === "NONCOMPARABLE_DATES"
                ? "Overlapping window — choose Shorter range"
                : compareReason
                  ? label(compareReason)
                  : "No comparison data";

          return (
            <section className="hero-band">
              <div className="surface-card hero-revenue-card">
                <div className="card-header-row">
                  <div>
                    <span className="card-eyebrow">Net Revenue</span>
                    <div className="hero-figure-row">
                      <h2 className="hero-figure tabular" title={revCompact.exact}>
                        {revCompact.compact}
                      </h2>
                      {growthNum != null ? (
                        <span className={`trend-pill ${isUp ? "positive" : "negative"}`}>
                          {isUp ? <ArrowUpRight size={14} /> : <ArrowDownRight size={14} />}
                          <span className="tabular">{format(Math.abs(growthNum), "%")}</span>
                        </span>
                      ) : (
                        <span className="trend-pill neutral">{compareStatusLabel}</span>
                      )}
                    </div>
                    <p className="hero-sub">
                      <strong className="tabular">{revCompact.exact}</strong>
                      {changeNum != null && priorStart && priorEnd && (
                        <>
                          {" "}
                          ·{" "}
                          <span className="tabular">
                            {changeNum >= 0 ? "+" : "-"}
                            {format(Math.abs(changeNum), "INR")}
                          </span>{" "}
                          vs {priorStart} – {priorEnd}
                        </>
                      )}
                    </p>
                  </div>
                  {sim && (
                    <Select
                      title="Compare"
                      options={["previous", "month", "year"]}
                      value={compare}
                      onChange={setCompare}
                      labels={{ previous: "Prior period", month: "Prior month", year: "Prior year" }}
                    />
                  )}
                </div>

                {/* Interactive daily revenue sparkline */}
                <Read<Report> path="sales/trends" params={{ ...filters, grain: "day" }}>
                  {(trend) => {
                    const pts = trend.periods
                      .map((tp) => ({
                        day: tp.start,
                        value: Number(measures(tp).K03?.value ?? NaN),
                      }))
                      .filter((n) => Number.isFinite(n.value));
                    return (
                      <div className="hero-spark-strip">
                        <Sparkline points={pts} unit="INR" />
                        <div className="hero-micro-stats">
                          <div>
                            <span className="micro-label">Gross Profit</span>
                            <strong className="tabular">{format(m.K08?.value, "INR")}</strong>
                          </div>
                          <div>
                            <span className="micro-label">Operating Profit</span>
                            <strong className="tabular">{format(m.K10?.value, "INR")}</strong>
                          </div>
                          <div>
                            <span className="micro-label">Food Cost Rate</span>
                            <strong className="tabular">{format(m.K11?.value, "%")}</strong>
                          </div>
                          <div>
                            <span className="micro-label">Waste Cost</span>
                            <strong className="tabular">{format(m.K13?.value, "INR")}</strong>
                          </div>
                        </div>
                      </div>
                    );
                  }}
                </Read>
              </div>

              <div className="hero-side-stack">
                <div className="surface-card stat-card">
                  <div className="stat-top">
                    <span className="card-eyebrow">Completed Orders</span>
                    <ReceiptIndianRupee size={18} className="stat-icon" aria-hidden="true" />
                  </div>
                  <strong className="stat-value tabular">{format(m.K04?.value, "orders")}</strong>
                  <div className="stat-footer">
                    <span>Avg order {format(m.K05?.value, "INR")}</span>
                    <span className="muted">{format(m["K30.cancelled"]?.value, "orders")} cancelled</span>
                  </div>
                </div>

                <div className="surface-card stat-card">
                  <div className="stat-top">
                    <span className="card-eyebrow">Gross Margin</span>
                    <TrendingUp size={18} className="stat-icon" aria-hidden="true" />
                  </div>
                  <strong className="stat-value tabular">{format(m.K09?.value, "%")}</strong>
                  <div className="stat-footer">
                    <span>COGS {format(m.K07?.value, "INR")}</span>
                    <button type="button" className="link-btn" onClick={() => navigate("profitability")}>
                      Income statement <ArrowRight size={13} />
                    </button>
                  </div>
                </div>

                <div className="surface-card stat-card accent-card">
                  <div className="stat-top">
                    <span className="card-eyebrow">Quick Entry</span>
                    <UtensilsCrossed size={18} className="stat-icon" aria-hidden="true" />
                  </div>
                  <button type="button" className="btn-primary btn-sm" onClick={() => navigate("records")}>
                    New Business Record
                    <ArrowRight size={14} />
                  </button>
                </div>
              </div>
            </section>
          );
        }}
      </Read>

      {/* Row 2: Main Revenue Area Chart + Restaurant vs Catering Split & Menu Mix */}
      <div className="overview-split">
        <section className="surface-card">
          <div className="card-header-row">
            <div>
              <h2>Revenue Trend</h2>
            </div>
            <Tabs
              values={["day", "week", "month", "quarter"]}
              value={grain}
              change={setGrain}
              labels={{ day: "Daily", week: "Weekly", month: "Monthly", quarter: "Quarterly" }}
            />
          </div>
          <Read<Report> path="sales/trends" params={{ ...filters, grain }}>
            {(d) => {
              const points = d.periods.map((p) => ({
                day: p.start,
                value: measures(p).K03?.value ?? null,
                state: p.coverage,
              }));
              return <RevenueAreaChart title="Net Revenue" points={points} unit="INR" height={300} />;
            }}
          </Read>
        </section>

        <section className="surface-card">
          <div className="card-header-row">
            <h2>Menu Highlights</h2>
            <button type="button" className="link-btn" onClick={() => navigate("menu")}>
              All dishes <ArrowRight size={13} />
            </button>
          </div>
          <Read<Report>
            path="sales/menu"
            params={{ ...filters, group: "dish", rank: "revenue", limit: 6 }}
          >
            {(d) => (
              <HorizontalRankBars
                unit="INR"
                color="var(--wine)"
                rows={d.periods.slice(0, 6).map((p) => ({
                  name: p.label,
                  value: measures(p).K03?.value ?? null,
                  meta: `${format(measures(p).K29?.value, "")} sold`,
                }))}
              />
            )}
          </Read>
        </section>
      </div>

      {/* Row 3: Channel/Segment Contribution + Operational Watchlists */}
      <div className="overview-triple">
        <section className="surface-card">
          <div className="card-header-row">
            <h2>Restaurant vs. Catering</h2>
            <Layers size={16} className="muted" aria-hidden="true" />
          </div>
          <Read<Report> path="profitability" params={{ ...filters, group: "segment" }}>
            {(d) => {
              const rows = d.periods.map((p) => ({
                name: label(p.label),
                value: measures(p).K03?.value ?? null,
                meta: `Margin ${format(measures(p).K09?.value, "%")}`,
              }));
              return <HorizontalRankBars unit="INR" color="var(--sage)" rows={rows} />;
            }}
          </Read>
          <div className="divider-top">
            <h3 className="subhead">Kitchen Contribution</h3>
            <Read<Report> path="profitability" params={{ ...filters, group: "outlet" }}>
              {(d) => (
                <HorizontalRankBars
                  unit="INR"
                  color="var(--brass)"
                  rows={d.periods.map((p) => ({
                    name: p.label,
                    value: measures(p).K08?.value ?? null,
                  }))}
                />
              )}
            </Read>
          </div>
        </section>

        <section className="surface-card">
          <div className="card-header-row">
            <h2>Inventory Attention</h2>
            <button type="button" className="link-btn" onClick={() => navigate("inventory")}>
              Stock ledger <ArrowRight size={13} />
            </button>
          </div>
          <Read<{ items: Row[] }> path="inventory/reorder" params={{ outlet_id: filters.outlet_id, as_of: through }}>
            {(d) => {
              const attention = d.items.filter(
                (i) => i.status === "low" || i.status === "out_of_stock",
              );
              return attention.length ? (
                <ul className="watchlist">
                  {attention.slice(0, 6).map((item, idx) => (
                    <li key={idx} className="watch-item">
                      <div>
                        <strong>{String(item.name)}</strong>
                        <span className="muted tabular">
                          {" "}
                          · {format(item.usable, String(item.unit))}
                        </span>
                      </div>
                      <span className={`pill-badge ${item.status === "out_of_stock" ? "danger" : "amber"}`}>
                        {item.status === "out_of_stock"
                          ? "Out of stock"
                          : item.suggested != null
                            ? `Order ${format(item.suggested, String(item.unit))}`
                            : item.days_remaining != null
                              ? `${format(item.days_remaining, "days")} cover`
                              : "Reorder needed"}
                      </span>
                    </li>
                  ))}
                </ul>
              ) : (
                <div className="healthy-box">
                  <PackageCheck size={18} />
                  <span>All monitored ingredients are above safety thresholds.</span>
                </div>
              );
            }}
          </Read>
        </section>

        <section className="surface-card">
          <div className="card-header-row">
            <h2>Catering &amp; Activity</h2>
            <button type="button" className="link-btn" onClick={() => navigate("catering")}>
              Events <ArrowRight size={13} />
            </button>
          </div>
          <Read<{ total_events: number; delivered: number; totals: Row | null }> path="events" params={filters}>
            {(d) => (
              <div className="catering-mini">
                <div className="mini-stat-pair">
                  <div>
                    <span className="micro-label">Events in window</span>
                    <strong className="tabular">{d.total_events}</strong>
                  </div>
                  <div>
                    <span className="micro-label">Delivered</span>
                    <strong className="tabular">{d.delivered}</strong>
                  </div>
                  <div>
                    <span className="micro-label">Event Contribution</span>
                    <strong className="tabular">{format(d.totals?.contribution, "INR")}</strong>
                  </div>
                </div>
              </div>
            )}
          </Read>
          <div className="divider-top">
            <h3 className="subhead">
              <CalendarClock size={14} aria-hidden="true" /> Recent Workspace Activity
            </h3>
            <Read<{ items: ActivityItem[] }> path="activity" params={{ limit: 5 }}>
              {(act) => (
                <ul className="activity-feed">
                  {act.items.slice(0, 5).map((item, idx) => (
                    <li key={item.id ?? idx}>
                      <div>
                        <strong>{label(item.operation || "workspace_update")}</strong>
                        <span className="muted"> · rev {item.revision ?? 1}</span>
                      </div>
                      <span className="muted tabular">{(item.recorded_at || "").slice(0, 10)}</span>
                    </li>
                  ))}
                </ul>
              )}
            </Read>
          </div>
        </section>
      </div>
    </div>
  );
}

export function Sales() {
  const { filters, navigate } = useWorkspace();
  const [tab, setTab] = useState("trends");
  const [grain, setGrain] = useState("day");
  const [category, setCategory] = useState("");
  const [dish, setDish] = useState("");
  const [peak, setPeak] = useState("weekday");
  const [ticket, setTicket] = useState<Row>();
  const params = { ...filters, category_id: category, dish_id: dish };

  return (
    <div className="module-stack">
      <div className="module-bar">
        <Tabs
          values={["trends", "peaks", "orders"]}
          value={tab}
          change={setTab}
          labels={{ trends: "Revenue & Orders", peaks: "Peak Demand", orders: "Order Register" }}
        />
        <button type="button" className="btn-primary btn-sm" onClick={() => navigate("records")}>
          + New Sales Order
        </button>
      </div>

      {tab !== "orders" && (
        <div className="inline-filters">
          <Lookup name="category" value={category} onChange={(v) => { setCategory(v); setDish(""); }} />
          <Lookup name="dish" value={dish} onChange={(v) => { setDish(v); setCategory(""); }} />
        </div>
      )}

      {tab === "trends" && (
        <section className="surface-card">
          <div className="card-header-row">
            <h2>Sales Trajectory</h2>
            <Tabs
              values={["day", "week", "month", "quarter"]}
              value={grain}
              change={setGrain}
              labels={{ day: "Daily", week: "Weekly", month: "Monthly", quarter: "Quarterly" }}
            />
          </div>
          <Read<Report> path="sales/trends" params={{ ...params, grain }}>
            {(d) => {
              const revPoints = d.periods.map((p) => ({
                day: p.start,
                value: measures(p).K03?.value ?? null,
                state: p.coverage,
              }));
              const orderData = d.periods.map((p) => ({
                label: (p.start || "").slice(5),
                orders: Number(measures(p).K04?.value ?? measures(p).qualifying_orders?.value ?? 0),
                cancelled: Number(measures(p)["K30.cancelled"]?.value ?? 0),
              }));
              return (
                <>
                  <RevenueAreaChart title="Net Revenue" points={revPoints} unit="INR" />
                  <div className="divider-top">
                    <h3 className="subhead">Fulfilled vs. Cancelled Orders</h3>
                    <GroupedBarComparison
                      data={orderData}
                      unit="orders"
                      series={[
                        { key: "orders", name: "Completed Orders", color: "var(--sage)" },
                        { key: "cancelled", name: "Cancelled", color: "var(--brass)" },
                      ]}
                      height={220}
                    />
                  </div>
                  <Details report={d} />
                </>
              );
            }}
          </Read>
        </section>
      )}

      {tab === "peaks" && (
        <section className="surface-card">
          <div className="card-header-row">
            <h2>Demand Intensity by Time Bucket</h2>
            <Select
              title="Bucket"
              options={["weekday", "hour", "weekend", "month_of_year"]}
              value={peak}
              onChange={setPeak}
              labels={{ weekday: "Day of week", hour: "Hour of day", weekend: "Weekday vs Weekend", month_of_year: "Month of year" }}
            />
          </div>
          <Read<Report> path="sales/peaks" params={{ ...params, group: peak }}>
            {(d) => {
              const metricKey = category || dish ? "qualifying_orders" : "K04";
              const rows = d.periods.map((p) => ({
                label: peak === "hour" ? `${p.label}:00` : p.label,
                value: Number(measures(p)[metricKey]?.value ?? 0),
                peak: p.peak,
              }));
              return <PeakHeatmapGrid rows={rows} unit="orders" />;
            }}
          </Read>
        </section>
      )}

      {tab === "orders" && (
        <section className="surface-card">
          <h2>Sales Order Register</h2>
          <Records
            path="records/sales-order"
            params={{ ...filters, sort: "-id" }}
            select={setTicket}
            hiddenColumns={["event_id", "customer_id"]}
          />
          {ticket && (
            <div className="detail-drawer">
              <div className="card-header-row">
                <h3>Order {String(ticket.ticket_key)} · {formatShortDate(String(ticket.business_date))}</h3>
                <button type="button" className="btn-ghost btn-sm" onClick={() => setTicket(undefined)}>
                  Close
                </button>
              </div>
              <Read<Row> path={"orders/" + ticket.id}>
                {({ lines, status, segment }) => (
                  <>
                    <p className="muted">
                      Segment: {label(String(segment))} · Status: {label(String(status))}
                    </p>
                    <Table rows={lines as Row[]} />
                  </>
                )}
              </Read>
            </div>
          )}
        </section>
      )}
    </div>
  );
}

export function MenuPerformance() {
  const { filters, navigate } = useWorkspace();
  const [group, setGroup] = useState("dish");
  const [rank, setRank] = useState("revenue");
  const [category, setCategory] = useState("");

  return (
    <div className="module-stack">
      <div className="module-bar">
        <div className="inline-filters">
          <Select
            title="Group by"
            options={["dish", "category"]}
            value={group}
            onChange={setGroup}
          />
          <Select
            title="Rank by"
            options={["revenue", "gross_profit", "quantity"]}
            value={rank}
            onChange={setRank}
          />
          <Lookup name="category" value={category} onChange={setCategory} />
        </div>
        <button type="button" className="btn-secondary btn-sm" onClick={() => navigate("records")}>
          Manage Menu Items
        </button>
      </div>

      <Read<Report>
        path="sales/menu"
        params={{ ...filters, category_id: category, group, rank, limit: 200 }}
      >
        {(d) => {
          const metricId = rank === "quantity" ? "K29" : rank === "revenue" ? "K03" : "K08";
          const unit = metricId === "K29" ? "portions" : "INR";
          const scatterItems = d.periods
            .map((p) => {
              const m = measures(p);
              const rev = Number(m.K03?.value ?? 0);
              const gp = Number(m.K08?.value ?? 0);
              const orders = Number(m.qualifying_orders?.value ?? 0);
              return {
                name: p.label,
                revenue: rev,
                margin: rev > 0 ? Number(((100 * gp) / rev).toFixed(2)) : 0,
                orders,
              };
            })
            .filter((i) => i.revenue > 0);

          const tableRows = d.periods.map((p) => {
            const m = measures(p);
            const rev = Number(m.K03?.value ?? 0);
            const gp = Number(m.K08?.value ?? 0);
            return {
              rank: p.rank ?? "-",
              name: p.label,
              portions: m.K29?.value,
              revenue: m.K03?.value,
              food_cogs: m.K07?.value,
              gross_profit: m.K08?.value,
              margin_pct: rev > 0 ? ((100 * gp) / rev).toFixed(2) : null,
              qualifying_orders: m.qualifying_orders?.value,
            };
          });

          return (
            <div className="overview-split">
              <section className="surface-card">
                <h2>Top Performers ({label(metricId)})</h2>
                <HorizontalRankBars
                  unit={unit}
                  color="var(--wine)"
                  rows={d.periods.slice(0, 12).map((p) => ({
                    name: `${p.rank ? p.rank + ". " : ""}${p.label}`,
                    value: measures(p)[metricId]?.value ?? null,
                  }))}
                />
              </section>

              <section className="surface-card">
                <h2>Revenue vs. Gross Margin Matrix</h2>
                <MenuScatterChart items={scatterItems} />
              </section>

              <section className="surface-card span-full">
                <h2>Complete Menu Breakdown</h2>
                <Table rows={tableRows} />
              </section>
            </div>
          );
        }}
      </Read>
    </div>
  );
}

export function Profit() {
  const { filters } = useWorkspace();
  const [selection, setSelection] = useState("total");
  const group = selection === "expense" && filters.segment ? "total" : selection;
  const groups = ["total", "outlet", "segment", ...(!filters.segment ? ["expense"] : [])];

  return (
    <div className="module-stack">
      <Tabs
        values={groups}
        value={group}
        change={setSelection}
        labels={{ total: "Consolidated P&L", outlet: "By Kitchen", segment: "Restaurant vs Catering", expense: "Expense Breakdown" }}
      />

      <Read<Report> path="profitability" params={{ ...filters, group }}>
        {(d) => {
          if (group === "total" && d.periods[0]) {
            const m = measures(d.periods[0]);
            const grossSales = Number(m.K01?.value ?? 0);
            const disc = -Number(m["K30.discount"]?.value ?? 0);
            const ref = -Number(m["K30.refund"]?.value ?? 0);
            const netRev = Number(m.K03?.value ?? 0);
            const cogs = -Number(m.K07?.value ?? 0);
            const gp = Number(m.K08?.value ?? 0);
            const opex = -Number(m.K33?.value ?? 0);
            const waste = -Number(m.K13?.value ?? 0);
            const opProfit = Number(m.K10?.value ?? 0);

            const wf = [
              { label: "Gross Sales", value: grossSales, kind: "subtotal" as const },
              { label: "Discounts", value: disc, kind: "negative" as const },
              { label: "Refunds", value: ref, kind: "negative" as const },
              { label: "Net Revenue", value: netRev, kind: "subtotal" as const },
              { label: "Food COGS", value: cogs, kind: "negative" as const },
              { label: "Gross Profit", value: gp, kind: "subtotal" as const },
              { label: "OpEx", value: opex, kind: "negative" as const },
              { label: "Waste", value: waste, kind: "negative" as const },
              { label: "Op. Profit", value: opProfit, kind: "subtotal" as const },
            ];

            return (
              <>
                <section className="surface-card">
                  <h2>Income Statement Bridge</h2>
                  <ProfitWaterfallChart steps={wf} />
                </section>
                <section className="surface-card">
                  <h2>Profitability Ratios &amp; Ledgers</h2>
                  <div className="metrics-row">
                    {["K03", "K08", "K09", "K10", "operating_margin_pct", "K11"].map(
                      (k) => m[k] && <Metric key={k} item={m[k]} />,
                    )}
                  </div>
                  <Facts
                    data={Object.fromEntries(
                      d.periods[0].measures
                        .filter((v) => v.unit === "INR")
                        .map((v) => [label(v.id), v.reason ? label(v.reason) : format(v.value, v.unit)]),
                    )}
                  />
                </section>
              </>
            );
          }

          if (group === "expense") {
            const chartData = d.periods.map((p) => ({
              label: label(p.label),
              amount: Number(measures(p).K33?.value ?? measures(p).event_expenses?.value ?? 0),
            }));
            return (
              <section className="surface-card">
                <h2>Operating Expenses by Category</h2>
                <GroupedBarComparison
                  data={chartData}
                  unit="INR"
                  series={[{ key: "amount", name: "Expense Amount", color: "var(--wine)" }]}
                />
              </section>
            );
          }

          const compData = d.periods.map((p) => {
            const m = measures(p);
            return {
              label: label(p.label),
              revenue: Number(m.K03?.value ?? 0),
              cogs: Number(m.K07?.value ?? 0),
              gross_profit: Number(m.K08?.value ?? 0),
            };
          });

          return (
            <>
              <section className="surface-card">
                <h2>{group === "outlet" ? "Kitchen Comparison" : "Segment Comparison"}</h2>
                <GroupedBarComparison
                  data={compData}
                  unit="INR"
                  series={[
                    { key: "revenue", name: "Net Revenue", color: "var(--wine)" },
                    { key: "cogs", name: "Food COGS", color: "var(--brass)" },
                    { key: "gross_profit", name: "Gross Profit", color: "var(--sage)" },
                  ]}
                />
              </section>
              <div className="module-grid">
                {d.periods.map((p) => {
                  const m = measures(p);
                  return (
                    <section key={p.key} className="surface-card">
                      <h3>{label(p.label)}</h3>
                      <div className="metrics-row">
                        {["K03", "K08", "K09", "K10"].map((k) => m[k] && <Metric key={k} item={m[k]} />)}
                      </div>
                    </section>
                  );
                })}
              </div>
            </>
          );
        }}
      </Read>
    </div>
  );
}
