import { expect, test } from "@playwright/test";

test("the browser reads liveness and real database readiness", async ({ page }) => {
  const unavailable = process.env.EXPECT_DB_DOWN === "1";
  const endpoint = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8001/api/v1";
  const [health, ready] = await Promise.all([
    page.waitForResponse(endpoint + "/health"),
    page.waitForResponse(endpoint + "/ready"),
    page.goto("/"),
  ]);
  expect(health.status()).toBe(200);
  expect(health.fromServiceWorker()).toBe(false);
  expect(await health.json()).toEqual({ status: "ok" });
  expect(ready.fromServiceWorker()).toBe(false);
  expect(ready.status()).toBe(unavailable ? 503 : 200);
  expect(await ready.json()).toMatchObject(
    unavailable ? { code: "DATABASE_UNAVAILABLE" } : { status: "ready" },
  );
  const api = page.getByRole("listitem").filter({ hasText: "Application API" });
  const db = page.getByRole("listitem").filter({ hasText: "PostgreSQL" });
  await expect(api).toContainText("Connected");
  await expect(db).toContainText(unavailable ? "Unavailable" : "Connected");
  await page.setViewportSize({ width: 375, height: 760 });
  const retry = page.waitForResponse(endpoint + "/ready");
  await page.getByRole("button", { name: "Check again" }).click();
  expect((await retry).status()).toBe(unavailable ? 503 : 200);
  await expect(db).toContainText(unavailable ? "Unavailable" : "Connected");
  expect(await page.evaluate(() => document.body.scrollWidth <= innerWidth)).toBe(true);
});
