from datetime import date, datetime, timezone

from app.db.models import RegulatoryDocument
from app.db.session import SessionLocal


def register_regulatory_document():
    db = SessionLocal()

    try:
        document_identifier = "RBI-KYC-MD-2016"

        existing_document = (
            db.query(RegulatoryDocument)
            .filter_by(document_identifier=document_identifier)
            .first()
        )

        if existing_document:
            print("Document is already registered.")
            print(f"Document ID: {existing_document.id}")
            return

        document = RegulatoryDocument(
            document_identifier=document_identifier,
            title="Master Direction – Know Your Customer (KYC) Direction, 2016",
            issuing_authority="Reserve Bank of India",
            official_source_url="https://www.rbi.org.in/",
            publication_date=date(2016, 2, 25),
            effective_date=None,
            retrieved_at=datetime.now(timezone.utc),
        )

        db.add(document)
        db.commit()
        db.refresh(document)

        print("RBI document registered successfully.")
        print(f"Document ID: {document.id}")
        print(f"Document identifier: {document.document_identifier}")
        print(f"Title: {document.title}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    register_regulatory_document()