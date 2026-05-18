# DocSentinel

**Real-time multi-modal document forgery detection for bank underwriting**

![Python 3.11](https://img.shields.io/badge/Python-3.11-blue?logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green?logo=fastapi&logoColor=white) ![Apache Kafka](https://img.shields.io/badge/Apache_Kafka-3.7-black?logo=apachekafka&logoColor=white) ![PyTorch](https://img.shields.io/badge/PyTorch-2.2-red?logo=pytorch&logoColor=white) ![Blockchain](https://img.shields.io/badge/Blockchain-Hash_Chain-orange) ![License: MIT](https://img.shields.io/badge/License-MIT-gray)

---

DocSentinel intercepts every document submitted during bank loan underwriting, runs four parallel AI detection modules (image forgery, NLP anomaly, cross-document validation, metadata scan), commits a tamper-evident hash to a blockchain ledger, and delivers an explainable risk score to the underwriter dashboard — all in under 15 seconds.

---

## The Problem

Document fraud costs Indian banks over **₹13,000 crore annually** ([RBI Financial Stability Report](https://www.rbi.org.in/Scripts/PublicationReportDetails.aspx?UrlPage=&ID=1215)). During loan underwriting, forged land records, inflated financial statements, and fabricated NOC certificates are submitted with **no automated detection** in place. The current process relies entirely on manual review — hours of work per application with high error rates and reviewer fatigue. A single undetected forged property deed can expose a bank to **crores in unrecoverable NPA**, and the fraud is often discovered only after default.

## The Solution

DocSentinel intercepts every submitted document at upload and runs **four AI detection modules in parallel**:

| Module | What It Catches |
|---|---|
| **Image Forgery (ELA + CNN)** | Pixel-level tampering, cloned seals, pasted text, modified survey numbers |
| **NLP Anomaly (BERT)** | Inflated profit figures, inconsistent financial narratives, impossible ratios |
| **Cross-Doc Validation** | Conflicts between documents, CERSAI duplicate property pledge checks |
| **Metadata Scanner** | Forged software signatures, timestamp anomalies, GPS inconsistencies |

**Results delivered to the underwriter dashboard in < 15 seconds.**

---

## Architecture

![DocSentinel Architecture](docs/architecture.png)

*Five-layer real-time pipeline: ingestion → preprocessing → parallel AI detection → blockchain ledger + risk scoring → underwriter dashboard*

---

## Try It Now (ELA Forgery Detection)

```bash
git clone https://github.com/your-repo/docsentinel
cd docsentinel
pip install Pillow opencv-python-headless numpy
python scripts/generate_forged_sample.py
python ela_demo.py data/fixtures/forged/land_record_tampered.jpg
```

**Expected output:**
```
[DocSentinel] Analysing: land_record_tampered.jpg
[DocSentinel] Running Error Level Analysis...
[DocSentinel] ELA suspicion score: 0.612
[DocSentinel] Verdict: !!  TAMPERED -- pixel-level anomalies detected
[DocSentinel] Heatmap saved to: land_record_tampered_heatmap.png
```

![Original vs Heatmap](docs/ela_comparison.png)

---

## How It Works

1. **Document uploaded** → SHA-256 hash computed → published to Kafka stream
2. **Pre-processor** runs OCR (PaddleOCR), extracts entities and metadata
3. **Four AI modules** analyse in parallel (< 8 seconds each)
4. **Risk score** aggregated (0–100) with SHAP explanation per module
5. **Result pushed** via WebSocket to underwriter dashboard with decision recommendation

---

## Detection Capabilities

| Document Type | Forgery Type | Detection Method | Confidence |
|---|---|---|---|
| Land record | Pixel-edited survey number | ELA + EfficientNet-B4 CNN | High |
| Financial statement | Inflated net profit | BERT perplexity + rule engine | High |
| Property deed | Duplicate pledge (already mortgaged) | CERSAI API cross-check | Critical |
| NOC certificate | Cloned official seal | Copy-move CNN detection | High |
| Legal document | Metadata spoofing (ilovepdf.com) | Software signature DB | Medium |
| Sale deed | Owner name mismatch across docs | Cross-doc knowledge graph | High |

---

## Government API Integrations

| API | What We Check | Why It Matters |
|---|---|---|
| **CERSAI** (cersai.org.in) | Property encumbrance registry | Catches duplicate pledge fraud — property already mortgaged elsewhere |
| **DigiLocker** (digilocker.gov.in) | Aadhaar-linked document authenticity | Validates government-issued documents against original source |
| **MCA21** (mca.gov.in) | Company ROC filings & financials | Catches inflated corporate revenue claims against filed returns |
| **RERA portals** | Registered property details | Validates land records against state property registration registry |

---

## Tech Stack

| Component | Technology |
|---|---|
| **Streaming** | Apache Kafka 3.7 (event-driven fan-out) |
| **AI / Computer Vision** | PyTorch 2.2 + EfficientNet-B4 (timm) + ELA |
| **NLP** | HuggingFace Transformers (BERT multilingual) |
| **OCR** | PaddleOCR 2.7 (angle-aware, Hindi + English) |
| **Blockchain** | Hash-chained PostgreSQL (Hyperledger Fabric optional) |
| **Explainability** | SHAP 0.45 (waterfall charts + feature attribution) |
| **Backend** | FastAPI 0.111 + Python 3.11 |
| **Frontend** | React 18 + Vite + Recharts + Zustand + Socket.IO |

---

## Risk Scoring

```
risk_score = (0.35 × image_forgery) + (0.30 × cross_doc) +
             (0.25 × nlp_anomaly)  + (0.10 × metadata_scan)

Thresholds:
  0–29   → LOW      → ✓ Approve for processing
  30–49  → MEDIUM   → ⚠ Request additional verification
  50–69  → HIGH     → 🚨 Escalate to fraud team
  70–100 → CRITICAL → 🚨 Escalate + auto-generate incident report
```

---

## SHAP Explainability

Every risk assessment includes a full SHAP breakdown — no black boxes:

```
DocSentinel Risk Report — doc_id: a3f2-91bc
─────────────────────────────────────────
Overall Risk Score: 78 / 100  [CRITICAL]
Decision: ESCALATE TO FRAUD TEAM

Contributing factors:
██████████████████░░  Image forgery    +34.1 pts
  → ELA detects pixel tampering in seal region (score: 0.97)

██████████████░░░░░░  Cross-doc        +22.8 pts
  → CERSAI: property SY/123/456 already pledged with SBI Housing Finance

████████░░░░░░░░░░░░  NLP anomaly      +14.2 pts
  → Net profit ₹48L exceeds gross revenue ₹31L (impossible)

████░░░░░░░░░░░░░░░░  Metadata         +6.9 pts
  → PDF created with ilovepdf.com — inconsistent with govt land record
```

---

## Repository Structure

```
docsentinel/
├── AGENTS.md                                    ← Full technical specification
├── README.md
├── ela_demo.py                                  (✓ implemented)
├── docker-compose.yml                           (✓ implemented)
├── .env.example                                 (✓ implemented)
├── .gitignore
│
├── services/
│   ├── ingestion/                               (spec complete)
│   │   ├── main.py
│   │   ├── routers/
│   │   │   └── upload.py
│   │   ├── models/
│   │   │   └── document.py
│   │   └── utils/
│   │       ├── hashing.py
│   │       └── kafka_producer.py
│   │
│   ├── preprocessor/                            (spec complete)
│   │   ├── main.py
│   │   ├── ocr/
│   │   │   ├── paddle_ocr.py
│   │   │   └── pdf_extractor.py
│   │   ├── metadata/
│   │   │   ├── exif_extractor.py
│   │   │   └── pdf_metadata.py
│   │   └── entities/
│   │       └── ner_extractor.py
│   │
│   ├── detectors/
│   │   ├── image_forgery/                       (spec complete)
│   │   │   ├── main.py
│   │   │   ├── ela.py                           (✓ implemented)
│   │   │   ├── cnn_classifier.py
│   │   │   └── heatmap_generator.py
│   │   │
│   │   ├── nlp_anomaly/                         (spec complete)
│   │   │   ├── main.py
│   │   │   ├── bert_scorer.py
│   │   │   └── financial_rules.py               (✓ implemented)
│   │   │
│   │   ├── cross_doc/                           (spec complete)
│   │   │   ├── main.py
│   │   │   ├── graph_builder.py
│   │   │   ├── conflict_detector.py
│   │   │   └── gov_api/
│   │   │       ├── cersai.py
│   │   │       ├── mca21.py
│   │   │       ├── digilocker.py
│   │   │       └── mock_responses.py            (✓ implemented)
│   │   │
│   │   └── metadata_scan/                       (spec complete)
│   │       ├── main.py
│   │       └── signature_db.py                  (✓ implemented)
│   │
│   ├── risk_scorer/                             (spec complete)
│   │   ├── main.py
│   │   ├── ensemble.py                          (✓ implemented)
│   │   └── explainer.py                         (✓ implemented)
│   │
│   ├── blockchain/                              (spec complete)
│   │   ├── main.py
│   │   └── ledger.py                            (✓ implemented)
│   │
│   └── websocket_server/                        (spec complete)
│       └── main.py
│
├── shared/
│   ├── __init__.py
│   └── schemas.py                               (✓ implemented)
│
├── db/
│   ├── migrations/
│   └── init.sql                                 (✓ implemented)
│
├── data/
│   ├── uploads/
│   ├── heatmaps/
│   ├── models/
│   └── fixtures/
│       ├── clean/
│       └── forged/
│
├── scripts/
│   ├── generate_forged_sample.py                (✓ implemented)
│   ├── download_models.py
│   └── seed_demo_data.py
│
├── docs/
│   ├── architecture.md
│   └── architecture.png
│
└── .github/
    └── workflows/
        └── ci.yml                               (✓ implemented)
```

---

## Hackathon Context

| | |
|---|---|
| **Built for** | SuRaksha Cyber Hackathon 2.0 — Canara Bank |
| **Problem statement** | Real-Time Anomaly Detection |
| **Track** | Document Security & Underwriting Fraud Prevention |
| **Full technical specification** | [AGENTS.md](AGENTS.md) |

---

## License

MIT License — see [LICENSE](LICENSE) for details.

---

<p align="center">Built with ♥ for safer lending in India</p>
