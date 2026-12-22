"use client";

import Image from "next/image";
import { FormEvent, useState } from "react";
import { ArrowRight, Eye, EyeOff, Lock, ShieldCheck } from "lucide-react";
import { loginAdmin, type SessionInfo } from "../lib/dashboard";
import { FallingLeaves } from "./leaves";

export function LoginScreen({
  initialNotice,
  onAuthenticated,
}: {
  initialNotice?: string;
  onAuthenticated: (s: SessionInfo) => void;
}) {
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [showPass, setShowPass] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(initialNotice || "");

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!identifier.trim() || !password) {
      setError("Enter both administrator username or email and password.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const sess = await loginAdmin(identifier.trim(), password);
      onAuthenticated(sess);
    } catch (err) {
      setError((err as Error).message || "Sign-in failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="login-shell">
      <section className="login-showcase" aria-label="Chinar Hospitality">
        <FallingLeaves variant="showcase" />
        <div className="login-showcase-inner">
          <div className="login-hero-seal">
            <Image
              src="/chinar-logo.png"
              alt="Chinar Hospitality & Catering Service"
              width={220}
              height={220}
              unoptimized
              priority
              className="login-hero-logo"
            />
          </div>
          <div className="login-editorial">
            <h1>Hospitality &amp; Business Intelligence</h1>
          </div>
        </div>
      </section>

      <section className="login-panel" aria-label="Administrator sign in">
        <FallingLeaves variant="canvas" />
        <div className="login-card">
          <div className="login-card-header">
            <span className="pill-badge neutral">
              <ShieldCheck size={14} aria-hidden="true" />
              Administrator Portal
            </span>
            <h2>Sign in to Workspace</h2>
          </div>

          {error && (
            <div className="alert-banner" role="alert">
              {error}
            </div>
          )}

          <form onSubmit={submit} className="login-form" noValidate>
            <label className="field-control">
              <span>Username or Email</span>
              <input
                type="text"
                name="identifier"
                autoComplete="username"
                value={identifier}
                onChange={(e) => setIdentifier(e.target.value)}
                placeholder="admin or admin@chinar.local"
                disabled={busy}
                required
              />
            </label>

            <label className="field-control">
              <span>Password</span>
              <div className="password-wrap">
                <input
                  type={showPass ? "text" : "password"}
                  name="password"
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter password"
                  disabled={busy}
                  required
                />
                <button
                  type="button"
                  className="password-eye"
                  aria-label={showPass ? "Hide password" : "Show password"}
                  onClick={() => setShowPass((v) => !v)}
                >
                  {showPass ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </label>

            <button type="submit" className="btn-primary login-submit" disabled={busy}>
              <Lock size={15} aria-hidden="true" />
              {busy ? "Verifying session..." : "Sign in to Workspace"}
              <ArrowRight size={15} aria-hidden="true" />
            </button>
          </form>
        </div>
      </section>
    </main>
  );
}
