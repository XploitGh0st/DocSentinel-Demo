-- DocSentinel — Database Schema
-- Initializes the PostgreSQL database with all required tables and indexes.
-- Loaded automatically by Docker via docker-entrypoint-initdb.d mount.

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ═══════════════════════════════════════════════════════════════════════════════
-- Table: documents
-- Master registry of all uploaded documents. Tracks each document from
-- ingestion through processing to final scoring. The status field reflects
-- the document's current position in the pipeline.
-- ═══════════════════════════════════════════════════════════════════════════════

CREATE TABLE documents (
    doc_id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    file_name       TEXT NOT NULL,
    doc_type        TEXT NOT NULL CHECK (doc_type IN ('land_record', 'financial_statement', 'legal_document')),
    sha256_hash     TEXT NOT NULL UNIQUE,
    file_path       TEXT NOT NULL,
    file_size_bytes BIGINT,
    mime_type       TEXT,
    applicant_id    TEXT NOT NULL,
    loan_application_id TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'ingested'
                    CHECK (status IN ('ingested','preprocessing','detecting','scoring','complete','error')),
    error_message   TEXT,
    ingested_at     TIMESTAMPTZ DEFAULT NOW(),
    completed_at    TIMESTAMPTZ
);

-- ═══════════════════════════════════════════════════════════════════════════════
-- Table: scored_documents
-- Stores the final risk assessment for each document, including the full
-- ScoredDocument JSON with all detection module results and SHAP explanations.
-- ═══════════════════════════════════════════════════════════════════════════════

CREATE TABLE scored_documents (
    doc_id          UUID PRIMARY KEY REFERENCES documents(doc_id),
    risk_score      INTEGER NOT NULL CHECK (risk_score BETWEEN 0 AND 100),
    risk_level      TEXT NOT NULL,
    decision        TEXT NOT NULL,
    result_json     JSONB NOT NULL,   -- full ScoredDocument serialized
    heatmap_path    TEXT,
    scored_at       TIMESTAMPTZ DEFAULT NOW()
);

-- ═══════════════════════════════════════════════════════════════════════════════
-- Table: ledger_entries
-- Blockchain-style hash-chained audit trail. Each entry contains the hash
-- of the previous entry, forming an immutable chain. Any tampering with a
-- historical record breaks all subsequent hashes.
-- ═══════════════════════════════════════════════════════════════════════════════

CREATE TABLE ledger_entries (
    entry_id            UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    doc_id              UUID NOT NULL REFERENCES documents(doc_id),
    applicant_id        TEXT NOT NULL,
    loan_application_id TEXT NOT NULL,
    doc_hash            TEXT NOT NULL,
    risk_score          INTEGER,
    risk_level          TEXT,
    prev_entry_hash     TEXT NOT NULL,
    entry_hash          TEXT NOT NULL UNIQUE,
    committed_at        TIMESTAMPTZ DEFAULT NOW()
);

-- ═══════════════════════════════════════════════════════════════════════════════
-- Indexes for query performance
-- ═══════════════════════════════════════════════════════════════════════════════

CREATE INDEX idx_documents_applicant ON documents(applicant_id);
CREATE INDEX idx_documents_loan ON documents(loan_application_id);
CREATE INDEX idx_documents_hash ON documents(sha256_hash);
CREATE INDEX idx_documents_status ON documents(status);
CREATE INDEX idx_ledger_doc ON ledger_entries(doc_id);
CREATE INDEX idx_ledger_committed ON ledger_entries(committed_at);

-- ═══════════════════════════════════════════════════════════════════════════════
-- View: fraud_summary
-- Aggregated fraud overview per loan application. Used by the underwriter
-- dashboard to show a quick summary of all documents for a given applicant.
-- ═══════════════════════════════════════════════════════════════════════════════

CREATE VIEW fraud_summary AS
SELECT
    d.loan_application_id,
    d.applicant_id,
    COUNT(*) AS total_documents,
    MAX(sd.risk_score) AS max_risk_score,
    SUM(CASE WHEN sd.decision = 'escalate' THEN 1 ELSE 0 END) AS escalated_count,
    MIN(d.ingested_at) AS first_submission
FROM documents d
JOIN scored_documents sd ON d.doc_id = sd.doc_id
GROUP BY d.loan_application_id, d.applicant_id;
