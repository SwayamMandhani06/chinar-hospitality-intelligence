import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import Home from "../app/page";
import { checkService } from "../lib/api";

const base = "http://127.0.0.1:8001/api/v1";
const fetchMock = vi.fn();

beforeEach(() => {
  vi.stubEnv("NEXT_PUBLIC_API_BASE_URL", base);
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  cleanup();
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
  fetchMock.mockReset();
});

describe("connectivity checks", () => {
  it("renders the shell and pending state before any response", () => {
    fetchMock.mockImplementation(() => new Promise(() => {}));
    render(<Home />);
    expect(screen.getByText("Chinar Intelligence")).toBeTruthy();
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("System status");
    expect(screen.getAllByText("Checking…")).toHaveLength(2);
    expect(screen.getByRole("button").hasAttribute("disabled")).toBe(true);
    expect(screen.getByText(/Datasets and analytics/)).toBeTruthy();
  });

  it("requests both endpoints and displays live response states", async () => {
    fetchMock.mockResolvedValueOnce(Response.json({ status: "ok" }))
      .mockResolvedValueOnce(Response.json({ status: "ready" }));
    render(<Home />);
    expect(await screen.findAllByText("Connected")).toHaveLength(2);
    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([base + "/health", base + "/ready"]);
  });

  it("does not attribute a network outage to PostgreSQL", async () => {
    fetchMock.mockRejectedValue(new TypeError("network"));
    render(<Home />);
    expect(await screen.findByText("Unavailable")).toBeTruthy();
    expect(screen.getByText("Unverified")).toBeTruthy();
  });

  it("identifies a database outage and recovers on retry", async () => {
    fetchMock.mockResolvedValueOnce(Response.json({ status: "ok" }))
      .mockResolvedValueOnce(Response.json({ code: "DATABASE_UNAVAILABLE" }, { status: 503 }))
      .mockResolvedValueOnce(Response.json({ status: "ok" }))
      .mockResolvedValueOnce(Response.json({ status: "ready" }));
    render(<Home />);
    expect(await screen.findByText("Unavailable")).toBeTruthy();
    expect(screen.getByText("Connected")).toBeTruthy();
    fireEvent.click(screen.getByRole("button"));
    expect(await screen.findByText("Both services are reachable.")).toBeTruthy();
    expect(fetchMock).toHaveBeenCalledTimes(4);
  });

  it("rejects an unexpected successful payload or unrelated error", async () => {
    fetchMock.mockResolvedValueOnce(Response.json({ status: "ok" }))
      .mockResolvedValueOnce(Response.json({ code: "OTHER" }, { status: 503 }));
    expect(await checkService("ready")).toBe("unknown");
    expect(await checkService("ready")).toBe("unknown");
  });

  it("refuses missing configuration and embedded credentials", async () => {
    expect(await checkService("health", "")).toBe("unknown");
    expect(await checkService("ready", "http://user@localhost")).toBe("unknown");
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
