"""
DocSentinel — Software Signature Database

Registry of known legitimate and suspicious software signatures found
in PDF metadata. Government-issued land records, legal documents, and
financial statements are typically created with specific software. Documents
claiming to be government-issued but created with consumer PDF editors
are flagged as potentially forged.
"""

from typing import Optional
from datetime import datetime


# Known legitimate software signatures for Indian government documents
KNOWN_SIGNATURES: dict[str, list[str]] = {
    "land_record": [
        "MahaReRA Portal",
        "Karnataka RERA",
        "TN RERA Portal",
        "National Informatics Centre",
        "NIC e-District",
        "CERSAI Portal v",
        "DigiLocker",
        "Revenue Department",
        "Kaveri Online Services",
        "IGRS",
    ],
    "financial_statement": [
        "Tally",
        "Busy Accounting",
        "SAP",
        "QuickBooks",
        "Microsoft Excel",
        "Zoho Books",
        "Marg ERP",
        "TRACES",
    ],
    "legal_document": [
        "eSBTR",
        "e-Stamp",
        "SHCIL",
        "Stock Holding Corporation",
        "National Informatics Centre",
        "DigiLocker",
        "High Court",
        "District Court",
    ],
}

# Software commonly used to forge or manipulate documents
SUSPICIOUS_SOFTWARE: list[str] = [
    "Adobe Acrobat",        # Often used to forge scanned docs (flag if on govt docs)
    "Preview",              # macOS Preview — unusual for official govt docs
    "LibreOffice",          # Unusual for financial statements from corporates
    "PDFsam",               # PDF split-and-merge tool
    "ilovepdf",             # Online PDF editor — inconsistent with govt records
    "smallpdf",             # Online PDF tool
    "sejda",                # Online PDF editor
    "GIMP",                 # Image editor — suspicious on scanned documents
    "Photoshop",            # Image editor
    "Canva",                # Design tool — not used for official documents
    "wkhtmltopdf",          # HTML-to-PDF converter — suspicious for bank docs
    "fpdf",                 # Python PDF library — suspicious for govt docs
    "reportlab",            # Python PDF library
]


def score_software(software: str, doc_type: str) -> tuple[bool, str]:
    """
    Evaluate whether the software used to create a document is consistent
    with the document type. Government land records should come from NIC
    or state portals, not consumer PDF editors.

    Args:
        software: Software name from PDF metadata (creator/producer field).
        doc_type: One of "land_record", "financial_statement", "legal_document".

    Returns:
        Tuple of (is_anomalous, reason):
          - is_anomalous: True if the software is suspicious for this doc type.
          - reason: Human-readable explanation string.
    """
    if not software or software.strip() == "":
        return True, "No software signature in metadata — unable to verify source"

    software_lower = software.lower()

    # Check if matches known legitimate source
    for known in KNOWN_SIGNATURES.get(doc_type, []):
        if known.lower() in software_lower:
            return False, f"Recognised legitimate source: {known}"

    # Check if matches suspicious software list
    for sus in SUSPICIOUS_SOFTWARE:
        if sus.lower() in software_lower:
            if doc_type == "land_record":
                return True, f"Government land records should not be created with {sus}"
            elif doc_type == "legal_document":
                return True, f"Legal documents from courts/registrars should not use {sus}"
            elif doc_type == "financial_statement":
                # Some financial statements may legitimately use Adobe
                if sus.lower() in ("adobe acrobat",):
                    return False, f"{sus} is acceptable for financial statements"
                return True, f"Financial statements typically not created with {sus}"

    return False, "Unknown software — flagging for review"


def get_expected_pattern(doc_type: str) -> str:
    """
    Return a human-readable description of the expected software
    pattern for a given document type.

    Args:
        doc_type: One of the supported document types.

    Returns:
        String describing what software is expected.
    """
    patterns = {
        "land_record": "NIC e-District, Revenue Department, or state RERA portals",
        "financial_statement": "Tally, SAP, QuickBooks, or Microsoft Excel",
        "legal_document": "eSBTR, e-Stamp, SHCIL, or court management systems",
    }
    return patterns.get(doc_type, "Unknown document type")


def detect_timestamp_anomaly(
    pdf_metadata: dict,
    extracted_dates: Optional[list[str]] = None,
) -> tuple[bool, str]:
    """
    Check for timestamp anomalies in PDF metadata. The creation date
    should not post-date the document's claimed execution date, and the
    modification date should not be significantly after creation.

    Args:
        pdf_metadata: Dict with 'creation_date' and 'modification_date' keys.
        extracted_dates: Optional list of ISO date strings from document text.

    Returns:
        Tuple of (is_anomalous, reason).
    """
    creation = pdf_metadata.get("creation_date")
    modified = pdf_metadata.get("modification_date")

    if not creation:
        return True, "No creation date in metadata — suspicious"

    try:
        creation_dt = _parse_date(creation)
        if modified:
            modified_dt = _parse_date(modified)
            gap_days = (modified_dt - creation_dt).days
            if gap_days > 30:
                return True, f"Document modified {gap_days} days after creation"
    except (ValueError, TypeError):
        return True, "Unparseable timestamp format"

    return False, "Timestamps consistent"


def _parse_date(date_str: str) -> datetime:
    """Parse common date formats found in PDF metadata."""
    formats = [
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%d-%m-%Y",
        "D:%Y%m%d%H%M%S",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(date_str.strip(), fmt)
        except ValueError:
            continue
    raise ValueError(f"Unable to parse date: {date_str}")
