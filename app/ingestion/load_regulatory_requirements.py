
import json
from pathlib import Path

from sqlalchemy import select

from app.db.models import RegulatoryDocument, RegulatoryRequirement
from app.db.session import SessionLocal


INPUT_FILE = Path(
    "data/regulatory/rbi_kyc_main_clause_sequence_audit.json"
)


def main():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Input file not found: {INPUT_FILE}"
        )

    data = json.loads(
        INPUT_FILE.read_text(encoding="utf-8")
    )

    session = SessionLocal()

    try:
        document = session.scalar(
            select(RegulatoryDocument).where(
                RegulatoryDocument.document_identifier
                == "RBI-KYC-MD-2016"
            )
        )

        if document is None:
            raise RuntimeError(
                "RBI-KYC-MD-2016 was not found in the database."
            )

        inserted = 0
        skipped = 0

        for candidate in data["candidates"]:
            clause_reference = candidate[
                "clause_reference_candidate"
            ]

            requirement_identifier = (
                f"RBI-KYC-MD-2016-P"
                f"{candidate['source_page']}-"
                f"L{candidate['source_line']}"
            )

            existing = session.scalar(
                select(RegulatoryRequirement).where(
                    RegulatoryRequirement.requirement_identifier
                    == requirement_identifier
                )
            )

            if existing is not None:
                skipped += 1
                continue

            requirement = RegulatoryRequirement(
                requirement_identifier=requirement_identifier,
                document_id=document.id,
                clause_reference=clause_reference,
                source_page=candidate["source_page"],
                source_line=candidate["source_line"],
                original_text=candidate["opening_text"],
                normalized_text=None,
                category="unclassified",
            )

            session.add(requirement)
            inserted += 1

        session.commit()

        print("Requirement import completed.")
        print(f"Inserted: {inserted}")
        print(f"Skipped existing records: {skipped}")
        print("Validation status: Imported candidates are unverified.")

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()


if __name__ == "__main__":
    main()
