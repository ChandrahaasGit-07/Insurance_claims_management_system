import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { createClaim } from "../services/claimApi";
import "./Claims.css";

const API_BASE_URL = "http://127.0.0.1:8000/api/v1";

const initial = {
  claim_type: "HOSPITALIZATION",
  reason_for_claim: "",
  hospital_name: "",
  hospital_address: "",
  pincode: "",
  treatment_date: "",
  treatment_details: "",
  claimed_amount: "",
};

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
  };

  return <svg {...common}>{paths[name]}</svg>;
}

function ClaimForm() {
  const navigate = useNavigate();
  const [form, setForm] = useState(initial);
  const [user, setUser] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("user") || "null");
    } catch {
      return null;
    }
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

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
        console.error("Claim form profile loading error:", profileError);
        localStorage.removeItem("access_token");
        localStorage.removeItem("user");
        navigate("/auth");
      });
  }, [navigate]);

  const change = (e) =>
    setForm((current) => ({ ...current, [e.target.name]: e.target.value }));

  async function submit(e) {
    e.preventDefault();

    try {
      setBusy(true);
      setError("");

      const claim = await createClaim({
        ...form,
        claimed_amount: Number(form.claimed_amount),
      });

      // The backend still creates the claim as DRAFT.
      // Only the frontend presentation is being changed here.
      alert("Claim saved to Draft.");
      navigate(`/claims/${claim.claim_id}`, { state: { draftSaved: true } });
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  const logout = () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user");
    navigate("/");
  };

  const fullName = (user?.full_name || "User").trim() || "User";
  const firstName = fullName.split(/\s+/)[0];
  const initialLetter = fullName.charAt(0).toUpperCase();

  return (
    <div className="claimant-shell claims-shell raise-claim-page">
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
            <button className="sidebar-link active" onClick={() => navigate("/claims/new")}>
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

        <main className="raise-claim-content">
          <div className="raise-claim-heading">
            <div>
              <div className="section-kicker">CLAIM SUBMISSION</div>
              <h2>Raise a health claim</h2>
              <p>Enter your claim details to create a draft. Required documents are uploaded in the next step.</p>
            </div>
          </div>

          <div className="claim-stepper" aria-label="Claim submission progress">
            <div className="claim-step active">
              <span>1</span>
              <strong>Claim details</strong>
            </div>
            <div className="claim-step-line" />
            <div className="claim-step">
              <span>2</span>
              <strong>Required documents</strong>
            </div>
            <div className="claim-step-line" />
            <div className="claim-step">
              <span>3</span>
              <strong>Review</strong>
            </div>
            <div className="claim-step-line" />
            <div className="claim-step">
              <span>4</span>
              <strong>Submit</strong>
            </div>
          </div>

          <div className="draft-info-banner">
            <strong>Why a draft?</strong>
            <span>The backend needs a claim ID before documents can be associated with the claim.</span>
          </div>

          {error && <p className="message error">{error}</p>}

          <form className="raise-claim-card" onSubmit={submit}>
            <div className="claim-card-heading">
              <h3>Claim details</h3>
              <p>Please provide the claim information required to create a draft. Fields marked with <b>*</b> are required.</p>
            </div>

            <div className="raise-form-grid">
              <div className="form-group">
                <label>Claim type <em>*</em></label>
                <select name="claim_type" value={form.claim_type} onChange={change} required>
                  <option value="HOSPITALIZATION">HOSPITALIZATION</option>
                  <option value="OUTPATIENT">OUTPATIENT</option>
                  <option value="ACCIDENT">ACCIDENT</option>
                </select>
              </div>

              <div className="form-group">
                <label>Treatment date <em>*</em></label>
                <input
                  name="treatment_date"
                  type="date"
                  value={form.treatment_date}
                  onChange={change}
                  required
                />
              </div>

              <div className="form-group">
                <label>Hospital name <em>*</em></label>
                <input
                  name="hospital_name"
                  placeholder="Enter hospital name"
                  value={form.hospital_name}
                  onChange={change}
                  required
                />
              </div>

              <div className="form-group">
                <label>Pincode <em>*</em></label>
                <input
                  name="pincode"
                  inputMode="numeric"
                  maxLength="6"
                  placeholder="Enter pincode"
                  value={form.pincode}
                  onChange={change}
                  required
                />
              </div>

              <div className="form-group full">
                <label>Hospital address <em>*</em></label>
                <textarea
                  name="hospital_address"
                  placeholder="Enter hospital address"
                  value={form.hospital_address}
                  onChange={change}
                  required
                />
              </div>

              <div className="form-group">
                <label>Reason for claim <em>*</em></label>
                <textarea
                  name="reason_for_claim"
                  placeholder="Enter reason for claim"
                  value={form.reason_for_claim}
                  onChange={change}
                  required
                />
              </div>

              <div className="form-group">
                <label>Treatment details <em>*</em></label>
                <textarea
                  name="treatment_details"
                  placeholder="Enter treatment details"
                  value={form.treatment_details}
                  onChange={change}
                  required
                />
              </div>

              <div className="form-group amount-field">
                <label>Claimed amount <em>*</em></label>
                <input
                  name="claimed_amount"
                  type="number"
                  min="0.01"
                  step="0.01"
                  placeholder="₹ 0.00"
                  value={form.claimed_amount}
                  onChange={change}
                  required
                />
              </div>
            </div>

            <div className="raise-form-actions">
              <button
                type="button"
                className="claim-button secondary"
                onClick={() => navigate("/dashboard")}
                disabled={busy}
              >
                Cancel
              </button>
              <button className="claim-button save-draft-button" disabled={busy}>
                {busy ? "Saving..." : "Save Draft"}
              </button>
            </div>
          </form>
        </main>
      </section>
    </div>
  );
}

export default ClaimForm;
