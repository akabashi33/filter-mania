from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from .database import Base

def utcnow():
    return datetime.now(timezone.utc)

class Manufacturer(Base):
    __tablename__ = "manufacturers"
    id: Mapped[int] = mapped_column(primary_key=True)
    official_name: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    website: Mapped[str | None] = mapped_column(String(500))
    country: Mapped[str | None] = mapped_column(String(100))
    product_categories: Mapped[list] = mapped_column(JSON, default=list)
    product_families: Mapped[list] = mapped_column(JSON, default=list)
    official_catalog_url: Mapped[str | None] = mapped_column(String(1000))
    cross_reference_url: Mapped[str | None] = mapped_column(String(1000))
    technical_document_urls: Mapped[list] = mapped_column(JSON, default=list)
    distributor_network: Mapped[str | None] = mapped_column(Text)
    part_number_conventions: Mapped[str | None] = mapped_column(Text)
    catalog_publication_date: Mapped[str | None] = mapped_column(String(40))
    acquisition_permissions: Mapped[str] = mapped_column(String(40), default="unknown")
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

class ManufacturerBrand(Base):
    __tablename__ = "manufacturer_brands"
    __table_args__ = (UniqueConstraint("manufacturer_id", "name"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    manufacturer_id: Mapped[int] = mapped_column(ForeignKey("manufacturers.id"), index=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    alias_type: Mapped[str] = mapped_column(String(40), default="brand")

class ProductCategory(Base):
    __tablename__ = "product_categories"
    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(60), unique=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    description: Mapped[str] = mapped_column(Text, default="")

class ProductFamily(Base):
    __tablename__ = "product_families"
    __table_args__ = (UniqueConstraint("category_id", "name"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("product_categories.id"), index=True)
    name: Mapped[str] = mapped_column(String(160))

class FilterProduct(Base):
    __tablename__ = "filters"
    id: Mapped[int] = mapped_column(primary_key=True)
    manufacturer_id: Mapped[int] = mapped_column(ForeignKey("manufacturers.id"), index=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("product_categories.id"), index=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("product_families.id"), nullable=True)
    canonical_name: Mapped[str | None] = mapped_column(String(250))
    lifecycle_status: Mapped[str] = mapped_column(String(40), default="unknown", index=True)
    specifications: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

class FilterPartNumber(Base):
    __tablename__ = "filter_part_numbers"
    __table_args__ = (UniqueConstraint("manufacturer_id", "normalized_value"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    filter_id: Mapped[int] = mapped_column(ForeignKey("filters.id"), index=True)
    manufacturer_id: Mapped[int] = mapped_column(ForeignKey("manufacturers.id"), index=True)
    original_value: Mapped[str] = mapped_column(String(200), index=True)
    normalized_value: Mapped[str] = mapped_column(String(200), index=True)
    number_type: Mapped[str] = mapped_column(String(40), default="manufacturer")
    is_primary: Mapped[bool] = mapped_column(Boolean, default=True)

class DataSource(Base):
    __tablename__ = "data_sources"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner: Mapped[str] = mapped_column(String(250))
    source_type: Mapped[str] = mapped_column(String(80))
    url: Mapped[str | None] = mapped_column(String(1500))
    access_method: Mapped[str] = mapped_column(String(80), default="manual")
    accessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    rights_status: Mapped[str] = mapped_column(String(60), default="unknown")
    commercial_reuse_permitted: Mapped[bool | None] = mapped_column(Boolean)
    available_fields: Mapped[list] = mapped_column(JSON, default=list)
    manufacturer_coverage: Mapped[list] = mapped_column(JSON, default=list)
    reliability: Mapped[str] = mapped_column(String(40), default="unassessed")
    update_frequency: Mapped[str | None] = mapped_column(String(100))
    notes: Mapped[str] = mapped_column(Text, default="")

class SourcePermission(Base):
    __tablename__ = "source_permissions"
    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("data_sources.id"), index=True)
    permission_type: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(60), default="unknown")
    evidence_url: Mapped[str | None] = mapped_column(String(1500))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str] = mapped_column(Text, default="")

class TechnicalDocument(Base):
    __tablename__ = "technical_documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    filter_id: Mapped[int | None] = mapped_column(ForeignKey("filters.id"), index=True)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"), index=True)
    title: Mapped[str] = mapped_column(String(300))
    url: Mapped[str | None] = mapped_column(String(1500))
    document_type: Mapped[str] = mapped_column(String(80), default="datasheet")
    publication_date: Mapped[str | None] = mapped_column(String(40))
    page_reference: Mapped[str | None] = mapped_column(String(100))
    file_sha256: Mapped[str | None] = mapped_column(String(64))
    storage_uri: Mapped[str | None] = mapped_column(String(1500))
    rights_status: Mapped[str] = mapped_column(String(60), default="unknown")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

class CrossReference(Base):
    __tablename__ = "cross_references"
    __table_args__ = (UniqueConstraint("from_filter_id", "to_filter_id", "classification"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    from_filter_id: Mapped[int] = mapped_column(ForeignKey("filters.id"), index=True)
    to_filter_id: Mapped[int] = mapped_column(ForeignKey("filters.id"), index=True)
    classification: Mapped[str] = mapped_column(String(40), index=True)
    verification_status: Mapped[str] = mapped_column(String(40), default="unverified", index=True)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"), nullable=True)
    source_document_id: Mapped[int | None] = mapped_column(ForeignKey("technical_documents.id"), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(1500))
    source_publication_date: Mapped[str | None] = mapped_column(String(40))
    technical_comparison: Mapped[dict] = mapped_column(JSON, default=dict)
    notes: Mapped[str] = mapped_column(Text, default="")
    reviewer: Mapped[str | None] = mapped_column(String(200))
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

class VerificationRecord(Base):
    __tablename__ = "verification_records"
    id: Mapped[int] = mapped_column(primary_key=True)
    cross_reference_id: Mapped[int] = mapped_column(ForeignKey("cross_references.id"), index=True)
    method: Mapped[str] = mapped_column(String(100))
    evidence_summary: Mapped[str] = mapped_column(Text)
    reviewer: Mapped[str | None] = mapped_column(String(200))
    verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    outcome: Mapped[str] = mapped_column(String(40))

class CompatibilityReview(Base):
    __tablename__ = "compatibility_reviews"
    id: Mapped[int] = mapped_column(primary_key=True)
    cross_reference_id: Mapped[int] = mapped_column(ForeignKey("cross_references.id"), index=True)
    reviewer: Mapped[str | None] = mapped_column(String(200))
    action: Mapped[str] = mapped_column(String(40), default="pending")
    comments: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

class EquipmentManufacturer(Base):
    __tablename__ = "equipment_manufacturers"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True, index=True)

class EquipmentModel(Base):
    __tablename__ = "equipment_models"
    __table_args__ = (UniqueConstraint("manufacturer_id", "model_name"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    manufacturer_id: Mapped[int] = mapped_column(ForeignKey("equipment_manufacturers.id"), index=True)
    model_name: Mapped[str] = mapped_column(String(200), index=True)
    model_year_start: Mapped[int | None] = mapped_column(Integer)
    model_year_end: Mapped[int | None] = mapped_column(Integer)

class EquipmentApplication(Base):
    __tablename__ = "equipment_applications"
    id: Mapped[int] = mapped_column(primary_key=True)
    equipment_model_id: Mapped[int] = mapped_column(ForeignKey("equipment_models.id"), index=True)
    system_name: Mapped[str | None] = mapped_column(String(160))
    notes: Mapped[str] = mapped_column(Text, default="")

class FilterApplication(Base):
    __tablename__ = "filter_applications"
    __table_args__ = (UniqueConstraint("filter_id", "equipment_application_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    filter_id: Mapped[int] = mapped_column(ForeignKey("filters.id"), index=True)
    equipment_application_id: Mapped[int] = mapped_column(ForeignKey("equipment_applications.id"), index=True)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"))
    verification_status: Mapped[str] = mapped_column(String(40), default="unverified")
    notes: Mapped[str] = mapped_column(Text, default="")

class Supplier(Base):
    __tablename__ = "suppliers"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)
    website: Mapped[str | None] = mapped_column(String(500))
    country: Mapped[str | None] = mapped_column(String(100))

class SupplierProduct(Base):
    __tablename__ = "supplier_products"
    __table_args__ = (UniqueConstraint("supplier_id", "filter_id", "supplier_part_number"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"), index=True)
    filter_id: Mapped[int] = mapped_column(ForeignKey("filters.id"), index=True)
    supplier_part_number: Mapped[str] = mapped_column(String(200))
    authenticity_document_uri: Mapped[str | None] = mapped_column(String(1500))
    origin_country: Mapped[str | None] = mapped_column(String(100))

class Inventory(Base):
    __tablename__ = "inventory"
    id: Mapped[int] = mapped_column(primary_key=True)
    supplier_product_id: Mapped[int] = mapped_column(ForeignKey("supplier_products.id"), index=True)
    status: Mapped[str] = mapped_column(String(40), default="unknown")
    quantity: Mapped[int | None] = mapped_column(Integer)
    warehouse_location: Mapped[str | None] = mapped_column(String(200))
    lead_time_days: Mapped[int | None] = mapped_column(Integer)
    minimum_order_quantity: Mapped[int | None] = mapped_column(Integer)
    order_multiple: Mapped[int | None] = mapped_column(Integer)
    checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

class PricingHistory(Base):
    __tablename__ = "pricing_history"
    id: Mapped[int] = mapped_column(primary_key=True)
    supplier_product_id: Mapped[int] = mapped_column(ForeignKey("supplier_products.id"), index=True)
    currency: Mapped[str] = mapped_column(String(3))
    purchase_cost: Mapped[float | None] = mapped_column(Float)
    selling_price: Mapped[float | None] = mapped_column(Float)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

class SupersessionHistory(Base):
    __tablename__ = "supersession_history"
    id: Mapped[int] = mapped_column(primary_key=True)
    old_filter_id: Mapped[int] = mapped_column(ForeignKey("filters.id"), index=True)
    new_filter_id: Mapped[int] = mapped_column(ForeignKey("filters.id"), index=True)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"))
    effective_date: Mapped[str | None] = mapped_column(String(40))
    notes: Mapped[str] = mapped_column(Text, default="")

class DiscontinuedProduct(Base):
    __tablename__ = "discontinued_products"
    id: Mapped[int] = mapped_column(primary_key=True)
    filter_id: Mapped[int] = mapped_column(ForeignKey("filters.id"), unique=True)
    discontinued_at: Mapped[str | None] = mapped_column(String(40))
    replacement_filter_id: Mapped[int | None] = mapped_column(ForeignKey("filters.id"))
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"))
    notes: Mapped[str] = mapped_column(Text, default="")

class CustomerSubmission(Base):
    __tablename__ = "customer_submissions"
    id: Mapped[int] = mapped_column(primary_key=True)
    submission_type: Mapped[str] = mapped_column(String(40), default="part_lookup")
    part_number: Mapped[str | None] = mapped_column(String(200), index=True)
    manufacturer: Mapped[str | None] = mapped_column(String(200))
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    contact_email: Mapped[str | None] = mapped_column(String(320))
    status: Mapped[str] = mapped_column(String(40), default="unresolved", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

class PhysicalSample(Base):
    __tablename__ = "physical_samples"
    id: Mapped[int] = mapped_column(primary_key=True)
    filter_id: Mapped[int | None] = mapped_column(ForeignKey("filters.id"), index=True)
    submission_id: Mapped[int | None] = mapped_column(ForeignKey("customer_submissions.id"))
    measurements: Mapped[dict] = mapped_column(JSON, default=dict)
    inspection_notes: Mapped[str] = mapped_column(Text, default="")
    inspected_by: Mapped[str | None] = mapped_column(String(200))
    inspected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

class ProductImage(Base):
    __tablename__ = "product_images"
    id: Mapped[int] = mapped_column(primary_key=True)
    filter_id: Mapped[int | None] = mapped_column(ForeignKey("filters.id"), index=True)
    submission_id: Mapped[int | None] = mapped_column(ForeignKey("customer_submissions.id"))
    storage_uri: Mapped[str] = mapped_column(String(1500))
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"))
    rights_status: Mapped[str] = mapped_column(String(60), default="unknown")

class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor: Mapped[str | None] = mapped_column(String(200))
    action: Mapped[str] = mapped_column(String(100), index=True)
    entity_type: Mapped[str] = mapped_column(String(100))
    entity_id: Mapped[str] = mapped_column(String(100))
    changes: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
