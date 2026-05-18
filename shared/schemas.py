"""
DocSentinel — Shared Data Schemas

All Pydantic models used across the DocSentinel pipeline. Every service
imports from this module to ensure type consistency across Kafka messages,
database records, and API responses.

Models follow the pipeline flow:
  IngestedDocument → ProcessedDocument → Detection Results → ScoredDocument → LedgerEntry
"""

from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime
import uuid

# ─── Type Aliases ──────────────────────────────────────────────────────────────

DocType = Literal["land_record", "financial_statement", "legal_document"]
RiskLevel = Literal["low", "medium", "high", "critical"]
Decision = Literal["approve", "verify", "escalate"]


# ─── Pipeline Stage 1: Ingestion ──────────────────────────────────────────────

class IngestedDocument(BaseModel):
    """Represents a document immediately after upload, before any processing."""

    doc_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    file_name: str
    doc_type: DocType
    sha256_hash: str
    file_path: str                     # absolute path in container
    file_size_bytes: int
    mime_type: str
    applicant_id: str
    loan_application_id: str
    ingested_at: datetime = Field(default_factory=datetime.utcnow)

    def to_kafka_message(self) -> bytes:
        """Serialize to JSON bytes for Kafka producer."""
        return self.model_dump_json().encode("utf-8")


# ─── Pipeline Stage 2: Pre-processing ─────────────────────────────────────────

class ProcessedDocument(BaseModel):
    """Document after OCR, entity extraction, and metadata extraction."""

    doc_id: str
    applicant_id: str
    loan_application_id: str
    doc_type: DocType
    sha256_hash: str
    file_path: str
    extracted_text: str
    pages: int
    entities: dict                     # {owner_names: [], dates: [], amounts: [], ...}
    pdf_metadata: dict                 # {creator, producer, creation_date, mod_date, ...}
    exif_data: dict                    # empty dict if not image
    has_images: bool
    image_paths: list[str]             # paths of extracted page images
    processed_at: datetime = Field(default_factory=datetime.utcnow)

    def to_kafka_message(self) -> bytes:
        """Serialize to JSON bytes for Kafka producer."""
        return self.model_dump_json().encode("utf-8")


# ─── Pipeline Stage 3a: Image Forgery Detection ───────────────────────────────

class ImageForgeryResult(BaseModel):
    """Result from the ELA + CNN image forgery detection module."""

    doc_id: str
    ela_score: float                   # 0.0 – 1.0
    cnn_confidence: float              # 0.0 – 1.0 (probability of forgery)
    is_tampered: bool
    tampered_regions: list[dict]       # [{x, y, w, h, severity}]
    heatmap_path: Optional[str]        # path to generated heatmap PNG
    processing_time_ms: int

    def to_kafka_message(self) -> bytes:
        """Serialize to JSON bytes for Kafka producer."""
        return self.model_dump_json().encode("utf-8")


# ─── Pipeline Stage 3b: NLP Anomaly Detection ─────────────────────────────────

class NLPAnomalyResult(BaseModel):
    """Result from the BERT perplexity scorer and financial rule validator."""

    doc_id: str
    perplexity_score: float
    anomaly_score: float               # 0.0 – 1.0 normalized
    rule_violations: list[dict]        # [{rule, severity, detail}]
    flagged_passages: list[dict]       # [{text, page, anomaly_score}]
    processing_time_ms: int

    def to_kafka_message(self) -> bytes:
        """Serialize to JSON bytes for Kafka producer."""
        return self.model_dump_json().encode("utf-8")


# ─── Pipeline Stage 3c: Cross-Document Validation ─────────────────────────────

class CrossDocResult(BaseModel):
    """Result from cross-document graph analysis and government API checks."""

    doc_id: str
    conflicts: list[dict]              # [{field, doc1_value, doc2_value, severity}]
    gov_api_flags: list[dict]          # [{source, flag_type, detail}]
    entity_graph_anomalies: list[dict]
    conflict_score: float              # 0.0 – 1.0
    processing_time_ms: int

    def to_kafka_message(self) -> bytes:
        """Serialize to JSON bytes for Kafka producer."""
        return self.model_dump_json().encode("utf-8")


# ─── Pipeline Stage 3d: Metadata Scan ─────────────────────────────────────────

class MetadataScanResult(BaseModel):
    """Result from PDF metadata, EXIF, and software signature analysis."""

    doc_id: str
    software_anomaly: bool
    software_detected: str
    expected_software_pattern: str
    timestamp_anomaly: bool
    creation_date: Optional[str]
    modification_date: Optional[str]
    gps_anomaly: bool
    gps_coords: Optional[dict]
    metadata_score: float              # 0.0 – 1.0 (higher = more anomalous)
    processing_time_ms: int

    def to_kafka_message(self) -> bytes:
        """Serialize to JSON bytes for Kafka producer."""
        return self.model_dump_json().encode("utf-8")


# ─── Pipeline Stage 4: SHAP Explainability ────────────────────────────────────

class SHAPExplanation(BaseModel):
    """Single SHAP feature contribution to the final risk score."""

    feature_name: str
    shap_value: float
    contribution_pct: float
    direction: Literal["increases_risk", "decreases_risk"]
    human_readable: str                # e.g. "Income field inconsistent with ITR (+18 pts)"

    def to_kafka_message(self) -> bytes:
        """Serialize to JSON bytes for Kafka producer."""
        return self.model_dump_json().encode("utf-8")


# ─── Pipeline Stage 5: Scored Document ────────────────────────────────────────

class ScoredDocument(BaseModel):
    """Final scored document with all detection results and SHAP explanations."""

    doc_id: str
    applicant_id: str
    loan_application_id: str
    doc_type: DocType
    risk_score: int                    # 0 – 100
    risk_level: RiskLevel
    decision: Decision
    image_forgery: ImageForgeryResult
    nlp_anomaly: NLPAnomalyResult
    cross_doc: CrossDocResult
    metadata_scan: MetadataScanResult
    shap_explanations: list[SHAPExplanation]
    heatmap_url: Optional[str]         # public URL for dashboard
    scored_at: datetime = Field(default_factory=datetime.utcnow)

    def to_kafka_message(self) -> bytes:
        """Serialize to JSON bytes for Kafka producer."""
        return self.model_dump_json().encode("utf-8")


# ─── Pipeline Stage 6: Blockchain Ledger ──────────────────────────────────────

class LedgerEntry(BaseModel):
    """Tamper-evident blockchain ledger entry for audit trail."""

    entry_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    doc_id: str
    applicant_id: str
    doc_hash: str
    risk_score: int
    risk_level: RiskLevel
    prev_entry_hash: str
    entry_hash: str                    # sha256(all fields except entry_hash)
    committed_at: datetime = Field(default_factory=datetime.utcnow)

    def to_kafka_message(self) -> bytes:
        """Serialize to JSON bytes for Kafka producer."""
        return self.model_dump_json().encode("utf-8")
