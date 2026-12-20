-- ClaimFlow PostgreSQL schema
-- Run after creating the "claimflow" database in pgAdmin Query Tool.
-- The FastAPI application also creates these tables automatically on startup.

CREATE TABLE IF NOT EXISTS users (
    user_id VARCHAR(32) PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(320) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(32) NOT NULL,
    phone VARCHAR(30),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL,
    extra_data JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS ix_users_role ON users(role);

CREATE TABLE IF NOT EXISTS claims (
    claim_id VARCHAR(32) PRIMARY KEY,
    claimant_user_id VARCHAR(32) NOT NULL REFERENCES users(user_id),
    claim_type VARCHAR(50) NOT NULL,
    reason_for_claim TEXT NOT NULL,
    hospital_name VARCHAR(150) NOT NULL,
    hospital_address VARCHAR(300) NOT NULL,
    pincode VARCHAR(6) NOT NULL,
    treatment_date DATE NOT NULL,
    treatment_details TEXT NOT NULL,
    claimed_amount NUMERIC(12,2) NOT NULL,
    status VARCHAR(32) NOT NULL,
    assigned_officer_id VARCHAR(32) REFERENCES users(user_id),
    remarks TEXT,
    created_at TIMESTAMPTZ NOT NULL,
    submitted_at TIMESTAMPTZ,
    assigned_at TIMESTAMPTZ,
    reviewed_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ NOT NULL,
    sla_started_at TIMESTAMPTZ,
    sla_deadline_at TIMESTAMPTZ,
    sla_warning_at TIMESTAMPTZ,
    sla_status VARCHAR(32),
    sla_escalated BOOLEAN NOT NULL DEFAULT FALSE,
    sla_escalated_at TIMESTAMPTZ,
    manager_id VARCHAR(32) REFERENCES users(user_id),
    manager_deadline_at TIMESTAMPTZ,
    manager_reviewed_at TIMESTAMPTZ,
    payment_status VARCHAR(64),
    extra_data JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS ix_claims_claimant_user_id ON claims(claimant_user_id);
CREATE INDEX IF NOT EXISTS ix_claims_assigned_officer_id ON claims(assigned_officer_id);
CREATE INDEX IF NOT EXISTS ix_claims_manager_id ON claims(manager_id);
CREATE INDEX IF NOT EXISTS ix_claims_status ON claims(status);
CREATE INDEX IF NOT EXISTS ix_claims_submitted_at ON claims(submitted_at);
CREATE INDEX IF NOT EXISTS ix_claims_sla_deadline_at ON claims(sla_deadline_at);
CREATE INDEX IF NOT EXISTS ix_claims_sla_status ON claims(sla_status);
CREATE INDEX IF NOT EXISTS ix_claims_sla_escalated ON claims(sla_escalated);

CREATE TABLE IF NOT EXISTS documents (
    document_id VARCHAR(32) PRIMARY KEY,
    claim_id VARCHAR(32) NOT NULL REFERENCES claims(claim_id) ON DELETE CASCADE,
    uploaded_by_user_id VARCHAR(32) NOT NULL REFERENCES users(user_id),
    document_type VARCHAR(40) NOT NULL,
    original_file_name VARCHAR(255) NOT NULL,
    stored_file_name VARCHAR(255) NOT NULL,
    file_path TEXT NOT NULL,
    mime_type VARCHAR(100) NOT NULL,
    file_size INTEGER NOT NULL,
    uploaded_at TIMESTAMPTZ NOT NULL,
    extra_data JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS ix_documents_claim_id ON documents(claim_id);

CREATE TABLE IF NOT EXISTS claim_history (
    history_id VARCHAR(64) PRIMARY KEY,
    claim_id VARCHAR(32) NOT NULL REFERENCES claims(claim_id) ON DELETE CASCADE,
    updated_by_user_id VARCHAR(64) NOT NULL,
    status_from VARCHAR(32),
    status_to VARCHAR(32) NOT NULL,
    remarks TEXT,
    changed_at TIMESTAMPTZ NOT NULL,
    event_type VARCHAR(64),
    extra_data JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS ix_claim_history_claim_id ON claim_history(claim_id);
CREATE INDEX IF NOT EXISTS ix_claim_history_changed_at ON claim_history(changed_at);

CREATE TABLE IF NOT EXISTS notifications (
    notification_id VARCHAR(64) PRIMARY KEY,
    user_id VARCHAR(32) NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    claim_id VARCHAR(32) REFERENCES claims(claim_id) ON DELETE SET NULL,
    message TEXT NOT NULL,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    type VARCHAR(32) NOT NULL DEFAULT 'IN_APP',
    created_at TIMESTAMPTZ NOT NULL,
    extra_data JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE INDEX IF NOT EXISTS ix_notifications_user_id ON notifications(user_id);
CREATE INDEX IF NOT EXISTS ix_notifications_claim_id ON notifications(claim_id);
CREATE INDEX IF NOT EXISTS ix_notifications_created_at ON notifications(created_at);

CREATE TABLE IF NOT EXISTS feedback (
    feedback_id VARCHAR(64) PRIMARY KEY,
    user_id VARCHAR(32) NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    claim_id VARCHAR(32) NOT NULL REFERENCES claims(claim_id) ON DELETE CASCADE,
    rating INTEGER,
    comments TEXT,
    submitted_at TIMESTAMPTZ NOT NULL,
    extra_data JSONB NOT NULL DEFAULT '{}'::jsonb,
    CONSTRAINT ck_feedback_rating CHECK (rating IS NULL OR (rating BETWEEN 1 AND 5))
);

CREATE INDEX IF NOT EXISTS ix_feedback_user_id ON feedback(user_id);
CREATE INDEX IF NOT EXISTS ix_feedback_claim_id ON feedback(claim_id);
CREATE INDEX IF NOT EXISTS ix_feedback_submitted_at ON feedback(submitted_at);
