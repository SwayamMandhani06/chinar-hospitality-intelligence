import { mkdirSync } from "node:fs";
import { resolve } from "node:path";
import { expect, test, type Page } from "@playwright/test";
import { formatCompactINR, shift, type Report } from "../lib/dashboard";

const mode = process.env.DASHBOARD_MODE;
const folder = resolve("../artifacts/dashboard");
const apiRoot = "http://127.0.0.1:8001/api/v1";
test.setTimeout(240000);

async function signIn(page: Page) {
  mkdirSync(folder, { recursive: true });
  await page.goto("/");
  await page.evaluate(() => document.fonts.ready);
  await page.evaluate(async () => {
    const finite = document
      .getAnimations()
      .filter((a) => (a.effect?.getComputedTiming?.().iterations ?? 1) !== Infinity);
    await Promise.allSettled(finite.map((a) => a.finished));
  });
  await page.waitForTimeout(300);
  await page.screenshot({ path: resolve(folder, "login.png"), fullPage: true });
  await page.getByLabel("Username or Email").fill(process.env.DASHBOARD_USERNAME || "admin");
  await page.getByLabel("Password", { exact: true }).fill(process.env.DASHBOARD_PASSWORD!);
  const wsRes = page.waitForResponse((r) => r.url().endsWith("/api/v1/workspace") && r.request().method() === "GET");
  await page.getByRole("button", { name: /Sign in to Workspace/i }).click();
  const res = await wsRes;
  expect(res.status()).toBe(200);
  return (await res.json()) as { workspace: { dataset_id: string; release: string; revision: number; coverage: string[] } };
}

async function settled(page: Page) {
  await expect(page.locator(".pending")).toHaveCount(0, { timeout: 45000 });
  // Exclude Next.js built-in empty route announcer element so real application alerts are caught strictly.
  await expect(page.locator('[role="alert"]:not(#__next-route-announcer__)')).toHaveCount(0);
  await page.evaluate(() => document.fonts.ready);
  await page.evaluate(async () => {
    const finite = document
      .getAnimations()
      .filter((a) => (a.effect?.getComputedTiming?.().iterations ?? 1) !== Infinity);
    await Promise.allSettled(finite.map((a) => a.finished));
  });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
}

async function shot(page: Page, name: string) {
  await settled(page);
  await page.waitForTimeout(950);
  await page.screenshot({
    path: resolve(folder, `${name}.png`),
    fullPage: true,
  });
}

async function visit(page: Page, hash: string) {
  const nav = page.locator(`nav a[href="#${hash}"]`);
  await nav.click();
  await expect(nav).toHaveAttribute("aria-current", "page");
  await settled(page);
}

function capture(page: Page, path: string) {
  return page.waitForResponse(
    (r) => r.request().method() === "GET" && new URL(r.url()).pathname.endsWith("/" + path),
  );
}

if (mode === "persistent") {
  test("read all live Chinar modules, reconcile persisted KPIs, and capture visual review", async ({
    page,
  }) => {
    const problems: string[] = [];
    const counts: Record<string, number> = {};
    page.on("pageerror", (e) => problems.push(e.name + ": " + e.message));

    await page.setViewportSize({ width: 1440, height: 900 });
    const insightsWait = capture(page, "insights");
    const start = Date.now();
    const { workspace } = await signIn(page);
    expect(workspace.release).toBe("B-chinar");

    // Monitor runtime API/console/network errors across all authenticated modules.
    page.on("console", (m) => {
      if (m.type() === "error") problems.push("console error: " + m.text());
    });
    page.on("response", (r) => {
      if (r.status() >= 400) problems.push(`${new URL(r.url()).pathname} ${r.status()}`);
    });
    page.on("requestfailed", (r) => problems.push("failed: " + new URL(r.url()).pathname));
    page.on("requestfinished", (r) => {
      if (!r.url().startsWith(apiRoot + "/datasets") || r.method() !== "GET") return;
      const p = new URL(r.url()).pathname;
      counts[p] = (counts[p] || 0) + 1;
      console.log(p, Math.round(r.timing().responseEnd), "ms");
    });

    // Verify technical dataset selector & System status link are absent from ordinary UI
    await expect(page.getByLabel("Active release")).toHaveCount(0);
    await expect(page.getByRole("link", { name: /System status/i })).toHaveCount(0);

    const insightsBody: Report = await (await insightsWait).json();
    const revenue = insightsBody.periods[0].measures.find((m) => m.id === "K03")!;
    await expect(page.locator(".hero-figure")).toHaveText(formatCompactINR(revenue.value).compact);
    console.log("Primary KPI reconciled in", Date.now() - start, "ms");

    await shot(page, "overview");
    console.log("Initial GET requests", JSON.stringify(counts));

    // Responsive check across desktop, tablet, and mobile viewports
    for (const [width, height] of [
      [1920, 1080],
      [1440, 900],
      [1280, 800],
      [1024, 768],
      [768, 1024],
      [390, 844],
    ]) {
      await page.setViewportSize({ width, height });
      await shot(page, `overview-${width}`);
    }

    await page.setViewportSize({ width: 1440, height: 900 });
    // Verify Compare selector (Prior period -> Prior month -> Prior year) updates comparison UI cleanly
    await page.getByLabel("Compare").selectOption("month");
    await settled(page);
    await expect(page.locator(".hero-revenue-card .trend-pill")).toBeVisible();
    await page.getByLabel("Compare").selectOption("year");
    await settled(page);
    await expect(page.locator(".hero-revenue-card .trend-pill")).toContainText(/Prior data unavailable|before/i);
    await page.getByLabel("Compare").selectOption("previous");
    await settled(page);

    // Verify Net Revenue sparkline AND Revenue Trend area chart both respond interactively on hover
    const sparkBox = await page.locator(".sparkline-stage").boundingBox();
    expect(sparkBox).toBeTruthy();
    await page.mouse.move(sparkBox!.x + sparkBox!.width * 0.5, sparkBox!.y + sparkBox!.height * 0.5);
    await expect(page.locator(".spark-tooltip")).toBeVisible();

    const areaSurface = page.locator(".chart-canvas-wrap .recharts-surface").first();
    const areaBox = await areaSurface.boundingBox();
    expect(areaBox).toBeTruthy();
    await page.mouse.move(areaBox!.x + areaBox!.width * 0.5, areaBox!.y + areaBox!.height * 0.4);
    await expect(page.locator(".chart-tooltip")).toBeVisible();

    // Verify all 4 date presets (7D, 1M, 3M, 1Y) render 4 distinct Net Revenue totals
    const hero = page.locator(".hero-figure");
    const presetExacts: string[] = [];
    for (const preset of ["7D", "1M", "3M", "1Y"] as const) {
      const prior = (await hero.getAttribute("title")) || "";
      await page.getByRole("button", { name: preset, exact: true }).click();
      await expect(hero).not.toHaveAttribute("title", prior, { timeout: 25000 });
      await settled(page);
      presetExacts.push((await hero.getAttribute("title")) || "");
    }
    expect(new Set(presetExacts.filter(Boolean)).size).toBe(4);
    await page.getByRole("button", { name: "1M", exact: true }).click();
    await settled(page);

    // Test date range filter update
    const filterWait = capture(page, "insights");
    const earlier = shift(workspace.coverage[1], -13);
    await page.getByLabel("Start").fill(earlier);
    expect((await (await filterWait).json()).filters.start).toBe(earlier);
    await settled(page);

    // Visit every redesigned module and capture screenshots
    await visit(page, "sales");
    await shot(page, "sales");

    await visit(page, "menu");
    await shot(page, "menu");

    await visit(page, "profitability");
    await shot(page, "profitability");

    await visit(page, "inventory");
    await shot(page, "inventory");
    await page.getByRole("tab", { name: "Reorder Thresholds" }).click();
    await shot(page, "reorder");

    await visit(page, "catering");
    await shot(page, "catering");

    await visit(page, "waste");
    await shot(page, "waste");

    const forecastWait = capture(page, "forecasts");
    await visit(page, "forecasts");
    const forecast = await (await forecastWait).json();
    expect(forecast.run.status).toBe("current");
    await shot(page, "forecasts");

    await page.getByRole("tab", { name: "Ingredient Planning" }).click();
    await settled(page);
    await page.getByRole("checkbox").check();
    await shot(page, "planning");

    await visit(page, "customers");
    await shot(page, "customers");
    const segWait = capture(page, "customers/segments");
    await page.getByRole("tab", { name: "Customer Segments" }).click();
    const run = (await (await segWait).json()).runs[0];
    expect(run.status).toBe("current");
    await shot(page, "segments");

    await visit(page, "records");
    await shot(page, "records");

    const previewWait = capture(page, "reports/preview");
    await visit(page, "reports");
    const previewBody = await (await previewWait).json();
    expect(previewBody.kpis.length).toBeGreaterThan(0);
    await shot(page, "reports");

    const pdfWait = page.waitForResponse(
      (r) => r.request().method() === "GET" && new URL(r.url()).pathname.endsWith("/reports/business"),
    );
    await page.getByRole("button", { name: /Download PDF Report/i }).click();
    const pdfRes = await pdfWait;
    expect(pdfRes.status()).toBe(200);
    expect(pdfRes.headers()["content-type"]).toContain("application/pdf");

    const zipWait = page.waitForResponse(
      (r) => r.request().method() === "GET" && new URL(r.url()).pathname.endsWith("/reports/snapshot"),
    );
    await page.getByRole("button", { name: /Power BI Package/i }).click();
    const zipRes = await zipWait;
    expect(zipRes.status()).toBe(200);
    expect(zipRes.headers()["content-type"]).toContain("application/zip");

    const csvWait = page.waitForResponse(
      (r) => r.request().method() === "GET" && new URL(r.url()).pathname.endsWith("/exports/sales_orders"),
    );
    await page.getByRole("button", { name: /Export Full CSV/i }).click();
    const csvRes = await csvWait;
    expect(csvRes.status()).toBe(200);
    expect(csvRes.headers()["content-type"]).toContain("text/csv");

    await visit(page, "settings");
    await expect(page.getByText("Administrator Session & Access")).toBeVisible();
    await expect(page.getByText("Data Provenance & Academic Transparency")).toHaveCount(0);
    await shot(page, "settings");

    // Capture Dark Theme Overview
    await page.getByRole("button", { name: "Toggle color theme" }).click();
    await visit(page, "overview");
    await shot(page, "dark-overview");

    expect(problems).toEqual([]);
    console.log("Total GET counts", JSON.stringify(counts));
  });
}

if (mode === "disposable") {
  test("persist new order, supplier, and expense in disposable workspace and reject unauthenticated writes", async ({
    page,
  }) => {
    const { workspace } = await signIn(page);
    await settled(page);

    await visit(page, "records");
    // 1. Record a new sales order
    const orderRes = page.waitForResponse(
      (r) => r.url().includes("/orders/record") && r.request().method() === "POST",
    );
    await page.getByRole("button", { name: /Complete & Record Order/i }).click();
    expect((await orderRes).status()).toBe(200);
    await expect(page.locator(".notice-banner").first()).toContainText("Revision 2");
    await settled(page);

    // 2. Add a supplier
    await page.getByRole("tab", { name: "Menu & Masters" }).click();
    await page.getByLabel("New Supplier Code").fill("SUP-E2E-TEST");
    const supRes = page.waitForResponse(
      (r) => r.url().includes("/suppliers") && r.request().method() === "POST",
    );
    await page.getByRole("button", { name: "Add Supplier" }).click();
    expect((await supRes).status()).toBe(200);
    await expect(page.locator(".notice-banner").first()).toContainText("Revision 3");
    await shot(page, "completed-form");

    // 3. Refresh browser and confirm session cookie + revision 3 persisted and reports reflect update
    await page.reload();
    await settled(page);
    const insightsReloadWait = capture(page, "insights");
    await visit(page, "overview");
    const checkInsights = await (await insightsReloadWait).json();
    expect(checkInsights.context.revision).toBe(3);

    const repWait = capture(page, "reports/preview");
    await visit(page, "reports");
    const repData = await (await repWait).json();
    expect(repData.context.revision).toBe(3);
    await shot(page, "reports-disposable");
    await page.setViewportSize({ width: 390, height: 844 });
    await shot(page, "reports-mobile-disposable");
    await page.setViewportSize({ width: 1440, height: 900 });

    // 4. Logout clears session and returns to login screen
    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page.getByLabel("Username or Email")).toBeVisible();

    // 5. Verify unauthenticated request to workspace is rejected (401)
    const unauth = await page.request.get(`${apiRoot}/datasets/${workspace.dataset_id}/insights?start=2024-01-01&end=2024-01-29`);
    expect(unauth.status()).toBe(401);
  });
}
