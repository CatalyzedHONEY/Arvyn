
import json
from pathlib import Path

from sqlalchemy import select

from app.db.models import RegulatoryDocument, RegulatoryRequirement
from app.db.session import SessionLocal


DOCUMENT_ID = "RBI-KYC-MD-2016"
AUDIT_FILE = Path("data/regulatory/rbi_kyc_main_clause_sequence_audit.json")
EXTRACTION_FILE = Path("data/regulatory/rbi_kyc_clause_extraction_audit.json")
BACKUP_FILE = Path("data/regulatory/requirements_backup_before_refresh.json")


def main():
    audit = json.loads(AUDIT_FILE.read_text(encoding="utf-8"))
    extraction = json.loads(EXTRACTION_FILE.read_text(encoding="utf-8"))

    clauses = {
        (item["page_number"], str(item["clause_number"])): item["text"]
        for item in extraction["entries"]
        if item.get("text")
    }

    session = SessionLocal()

    try:
        document = session.scalar(
            select(RegulatoryDocument).where(
                RegulatoryDocument.document_identifier == DOCUMENT_ID
            )
        )

        if document is None:
            raise RuntimeError("Regulatory document not found.")

        records = session.scalars(
            select(RegulatoryRequirement).where(
                RegulatoryRequirement.document_id == document.id
            )
        ).all()

        # Back up current text and identifiers before changing anything.
        backup = {
            "records": [
                {
                    "requirement_identifier": r.requirement_identifier,
                    "original_text": r.original_text,
                    "normalized_text": r.normalized_text,
                    "clause_reference": r.clause_reference,
                    "source_page": r.source_page,
                    "source_line": r.source_line,
                    "category": r.category,
                }
                for r in records
            ]
        }
        BACKUP_FILE.write_text(
            json.dumps(backup, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        by_identifier = {r.requirement_identifier: r for r in records}
        by_page_clause = {}

        for record in records:
            key = (record.source_page, str(record.clause_reference))
            by_page_clause.setdefault(key, []).append(record)

        updates = {}
        skipped = 0
        unmatched = 0

        for candidate in audit["candidates"]:
            page = candidate.get("source_page")
            line = candidate.get("source_line")
            clause = str(candidate.get("clause_reference_candidate") or "")

            if page is None or line is None or not clause:
                skipped += 1
                continue

            new_text = clauses.get((page, clause))
            if not new_text:
                unmatched += 1
                continue

            identifier = f"{DOCUMENT_ID}-P{page}-L{line}"
            record = by_identifier.get(identifier)

            if record is None:
                same_clause = by_page_clause.get((page, clause), [])
                if len(same_clause) == 1:
                    record = same_clause[0]

            if record is None:
                unmatched += 1
                continue

            old_text = (record.original_text or "").strip()

            if len(new_text) > len(old_text):
                updates[record.requirement_identifier] = (record, new_text)
            else:
                skipped += 1

        clause_14 = updates.get("RBI-KYC-MD-2016-P22-L22")
        if not clause_14:
            raise RuntimeError(
                "Clause 14 was not included in the proposed updates. "
                "No database changes were committed."
            )

        print("Backup created:", BACKUP_FILE)
        print("Existing records:", len(records))
        print("Proposed updates:", len(updates))
        print("Skipped:", skipped)
        print("Unmatched:", unmatched)
        print("Clause 14 new length:", len(clause_14[1]))
        print()
        print("This will update existing records only.")
        print("Review the counts above before proceeding.")

        confirmation = input(
            'Type APPLY to commit these updates, or anything else to cancel: '
        ).strip()

        if confirmation != "APPLY":
            session.rollback()
            print("Cancelled. No database changes committed.")
            return

        for record, new_text in updates.values():
            record.original_text = new_text

        session.commit()
        print("Database refresh completed.")
        print("Updated records:", len(updates))

    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
