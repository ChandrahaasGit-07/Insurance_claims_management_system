import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { getClaims } from "../services/claimApi";
import "./Claims.css";

const API_BASE_URL = "http://127.0.0.1:8000/api/v1";

function Icon({ name, size = 18 }) {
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
    grid: (
      <>
        <rect x="3" y="3" width="7" height="7" rx="1" />
        <rect x="14" y="3" width="7" height="7" rx="1" />
        <rect x="3" y="14" width="7" height="7" rx="1" />
        <rect x="14" y="14" width="7" height="7" rx="1" />
      </>
    ),
    plus: <><path d="M12 5v14" /><path d="M5 12h14" /></>,
    claims: (
      <>
        <path d="M7 3h8l4 4v14H7z" />
        <path d="M15 3v5h5" />
        <path d="M10 13h6" />
        <path d="M10 17h4" />
      </>
    ),
    logout: (
      <>
        <path d="M10 17l5-5-5-5" />
        <path d="M15 12H3" />
        <path d="M21 19V5a2 2 0 0 0-2-2h-5" />
      </>
    ),
    help: (
      <>
        <circle cx="12" cy="12" r="9" />
        <path d="M9.7 9a2.4 2.4 0 1 1 4.4 1.3c-.9 1.1-2.1 1.3-2.1 3" />
        <path d="M12 17h.01" />
      </>
    ),
    shield: (
      <>
        <path d="M12 3l8 3v5c0 5-3.4 8.8-8 10-4.6-1.2-8-5-8-10V6z" />
        <path d="M9 12l2 2 4-4" />
      </>
    ),
    search: (
      <>
        <circle cx="11" cy="11" r="6.5" />
        <path d="M16 16l4.5 4.5" />
      </>
    ),
    arrow: <><path d="M5 12h13" /><path d="M13 6l6 6-6 6" /></>,
  };

  return <svg {...common}>{paths[name]}</svg>;
}

function Claims() {
  const navigate = useNavigate();
  const [claims, setClaims] = useState([]);
  const [user, setUser] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("user") || "null");
    } catch {
      return null;
    }
  });
  const [status, setStatus] = useState("");
  const [searchTerm, setSearchTerm] = useState("");
  const [loading, setLoading] = useState(true);
  const [profileLoading, setProfileLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const token = localStorage.getItem("access_token");
    if (!token) {
      navigate("/auth");
      return;
    }

    fetch(`${API_BASE_URL}/users/me`, {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then(async (response) => {
        if (!response.ok) throw new Error("Authentication failed");
        return response.json();
      })
      .then((userData) => {
        setUser(userData);
        localStorage.setItem("user", JSON.stringify(userData));
      })
      .catch((profileError) => {
        console.error("Claims profile loading error:", profileError);
        localStorage.removeItem("access_token");
        localStorage.removeItem("user");
        navigate("/auth");
      })
      .finally(() => setProfileLoading(false));
  }, [navigate]);

  async function loadClaims() {
    try {
      setLoading(true);
      setError("");
      setClaims(await getClaims(status));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadClaims();
  }, [status]);

  const filteredClaims = useMemo(() => {
    const query = searchTerm.trim().toLowerCase();
    if (!query) return claims;

    return claims.filter((claim) => {
      const values = [
        claim.claim_id,
        claim.claim_type,
        claim.hospital_name,
        claim.treatment_date,
        claim.status,
      ];
      return values.some((value) => String(value || "").toLowerCase().includes(query));
    });
  }, [claims, searchTerm]);

  const logout = () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user");
    navigate("/");
  };

  const fullName = (user?.full_name || "User").trim() || "User";
  const initialLetter = fullName.charAt(0).toUpperCase();

  if (profileLoading && !user) {
    return (
      <div className="claims-loading-screen">
        <div className="loading-card">Loading your claims workspace...</div>
      </div>
    );
  }

  return (
    <div className="claimant-shell claims-shell my-claims-page">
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
            <button className="sidebar-link" onClick={() => navigate("/dashboard")}>
              <Icon name="grid" size={18} />
              <span>Overview</span>
            </button>
            <button className="sidebar-link" onClick={() => navigate("/claims/new")}>
              <Icon name="plus" size={18} />
              <span>Raise a claim</span>
            </button>
            <button className="sidebar-link active" onClick={() => navigate("/claims")}>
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
            <div className="user-avatar">{initialLetter}</div>
            <div className="sidebar-user-copy">
              <strong>{fullName}</strong>
              <span>{user?.user_id || ""}</span>
            </div>
            <button className="sidebar-logout" onClick={logout} aria-label="Logout" title="Logout">
              <Icon name="logout" size={18} />
            </button>
          </div>
        </div>
      </aside>

      <section className="claimant-main">
        <header className="claimant-topbar">
          <div className="breadcrumb">
            <span>ClaimFlow</span>
            <b>/</b>
            <strong>Claimant workspace</strong>
          </div>
          <div className="topbar-right">
            <span className="secure-label"><Icon name="shield" size={15} /> Secure session</span>
            <div className="role-pill"><span className="role-dot" /> Claimant</div>
          </div>
        </header>

        <main className="claims-content">
          <div className="claims-header">
            <div>
              <div className="section-kicker">CLAIMS ACTIVITY</div>
              <h1>My Claims</h1>
              <p>View and track your claims linked to your account.</p>
            </div>
            <button className="claim-button claims-raise-button" onClick={() => navigate("/claims/new")}>
              <Icon name="plus" size={17} />
              Raise a claim
            </button>
          </div>

          <div className="claims-table-card">
            <div className="claims-toolbar">
              <label className="claims-filter">
                <span className="sr-only">Filter by status</span>
                <select value={status} onChange={(e) => setStatus(e.target.value)}>
                  <option value="">All statuses</option>
                  <option value="DRAFT">Draft</option>
                  <option value="SUBMITTED">Submitted</option>
                  <option value="UNDER_REVIEW">Under review</option>
                  <option value="NEEDS_INFORMATION">Needs information</option>
                  <option value="APPROVED">Approved</option>
                  <option value="REJECTED">Rejected</option>
                </select>
              </label>

              <label className="claims-search">
                <span className="sr-only">Search claims</span>
                <Icon name="search" size={16} />
                <input
                  type="search"
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  placeholder="Search by claim ID, hospital or treatment..."
                />
              </label>
            </div>

            {loading ? (
              <div className="claims-empty-state">Loading claims...</div>
            ) : error ? (
              <p className="message error">{error}</p>
            ) : filteredClaims.length === 0 ? (
              <div className="empty-recent">
                <p>{searchTerm ? "No claims match your search." : "No claims found. Create your first claim."}</p>
                {!searchTerm && (
                  <button onClick={() => navigate("/claims/new")}>Raise a claim</button>
                )}
              </div>
            ) : (
              <div className="claims-table-wrap">
                <table className="claims-table">
                  <thead>
                    <tr>
                      <th>Claim ID</th>
                      <th>Type</th>
                      <th>Hospital</th>
                      <th>Treatment date</th>
                      <th>Amount</th>
                      <th>Status</th>
                      <th>Last updated</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredClaims.map((claim) => (
                      <tr key={claim.claim_id}>
                        <td className="claim-id-cell">{claim.claim_id}</td>
                        <td>{claim.claim_type}</td>
                        <td className="hospital-cell">{claim.hospital_name}</td>
                        <td>{new Date(claim.treatment_date).toLocaleDateString("en-IN")}</td>
                        <td className="amount-cell">₹ {Number(claim.claimed_amount).toLocaleString("en-IN")}</td>
                        <td>
                          <span className={`status ${claim.status}`}>
                            {claim.status.replaceAll("_", " ")}
                          </span>
                        </td>
                        <td className="updated-cell">
                          {claim.updated_at
                            ? new Date(claim.updated_at).toLocaleString("en-IN", {
                                day: "2-digit",
                                month: "short",
                                year: "numeric",
                                hour: "numeric",
                                minute: "2-digit",
                              })
                            : "—"}
                        </td>
                        <td>
                          <Link className="claim-link view-action" to={`/claims/${claim.claim_id}`}>
                            View <Icon name="arrow" size={14} />
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </main>
      </section>
    </div>
  );
}

export default Claims;
