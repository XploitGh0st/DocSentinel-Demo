# DocSentinel — Architecture Deep Dive

A detailed explanation of the five-layer real-time pipeline that powers DocSentinel's document integrity analysis.

---

### Layer 1: Document Ingestion

The ingestion layer is the single entry point for all documents entering the system. When an underwriter uploads a document, the Ingestion API immediately computes a SHA-256 hash of the raw file bytes, ensuring a tamper-evident fingerprint exists from the moment of arrival. The document is then persisted to disk and a message is published to the Kafka streaming backbone.

- **FastAPI** — High-performance async API server handling multipart uploads
- **SHA-256 hashing** — Cryptographic fingerprint computed before any processing
- **Apache Kafka** — Durable message queue decoupling ingestion from processing

### Layer 2: Pre-processing & Feature Extraction

The pre-processing worker consumes raw document messages and extracts all analysable content. For PDFs, it uses PaddleOCR to extract text from scanned pages and PyMuPDF to rasterize pages into images for the vision pipeline. Named entities (PAN numbers, survey numbers, amounts, dates) are extracted using regex patterns optimised for Indian government documents.

- **PaddleOCR** — State-of-the-art OCR with angle classification for skewed scans
- **PyMuPDF** — PDF page rasterization and metadata extraction
- **spaCy + regex** — Named entity recognition for Indian document formats (PAN, CIN, Aadhaar)

### Layer 3: Parallel AI Detection

Four independent detection modules consume the processed document in parallel, each analysing a different fraud vector. The image forgery detector uses Error Level Analysis and an EfficientNet-B4 CNN to find pixel-level tampering. The NLP module runs BERT perplexity scoring alongside financial rule validation. The cross-document validator builds a knowledge graph across all application documents and queries government APIs (CERSAI, MCA21, DigiLocker). The metadata scanner checks PDF software signatures and timestamps against known legitimate patterns.

- **ELA + EfficientNet-B4 CNN** — Pixel-level forgery detection with heatmap visualisation
- **BERT multilingual** — Text anomaly detection via perplexity scoring
- **NetworkX** — Cross-document entity graph construction and conflict detection
- **Government API integration** — CERSAI, DigiLocker, MCA21, RERA portal cross-checks

### Layer 4: Risk Scoring & Explainability

The risk scoring engine aggregates results from all four detection modules using a weighted ensemble formula. Each module's output is normalised to 0.0–1.0 and combined with configurable weights. SHAP explanations are generated for every scored document, providing the underwriter with a transparent breakdown of exactly which factors contributed to the risk score and by how much.

- **Weighted ensemble scoring** — Configurable module weights summing to 1.0
- **SHAP explainability** — Per-module contribution analysis with human-readable explanations
- **Redis** — In-memory aggregation of parallel detection results with TTL-based timeouts

### Layer 5: Audit Ledger & Real-Time Dashboard

Every scored document is committed to a hash-chained blockchain ledger in PostgreSQL, creating a tamper-evident audit trail where modifying any historical record breaks all subsequent hashes. Simultaneously, results are pushed via WebSocket to the underwriter dashboard, where risk scores, ELA heatmaps, SHAP waterfall charts, and cross-document conflict panels are displayed in real time.

- **Hash-chained PostgreSQL** — Blockchain-style tamper-evident audit trail
- **Socket.IO WebSocket** — Sub-second push of results to the browser dashboard
- **React + Recharts** — Interactive dashboard with risk gauges and SHAP visualisations

---

## Why This Architecture Wins

- **Real-time processing** — Apache Kafka enables parallel fan-out to four detection modules simultaneously, delivering results in under 15 seconds instead of hours of manual review.
- **Explainable AI** — SHAP explanations ensure every risk score is transparent and auditable, meeting RBI regulatory requirements for explainable automated decision-making.
- **Tamper-evident audit trail** — The hash-chained blockchain ledger guarantees that no scored result can be silently modified after the fact, providing courtroom-grade evidence integrity.
