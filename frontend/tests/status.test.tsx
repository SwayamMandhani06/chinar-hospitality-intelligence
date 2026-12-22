import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { checkService } from "../lib/api";

const base = "http://127.0.0.1:8001/api/v1";
const fetchMock = vi.fn();

beforeEach(() => {
  vi.stubEnv("NEXT_PUBLIC_API_BASE_URL", base);
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
  fetchMock.mockReset();
});

it("verifies backend health and readiness probes", async () => {
  fetchMock
    .mockResolvedValueOnce(Response.json({ status: "ok" }))
    .mockResolvedValueOnce(Response.json({ status: "ready" }));
  expect(await checkService("health")).toBe("up");
  expect(await checkService("ready")).toBe("up");
  expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([base + "/health", base + "/ready"]);
});

it("detects database unavailability and network errors", async () => {
  fetchMock
    .mockResolvedValueOnce(Response.json({ code: "DATABASE_UNAVAILABLE" }, { status: 503 }))
    .mockRejectedValueOnce(new TypeError("network"));
  expect(await checkService("ready")).toBe("down");
  expect(await checkService("health")).toBe("down");
});

it("rejects unexpected payloads and embedded credentials", async () => {
  fetchMock.mockResolvedValueOnce(Response.json({ code: "OTHER" }, { status: 503 }));
  expect(await checkService("ready")).toBe("unknown");
  expect(await checkService("health", "")).toBe("unknown");
  expect(await checkService("ready", "http://user@localhost")).toBe("unknown");
});
