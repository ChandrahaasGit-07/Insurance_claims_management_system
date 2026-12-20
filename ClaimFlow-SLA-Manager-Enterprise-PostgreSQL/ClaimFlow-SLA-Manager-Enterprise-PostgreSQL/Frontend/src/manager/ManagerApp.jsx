import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import "./ManagerDashboard.css";

const API = "http://127.0.0.1:8000/api/v1/manager";

async function request(path, options = {}) {
  const token = localStorage.getItem("access_token");
  if (!token) throw new Error("Please login to continue.");
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      Authorization: `Bearer ${token}`,
      ...(options.headers || {}),
    },
  });
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data?.detail;
    throw new Error(typeof detail === "string" ? detail : detail?.message || "Request failed.");
  }
  return data;
}

const money = (value) => new Intl.NumberFormat("en-IN", {
  style: "currency", currency: "INR", maximumFractionDigits: 0,
}).format(Number(value || 0));

const dateTime = (value) => value ? new Date(value).toLocaleString("en-IN", {
  day: "2-digit", month: "short", year: "numeric", hour: "numeric", minute: "2-digit",
}) : "—";

function slaLabel(sla) {
  if (!sla) return "—";
  if (sla.sla_status === "MANAGER_SLA_BREACHED") return "Manager SLA breached";
  if (sla.sla_status === "ESCALATED") return "Escalated";
  return "Active";
}

export default function ManagerApp() {
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [selectedId, setSelectedId] = useState("");
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("ALL");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const refresh = async () => {
    try {
      setLoading(true);
      const result = await request("/dashboard");
      setData(result);
      setSelectedId((current) => current || result.claims?.[0]?.claim_id || "");
      setError("");
    } catch (e) {
      if (/role|login|permission|401|403/i.test(e.message)) {
        localStorage.removeItem("access_token");
        localStorage.removeItem("user");
        navigate("/auth");
        return;
      }
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const stored = JSON.parse(localStorage.getItem("user") || "null");
    if (!stored || stored.role !== "CLAIM_MANAGER") {
      navigate("/dashboard");
      return;
    }
    refresh();
  }, [navigate]);

  const claims = data?.claims || [];
  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return claims.filter((claim) => {
      const matchesSearch = !q || [
        claim.claim_id, claim.claimant_name, claim.hospital_name, claim.claim_type,
        claim.status, claim.sla?.sla_status,
      ].join(" ").toLowerCase().includes(q);
      const matchesFilter =
        filter === "ALL" ||
        (filter === "BREACHED" && claim.sla?.sla_status === "MANAGER_SLA_BREACHED") ||
        (filter === "ACTIVE" && claim.sla?.sla_status !== "MANAGER_SLA_BREACHED");
      return matchesSearch && matchesFilter;
    });
  }, [claims, search, filter]);

  const selected = claims.find((claim) => claim.claim_id === selectedId) || filtered[0] || null;

  const act = async (action) => {
    if (!selected) return;
    let reason = "";
    if (action === "reject") {
      reason = window.prompt("Enter the reason for rejection:") || "";
      if (!reason.trim()) return;
    }
    try {
      const result = await request(`/claims/${selected.claim_id}/${action}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reason }),
      });
      setNotice(result.message || "Claim updated.");
      await refresh();
    } catch (e) {
      setError(e.message);
    }
  };

  const logout = () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user");
    navigate("/");
  };

  if (loading && !data) return <div className="manager-loading">Loading Claim Manager dashboard...</div>;

  return (
    <div className="manager-shell">
      <aside className="manager-sidebar">
        <div>
          <div className="manager-brand"><span>CF</span><div><strong>ClaimFlow</strong><small>Enterprise Operations</small></div></div>
          <div className="manager-workspace">CLAIM MANAGER</div>
          <nav>
            <button className="manager-nav active">SLA Escalations</button>
            <button className="manager-nav" onClick={() => refresh()}>Refresh Queue</button>
          </nav>
        </div>
        <button className="manager-logout" onClick={logout}>Logout</button>
      </aside>

      <main className="manager-main">
        <header className="manager-topbar">
          <div><span>Claims Operations</span><h1>Claim Manager Dashboard</h1></div>
          <div className="manager-user"><div className="manager-avatar">{(data?.manager?.name || "CM").split(" ").map((x) => x[0]).join("").slice(0,2)}</div><div><strong>{data?.manager?.name || "Claim Manager"}</strong><small>Claim Manager</small></div></div>
        </header>

        {error && <div className="manager-alert error">{error}</div>}
        {notice && <div className="manager-alert success">{notice}</div>}

        <section className="manager-metrics">
          <div><span>Active escalations</span><strong>{data?.metrics?.active_escalated ?? 0}</strong><small>Claims requiring manager review</small></div>
          <div><span>Manager SLA breached</span><strong>{data?.metrics?.manager_sla_breached ?? 0}</strong><small>Past the additional 3-day window</small></div>
          <div><span>Total escalated</span><strong>{data?.metrics?.total_escalated ?? 0}</strong><small>Current operational history</small></div>
          <div><span>Escalated exposure</span><strong>{money(data?.metrics?.total_claim_amount)}</strong><small>Active claim value</small></div>
        </section>

        <section className="manager-board">
          <div className="manager-list-panel">
            <div className="manager-section-head"><div><span>SLA QUEUE</span><h2>Escalated claims</h2></div><span className="queue-count">{filtered.length}</span></div>
            <div className="manager-controls">
              <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search claim, claimant or hospital..." />
              <select value={filter} onChange={(e) => setFilter(e.target.value)}>
                <option value="ALL">All</option><option value="ACTIVE">Active</option><option value="BREACHED">Manager SLA breached</option>
              </select>
            </div>
            <div className="manager-table-wrap">
              <table>
                <thead><tr><th>Claim</th><th>Claimant</th><th>Amount</th><th>Escalated</th><th>Manager deadline</th><th>SLA</th></tr></thead>
                <tbody>
                  {filtered.map((claim) => (
                    <tr key={claim.claim_id} className={selected?.claim_id === claim.claim_id ? "selected" : ""} onClick={() => setSelectedId(claim.claim_id)}>
                      <td><strong>{claim.claim_id}</strong><small>{claim.claim_type}</small></td>
                      <td>{claim.claimant_name}<small>{claim.hospital_name}</small></td>
                      <td>{money(claim.claim_amount)}</td>
                      <td>{dateTime(claim.sla?.sla_escalated_at)}</td>
                      <td>{dateTime(claim.sla?.manager_deadline_at)}</td>
                      <td><span className={`manager-sla ${claim.sla?.sla_status === "MANAGER_SLA_BREACHED" ? "breached" : "active"}`}>{slaLabel(claim.sla)}</span></td>
                    </tr>
                  ))}
                  {!filtered.length && <tr><td colSpan="6" className="manager-empty">No escalated claims require attention.</td></tr>}
                </tbody>
              </table>
            </div>
          </div>

          <aside className="manager-detail">
            {!selected ? <div className="manager-empty large">Select an escalated claim to review.</div> : (
              <>
                <div className="detail-title"><div><span>ESCALATED CLAIM</span><h2>{selected.claim_id}</h2><p>{selected.claimant_name} · {selected.claim_type}</p></div><span className={`manager-sla ${selected.sla?.sla_status === "MANAGER_SLA_BREACHED" ? "breached" : "active"}`}>{slaLabel(selected.sla)}</span></div>

                <div className="escalation-banner">
                  <strong>SLA escalation</strong>
                  <p>The original 7-day processing window was reached without finalization. This claim received an additional 3-day Claim Manager review window.</p>
                  <div><span>Original deadline</span><b>{dateTime(selected.sla?.sla_deadline_at)}</b><span>Manager deadline</span><b>{dateTime(selected.sla?.manager_deadline_at)}</b></div>
                </div>

                <div className="manager-detail-grid">
                  <div><span>Claimant</span><strong>{selected.claimant_name}</strong></div>
                  <div><span>Hospital</span><strong>{selected.hospital_name}</strong></div>
                  <div><span>Claim amount</span><strong>{money(selected.claim_amount)}</strong></div>
                  <div><span>Original officer</span><strong>{selected.assigned_officer_id || "Not assigned"}</strong></div>
                  <div><span>Submitted</span><strong>{dateTime(selected.submitted_at)}</strong></div>
                  <div><span>Escalated</span><strong>{dateTime(selected.sla?.sla_escalated_at)}</strong></div>
                </div>

                <div className="manager-reason"><span>Claim details</span><p>{selected.reason_for_claim || "—"}</p><p>{selected.treatment_details || "—"}</p></div>

                {selected.status !== "APPROVED" && selected.status !== "REJECTED" && (
                  <div className="manager-actions">
                    <button className="reject" onClick={() => act("reject")}>Reject</button>
                    <button className="approve" onClick={() => act("approve")}>Finalize & Approve</button>
                  </div>
                )}
              </>
            )}
          </aside>
        </section>
      </main>
    </div>
  );
}
