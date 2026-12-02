"""Extensible, evidence-first equipment and vehicle fitment schema.

These tables describe catalog structure only. Rows are not populated with
applications unless supported by source evidence and reviewed fitment data.
"""
from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from .database import Base


def utcnow():
    return datetime.now(timezone.utc)


class EquipmentCategory(Base):
    __tablename__ = "equipment_categories"
    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("equipment_categories.id"), nullable=True, index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class EquipmentGeneration(Base):
    __tablename__ = "equipment_generations"
    id: Mapped[int] = mapped_column(primary_key=True)
    equipment_model_id: Mapped[int] = mapped_column(ForeignKey("equipment_models.id"), index=True)
    name: Mapped[str | None] = mapped_column(String(200))
    production_start: Mapped[str | None] = mapped_column(String(40))
    production_end: Mapped[str | None] = mapped_column(String(40))
    specifications: Mapped[dict] = mapped_column(JSON, default=dict)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"), nullable=True)


class EngineManufacturer(Base):
    __tablename__ = "engine_manufacturers"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    profile_status: Mapped[str] = mapped_column(String(40), default="registry_only")


class EngineModel(Base):
    __tablename__ = "engine_models"
    __table_args__ = (UniqueConstraint("manufacturer_id", "model_name", "variant"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    manufacturer_id: Mapped[int] = mapped_column(ForeignKey("engine_manufacturers.id"), index=True)
    model_name: Mapped[str] = mapped_column(String(200), index=True)
    variant: Mapped[str | None] = mapped_column(String(200))
    displacement: Mapped[str | None] = mapped_column(String(80))
    fuel_type: Mapped[str | None] = mapped_column(String(80))
    specifications: Mapped[dict] = mapped_column(JSON, default=dict)


class EquipmentConfiguration(Base):
    __tablename__ = "equipment_configurations"
    __table_args__ = (UniqueConstraint("equipment_model_id", "configuration_key"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    equipment_model_id: Mapped[int] = mapped_column(ForeignKey("equipment_models.id"), index=True)
    generation_id: Mapped[int | None] = mapped_column(ForeignKey("equipment_generations.id"), nullable=True)
    configuration_key: Mapped[str] = mapped_column(String(250))
    production_start: Mapped[str | None] = mapped_column(String(40))
    production_end: Mapped[str | None] = mapped_column(String(40))
    engine_model_id: Mapped[int | None] = mapped_column(ForeignKey("engine_models.id"), nullable=True, index=True)
    engine_configuration: Mapped[dict] = mapped_column(JSON, default=dict)
    hydraulic_configuration: Mapped[dict] = mapped_column(JSON, default=dict)
    regional_variation: Mapped[str | None] = mapped_column(String(160))
    factory_options: Mapped[dict] = mapped_column(JSON, default=dict)
    specifications: Mapped[dict] = mapped_column(JSON, default=dict)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(50), default="unverified")


class EquipmentSerialRange(Base):
    __tablename__ = "equipment_serial_ranges"
    id: Mapped[int] = mapped_column(primary_key=True)
    configuration_id: Mapped[int] = mapped_column(ForeignKey("equipment_configurations.id"), index=True)
    serial_start: Mapped[str | None] = mapped_column(String(100), index=True)
    serial_end: Mapped[str | None] = mapped_column(String(100), index=True)
    production_start: Mapped[str | None] = mapped_column(String(40))
    production_end: Mapped[str | None] = mapped_column(String(40))
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"), nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="")


class VehicleConfiguration(Base):
    __tablename__ = "vehicle_configurations"
    __table_args__ = (UniqueConstraint("year", "make", "model", "trim", "engine_model_id", "configuration_key"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    year: Mapped[int] = mapped_column(Integer, index=True)
    make: Mapped[str] = mapped_column(String(120), index=True)
    model: Mapped[str] = mapped_column(String(160), index=True)
    trim: Mapped[str | None] = mapped_column(String(160))
    engine_model_id: Mapped[int | None] = mapped_column(ForeignKey("engine_models.id"), nullable=True, index=True)
    engine_configuration: Mapped[dict] = mapped_column(JSON, default=dict)
    fuel_type: Mapped[str | None] = mapped_column(String(80))
    drivetrain: Mapped[str | None] = mapped_column(String(80))
    transmission: Mapped[str | None] = mapped_column(String(120))
    production_date_start: Mapped[str | None] = mapped_column(String(40))
    production_date_end: Mapped[str | None] = mapped_column(String(40))
    chassis_configuration: Mapped[str | None] = mapped_column(String(160))
    configuration_key: Mapped[str] = mapped_column(String(250), default="")
    vin_data_source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"), nullable=True)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(50), default="unverified")


class EquipmentFitment(Base):
    __tablename__ = "equipment_fitments"
    __table_args__ = (UniqueConstraint("configuration_id", "filter_id", "filter_function"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    configuration_id: Mapped[int] = mapped_column(ForeignKey("equipment_configurations.id"), index=True)
    filter_id: Mapped[int] = mapped_column(ForeignKey("filters.id"), index=True)
    filter_function: Mapped[str] = mapped_column(String(160), index=True)
    classification: Mapped[str] = mapped_column(String(60), default="unverified_candidate", index=True)
    verification_status: Mapped[str] = mapped_column(String(40), default="unverified", index=True)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"), nullable=True)
    source_document_id: Mapped[int | None] = mapped_column(ForeignKey("technical_documents.id"), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(1500))
    source_title: Mapped[str | None] = mapped_column(String(300))
    source_page: Mapped[str | None] = mapped_column(String(100))
    source_revision: Mapped[str | None] = mapped_column(String(80))
    notes: Mapped[str] = mapped_column(Text, default="")
    reviewed_by: Mapped[str | None] = mapped_column(String(200))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class VehicleFitment(Base):
    __tablename__ = "vehicle_fitments"
    __table_args__ = (UniqueConstraint("vehicle_configuration_id", "filter_id", "filter_function"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    vehicle_configuration_id: Mapped[int] = mapped_column(ForeignKey("vehicle_configurations.id"), index=True)
    filter_id: Mapped[int] = mapped_column(ForeignKey("filters.id"), index=True)
    filter_function: Mapped[str] = mapped_column(String(160), index=True)
    classification: Mapped[str] = mapped_column(String(60), default="unverified_candidate", index=True)
    verification_status: Mapped[str] = mapped_column(String(40), default="unverified", index=True)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"), nullable=True)
    source_document_id: Mapped[int | None] = mapped_column(ForeignKey("technical_documents.id"), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(1500))
    source_title: Mapped[str | None] = mapped_column(String(300))
    source_page: Mapped[str | None] = mapped_column(String(100))
    source_revision: Mapped[str | None] = mapped_column(String(80))
    notes: Mapped[str] = mapped_column(Text, default="")
    reviewed_by: Mapped[str | None] = mapped_column(String(200))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class EquipmentMaintenanceSchedule(Base):
    __tablename__ = "equipment_maintenance_schedules"
    id: Mapped[int] = mapped_column(primary_key=True)
    configuration_id: Mapped[int | None] = mapped_column(ForeignKey("equipment_configurations.id"), nullable=True, index=True)
    vehicle_configuration_id: Mapped[int | None] = mapped_column(ForeignKey("vehicle_configurations.id"), nullable=True, index=True)
    interval_label: Mapped[str] = mapped_column(String(120))
    interval_hours: Mapped[int | None] = mapped_column(Integer)
    interval_miles: Mapped[int | None] = mapped_column(Integer)
    interval_months: Mapped[int | None] = mapped_column(Integer)
    tasks: Mapped[list] = mapped_column(JSON, default=list)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"), nullable=True)
    source_document_id: Mapped[int | None] = mapped_column(ForeignKey("technical_documents.id"), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(40), default="unverified")


class MaintenanceKit(Base):
    __tablename__ = "maintenance_kits"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    configuration_id: Mapped[int | None] = mapped_column(ForeignKey("equipment_configurations.id"), nullable=True, index=True)
    vehicle_configuration_id: Mapped[int | None] = mapped_column(ForeignKey("vehicle_configurations.id"), nullable=True, index=True)
    schedule_id: Mapped[int | None] = mapped_column(ForeignKey("equipment_maintenance_schedules.id"), nullable=True)
    kit_type: Mapped[str] = mapped_column(String(80), index=True)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(40), default="unverified")


class MaintenanceKitComponent(Base):
    __tablename__ = "maintenance_kit_components"
    __table_args__ = (UniqueConstraint("kit_id", "filter_id", "quantity"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    kit_id: Mapped[int] = mapped_column(ForeignKey("maintenance_kits.id"), index=True)
    filter_id: Mapped[int] = mapped_column(ForeignKey("filters.id"), index=True)
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    filter_function: Mapped[str] = mapped_column(String(160))


class CustomerFleet(Base):
    __tablename__ = "customer_fleets"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_key: Mapped[str] = mapped_column(String(200), index=True)
    name: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CustomerEquipment(Base):
    __tablename__ = "customer_equipment"
    id: Mapped[int] = mapped_column(primary_key=True)
    fleet_id: Mapped[int | None] = mapped_column(ForeignKey("customer_fleets.id"), nullable=True, index=True)
    customer_key: Mapped[str] = mapped_column(String(200), index=True)
    nickname: Mapped[str | None] = mapped_column(String(200))
    configuration_id: Mapped[int | None] = mapped_column(ForeignKey("equipment_configurations.id"), nullable=True)
    vehicle_configuration_id: Mapped[int | None] = mapped_column(ForeignKey("vehicle_configurations.id"), nullable=True)
    serial_number: Mapped[str | None] = mapped_column(String(120))
    vin: Mapped[str | None] = mapped_column(String(80))
    operating_hours: Mapped[float | None] = mapped_column(Float)
    mileage: Mapped[float | None] = mapped_column(Float)
    last_service_date: Mapped[str | None] = mapped_column(String(40))
    last_filter_replacement_date: Mapped[str | None] = mapped_column(String(40))
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class EquipmentMaintenanceRecord(Base):
    __tablename__ = "equipment_maintenance_records"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_equipment_id: Mapped[int] = mapped_column(ForeignKey("customer_equipment.id"), index=True)
    service_date: Mapped[str | None] = mapped_column(String(40))
    operating_hours: Mapped[float | None] = mapped_column(Float)
    mileage: Mapped[float | None] = mapped_column(Float)
    filter_ids: Mapped[list] = mapped_column(JSON, default=list)
    notes: Mapped[str] = mapped_column(Text, default="")
    source_reference: Mapped[str | None] = mapped_column(String(500))
