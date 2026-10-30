from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class RegulatoryDocument(Base):
    __tablename__ = "regulatory_documents"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    document_identifier: Mapped[str] = mapped_column(
        String(150),
        unique=True,
        index=True,
    )

    title: Mapped[str] = mapped_column(String(500))
    issuing_authority: Mapped[str] = mapped_column(String(200))
    official_source_url: Mapped[str] = mapped_column(Text)

    publication_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    effective_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    retrieved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    requirements: Mapped[list["RegulatoryRequirement"]] = relationship(
        back_populates="document",
    )


class RegulatoryRequirement(Base):
    __tablename__ = "regulatory_requirements"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    requirement_identifier: Mapped[str] = mapped_column(
        String(150),
        unique=True,
        index=True,
    )

    document_id: Mapped[int] = mapped_column(
        ForeignKey("regulatory_documents.id"),
        index=True,
    )

    clause_reference: Mapped[str] = mapped_column(String(200))
    source_page: Mapped[int | None] = mapped_column(
        nullable=True,
    )

    source_line: Mapped[int | None] = mapped_column(
        nullable=True,
    )
    original_text: Mapped[str] = mapped_column(Text)

    normalized_text: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    category: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    document: Mapped["RegulatoryDocument"] = relationship(
        back_populates="requirements",
    )

class ComplianceCheck(Base):
    __tablename__ = "compliance_checks"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    requirement_id: Mapped[int] = mapped_column(
        ForeignKey("regulatory_requirements.id"),
        index=True,
    )

    evidence_description: Mapped[str] = mapped_column(Text)

    assessment_status: Mapped[str] = mapped_column(
        String(50),
        default="pending",
    )

    assessment_notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    requirement: Mapped["RegulatoryRequirement"] = relationship()


class HumanReview(Base):
    __tablename__ = "human_reviews"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    compliance_check_id: Mapped[int] = mapped_column(
        ForeignKey("compliance_checks.id"),
        index=True,
    )

    decision: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    reviewer_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    reviewer_notes: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    compliance_check: Mapped["ComplianceCheck"] = relationship()
