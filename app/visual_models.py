from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from .database import Base

class VisualAsset(Base):
    """Catalog metadata only: assets are not trusted or public without review."""
    __tablename__ = "visual_assets"
    id: Mapped[int] = mapped_column(primary_key=True)
    filter_id: Mapped[int | None] = mapped_column(ForeignKey("filters.id"), index=True)
    manufacturer_id: Mapped[int | None] = mapped_column(ForeignKey("manufacturers.id"), index=True)
    part_number: Mapped[str | None] = mapped_column(String(200), index=True)
    asset_type: Mapped[str] = mapped_column(String(60), index=True)
    source_url: Mapped[str | None] = mapped_column(String(1500))
    source_document_id: Mapped[int | None] = mapped_column(ForeignKey("technical_documents.id"))
    source_page: Mapped[str | None] = mapped_column(String(60))
    original_filename: Mapped[str | None] = mapped_column(String(300))
    drawing_number: Mapped[str | None] = mapped_column(String(160))
    revision_date: Mapped[str | None] = mapped_column(String(40))
    retrieved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    rights_status: Mapped[str] = mapped_column(String(60), default="unknown")
    verification_status: Mapped[str] = mapped_column(String(40), default="unverified", index=True)
    association_type: Mapped[str] = mapped_column(String(60), default="unverified")
    file_format: Mapped[str | None] = mapped_column(String(20))
    resolution: Mapped[str | None] = mapped_column(String(40))
    storage_uri: Mapped[str | None] = mapped_column(String(1500))
    checksum_sha256: Mapped[str | None] = mapped_column(String(64), index=True)
    attribution: Mapped[str | None] = mapped_column(String(500))
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class VisualAssetReview(Base):
    __tablename__ = "visual_asset_reviews"
    id: Mapped[int] = mapped_column(primary_key=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("visual_assets.id"), index=True)
    reviewer: Mapped[str | None] = mapped_column(String(200))
    outcome: Mapped[str] = mapped_column(String(40))
    notes: Mapped[str] = mapped_column(Text, default="")
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class VisualIdentificationRequest(Base):
    __tablename__ = "visual_identification_requests"
    id: Mapped[int] = mapped_column(primary_key=True)
    status: Mapped[str] = mapped_column(String(40), default="needs_review", index=True)
    manual_inputs: Mapped[dict] = mapped_column(JSON, default=dict)
    image_asset_ids: Mapped[list] = mapped_column(JSON, default=list)
    candidate_filter_ids: Mapped[list] = mapped_column(JSON, default=list)
    contact_email: Mapped[str | None] = mapped_column(String(320))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
