"""SQLAlchemy models for job tracking."""

from datetime import datetime
from enum import Enum

from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    """SQLAlchemy declarative base."""


class JobStatus(str, Enum):
    """Lifecycle status of a job posting."""

    NEW = "new"
    REVIEWING = "reviewing"
    APPLIED = "applied"
    REJECTED = "rejected"
    INTERVIEWING = "interviewing"
    OFFER = "offer"
    SKIPPED = "skipped"


class Company(Base):
    """Target company."""

    __tablename__ = "companies"

    id: int = Column(Integer, primary_key=True, autoincrement=True)  # type: ignore[assignment]
    slug: str = Column(String(100), unique=True, nullable=False)  # type: ignore[assignment]
    name: str = Column(String(200), nullable=False)  # type: ignore[assignment]
    sector: str = Column(String(50), nullable=False)  # type: ignore[assignment]
    ats_type: str = Column(String(50), default="")  # type: ignore[assignment]
    careers_url: str = Column(String(500), default="")  # type: ignore[assignment]
    priority_tier: int = Column(Integer, default=3)  # type: ignore[assignment]

    postings = relationship("JobPostingRecord", back_populates="company")


class JobPostingRecord(Base):
    """Tracked job posting."""

    __tablename__ = "job_postings"

    id: int = Column(Integer, primary_key=True, autoincrement=True)  # type: ignore[assignment]
    external_id: str = Column(String(200), unique=True, nullable=False)  # type: ignore[assignment]
    company_id: int = Column(Integer, ForeignKey("companies.id"), nullable=False)  # type: ignore[assignment]
    title: str = Column(String(300), nullable=False)  # type: ignore[assignment]
    description: str = Column(Text, default="")  # type: ignore[assignment]
    url: str = Column(String(500), default="")  # type: ignore[assignment]
    location: str = Column(String(200), default="")  # type: ignore[assignment]
    date_posted: datetime | None = Column(DateTime, nullable=True)  # type: ignore[assignment]
    date_found: datetime = Column(DateTime, server_default=func.now())  # type: ignore[assignment]
    match_score: float = Column(Float, default=0.0)  # type: ignore[assignment]
    status: str = Column(String(20), default=JobStatus.NEW.value)  # type: ignore[assignment]

    company = relationship("Company", back_populates="postings")
    application = relationship("Application", back_populates="posting", uselist=False)


class Application(Base):
    """Generated application materials."""

    __tablename__ = "applications"

    id: int = Column(Integer, primary_key=True, autoincrement=True)  # type: ignore[assignment]
    posting_id: int = Column(Integer, ForeignKey("job_postings.id"), nullable=False)  # type: ignore[assignment]
    resume_path: str = Column(String(500), default="")  # type: ignore[assignment]
    cover_letter_path: str = Column(String(500), default="")  # type: ignore[assignment]
    date_generated: datetime = Column(DateTime, server_default=func.now())  # type: ignore[assignment]
    date_applied: datetime | None = Column(DateTime, nullable=True)  # type: ignore[assignment]
    notes: str = Column(Text, default="")  # type: ignore[assignment]

    posting = relationship("JobPostingRecord", back_populates="application")


class DailyDigest(Base):
    """Daily summary records."""

    __tablename__ = "daily_digests"

    id: int = Column(Integer, primary_key=True, autoincrement=True)  # type: ignore[assignment]
    date: datetime = Column(DateTime, nullable=False)  # type: ignore[assignment]
    summary_md: str = Column(Text, default="")  # type: ignore[assignment]
    total_new: int = Column(Integer, default=0)  # type: ignore[assignment]
    total_matches: int = Column(Integer, default=0)  # type: ignore[assignment]
