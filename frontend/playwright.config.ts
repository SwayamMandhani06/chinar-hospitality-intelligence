import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  use: {
    baseURL: "http://127.0.0.1:3001",
    channel: process.env.PLAYWRIGHT_CHANNEL || undefined,
  },
  expect: { timeout: 15000 },
});
