export type Check = "health" | "ready";
export type Result = "up" | "down" | "unknown";

export async function checkService(
  check: Check,
  base = process.env.NEXT_PUBLIC_API_BASE_URL,
): Promise<Result> {
  if (!base) return "unknown";
  try {
    const url = new URL(base);
    if (!["http:", "https:"].includes(url.protocol) || url.username || url.password ||
        url.search || url.hash) return "unknown";
    const response = await fetch(base.replace(/\/+$/, "") + "/" + check, {
      cache: "no-store",
      credentials: "omit",
      signal: AbortSignal.timeout(10000),
    });
    const body: unknown = await response.json();
    if (!body || typeof body !== "object") return "unknown";
    if (check === "ready" && response.status === 503 &&
        "code" in body && body.code === "DATABASE_UNAVAILABLE") return "down";
    if (response.status === 200 && "status" in body &&
        body.status === (check === "health" ? "ok" : "ready")) return "up";
    return "unknown";
  } catch {
    return check === "health" ? "down" : "unknown";
  }
}
