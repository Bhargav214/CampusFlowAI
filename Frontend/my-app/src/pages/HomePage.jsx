import { Component, Suspense, lazy, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Sun,
  Moon,
  ArrowRight,
  ChevronRight,
  Sparkles,
  ShieldAlert,
  FileSpreadsheet,
  FileText,
  Upload,
  CheckCircle2,
  Cpu,
  Database,
  Activity,
  LayoutDashboard,
  Layers,
  Shield,
  GraduationCap,
  UserCheck,
  Users,
  ExternalLink,
  Search,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import "./HomePage.css";

const CampusScene = lazy(() => import("../components/dashboard/CampusScene"));

class SceneErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="landing-3d-fallback">
          <Layers size={24} />
          <span>3D preview requires WebGL support in this browser.</span>
        </div>
      );
    }
    return this.props.children;
  }
}

const PIPELINE_STEPS = [
  {
    step: "01",
    title: "CSV / Roster Input",
    desc: "Upload spreadsheets or mark class rosters",
    icon: Upload,
  },
  {
    step: "02",
    title: "Schema Validation",
    desc: "Catch missing roll numbers & invalid marks",
    icon: CheckCircle2,
  },
  {
    step: "03",
    title: "Pandas Cleaning",
    desc: "Normalize emails, IDs, and numeric types",
    icon: Cpu,
  },
  {
    step: "04",
    title: "PostgreSQL Storage",
    desc: "Structured, role-secured academic records",
    icon: Database,
  },
  {
    step: "05",
    title: "ML & XAI Insights",
    desc: "Risk predictions, queries & PDF reports",
    icon: Activity,
  },
];

const CORE_FEATURES = [
  {
    title: "Ask CampusFlow AI",
    desc: "Natural-language queries over attendance, marks, and risk tiers—get instant structured answers without writing SQL or filtering spreadsheets.",
    icon: Sparkles,
    tags: ["Natural Language", "Instant Cohorts", "Role-Scoped"],
  },
  {
    title: "Explainable AI Risk Radar",
    desc: "Random Forest predictions with confidence scores, recovery targets, and a live What-If simulator to test how attendance or marks gains reduce risk.",
    icon: ShieldAlert,
    tags: ["Random Forest", "What-If Simulator", "Recovery Targets"],
  },
  {
    title: "Fast Class Roster & ETL Wizard",
    desc: "One-click bulk attendance/marks entry plus a 3-step CSV import preview that validates schemas and cleans messy records before commit.",
    icon: FileSpreadsheet,
    tags: ["Bulk Roster", "3-Step CSV ETL", "Pandas Clean"],
  },
  {
    title: "Official Report Exports",
    desc: "Instant CSV downloads and print-ready institutional PDFs with clean academic tables, department summaries, and formal signature blocks.",
    icon: FileText,
    tags: ["CSV Export", "Institutional PDF", "Signature Blocks"],
  },
];

const ROLE_CARDS = [
  {
    role: "Admin",
    scope: "Institution-Wide",
    icon: Shield,
    desc: "Oversee every department, faculty roster, ETL pipeline import, and campus-wide AI risk distribution from one command center.",
    bullets: [
      "Department & faculty management",
      "Full CSV ETL & validation audit",
      "Institutional risk & PDF exports",
    ],
  },
  {
    role: "Faculty",
    scope: "Course & Cohort",
    icon: UserCheck,
    desc: "Mark daily class attendance, enter assessment scores in bulk, and run explainable ML intervention checks on assigned cohorts.",
    bullets: [
      "One-click roster attendance",
      "Bulk marks entry & subject telemetry",
      "AI Risk Radar & What-If simulator",
    ],
  },
  {
    role: "Student",
    scope: "Personal Progress",
    icon: GraduationCap,
    desc: "Track subject-by-subject attendance percentages, exam scores, and personalized recovery targets before thresholds slip.",
    bullets: [
      "Live 75% attendance tracker",
      "Subject marks & trend breakdown",
      "Personal analytics workspace",
    ],
  },
  {
    role: "Parent",
    scope: "Guardian Portal",
    icon: Users,
    desc: "Stay informed with a focused guardian view showing ward attendance health, assessment standing, and early academic alerts.",
    bullets: [
      "Ward attendance & marks summary",
      "Early-warning risk status",
      "Read-only verified guardian access",
    ],
  },
];

const MOCK_SUBJECTS = [
  { name: "Machine Learning", score: 88, tone: "accent" },
  { name: "Data Structures", score: 84, tone: "accent" },
  { name: "Database Systems", score: 81, tone: "success" },
  { name: "Operating Systems", score: 76, tone: "warning" },
];

const MOCK_RISK_TIERS = [
  { label: "Low Risk", count: "85 students", pct: 71, tone: "success" },
  { label: "Moderate Risk", count: "20 students", pct: 17, tone: "warning" },
  { label: "High Risk", count: "14 students", pct: 12, tone: "danger" },
];

export default function HomePage() {
  const { user } = useAuth();
  const isAuthenticated = Boolean(user);
  const dashboardPath = user?.role === "parent" ? "/parent-dashboard" : "/dashboard";

  const [theme, setTheme] = useState(() => {
    const saved = localStorage.getItem("theme");
    if (saved === "light" || saved === "dark") return saved;
    return document.documentElement.getAttribute("data-theme") || "dark";
  });

  const [previewMode, setPreviewMode] = useState("dashboard");
  const [apiStatus, setApiStatus] = useState("waking"); // "waking" | "online" | "offline"

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("theme", theme);
  }, [theme]);

  const toggleTheme = () => {
    setTheme((prev) => (prev === "dark" ? "light" : "dark"));
  };

  // Non-blocking silent backend wake-up ping (Render free tier friendly)
  useEffect(() => {
    const apiBase = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000").replace(/\/+$/, "");
    let isCancelled = false;
    let retryTimer = null;
    let activeController = null;

    const pingHealth = async (attempt) => {
      activeController = new AbortController();
      const timeoutId = window.setTimeout(() => {
        activeController?.abort();
      }, 10000);

      try {
        const res = await fetch(`${apiBase}/health`, {
          method: "GET",
          signal: activeController.signal,
        });
        window.clearTimeout(timeoutId);

        if (isCancelled) return;
        if (res.ok) {
          setApiStatus("online");
          return;
        }
      } catch {
        window.clearTimeout(timeoutId);
        if (isCancelled) return;
      }

      if (attempt < 2) {
        retryTimer = window.setTimeout(() => {
          if (!isCancelled) pingHealth(attempt + 1);
        }, 2500);
      } else {
        setApiStatus("offline");
      }
    };

    pingHealth(1);

    return () => {
      isCancelled = true;
      if (retryTimer) window.clearTimeout(retryTimer);
      if (activeController) activeController.abort();
    };
  }, []);

  const apiLabel =
    apiStatus === "online"
      ? "API Online"
      : apiStatus === "offline"
      ? "API Offline"
      : "Waking API...";

  return (
    <div className="landing-page" id="top">
      {/* 1. Sticky Minimal Navbar */}
      <header className="landing-nav">
        <div className="landing-container landing-nav-inner">
          <a href="#top" className="landing-brand">
            <span className="landing-brand-mark">CF</span>
            <span className="landing-brand-text">
              <span className="landing-brand-name">CampusFlow</span>
              <span className="landing-brand-badge">AI</span>
            </span>
          </a>

          <nav className="landing-nav-links" aria-label="Primary navigation">
            <a href="#features" className="landing-nav-link">
              Features
            </a>
            <a href="#pipeline" className="landing-nav-link">
              Pipeline
            </a>
            <a href="#roles" className="landing-nav-link">
              Roles
            </a>
          </nav>

          <div className="landing-nav-actions">
            <button
              type="button"
              className="landing-theme-btn"
              onClick={toggleTheme}
              title={`Switch to ${theme === "dark" ? "Light" : "Dark"} mode`}
              aria-label={`Switch to ${theme === "dark" ? "Light" : "Dark"} mode`}
            >
              {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />}
            </button>

            <Link
              to={isAuthenticated ? dashboardPath : "/login"}
              className="btn-primary landing-nav-cta"
            >
              <span>{isAuthenticated ? "Go to Dashboard" : "Sign In"}</span>
              <ArrowRight size={14} />
            </Link>
          </div>
        </div>
      </header>

      <main>
        {/* 2. Hero Section (Above the Fold) */}
        <section className="landing-hero">
          <div className="landing-container landing-hero-grid">
            <div>
              <div className="landing-pill-badge">
                <span className="landing-pill-dot" />
                <span>Academic Analytics &amp; ML Platform</span>
              </div>

              <h1 className="landing-hero-title">
                Turn scattered college data into live academic intelligence
              </h1>

              <p className="landing-hero-subtitle">
                Unify class attendance, exam marks, and automated Pandas ETL cleaning in one structured platform—paired with explainable ML risk intervention before students fall behind.
              </p>

              <div className="landing-hero-actions">
                {isAuthenticated ? (
                  <Link to={dashboardPath} className="btn-primary landing-cta-lg">
                    <span>Go to Dashboard</span>
                    <ArrowRight size={16} />
                  </Link>
                ) : (
                  <Link to="/login" className="btn-primary landing-cta-lg">
                    <span>Launch Live Demo</span>
                    <ArrowRight size={16} />
                  </Link>
                )}

                <a href="#pipeline" className="btn-secondary landing-cta-lg">
                  <span>See How It Works</span>
                </a>
              </div>

              <div className="landing-hero-meta">
                <span className="landing-hero-meta-item">
                  <CheckCircle2 size={14} />
                  <span>4 Role-Based Portals</span>
                </span>
                <span className="landing-hero-meta-item">
                  <CheckCircle2 size={14} />
                  <span>Explainable Random Forest ML</span>
                </span>
                <span className="landing-hero-meta-item">
                  <CheckCircle2 size={14} />
                  <span>CSV &amp; Institutional PDF Reports</span>
                </span>
              </div>
            </div>

            {/* Right Column: Framed Preview Card */}
            <div className="landing-preview-card">
              <div className="landing-preview-toolbar">
                <div className="landing-window-chrome">
                  <div className="landing-window-dots" aria-hidden="true">
                    <span />
                    <span />
                    <span />
                  </div>
                  <span className="landing-window-url">campusflow.ai / dashboard</span>
                </div>

                <div className="landing-preview-toggle" role="tablist" aria-label="Preview mode">
                  <button
                    type="button"
                    role="tab"
                    aria-selected={previewMode === "dashboard"}
                    className={`landing-preview-tab ${previewMode === "dashboard" ? "active" : ""}`}
                    onClick={() => setPreviewMode("dashboard")}
                  >
                    <LayoutDashboard size={12} />
                    <span>Dashboard Preview</span>
                  </button>
                  <button
                    type="button"
                    role="tab"
                    aria-selected={previewMode === "3d"}
                    className={`landing-preview-tab ${previewMode === "3d" ? "active" : ""}`}
                    onClick={() => setPreviewMode("3d")}
                  >
                    <Layers size={12} />
                    <span>3D Campus View</span>
                  </button>
                </div>
              </div>

              <div className="landing-preview-body">
                {previewMode === "dashboard" ? (
                  <>
                    <div className="mockup-query-bar">
                      <div className="mockup-query-left">
                        <Search size={13} />
                        <span className="mockup-query-text">
                          “Show students with attendance below 75% in Sem 4”
                        </span>
                      </div>
                      <span className="mockup-query-tag">Ask AI</span>
                    </div>

                    <div className="mockup-kpi-grid">
                      <div className="mockup-kpi">
                        <div className="mockup-kpi-label">Students</div>
                        <div className="mockup-kpi-value">119</div>
                        <div className="mockup-kpi-sub muted">4 active cohorts</div>
                      </div>
                      <div className="mockup-kpi">
                        <div className="mockup-kpi-label">Attendance</div>
                        <div className="mockup-kpi-value">85.5%</div>
                        <div className="mockup-kpi-sub success">Above 75% target</div>
                      </div>
                      <div className="mockup-kpi">
                        <div className="mockup-kpi-label">Avg Marks</div>
                        <div className="mockup-kpi-value">78.4</div>
                        <div className="mockup-kpi-sub muted">Campus benchmark</div>
                      </div>
                      <div className="mockup-kpi">
                        <div className="mockup-kpi-label">High Risk</div>
                        <div className="mockup-kpi-value">14</div>
                        <div className="mockup-kpi-sub danger">Needs mentoring</div>
                      </div>
                    </div>

                    <div className="mockup-panels-grid">
                      <div className="mockup-subpanel">
                        <div className="mockup-subpanel-head">
                          <span className="mockup-subpanel-title">AI Risk Radar</span>
                          <span className="mockup-subpanel-badge">RF v1.0</span>
                        </div>
                        <div className="mockup-bar-list">
                          {MOCK_RISK_TIERS.map((tier) => (
                            <div className="mockup-bar-item" key={tier.label}>
                              <div className="mockup-bar-row">
                                <span className="mockup-bar-name">{tier.label}</span>
                                <span className="mockup-bar-val">
                                  {tier.count} ({tier.pct}%)
                                </span>
                              </div>
                              <div className="mockup-bar-track">
                                <div
                                  className={`mockup-bar-fill ${tier.tone}`}
                                  style={{ width: `${tier.pct}%` }}
                                />
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>

                      <div className="mockup-subpanel">
                        <div className="mockup-subpanel-head">
                          <span className="mockup-subpanel-title">Subject Telemetry</span>
                          <span className="mockup-subpanel-badge">Avg %</span>
                        </div>
                        <div className="mockup-bar-list">
                          {MOCK_SUBJECTS.map((subj) => (
                            <div className="mockup-bar-item" key={subj.name}>
                              <div className="mockup-bar-row">
                                <span className="mockup-bar-name">{subj.name}</span>
                                <span className="mockup-bar-val">{subj.score}%</span>
                              </div>
                              <div className="mockup-bar-track">
                                <div
                                  className={`mockup-bar-fill ${subj.tone}`}
                                  style={{ width: `${subj.score}%` }}
                                />
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                  </>
                ) : (
                  <div>
                    <div className="landing-3d-frame">
                      <SceneErrorBoundary>
                        <Suspense
                          fallback={
                            <div className="landing-3d-fallback">
                              <Layers size={22} />
                              <span>Loading 3D Campus View...</span>
                            </div>
                          }
                        >
                          <CampusScene
                            totalStudents={119}
                            attendance={85.5}
                            averageMarks={78.4}
                            highRisk={14}
                          />
                        </Suspense>
                      </SceneErrorBoundary>
                    </div>
                    <div className="landing-3d-hint">
                      <span>Interactive Three.js campus telemetry node</span>
                      <span>Drag to orbit</span>
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        </section>

        {/* 3. 5-Step Data Engineering Pipeline Strip */}
        <section id="pipeline" className="landing-section landing-section-alt">
          <div className="landing-container">
            <div className="landing-section-header">
              <span className="landing-section-eyebrow">Data Engineering Pipeline</span>
              <h2 className="landing-section-title">
                From messy campus spreadsheets to explainable ML insights
              </h2>
              <p className="landing-section-desc">
                Every CSV upload and roster update flows through strict schema validation, Pandas normalization, and PostgreSQL persistence before powering real-time risk inference.
              </p>
            </div>

            <div className="pipeline-strip">
              {PIPELINE_STEPS.map((item, idx) => {
                const Icon = item.icon;
                return (
                  <div className="pipeline-card" key={item.step}>
                    <div className="pipeline-card-top">
                      <div className="pipeline-icon-box">
                        <Icon size={16} />
                      </div>
                      <span className="pipeline-step-num">{item.step}</span>
                    </div>
                    <h3 className="pipeline-card-title">{item.title}</h3>
                    <p className="pipeline-card-desc">{item.desc}</p>
                    {idx < PIPELINE_STEPS.length - 1 && (
                      <span className="pipeline-connector" aria-hidden="true">
                        <ChevronRight size={12} />
                      </span>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        {/* 4. Core Features Grid (2x2) */}
        <section id="features" className="landing-section">
          <div className="landing-container">
            <div className="landing-section-header">
              <span className="landing-section-eyebrow">Core Capabilities</span>
              <h2 className="landing-section-title">
                Built for daily academic operations and early intervention
              </h2>
              <p className="landing-section-desc">
                Designed around real college workflows—fast enough for classroom attendance, rigorous enough for institutional reporting.
              </p>
            </div>

            <div className="features-grid">
              {CORE_FEATURES.map((feat) => {
                const Icon = feat.icon;
                return (
                  <article className="feature-card" key={feat.title}>
                    <div className="feature-icon-box">
                      <Icon size={18} />
                    </div>
                    <h3 className="feature-card-title">{feat.title}</h3>
                    <p className="feature-card-desc">{feat.desc}</p>
                    <div className="feature-card-tags">
                      {feat.tags.map((tag) => (
                        <span className="feature-tag" key={tag}>
                          {tag}
                        </span>
                      ))}
                    </div>
                  </article>
                );
              })}
            </div>
          </div>
        </section>

        {/* 5. Role-Based Access Showcase */}
        <section id="roles" className="landing-section landing-section-alt">
          <div className="landing-container">
            <div className="landing-section-header">
              <span className="landing-section-eyebrow">Role-Based Access</span>
              <h2 className="landing-section-title">
                Dedicated workspaces for every campus stakeholder
              </h2>
              <p className="landing-section-desc">
                JWT-enforced permissions ensure admins, faculty, students, and parents see only the records and tools meant for their role.
              </p>
            </div>

            <div className="roles-grid">
              {ROLE_CARDS.map((card) => {
                const Icon = card.icon;
                return (
                  <article className="role-card" key={card.role}>
                    <div className="role-card-head">
                      <div className="role-icon-box">
                        <Icon size={17} />
                      </div>
                      <span className="role-badge">{card.scope}</span>
                    </div>

                    <h3 className="role-card-title">{card.role}</h3>
                    <p className="role-card-desc">{card.desc}</p>

                    <ul className="role-card-bullets">
                      {card.bullets.map((b) => (
                        <li key={b}>
                          <CheckCircle2 size={13} />
                          <span>{b}</span>
                        </li>
                      ))}
                    </ul>

                    <Link to="/login" className="role-demo-link">
                      <span>Open Demo</span>
                      <ArrowRight size={14} />
                    </Link>
                  </article>
                );
              })}
            </div>
          </div>
        </section>
      </main>

      {/* 6. Clean Footer + Silent Backend Wake-Up Ping */}
      <footer className="landing-footer">
        <div className="landing-container landing-footer-inner">
          <div className="landing-footer-left">
            <div className="landing-footer-brand-row">
              <span className="landing-brand-mark">CF</span>
              <span className="landing-brand-name">CampusFlow AI</span>
              <span className="landing-footer-credit">
                · Built by Bhargav Sai P &amp; Syed Ayan Mahadi · Seshadripuram First Grade College, Bengaluru
              </span>
            </div>

            <div className="landing-footer-links">
              <a
                href="https://github.com/Bhargav214/CampusFlowAI"
                target="_blank"
                rel="noopener noreferrer"
                className="landing-github-link"
              >
                <span>GitHub Repository</span>
                <ExternalLink size={12} />
              </a>
              <span>·</span>
              <Link to="/login" className="landing-github-link">
                <span>Live Demo Sign In</span>
              </Link>
            </div>
          </div>

          <div
            className={`api-status-pill ${apiStatus}`}
            role="status"
            aria-live="polite"
            title="Live FastAPI backend health status"
          >
            <span className="api-status-dot" />
            <span>{apiLabel}</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
