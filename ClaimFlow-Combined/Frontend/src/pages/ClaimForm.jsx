import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { createClaim } from "../services/claimApi";
import "./Claims.css";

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

function ClaimForm() {
  const navigate = useNavigate();
  const [form, setForm] = useState(initial);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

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
          <button className="sidebar-link active" onClick={() => navigate("/claims/new")}>
            Raise Claim
          </button>
          <button className="sidebar-link" onClick={() => navigate("/claims")}>
            My Claims
          </button>
        </nav>

        <div className="sidebar-user">
          <strong>Logged-in claimant</strong>
          <span>JWT authenticated</span>
          <small>Claim data is linked to your account.</small>
        </div>
      </aside>

      <section className="claimant-main">
        <header className="claimant-topbar">
          <div>
            <span>Health Insurance Claim Management</span>
            <h1>Raise a Claim</h1>
          </div>
          <div className="role-pill">CLAIMANT</div>
        </header>

        <main className="raise-claim-content">
          <div className="raise-claim-heading">
            <h2>Raise a health claim</h2>
            <p>Step 1 creates a draft. Then upload required documents, validate, and submit.</p>
          </div>

          <div className="draft-info-banner">
            <strong>Why a draft?</strong>
            <span>The backend needs a claim ID before documents can be associated with the claim.</span>
          </div>

          {error && <p className="message error">{error}</p>}

          <form className="raise-claim-card" onSubmit={submit}>
            <div className="raise-form-grid">
              <div className="form-group">
                <label>Claim type</label>
                <select name="claim_type" value={form.claim_type} onChange={change} required>
                  <option value="HOSPITALIZATION">HOSPITALIZATION</option>
                  <option value="OUTPATIENT">OUTPATIENT</option>
                  <option value="ACCIDENT">ACCIDENT</option>
                </select>
              </div>

              <div className="form-group">
                <label>Treatment date</label>
                <input
                  name="treatment_date"
                  type="date"
                  value={form.treatment_date}
                  onChange={change}
                  required
                />
              </div>

              <div className="form-group">
                <label>Hospital name</label>
                <input
                  name="hospital_name"
                  value={form.hospital_name}
                  onChange={change}
                  required
                />
              </div>

              <div className="form-group">
                <label>Pincode</label>
                <input
                  name="pincode"
                  inputMode="numeric"
                  maxLength="6"
                  value={form.pincode}
                  onChange={change}
                  required
                />
              </div>

              <div className="form-group full">
                <label>Hospital address</label>
                <textarea
                  name="hospital_address"
                  value={form.hospital_address}
                  onChange={change}
                  required
                />
              </div>

              <div className="form-group full">
                <label>Reason for claim</label>
                <textarea
                  name="reason_for_claim"
                  value={form.reason_for_claim}
                  onChange={change}
                  required
                />
              </div>

              <div className="form-group">
                <label>Claimed amount</label>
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

              <div className="form-group full">
                <label>Treatment details</label>
                <textarea
                  name="treatment_details"
                  value={form.treatment_details}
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
