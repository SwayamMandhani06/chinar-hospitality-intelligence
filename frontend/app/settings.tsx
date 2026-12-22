"use client";

import { Download, Moon, Shield, Sun } from "lucide-react";
import { label } from "../lib/dashboard";
import { useWorkspace as useWs } from "./ui";

export function Settings() {
  const { client, user, theme, setTheme } = useWs();

  return (
    <div className="module-stack">
      <div className="overview-split">
        <section className="surface-card">
          <div className="card-header-row">
            <h2>Administrator Session &amp; Access</h2>
            <Shield size={18} className="muted" aria-hidden="true" />
          </div>
          {user && (
            <dl className="facts-grid">
              <div className="fact-item">
                <dt>Administrator</dt>
                <dd>{user.display_name}</dd>
              </div>
              <div className="fact-item">
                <dt>Username</dt>
                <dd>{user.username}</dd>
              </div>
              <div className="fact-item">
                <dt>Email</dt>
                <dd>{user.email}</dd>
              </div>
              <div className="fact-item">
                <dt>Role</dt>
                <dd>
                  <span className="pill-badge sage">{label(user.role)}</span>
                </dd>
              </div>
              <div className="fact-item">
                <dt>Authorized Capabilities</dt>
                <dd>{user.permissions.map(label).join(", ")}</dd>
              </div>
            </dl>
          )}
        </section>

        <section className="surface-card">
          <h2>Workspace &amp; Appearance</h2>
          <div className="settings-list">
            <div className="setting-row">
              <div>
                <strong>Interface Theme</strong>
              </div>
              <button
                type="button"
                className="btn-secondary"
                onClick={() => setTheme(theme === "light" ? "dark" : "light")}
              >
                {theme === "light" ? <Moon size={15} /> : <Sun size={15} />}
                {theme === "light" ? "Switch to Dark" : "Switch to Light"}
              </button>
            </div>

            <div className="setting-row">
              <div>
                <strong>Export Current Business Workbook</strong>
              </div>
              <button type="button" className="btn-primary" onClick={() => void client.downloadWorkbook()}>
                <Download size={15} /> Download Snapshot
              </button>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
