import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import {
  apiFetch,
  dates,
  format,
  formatCompactINR,
  query,
  Session,
  shift,
  writable,
  type Release,
} from "../lib/dashboard";
import { Reports } from "../app/reports";
import { Read, Table, Workspace } from "../app/ui";
import { Profiles, ForecastResult } from "../app/models";
import { Metric } from "../app/finance";
import { ForecastSeriesChart } from "../app/charts";
import Home from "../app/page";

const c: Release = {
  release: "B-chinar",
  dataset_id: "B-chinar-513d6eeeaacf52",
  revision: 1,
  source_type: "simulated",
  coverage: ["2025-12-01", "2026-11-30"],
  currency: "INR",
  units: "INR",
  capabilities: ["outlet", "dish", "customer", "sales_order", "supplier"],
  version: "1.0",
  limitations: null,
  import_mode: "workspace_seed",
  name: "Chinar Hospitality Workspace",
};

const mock = vi.fn();
const envelope = (extras = {}, context = c) =>
  Response.json({ request_id: "test", context, ...extras });

function wrap(client: Session, children: React.ReactNode) {
  return (
    <Workspace.Provider
      value={{
        client,
        filters: {},
        through: c.coverage[1],
        user: {
          id: 1,
          username: "admin",
          email: "admin@chinar.local",
          display_name: "Chinar Admin",
          role: "administrator",
          permissions: ["read", "write", "import", "export"],
        },
        benchmarks: [],
        theme: "light",
        setTheme: vi.fn(),
        refresh: vi.fn(),
        navigate: vi.fn(),
      }}
    >
      {children}
    </Workspace.Provider>
  );
}

beforeEach(() => {
  vi.stubEnv("NEXT_PUBLIC_API_BASE_URL", "http://127.0.0.1:8001/api/v1");
  vi.stubGlobal("fetch", mock);
});

afterEach(() => {
  cleanup();
  mock.mockReset();
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

it("formats Indian currency, percentages, and units without trailing zeros", () => {
  expect(format(null, "INR")).toBe("Unavailable");
  expect(format("0", "INR")).toBe("₹0");
  expect(format("12500.000000000", "INR")).toBe("₹12,500");
  expect(format("12500.500000", "INR")).toBe("₹12,500.50");
  expect(format("-142000.25", "INR")).toBe("₹-1,42,000.25");
  expect(format("104.737500000000000", "INR")).toBe("₹104.74");
  expect(format("61.005992", "%")).toBe("61.01%");
  expect(format("810.000000000", "g")).toBe("810 g");
  expect(format("2.571429", "days")).toBe("2.57 days");
  expect(format("0.000001", "g")).toBe("0.000001 g");
  expect(formatCompactINR("39338677.75")).toEqual({
    compact: "₹3.93 Cr",
    exact: "₹3,93,38,677.75",
  });
});

it("bounds short windows, handles leap dates and omits unset filters", () => {
  const short: Release = { ...c, coverage: ["2024-02-25", "2024-02-29"] };
  expect(dates(short).start).toBe("2024-02-25");
  expect(shift(dates(short).through, 1)).toBe("2024-03-01");
  expect(query({ segment: "", revision: 0, outlet_id: 2, category_id: 5 })).toBe(
    "?category_id=5&outlet_id=2&revision=0",
  );
});

it("rejects invalid API configuration and unauthorized bodies", async () => {
  mock.mockResolvedValueOnce(new Response("private", { status: 401 }));
  await expect(apiFetch("/workspace")).rejects.toThrow("session has expired");
  vi.stubEnv("NEXT_PUBLIC_API_BASE_URL", "https://example.invalid");
  await expect(apiFetch("/workspace")).rejects.toThrow("API configuration error");
});

it("deduplicates requests, sends CSRF header, and invalidates on write", async () => {
  const api = new Session(c, "csrf-token-hex");
  mock
    .mockResolvedValueOnce(envelope())
    .mockResolvedValueOnce(envelope())
    .mockResolvedValueOnce(envelope());
  const a = api.get("events");
  const b = api.get("events");
  expect(a.promise).toBe(b.promise);
  await a.promise;
  await api.send("suppliers", { code: "fixture" }, "key-1234567890123456");
  expect(mock.mock.calls[1][1].headers.get("X-CSRF-Token")).toBe("csrf-token-hex");
  await api.get("events").promise;
  expect(mock).toHaveBeenCalledTimes(3);
});

it("rejects another revision and aborts unobserved work", async () => {
  const api = new Session(c, "csrf");
  mock.mockResolvedValueOnce(envelope({}, { ...c, revision: 7 }));
  await expect(api.get("sales").promise).rejects.toThrow("Workspace updated");
  mock.mockImplementation(() => new Promise(() => {}));
  api.get("trends").release();
  await Promise.resolve();
  expect(mock.mock.calls[1][1].signal.aborted).toBe(true);
});

it("ignores a late filtered response", async () => {
  let resolve!: (response: Response) => void;
  mock
    .mockImplementationOnce(
      () =>
        new Promise<Response>((r) => {
          resolve = r;
        }),
    )
    .mockResolvedValueOnce(envelope({ items: [{ id: 2 }] }));
  const api = new Session(c, "csrf");
  const view = (id: number) =>
    wrap(api, <Read path="events" params={{ id }}>{(d) => <Table rows={d.items} />}</Read>);
  const ui = render(view(1));
  expect(screen.getByRole("status")).toBeTruthy();
  ui.rerender(view(2));
  expect(await screen.findByText("2")).toBeTruthy();
  resolve(envelope({ items: [{ id: 1 }] }));
  await waitFor(() => expect(screen.queryByText("1")).toBeNull());
});

it("distinguishes failure, retry and empty results", async () => {
  mock
    .mockResolvedValueOnce(new Response(null, { status: 503 }))
    .mockResolvedValueOnce(envelope({ items: [] }));
  render(wrap(new Session(c, "csrf"), <Read path="events">{(d) => <Table rows={d.items} />}</Read>));
  fireEvent.click(await screen.findByText("Retry"));
  expect(await screen.findByText(/No records/)).toBeTruthy();
});

it("blocks all reference operations before network access", async () => {
  for (const release of ["A1", "A2", "B-small", "B-full"]) {
    const api = new Session({ ...c, release });
    expect(writable(api.scope)).toBe(false);
    await expect(api.send("suppliers", {})).rejects.toThrow("Read-only");
  }
  expect(mock).not.toHaveBeenCalled();
});

it("explains unavailable financial evidence", () => {
  render(<Metric item={{ id: "K08", unit: "INR", value: null, status: "unavailable", reason: "MISSING_COST" }} />);
  expect(screen.getByText("Gross profit")).toBeTruthy();
  expect(screen.getByText("Cost evidence unavailable")).toBeTruthy();
});

it("presents stored segments and abstentions", () => {
  const ui = render(<Profiles data={{ runs: [], reason: "NO_RUN" }} />);
  expect(screen.getByText("No model run recorded yet")).toBeTruthy();
  ui.rerender(
    <Profiles
      data={{
        runs: [
          {
            id: 7,
            status: "current",
            outcome: "selected",
            start: "2025-12-01",
            end: "2026-11-30",
            evidence: { profiles: [{ cluster: 0, count: 31, label: "Regulars", revenue: "12500" }] },
          },
        ],
      }}
    />,
  );
  expect(screen.getByText("31 customers")).toBeTruthy();
});

it("distinguishes stale forecasts and renders empty chart state gracefully", () => {
  render(
    <ForecastResult
      data={{
        run: { model: "Baseline", status: "stale", id: 1, unit: "portions", origin: "2026-11-30" },
        predictions: [{ day: "2026-12-01", value: "2" }],
        reason: "STALE_REVISION",
        evidence: null,
        assumptions: [],
        generated_at: "2026-12-01",
        uncertainty: "INSUFFICIENT_CALIBRATION",
      }}
    />,
  );
  expect(screen.getByText(/Workspace updated since last training/)).toBeTruthy();
  render(<ForecastSeriesChart title="History" unit="g" points={[{ day: "2026-01-01", value: null }]} />);
  expect(screen.getByText(/No values available/)).toBeTruthy();
});

it("renders administrator login without manual token input and restores authenticated session", async () => {
  mock
    .mockResolvedValueOnce(new Response(null, { status: 401 }))
    .mockResolvedValueOnce(
      Response.json({
        request_id: "login",
        authenticated: true,
        csrf_token: "csrf-abc",
        expires_at: "2026-12-21T00:00:00Z",
        user: {
          id: 1,
          username: "admin",
          email: "admin@chinar.local",
          display_name: "Chinar Admin",
          role: "administrator",
          permissions: ["read", "write"],
        },
      }),
    )
    .mockResolvedValueOnce(
      Response.json({
        request_id: "sess",
        authenticated: true,
        csrf_token: "csrf-abc",
        expires_at: "2026-12-21T00:00:00Z",
        user: {
          id: 1,
          username: "admin",
          email: "admin@chinar.local",
          display_name: "Chinar Admin",
          role: "administrator",
          permissions: ["read", "write"],
        },
      }),
    )
    .mockResolvedValueOnce(
      Response.json({
        request_id: "ws",
        workspace: c,
        benchmarks: [],
        user: null,
      }),
    );

  render(<Home />);
  expect(await screen.findByLabelText("Username or Email")).toBeTruthy();
  expect(screen.queryByLabelText("Operator token")).toBeNull();
  expect(screen.queryByText("System status")).toBeNull();

  fireEvent.change(screen.getByLabelText("Username or Email"), { target: { value: "admin" } });
  fireEvent.change(screen.getByLabelText("Password"), { target: { value: "SuperSecretPassword123" } });
  fireEvent.click(screen.getByRole("button", { name: /Sign in to Workspace/i }));

  expect(await screen.findByRole("heading", { level: 1, name: "Overview" })).toBeTruthy();
  expect(screen.queryByText("Active release")).toBeNull();
});

it("renders Reports hub and requests authoritative preview and export routes", async () => {
  mock
    .mockResolvedValueOnce(
      Response.json({
        request_id: "rep-1",
        context: c,
        report_type: "executive",
        title: "Executive Business Performance Report",
        start: "2025-12-01",
        end: "2026-12-01",
        outlet_id: null,
        outlet_label: "All Outlets",
        generated_at: "2026-12-01T10:00:00+05:30",
        currency: "INR",
        disclosure: "Simulated dataset disclosure",
        warnings: [],
        kpis: [{ key: "K03", label: "Net Revenue", value: "39338677.75", formatted: "₹3,93,38,677.75", unit: "INR" }],
        chart: null,
        secondary_chart: null,
        tables: [
          {
            title: "Period Performance Summary",
            columns: ["Period", "Net Revenue"],
            rows: [["Dec 2025", "₹31,25,000"]],
            total_rows: 1,
            truncated: false,
          },
        ],
      }),
    )
    .mockResolvedValueOnce(
      new Response(new Blob(["%PDF-1.4\n"], { type: "application/pdf" }), { status: 200 }),
    )
    .mockResolvedValueOnce(
      new Response(new Blob(["order_id,net_revenue\n1,550\n"], { type: "text/csv" }), { status: 200 }),
    )
    .mockResolvedValueOnce(
      new Response(new Blob(["PK\x03\x04"], { type: "application/zip" }), { status: 200 }),
    );

  const origCreateObjUrl = URL.createObjectURL;
  const origRevokeObjUrl = URL.revokeObjectURL;
  const clickSpy = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
  URL.createObjectURL = vi.fn(() => "blob:test-chinar");
  URL.revokeObjectURL = vi.fn();
  try {
    const client = new Session(c, "csrf-xyz");
    render(wrap(client, <Reports />));
    expect(await screen.findByText("Executive Business Performance Report")).toBeTruthy();
    expect(screen.getByText("₹3,93,38,677.75")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: /Download PDF Report/i }));
    await waitFor(() =>
      expect(mock.mock.calls.some(([u]) => String(u).includes("/reports/business"))).toBe(true),
    );
    fireEvent.click(screen.getByRole("button", { name: /Export Full CSV/i }));
    await waitFor(() =>
      expect(mock.mock.calls.some(([u]) => String(u).includes("/exports/sales_orders"))).toBe(true),
    );
    fireEvent.click(screen.getByRole("button", { name: /Power BI Package/i }));
    await waitFor(() =>
      expect(mock.mock.calls.some(([u]) => String(u).includes("/reports/snapshot"))).toBe(true),
    );
  } finally {
    clickSpy.mockRestore();
    URL.createObjectURL = origCreateObjUrl;
    URL.revokeObjectURL = origRevokeObjUrl;
  }
});
