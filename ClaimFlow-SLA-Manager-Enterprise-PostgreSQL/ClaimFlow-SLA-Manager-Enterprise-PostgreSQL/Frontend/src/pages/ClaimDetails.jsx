import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import {
  deleteDocument,
  downloadDocument,
  getClaim,
  respondToInformation,
  submitClaim,
  submitFeedback,
  updateClaim,
  uploadDocument,
  validateClaim,
} from "../services/claimApi";
import "./Claims.css";
const API_BASE_URL = "http://127.0.0.1:8000/api/v1";


const requiredTypes = ["HOSPITAL_BILL", "DISCHARGE_SUMMARY", "MEDICAL_REPORT"];
const labels = {
  HOSPITAL_BILL: "Hospital Bill",
  DISCHARGE_SUMMARY: "Discharge Summary",
  MEDICAL_REPORT: "Medical Report",
  PRESCRIPTION: "Prescription",
  PAYMENT_RECEIPT: "Payment Receipt",
  OTHER: "Other",
};

function getWorkflowStep(claim, documentsComplete, validation) {
  // Claim details page is opened only after a claim/draft exists.
  // Step 2 = draft exists but required documents are incomplete.
  // Step 3 = all required documents are uploaded, so the claim is ready for review.
  // Step 4 = validation is ready or the claim has already moved beyond DRAFT.
  if (claim.status !== "DRAFT") return 4;
  if (validation?.ready_for_submission) return 4;
  if (documentsComplete) return 3;
  return 2;
}

function ClaimDetails() {
  const { claimId } = useParams();
  const navigate = useNavigate();
  const location = useLocation();

  const [claim, setClaim] = useState(null);

const [user, setUser] = useState(() => {
  try {
    return JSON.parse(localStorage.getItem("user") || "null");
  } catch {
    return null;
  }
});

const [error, setError] = useState("");


  const [busy, setBusy] = useState(false);
  const [docType, setDocType] = useState(requiredTypes[0]);
  const [file, setFile] = useState(null);
  const [progress, setProgress] = useState(0);
  const [info, setInfo] = useState("");
  const [rating, setRating] = useState(5);
  const [comments, setComments] = useState("");

  async function load() {
    try {
      setError("");
      setClaim(await getClaim(claimId));
    } catch (e) {
      setError(e.message);
    }
  }

  useEffect(() => {
    load();
  }, [claimId]);

  useEffect(() => {
  const token = localStorage.getItem("access_token");

  if (!token) {
    navigate("/auth");
    return;
  }

  fetch("http://127.0.0.1:8000/api/v1/users/me", {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  })
    .then(async (response) => {
      if (!response.ok) {
        throw new Error("Authentication failed");
      }

      return response.json();
    })
    .then((userData) => {
      setUser(userData);

      // Store latest user details
      localStorage.setItem("user", JSON.stringify(userData));
    })
    .catch((profileError) => {
      console.error("Claim details profile loading error:", profileError);

      localStorage.removeItem("access_token");
      localStorage.removeItem("user");

      navigate("/auth");
    });
}, [navigate]);

  useEffect(() => {
    if (location.state?.draftSaved) {
      // Keep the browser history clean after showing the confirmation.
      window.history.replaceState({}, document.title);
    }
  }, [location.state]);

  const action = async (fn) => {
    try {
      setBusy(true);
      setError("");
      await fn();
      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  if (!claim) {
    return (
      <div className="claims-page">
        <main className="claims-content">
          {error ? <p className="message error">{error}</p> : <p>Loading claim...</p>}
          <Link to="/claims">← Back to claims</Link>
        </main>
      </div>
    );
  }

  const validation = claim.validation;
  const canEdit = ["DRAFT", "NEEDS_INFORMATION"].includes(claim.status);
  const isInformationUpdate = claim.status === "NEEDS_INFORMATION";
  const uploadedTypes = new Set((claim.documents || []).map((doc) => doc.document_type));
  const missingRequired = requiredTypes.filter((type) => !uploadedTypes.has(type));
  const documentsComplete = missingRequired.length === 0;
  const currentStep = getWorkflowStep(claim, documentsComplete, validation);

  const getCheck = (name) =>
    validation?.checks?.find((check) => check.name === name);

  const requiredDocumentsCheck = getCheck("REQUIRED_DOCUMENTS");
  const checkOrder = [
    "REQUIRED_FIELDS",
    "CLAIM_TYPE",
    "TREATMENT_DATE",
    "CLAIM_AMOUNT",
    "REQUIRED_DOCUMENTS",
    "DUPLICATE_CHECK",
  ];

  const formValues = {
    claim_type: claim.claim_type,
    reason_for_claim: claim.reason_for_claim,
    hospital_name: claim.hospital_name,
    hospital_address: claim.hospital_address,
    pincode: claim.pincode,
    treatment_date: claim.treatment_date,
    treatment_details: claim.treatment_details,
    claimed_amount: claim.claimed_amount,
  };

  async function saveDraft(e) {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    const payload = Object.fromEntries(data.entries());
    payload.claimed_amount = Number(payload.claimed_amount);

    await action(() => updateClaim(claimId, payload));
    alert(isInformationUpdate ? "Claim changes saved." : "Claim saved to Draft.");
  }

  const logout = () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("user");
    navigate("/");
  };

  const fullName = (user?.full_name || "User").trim() || "User";
  const initialLetter = fullName.charAt(0).toUpperCase();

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
          <div className="user-avatar">
            {initialLetter}
          </div>

          <div className="sidebar-user-copy">
            <strong>{fullName}</strong>
            <span>{user?.user_id || ""}</span>
          </div>

          <button
            className="sidebar-logout"
            onClick={logout}
            aria-label="Logout"
            title="Logout"
          >
            ↪
          </button>
        </div>
      </aside>

      <section className="claimant-main">
        <header className="claimant-topbar">
          <div>
            <span>Health Insurance Claim Management</span>
            <h1>Claim Details</h1>
          </div>
          <div className="role-pill">CLAIMANT</div>
        </header>

        <main className="claim-details-content">
          <div className="claim-details-heading">
            <div>
              <Link to="/claims">← Back to claims</Link>
              <h2>{claim.claim_id}</h2>
              <p>{claim.claim_type} • {claim.hospital_name}</p>
            </div>
            <span className={`detail-status ${claim.status}`}>
              {claim.status.replaceAll("_", " ")}
            </span>
          </div>

          {error && <p className="message error">{error}</p>}

          {claim.sla?.sla_escalated && (
            <div className="claim-card" style={{ marginBottom: 18, padding: 18, border: "1px solid #f0d79b", background: "#fffaf0" }}>
              <strong>Claim escalated to Claim Manager</strong>
              <p style={{ margin: "7px 0 0", color: "#6b5a36" }}>
                Your claim reached the 7-day processing SLA without finalization. It has been escalated to a Claim Manager and has an additional 3 days for finalization.
              </p>
              <small style={{ color: "#806b43" }}>
                Manager deadline: {claim.sla.manager_deadline_at ? new Date(claim.sla.manager_deadline_at).toLocaleString("en-IN") : "—"}
              </small>
            </div>
          )}

          <div className="claim-stepper claim-details-stepper" aria-label="Claim submission progress">
            <div
              className={`claim-step ${currentStep > 1 ? "completed" : ""} ${currentStep === 1 ? "active" : ""}`}
              aria-current={currentStep === 1 ? "step" : undefined}
            >
              <span>{currentStep > 1 ? "✓" : "1"}</span>
              <strong>Claim details</strong>
            </div>

            <div className={`claim-step-line ${currentStep > 2 ? "completed" : ""}`} />

            <div
              className={`claim-step ${currentStep > 2 ? "completed" : ""} ${currentStep === 2 ? "active" : ""}`}
              aria-current={currentStep === 2 ? "step" : undefined}
            >
              <span>{currentStep > 2 ? "✓" : "2"}</span>
              <strong>Required documents</strong>
            </div>

            <div className={`claim-step-line ${currentStep > 3 ? "completed" : ""}`} />

            <div
              className={`claim-step ${currentStep > 3 ? "completed" : ""} ${currentStep === 3 ? "active" : ""}`}
              aria-current={currentStep === 3 ? "step" : undefined}
            >
              <span>{currentStep > 3 ? "✓" : "3"}</span>
              <strong>Review</strong>
            </div>

            <div className={`claim-step-line ${currentStep > 4 ? "completed" : ""}`} />

            <div
              className={`claim-step ${currentStep === 4 ? "active" : ""}`}
              aria-current={currentStep === 4 ? "step" : undefined}
            >
              <span>{currentStep === 4 ? "4" : "4"}</span>
              <strong>Submit</strong>
            </div>
          </div>

          {canEdit ? (
            <>
              {isInformationUpdate && (
                <div className="claim-card information-update-banner">
                  <div>
                    <strong>Additional information requested</strong>
                    <p>
                      Your claim is in <b>NEEDS INFORMATION</b> status. This is your final opportunity to correct the claim details and replace or add supporting documents before resubmitting it.
                    </p>
                    {claim.remarks && <p><strong>Officer request:</strong> {claim.remarks}</p>}
                  </div>
                </div>
              )}

              <form className="claim-card claim-edit-card" onSubmit={saveDraft}>
              <div className="raise-form-grid">
                <div className="form-group">
                  <label>Claim type</label>
                  <select name="claim_type" defaultValue={formValues.claim_type}>
                    <option>HOSPITALIZATION</option>
                    <option>OUTPATIENT</option>
                    <option>ACCIDENT</option>
                  </select>
                </div>

                <div className="form-group">
                  <label>Treatment date</label>
                  <input name="treatment_date" type="date" defaultValue={formValues.treatment_date} />
                </div>

                <div className="form-group">
                  <label>Hospital name</label>
                  <input name="hospital_name" defaultValue={formValues.hospital_name} />
                </div>

                <div className="form-group">
                  <label>Pincode</label>
                  <input name="pincode" defaultValue={formValues.pincode} />
                </div>

                <div className="form-group full">
                  <label>Hospital address</label>
                  <textarea name="hospital_address" defaultValue={formValues.hospital_address} />
                </div>

                <div className="form-group full">
                  <label>Reason for claim</label>
                  <textarea name="reason_for_claim" defaultValue={formValues.reason_for_claim} />
                </div>

                <div className="form-group">
                  <label>Claimed amount</label>
                  <input name="claimed_amount" type="number" step="0.01" defaultValue={formValues.claimed_amount} />
                </div>

                <div className="form-group full">
                  <label>Treatment details</label>
                  <textarea name="treatment_details" defaultValue={formValues.treatment_details} />
                </div>
              </div>

              <div className="form-actions">
                <button className="claim-button" disabled={busy}>
                  {isInformationUpdate ? "Save Changes" : "Save Draft"}
                </button>
              </div>
              </form>
            </>
          ) : (
            <div className="claim-card detail-grid">
              <div><span>Claimed amount</span><strong>₹ {Number(claim.claimed_amount).toLocaleString("en-IN")}</strong></div>
              <div><span>Treatment date</span><strong>{new Date(claim.treatment_date).toLocaleDateString("en-IN")}</strong></div>
              <div><span>Assigned officer</span><strong>{claim.assigned_officer_id || "Not assigned"}</strong></div>
              <div><span>Submitted</span><strong>{claim.submitted_at ? new Date(claim.submitted_at).toLocaleString("en-IN") : "Not submitted"}</strong></div>
              <div><span>Reason</span><strong>{claim.reason_for_claim}</strong></div>
              <div><span>Treatment details</span><strong>{claim.treatment_details}</strong></div>
              <div><span>Hospital address</span><strong>{claim.hospital_address}, {claim.pincode}</strong></div>
              {claim.remarks && <div><span>Remarks</span><strong>{claim.remarks}</strong></div>}
            </div>
          )}

          <section className="claim-card section">
            <div className="section-heading-row">
              <div>
                <h2>Supporting documents</h2>
                <p className="muted">Required: Hospital Bill, Discharge Summary, Medical Report</p>
              </div>
              <span className={`document-counter ${documentsComplete ? "complete" : "pending"}`}>
                {requiredTypes.length - missingRequired.length}/{requiredTypes.length} required
              </span>
            </div>

            {canEdit && (
              <div className="document-upload-row">
                <select value={docType} onChange={(e) => setDocType(e.target.value)}>
                  {requiredTypes.map((type) => (
                    <option key={type} value={type}>{labels[type]}</option>
                  ))}
                </select>

                <input
                  type="file"
                  accept=".pdf,.jpg,.jpeg,.png"
                  onChange={(e) => setFile(e.target.files?.[0] || null)}
                />

                <button
                  className="claim-button"
                  disabled={!file || busy}
                  onClick={() => action(async () => {
                    await uploadDocument(claimId, docType, file, setProgress);
                    setFile(null);
                    setProgress(0);
                  })}
                >
                  {progress ? `Uploading ${progress}%` : "Upload"}
                </button>
              </div>
            )}

            <div className="required-document-list">
              {requiredTypes.map((type) => {
                const uploaded = claim.documents.find((doc) => doc.document_type === type);
                return (
                  <div className={`required-document-row ${uploaded ? "uploaded" : "missing"}`} key={type}>
                    <span className="document-state">{uploaded ? "✓" : "!"}</span>
                    <div>
                      <strong>{labels[type]}</strong>
                      <small>{uploaded ? uploaded.original_file_name : "Required before submission"}</small>
                    </div>
                    {uploaded && (
                      <button
                        className="text-button"
                        onClick={() => downloadDocument(claimId, uploaded)}
                      >
                        Download
                      </button>
                    )}
                  </div>
                );
              })}
            </div>

            {claim.documents.length > 0 && (
              <div className="uploaded-documents">
                <h3>Uploaded documents</h3>
                {claim.documents.map((doc) => (
                  <div className="document-row" key={doc.document_id}>
                    <div>
                      <strong>{labels[doc.document_type] || doc.document_type}</strong>
                      <small>{doc.original_file_name} • {Math.ceil(doc.file_size / 1024)} KB</small>
                    </div>
                    <div>
                      <button className="claim-button secondary" onClick={() => downloadDocument(claimId, doc)}>
                        Download
                      </button>
                      {canEdit && (
                        <button
                          className="claim-button secondary"
                          onClick={() => action(() => deleteDocument(claimId, doc.document_id))}
                        >
                          Delete
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="claim-card section validation-card">
            <div className="section-heading-row validation-heading">
              <div>
                <h2>Automated claim validation</h2>
                <p className="muted">These are deterministic rules, not an AI decision.</p>
              </div>
              <button
                className="claim-button secondary"
                disabled={busy}
                onClick={() => action(() => validateClaim(claimId))}
              >
                Run validation
              </button>
            </div>

            <div className={`validation-banner ${validation?.ready_for_submission ? "ready" : "not-ready"}`}>
              <strong>
                {validation?.ready_for_submission ? "Ready for submission" : "Not ready for submission"}
              </strong>
              <span>
                {validation?.ready_for_submission
                  ? "All required checks have passed."
                  : "Resolve the failed checks below."}
              </span>
            </div>

            <div className="validation-grid">
              {checkOrder.map((name) => {
                const check = getCheck(name);
                if (!check) return null;

                return (
                  <div key={name} className={`validation-check-card ${check.passed ? "passed" : "failed"}`}>
                    <span className="validation-icon">{check.passed ? "✓" : "!"}</span>
                    <div>
                      <strong>{name.replaceAll("_", " ")}</strong>
                      <p>{check.message}</p>
                    </div>
                  </div>
                );
              })}
            </div>

            <div className="submit-area">
              {canEdit && (
                <>
                  <button
                    className={`claim-button submit-claim-button ${validation?.ready_for_submission ? "" : "disabled-submit"}`}
                    disabled={busy || !validation?.ready_for_submission}
                    onClick={() => action(() => submitClaim(claimId))}
                  >
                    {isInformationUpdate ? "Submit Updated Claim" : "Submit claim"}
                  </button>
                  {!validation?.ready_for_submission && (
                    <span className="muted">
                      Upload all 3 required documents and pass all checks first.
                    </span>
                  )}
                </>
              )}
            </div>

            {/* The backend remains the source of truth. This local value is only
                used to keep the visual checkpoint synchronized with uploaded docs. */}
            <div className={`required-checkpoint-note ${documentsComplete ? "green" : "red"}`}>
              Required Documents: {documentsComplete ? "Complete — you can submit once all checks pass." : `Missing ${missingRequired.map((type) => labels[type]).join(", ")}`}
            </div>

            {requiredDocumentsCheck && !requiredDocumentsCheck.passed && (
              <div className="validation-helper">
                {requiredDocumentsCheck.message}
              </div>
            )}
          </section>

          {claim.status === "NEEDS_INFORMATION" && (
            <section className="claim-card section">
              <h2>Provide Additional Information</h2>
              <textarea value={info} onChange={(e) => setInfo(e.target.value)} placeholder="Describe the information provided..." />
              <div className="form-actions">
                <button
                  className="claim-button"
                  disabled={busy || info.trim().length < 3}
                  onClick={() => action(async () => {
                    await respondToInformation(claimId, info);
                    setInfo("");
                  })}
                >
                  Send Information
                </button>
              </div>
            </section>
          )}

          <section className="claim-card section">
            <h2>Claim history</h2>
            {claim.history.length === 0 ? (
              <p className="muted">No status history yet. Draft creation is not a status transition.</p>
            ) : (
              claim.history.map((item) => (
                <div className="timeline-item" key={item.history_id}>
                  <strong>{item.status_from ? `${item.status_from} → ` : ""}{item.status_to}</strong>
                  <small>{item.updated_by_user_id} • {new Date(item.changed_at).toLocaleString("en-IN")}</small>
                  {item.remarks && <div>{item.remarks}</div>}
                </div>
              ))
            )}
          </section>

          {["APPROVED", "REJECTED"].includes(claim.status) && (
            <section className="claim-card section">
              <h2>Claim Feedback</h2>
              <div className="form-grid">
                <div className="form-group">
                  <label>Rating</label>
                  <select value={rating} onChange={(e) => setRating(Number(e.target.value))}>
                    {[5, 4, 3, 2, 1].map((x) => <option key={x} value={x}>{x} / 5</option>)}
                  </select>
                </div>
                <div className="form-group full">
                  <label>Comments</label>
                  <textarea value={comments} onChange={(e) => setComments(e.target.value)} maxLength="1000" />
                </div>
              </div>
              <button
                className="claim-button"
                disabled={busy}
                onClick={() => action(() => submitFeedback(claimId, { rating, comments: comments || null }))}
              >
                Submit Feedback
              </button>
            </section>
          )}
        </main>
      </section>
    </div>
  );
}

export default ClaimDetails;
