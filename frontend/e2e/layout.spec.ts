import { expect, test } from "@playwright/test";

// Isolated transport fixtures for layout, error recovery, theme, and accessibility regression.
test("isolated shell handles login, all 12 views, recovery, theme toggle, and responsive widths", async ({
  page,
}) => {
  const base = "http://127.0.0.1:8001/api/v1";
  const context = {
    release: "B-chinar",
    dataset_id: "B-chinar-fixture",
    source_type: "simulated",
    name: "Chinar Hospitality Workspace",
    revision: 1,
    coverage: ["2025-12-01", "2026-11-30"],
    units: "INR",
    currency: "INR",
    version: "1.0",
    import_mode: "workspace_seed",
    limitations: "Simulated dataset",
    capabilities: ["outlet", "supplier", "dish", "category", "ingredient", "customer", "sales_order"],
  };
  const user = {
    id: 1,
    username: "admin",
    email: "admin@chinar.local",
    display_name: "Chinar Admin",
    role: "administrator",
    permissions: ["read", "write", "import", "export"],
  };
  const periods = ["2026-11-29", "2026-11-30"].map((start, i) => ({
    key: start,
    label: start,
    start,
    end: "2026-12-01",
    coverage: "complete",
    peak: i === 1,
    rank: i + 1,
    measures: [
      "K01",
      "K03",
      "K04",
      "K05",
      "K07",
      "K08",
      "K09",
      "K10",
      "K11",
      "K13",
      "K29",
      "K30.cancelled",
      "K33",
    ].map((id) => ({
      id,
      value: String((i + 1) * 1000),
      unit: id === "K04" || id === "K30.cancelled" ? "orders" : id === "K09" || id === "K11" ? "%" : "INR",
      reason: null,
      status: "ok",
    })),
  }));

  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.name + ":" + e.message));

  let loggedIn = false;
  let outage = true;
  await page.route(base + "/**", async (route) => {
    const url = new URL(route.request().url());
    const path = url.pathname;
    if (path.endsWith("/auth/login")) {
      loggedIn = true;
      await route.fulfill({
        json: {
          request_id: "login",
          authenticated: true,
          user,
          csrf_token: "csrf-fixture",
          expires_at: "2026-12-30T00:00:00Z",
        },
      });
      return;
    }
    if (path.endsWith("/auth/session")) {
      if (!loggedIn) {
        await route.fulfill({ status: 401, json: { code: "AUTH_REQUIRED" } });
      } else {
        await route.fulfill({
          json: {
            request_id: "sess",
            authenticated: true,
            user,
            csrf_token: "csrf-fixture",
            expires_at: "2026-12-30T00:00:00Z",
          },
        });
      }
      return;
    }
    if (path.endsWith("/workspace")) {
      await route.fulfill({ json: { request_id: "ws", workspace: context, benchmarks: [], user } });
      return;
    }
    if (path.endsWith("/reports/preview")) {
      await route.fulfill({
        json: {
          request_id: "rep-fixture",
          context,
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
          kpis: [{ key: "K03", label: "Net Revenue", value: "1000", formatted: "₹1,000", unit: "INR" }],
          chart: null,
          secondary_chart: null,
          tables: [{ title: "Summary", columns: ["Period", "Net Revenue"], rows: [["2025-12", "₹1,000"]], total_rows: 1, truncated: false }],
        },
      });
      return;
    }
    if (outage && path.endsWith("/sales/trends")) {
      outage = false;
      await route.fulfill({ status: 503, json: { code: "DATABASE_UNAVAILABLE" } });
      return;
    }
    await route.fulfill({
      json: {
        request_id: "layout",
        context,
        periods,
        warnings: [],
        truncated: false,
        items: [{ id: 1, name: "Mutton Seekh Kebabs", unit: "g", unit_price: "550", closing: "20", usable: "10", lots: [{ remaining: "10" }] }],
        delivered: 0,
        total_events: 0,
        incidents: 0,
        cost: null,
        rates: [],
        reviews: [],
        targets: ["demand", "revenue"],
        horizons: { day: 7, week: 4 },
        cohorts: [],
        buyers: [],
        totals: null,
        restrictions: [],
        reason: "NO_RUN",
        runs: [],
        points: [],
        eligibility: "ELIGIBLE",
        profile: {},
      },
    });
  });

  await page.goto("/");
  await page.getByLabel("Username or Email").fill("admin");
  await page.getByLabel("Password", { exact: true }).fill("fixture-password-123");
  await page.getByRole("button", { name: /Sign in to Workspace/i }).click();

  await expect(page.getByRole("heading", { level: 1, name: "Overview" })).toBeVisible();
  await page.getByRole("button", { name: "Retry" }).click();
  await expect(page.locator('[role="alert"]:not(#__next-route-announcer__)')).toHaveCount(0);

  await page.emulateMedia({ reducedMotion: "reduce" });
  for (const [width, height] of [
    [1920, 1080],
    [1440, 900],
    [1280, 800],
    [1024, 768],
    [768, 1024],
    [390, 844],
  ]) {
    await page.setViewportSize({ width, height });
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  }

  // Test dark theme toggle
  await page.getByRole("button", { name: "Toggle color theme" }).click();
  await expect(page.locator(".chinar-root")).toHaveAttribute("data-theme", "dark");

  await page.setViewportSize({ width: 1280, height: 800 });
  for (const key of [
    "sales",
    "menu",
    "profitability",
    "inventory",
    "catering",
    "waste",
    "forecasts",
    "customers",
    "records",
    "reports",
    "settings",
  ]) {
    await page.locator(`nav a[href="#${key}"]`).click();
    await expect(page.locator("nav a[aria-current='page']")).toHaveAttribute("href", `#${key}`);
    await expect(page.locator(".pending")).toHaveCount(0);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  }
  expect(errors).toEqual([]);
});
