"""
DocSentinel — Blockchain Hash-Chain Ledger

Implements a tamper-evident audit trail using hash-chained records in
PostgreSQL. Each entry includes the hash of the previous entry, forming
an immutable chain. Any modification to a historical record breaks all
subsequent hashes, making tampering immediately detectable.

This is the default implementation. For production deployments requiring
distributed consensus, set USE_HYPERLEDGER=true in .env to enable the
Hyperledger Fabric integration (stub provided).
"""

import hashlib
import json
from datetime import datetime
from typing import Optional


def compute_entry_hash(entry_data: dict) -> str:
    """
    Compute a deterministic SHA-256 hash of all entry fields.

    Uses sorted JSON serialization to ensure the same data always
    produces the same hash, regardless of dict insertion order.
    The entry_hash field itself must be excluded from the input
    to avoid circular dependency.

    Args:
        entry_data: Dict of all ledger entry fields except entry_hash.

    Returns:
        Hex-encoded SHA-256 hash string.
    """
    canonical = json.dumps(entry_data, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def build_ledger_entry(
    doc_id: str,
    applicant_id: str,
    loan_application_id: str,
    doc_hash: str,
    risk_score: int,
    risk_level: str,
    prev_entry_hash: str = "GENESIS",
) -> dict:
    """
    Build a complete ledger entry dict with computed hash.

    This is a pure function that constructs the entry without
    database access. The caller is responsible for fetching the
    previous entry hash and persisting the result.

    Args:
        doc_id: UUID of the scored document.
        applicant_id: Applicant identifier.
        loan_application_id: Loan application identifier.
        doc_hash: SHA-256 hash of the original uploaded file.
        risk_score: Computed risk score (0-100).
        risk_level: Risk level string ("low"/"medium"/"high"/"critical").
        prev_entry_hash: Hash of the previous ledger entry ("GENESIS" for first).

    Returns:
        Complete entry dict including the computed entry_hash.
    """
    entry_data = {
        "doc_id": doc_id,
        "applicant_id": applicant_id,
        "loan_application_id": loan_application_id,
        "doc_hash": doc_hash,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "prev_entry_hash": prev_entry_hash,
        "committed_at": datetime.utcnow().isoformat(),
    }

    # Compute the chain hash from all fields
    entry_hash = compute_entry_hash(entry_data)
    entry_data["entry_hash"] = entry_hash

    return entry_data


async def commit_to_ledger(scored, db) -> str:
    """
    Commit a scored document to the blockchain ledger.

    Fetches the most recent entry hash to maintain the chain,
    builds the new entry, and persists it to PostgreSQL.

    Args:
        scored: ScoredDocument instance with all detection results.
        db: Async database connection (asyncpg).

    Returns:
        The entry_hash of the newly committed ledger entry.
    """
    # Fetch the most recent entry hash to chain from
    prev = await db.fetchrow(
        "SELECT entry_hash FROM ledger_entries ORDER BY committed_at DESC LIMIT 1"
    )
    prev_hash = prev["entry_hash"] if prev else "GENESIS"

    # Build the entry with computed hash
    entry_data = build_ledger_entry(
        doc_id=scored.doc_id,
        applicant_id=scored.applicant_id,
        loan_application_id=scored.loan_application_id,
        doc_hash=scored.image_forgery.doc_id,
        risk_score=scored.risk_score,
        risk_level=scored.risk_level,
        prev_entry_hash=prev_hash,
    )

    # Persist to PostgreSQL
    await db.execute("""
        INSERT INTO ledger_entries
        (doc_id, applicant_id, loan_application_id, doc_hash, risk_score,
         risk_level, prev_entry_hash, entry_hash, committed_at)
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
    """,
        entry_data["doc_id"],
        entry_data["applicant_id"],
        entry_data["loan_application_id"],
        entry_data["doc_hash"],
        entry_data["risk_score"],
        entry_data["risk_level"],
        entry_data["prev_entry_hash"],
        entry_data["entry_hash"],
        entry_data["committed_at"],
    )

    return entry_data["entry_hash"]


async def verify_chain_integrity(db) -> bool:
    """
    Verify the entire ledger chain by recomputing every entry hash.

    Iterates through all entries in chronological order and checks:
    1. Each entry's hash matches its recomputed hash.
    2. Each entry's prev_entry_hash matches the previous entry's hash.

    Args:
        db: Async database connection (asyncpg).

    Returns:
        True if the chain is intact, False if any tampering is detected.
    """
    entries = await db.fetch(
        "SELECT * FROM ledger_entries ORDER BY committed_at ASC"
    )

    prev_hash = "GENESIS"
    for entry in entries:
        entry_dict = dict(entry)

        # Verify chain linkage
        if entry_dict.get("prev_entry_hash") != prev_hash:
            return False

        # Recompute hash excluding the entry_hash field itself
        check_data = {
            k: v for k, v in entry_dict.items()
            if k not in ("entry_hash", "entry_id")
        }
        expected = compute_entry_hash(check_data)

        if expected != entry_dict["entry_hash"]:
            return False

        prev_hash = entry_dict["entry_hash"]

    return True
