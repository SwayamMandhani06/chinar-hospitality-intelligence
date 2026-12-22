"use client";

import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import {
  format,
  formatShortDate,
  label,
  query,
  type AuthUser,
  type BenchmarkInfo,
  type Page,
  type Params,
  type Row,
  type Session,
} from "../lib/dashboard";

export const Workspace = createContext<{
  client: Session;
  filters: Params;
  through: string;
  user: AuthUser | null;
  benchmarks: BenchmarkInfo[];
  theme: "light" | "dark";
  setTheme: (t: "light" | "dark") => void;
  refresh: (message?: string) => void | Promise<void>;
  navigate: (page: string) => void;
} | null>(null);

export function useWorkspace() {
  const state = useContext(Workspace);
  if (!state) throw Error("Missing workspace context");
  return state;
}

export function Read<T = Page>({
  path,
  params = {},
  children,
}: {
  path: string;
  params?: Params;
  children: (data: T) => ReactNode;
}) {
  const { client } = useWorkspace();
  const url = /^imports\/[0-9]+$/.test(path)
    ? path
    : path + query({ ...params, revision: client.scope.revision });
  const [attempt, retry] = useState(0);
  return (
    <FetchPanel key={path} url={url} attempt={attempt} retry={() => retry(attempt + 1)}>
      {children}
    </FetchPanel>
  );
}

function FetchPanel<T>({
  url,
  attempt,
  retry,
  children,
}: {
  url: string;
  attempt: number;
  retry: () => void;
  children: (data: T) => ReactNode;
}) {
  const { client } = useWorkspace();
  const [state, setState] = useState<{ url: string; attempt: number; data?: T; error?: string }>({
    url,
    attempt,
  });

  useEffect(() => {
    let live = true;
    const job = client.get(url);
    job.promise.then(
      (result) => {
        if (live) setState({ url, attempt, data: result as T });
      },
      (e) => {
        if (live) setState((prev) => ({ url, attempt, data: prev.data, error: (e as Error).message }));
      },
    );
    return () => {
      live = false;
      job.release();
    };
  }, [client, url, attempt]);

  const busy = state.url !== url || state.attempt !== attempt;

  if (state.error && !busy) {
    return (
      <div className="alert-banner" role="alert">
        <span>{state.error}</span>
        <button type="button" className="btn-secondary btn-sm" onClick={retry}>
          Retry
        </button>
      </div>
    );
  }
  if (!state.data) {
    return (
      <div className="pending skeleton-panel" role="status" aria-label="Loading workspace data">
        <div className="skeleton-line wide" />
        <div className="skeleton-line" />
      </div>
    );
  }
  return (
    <div className={`enter ${busy ? "panel-updating" : ""}`}>
      {busy && <span className="pending sr-only" aria-hidden="true" />}
      {children(state.data)}
    </div>
  );
}

export function Select({
  title,
  options,
  value,
  onChange,
  labels,
}: {
  title: string;
  options: string[];
  value: string;
  onChange: (v: string) => void;
  labels?: Record<string, string>;
}) {
  return (
    <label className="field-control">
      <span>{title}</span>
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        {options.map((v) => (
          <option key={v} value={v}>
            {labels?.[v] ?? (v ? label(v) : "All")}
          </option>
        ))}
      </select>
    </label>
  );
}

function pluralizeAll(heading: string): string {
  const lower = heading.toLowerCase();
  if (lower.endsWith("y") && !/[aeiou]y$/.test(lower)) return `All ${lower.slice(0, -1)}ies`;
  if (/(s|x|z|ch|sh)$/.test(lower)) return `All ${lower}es`;
  return `All ${lower}s`;
}

export function Lookup({
  name,
  value,
  onChange,
  required = false,
  title,
}: {
  name: string;
  value: string;
  onChange: (v: string) => void;
  required?: boolean;
  title?: string;
}) {
  const heading = title ?? label(name);
  return (
    <Read path={"records/" + name} params={{ limit: 200 }}>
      {(data) => (
        <label className="field-control">
          <span>{heading}</span>
          <select aria-label={heading} value={value} onChange={(e) => onChange(e.target.value)}>
            <option value="">{required ? `Select ${heading.toLowerCase()}` : pluralizeAll(heading)}</option>
            {data.items.map((r) => (
              <option key={String(r.id)} value={String(r.id)}>
                {String(r.name ?? r.code ?? r.pseudonym ?? `#${r.id}`)}
              </option>
            ))}
          </select>
        </label>
      )}
    </Read>
  );
}

export function Tabs({
  values,
  value,
  change,
  labels,
}: {
  values: string[];
  value: string;
  change: (v: string) => void;
  labels?: Record<string, string>;
}) {
  return (
    <div className="pill-tabs" role="tablist">
      {values.map((v) => (
        <button
          type="button"
          role="tab"
          aria-selected={v === value}
          key={v}
          onClick={() => change(v)}
        >
          {labels?.[v] ?? label(v)}
        </button>
      ))}
    </div>
  );
}

function inferUnit(col: string, row?: Row): string {
  if (row && typeof row.unit === "string" && (col === "value" || col === "qty" || col === "closing" || col === "usable" || col === "suggested")) {
    return row.unit;
  }
  if (/(price|gross|discount|tax|amount|revenue|profit|cost|cogs|spend|value|quote|monetary|aov|budget)/i.test(col) && !/pct|rate|margin|basis|count|orders|days/i.test(col)) {
    return "INR";
  }
  if (/(pct|margin|rate|share|retention)/i.test(col) && !/unit/i.test(col)) return "%";
  if (/days|recency/i.test(col)) return "days";
  return "";
}

export function Cell({ value, col = "", row }: { value: unknown; col?: string; row?: Row }) {
  if (value == null || value === "") return <span className="muted">Unavailable</span>;
  if (Array.isArray(value)) {
    if (!value.length) return <span className="muted">None</span>;
    if (value.every((v) => v !== null && typeof v === "object" && !Array.isArray(v))) {
      return (
        <details className="inline-details">
          <summary>{value.length} items</summary>
          <Table rows={value as Row[]} />
        </details>
      );
    }
    return (
      <>
        {value.map((v, i) => (
          <span key={i}>
            <Cell value={v} />
            {i < value.length - 1 ? ", " : ""}
          </span>
        ))}
      </>
    );
  }
  if (typeof value === "object") {
    return (
      <details className="inline-details">
        <summary>Details</summary>
        <Facts data={value as Row} />
      </details>
    );
  }
  if (typeof value === "boolean") return <span className={`pill-badge ${value ? "sage" : "neutral"}`}>{value ? "Yes" : "No"}</span>;
  if (typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value)) {
    return <span className="tabular">{formatShortDate(value)}</span>;
  }
  if (col === "status" || col === "outcome" || col === "coverage") {
    const tone =
      value === "completed" || value === "delivered" || value === "current" || value === "complete" || value === "selected" || value === "received"
        ? "sage"
        : value === "cancelled" || value === "failed" || value === "out_of_stock"
          ? "danger"
          : value === "low" || value === "partial" || value === "stale" || value === "booked"
            ? "amber"
            : "neutral";
    return <span className={`pill-badge ${tone}`}>{label(String(value))}</span>;
  }
  const unit = col ? inferUnit(col, row) : "";
  if (unit && (typeof value === "number" || (typeof value === "string" && /^-?\d+(\.\d+)?$/.test(value)))) {
    return <span className="tabular">{format(value, unit)}</span>;
  }
  if (
    (typeof value === "number" && !Number.isInteger(value)) ||
    (typeof value === "string" && /^-?\d+\.\d{3,}$/.test(value))
  ) {
    return <span className="tabular">{format(value, "")}</span>;
  }
  return <span className={typeof value === "number" ? "tabular" : undefined}>{String(value)}</span>;
}

export function Facts({ data }: { data: Row }) {
  return (
    <dl className="facts-grid">
      {Object.entries(data).map(([k, v]) => (
        <div key={k} className="fact-item">
          <dt>{label(k)}</dt>
          <dd>
            <Cell value={v} col={k} row={data} />
          </dd>
        </div>
      ))}
    </dl>
  );
}

export function Table({
  rows,
  select,
  action = "Inspect",
  hiddenColumns = [],
}: {
  rows: Row[];
  select?: (row: Row) => void;
  action?: string;
  hiddenColumns?: string[];
}) {
  const [term, search] = useState("");
  const [sort, order] = useState({ key: "", dir: 1 });
  const [offset, move] = useState(0);
  if (!rows.length) return <p className="empty-state">No records match this selection.</p>;

  const hidden = new Set(hiddenColumns);
  const keys = Array.from(new Set(rows.flatMap(Object.keys))).filter((k) => !hidden.has(k));
  const shown = rows.filter(
    (r) => !term || JSON.stringify(Object.values(r)).toLowerCase().includes(term.toLowerCase()),
  );
  if (sort.key) {
    shown.sort((a, b) => {
      const x = a[sort.key];
      const y = b[sort.key];
      return (
        sort.dir *
        (x != null && y != null && isFinite(Number(x)) && isFinite(Number(y))
          ? Number(x) - Number(y)
          : String(x).localeCompare(String(y)))
      );
    });
  }
  const start = offset >= shown.length ? 0 : offset;
  return (
    <div className="table-wrap">
      {(rows.length > 5 || term) && (
        <div className="table-toolbar">
          <input
            aria-label="Filter loaded rows"
            placeholder="Filter records..."
            type="search"
            value={term}
            onChange={(e) => {
              search(e.target.value);
              move(0);
            }}
          />
          <span className="table-count tabular">
            {shown.length ? start + 1 : 0}–{Math.min(start + 10, shown.length)} of {shown.length}
          </span>
          {shown.length > 10 && (
            <div className="pager-buttons">
              <button type="button" className="btn-secondary btn-sm" disabled={!start} onClick={() => move(start - 10)}>
                Previous
              </button>
              <button
                type="button"
                className="btn-secondary btn-sm"
                disabled={start + 10 >= shown.length}
                onClick={() => move(start + 10)}
              >
                Next
              </button>
            </div>
          )}
        </div>
      )}
      <div className="scroll-table" tabIndex={0} role="region" aria-label="Scrollable data table">
        <table>
          <thead>
            <tr>
              {select && <th>Action</th>}
              {keys.map((k) => (
                <th
                  key={k}
                  aria-sort={sort.key !== k ? "none" : sort.dir === 1 ? "ascending" : "descending"}
                >
                  <button
                    type="button"
                    onClick={() => {
                      order({ key: k, dir: sort.key === k ? -sort.dir : 1 });
                      move(0);
                    }}
                  >
                    {label(k)} {sort.key === k ? (sort.dir === 1 ? "↑" : "↓") : ""}
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {shown.slice(start, start + 10).map((r, i) => (
              <tr key={String(r.id ?? i) + "-" + i}>
                {select && (
                  <td>
                    <button type="button" className="btn-ghost btn-sm" onClick={() => select(r)}>
                      {action}
                    </button>
                  </td>
                )}
                {keys.map((k) => (
                  <td key={k}>
                    <Cell value={r[k]} col={k} row={r} />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!shown.length && <p className="empty-state">No matching records.</p>}
    </div>
  );
}

export function Records({
  path,
  params = {},
  select,
  hiddenColumns = [],
}: {
  path: string;
  params?: Params;
  select?: (r: Row) => void;
  hiddenColumns?: string[];
}) {
  const [cursor, set] = useState("");
  return (
    <Read path={path} params={{ ...params, cursor, limit: 100 }}>
      {(d) => (
        <>
          <Table rows={d.items} select={select} hiddenColumns={hiddenColumns} />
          {(cursor || d.next_cursor) && (
            <div className="pager-buttons mt-3">
              {cursor && (
                <button type="button" className="btn-secondary btn-sm" onClick={() => set("")}>
                  First page
                </button>
              )}
              {d.next_cursor && (
                <button
                  type="button"
                  className="btn-secondary btn-sm"
                  onClick={() => set(d.next_cursor!)}
                >
                  Load next batch
                </button>
              )}
            </div>
          )}
        </>
      )}
    </Read>
  );
}

export function Warnings({ items }: { items?: string[] }) {
  const visible = (items ?? []).filter(
    (w) => w && w !== "WRITABLE_SIMULATION" && w !== "SIMULATED_HISTORICAL",
  );
  if (!visible.length) return null;
  return (
    <div className="notice-banner" role="status">
      {visible.map(label).join(" · ")}
    </div>
  );
}
