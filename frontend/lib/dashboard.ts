export type Row = Record<string, unknown>;
export type Params = Record<string, string | number | undefined>;

export type AuthUser = {
  id: number;
  username: string;
  email: string;
  display_name: string;
  role: string;
  permissions: string[];
};

export type SessionInfo = {
  authenticated: boolean;
  user: AuthUser;
  csrf_token: string;
  expires_at: string;
};

export type Release = {
  dataset_id: string;
  release: string;
  source_type: string;
  revision: number;
  coverage: string[];
  capabilities: string[];
  name: string;
  version: string;
  units: string;
  currency: string | null;
  limitations: string | null;
  import_mode: string;
  last_import?: string | null;
};

export type BenchmarkInfo = {
  code: string;
  dataset_id: string;
  name: string;
  source_type: string;
  attribution: string | null;
  source_ref: string;
  license: string;
  coverage: string[];
  limitations: string | null;
  revision: number;
  forecast_runs: number;
};

export type WorkspaceBundle = {
  workspace: Release;
  benchmarks: BenchmarkInfo[];
  user: AuthUser | null;
};

export type Measure = {
  id: string;
  value: string | null;
  unit: string;
  reason: string | null;
  status: string;
};

export type Period = {
  key: string;
  label: string;
  start: string;
  end: string;
  coverage: string;
  measures: Measure[];
  peak: boolean;
  rank: number | null;
};

export type Report = {
  periods: Period[];
  comparison?: { change: Measure; growth: Measure; prior: Period | null };
  insight?: { direction: string };
  warnings: string[];
  truncated: boolean;
};

export type Page = {
  items: Row[];
  next_cursor?: string;
  warnings?: string[];
  coverage?: string;
};

export type ActivityItem = {
  id: number;
  revision: number;
  actor: string;
  outcome: string;
  operation: string;
  summary: string;
  recorded_at: string;
};

export type ReportType =
  | "executive"
  | "sales_profitability"
  | "inventory_procurement"
  | "catering"
  | "waste"
  | "customers"
  | "forecasting";

export type ExportTable =
  | "sales_orders"
  | "sales_lines"
  | "inventory_lots"
  | "inventory_movements"
  | "catering_events"
  | "waste"
  | "expenses"
  | "shrinkage"
  | "forecasts"
  | "customer_segments"
  | "reconciliation_summary";

export type ReportMetric = {
  key: string;
  label: string;
  value: string | number | null;
  formatted: string;
  unit: string;
};

export type ReportChartPoint = {
  label: string;
  value: number;
  secondary?: number | null;
  formatted: string;
};

export type ReportChart = {
  title: string;
  kind: "bar" | "line" | "hbar";
  unit: string;
  primary_label: string;
  secondary_label?: string | null;
  points: ReportChartPoint[];
};

export type ReportTable = {
  title: string;
  columns: string[];
  rows: string[][];
  total_rows: number;
  truncated: boolean;
};

export type ReportPreview = {
  request_id: string;
  context: Release;
  report_type: ReportType;
  title: string;
  start: string;
  end: string;
  outlet_id: number | null;
  outlet_label: string;
  generated_at: string;
  currency: string | null;
  disclosure: string;
  warnings: string[];
  kpis: ReportMetric[];
  chart: ReportChart | null;
  secondary_chart: ReportChart | null;
  tables: ReportTable[];
};

export const simulated = (c: Release) => c.release.startsWith("B-");
export const writable = (c: Release) =>
  (c.release === "B-work" || c.release === "B-chinar") && c.revision > 0;

export function shift(day: string, offset: number) {
  return new Date(Date.parse(day) + 86400000 * offset).toISOString().slice(0, 10);
}

export function dates(c: Release) {
  const [first, last] = c.coverage;
  return {
    start: [first, shift(last, -27)].sort()[1],
    through: last,
    outlet_id: "",
    segment: "",
  };
}

export function query(params: Params) {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params).sort()) {
    if (value !== undefined && value !== "") search.set(key, String(value));
  }
  return search.size ? "?" + search : "";
}

export function label(key: string) {
  const names: Record<string, string> = {
    K01: "Gross sales",
    K02: "Net sales",
    K03: "Revenue",
    K04: "Orders",
    K05: "Average order",
    K06: "Revenue growth",
    K07: "Food COGS",
    K08: "Gross profit",
    K09: "Gross margin",
    K10: "Operating profit",
    K11: "Food cost rate",
    K13: "Waste cost",
    K27: "Menu contribution",
    K29: "Portions served",
    "K30.cancelled": "Cancellations",
    "K30.discount": "Discounts",
    "K30.refund": "Refunds",
    K33: "Operating expenses",
    operating_margin_pct: "Operating margin",
    aov: "Average order",
    rfm: "RFM",
    dine_in: "Dine-in",
    delivery: "Delivery",
    takeaway: "Takeaway",
    catering: "Catering",
    restaurant: "Restaurant",
    other_overhead: "Other overhead",
    other_direct: "Other direct",
    record_sale: "Sales order",
    import_expenses: "Expense import",
    dish_create: "Menu item added",
    dish_update: "Menu item updated",
    NO_RUN: "No model run recorded yet",
    STALE_REVISION: "Workspace updated since last training",
    INSUFFICIENT_HISTORY: "Insufficient history for model fitting",
    INSUFFICIENT_CALIBRATION: "Empirical intervals not calibrated",
    MISSING_COST: "Cost evidence unavailable",
    NONCOMPARABLE_DATES: "Prior period outside coverage",
  };
  return (
    names[key] ||
    key
      .replaceAll("_", " ")
      .replace(/ pct$/, " (%)")
      .replace(/^./, (s) => s.toUpperCase())
  );
}

/**
 * Central numeric formatter following Indian grouping and clean decimal rules:
 * - Null/undefined stays "Unavailable" (never coerced to 0).
 * - Whole currency values omit .00; fractional paise show 2 decimals (e.g. ₹12,500 or ₹12,500.50).
 * - Percentages and days show up to 2 decimal places without trailing zeros.
 * - Physical units (g, mL, portions) show up to 2 decimals, preserving tiny non-zero values (0.000001 g).
 */
export function format(value: unknown, unit = ""): string {
  if (value == null || value === "") return "Unavailable";
  const n = Number(value);
  if (!Number.isFinite(n)) return String(value);

  const isCurrency = unit.startsWith("INR");
  const isPct = unit === "%";
  const isCount = unit === "orders" || unit === "customers" || unit === "events";
  const maxFrac = isCount ? 0 : isCurrency || isPct || unit === "days" ? 2 : 2;
  const minFrac = isCurrency && !Number.isInteger(Math.round(n * 100) / 100) ? 2 : 0;

  let rendered = n.toLocaleString("en-IN", {
    minimumFractionDigits: minFrac,
    maximumFractionDigits: maxFrac,
  });

  if (n !== 0 && Number(rendered.replaceAll(",", "")) === 0) {
    rendered = n.toFixed(6).replace(/0+$/, "").replace(/\.$/, "");
  }

  if (isCurrency) {
    const suffix = unit.slice(3);
    return "₹" + rendered + suffix;
  }
  if (isPct) return rendered + "%";
  if (unit === "days") return rendered + (Math.abs(n) === 1 ? " day" : " days");
  return unit ? rendered + " " + unit : rendered;
}

export function formatCompactINR(value: unknown): { compact: string; exact: string } {
  const exact = format(value, "INR");
  if (value == null || value === "") return { compact: "Unavailable", exact };
  const n = Number(value);
  if (!Number.isFinite(n)) return { compact: exact, exact };
  const abs = Math.abs(n);
  const sign = n < 0 ? "-" : "";
  if (abs >= 1_00_00_000) {
    return { compact: `${sign}₹${(abs / 1_00_00_000).toFixed(2).replace(/\.?0+$/, "")} Cr`, exact };
  }
  if (abs >= 1_00_000) {
    return { compact: `${sign}₹${(abs / 1_00_000).toFixed(2).replace(/\.?0+$/, "")} L`, exact };
  }
  return { compact: exact, exact };
}

export function formatShortDate(iso: string): string {
  if (!iso || iso.length < 10) return iso;
  const d = new Date(iso.slice(0, 10) + "T00:00:00Z");
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
}

const errors: Record<number, string> = {
  401: "Your session has expired. Please sign in again.",
  403: "You do not have permission for this action.",
  404: "Requested record was not found.",
  409: "Workspace data was updated. Refresh to sync the latest revision.",
  413: "Request exceeds size limits. Narrow the filter range.",
  415: "Unsupported file format. Upload a valid CSV or XLSX file.",
  422: "Please check the entered dates, quantities, or selected fields.",
  429: "Too many sign-in attempts. Please wait a few minutes and try again.",
  503: "Database service is temporarily unavailable. Retry in a moment.",
};

export function apiBase(): string {
  const base = process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/+$/, "");
  if (!base || !/^http:\/\/(127\.0\.0\.1|localhost):8001\/api\/v1$/.test(base)) {
    throw Error("API configuration error. Check NEXT_PUBLIC_API_BASE_URL.");
  }
  return base;
}

export async function apiFetch<T>(
  path: string,
  init: RequestInit = {},
  options: { csrfToken?: string; bearerToken?: string; raw?: boolean } = {},
): Promise<T> {
  const base = apiBase();
  const headers = new Headers(init.headers);
  if (options.bearerToken) {
    headers.set("Authorization", "Bearer " + options.bearerToken);
  }
  if (options.csrfToken && init.method && init.method !== "GET") {
    headers.set("X-CSRF-Token", options.csrfToken);
  }
  const response = await fetch(base + path, {
    ...init,
    headers,
    cache: "no-store",
    credentials: options.bearerToken ? "omit" : "include",
    redirect: "error",
  }).catch(() => {
    throw Error("Cannot reach the Chinar API server. Verify the backend is running.");
  });
  if (!response.ok) {
    throw Error(errors[response.status] || `Request failed (${response.status}).`);
  }
  if (options.raw) {
    return response as unknown as T;
  }
  const body = await response.json().catch(() => null);
  if (!body || typeof body !== "object" || !body.request_id) {
    throw Error("Unrecognized response from the Chinar API.");
  }
  return body as T;
}

export async function loginAdmin(identifier: string, password: string): Promise<SessionInfo> {
  return apiFetch<SessionInfo>("/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ identifier, password }),
  });
}

export async function fetchSession(): Promise<SessionInfo | null> {
  try {
    return await apiFetch<SessionInfo>("/auth/session");
  } catch {
    return null;
  }
}

export async function logoutAdmin(csrfToken: string): Promise<void> {
  await apiFetch(
    "/auth/logout",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: "{}",
    },
    { csrfToken },
  );
}

export async function fetchWorkspace(): Promise<WorkspaceBundle> {
  return apiFetch<WorkspaceBundle>("/workspace");
}

type Entry = {
  promise: Promise<unknown>;
  controller: AbortController;
  users: number;
  expires: number;
};

export class Session {
  private cache = new Map<string, Entry>();
  constructor(
    public scope: Release,
    private csrfToken = "",
    private bearerToken?: string,
  ) {}

  clear() {
    this.cache.forEach((e) => e.controller.abort());
    this.cache.clear();
  }

  get(path: string) {
    const c = this.scope;
    const key = [c.dataset_id, c.revision, path].join("|");
    let item = this.cache.get(key);
    if (!item || item.expires < Date.now()) {
      const controller = new AbortController();
      const promise = apiFetch<{ context: Release }>(
        `/datasets/${encodeURIComponent(c.dataset_id)}/${path}`,
        { signal: controller.signal },
        { bearerToken: this.bearerToken },
      ).then((body) => {
        if (
          body.context?.dataset_id !== c.dataset_id ||
          body.context.release !== c.release ||
          body.context.revision !== c.revision
        ) {
          throw Error("Workspace updated. Refreshing view.");
        }
        return body;
      });
      item = { promise, controller, users: 0, expires: Infinity };
      this.cache.set(key, item);
      const entry = item;
      promise.then(
        () => {
          entry.expires = Date.now() + 30000;
        },
        () => {
          entry.expires = 0;
        },
      );
      for (const [id, e] of this.cache) {
        if (e.users === 0 && (this.cache.size > 36 || e.expires < Date.now())) {
          this.cache.delete(id);
        }
      }
    }
    const current = item;
    current.users++;
    return {
      promise: current.promise,
      release: () => {
        current.users--;
        queueMicrotask(() => {
          if (!current.users && current.expires === Infinity) {
            current.controller.abort();
            if (this.cache.get(key) === current) this.cache.delete(key);
          }
        });
      },
    };
  }

  async send<T>(
    path: string,
    body: Row | FormData | string,
    key?: string,
    methodOverride?: string,
  ) {
    const upload = body instanceof FormData;
    const csvText = typeof body === "string";
    const c = this.scope;
    const imports = path.startsWith("imports/");
    if (imports && path !== "imports/expenses" && c.import_mode !== "http_or_cli") {
      throw Error("Read-only workspace.");
    }
    if (!imports && !writable(c)) {
      throw Error("Read-only workspace.");
    }
    const method =
      methodOverride ||
      (path.startsWith("events/") || path.startsWith("dishes/") ? "PATCH" : "POST");
    const headers: Record<string, string> = {};
    if (!upload && !csvText) headers["Content-Type"] = "application/json";
    if (csvText) headers["Content-Type"] = "text/csv";
    if (key) headers["Idempotency-Key"] = key;

    const result = await apiFetch<T & { context?: Release; dataset_id?: string }>(
      `/datasets/${encodeURIComponent(c.dataset_id)}/${path}`,
      {
        method,
        headers,
        body: upload || csvText ? body : JSON.stringify(body),
      },
      { csrfToken: this.csrfToken, bearerToken: this.bearerToken },
    );
    if ((result.context?.dataset_id ?? result.dataset_id) !== c.dataset_id) {
      throw Error("Unexpected workspace response.");
    }
    if (!upload || path === "imports/expenses") this.clear();
    return result;
  }

  private async _triggerDownload(path: string, fallbackName: string): Promise<void> {
    const res = await apiFetch<Response>(
      `/datasets/${encodeURIComponent(this.scope.dataset_id)}/${path}`,
      { method: "GET" },
      { bearerToken: this.bearerToken, raw: true },
    );
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = fallbackName;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  async downloadWorkbook(): Promise<void> {
    await this._triggerDownload(
      "export/workbook",
      `Chinar_Hospitality_Live_Snapshot_rev${this.scope.revision}.xlsx`,
    );
  }

  async downloadReportPdf(reportType: ReportType, params: Params = {}): Promise<void> {
    const qs = query({ ...params, type: reportType, revision: this.scope.revision });
    await this._triggerDownload(
      `reports/business${qs}`,
      `Chinar_${reportType}_rev${this.scope.revision}.pdf`,
    );
  }

  async downloadExportCsv(table: ExportTable, params: Params = {}): Promise<void> {
    const qs = query({ ...params, revision: this.scope.revision });
    await this._triggerDownload(
      `exports/${encodeURIComponent(table)}${qs}`,
      `chinar_${table}_rev${this.scope.revision}.csv`,
    );
  }

  async downloadPowerBiSnapshot(params: Params = {}): Promise<void> {
    const qs = query({ ...params, revision: this.scope.revision });
    await this._triggerDownload(
      `reports/snapshot${qs}`,
      `Chinar_PowerBI_Snapshot_rev${this.scope.revision}.zip`,
    );
  }
}
