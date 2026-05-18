"""
DocSentinel — Ensemble Risk Scoring Engine

Computes a weighted ensemble risk score (0-100) from four detection modules.
Each module's output is normalized to 0.0-1.0 and combined using configurable
weights. Critical violations (e.g., CERSAI property pledge fraud) trigger
automatic score boosting to ensure they are never under-reported.

Thresholds:
  0-29  → LOW      → Approve
  30-49 → MEDIUM   → Verify
  50-69 → HIGH     → Escalate
  70-100→ CRITICAL → Escalate + incident report
"""

import os
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from shared.schemas import (
        ImageForgeryResult, NLPAnomalyResult,
        CrossDocResult, MetadataScanResult, RiskLevel, Decision,
    )

# Configurable weights loaded from environment (must sum to 1.0)
WEIGHTS = {
    "image": float(os.getenv("WEIGHT_IMAGE_FORGERY", "0.35")),
    "cross_doc": float(os.getenv("WEIGHT_CROSS_DOC", "0.30")),
    "nlp": float(os.getenv("WEIGHT_NLP_ANOMALY", "0.25")),
    "metadata": float(os.getenv("WEIGHT_METADATA", "0.10")),
}


def compute_risk_score(
    image: "ImageForgeryResult",
    nlp: "NLPAnomalyResult",
    crossdoc: "CrossDocResult",
    metadata: "MetadataScanResult",
) -> tuple[int, str, str]:
    """
    Compute the final risk score from all four detection module results.

    Each module score is normalized to 0.0-1.0, then combined via weighted
    sum. CERSAI flags (duplicate property pledges) trigger an automatic
    +25 point boost because they represent confirmed fraud signals.

    Args:
        image: Result from the ELA + CNN image forgery detector.
        nlp: Result from the BERT perplexity + financial rules module.
        crossdoc: Result from the cross-document graph validator.
        metadata: Result from the metadata/EXIF scanner.

    Returns:
        Tuple of (score, risk_level, decision):
          - score: Integer 0-100
          - risk_level: "low", "medium", "high", or "critical"
          - decision: "approve", "verify", or "escalate"
    """
    # Normalize each module output to 0.0-1.0
    image_score = max(image.ela_score, image.cnn_confidence)
    nlp_score = nlp.anomaly_score
    crossdoc_score = min(
        len(crossdoc.conflicts) * 0.2 + len(crossdoc.gov_api_flags) * 0.3,
        1.0
    )
    metadata_score = metadata.metadata_score

    # Weighted ensemble sum
    raw = (
        WEIGHTS["image"] * image_score
        + WEIGHTS["nlp"] * nlp_score
        + WEIGHTS["cross_doc"] * crossdoc_score
        + WEIGHTS["metadata"] * metadata_score
    )

    # Automatic boost for critical government API flags
    has_cersai_flag = any(
        f.get("source") == "CERSAI" for f in crossdoc.gov_api_flags
    )
    if has_cersai_flag:
        raw = min(raw + 0.25, 1.0)  # +25 points for confirmed pledge fraud

    # Convert to 0-100 integer score
    score = int(round(raw * 100))
    score = max(0, min(100, score))  # clamp to valid range

    # Map score to risk level and decision
    if score >= 70:
        level, decision = "critical", "escalate"
    elif score >= 50:
        level, decision = "high", "escalate"
    elif score >= 30:
        level, decision = "medium", "verify"
    else:
        level, decision = "low", "approve"

    return score, level, decision


def get_normalized_scores(
    image: "ImageForgeryResult",
    nlp: "NLPAnomalyResult",
    crossdoc: "CrossDocResult",
    metadata: "MetadataScanResult",
) -> dict[str, float]:
    """
    Return the normalized 0.0-1.0 scores for each module.
    Useful for SHAP explainability and debugging.

    Returns:
        Dict mapping module name to normalized score.
    """
    return {
        "image": max(image.ela_score, image.cnn_confidence),
        "nlp": nlp.anomaly_score,
        "cross_doc": min(
            len(crossdoc.conflicts) * 0.2 + len(crossdoc.gov_api_flags) * 0.3,
            1.0
        ),
        "metadata": metadata.metadata_score,
    }
