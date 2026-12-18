"use client";

import { useEffect, useState } from "react";
import { checkService, type Result } from "../lib/api";

type Snapshot = { api: Result; database: Result; time: Date };

function Service({
  name, detail, state,
}: { name: string; detail: string; state?: Result }) {
  const label = state === "up" ? "Connected" : state === "down" ? "Unavailable" :
    state === "unknown" ? "Unverified" : "Checking…";
  return (
    <li className="service flex items-center justify-between gap-3">
      <div><h2>{name}</h2><p>{detail}</p></div>
      <span className="badge" data-state={state}>{label}</span>
    </li>
  );
}

export function Connectivity() {
  const [attempt, setAttempt] = useState(0);
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);

  useEffect(() => {
    let current = true;
    Promise.all([checkService("health"), checkService("ready")]).then(([api, database]) => {
      if (current) setSnapshot({ api, database, time: new Date() });
    });
    return () => { current = false; };
  }, [attempt]);

  const message = !snapshot ? "Checking services…" :
    snapshot.api !== "up" ? "Check the API address and start the backend, then retry." :
    snapshot.database === "down" ? "The API is responding. Check PostgreSQL and retry." :
    snapshot.database === "unknown" ? "The database check returned no usable result." :
    "Both services are reachable.";

  return (
    <section className="panel" aria-label="Connectivity">
      <ul aria-live="polite" aria-busy={!snapshot}>
        <Service name="Application API" detail="FastAPI process" state={snapshot?.api} />
        <Service name="PostgreSQL" detail="Database connection" state={snapshot?.database} />
      </ul>
      <div className="actions flex flex-wrap items-center justify-between gap-4">
        <div role="status">
          <p>{message}</p>
          {snapshot && <small>Last checked at {snapshot.time.toLocaleTimeString()}</small>}
        </div>
        <button type="button" disabled={!snapshot} onClick={() => {
          setSnapshot(null);
          setAttempt(attempt + 1);
        }}>
          <svg aria-hidden="true" width="17" height="17" viewBox="0 0 24 24" fill="none"
            stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M20 11a8 8 0 1 0-2 6M20 4v7h-7"/>
          </svg>
          Check again
        </button>
      </div>
    </section>
  );
}
