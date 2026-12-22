"use client";

import { useId, useState, useSyncExternalStore } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  LabelList,
  Legend,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";
import { format, formatShortDate } from "../lib/dashboard";
import { Table } from "./ui";

export type Point = {
  day: string;
  value: string | null;
  state?: string;
  constrained?: boolean | null;
};

const MQ = "(prefers-reduced-motion: reduce)";
function subscribeMotion(cb: () => void) {
  if (typeof window === "undefined" || typeof window.matchMedia !== "function") return () => {};
  const mq = window.matchMedia(MQ);
  mq.addEventListener("change", cb);
  return () => mq.removeEventListener("change", cb);
}
export function useReducedMotion(): boolean {
  return useSyncExternalStore(
    subscribeMotion,
    () =>
      typeof window !== "undefined" && typeof window.matchMedia === "function"
        ? window.matchMedia(MQ).matches
        : false,
    () => false,
  );
}

function compactAxis(value: number, unit: string): string {
  if (!Number.isFinite(value)) return "";
  if (unit.startsWith("INR")) {
    const abs = Math.abs(value);
    if (abs >= 1_00_00_000) return `₹${(value / 1_00_00_000).toFixed(1)}Cr`;
    if (abs >= 1_00_000) return `₹${(value / 1_00_000).toFixed(1)}L`;
    if (abs >= 1_000) return `₹${(value / 1_000).toFixed(0)}K`;
    return `₹${value}`;
  }
  if (unit === "%") return `${value}%`;
  return new Intl.NumberFormat("en-IN", { notation: "compact", maximumSignificantDigits: 3 }).format(
    value,
  );
}

function CustomTooltip({
  active,
  payload,
  label: xLabel,
  unit,
  average,
}: {
  active?: boolean;
  payload?: Array<{
    name?: string;
    value?: number | null;
    color?: string;
    payload?: Record<string, unknown>;
  }>;
  label?: string;
  unit: string;
  average?: number | null;
}) {
  if (!active || !payload?.length) return null;
  const rawDay = String(payload[0]?.payload?.day || xLabel || "");
  const formattedLabel = /^\d{4}-\d{2}-\d{2}/.test(rawDay) ? formatShortDate(rawDay) : rawDay;
  return (
    <div className="chart-tooltip">
      {formattedLabel && <div className="tooltip-title">{formattedLabel}</div>}
      {payload.map((entry, idx) => {
        const val = entry.value;
        const rel =
          average && average > 0 && val != null ? ((val - average) / average) * 100 : null;
        return (
          <div key={idx} className="tooltip-row">
            <span className="tooltip-dot" style={{ background: entry.color || "var(--wine)" }} />
            <span className="tooltip-name">{entry.name}</span>
            <strong className="tabular">
              {val == null ? "Unavailable" : format(val, unit)}
            </strong>
            {rel != null && (
              <span className={`tooltip-delta tabular ${rel >= 0 ? "pos" : "neg"}`}>
                {rel >= 0 ? "+" : ""}
                {rel.toFixed(1)}% vs avg
              </span>
            )}
          </div>
        );
      })}
    </div>
  );
}

function smoothCurve(coords: Array<[number, number]>): string {
  if (coords.length < 2) return "";
  if (coords.length === 2) {
    return `M ${coords[0][0].toFixed(1)},${coords[0][1].toFixed(1)} L ${coords[1][0].toFixed(1)},${coords[1][1].toFixed(1)}`;
  }
  let path = `M ${coords[0][0].toFixed(1)},${coords[0][1].toFixed(1)}`;
  for (let i = 0; i < coords.length - 1; i++) {
    const p0 = coords[Math.max(i - 1, 0)];
    const p1 = coords[i];
    const p2 = coords[i + 1];
    const p3 = coords[Math.min(i + 2, coords.length - 1)];
    const c1x = p1[0] + (p2[0] - p0[0]) / 6;
    const c1y = p1[1] + (p2[1] - p0[1]) / 6;
    const c2x = p2[0] - (p3[0] - p1[0]) / 6;
    const c2y = p2[1] - (p3[1] - p1[1]) / 6;
    path += ` C ${c1x.toFixed(1)},${c1y.toFixed(1)} ${c2x.toFixed(1)},${c2y.toFixed(1)} ${p2[0].toFixed(1)},${p2[1].toFixed(1)}`;
  }
  return path;
}

export function Sparkline({
  points,
  color = "var(--wine)",
  unit = "INR",
}: {
  points: Array<number | { day?: string; value: number }>;
  color?: string;
  unit?: string;
}) {
  const uid = useId().replace(/[^a-zA-Z0-9_-]/g, "");
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);
  if (points.length < 2) return null;

  const series = points.map((p) =>
    typeof p === "number" ? { day: "", value: p } : { day: p.day || "", value: p.value },
  );
  const values = series.map((s) => s.value);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  const w = 480;
  const h = 76;
  const padY = 10;
  const coords: Array<[number, number]> = series.map((s, i) => [
    (i / (series.length - 1)) * w,
    h - padY - ((s.value - min) / span) * (h - padY * 2),
  ]);
  const line = smoothCurve(coords);
  const area = `${line} L ${w},${h} L 0,${h} Z`;
  const last = coords[coords.length - 1];
  const animKey = `${series.length}-${values[0]?.toFixed(0)}-${values[values.length - 1]?.toFixed(0)}`;
  const active = hoverIdx != null && series[hoverIdx] ? hoverIdx : null;
  const activeCoord = active != null ? coords[active] : null;
  const activeItem = active != null ? series[active] : null;
  const firstDay = series[0]?.day;
  const lastDay = series[series.length - 1]?.day;

  function updateHover(clientX: number, rect: DOMRect) {
    if (!rect.width) return;
    const pct = Math.min(1, Math.max(0, (clientX - rect.left) / rect.width));
    setHoverIdx(Math.round(pct * (series.length - 1)));
  }

  return (
    <div
      className="sparkline-stage"
      onMouseMove={(e) => updateHover(e.clientX, e.currentTarget.getBoundingClientRect())}
      onMouseLeave={() => setHoverIdx(null)}
    >
      {activeItem && activeCoord && (
        <div
          className="spark-tooltip"
          role="status"
          style={{
            left: `${Math.min(82, Math.max(18, (activeCoord[0] / w) * 100))}%`,
          }}
        >
          {activeItem.day && <span className="spark-tt-day">{formatShortDate(activeItem.day)}</span>}
          <strong className="tabular">{format(activeItem.value, unit)}</strong>
        </div>
      )}
      <svg
        key={animKey}
        viewBox={`0 0 ${w} ${h}`}
        preserveAspectRatio="none"
        className="kpi-sparkline kpi-sparkline-animated"
        aria-label="Revenue trend sparkline"
      >
        <defs>
          <linearGradient id={`spk-${uid}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={color} stopOpacity="0.32" />
            <stop offset="65%" stopColor={color} stopOpacity="0.09" />
            <stop offset="100%" stopColor={color} stopOpacity="0.01" />
          </linearGradient>
        </defs>
        <path className="spark-area" d={area} fill={`url(#spk-${uid})`} />
        <path
          className="spark-line"
          d={line}
          fill="none"
          stroke={color}
          strokeWidth="2.4"
          strokeLinecap="round"
          pathLength={1}
        />
        {activeCoord ? (
          <>
            <line
              x1={activeCoord[0]}
              x2={activeCoord[0]}
              y1={4}
              y2={h}
              stroke="var(--brass)"
              strokeWidth="1.4"
              strokeDasharray="3 3"
            />
            <circle cx={activeCoord[0]} cy={activeCoord[1]} r="7" fill={color} opacity="0.22" />
            <circle
              cx={activeCoord[0]}
              cy={activeCoord[1]}
              r="3.8"
              fill="var(--paper)"
              stroke={color}
              strokeWidth="2.4"
            />
          </>
        ) : (
          <circle className="spark-dot" cx={last[0]} cy={last[1]} r="3.6" fill={color} />
        )}
      </svg>
      {firstDay && lastDay && (
        <div className="spark-axis-labels tabular" aria-hidden="true">
          <span>{formatShortDate(firstDay)}</span>
          <span>{formatShortDate(lastDay)}</span>
        </div>
      )}
    </div>
  );
}

export function RevenueAreaChart({
  title,
  points,
  unit,
  height = 300,
  color = "var(--wine)",
}: {
  title: string;
  points: Point[];
  unit: string;
  height?: number;
  color?: string;
}) {
  const uid = useId().replace(/[^a-zA-Z0-9_-]/g, "");
  const reduced = useReducedMotion();
  const data = points.map((p) => ({
    day: p.day,
    label: p.day.length >= 10 ? p.day.slice(5) : p.day,
    value: p.value == null ? null : Number(p.value),
    state: p.state,
  }));
  const validVals = data.map((d) => d.value).filter((v): v is number => v !== null);
  if (!validVals.length) return <p className="empty-state">{title} · No measured observations in this range.</p>;
  const avgVal = validVals.reduce((a, b) => a + b, 0) / validVals.length;
  const animKey = `${data.length}-${data[0]?.day ?? ""}-${data[data.length - 1]?.day ?? ""}-${unit}`;

  return (
    <figure className="chart-figure chart-reveal">
      <div className="chart-meta">
        <span>{title}</span>
        <div className="chart-meta-pills">
          <span className="pill-badge neutral tabular">Avg {format(avgVal, unit)}</span>
          <span className="muted">{unit}</span>
        </div>
      </div>
      <div className="chart-canvas-wrap" style={{ width: "100%", height }}>
        <ResponsiveContainer width="100%" height="100%" minWidth={0}>
          <AreaChart key={animKey} data={data} margin={{ top: 14, right: 16, left: 6, bottom: 6 }}>
            <defs>
              <linearGradient id={`area-${uid}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={color} stopOpacity={0.36} />
                <stop offset="55%" stopColor={color} stopOpacity={0.12} />
                <stop offset="100%" stopColor={color} stopOpacity={0.01} />
              </linearGradient>
              <filter id={`shadow-${uid}`} x="-10%" y="-20%" width="120%" height="160%">
                <feDropShadow dx="0" dy="4" stdDeviation="3.5" floodColor={color} floodOpacity="0.22" />
              </filter>
            </defs>
            <CartesianGrid strokeDasharray="2 6" vertical={false} stroke="var(--line)" strokeOpacity={0.75} />
            <XAxis
              dataKey="label"
              tick={{ fontSize: 11, fill: "var(--muted)" }}
              tickLine={false}
              axisLine={{ stroke: "var(--line)" }}
              minTickGap={26}
              dy={4}
            />
            <YAxis
              tickFormatter={(v) => compactAxis(Number(v), unit)}
              tick={{ fontSize: 11, fill: "var(--muted)" }}
              tickLine={false}
              axisLine={false}
              width={64}
            />
            <ReferenceLine y={avgVal} stroke="var(--brass)" strokeDasharray="5 5" strokeOpacity={0.75} />
            <Tooltip
              wrapperStyle={{ zIndex: 40, pointerEvents: "none" }}
              cursor={{ stroke: "var(--brass)", strokeWidth: 1.5, strokeDasharray: "4 4" }}
              content={<CustomTooltip unit={unit} average={avgVal} />}
            />
            <Area
              type="monotone"
              dataKey="value"
              name={title}
              stroke={color}
              strokeWidth={2.75}
              fill={`url(#area-${uid})`}
              filter={`url(#shadow-${uid})`}
              dot={false}
              connectNulls={false}
              isAnimationActive={!reduced}
              animationBegin={0}
              animationDuration={420}
              animationEasing="ease-out"
              activeDot={{ r: 6.5, fill: "var(--paper)", stroke: color, strokeWidth: 3 }}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
      <details className="chart-table-toggle">
        <summary>View exact tabular series ({points.length} periods)</summary>
        <Table rows={points} />
      </details>
    </figure>
  );
}

export function ForecastSeriesChart({
  title,
  points,
  unit,
  future = false,
  height = 280,
}: {
  title: string;
  points: Point[];
  unit: string;
  future?: boolean;
  height?: number;
}) {
  const reduced = useReducedMotion();
  const data = points.map((p) => ({
    day: p.day || "",
    label: (p.day || "").slice(5),
    value: p.value == null ? null : Number(p.value),
  }));
  const stroke = future ? "var(--sage)" : "var(--wine)";
  if (!data.some((d) => d.value !== null)) {
    return <p className="empty-state">{title} · No values available.</p>;
  }
  const animKey = `${data.length}-${data[0]?.day ?? ""}-${data[data.length - 1]?.day ?? ""}-${future}`;
  return (
    <figure className="chart-figure chart-reveal">
      <div className="chart-meta">
        <span>{title}</span>
        <span className="pill-badge neutral">{future ? "Projected horizon" : "Historical actuals"}</span>
      </div>
      <div style={{ width: "100%", height }}>
        <ResponsiveContainer width="100%" height="100%" minWidth={0}>
          <ComposedChart key={animKey} data={data} margin={{ top: 10, right: 12, left: 4, bottom: 4 }}>
            <CartesianGrid strokeDasharray="3 4" vertical={false} stroke="var(--line)" />
            <XAxis
              dataKey="label"
              tick={{ fontSize: 11, fill: "var(--muted)" }}
              tickLine={false}
              axisLine={{ stroke: "var(--line)" }}
              minTickGap={22}
            />
            <YAxis
              tickFormatter={(v) => compactAxis(Number(v), unit)}
              tick={{ fontSize: 11, fill: "var(--muted)" }}
              tickLine={false}
              axisLine={false}
              width={62}
            />
            <Tooltip content={<CustomTooltip unit={unit} />} />
            <Line
              type="monotone"
              dataKey="value"
              name={title}
              stroke={stroke}
              strokeWidth={2.5}
              strokeDasharray={future ? "6 4" : undefined}
              dot={points.length <= 24 ? { r: 3.5, fill: stroke } : false}
              activeDot={{ r: 6, fill: stroke, stroke: "var(--paper)", strokeWidth: 2.5 }}
              connectNulls={false}
              isAnimationActive={!reduced}
              animationBegin={0}
              animationDuration={420}
              animationEasing="ease-out"
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
      <details className="chart-table-toggle">
        <summary>View exact values ({points.length} steps)</summary>
        <Table rows={points} />
      </details>
    </figure>
  );
}

export function HorizontalRankBars({
  rows,
  unit,
  color = "var(--sage)",
}: {
  rows: { name: string; value: string | null; meta?: string }[];
  unit: string;
  color?: string;
}) {
  if (!rows.length) return <p className="empty-state">No records in this selection.</p>;
  const maximum = Math.max(...rows.map((r) => Math.abs(Number(r.value ?? 0))), 0);
  const signed = rows.some((r) => Number(r.value ?? 0) < 0);
  return (
    <ol className="rank-bars">
      {rows.map(({ name, value, meta }, i) => {
        const num = Number(value ?? 0);
        const width = maximum ? (Math.abs(num) / maximum) * (signed ? 50 : 100) : 0;
        const barColor = num < 0 ? "var(--danger)" : color;
        return (
          <li key={i} className="rank-bar-item">
            <div className="rank-bar-head">
              <span className="rank-bar-name">
                {name}
                {meta && <small className="muted"> · {meta}</small>}
              </span>
              <strong className="tabular">{format(value, unit)}</strong>
            </div>
            <div className="rank-bar-track">
              <span
                className="rank-bar-fill"
                style={{
                  width: `${width}%`,
                  marginLeft: signed ? `${50 - (num < 0 ? width : 0)}%` : "0%",
                  background: barColor,
                  animationDelay: `${Math.min(i, 12) * 45}ms`,
                }}
              />
            </div>
          </li>
        );
      })}
    </ol>
  );
}

export function GroupedBarComparison({
  data,
  series,
  unit,
  height = 280,
}: {
  data: Array<Record<string, string | number | null>>;
  series: Array<{ key: string; name: string; color: string }>;
  unit: string;
  height?: number;
}) {
  const uid = useId().replace(/[^a-zA-Z0-9_-]/g, "");
  const reduced = useReducedMotion();
  if (!data.length) return <p className="empty-state">No comparison data available.</p>;
  const animKey = `${data.length}-${String(data[0]?.label ?? "")}-${String(data[data.length - 1]?.label ?? "")}-${series.map((s) => s.key).join(",")}`;
  return (
    <div className="chart-reveal" style={{ width: "100%", height }}>
      <ResponsiveContainer width="100%" height="100%" minWidth={0}>
        <BarChart key={animKey} data={data} margin={{ top: 12, right: 14, left: 6, bottom: 6 }}>
          <defs>
            {series.map((s, idx) => (
              <linearGradient key={s.key} id={`bar-${uid}-${idx}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={s.color} stopOpacity={0.96} />
                <stop offset="100%" stopColor={s.color} stopOpacity={0.72} />
              </linearGradient>
            ))}
          </defs>
          <CartesianGrid strokeDasharray="2 6" vertical={false} stroke="var(--line)" strokeOpacity={0.75} />
          <XAxis
            dataKey="label"
            tick={{ fontSize: 11, fill: "var(--muted)" }}
            tickLine={false}
            axisLine={{ stroke: "var(--line)" }}
          />
          <YAxis
            tickFormatter={(v) => compactAxis(Number(v), unit)}
            tick={{ fontSize: 11, fill: "var(--muted)" }}
            tickLine={false}
            axisLine={false}
            width={64}
          />
          <Tooltip
            wrapperStyle={{ zIndex: 40, pointerEvents: "none" }}
            content={<CustomTooltip unit={unit} />}
            cursor={{ fill: "var(--wine-soft)", opacity: 0.3 }}
          />
          {series.length > 1 && <Legend wrapperStyle={{ fontSize: 12, paddingTop: 8 }} />}
          {series.map((s, idx) => (
            <Bar
              key={s.key}
              dataKey={s.key}
              name={s.name}
              fill={`url(#bar-${uid}-${idx})`}
              radius={[8, 8, 2, 2]}
              isAnimationActive={!reduced}
              animationBegin={0}
              animationDuration={420}
              animationEasing="ease-out"
            />
          ))}
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function MenuScatterChart({
  items,
}: {
  items: Array<{ name: string; revenue: number; margin: number; orders: number; category?: string }>;
}) {
  const reduced = useReducedMotion();
  if (!items.length) return <p className="empty-state">No menu item metrics available.</p>;
  const avgMargin = items.reduce((a, b) => a + b.margin, 0) / items.length;
  return (
    <div style={{ width: "100%", height: 300 }}>
      <ResponsiveContainer width="100%" height="100%" minWidth={0}>
        <ScatterChart margin={{ top: 14, right: 16, bottom: 10, left: 6 }}>
          <CartesianGrid strokeDasharray="3 4" stroke="var(--line)" />
          <XAxis
            type="number"
            dataKey="revenue"
            name="Revenue"
            tickFormatter={(v) => compactAxis(Number(v), "INR")}
            tick={{ fontSize: 11, fill: "var(--muted)" }}
          />
          <YAxis
            type="number"
            dataKey="margin"
            name="Gross Margin"
            unit="%"
            tick={{ fontSize: 11, fill: "var(--muted)" }}
            width={50}
          />
          <ZAxis type="number" dataKey="orders" range={[70, 340]} name="Orders" />
          <ReferenceLine y={avgMargin} stroke="var(--brass)" strokeDasharray="4 4" />
          <Tooltip
            cursor={{ strokeDasharray: "3 3" }}
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              const d = payload[0].payload as { name: string; revenue: number; margin: number; orders: number };
              return (
                <div className="chart-tooltip">
                  <div className="tooltip-title">{d.name}</div>
                  <div className="tooltip-row">
                    <span>Revenue</span>
                    <strong className="tabular">{format(d.revenue, "INR")}</strong>
                  </div>
                  <div className="tooltip-row">
                    <span>Gross Margin</span>
                    <strong className="tabular">{format(d.margin, "%")}</strong>
                  </div>
                  <div className="tooltip-row">
                    <span>Qualifying Orders</span>
                    <strong className="tabular">{format(d.orders, "orders")}</strong>
                  </div>
                </div>
              );
            }}
          />
          <Scatter
            name="Dishes"
            data={items}
            fill="var(--wine)"
            isAnimationActive={!reduced}
            animationBegin={0}
            animationDuration={420}
            animationEasing="ease-out"
          >
            {items.map((item, idx) => (
              <Cell
                key={idx}
                fill={item.margin >= avgMargin ? "var(--sage)" : "var(--wine)"}
                fillOpacity={0.82}
              />
            ))}
          </Scatter>
        </ScatterChart>
      </ResponsiveContainer>
    </div>
  );
}

export function ProfitWaterfallChart({
  steps,
}: {
  steps: Array<{ label: string; value: number; kind: "positive" | "negative" | "subtotal" }>;
}) {
  const reduced = useReducedMotion();
  if (!steps.length) return null;
  const data = steps.reduce<{
    running: number;
    items: Array<{ label: string; base: number; delta: number; actual: number; color: string }>;
  }>(
    (acc, step) => {
      if (step.kind === "subtotal") {
        return {
          running: step.value,
          items: [
            ...acc.items,
            {
              label: step.label,
              base: Math.min(0, step.value),
              delta: Math.abs(step.value),
              actual: step.value,
              color: step.value >= 0 ? "var(--wine)" : "var(--danger)",
            },
          ],
        };
      }
      const next = acc.running + step.value;
      return {
        running: next,
        items: [
          ...acc.items,
          {
            label: step.label,
            base: Math.min(acc.running, next),
            delta: Math.abs(step.value),
            actual: step.value,
            color: step.kind === "positive" ? "var(--sage)" : "var(--brass)",
          },
        ],
      };
    },
    { running: 0, items: [] },
  ).items;

  return (
    <div style={{ width: "100%", height: 290 }}>
      <ResponsiveContainer width="100%" height="100%" minWidth={0}>
        <BarChart data={data} margin={{ top: 16, right: 12, left: 6, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 4" vertical={false} stroke="var(--line)" />
          <XAxis
            dataKey="label"
            tick={{ fontSize: 11, fill: "var(--muted)" }}
            tickLine={false}
            axisLine={{ stroke: "var(--line)" }}
          />
          <YAxis
            tickFormatter={(v) => compactAxis(Number(v), "INR")}
            tick={{ fontSize: 11, fill: "var(--muted)" }}
            tickLine={false}
            axisLine={false}
            width={62}
          />
          <Tooltip
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              const d = payload[0].payload as { label: string; actual: number };
              return (
                <div className="chart-tooltip">
                  <div className="tooltip-title">{d.label}</div>
                  <div className="tooltip-row">
                    <span>Amount</span>
                    <strong className="tabular">{format(d.actual, "INR")}</strong>
                  </div>
                </div>
              );
            }}
          />
          <Bar dataKey="base" stackId="wf" fill="transparent" isAnimationActive={false} />
          <Bar
            dataKey="delta"
            stackId="wf"
            radius={[6, 6, 6, 6]}
            isAnimationActive={!reduced}
            animationBegin={0}
            animationDuration={420}
            animationEasing="ease-out"
          >
            {data.map((entry, idx) => (
              <Cell key={idx} fill={entry.color} />
            ))}
            <LabelList
              dataKey="actual"
              position="top"
              formatter={(v: unknown) => compactAxis(Number(v), "INR")}
              style={{ fontSize: 10, fill: "var(--muted)" }}
            />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function PeakHeatmapGrid({
  rows,
  unit,
}: {
  rows: Array<{ label: string; value: number; peak?: boolean }>;
  unit: string;
}) {
  if (!rows.length) return <p className="empty-state">No peak activity data in this window.</p>;
  const max = Math.max(...rows.map((r) => r.value), 1);
  return (
    <div className="peak-grid" role="list" aria-label="Peak periods intensity grid">
      {rows.map((r, i) => {
        const intensity = Math.max(0.08, r.value / max);
        return (
          <div
            key={i}
            role="listitem"
            className={`peak-cell ${r.peak ? "is-peak" : ""}`}
            style={{
              backgroundColor: `color-mix(in srgb, var(--wine) ${Math.round(intensity * 78)}%, var(--canvas))`,
              color: intensity > 0.55 ? "#fffdfa" : "var(--ink)",
              animationDelay: `${Math.min(i, 20) * 20}ms`,
            }}
            title={`${r.label}: ${format(r.value, unit)}`}
          >
            <span className="peak-label">{r.label}</span>
            <strong className="tabular">{format(r.value, unit)}</strong>
          </div>
        );
      })}
    </div>
  );
}

export function CohortHeatmap({
  cells,
}: {
  cells: Array<{
    cohort: string;
    month: string;
    initial: number;
    buyers: number;
    retention_pct: string | null;
    complete: boolean;
  }>;
}) {
  if (!cells.length) return <p className="empty-state">No cohort retention cells available.</p>;
  const cohorts = Array.from(new Set(cells.map((c) => c.cohort))).sort();
  const months = Array.from(new Set(cells.map((c) => c.month))).sort();
  const byKey = new Map(cells.map((c) => [`${c.cohort}|${c.month}`, c]));

  return (
    <div className="scroll-table" tabIndex={0} role="region" aria-label="Monthly customer retention cohorts">
      <table className="cohort-table">
        <thead>
          <tr>
            <th>Cohort</th>
            <th>Size</th>
            {months.map((m) => (
              <th key={m}>{m.slice(0, 7)}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {cohorts.map((cohort) => {
            const firstCell = cells.find((c) => c.cohort === cohort);
            return (
              <tr key={cohort}>
                <th scope="row" className="tabular">
                  {cohort.slice(0, 7)}
                </th>
                <td className="tabular">{firstCell?.initial ?? "-"}</td>
                {months.map((m) => {
                  const cell = byKey.get(`${cohort}|${m}`);
                  if (!cell) return <td key={m} className="muted">—</td>;
                  const pct = cell.retention_pct != null ? Number(cell.retention_pct) : null;
                  const alpha = pct != null ? Math.min(82, Math.max(12, Math.round(pct))) : 0;
                  return (
                    <td
                      key={m}
                      className="tabular cohort-cell"
                      style={
                        pct != null
                          ? {
                              backgroundColor: `color-mix(in srgb, var(--sage) ${alpha}%, var(--canvas))`,
                              color: alpha > 52 ? "#fffdfa" : "var(--ink)",
                            }
                          : undefined
                      }
                      title={`${cell.buyers} buyers out of ${cell.initial}`}
                    >
                      {pct != null ? format(pct, "%") : m === cohort ? "100%" : "In progress"}
                    </td>
                  );
                })}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
