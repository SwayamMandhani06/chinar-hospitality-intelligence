"use client";

import { useState } from "react";
import { format, formatShortDate, label, type Page, type Row } from "../lib/dashboard";
import { GroupedBarComparison, HorizontalRankBars, RevenueAreaChart } from "./charts";
import { Facts, Lookup, Read, Records, Select, Table, Tabs, useWorkspace, Warnings } from "./ui";

export function Inventory() {
  const { filters, through, navigate } = useWorkspace();
  const [tab, setTab] = useState("stock");
  const [ingredient, setIngredient] = useState("");
  const [supplier, setSupplier] = useState("");
  const [grain, setGrain] = useState("week");

  const close = { outlet_id: filters.outlet_id, as_of: through, ingredient_id: ingredient };
  const params =
    tab === "stock"
      ? { ...close, start: filters.start }
      : tab === "reorder"
        ? close
        : {
            ...filters,
            grain,
            ingredient_id: tab === "stockouts" ? undefined : ingredient,
            supplier_id: tab === "purchases" ? supplier : undefined,
          };
  const path = tab === "stock" ? "inventory" : tab === "purchases" ? tab : "inventory/" + tab;

  return (
    <div className="module-stack">
      <div className="module-bar">
        <Tabs
          values={["stock", "reorder", "movements", "stockouts", "purchases", "suppliers"]}
          value={tab}
          change={setTab}
          labels={{
            stock: "Closing Stock & Lots",
            reorder: "Reorder Thresholds",
            movements: "Movements",
            stockouts: "Unfulfilled Requests",
            purchases: "Procurement",
            suppliers: "Suppliers",
          }}
        />
        <button type="button" className="btn-primary btn-sm" onClick={() => navigate("records")}>
          + Receive Stock
        </button>
      </div>

      {tab === "suppliers" ? (
        <section className="surface-card">
          <h2>Approved Suppliers</h2>
          <Records path="records/supplier" />
        </section>
      ) : (
        <section className="surface-card">
          <div className="inline-filters">
            {tab !== "stockouts" && (
              <Lookup name="ingredient" value={ingredient} onChange={setIngredient} />
            )}
            {tab === "purchases" && (
              <Lookup name="supplier" value={supplier} onChange={setSupplier} />
            )}
            {!["stock", "reorder"].includes(tab) && (
              <Select
                title="Period"
                value={grain}
                options={["total", "day", "week", "month"]}
                onChange={setGrain}
              />
            )}
          </div>

          <Read path={path} params={params}>
            {(d) => {
              if (tab === "stock") {
                const totalValue = d.items.reduce(
                  (acc, r) => acc + (r.value != null ? Number(r.value) : 0),
                  0,
                );
                const expiredCount = d.items.filter((r) =>
                  Array.isArray(r.reasons) && r.reasons.includes("EXPIRED_ON_HAND"),
                ).length;
                const topValued = [...d.items]
                  .sort((a, b) => Number(b.value ?? 0) - Number(a.value ?? 0))
                  .slice(0, 8);
                return (
                  <>
                    <div className="metrics-row">
                      <div className="metric-tile">
                        <span className="metric-label">Total Stock Valuation</span>
                        <strong className="metric-value tabular">{format(totalValue, "INR")}</strong>
                      </div>
                      <div className="metric-tile">
                        <span className="metric-label">Tracked Positions</span>
                        <strong className="metric-value tabular">{d.items.length}</strong>
                      </div>
                      <div className="metric-tile">
                        <span className="metric-label">Expired Lot Warnings</span>
                        <strong className="metric-value tabular">{expiredCount}</strong>
                      </div>
                    </div>
                    {topValued.length > 0 && (
                      <div className="divider-top">
                        <h3 className="subhead">Highest Value Inventory Positions</h3>
                        <HorizontalRankBars
                          unit="INR"
                          color="var(--brass)"
                          rows={topValued.map((r) => ({
                            name: `${String(r.name)} (Kitchen ${String(r.outlet_id)})`,
                            value: String(r.value ?? 0),
                            meta: `${format(r.usable, String(r.unit))} usable`,
                          }))}
                        />
                      </div>
                    )}
                    <Warnings items={d.warnings} />
                    <div className="divider-top">
                      <Table rows={d.items} hiddenColumns={["outlet_id", "ingredient_id"]} />
                    </div>
                  </>
                );
              }

              if (tab === "reorder") {
                const comparison = d.items
                  .filter((r) => r.threshold != null)
                  .slice(0, 12)
                  .map((r) => ({
                    label: String(r.name).slice(0, 14),
                    usable: Number(r.usable ?? 0),
                    threshold: Number(r.threshold ?? 0),
                  }));
                return (
                  <>
                    <div className="card-header-row">
                      <span className="muted tabular">As of {formatShortDate(through)}</span>
                      <button type="button" className="link-btn" onClick={() => navigate("forecasts")}>
                        Open forecast planning
                      </button>
                    </div>
                    {comparison.length > 0 && (
                      <GroupedBarComparison
                        data={comparison}
                        unit="g"
                        series={[
                          { key: "usable", name: "Usable Stock", color: "var(--sage)" },
                          { key: "threshold", name: "Reorder Point", color: "var(--wine)" },
                        ]}
                        height={260}
                      />
                    )}
                    <Warnings items={d.warnings} />
                    <div className="divider-top">
                      <Table rows={d.items} hiddenColumns={["outlet_id", "ingredient_id"]} />
                    </div>
                  </>
                );
              }

              return (
                <>
                  <Warnings items={d.warnings} />
                  <Table rows={d.items} hiddenColumns={["outlet_id", "ingredient_id"]} />
                </>
              );
            }}
          </Read>
        </section>
      )}
    </div>
  );
}

type Events = Page & { total_events: number; delivered: number; totals: Row | null };

export function Catering() {
  const { filters, client, navigate } = useWorkspace();
  const [allDates, setAllDates] = useState(false);
  const [status, setStatus] = useState("");
  const [event, setEvent] = useState<Row>();
  const [asOf, setAsOf] = useState("");
  const params = { ...filters, status };

  return (
    <div className="module-stack">
      <div className="module-bar">
        <Select
          title="Event status"
          options={["", "booked", "confirmed", "delivered", "cancelled"]}
          value={status}
          onChange={(v) => {
            setStatus(v);
            setEvent(undefined);
          }}
        />
        <button type="button" className="btn-primary btn-sm" onClick={() => navigate("records")}>
          + Book Catering Event
        </button>
      </div>

      <section className="surface-card">
        <Read<Events> path="events" params={params}>
          {(d) => {
            const chartData = d.items.slice(0, 12).map((row) => {
              const res = (row.result as Row | null) ?? {};
              return {
                label: `${label(String(row.event_type ?? "event"))} (${String(row.period ?? "").slice(5)})`,
                revenue: Number(res.revenue ?? 0),
                direct_cost: Number(res.direct_cost ?? 0),
                contribution: Number(res.contribution ?? 0),
              };
            });
            return (
              <>
                <div className="card-header-row">
                  <h2>Service Performance</h2>
                  <span className="pill-badge neutral tabular">
                    {d.total_events} total · {d.delivered} delivered
                  </span>
                </div>
                {d.totals ? (
                  <div className="metrics-row">
                    <div className="metric-tile">
                      <span className="metric-label">Catering Revenue</span>
                      <strong className="metric-value tabular">{format(d.totals.revenue, "INR")}</strong>
                    </div>
                    <div className="metric-tile">
                      <span className="metric-label">Direct Event Cost</span>
                      <strong className="metric-value tabular">{format(d.totals.direct_cost, "INR")}</strong>
                    </div>
                    <div className="metric-tile">
                      <span className="metric-label">Event Contribution</span>
                      <strong className="metric-value tabular">{format(d.totals.contribution, "INR")}</strong>
                    </div>
                    <div className="metric-tile">
                      <span className="metric-label">Revenue / Guest</span>
                      <strong className="metric-value tabular">{format(d.totals.revenue_per_guest, "INR")}</strong>
                    </div>
                    <div className="metric-tile">
                      <span className="metric-label">Actual Guests</span>
                      <strong className="metric-value tabular">{format(d.totals.actual_guests, "")}</strong>
                    </div>
                  </div>
                ) : (
                  <p className="empty-state">No delivered event totals in this window.</p>
                )}

                {chartData.length > 0 && (
                  <div className="divider-top">
                    <h3 className="subhead">Event Cohort Profitability</h3>
                    <GroupedBarComparison
                      data={chartData}
                      unit="INR"
                      series={[
                        { key: "revenue", name: "Revenue", color: "var(--wine)" },
                        { key: "direct_cost", name: "Direct Cost", color: "var(--brass)" },
                        { key: "contribution", name: "Contribution", color: "var(--sage)" },
                      ]}
                    />
                  </div>
                )}

                <Warnings items={d.warnings} />
                <div className="divider-top">
                  <Table rows={d.items} />
                </div>
              </>
            );
          }}
        </Read>
      </section>

      <section className="surface-card">
        <div className="card-header-row">
          <h2>Booking Register</h2>
          <label className="checkbox-control">
            <input
              type="checkbox"
              checked={allDates}
              onChange={(e) => {
                setAllDates(e.target.checked);
                setEvent(undefined);
              }}
            />
            Include all service dates &amp; future bookings
          </label>
        </div>

        <Records
          key={status + String(allDates)}
          path="records/event"
          params={allDates ? { outlet_id: filters.outlet_id, status, sort: "-id" } : { ...params, sort: "-id" }}
          select={(r) => {
            setEvent(r);
            setAsOf("");
          }}
          hiddenColumns={["customer_id"]}
        />

        {event && (
          <div className="detail-drawer">
            <div className="card-header-row">
              <h3>
                Event #{String(event.id)} · {label(String(event.event_type))} ({String(event.service_date)})
              </h3>
              <button type="button" className="btn-ghost btn-sm" onClick={() => setEvent(undefined)}>
                Close
              </button>
            </div>
            <Read path={`events/${event.id}/result`}>
              {(d) => <>{d.items.map((item, i) => <Facts key={i} data={item} />)}</>}
            </Read>
            <div className="divider-top">
              <label className="field-control">
                <span>Check ingredient plan as of date</span>
                <input
                  type="date"
                  min={String(event.booking_date)}
                  max={[client.scope.coverage[1], String(event.service_date)].sort()[0]}
                  value={asOf}
                  onChange={(e) => setAsOf(e.target.value)}
                />
              </label>
              {asOf && (
                <Read<Page & { missing_dishes: number[] }>
                  path={`events/${event.id}/plan`}
                  params={{ as_of: asOf }}
                >
                  {(d) => (
                    <>
                      <Warnings items={d.warnings} />
                      <Table rows={d.items} />
                    </>
                  )}
                </Read>
              )}
            </div>
          </div>
        )}
      </section>
    </div>
  );
}

type Losses = Page & {
  incidents: number;
  cost: string | null;
  rates: Row[];
  reviews: Row[];
  comparison_start: string | null;
};

export function Waste() {
  const { filters, navigate } = useWorkspace();
  const [stage, setStage] = useState("");
  const [grain, setGrain] = useState("week");
  const [material, setMaterial] = useState("");

  return (
    <div className="module-stack">
      <div className="module-bar">
        <div className="inline-filters">
          <Select
            title="Stage"
            options={["", "raw", "prepared"]}
            value={stage}
            onChange={(v) => {
              setStage(v);
              setMaterial("");
            }}
          />
          {stage && (
            <Lookup
              name={stage === "raw" ? "ingredient" : "dish"}
              value={material}
              onChange={setMaterial}
            />
          )}
          <Select
            title="Trend grain"
            options={["day", "week", "month", "total"]}
            value={grain}
            onChange={setGrain}
          />
        </div>
        <button type="button" className="btn-primary btn-sm" onClick={() => navigate("records")}>
          + Log Waste Incident
        </button>
      </div>

      <Read<Losses>
        path="waste/analysis"
        params={{
          ...filters,
          stage,
          grain,
          [stage === "raw" ? "ingredient_id" : "dish_id"]: material,
        }}
      >
        {(d) => {
          // Group waste cost by reason for Pareto bar visualization
          const byReason = new Map<string, number>();
          const byPeriod = new Map<string, number>();
          for (const item of d.items) {
            const reason = String(item.reason || "other");
            const c = Number(item.cost ?? 0);
            byReason.set(reason, (byReason.get(reason) ?? 0) + c);
            const per = String(item.period || "");
            if (per) byPeriod.set(per, (byPeriod.get(per) ?? 0) + c);
          }
          const reasonRows = Array.from(byReason.entries())
            .sort((a, b) => b[1] - a[1])
            .map(([reason, val]) => ({ name: label(reason), value: val.toFixed(2) }));

          const trendPoints = Array.from(byPeriod.entries())
            .sort((a, b) => a[0].localeCompare(b[0]))
            .map(([day, val]) => ({ day, value: val.toFixed(2), state: "complete" }));

          return (
            <>
              <div className="overview-split">
                <section className="surface-card">
                  <div className="card-header-row">
                    <div>
                      <span className="card-eyebrow">Recorded Food Waste</span>
                      <div className="hero-figure-row">
                        <h2 className="hero-figure tabular">{format(d.cost, "INR")}</h2>
                      </div>
                      <p className="hero-sub tabular">{d.incidents} incidents in selected period</p>
                    </div>
                  </div>
                  {trendPoints.length > 1 && grain !== "total" && (
                    <RevenueAreaChart
                      title="Waste Cost Over Time"
                      points={trendPoints}
                      unit="INR"
                      height={220}
                      color="var(--brass)"
                    />
                  )}
                </section>

                <section className="surface-card">
                  <h2>Loss Cost by Cause</h2>
                  <HorizontalRankBars unit="INR" color="var(--wine)" rows={reasonRows} />
                </section>
              </div>

              <section className="surface-card">
                <h2>Incident Breakdown</h2>
                <Warnings items={d.warnings} />
                <Table rows={d.items} hiddenColumns={["outlet_id", "ingredient_id", "dish_id"]} />
              </section>

              <div className="overview-split">
                <section className="surface-card">
                  <h2>Batch &amp; Raw Loss Rates</h2>
                  <Table rows={d.rates} hiddenColumns={["outlet_id", "ingredient_id", "dish_id"]} />
                </section>
                <section className="surface-card">
                  <h2>Recurring Loss Alerts</h2>
                  <Table rows={d.reviews} hiddenColumns={["outlet_id", "material_id"]} />
                </section>
              </div>
            </>
          );
        }}
      </Read>
    </div>
  );
}
