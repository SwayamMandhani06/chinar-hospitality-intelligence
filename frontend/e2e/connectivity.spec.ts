import { expect, test } from "@playwright/test";

test("backend liveness/readiness and client-facing login entry without public status screen", async ({
  page,
  request,
}) => {
  const unavailable = process.env.EXPECT_DB_DOWN === "1";
  const endpoint = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8001/api/v1";

  const health = await request.get(endpoint + "/health");
  expect(health.status()).toBe(200);
  expect(await health.json()).toEqual({ status: "ok" });

  const ready = await request.get(endpoint + "/ready");
  expect(ready.status()).toBe(unavailable ? 503 : 200);
  expect(await ready.json()).toMatchObject(
    unavailable ? { code: "DATABASE_UNAVAILABLE" } : { status: "ready" },
  );

  // Public System Status page is removed from client-facing routes
  const statusPage = await page.goto("/status");
  expect(statusPage?.status()).toBe(404);

  // Root renders Administrator login cleanly at desktop and mobile widths
  await page.goto("/");
  await expect(page.getByLabel("Username or Email")).toBeVisible();
  await expect(page.getByLabel("Password", { exact: true })).toBeVisible();
  await expect(page.getByLabel("Operator token")).toHaveCount(0);
  await expect(page.getByRole("link", { name: /System status/i })).toHaveCount(0);

  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});
