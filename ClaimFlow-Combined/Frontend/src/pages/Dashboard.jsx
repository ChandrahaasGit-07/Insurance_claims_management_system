import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { getClaims } from "../services/claimApi";
import "./Dashboard.css";
import Chatbot from "./Chatbot";

const API_BASE_URL = "http://127.0.0.1:8000/api/v1";

function Dashboard() {
  const navigate = useNavigate();
  const [user, setUser] = useState(null);
  const [claims, setClaims] = useState([]);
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
    ])
      .then(([userData, claimData]) => {
        setUser(userData);
        setClaims(claimData);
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
  }), [claims]);

  const logout = () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user");
    navigate("/");
  };

  if (loading) {
    return <div className="dashboard-loading">Loading your dashboard...</div>;
  }

  if (!user) return null;

  const recentClaims = [...claims]
    .sort((a, b) => new Date(b.updated_at) - new Date(a.updated_at))
    .slice(0, 5);

  return (
    <div className="claimant-shell">
      <aside className="claimant-sidebar">
        <div className="brand-block">
          <div className="brand-mark">CF</div>
          <div>
            <h2>ClaimFlow</h2>
            <p>Claimant MVP</p>
          </div>
        </div>

        <nav className="sidebar-nav">
          <button className="sidebar-link active" onClick={() => navigate("/dashboard")}>
            Dashboard
          </button>
          <button className="sidebar-link" onClick={() => navigate("/claims/new")}>
            Raise Claim
          </button>
          <button className="sidebar-link" onClick={() => navigate("/claims")}>
            My Claims
          </button>
        </nav>

        <div className="sidebar-user">
          <strong>{user.full_name || "User"}</strong>
          <span>{user.user_id}</span>
          <small>JWT authenticated claimant</small>
          <button className="sidebar-logout" onClick={logout}>Logout</button>
        </div>
      </aside>

      <section className="claimant-main">
        <header className="claimant-topbar">
          <div>
            <span>Health Insurance Claim Management</span>
            <h1>Dashboard</h1>
          </div>
          <div className="role-pill">CLAIMANT</div>
        </header>

        <main className="dashboard-board">
          <div className="dashboard-heading-row">
            <div>
              <h2>Claimant dashboard</h2>
              <p>Create claims, upload evidence, and track every decision.</p>
            </div>
            <button className="raise-claim-top" onClick={() => navigate("/claims/new")}>
              Raise a claim
            </button>
          </div>

          <div className="dashboard-stat-grid">
            <div className="dashboard-stat">
              <span>Total claims</span>
              <strong>{stats.total}</strong>
            </div>
            <div className="dashboard-stat">
              <span>Drafts</span>
              <strong>{stats.drafts}</strong>
            </div>
            <div className="dashboard-stat">
              <span>In progress</span>
              <strong>{stats.inProgress}</strong>
            </div>
            <div className="dashboard-stat">
              <span>Completed</span>
              <strong>{stats.completed}</strong>
            </div>
          </div>

          <section className="recent-claims-card">
            <div className="recent-claims-header">
              <div>
                <h3>Recent claims</h3>
                <p>Newest activity first</p>
              </div>
              <button onClick={() => navigate("/claims")}>View all</button>
            </div>

            {recentClaims.length === 0 ? (
              <div className="empty-recent">
                <p>No claims yet.</p>
                <button onClick={() => navigate("/claims/new")}>Raise your first claim</button>
              </div>
            ) : (
              <div className="recent-table-wrap">
                <table className="recent-claims-table">
                  <thead>
                    <tr>
                      <th>CLAIM ID</th>
                      <th>HOSPITAL</th>
                      <th>AMOUNT</th>
                      <th>UPDATED</th>
                      <th>STATUS</th>
                    </tr>
                  </thead>
                  <tbody>
                    {recentClaims.map((claim) => (
                      <tr key={claim.claim_id} onClick={() => navigate(`/claims/${claim.claim_id}`)}>
                        <td>{claim.claim_id}</td>
                        <td>{claim.hospital_name}</td>
                        <td>₹{Number(claim.claimed_amount).toLocaleString("en-IN")}</td>
                        <td>{new Date(claim.updated_at).toLocaleString("en-IN", {
                          day: "2-digit",
                          month: "short",
                          year: "numeric",
                          hour: "numeric",
                          minute: "2-digit",
                        })}</td>
                        <td>
                          <span className={`dashboard-status ${claim.status}`}>
                            {claim.status.replaceAll("_", " ")}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </main>
      </section>
      <Chatbot />
    </div>
  );
}

export default Dashboard;
