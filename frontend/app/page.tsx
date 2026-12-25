"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import {
  BarChart3,
  BookOpenText,
  ChefHat,
  FileText,
  Flame,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Package,
  PanelLeftClose,
  PanelLeftOpen,
  RefreshCw,
  Settings as SettingsIcon,
  Sun,
  TrendingUp,
  Users,
  Utensils,
} from "lucide-react";
import {
  dates,
  fetchSession,
  fetchWorkspace,
  formatShortDate,
  label,
  logoutAdmin,
  Session,
  shift,
  type AuthUser,
  type BenchmarkInfo,
  type Release,
} from "../lib/dashboard";
import { Brand } from "./brand";
import { MenuPerformance, Overview, Profit, Sales } from "./finance";
import { FallingLeaves } from "./leaves";
import { LoginScreen } from "./login";
import { Operations } from "./management";
import { Customers, Forecasts } from "./models";
import { Reports } from "./reports";
import { Catering, Inventory, Waste } from "./service";
import { Settings } from "./settings";
import { Lookup, Select, Workspace } from "./ui";

const PAGES = [
  { key: "overview", title: "Overview", group: "Performance", Icon: LayoutDashboard },
  { key: "sales", title: "Sales", group: "Performance", Icon: BarChart3 },
  { key: "menu", title: "Menu Performance", group: "Performance", Icon: ChefHat },
  { key: "profitability", title: "Profitability", group: "Performance", Icon: TrendingUp },
  { key: "inventory", title: "Inventory", group: "Operations", Icon: Package },
  { key: "catering", title: "Catering", group: "Operations", Icon: Utensils },
  { key: "waste", title: "Food Waste", group: "Operations", Icon: Flame },
  { key: "forecasts", title: "Forecasting", group: "Intelligence", Icon: TrendingUp },
  { key: "customers", title: "Customers", group: "Intelligence", Icon: Users },
  { key: "records", title: "Records", group: "Workspace", Icon: BookOpenText },
  { key: "reports", title: "Reports", group: "Workspace", Icon: FileText },
  { key: "settings", title: "Settings", group: "Workspace", Icon: SettingsIcon },
] as const;

type PageKey = (typeof PAGES)[number]["key"];

export default function Home() {
  const [booting, setBooting] = useState(true);
  const [csrfToken, setCsrfToken] = useState("");
  const [user, setUser] = useState<AuthUser | null>(null);
  const [workspace, setWorkspace] = useState<Release | null>(null);
  const [benchmarks, setBenchmarks] = useState<BenchmarkInfo[]>([]);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [theme, setTheme] = useState<"light" | "dark">("light");

  async function hydrate(flash = "") {
    setError("");
    if (flash) setNotice(flash);
    try {
      const sess = await fetchSession();
      if (!sess) {
        setUser(null);
        setWorkspace(null);
        setCsrfToken("");
        return;
      }
      setUser(sess.user);
      setCsrfToken(sess.csrf_token);
      const bundle = await fetchWorkspace();
      setWorkspace(bundle.workspace);
      setBenchmarks(bundle.benchmarks);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBooting(false);
    }
  }

  useEffect(() => {
    let active = true;
    async function boot() {
      try {
        const sess = await fetchSession();
        if (!active) return;
        if (!sess) {
          setUser(null);
          setWorkspace(null);
          setCsrfToken("");
          return;
        }
        setUser(sess.user);
        setCsrfToken(sess.csrf_token);
        const bundle = await fetchWorkspace();
        if (!active) return;
        setWorkspace(bundle.workspace);
        setBenchmarks(bundle.benchmarks);
      } catch (err) {
        if (active) setError((err as Error).message);
      } finally {
        if (active) setBooting(false);
      }
    }
    void boot();
    return () => {
      active = false;
    };
  }, []);

  async function handleLogout() {
    try {
      if (csrfToken) await logoutAdmin(csrfToken);
    } catch {
      // Clear local state regardless of network failure
    }
    setUser(null);
    setWorkspace(null);
    setCsrfToken("");
    setNotice("Signed out cleanly.");
  }

  if (booting) {
    return (
      <main className="boot-screen" data-theme={theme}>
        <div className="boot-card">
          <Brand />
          <p className="muted" role="status">
            Restoring administrator workspace...
          </p>
        </div>
      </main>
    );
  }

  if (!user || !workspace) {
    return (
      <div className="chinar-root" data-theme={theme}>
        <LoginScreen
          initialNotice={notice || error}
          onAuthenticated={(sess) => {
            setUser(sess.user);
            setCsrfToken(sess.csrf_token);
            setNotice("");
            setBooting(true);
            void hydrate();
          }}
        />
      </div>
    );
  }

  return (
    <div className="chinar-root" data-theme={theme}>
      <DashboardShell
        key={workspace.dataset_id}
        scope={workspace}
        csrfToken={csrfToken}
        user={user}
        benchmarks={benchmarks}
        notice={notice}
        theme={theme}
        setTheme={setTheme}
        logout={() => void handleLogout()}
        refresh={(msg) => hydrate(msg)}
      />
    </div>
  );
}

function DashboardShell({
  scope,
  csrfToken,
  user,
  benchmarks,
  notice,
  theme,
  setTheme,
  logout,
  refresh,
}: {
  scope: Release;
  csrfToken: string;
  user: AuthUser;
  benchmarks: BenchmarkInfo[];
  notice: string;
  theme: "light" | "dark";
  setTheme: (t: "light" | "dark") => void;
  logout: () => void;
  refresh: (message?: string) => Promise<void>;
}) {
  const client = useMemo(() => new Session(scope, csrfToken), [scope, csrfToken]);
  const mounted = useRef(false);
  const [view, setView] = useState<string>(() =>
    typeof window !== "undefined" ? window.location.hash.slice(1) : "overview",
  );
  const [mobileOpen, setMobileOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [filters, setFilters] = useState(() => dates(scope));
  const [preset, setPreset] = useState<"7D" | "1M" | "3M" | "1Y" | "custom">("1M");

  useEffect(() => {
    function onHash() {
      setView(window.location.hash.slice(1));
      setMobileOpen(false);
      window.scrollTo(0, 0);
      document.getElementById("main")?.focus();
    }
    mounted.current = true;
    window.addEventListener("hashchange", onHash);
    return () => {
      mounted.current = false;
      client.clear();
      window.removeEventListener("hashchange", onHash);
    };
  }, [client]);

  const activePage = (PAGES.find((p) => p.key === view)?.key ?? "overview") as PageKey;
  const activeTitle = PAGES.find((p) => p.key === activePage)?.title ?? "Overview";
  const showPeriodFilters = !["records", "forecasts", "settings"].includes(activePage);
  const showSegments = ["overview", "sales", "profitability", "customers"].includes(activePage);
  const validDates =
    filters.start >= scope.coverage[0] &&
    filters.through <= scope.coverage[1] &&
    filters.start <= filters.through;

  const queryParams = {
    start: filters.start,
    end: validDates ? shift(filters.through, 1) : "",
    outlet_id: filters.outlet_id,
    segment: showSegments ? filters.segment : "",
  };

  function applyPreset(next: "7D" | "1M" | "3M" | "1Y") {
    const [first, last] = scope.coverage;
    const daysBack = next === "7D" ? -6 : next === "1M" ? -27 : next === "3M" ? -89 : -364;
    const start = [first, shift(last, daysBack)].sort()[1];
    setPreset(next);
    setFilters({ ...filters, start, through: last });
  }

  function navigate(target: string) {
    window.location.hash = target;
    setView(target);
    setMobileOpen(false);
  }

  const ScreenMap: Record<PageKey, () => React.ReactNode> = {
    overview: () => <Overview />,
    sales: () => <Sales />,
    menu: () => <MenuPerformance />,
    profitability: () => <Profit />,
    inventory: () => <Inventory />,
    catering: () => <Catering />,
    waste: () => <Waste />,
    forecasts: () => <Forecasts />,
    customers: () => <Customers />,
    records: () => <Operations />,
    reports: () => <Reports />,
    settings: () => <Settings />,
  };

  return (
    <Workspace.Provider
      value={{
        client,
        filters: queryParams,
        through: filters.through,
        user,
        benchmarks,
        theme,
        setTheme,
        refresh: (msg) => {
          if (mounted.current) refresh(msg);
        },
        navigate,
      }}
    >
      <div className={`workspace-shell ${collapsed ? "is-collapsed" : ""}`}>
        <a
          className="skip-link"
          href="#main"
          onClick={(e) => {
            e.preventDefault();
            document.getElementById("main")?.focus();
          }}
        >
          Skip to main content
        </a>

        <aside className={`sidebar ${mobileOpen ? "is-open" : ""}`} aria-label="Workspace sidebar">
          <div className="sidebar-head">
            <Brand compact={collapsed} />
            <button
              type="button"
              className="icon-btn mobile-menu-btn"
              aria-label="Toggle navigation"
              aria-expanded={mobileOpen}
              onClick={() => setMobileOpen(!mobileOpen)}
            >
              <Menu size={18} />
            </button>
            <button
              type="button"
              className="icon-btn collapse-btn"
              aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
              onClick={() => setCollapsed(!collapsed)}
            >
              {collapsed ? <PanelLeftOpen size={16} /> : <PanelLeftClose size={16} />}
            </button>
          </div>

          <nav className="sidebar-nav" aria-label="Primary navigation">
            {PAGES.map(({ key, title, group, Icon }, idx) => {
              const showGroup = idx === 0 || PAGES[idx - 1].group !== group;
              return (
                <div key={key} className="nav-group-item">
                  {showGroup && !collapsed && <span className="nav-group-label">{group}</span>}
                  <a
                    href={`#${key}`}
                    onClick={() => setMobileOpen(false)}
                    aria-current={activePage === key ? "page" : undefined}
                    title={collapsed ? title : undefined}
                  >
                    <Icon size={18} aria-hidden="true" />
                    {!collapsed && <span>{title}</span>}
                  </a>
                </div>
              );
            })}
          </nav>

          <div className="sidebar-foot">
            {!collapsed && (
              <div className="sidebar-user">
                <strong>{user.display_name}</strong>
                <span>{label(user.role)}</span>
              </div>
            )}
            <button type="button" className="signout-btn" onClick={logout} title="Sign out">
              <LogOut size={16} aria-hidden="true" />
              {!collapsed && <span>Sign out</span>}
            </button>
          </div>
        </aside>

        <main id="main" tabIndex={-1} className="workspace-main">
          {activePage === "overview" && <FallingLeaves variant="ambient" />}
          <header className="topbar">
            <div className="topbar-title">
              <h1>{activeTitle}</h1>
              <span className="topbar-meta tabular">
                {formatShortDate(scope.coverage[0])} – {formatShortDate(scope.coverage[1])}
              </span>
            </div>

            <div className="topbar-actions">
              <button
                type="button"
                className="btn-secondary btn-sm"
                aria-label="Toggle color theme"
                onClick={() => setTheme(theme === "light" ? "dark" : "light")}
              >
                {theme === "light" ? <Moon size={15} /> : <Sun size={15} />}
                <span>{theme === "light" ? "Dark" : "Light"}</span>
              </button>
              <button type="button" className="btn-secondary btn-sm" onClick={() => refresh()}>
                <RefreshCw size={14} aria-hidden="true" />
                <span>Refresh</span>
              </button>
            </div>
          </header>

          {notice && (
            <div className="notice-banner" role="status">
              {notice}
            </div>
          )}

          {showPeriodFilters && (
            <div className="filter-bar">
              <div className="preset-pills" role="group" aria-label="Date presets">
                {(["7D", "1M", "3M", "1Y"] as const).map((p) => (
                  <button
                    key={p}
                    type="button"
                    className={`pill-btn ${preset === p ? "active" : ""}`}
                    onClick={() => applyPreset(p)}
                  >
                    {p}
                  </button>
                ))}
              </div>

              <div className="filter-inputs">
                <label className="field-control compact-field">
                  <span>Start</span>
                  <input
                    type="date"
                    min={scope.coverage[0]}
                    max={scope.coverage[1]}
                    value={filters.start}
                    onChange={(e) => {
                      setPreset("custom");
                      setFilters({ ...filters, start: e.target.value });
                    }}
                  />
                </label>
                <label className="field-control compact-field">
                  <span>Through</span>
                  <input
                    type="date"
                    min={scope.coverage[0]}
                    max={scope.coverage[1]}
                    value={filters.through}
                    onChange={(e) => {
                      setPreset("custom");
                      setFilters({ ...filters, through: e.target.value });
                    }}
                  />
                </label>
                <Lookup
                  name="outlet"
                  title="Kitchen"
                  value={filters.outlet_id}
                  onChange={(v) => setFilters({ ...filters, outlet_id: v })}
                />
                {showSegments && (
                  <Select
                    title="Segment"
                    options={["", "restaurant", "catering"]}
                    value={filters.segment}
                    onChange={(v) => setFilters({ ...filters, segment: v })}
                  />
                )}
              </div>
            </div>
          )}

          {showPeriodFilters && !validDates ? (
            <div className="alert-banner" role="alert">
              Select a valid start and closing date between {scope.coverage[0]} and {scope.coverage[1]}.
            </div>
          ) : (
            <div className="page-stage" key={activePage}>
              {ScreenMap[activePage]()}
            </div>
          )}
        </main>
      </div>
    </Workspace.Provider>
  );
}
