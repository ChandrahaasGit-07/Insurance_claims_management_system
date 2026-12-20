import { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import './styles.css';

const API_BASE = 'http://127.0.0.1:8000/api/v1/officer';

const statusConfig = {
  SUBMITTED: { label: 'Submitted', className: 'status submitted' },
  UNDER_REVIEW: { label: 'Under Review', className: 'status under-review' },
  NEEDS_INFO: { label: 'Needs Info', className: 'status needs-info' },
  NEEDS_INFORMATION: { label: 'Needs Info', className: 'status needs-info' },
  APPROVED: { label: 'Approved', className: 'status approved' },
  REJECTED: { label: 'Rejected', className: 'status rejected' },
};

const panelTabs = ['Overview', 'Documents', 'AI Analysis', 'History', 'Remarks'];

function formatCurrency(value) {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(Number(value || 0));
}

function formatDate(value) {
  if (!value) return '—';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString('en-GB', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  });
}

function getStatusMeta(status) {
  return statusConfig[String(status || '').toUpperCase()] || {
    label: status || 'Unknown',
    className: 'status default',
  };
}

function normalizeStatusKey(status) {
  return getStatusMeta(status).label.toLowerCase().replace(/\s+/g, '-');
}

function getNotificationLabel(item) {
  if (item.message.toLowerCase().includes('urgent')) return 'Urgent verification';
  if (item.message.toLowerCase().includes('approved')) return 'Approval update';
  if (item.message.toLowerCase().includes('invoice')) return 'Information request';
  return 'New claim activity';
}

async function fetchJson(url, options = {}) {
  const token = localStorage.getItem('access_token');
  if (!token) throw new Error('Please login to continue.');

  const response = await fetch(`${API_BASE}${url}`, {
    ...options,
    headers: {
      Authorization: `Bearer ${token}`,
      ...(options.headers || {}),
    },
  });

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data?.detail;
    throw new Error(typeof detail === 'string' ? detail : detail?.message || `Request failed: ${response.status}`);
  }
  return data;
}

export default function App() {
  const navigate = useNavigate();
  const [currentUser, setCurrentUser] = useState(() => {
    try { return JSON.parse(localStorage.getItem('user') || 'null'); } catch { return null; }
  });
  const [claims, setClaims] = useState([]);
  const [summary, setSummary] = useState({
    total_claims: 0,
    total_amount: 0,
    assigned_to_you: 0,
    status_counts: {},
  });
  const [notifications, setNotifications] = useState([]);
  const [profile, setProfile] = useState(null);
  const [selectedClaimId, setSelectedClaimId] = useState('');
  const [selectedDocuments, setSelectedDocuments] = useState([]);
  const [documentPreview, setDocumentPreview] = useState(null);
  const [documentLoading, setDocumentLoading] = useState(false);
  const [aiAnalysis, setAiAnalysis] = useState(null);
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState('');
  const [activeFilter, setActiveFilter] = useState('all');
  const [search, setSearch] = useState('');
  const [detailTab, setDetailTab] = useState('Overview');
  const [activeView, setActiveView] = useState('Dashboard');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [actionDialog, setActionDialog] = useState(null);
  const [actionReason, setActionReason] = useState('');

  const refreshData = async () => {
    try {
      setLoading(true);
      const [claimsData, summaryData, notificationsData, profileData] = await Promise.all([
        fetchJson('/claims'),
        fetchJson('/claims/summary'),
        fetchJson('/notifications'),
        fetchJson('/profile').catch(() => null),
      ]);

      setClaims(claimsData || []);
      setSummary(summaryData || {});
      setNotifications(notificationsData || []);
      setProfile(profileData);
      setError('');

      setSelectedClaimId((current) => current || '');
    } catch (err) {
      if (/login|role|permission|401|403/i.test(err.message || '')) {
        localStorage.removeItem('access_token');
        localStorage.removeItem('user');
        navigate('/auth');
        return;
      }
      setError('Unable to load dashboard data from the API.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!localStorage.getItem('access_token')) {
      navigate('/auth');
      return;
    }
    try {
      const stored = JSON.parse(localStorage.getItem('user') || 'null');
      if (!stored || stored.role !== 'CLAIMS_OFFICER') {
        navigate('/dashboard');
        return;
      }
      setCurrentUser(stored);
    } catch {
      localStorage.removeItem('access_token');
      localStorage.removeItem('user');
      navigate('/auth');
      return;
    }
    refreshData();
  }, [navigate]);

  const selectedClaim = useMemo(
    () => claims.find((claim) => claim.claim_id === selectedClaimId) || null,
    [claims, selectedClaimId]
  );

  const canReviewClaim = selectedClaim && !['APPROVED', 'REJECTED'].includes(String(selectedClaim.status || '').toUpperCase()) && !selectedClaim.sla?.sla_escalated;

  const visibleClaims = useMemo(() => {
    const query = search.trim().toLowerCase();

    return claims.filter((claim) => {
      const matchesFilter = activeFilter === 'all' || normalizeStatusKey(claim.status) === activeFilter;

      const haystack = [
        claim.claim_id,
        claim.claimant_name,
        claim.claim_type,
        claim.hospital_name,
        claim.status,
        claim.assigned_officer,
      ]
        .join(' ')
        .toLowerCase();

      return matchesFilter && (!query || haystack.includes(query));
    });
  }, [claims, activeFilter, search]);

  useEffect(() => {
    if (visibleClaims.length === 0 || !selectedClaimId) return;
    const stillVisible = visibleClaims.some((claim) => claim.claim_id === selectedClaimId);
    if (!stillVisible) {
      setSelectedClaimId(visibleClaims[0].claim_id);
    }
  }, [selectedClaimId, visibleClaims]);

  useEffect(() => {
    setAiAnalysis(null);
    setAiError('');
    setDetailTab('Overview');
    if (!selectedClaimId) {
      setSelectedDocuments([]);
      return;
    }

    fetchJson(`/claims/${selectedClaimId}/documents`)
      .then((documents) => setSelectedDocuments(documents || []))
      .catch(() => {
        const claim = claims.find((item) => item.claim_id === selectedClaimId);
        setSelectedDocuments(claim?.documents || []);
      });
  }, [claims, selectedClaimId]);

  const tableFilterOptions = [
    { key: 'all', label: 'All' },
    { key: 'submitted', label: 'New Claims' },
    { key: 'under-review', label: 'Under Review' },
    { key: 'needs-info', label: 'Needs Info' },
    { key: 'approved', label: 'Approved' },
    { key: 'rejected', label: 'Rejected' },
  ];

  const metrics = [
    {
      label: 'Total Claims',
      value: summary.total_claims ?? claims.length,
      meta: `${summary.assigned_to_you ?? 0} assigned to you`,
      tone: 'blue',
      icon: '📋',
    },
    {
      label: 'New Claims',
      value: summary.status_counts?.submitted ?? 0,
      meta: 'Awaiting first review',
      tone: 'amber',
      icon: '!',
    },
    {
      label: 'Approved Claims',
      value: summary.status_counts?.approved ?? 0,
      meta: 'Approved this cycle',
      tone: 'green',
      icon: '✓',
    },
    {
      label: 'Rejected Claims',
      value: summary.status_counts?.rejected ?? 0,
      meta: 'Requiring review',
      tone: 'red',
      icon: '✕',
    },
    {
      label: 'SLA At Risk',
      value: summary.metrics?.sla_at_risk ?? 0,
      meta: 'Approaching deadline',
      tone: 'amber',
      icon: '⏱',
    },
    {
      label: 'Escalated to Manager',
      value: summary.metrics?.sla_escalated ?? 0,
      meta: 'Manager-owned claims',
      tone: 'red',
      icon: '↗',
    },
  ];

  const handleAction = async (action, payload = {}) => {
    if (!selectedClaim) return;

    try {
      const response = await fetchJson(`/claims/${selectedClaim.claim_id}/${action}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          officer_name: profile?.name || currentUser?.full_name || 'Claims Officer',
          reason: payload.reason || '',
          ...payload,
        }),
      });

      await refreshData();
      setDetailTab('History');
      setActionDialog(null);
      setActionReason('');
      setError('');
      return response;
    } catch (err) {
      setError('Unable to update claim status.');
      console.error(err);
    }
  };

  const analyzeSelectedClaim = async () => {
    if (!selectedClaim) return;
    setAiLoading(true);
    setAiError('');
    try {
      const result = await fetchJson(`/claims/${selectedClaim.claim_id}/ai-analysis`);
      setAiAnalysis(result);
      setDetailTab('AI Analysis');
    } catch (err) {
      setAiError(err.message || 'Unable to analyze claim.');
    } finally {
      setAiLoading(false);
    }
  };

  const openActionDialog = (action) => {
    setActionReason('');
    setActionDialog(action);
  };

  const openDocument = async (document) => {
    if (!selectedClaim) return;
    setDocumentLoading(true);
    try {
      const token = localStorage.getItem('access_token');
      const response = await fetch(
        `${API_BASE}/claims/${selectedClaim.claim_id}/documents/${document.document_id}/view`,
        { headers: { Authorization: `Bearer ${token}` } }
      );
      if (!response.ok) {
        const data = await response.json().catch(() => null);
        throw new Error(typeof data?.detail === 'string' ? data.detail : 'Unable to open document.');
      }

      const blob = await response.blob();
      const objectUrl = URL.createObjectURL(blob);
      setDocumentPreview({
        name: document.name,
        url: objectUrl,
        mimeType: document.mime_type || blob.type || 'application/octet-stream',
      });
    } catch (err) {
      setNotice(err.message || 'Unable to open document.');
    } finally {
      setDocumentLoading(false);
    }
  };

  const closeDocumentPreview = () => {
    if (documentPreview?.url) URL.revokeObjectURL(documentPreview.url);
    setDocumentPreview(null);
  };

  const submitReasonedAction = () => {
    if (!actionReason.trim()) return;
    handleAction(actionDialog, { reason: actionReason.trim() });
  };

  const exportReport = () => {
    const rows = claims.map((claim) => [
      claim.claim_id,
      claim.claimant_name,
      claim.claim_type,
      claim.claim_amount,
      claim.status,
      claim.submitted_on,
    ]);
    const csv = [['Claim ID', 'Claimant', 'Type', 'Amount', 'Status', 'Submitted On'], ...rows]
      .map((row) => row.map((value) => `"${String(value ?? '').replaceAll('"', '""')}"`).join(','))
      .join('\n');
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }));
    link.download = 'claimflow-report.csv';
    link.click();
    URL.revokeObjectURL(link.href);
    setNotice('Report exported successfully.');
  };

  const renderClaims = () => (
    <>
      <section className="metrics-grid">
        {metrics.map((metric) => (
          <div key={metric.label} className={`metric-card ${metric.tone}`}>
            <div className="metric-icon">{metric.icon}</div>
            <div className="metric-copy">
              <div className="metric-value">{metric.value}</div>
              <div className="metric-label">{metric.label}</div>
              <div className="metric-sub">{metric.meta}</div>
            </div>
          </div>
        ))}
      </section>

      <section className="main-layout">
        <div className="table-panel">
          <div className="table-header-row">
            <div className="table-title-group">
              <h3>Assigned Claims Register</h3>
            </div>

            <div className="toolbar">
              <button type="button" className="filter-btn" onClick={() => setActiveFilter(activeFilter === 'all' ? 'under-review' : 'all')}>
                {activeFilter === 'all' ? 'Review queue' : 'All claims'}
              </button>
              <div className="search-mini">
                <span>⌕</span>
                <input
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search claims..."
                />
              </div>
            </div>
          </div>

          <div className="tabs-row">
            {tableFilterOptions.map((option) => (
              <button
                type="button"
                key={option.key}
                className={activeFilter === option.key ? 'filter-tab active' : 'filter-tab'}
                onClick={() => setActiveFilter(option.key)}
              >
                {option.label}
                <span>
                  {option.key === 'all'
                    ? claims.length
                    : claims.filter((claim) => normalizeStatusKey(claim.status) === option.key).length}
                </span>
              </button>
            ))}
          </div>

          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Claim ID</th>
                  <th>Claimant Name</th>
                  <th>Claim Type</th>
                  <th>Amount (₹)</th>
                  <th>Status</th>
                  <th>Submitted On</th>
                  <th>SLA</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {visibleClaims.map((claim) => {
                  const statusMeta = getStatusMeta(claim.status);
                  const isSelected = selectedClaim?.claim_id === claim.claim_id;

                  return (
                    <tr key={claim.claim_id} className={isSelected ? 'selected-row' : ''}>
                      <td className="claim-id">{claim.claim_id}</td>
                      <td>{claim.claimant_name}</td>
                      <td>{claim.claim_type}</td>
                      <td>{formatCurrency(claim.claim_amount)}</td>
                      <td>
                        <span className={statusMeta.className}>{statusMeta.label}</span>
                      </td>
                      <td>{formatDate(claim.submitted_on)}</td>
                      <td>
                        <span className={`status ${claim.sla?.sla_status === 'AT_RISK' ? 'needs-info' : claim.sla?.sla_escalated ? 'rejected' : 'approved'}`}>
                          {claim.sla?.sla_escalated ? 'Escalated' : claim.sla?.sla_status === 'AT_RISK' ? 'At Risk' : 'On Track'}
                        </span>
                      </td>
                      <td>
                        <button type="button" className="view-btn" onClick={() => setSelectedClaimId(claim.claim_id)}>
                          {['APPROVED', 'REJECTED'].includes(String(claim.status || '').toUpperCase()) ? 'View' : 'Review'}
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <div className="footer-pager"><span>Showing {visibleClaims.length} of {claims.length} claims · Approved and rejected claims remain available as history</span></div>
        </div>

        {selectedClaim && (
          <div className="modal-backdrop claim-details-backdrop" onClick={(event) => { if (event.target === event.currentTarget) setSelectedClaimId(''); }}>
            <aside className="details-panel claim-details-modal">
            <>
              <div className="panel-header">
                <h3>Claim Details</h3>
                <button type="button" className="close-btn" onClick={() => setSelectedClaimId('')} aria-label="Close claim details">×</button>
              </div>

              <div className="claim-summary-row">
                <div className="claim-symbol">📄</div>
                <div>
                  <div className="claim-meta">{selectedClaim.claim_id}</div>
                  <span className={getStatusMeta(selectedClaim.status).className}>{getStatusMeta(selectedClaim.status).label}</span>
                </div>
                <div className="submitted-date">Submitted on {formatDate(selectedClaim.submitted_on)}</div>
              </div>

              <div className="detail-tabs">
                {panelTabs.map((tab) => (
                  <button
                    type="button"
                    key={tab}
                    className={detailTab === tab ? 'detail-tab active' : 'detail-tab'}
                    onClick={() => setDetailTab(tab)}
                  >
                    {tab}
                  </button>
                ))}
              </div>

              <div className="detail-content">
                {detailTab === 'Overview' && (
                  <>
                    <section className="detail-card">
                      <div className="card-heading-row">
                        <span>👤</span>
                        <strong>Claimant Information</strong>
                      </div>
                      <div className="info-grid">
                        <div><label>Name</label><p>{selectedClaim.claimant_name}</p></div>
                        <div><label>Email</label><p>{selectedClaim.claimant_email || 'ravi.kumar@example.com'}</p></div>
                        <div><label>Phone</label><p>{selectedClaim.phone || '+91 98765 43210'}</p></div>
                        <div><label>Employee ID</label><p>{selectedClaim.employee_id || 'EMP1023'}</p></div>
                      </div>
                    </section>

                    <section className="detail-card">
                      <div className="card-heading-row">
                        <span>🧾</span>
                        <strong>Claim Information</strong>
                      </div>
                      <div className="two-col">
                        <div><label>Claim Type</label><p>{selectedClaim.claim_type}</p></div>
                        <div><label>Hospital Name</label><p>{selectedClaim.hospital_name}</p></div>
                        <div><label>Address</label><p>{selectedClaim.address || 'Banjara Hills, Hyderabad, Telangana'}</p></div>
                        <div><label>Treatment Date</label><p>{selectedClaim.treatment_date || '01 Sep 2026'}</p></div>
                        <div><label>Claim Amount</label><p>{formatCurrency(selectedClaim.claim_amount)}</p></div>
                        <div><label>Status</label><p><span className={getStatusMeta(selectedClaim.status).className}>{getStatusMeta(selectedClaim.status).label}</span></p></div>
                      </div>
                    </section>

                    <section className="detail-card">
                      <div className="card-heading-row">
                        <span>🩺</span>
                        <strong>Treatment Details</strong>
                      </div>
                      <div className="two-col small">
                        <div><label>Reason for Claim</label><p>{selectedClaim.reason || 'Appendicitis'}</p></div>
                        <div><label>Description</label><p>{selectedClaim.description || 'Admitted for emergency appendectomy. Surgery performed successfully.'}</p></div>
                      </div>
                    </section>
                  </>
                )}

                {detailTab === 'Documents' && (
                  <div className="document-list">
                    {selectedDocuments.map((document) => (
                      <div key={document.name} className="document-item">
                        <div className="document-icon">PDF</div>
                        <div>
                          <strong>{document.name}</strong>
                          <small>Uploaded {formatDate(document.uploaded_on)} · {document.size || 'Verified'}</small>
                        </div>
                        <button
                          type="button"
                          className="view-btn"
                          onClick={() => openDocument(document)}
                          disabled={documentLoading}
                        >
                          {documentLoading ? 'Opening…' : 'View document'}
                        </button>
                      </div>
                    ))}
                    {!selectedDocuments.length && <div className="empty-document">No uploaded documents recorded for this claim.</div>}
                  </div>
                )}

                {detailTab === 'AI Analysis' && (
                  <div className="ai-analysis-panel">
                    <div className="ai-analysis-header">
                      <div>
                        <span className="ai-eyebrow">CLAIMFLOW AI</span>
                        <h4>Document Intelligence</h4>
                        <p>Lightweight local AI assists document classification and information extraction. Existing business rules remain the source of truth for exact workflow validation.</p>
                      </div>
                      <button
                        type="button"
                        className="ai-analyze-btn"
                        onClick={analyzeSelectedClaim}
                        disabled={aiLoading || !selectedDocuments.length}
                      >
                        {aiLoading ? 'Analyzing…' : '🤖 Analyze Claim'}
                      </button>
                    </div>

                    {aiError && <div className="ai-error">{aiError}</div>}

                    {!aiAnalysis && !aiLoading && !aiError && (
                      <div className="ai-empty-state">
                        <div className="ai-empty-icon">AI</div>
                        <strong>Run AI analysis for this claim</strong>
                        <p>The analysis reads the uploaded digital PDFs, classifies each document, extracts key information, and compares it with the claim and other documents.</p>
                      </div>
                    )}

                    {aiLoading && (
                      <div className="ai-loading-state">
                        <div className="ai-spinner" />
                        <strong>Analyzing claim documents…</strong>
                        <span>The analysis runs locally using lightweight NLP rules and does not download pretrained models.</span>
                      </div>
                    )}

                    {aiAnalysis && !aiLoading && (
                      <>
                        <section className="ai-summary-card">
                          <div className="ai-summary-wide">
                            <span className="ai-card-label">AI REVIEW SUMMARY</span>
                            <strong>{aiAnalysis.ai_summary || 'AI analysis completed.'}</strong>
                          </div>
                          <div>
                            <span className="ai-card-label">CLAIM</span>
                            <strong>{aiAnalysis.claim_id}</strong>
                          </div>
                          <div>
                            <span className="ai-card-label">DOCUMENTS</span>
                            <strong>{aiAnalysis.documents?.length || 0}</strong>
                          </div>
                          <div>
                            <span className="ai-card-label">REVIEW</span>
                            <strong className={aiAnalysis.human_review_required ? 'ai-review-flag' : 'ai-review-ok'}>
                              {aiAnalysis.human_review_required ? 'Review findings' : 'No issues flagged'}
                            </strong>
                          </div>
                        </section>

                        <section className="ai-detail-card">
                          <div className="ai-section-heading">
                            <span>📄</span>
                            <div>
                              <strong>Document Classification & Extraction</strong>
                              <small>Local NLP is used for classification and extraction; deterministic validation preserves application availability.</small>
                            </div>
                          </div>
                          <div className="ai-document-list">
                            {(aiAnalysis.documents || []).map((document) => {
                              const classification = document.classification || {};
                              const extracted = document.extracted_data || {};
                              return (
                                <div key={document.document_id || document.filename} className="ai-document-card">
                                  <div className="ai-document-topline">
                                    <div>
                                      <strong>{document.filename || 'Document'}</strong>
                                      <span>{document.declared_type || 'Type not declared'}</span>
                                    </div>
                                    <div className="ai-type-result">
                                      <strong>{classification.document_type || 'Unknown'}</strong>
                                      <small>{classification.confidence != null ? `${classification.confidence}%` : '—'}</small>
                                    </div>
                                  </div>
                                  <div className="ai-method-line">
                                    Classification: {classification.method || 'Unknown'} · Extraction: {document.extraction_method || 'Unknown'}
                                  </div>
                                  {document.type_check && (
                                    <div className={document.type_check === 'MATCH' ? 'ai-check ai-pass' : 'ai-check ai-warn'}>
                                      {document.type_check === 'MATCH' ? '✓' : '⚠'} Document type {document.type_check.toLowerCase()}
                                    </div>
                                  )}
                                  {document.error ? (
                                    <div className="ai-check ai-warn">⚠ {document.error}</div>
                                  ) : (
                                    <div className="ai-extracted-grid">
                                      <div><label>Patient</label><p>{extracted.patient_name || '—'}</p></div>
                                      <div><label>Hospital</label><p>{extracted.hospital_name || '—'}</p></div>
                                      <div><label>Admission</label><p>{formatDate(extracted.admission_date)}</p></div>
                                      <div><label>Discharge</label><p>{formatDate(extracted.discharge_date)}</p></div>
                                      <div><label>Treatment</label><p>{formatDate(extracted.treatment_date)}</p></div>
                                      <div><label>Bill / Document Ref.</label><p>{extracted.bill_number || '—'}</p></div>
                                      <div><label>Bill Amount</label><p>{extracted.bill_amount != null ? formatCurrency(extracted.bill_amount) : '—'}</p></div>
                                      <div><label>Insurance Claim</label><p>{extracted.insurance_claim_amount != null ? formatCurrency(extracted.insurance_claim_amount) : '—'}</p></div>
                                      <div><label>Diagnosis</label><p>{extracted.diagnosis || '—'}</p></div>
                                      <div><label>Procedure</label><p>{extracted.treatment_procedure || '—'}</p></div>
                                    </div>
                                  )}
                                  {classification.warning && <small className="ai-model-warning">{classification.warning}</small>}
                                </div>
                              );
                            })}
                          </div>
                        </section>

                        <section className="ai-detail-card">
                          <div className="ai-section-heading">
                            <span>✓</span>
                            <div>
                              <strong>Claim / Document Validation</strong>
                              <small>Exact fields are compared against the claim; AI extraction provides the document-side values.</small>
                            </div>
                          </div>
                          {aiAnalysis.claim_validation?.checks?.length ? (
                            <div className="ai-validation-list">
                              {aiAnalysis.claim_validation.checks.map((check) => (
                                <div key={check.field} className="ai-validation-row">
                                  <div>
                                    <strong>{check.label}</strong>
                                    <small>Claim: {check.claim_value ?? '—'} · Document: {check.document_value ?? '—'}</small>
                                  </div>
                                  <span className={`ai-status ${String(check.status || '').toLowerCase()}`}>
                                    {check.status}
                                  </span>
                                </div>
                              ))}
                            </div>
                          ) : (
                            <div className="ai-empty-inline">Claim-level validation could not be completed from the available extracted fields.</div>
                          )}
                        </section>

                        <section className="ai-detail-card">
                          <div className="ai-section-heading">
                            <span>🔎</span>
                            <div>
                              <strong>Cross-Document Consistency</strong>
                              <small>Looks for conflicting extracted values across the submitted documents.</small>
                            </div>
                          </div>
                          {(aiAnalysis.cross_document_consistency || []).length ? (
                            <div className="ai-validation-list">
                              {aiAnalysis.cross_document_consistency.map((check) => (
                                <div key={check.field} className="ai-validation-row">
                                  <div>
                                    <strong>{String(check.field).replaceAll('_', ' ')}</strong>
                                    <small>{(check.values || []).join(' · ')}</small>
                                  </div>
                                  <span className={`ai-status ${String(check.status || '').toLowerCase()}`}>{check.status}</span>
                                </div>
                              ))}
                            </div>
                          ) : (
                            <div className="ai-empty-inline">No cross-document values were available for comparison.</div>
                          )}
                        </section>

                        <section className="ai-detail-card ai-findings-card">
                          <div className="ai-section-heading">
                            <span>💡</span>
                            <div>
                              <strong>AI Findings</strong>
                              <small>These are review signals, not automatic approval or rejection decisions.</small>
                            </div>
                          </div>
                          {(aiAnalysis.findings || []).length ? (
                            <ul className="ai-findings-list">
                              {aiAnalysis.findings.map((finding) => <li key={finding}>{finding}</li>)}
                            </ul>
                          ) : (
                            <div className="ai-no-findings">No document inconsistencies were flagged by the current analysis.</div>
                          )}
                          {aiAnalysis.model_warnings?.length > 0 && (
                            <div className="ai-runtime-warnings">
                              {aiAnalysis.model_warnings.map((warning) => <span key={warning}>⚠ {warning}</span>)}
                            </div>
                          )}
                          <div className="ai-model-footer">
                            <span>Classification: {aiAnalysis.analysis_method?.classification || 'local NLP'}</span>
                            <span>Extraction: {aiAnalysis.analysis_method?.extraction || 'local NLP'}</span>
                            <span>Pretrained models: {aiAnalysis.analysis_method?.pretrained_models ? 'Yes' : 'No'}</span>
                            <span>OCR: {aiAnalysis.analysis_method?.ocr || 'not enabled'}</span>
                          </div>
                        </section>
                      </>
                    )}
                  </div>
                )}

                {detailTab === 'History' && (
                  <div className="history-list">
                    {(selectedClaim.history || []).map((entry, index) => (
                      <div key={`${entry.timestamp || 'history'}-${index}`} className="history-item">
                        <strong>{entry.action}</strong>
                        <small>{entry.officer}</small>
                        <p>{entry.note}</p>
                        <span>{formatDate(entry.timestamp)}</span>
                      </div>
                    ))}
                  </div>
                )}

                {detailTab === 'Remarks' && (
                  <div className="placeholder-list">
                    <div>Additional insurance documentation requested.</div>
                    <div>Policy coverage is under review.</div>
                  </div>
                )}
              </div>

              {canReviewClaim && (
                <div className="action-row">
                  <button type="button" className="request-btn" onClick={() => openActionDialog('request-info')}>Request Information</button>
                  <button type="button" className="reject-btn" onClick={() => openActionDialog('reject')}>Reject</button>
                  <button type="button" className="approve-btn" onClick={() => handleAction('approve')}>Approve</button>
                </div>
              )}
            </>
            </aside>
          </div>
        )}
      </section>
    </>
  );

  const renderDashboard = () => (
    <>
      <section className="metrics-grid">
        {metrics.map((metric) => (
          <div key={metric.label} className={`metric-card ${metric.tone}`}>
            <div className="metric-icon">{metric.icon}</div>
            <div className="metric-copy"><div className="metric-value">{metric.value}</div><div className="metric-label">{metric.label}</div><div className="metric-sub">{metric.meta}</div></div>
          </div>
        ))}
      </section>
      <section className="overview-grid">
        <div className="content-panel">
          <div className="section-header"><div><h3>Operations overview</h3><p>Current workload across the claims office.</p></div><button type="button" className="primary-btn" onClick={() => setActiveView('Claims')}>Open claims register</button></div>
          <div className="overview-status-list">
            {tableFilterOptions.slice(1).map((option) => <button type="button" key={option.key} className="overview-status" onClick={() => { setActiveFilter(option.key); setActiveView('Claims'); }}><span>{option.label}</span><strong>{claims.filter((claim) => normalizeStatusKey(claim.status) === option.key).length}</strong></button>)}
          </div>
        </div>
        <div className="content-panel">
          <div className="section-header"><div><h3>Priority alerts</h3><p>Items requiring officer attention.</p></div><button type="button" className="primary-btn" onClick={() => setActiveView('Notifications')}>View alerts</button></div>
          <div className="priority-list">
            {notifications.slice(0, 3).map((item) => <button type="button" className="priority-item" key={item.id} onClick={() => { if (item.claim_id) { setSelectedClaimId(item.claim_id); setActiveView('Claims'); } else { setActiveView('Notifications'); } }}><span className={`notification-dot ${item.type}`} /><div><strong>{item.message}</strong>{item.claim_id && <small>{item.claim_id}</small>}</div><span className="priority-arrow">View</span></button>)}
            {!notifications.length && <div className="empty-document">No priority alerts.</div>}
          </div>
        </div>
      </section>
    </>
  );

  const renderReports = () => (
    <section className="content-panel">
      <div className="section-header">
        <h3>Reports</h3>
        <button type="button" className="primary-btn" onClick={exportReport}>Export Report</button>
      </div>

      <div className="report-work-grid">
        <button type="button" className="report-work-card new" onClick={() => { setActiveFilter('submitted'); setActiveView('Claims'); }}><span>New assigned</span><strong>{summary.status_counts?.submitted ?? 0}</strong><small>Awaiting first review</small></button>
        <button type="button" className="report-work-card pending" onClick={() => { setActiveFilter('needs-info'); setActiveView('Claims'); }}><span>Pending</span><strong>{summary.status_counts?.needs_info ?? 0}</strong><small>More information needed</small></button>
        <button type="button" className="report-work-card review" onClick={() => { setActiveFilter('under-review'); setActiveView('Claims'); }}><span>Under review</span><strong>{summary.status_counts?.under_review ?? 0}</strong><small>Officer verification in progress</small></button>
        <button type="button" className="report-work-card rejected" onClick={() => { setActiveFilter('rejected'); setActiveView('Claims'); }}><span>Rejected</span><strong>{summary.status_counts?.rejected ?? 0}</strong><small>Completed decisions</small></button>
      </div>

      <div className="report-insights">
        <section className="report-chart">
          <div className="section-header"><div><h3>Claim status graph</h3><p>Live distribution of the claim register.</p></div></div>
          <div className="status-bars">
            {tableFilterOptions.slice(1).map((option) => {
              const count = claims.filter((claim) => normalizeStatusKey(claim.status) === option.key).length;
              const width = `${Math.max((count / Math.max(claims.length, 1)) * 100, count ? 8 : 0)}%`;
              return <div className="status-bar-row" key={option.key}><span>{option.label}</span><div className="status-bar-track"><div className={`status-bar-fill ${option.key}`} style={{ width }} /></div><strong>{count}</strong></div>;
            })}
          </div>
        </section>

        <section className="daily-activity">
          <div className="section-header"><div><h3>Daily activities</h3><p>Recent claim-office events.</p></div></div>
          <div className="activity-list">
            {notifications.slice(0, 6).map((item) => <div className="activity-item" key={item.id}><span className={`notification-dot ${item.type}`} /><div><strong>{item.message}</strong>{item.claim_id && <small>{item.claim_id}</small>}<time>{formatDate(item.timestamp)}</time></div></div>)}
            {!notifications.length && <div className="empty-document">No activities recorded.</div>}
          </div>
        </section>
      </div>
    </section>
  );

  const renderNotifications = () => (
    <section className="content-panel">
      <div className="section-header">
        <div><h3>Notifications</h3><p>Claim-office events that may require action.</p></div>
        <button type="button" className="primary-btn" onClick={() => { setNotifications([]); setNotice('All notifications marked as read.'); }}>Mark all read</button>
      </div>

      <div className="notifications-list">
        {notifications.map((item) => (
          <article key={item.id} className={`notification-item ${item.type}`}>
            <div className={`notification-dot ${item.type}`} />
            <div className="notification-body">
              <span className="notification-label">{getNotificationLabel(item)}</span>
              <strong>{item.message}</strong>
              {item.claim_id && <small>Claim ID: {item.claim_id}</small>}
              <time>{formatDate(item.timestamp)}</time>
            </div>
            {item.claim_id && <button type="button" className="view-btn" onClick={() => { setSelectedClaimId(item.claim_id); setActiveView('Claims'); }}>View claim</button>}
          </article>
        ))}
        {!notifications.length && <div className="empty-document">No unread claim-office notifications.</div>}
      </div>
    </section>
  );

  const renderProfile = () => (
    <section className="content-panel profile-panel">
      <div className="profile-header">
        <div className="profile-avatar">{(profile?.name || 'PS').split(' ').map((part) => part[0]).slice(0, 2).join('')}</div>
        <div>
          <h3>{profile?.name || 'Loading profile'}</h3>
          <p>{profile?.role || 'Claims Officer'}</p>
        </div>
      </div>

      <div className="profile-grid">
        <div className="profile-card">
          <label>Department</label>
          <strong>{profile?.department || '—'}</strong>
        </div>
        <div className="profile-card">
          <label>Location</label>
          <strong>{profile?.location || '—'}</strong>
        </div>
        <div className="profile-card">
          <label>Performance</label>
          <strong>{profile?.sla_performance || '—'} SLA</strong>
        </div>
        <div className="profile-card">
          <label>Employee ID</label>
          <strong>{profile?.employee_id || '—'}</strong>
        </div>
        <div className="profile-card">
          <label>Email</label>
          <strong>{profile?.email || '—'}</strong>
        </div>
        <div className="profile-card">
          <label>Phone</label>
          <strong>{profile?.phone || '—'}</strong>
        </div>
        <div className="profile-card">
          <label>Employment status</label>
          <strong className="api-status">● {profile?.status || 'active'}</strong>
        </div>
      </div>
    </section>
  );

  const renderView = () => {
    if (activeView === 'Dashboard') return renderDashboard();
    if (activeView === 'Claims') return renderClaims();
    if (activeView === 'Reports') return renderReports();
    if (activeView === 'Notifications') return renderNotifications();
    if (activeView === 'Profile') return renderProfile();
    return renderDashboard();
  };

  if (loading && !claims.length) {
    return <div className="loading-shell">Loading dashboard...</div>;
  }

  return (
    <div className="officer-app">
      <div className="dashboard-shell">
      <aside className="sidebar">
        <div className="brand-row">
          <div className="brand-mark">C</div>
          <div>
            <h1>ClaimFlow</h1>
            <span>Enterprise Claim Office</span>
          </div>
        </div>

        <nav className="sidebar-nav">
          {['Dashboard', 'Claims', 'Reports', 'Notifications', 'Profile'].map((item) => (
            <button
              key={item}
              type="button"
              className={activeView === item ? 'nav-item active' : 'nav-item'}
              onClick={() => { setActiveView(item); setSelectedClaimId(''); setActionDialog(null); }}
            >
              {item}
              {item === 'Notifications' && <span className="badge red">{notifications.length}</span>}
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <button type="button" className="logout-btn" onClick={() => { localStorage.removeItem('access_token'); localStorage.removeItem('user'); navigate('/'); }}>Logout</button>
        </div>
      </aside>

      <main className="content">
        <header className="topbar">
          <div>
            <h2>Claims Office Dashboard</h2>
            <p>Operational oversight, claim monitoring, and approval workflows.</p>
          </div>

          <div className="header-actions">
            <div className="search-box">
              <span>⌕</span>
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search claims, claimant, hospital..."
              />
            </div>

            <button type="button" className="notification-icon" aria-label="Notifications" onClick={() => setActiveView('Notifications')}>🔔</button>

            <button type="button" className="user-pill" onClick={() => setActiveView('Profile')}>
              <div className="user-avatar">{(profile?.name || currentUser?.full_name || 'CO').split(' ').map((part) => part[0]).slice(0, 2).join('')}</div>
              <div>
                <strong>{profile?.name || 'Claims Officer'}</strong>
                <small>{profile?.role || 'Claims Officer'}</small>
              </div>
            </button>
          </div>
        </header>

        {error && <div className="error-banner">{error}</div>}
        {notice && <div className="notice-banner" role="status">{notice}</div>}

        {renderView()}
        {documentPreview && (
          <div
            className="modal-backdrop document-preview-backdrop"
            role="dialog"
            aria-modal="true"
            aria-label={`Document preview: ${documentPreview.name}`}
            onClick={(event) => { if (event.target === event.currentTarget) closeDocumentPreview(); }}
          >
            <section className="document-preview-modal">
              <div className="panel-header">
                <div>
                  <span className="preview-eyebrow">CLAIM DOCUMENT</span>
                  <h3>{documentPreview.name}</h3>
                </div>
                <button type="button" className="close-btn" onClick={closeDocumentPreview} aria-label="Close document preview">×</button>
              </div>
              <div className="document-preview-toolbar">
                <span>{documentPreview.mimeType}</span>
                <a href={documentPreview.url} download={documentPreview.name} className="download-btn">Download</a>
              </div>
              <div className="document-preview-frame">
                {documentPreview.mimeType.startsWith('image/') ? (
                  <img src={documentPreview.url} alt={documentPreview.name} />
                ) : documentPreview.mimeType === 'application/pdf' || documentPreview.name.toLowerCase().endsWith('.pdf') ? (
                  <iframe title={documentPreview.name} src={documentPreview.url} />
                ) : (
                  <div className="unsupported-preview">
                    <div className="document-icon large">DOC</div>
                    <h4>Preview is not available for this file type</h4>
                    <p>Download the original document to view it in its native application.</p>
                    <a href={documentPreview.url} download={documentPreview.name} className="primary-btn">Download document</a>
                  </div>
                )}
              </div>
            </section>
          </div>
        )}

        {actionDialog && (
          <div className="modal-backdrop" role="presentation">
            <section className="action-dialog" role="dialog" aria-modal="true" aria-labelledby="action-dialog-title">
              <div className="panel-header">
                <h3 id="action-dialog-title">{actionDialog === 'reject' ? 'Reject claim' : 'Request information'}</h3>
                <button type="button" className="close-btn" onClick={() => setActionDialog(null)} aria-label="Close dialog">×</button>
              </div>
              <p>{actionDialog === 'reject' ? 'Record the reason this claim cannot be approved.' : 'Tell the claimant exactly what information is missing.'}</p>
              <textarea value={actionReason} onChange={(event) => setActionReason(event.target.value)} placeholder={actionDialog === 'reject' ? 'Enter rejection reason...' : 'Enter required documents or clarification...'} rows="5" autoFocus />
              <div className="dialog-actions">
                <button type="button" className="filter-btn" onClick={() => setActionDialog(null)}>Cancel</button>
                <button type="button" className={actionDialog === 'reject' ? 'reject-btn' : 'request-btn'} disabled={!actionReason.trim()} onClick={submitReasonedAction}>{actionDialog === 'reject' ? 'Reject claim' : 'Send request'}</button>
              </div>
            </section>
          </div>
        )}
      </main>
      </div>
    </div>
  );
}
