import json
import re
from pathlib import Path

from sqlalchemy import select

from app.db.models import RegulatoryDocument, RegulatoryRequirement
from app.db.session import SessionLocal


INPUT_FILE = Path(
    "data/regulatory/rbi_kyc_main_clause_sequence_audit.json"
)

CLAUSE_PREVIEW_FILE = Path(
    "data/regulatory/rbi_kyc_clauses_preview.txt"
)

DOCUMENT_IDENTIFIER = "RBI-KYC-MD-2016"


def load_clause_preview():
    """Load full clause text and source metadata from the clause preview."""
    if not CLAUSE_PREVIEW_FILE.exists():
        raise FileNotFoundError(
            f"Clause preview not found: {CLAUSE_PREVIEW_FILE}"
        )

    content = CLAUSE_PREVIEW_FILE.read_text(encoding="utf-8")
    entries = []
    current = {}

    for line in content.splitlines():
        if line.startswith("Source: "):
            if current:
                entries.append(current)
            current = {
                "source_document": line.removeprefix("Source: ").strip()
            }

        elif line.startswith("Page: "):
            try:
                current["source_page"] = int(
                    line.removeprefix("Page: ").strip()
                )
            except ValueError:
                current["source_page"] = None

        elif line.startswith("Clause number: "):
            current["clause_reference"] = (
                line.removeprefix("Clause number: ").strip()
            )

        elif line.startswith("Text: "):
            current["original_text"] = (
                line.removeprefix("Text: ").strip()
            )

        elif line.startswith("-" * 10):
            if current:
                entries.append(current)
                current = {}

    if current:
        entries.append(current)

    # Match by source page and clause number. Do not assume a clause
    # number is globally unique across the entire document.
    clause_map = {}

    for entry in entries:
        page = entry.get("source_page")
        clause = entry.get("clause_reference")
        text = entry.get("original_text", "")

        if (
            entry.get("source_document") == DOCUMENT_IDENTIFIER
            and page is not None
            and clause
            and text
        ):
            clause_map[(page, clause)] = text

    return clause_map


def load_audit_candidates():
    """Read numbered candidates without treating opening_text as full text."""
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Input file not found: {INPUT_FILE}")

    data = json.loads(INPUT_FILE.read_text(encoding="utf-8"))

    if not isinstance(data.get("candidates"), list):
        raise ValueError("Audit JSON does not contain a candidates list.")

    return data["candidates"]


def main():
    candidates = load_audit_candidates()
    clause_map = load_clause_preview()

    session = SessionLocal()

    inserted = 0
    updated = 0
    skipped = 0
    missing_text = 0

    try:
        document = session.scalar(
            select(RegulatoryDocument).where(
                RegulatoryDocument.document_identifier
                == DOCUMENT_IDENTIFIER
            )
        )

        if document is None:
            raise RuntimeError(
                f"{DOCUMENT_IDENTIFIER} was not found in the database."
            )

        for candidate in candidates:
            page = candidate.get("source_page")
            source_line = candidate.get("source_line")
            clause_reference = str(
                candidate.get("clause_reference_candidate") or ""
            )

            if page is None or source_line is None or not clause_reference:
                skipped += 1
                continue

            full_text = clause_map.get((page, clause_reference))

            if not full_text:
                missing_text += 1
                continue

            requirement_identifier = (
                f"{DOCUMENT_IDENTIFIER}-P{page}-L{source_line}"
            )

            existing = session.scalar(
                select(RegulatoryRequirement).where(
                    RegulatoryRequirement.requirement_identifier
                    == requirement_identifier
                )
            )

            if existing is not None:
                # Update only when the preview text is longer.
                # Never replace longer stored text with a shorter excerpt.
                existing_text = (existing.original_text or "").strip()

                if len(full_text) > len(existing_text):
                    existing.original_text = full_text
                    updated += 1
                else:
                    skipped += 1

                continue

            requirement = RegulatoryRequirement(
                requirement_identifier=requirement_identifier,
                document_id=document.id,
                clause_reference=clause_reference,
                source_page=page,
                source_line=source_line,
                original_text=full_text,
                normalized_text=None,
                category="unclassified",
            )

            session.add(requirement)
            inserted += 1

        print("Import preview")
        print(f"Candidates examined: {len(candidates)}")
        print(f"New records prepared: {inserted}")
        print(f"Existing records prepared for update: {updated}")
        print(f"Skipped records: {skipped}")
        print(f"Candidates missing preview text: {missing_text}")
        print()
        print("No changes have been committed yet.")

        confirmation = input(
            "Type APPLY to commit these changes, or anything else to cancel: "
        ).strip()

        if confirmation != "APPLY":
            session.rollback()
            print("Cancelled. No database changes were committed.")
            return

        session.commit()

        print("Requirement import completed.")
        print(f"Inserted: {inserted}")
        print(f"Updated: {updated}")
        print(f"Skipped: {skipped}")
        print(f"Missing preview text: {missing_text}")
        print(
            "Validation status: Candidates remain unverified "
            "and require manual source verification."
        )

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()


if __name__ == "__main__":
    main()