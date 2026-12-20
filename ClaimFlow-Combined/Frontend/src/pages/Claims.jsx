import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { getClaims } from "../services/claimApi";
import "./Claims.css";

function Claims() {
  const navigate = useNavigate();
  const [claims, setClaims] = useState([]);
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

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

  const logout = () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user");
    navigate("/");
  };

  return (
    <div className="claimant-shell claims-shell">
      <aside className="claimant-sidebar">
        <div className="brand-block">
          <div className="brand-mark">CF</div>
          <div>
            <h2>ClaimFlow</h2>
            <p>Claimant MVP</p>
          </div>
        </div>

        <nav className="sidebar-nav">
          <button className="sidebar-link" onClick={() => navigate("/dashboard")}>
            Dashboard
          </button>
          <button className="sidebar-link" onClick={() => navigate("/claims/new")}>
            Raise Claim
          </button>
          <button className="sidebar-link active" onClick={() => navigate("/claims")}>
            My Claims
          </button>
        </nav>

        <div className="sidebar-user">
          <strong>Logged-in claimant</strong>
          <span>JWT authenticated</span>
          <small>Claim data is linked to your account.</small>
          <button className="sidebar-logout" onClick={logout}>Logout</button>
        </div>
      </aside>

      <section className="claimant-main">
        <header className="claimant-topbar">
          <div>
            <span>Health Insurance Claim Management</span>
            <h1>My Claims</h1>
          </div>
          <div className="role-pill">CLAIMANT</div>
        </header>

        <main className="claims-content">
          <div className="claims-header">
            <div>
              <h1>My Claims</h1>
              <p>View and track claims linked to your account.</p>
            </div>
            <button className="claim-button" onClick={() => navigate("/claims/new")}>
              Raise a claim
            </button>
          </div>

          <div className="claims-table-card">
            <div style={{ marginBottom: 18 }}>
              <select value={status} onChange={(e) => setStatus(e.target.value)}>
                <option value="">All statuses</option>
                <option value="DRAFT">Draft</option>
                <option value="SUBMITTED">Submitted</option>
                <option value="UNDER_REVIEW">Under review</option>
                <option value="NEEDS_INFORMATION">Needs information</option>
                <option value="APPROVED">Approved</option>
                <option value="REJECTED">Rejected</option>
              </select>
            </div>

            {loading ? (
              <p>Loading claims...</p>
            ) : error ? (
              <p className="message error">{error}</p>
            ) : claims.length === 0 ? (
              <div className="empty-recent">
                <p>No claims found. Create your first claim.</p>
                <button onClick={() => navigate("/claims/new")}>Raise Claim</button>
              </div>
            ) : (
              <div className="recent-table-wrap">
                <table className="claims-table">
                  <thead>
                    <tr>
                      <th>Claim ID</th>
                      <th>Type</th>
                      <th>Hospital</th>
                      <th>Treatment</th>
                      <th>Amount</th>
                      <th>Status</th>
                      <th />
                    </tr>
                  </thead>
                  <tbody>
                    {claims.map((claim) => (
                      <tr key={claim.claim_id}>
                        <td>{claim.claim_id}</td>
                        <td>{claim.claim_type}</td>
                        <td>{claim.hospital_name}</td>
                        <td>{new Date(claim.treatment_date).toLocaleDateString("en-IN")}</td>
                        <td>₹ {Number(claim.claimed_amount).toLocaleString("en-IN")}</td>
                        <td>
                          <span className={`status ${claim.status}`}>
                            {claim.status.replaceAll("_", " ")}
                          </span>
                        </td>
                        <td>
                          <Link className="claim-link" to={`/claims/${claim.claim_id}`}>
                            Open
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
