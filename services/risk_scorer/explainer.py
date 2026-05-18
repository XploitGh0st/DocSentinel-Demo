"""
DocSentinel — SHAP Explainability Module

Generates human-readable explanations for each detection module's contribution
to the final risk score. Uses a simplified linear SHAP approach where each
module's contribution equals its weight × normalized score × 100.

Explanations are sorted by contribution magnitude (highest risk factor first)
and include both numerical values and plain-English descriptions suitable
for display on the underwriter dashboard.
"""

import os
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from shared.schemas import (
        ImageForgeryResult, NLPAnomalyResult,
        CrossDocResult, MetadataScanResult, SHAPExplanation,
    )

# Import weights to match ensemble.py
WEIGHTS = {
    "image": float(os.getenv("WEIGHT_IMAGE_FORGERY", "0.35")),
    "cross_doc": float(os.getenv("WEIGHT_CROSS_DOC", "0.30")),
    "nlp": float(os.getenv("WEIGHT_NLP_ANOMALY", "0.25")),
    "metadata": float(os.getenv("WEIGHT_METADATA", "0.10")),
}


def generate_shap_explanations(
    image_s: float,
    nlp_s: float,
    crossdoc_s: float,
    metadata_s: float,
    image: "ImageForgeryResult",
    nlp: "NLPAnomalyResult",
    crossdoc: "CrossDocResult",
    metadata: "MetadataScanResult",
) -> list[dict]:
    """
    Generate SHAP-style explanations for the weighted ensemble risk score.

    For a linear model, SHAP values equal each feature's weighted contribution.
    Each explanation includes the feature name, numerical contribution, direction
    (increases/decreases risk), and a human-readable summary.

    Args:
        image_s: Normalized image forgery score (0.0-1.0).
        nlp_s: Normalized NLP anomaly score (0.0-1.0).
        crossdoc_s: Normalized cross-doc conflict score (0.0-1.0).
        metadata_s: Normalized metadata anomaly score (0.0-1.0).
        image: Raw ImageForgeryResult for detail extraction.
        nlp: Raw NLPAnomalyResult for detail extraction.
        crossdoc: Raw CrossDocResult for detail extraction.
        metadata: Raw MetadataScanResult for detail extraction.

    Returns:
        List of SHAPExplanation-compatible dicts, sorted by contribution
        (highest first).
    """
    total = image_s + nlp_s + crossdoc_s + metadata_s
    if total == 0:
        total = 1  # avoid division by zero

    explanations = []

    contrib_data = [
        ("image_forgery", image_s, WEIGHTS["image"],
         _image_human_readable(image)),
        ("nlp_anomaly", nlp_s, WEIGHTS["nlp"],
         _nlp_human_readable(nlp)),
        ("cross_doc_validation", crossdoc_s, WEIGHTS["cross_doc"],
         _crossdoc_human_readable(crossdoc)),
        ("metadata_scan", metadata_s, WEIGHTS["metadata"],
         _metadata_human_readable(metadata)),
    ]

    for feature, score, weight, human in contrib_data:
        contribution_pts = weight * score * 100
        explanations.append({
            "feature_name": feature,
            "shap_value": round(weight * score, 4),
            "contribution_pct": round(contribution_pts, 1),
            "direction": "increases_risk" if score > 0.3 else "decreases_risk",
            "human_readable": human,
        })

    # Sort by contribution magnitude, highest risk factor first
    return sorted(explanations, key=lambda x: -x["contribution_pct"])


def _image_human_readable(image: "ImageForgeryResult") -> str:
    """Generate human-readable explanation for image forgery results."""
    if image.is_tampered:
        return (
            f"ELA detects pixel-level tampering (score {image.ela_score:.2f}); "
            f"CNN confidence {image.cnn_confidence:.0%}"
        )
    return "Image integrity checks passed"


def _nlp_human_readable(nlp: "NLPAnomalyResult") -> str:
    """Generate human-readable explanation for NLP anomaly results."""
    if nlp.rule_violations:
        top = nlp.rule_violations[0]
        return f"Financial rule violation: {top['detail']}"
    if nlp.anomaly_score > 0.4:
        return (
            f"Text patterns inconsistent with authentic documents "
            f"(perplexity {nlp.perplexity_score:.0f})"
        )
    return "Text content appears consistent"


def _crossdoc_human_readable(crossdoc: "CrossDocResult") -> str:
    """Generate human-readable explanation for cross-document results."""
    cersai = [f for f in crossdoc.gov_api_flags if f.get("source") == "CERSAI"]
    if cersai:
        detail = cersai[0].get("detail", "another lender")
        return f"CERSAI: property already pledged to {detail}"
    if crossdoc.conflicts:
        top = crossdoc.conflicts[0]
        return f"Cross-doc conflict: {top.get('detail', 'entity mismatch')}"
    return "Cross-document validation passed"


def _metadata_human_readable(metadata: "MetadataScanResult") -> str:
    """Generate human-readable explanation for metadata scan results."""
    if metadata.software_anomaly:
        return (
            f"Document software '{metadata.software_detected}' inconsistent "
            f"with expected government source"
        )
    if metadata.timestamp_anomaly:
        return "Metadata timestamps contain anomalies"
    return "Metadata integrity checks passed"
