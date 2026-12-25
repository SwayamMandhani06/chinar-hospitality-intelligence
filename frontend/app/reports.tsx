"use client";

import { useState } from "react";
import { Download, FileSpreadsheet, FileText, Package } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  format,
  formatShortDate,
  label,
  type ExportTable,
  type ReportChart,
  type ReportPreview,
  type ReportType,
} from "../lib/dashboard";
import { useReducedMotion } from "./charts";
import { Read, Select, Tabs, useWorkspace } from "./ui";

const REPORT_TYPES: { id: ReportType; title: string }[] = [
  { id: "executive", title: "Executive Summary" },
  { id: "sales_profitability", title: "Sales & Margin" },
  { id: "inventory_procurement", title: "Inventory" },
  { id: "catering", title: "Catering" },
  { id: "waste", title: "Food Waste" },
  { id: "customers", title: "Customers" },
  { id: "forecasting", title: "Forecasting" },
];

const EXPORT_TABLES: { id: ExportTable; label: string }[] = [
  { id: "sales_orders", label: "Sales Orders Fact (v_bi_fact_sales_orders)" },
  { id: "sales_lines", label: "Sales Lines Fact (v_bi_fact_sales_lines)" },
  { id: "catering_events", label: "Catering Events Fact (v_bi_fact_catering_events)" },
  { id: "inventory_lots", label: "Inventory Lots Fact (v_bi_fact_inventory_lots)" },
  { id: "inventory_movements", label: "Inventory Movements Fact (v_bi_fact_inventory_movements)" },
  { id: "waste", label: "Food Waste Fact (v_bi_fact_waste)" },
  { id: "expenses", label: "Operating Expenses Fact (v_bi_fact_expenses)" },
  { id: "shrinkage", label: "Inventory Shrinkage Fact (v_bi_fact_shrinkage)" },
  { id: "forecasts", label: "Forecasting Runs Fact (v_bi_fact_forecasts)" },
  { id: "customer_segments", label: "Customer Segments Fact (v_bi_fact_customer_segments)" },
  { id: "reconciliation_summary", label: "Reconciliation Summary (v_bi_reconciliation_summary)" },
];

function compactChartTick(value: number, unit: string): string {
  if (!Number.isFinite(value)) return "";
  if (unit === "INR") {
    const abs = Math.abs(value);
    if (abs >= 1_00_00_000) return `₹${(value / 1_00_00_000).toFixed(1)}Cr`;
    if (abs >= 1_00_000) return `₹${(value / 1_00_000).toFixed(1)}L`;
    if (abs >= 1_000) return `₹${(value / 1_000).toFixed(0)}K`;
    return `₹${value}`;
  }
  return new Intl.NumberFormat("en-IN", { notation: "compact", maximumSignificantDigits: 3 }).format(
    value,
  );
}

function ReportPreviewChart({ chart }: { chart: ReportChart }) {
  const reduced = useReducedMotion();
  const points = chart.points.slice(0, 14);
  const hasSecondary = points.some((p) => p.secondary != null);

  return (
    <section className="surface-card">
      <div className="card-header-row">
        <h2>{chart.title}</h2>
        <span className="pill-badge neutral">{chart.unit}</span>
      </div>
      <div className="report-chart-box">
        <ResponsiveContainer width="100%" height={280}>
          {chart.kind === "line" ? (
            <LineChart data={points} margin={{ top: 10, right: 16, left: 6, bottom: 16 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" vertical={false} />
              <XAxis dataKey="label" tick={{ fill: "var(--muted)", fontSize: 11 }} />
              <YAxis
                width={64}
                tick={{ fill: "var(--muted)", fontSize: 11 }}
                tickFormatter={(v) => compactChartTick(Number(v), chart.unit)}
              />
              <Tooltip
                formatter={(val) => format(val, chart.unit === "INR" ? "INR" : "")}
                contentStyle={{
                  background: "var(--paper)",
                  border: "1px solid var(--line-strong)",
                  borderRadius: 12,
                }}
              />
              <Line
                type="monotone"
                dataKey="value"
                name={chart.primary_label}
                stroke="var(--wine)"
                strokeWidth={2.5}
                dot={{ r: 3, fill: "var(--wine)" }}
                isAnimationActive={!reduced}
              />
            </LineChart>
          ) : chart.kind === "hbar" ? (
            <BarChart
              data={points}
              layout="vertical"
              margin={{ top: 6, right: 20, left: 20, bottom: 6 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" horizontal={false} />
              <XAxis
                type="number"
                tick={{ fill: "var(--muted)", fontSize: 11 }}
                tickFormatter={(v) => compactChartTick(Number(v), chart.unit)}
              />
              <YAxis
                type="category"
                dataKey="label"
                width={150}
                tick={{ fill: "var(--ink)", fontSize: 11 }}
              />
              <Tooltip
                formatter={(val) => format(val, chart.unit === "INR" ? "INR" : "")}
                contentStyle={{
                  background: "var(--paper)",
                  border: "1px solid var(--line-strong)",
                  borderRadius: 12,
                }}
              />
              <Bar
                dataKey="value"
                name={chart.primary_label}
                fill="var(--wine)"
                radius={[0, 8, 8, 0]}
                isAnimationActive={!reduced}
              />
            </BarChart>
          ) : (
            <BarChart data={points} margin={{ top: 10, right: 16, left: 6, bottom: 16 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" vertical={false} />
              <XAxis dataKey="label" tick={{ fill: "var(--muted)", fontSize: 11 }} />
              <YAxis
                width={64}
                tick={{ fill: "var(--muted)", fontSize: 11 }}
                tickFormatter={(v) => compactChartTick(Number(v), chart.unit)}
              />
              <Tooltip
                formatter={(val) => format(val, chart.unit === "INR" ? "INR" : "")}
                contentStyle={{
                  background: "var(--paper)",
                  border: "1px solid var(--line-strong)",
                  borderRadius: 12,
                }}
              />
              <Bar
                dataKey="value"
                name={chart.primary_label}
                fill="var(--wine)"
                radius={[6, 6, 0, 0]}
                isAnimationActive={!reduced}
              />
              {hasSecondary && (
                <Bar
                  dataKey="secondary"
                  name={chart.secondary_label || "Secondary"}
                  fill="var(--sage)"
                  radius={[6, 6, 0, 0]}
                  isAnimationActive={!reduced}
                />
              )}
            </BarChart>
          )}
        </ResponsiveContainer>
      </div>
    </section>
  );
}

export function Reports() {
  const { client, filters } = useWorkspace();
  const [reportType, setReportType] = useState<ReportType>("executive");
  const [exportTable, setExportTable] = useState<ExportTable>("sales_orders");
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [exportError, setExportError] = useState("");
  const [exportNotice, setExportNotice] = useState("");

  const scopeParams = {
    start: filters.start,
    end: filters.end,
    outlet_id: filters.outlet_id,
  };

  async function runDownload(actionId: string, fn: () => Promise<void>, successMessage: string) {
    setBusyAction(actionId);
    setExportError("");
    setExportNotice("");
    try {
      await fn();
      setExportNotice(successMessage);
    } catch (err) {
      setExportError((err as Error).message);
    } finally {
      setBusyAction(null);
    }
  }

  return (
    <div className="module-stack">
      <section className="surface-card reports-toolbar">
        <div className="card-header-row">
          <div>
            <h2>Report Builder &amp; Analytical Exports</h2>
            <p className="reports-meta tabular">
              {filters.start ? formatShortDate(String(filters.start)) : ""} –{" "}
              {filters.end ? formatShortDate(String(filters.end)) : ""} (exclusive)
            </p>
          </div>
          <div className="reports-actions">
            <button
              type="button"
              className="btn-primary"
              disabled={busyAction !== null}
              onClick={() =>
                void runDownload(
                  "pdf",
                  () => client.downloadReportPdf(reportType, scopeParams),
                  `Generated ${REPORT_TYPES.find((r) => r.id === reportType)?.title ?? reportType} PDF report.`,
                )
              }
            >
              <FileText size={15} />
              {busyAction === "pdf" ? "Generating PDF..." : "Download PDF Report"}
            </button>
            <button
              type="button"
              className="btn-secondary"
              disabled={busyAction !== null}
              onClick={() =>
                void runDownload(
                  "snapshot",
                  () => client.downloadPowerBiSnapshot(scopeParams),
                  "Downloaded Power BI star-schema package (.zip).",
                )
              }
            >
              <Package size={15} />
              {busyAction === "snapshot" ? "Packaging ZIP..." : "Power BI Package (.zip)"}
            </button>
            <button
              type="button"
              className="btn-secondary"
              disabled={busyAction !== null}
              onClick={() =>
                void runDownload(
                  "xlsx",
                  () => client.downloadWorkbook(),
                  "Downloaded live Excel workbook (.xlsx).",
                )
              }
            >
              <FileSpreadsheet size={15} />
              {busyAction === "xlsx" ? "Exporting..." : "Excel Workbook (.xlsx)"}
            </button>
          </div>
        </div>

        <Tabs
          values={REPORT_TYPES.map((r) => r.id)}
          value={reportType}
          change={(v) => setReportType(v as ReportType)}
          labels={Object.fromEntries(REPORT_TYPES.map((r) => [r.id, r.title]))}
        />

        <div className="reports-csv-bar">
          <Select
            title="Full Analytical CSV Export"
            options={EXPORT_TABLES.map((t) => t.id)}
            value={exportTable}
            onChange={(v) => setExportTable(v as ExportTable)}
            labels={Object.fromEntries(EXPORT_TABLES.map((t) => [t.id, t.label]))}
          />
          <button
            type="button"
            className="btn-secondary"
            disabled={busyAction !== null}
            onClick={() =>
              void runDownload(
                "csv",
                () => client.downloadExportCsv(exportTable, scopeParams),
                `Exported full filtered ${exportTable} CSV.`,
              )
            }
          >
            <Download size={15} />
            {busyAction === "csv" ? "Exporting CSV..." : "Export Full CSV"}
          </button>
        </div>

        {exportError && (
          <div className="alert-banner" role="alert">
            <span>{exportError}</span>
          </div>
        )}
        {exportNotice && (
          <div className="notice-banner" role="status">
            <span>{exportNotice}</span>
          </div>
        )}
      </section>

      <Read<ReportPreview>
        path="reports/preview"
        params={{
          type: reportType,
          ...scopeParams,
        }}
      >
        {(preview) => (
          <div className="module-stack">
            <section className="surface-card">
              <div className="card-header-row">
                <div>
                  <span className="card-eyebrow">{preview.outlet_label}</span>
                  <h2>{preview.title}</h2>
                </div>
                <span className="pill-badge sage tabular">Rev {preview.context.revision}</span>
              </div>

              <div className="reports-kpi-grid">
                {preview.kpis.map((kpi) => (
                  <article key={kpi.key} className="stat-card accent-card">
                    <span className="micro-label">{kpi.label}</span>
                    <strong className="stat-value tabular">{kpi.formatted}</strong>
                    <span className="stat-note">
                      {kpi.unit === "INR"
                        ? "Indian Rupees"
                        : kpi.unit === "%"
                          ? "Percentage"
                          : label(kpi.unit)}
                    </span>
                  </article>
                ))}
              </div>
            </section>

            {preview.chart && preview.chart.points.length > 0 && (
              <ReportPreviewChart chart={preview.chart} />
            )}
            {preview.secondary_chart && preview.secondary_chart.points.length > 0 && (
              <ReportPreviewChart chart={preview.secondary_chart} />
            )}

            {preview.tables.map((tbl) => (
              <section key={tbl.title} className="surface-card">
                <div className="card-header-row">
                  <h2>{tbl.title}</h2>
                  <span className="pill-badge neutral tabular">
                    {tbl.total_rows} {tbl.total_rows === 1 ? "row" : "rows"}
                    {tbl.truncated ? " (top 60 shown; full set in PDF/CSV)" : ""}
                  </span>
                </div>
                {tbl.rows.length ? (
                  <div className="scroll-table" tabIndex={0} role="region" aria-label={tbl.title}>
                    <table>
                      <thead>
                        <tr>
                          {tbl.columns.map((col) => (
                            <th key={col}>{col}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {tbl.rows.slice(0, 50).map((row, idx) => (
                          <tr key={idx}>
                            {row.map((cell, cidx) => (
                              <td key={cidx} className={cidx > 0 ? "tabular" : undefined}>
                                {cell}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <p className="empty-state">No records in selected reporting period.</p>
                )}
              </section>
            ))}

            {preview.warnings.length > 0 && (
              <section className="surface-card">
                <div className="card-header-row">
                  <h2>Reporting Notes</h2>
                </div>
                <div className="reports-warning-list">
                  {preview.warnings.map((w) => (
                    <span key={w} className="pill-badge amber">
                      {label(w)}
                    </span>
                  ))}
                </div>
              </section>
            )}

            <p className="reports-disclosure">{preview.disclosure}</p>
          </div>
        )}
      </Read>
    </div>
  );
}
