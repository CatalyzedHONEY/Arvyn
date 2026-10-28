from app.db.models import RegulatoryDocument
from app.db.session import SessionLocal


def main() -> None:
    with SessionLocal() as session:
        existing = session.query(RegulatoryDocument).filter_by(
            document_identifier="DEMO-KYC-001"
        ).first()

        if existing:
            print("Demo document already exists.")
            return

        document = RegulatoryDocument(
            document_identifier="DEMO-KYC-001",
            title="Synthetic KYC Regulatory Document — Demonstration Only",
            issuing_authority="Synthetic Demo Data",
            official_source_url="https://example.com/",
        )

        session.add(document)
        session.commit()

        print("Synthetic demonstration document added successfully.")


if __name__ == "__main__":
    main()