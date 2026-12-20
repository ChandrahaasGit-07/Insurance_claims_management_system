import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { getClaims } from "../services/claimApi";
import "./Dashboard.css";
import Chatbot from "./Chatbot";

const API_BASE_URL = "http://127.0.0.1:8000/api/v1";

function Icon({ name, size = 20 }) {
  const common = {
    width: size,
    height: size,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.8,
    strokeLinecap: "round",
    strokeLinejoin: "round",
    "aria-hidden": "true",
  };

  const paths = {
    grid: <><rect x="3" y="3" width="7" height="7" rx="1" /><rect x="14" y="3" width="7" height="7" rx="1" /><rect x="3" y="14" width="7" height="7" rx="1" /><rect x="14" y="14" width="7" height="7" rx="1" /></>,
    plus: <><path d="M12 5v14" /><path d="M5 12h14" /></>,
    claims: <><path d="M7 3h8l4 4v14H7z" /><path d="M15 3v5h5" /><path d="M10 13h6" /><path d="M10 17h4" /></>,
    logout: <><path d="M10 17l5-5-5-5" /><path d="M15 12H3" /><path d="M21 19V5a2 2 0 0 0-2-2h-5" /></>,
    arrow: <><path d="M5 12h13" /><path d="M13 6l6 6-6 6" /></>,
    shield: <><path d="M12 3l8 3v5c0 5-3.4 8.8-8 10-4.6-1.2-8-5-8-10V6z" /><path d="M9 12l2 2 4-4" /></>,
    clock: <><circle cx="12" cy="12" r="8.5" /><path d="M12 7v5l3 2" /></>,
    check: <><circle cx="12" cy="12" r="8.5" /><path d="M8.5 12l2.3 2.3 4.8-5" /></>,
    document: <><path d="M6 3h8l4 4v14H6z" /><path d="M14 3v5h5" /><path d="M9 13h6M9 17h4" /></>,
    help: <><circle cx="12" cy="12" r="9" /><path d="M9.7 9a2.4 2.4 0 1 1 4.4 1.3c-.9 1.1-2.1 1.3-2.1 3" /><path d="M12 17h.01" /></>,
  };

  return <svg {...common}>{paths[name]}</svg>;
}

function Dashboard() {
  const navigate = useNavigate();
  const [user, setUser] = useState(null);
  const [claims, setClaims] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem("access_token");
    if (!token) {
      navigate("/auth");
      return;
    }

    Promise.all([
      fetch(`${API_BASE_URL}/users/me`, {
        headers: { Authorization: `Bearer ${token}` },
      }).then(async (response) => {
        if (!response.ok) throw new Error("Authentication failed");
        return response.json();
      }),
      getClaims(),
      fetch(`${API_BASE_URL}/users/notifications`, {
        headers: { Authorization: `Bearer ${token}` },
      }).then((response) => response.ok ? response.json() : []),
    ])
      .then(([userData, claimData, notificationData]) => {
        setUser(userData);
        setClaims(claimData);
        setNotifications(notificationData || []);
      })
      .catch((error) => {
        console.error("Dashboard loading error:", error);
        localStorage.removeItem("access_token");
        localStorage.removeItem("user");
        navigate("/auth");
      })
      .finally(() => setLoading(false));
  }, [navigate]);

  const stats = useMemo(() => ({
    total: claims.length,
    drafts: claims.filter((c) => c.status === "DRAFT").length,
    inProgress: claims.filter((c) =>
      ["SUBMITTED", "UNDER_REVIEW", "NEEDS_INFORMATION"].includes(c.status)
    ).length,
    completed: claims.filter((c) =>
      ["APPROVED", "REJECTED"].includes(c.status)
    ).length,
    escalated: claims.filter((c) => c.sla?.sla_escalated).length,
  }), [claims]);

  const logout = () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user");
    navigate("/");
  };

  if (loading) {
    return <div className="dashboard-loading"><div className="loading-card">Loading your dashboard...</div></div>;
  }

  if (!user) return null;

  const recentClaims = [...claims]
    .sort((a, b) => new Date(b.updated_at) - new Date(a.updated_at))
    .slice(0, 5);

  const firstName = (user.full_name || "User").trim().split(" ")[0];

  return (
    <div className="claimant-shell">
      <aside className="claimant-sidebar">
        <div>
          <div className="brand-block">
            <div className="brand-mark">CF</div>
            <div>
              <h2>ClaimFlow</h2>
              <p>Insurance claims platform</p>
            </div>
          </div>

          <div className="workspace-label">CLAIMANT WORKSPACE</div>
          <nav className="sidebar-nav" aria-label="Claimant navigation">
            <button className="sidebar-link active" onClick={() => navigate("/dashboard")}>
              <Icon name="grid" size={18} />
              <span>Overview</span>
            </button>
            <button className="sidebar-link" onClick={() => navigate("/claims/new")}>
              <Icon name="plus" size={18} />
              <span>Raise a claim</span>
            </button>
            <button className="sidebar-link" onClick={() => navigate("/claims")}>
              <Icon name="claims" size={18} />
              <span>My claims</span>
            </button>
          </nav>
        </div>

        <div className="sidebar-bottom">
          <div className="support-mini">
            <div className="support-mini-icon"><Icon name="help" size={17} /></div>
            <div>
              <strong>Claims Assistant</strong>
              <span>Available from the chat button</span>
            </div>
          </div>
          <div className="sidebar-user">
            <div className="user-avatar">{firstName.slice(0, 1).toUpperCase()}</div>
            <div className="sidebar-user-copy">
              <strong>{user.full_name || "User"}</strong>
              <span>{user.user_id}</span>
            </div>
            <button className="sidebar-logout" onClick={logout} aria-label="Logout" title="Logout">
              <Icon name="logout" size={18} />
            </button>
          </div>
        </div>
      </aside>

      <section className="claimant-main">
        <header className="claimant-topbar">
          <div className="breadcrumb"><span>ClaimFlow</span><b>/</b><strong>Claimant workspace</strong></div>
          <div className="topbar-right">
            <span className="secure-label"><Icon name="shield" size={15} /> Secure session</span>
            <div className="role-pill"><span className="role-dot" /> Claimant</div>
          </div>
        </header>

        <main className="dashboard-board">
          <section className="welcome-panel">
            <div>
              <div className="eyebrow">CLAIMS OVERVIEW</div>
              <h1>Good to see you, {firstName}.</h1>
              <p>Manage your health insurance claims, submit supporting evidence, and stay informed from one secure workspace.</p>
            </div>
            <button className="raise-claim-top" onClick={() => navigate("/claims/new")}>
              <Icon name="plus" size={17} />
              <span>Raise a new claim</span>
            </button>
          </section>

          <section className="dashboard-stat-grid" aria-label="Claim summary">
            <div className="dashboard-stat stat-total">
              <div className="stat-icon"><Icon name="claims" size={20} /></div>
              <div><span>Total claims</span><strong>{stats.total}</strong><small>All submitted and saved claims</small></div>
            </div>
            <div className="dashboard-stat stat-draft">
              <div className="stat-icon"><Icon name="document" size={20} /></div>
              <div><span>Drafts</span><strong>{stats.drafts}</strong><small>Claims still being prepared</small></div>
            </div>
            <div className="dashboard-stat stat-progress">
              <div className="stat-icon"><Icon name="clock" size={20} /></div>
              <div><span>In progress</span><strong>{stats.inProgress}</strong><small>Currently under processing</small></div>
            </div>
            <div className="dashboard-stat stat-complete">
              <div className="stat-icon"><Icon name="check" size={20} /></div>
              <div><span>Completed</span><strong>{stats.completed}</strong><small>Final decision available</small></div>
            </div>
            <div className="dashboard-stat stat-progress">
              <div className="stat-icon"><Icon name="clock" size={20} /></div>
              <div><span>SLA escalated</span><strong>{stats.escalated}</strong><small>Claims with Manager review</small></div>
            </div>
          </section>

          {notifications.some((n) => String(n.message || "").toLowerCase().includes("escalated")) && (
            <section className="claim-card" style={{ marginBottom: 18, padding: 18, border: "1px solid #f0d79b", background: "#fffaf0" }}>
              <div className="section-kicker">SLA UPDATE</div>
              <h3 style={{ margin: "5px 0" }}>Claim Manager escalation</h3>
              <p style={{ margin: 0, color: "#6b5a36" }}>
                {notifications.find((n) => String(n.message || "").toLowerCase().includes("escalated"))?.message}
              </p>
            </section>
          )}

          <section className="workspace-grid">
            <div className="recent-claims-card">
              <div className="recent-claims-header">
                <div>
                  <div className="section-kicker">ACTIVITY</div>
                  <h2>Recent claims</h2>
                  <p>Latest updates from your claims workspace</p>
                </div>
                <button className="view-all-button" onClick={() => navigate("/claims")}>
                  View all <Icon name="arrow" size={15} />
                </button>
              </div>

              {recentClaims.length === 0 ? (
                <div className="empty-recent">
                  <div className="empty-icon"><Icon name="document" size={24} /></div>
                  <h3>No claims yet</h3>
                  <p>Your submitted claims will appear here with their latest status and activity.</p>
                  <button onClick={() => navigate("/claims/new")}>Start your first claim <Icon name="arrow" size={15} /></button>
                </div>
              ) : (
                <div className="recent-table-wrap">
                  <table className="recent-claims-table">
                    <thead>
                      <tr>
                        <th>CLAIM</th>
                        <th>PROVIDER / HOSPITAL</th>
                        <th>AMOUNT</th>
                        <th>LAST UPDATED</th>
                        <th>STATUS</th>
                      </tr>
                    </thead>
                    <tbody>
                      {recentClaims.map((claim) => (
                        <tr key={claim.claim_id} onClick={() => navigate(`/claims/${claim.claim_id}`)}>
                          <td><strong className="claim-id">{claim.claim_id}</strong></td>
                          <td><span className="hospital-name">{claim.hospital_name}</span></td>
                          <td><strong>₹{Number(claim.claimed_amount).toLocaleString("en-IN")}</strong></td>
                          <td>{new Date(claim.updated_at).toLocaleString("en-IN", {
                            day: "2-digit", month: "short", year: "numeric", hour: "numeric", minute: "2-digit",
                          })}</td>
                          <td><span className={`dashboard-status ${claim.status}`}><span className="status-dot" />{claim.status.replaceAll("_", " ")}</span></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            <aside className="dashboard-side-card">
              <div className="side-card-icon"><Icon name="shield" size={21} /></div>
              <div className="section-kicker">SECURE CLAIMS</div>
              <h3>Your claims are protected</h3>
              <p>Your claimant session is authenticated and your dashboard displays only the claims associated with your account.</p>
              <div className="security-line"><span className="security-check"><Icon name="check" size={13} /></span>Authenticated session</div>
              <div className="security-line"><span className="security-check"><Icon name="check" size={13} /></span>Claim activity in one place</div>
              <div className="security-line"><span className="security-check"><Icon name="check" size={13} /></span>Claims Assistant available</div>
            </aside>
          </section>
        </main>
      </section>
      <Chatbot />
    </div>
  );
}

export default Dashboard;
