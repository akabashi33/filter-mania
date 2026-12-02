import os
from datetime import datetime, timezone
from typing import Any
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from .case_study import seed_case_study_records
from .database import Base, engine, get_db
from .matching import compare_specs, normalize_part_number
from .models import (AuditLog, CrossReference, CustomerSubmission, DataSource,
                     EquipmentApplication, EquipmentManufacturer, EquipmentModel,
                     FilterApplication, FilterPartNumber, FilterProduct, Manufacturer,
                     ManufacturerBrand, ProductCategory)
from .seed import seed_database

app = FastAPI(title="Filter Mania", version="0.2.0", description="Evidence-first industrial filter research and compatibility database")
Base.metadata.create_all(bind=engine)
with next(get_db()) as startup_db:
    seed_database(startup_db)
    seed_case_study_records(startup_db)
app.mount("/static", StaticFiles(directory="app/static"), name="static")

class LookupSubmission(BaseModel):
    part_number: str = Field(min_length=1, max_length=200)
    manufacturer: str | None = Field(default=None, max_length=200)
    details: dict[str, Any] = Field(default_factory=dict)
    contact_email: str | None = Field(default=None, max_length=320)
class SourceCreate(BaseModel):
    owner: str
    source_type: str
    url: str | None = None
    access_method: str = "manual"
    rights_status: str = "unknown"
    commercial_reuse_permitted: bool | None = None
    reliability: str = "unassessed"
    notes: str = ""
class ProductCreate(BaseModel):
    manufacturer: str
    part_number: str
    category: str
    family: str | None = None
    specifications: dict[str, Any] = Field(default_factory=dict)
    lifecycle_status: str = "unknown"
class CrossReferenceCreate(BaseModel):
    original_part_number: str
    original_manufacturer: str
    replacement_part_number: str
    replacement_manufacturer: str
    category: str
    classification: str = "candidate"
    source_id: int | None = None
    source_url: str | None = None
    notes: str = ""
class ReviewAction(BaseModel):
    action: str
    reviewer: str
    comments: str = ""

CLASSIFICATION_LABELS = {"manufacturer_documented", "technically_verified", "conditional", "candidate", "rejected"}

def admin_guard(x_admin_token: str | None = Header(default=None)):
    expected = os.getenv("ADMIN_API_TOKEN")
    if not expected or x_admin_token != expected:
        raise HTTPException(status_code=401, detail="Admin authorization required")

def part_record(db: Session, part: FilterPartNumber):
    product = db.get(FilterProduct, part.filter_id)
    manufacturer = db.get(Manufacturer, product.manufacturer_id) if product else None
    category = db.get(ProductCategory, product.category_id) if product else None
    return {"filter_id": product.id, "manufacturer": manufacturer.official_name,
            "part_number": part.original_value, "category": category.slug,
            "category_name": category.name, "family_id": product.family_id,
            "description": product.canonical_name,
            "specifications": product.specifications or {}, "lifecycle_status": product.lifecycle_status}

def _manufacturer_matches(db: Session, q: str):
    ids = set(db.scalars(select(Manufacturer.id).where(Manufacturer.official_name.ilike(f"%{q}%"))).all())
    ids.update(db.scalars(select(ManufacturerBrand.manufacturer_id).where(ManufacturerBrand.name.ilike(f"%{q}%"))).all())
    return ids

def _relationship_payload(db: Session, product_id: int):
    refs = db.scalars(select(CrossReference).where(or_(CrossReference.from_filter_id == product_id,
                                                        CrossReference.to_filter_id == product_id))).all()
    result = []
    for r in refs:
        other_id = r.to_filter_id if r.from_filter_id == product_id else r.from_filter_id
        other = db.get(FilterProduct, other_id)
        numbers = db.scalars(select(FilterPartNumber).where(FilterPartNumber.filter_id == other_id)).all()
        result.append({"classification": r.classification, "verification_status": r.verification_status,
                       "direction": "replacement listed for original" if r.from_filter_id == product_id else "reverse cross-reference",
                       "product": {"filter_id": other_id, "manufacturer": db.get(Manufacturer, other.manufacturer_id).official_name,
                                   "part_numbers": [n.original_value for n in numbers]},
                       "source_url": r.source_url, "source_document_id": r.source_document_id,
                       "technical_comparison": r.technical_comparison, "notes": r.notes})
    return result

def save_audit(db, action, entity_type, entity_id, changes):
    db.add(AuditLog(actor="api", action=action, entity_type=entity_type, entity_id=str(entity_id), changes=changes))

@app.get("/", include_in_schema=False)
def home(): return FileResponse("app/static/index.html")
@app.get("/health")
def health(): return {"status": "ok", "service": "filter-mania", "database": "connected"}
@app.get("/api/categories")
def categories(db: Session = Depends(get_db)):
    return [{"slug": r.slug, "name": r.name} for r in db.scalars(select(ProductCategory).order_by(ProductCategory.name)).all()]
@app.get("/api/manufacturers")
def manufacturers(q: str | None = None, limit: int = Query(100, ge=1, le=500), db: Session = Depends(get_db)):
    stmt = select(Manufacturer).order_by(Manufacturer.official_name)
    if q:
        ids = _manufacturer_matches(db, q)
        stmt = stmt.where(Manufacturer.id.in_(ids)) if ids else stmt.where(Manufacturer.id == -1)
    return [{"id": m.id, "name": m.official_name, "website": m.website, "country": m.country,
             "categories": m.product_categories, "acquisition_permissions": m.acquisition_permissions}
            for m in db.scalars(stmt.limit(limit)).all()]

@app.get("/api/search")
def search(q: str = Query(min_length=1, max_length=200), manufacturer: str | None = None,
           category: str | None = None, db: Session = Depends(get_db)):
    normalized = normalize_part_number(q)
    part_stmt = select(FilterPartNumber).join(FilterProduct, FilterProduct.id == FilterPartNumber.filter_id).join(
        Manufacturer, Manufacturer.id == FilterPartNumber.manufacturer_id).join(ProductCategory, ProductCategory.id == FilterProduct.category_id)
    clauses = [FilterPartNumber.original_value.ilike(f"%{q}%")]
    if normalized:
        clauses.append(FilterPartNumber.normalized_value.ilike(f"%{normalized}%"))
    manufacturer_ids = _manufacturer_matches(db, q)
    if manufacturer_ids:
        clauses.append(FilterPartNumber.manufacturer_id.in_(manufacturer_ids))
    if manufacturer:
        ids = _manufacturer_matches(db, manufacturer)
        clauses.append(FilterPartNumber.manufacturer_id.in_(ids) if ids else Manufacturer.official_name.ilike(f"%{manufacturer}%"))
    if category:
        clauses.append(ProductCategory.slug == category)
    parts = db.scalars(part_stmt.where(or_(*clauses)).limit(100)).all()
    results = []
    seen = set()
    for part in parts:
        record = part_record(db, part)
        # If searching an alias number, include all part numbers attached to that product.
        record["part_numbers"] = [n.original_value for n in db.scalars(select(FilterPartNumber).where(FilterPartNumber.filter_id == part.filter_id)).all()]
        record["cross_references"] = _relationship_payload(db, part.filter_id)
        if part.filter_id not in seen:
            results.append(record); seen.add(part.filter_id)
    # Model/equipment searches are separate, explicitly source-qualified application leads.
    equipment_leads = []
    model_rows = db.execute(select(EquipmentModel, EquipmentManufacturer, EquipmentApplication, FilterApplication, FilterProduct)
        .join(EquipmentManufacturer, EquipmentManufacturer.id == EquipmentModel.manufacturer_id)
        .join(EquipmentApplication, EquipmentApplication.equipment_model_id == EquipmentModel.id)
        .join(FilterApplication, FilterApplication.equipment_application_id == EquipmentApplication.id)
        .join(FilterProduct, FilterProduct.id == FilterApplication.filter_id)
        .where(or_(EquipmentModel.model_name.ilike(f"%{q}%"), EquipmentManufacturer.name.ilike(f"%{q}%")))).all()
    for model, maker, application, link, product in model_rows:
        if category and product.category_id != db.scalar(select(ProductCategory.id).where(ProductCategory.slug == category)):
            continue
        numbers = db.scalars(select(FilterPartNumber).where(FilterPartNumber.filter_id == product.id)).all()
        equipment_leads.append({"equipment": f"{maker.name} {model.model_name}",
                                "years": [model.model_year_start, model.model_year_end],
                                "product": {"filter_id": product.id, "manufacturer": db.get(Manufacturer, product.manufacturer_id).official_name,
                                            "part_numbers": [n.original_value for n in numbers]},
                                "application": application.system_name, "verification_status": link.verification_status,
                                "source_url": db.get(DataSource, link.source_id).url if link.source_id and db.get(DataSource, link.source_id) else None,
                                "notes": link.notes})
    # Community-submitted part leads are discoverable, but are not promoted to products.
    submissions = db.scalars(select(CustomerSubmission).where(CustomerSubmission.submission_type == "community_part_lead")).all()
    community_leads = []
    for lead in submissions:
        text = " ".join([lead.part_number or "", str(lead.details or {}), lead.manufacturer or ""])
        if q.casefold() in text.casefold() or (normalized and normalized in normalize_part_number(text)):
            community_leads.append({"part_number": lead.part_number, "record_type": "unverified community lead",
                                    "details": lead.details, "status": lead.status,
                                    "source": "Reddit discussion reported by user; exact URL not supplied"})
    if not results and not equipment_leads and not community_leads:
        db.add(CustomerSubmission(submission_type="part_lookup", part_number=q, manufacturer=manufacturer,
                                  details={"category": category} if category else {})); db.commit()
    return {"query": q, "normalized_query": normalized, "results": results,
            "equipment_leads": equipment_leads, "community_leads": community_leads,
            "unmatched": not (results or equipment_leads or community_leads),
            "message": "No catalog record found; lookup was added to the research queue." if not (results or equipment_leads or community_leads) else None}

@app.post("/api/lookups/bulk")
def bulk_lookup(payload: dict[str, Any], db: Session = Depends(get_db)):
    numbers = payload.get("part_numbers", [])
    if not isinstance(numbers, list) or not numbers or len(numbers) > 500 or any(not isinstance(n, str) or not n.strip() for n in numbers):
        raise HTTPException(status_code=422, detail="Provide 1–500 non-empty part_numbers strings.")
    output = []
    for number in numbers:
        normalized = normalize_part_number(number)
        parts = db.scalars(select(FilterPartNumber).where(or_(FilterPartNumber.original_value.ilike(number), FilterPartNumber.normalized_value == normalized)).limit(20)).all()
        output.append({"input": number, "matches": [{**part_record(db,p), "cross_references": _relationship_payload(db,p.filter_id)} for p in parts], "unmatched": not parts})
        if not parts: db.add(CustomerSubmission(submission_type="bulk_lookup", part_number=number, details={"batch": True}))
    db.commit()
    return {"count": len(output), "results": output}

@app.post("/api/submissions")
def submit_lookup(payload: LookupSubmission, db: Session = Depends(get_db)):
    row = CustomerSubmission(submission_type="part_lookup", part_number=payload.part_number, manufacturer=payload.manufacturer,
                             details=payload.details, contact_email=payload.contact_email)
    db.add(row); db.commit(); db.refresh(row)
    return {"id": row.id, "status": row.status, "message": "Submission received for research; it is not a compatibility determination."}

@app.post("/api/admin/products", dependencies=[Depends(admin_guard)])
def create_product(payload: ProductCreate, db: Session = Depends(get_db)):
    manufacturer = db.scalar(select(Manufacturer).where(Manufacturer.official_name.ilike(payload.manufacturer)))
    category = db.scalar(select(ProductCategory).where(ProductCategory.slug == payload.category))
    if not manufacturer or not category: raise HTTPException(status_code=404, detail="Manufacturer or category not found in registry.")
    normalized = normalize_part_number(payload.part_number)
    if db.scalar(select(FilterPartNumber).where(FilterPartNumber.manufacturer_id == manufacturer.id, FilterPartNumber.normalized_value == normalized)):
        raise HTTPException(status_code=409, detail="Part number already exists for this manufacturer.")
    product = FilterProduct(manufacturer_id=manufacturer.id, category_id=category.id, specifications=payload.specifications, lifecycle_status=payload.lifecycle_status)
    db.add(product); db.flush()
    db.add(FilterPartNumber(filter_id=product.id, manufacturer_id=manufacturer.id, original_value=payload.part_number, normalized_value=normalized))
    save_audit(db, "create", "filter", product.id, {"manufacturer": manufacturer.official_name, "part_number": payload.part_number})
    db.commit(); return {"filter_id": product.id, "part_number": payload.part_number, "status": "created"}
@app.post("/api/admin/sources", dependencies=[Depends(admin_guard)])
def create_source(payload: SourceCreate, db: Session = Depends(get_db)):
    source = DataSource(**payload.model_dump()); db.add(source); db.flush()
    save_audit(db, "create", "data_source", source.id, {"owner": source.owner, "url": source.url, "rights_status": source.rights_status})
    db.commit(); db.refresh(source); return {"id": source.id, "owner": source.owner, "rights_status": source.rights_status}
@app.post("/api/admin/cross-references", dependencies=[Depends(admin_guard)])
def create_cross_reference(payload: CrossReferenceCreate, db: Session = Depends(get_db)):
    if payload.classification not in CLASSIFICATION_LABELS: raise HTTPException(status_code=422, detail="Unknown compatibility classification.")
    category = db.scalar(select(ProductCategory).where(ProductCategory.slug == payload.category))
    if not category: raise HTTPException(status_code=404, detail="Category not found.")
    def lookup(name, number):
        ids = _manufacturer_matches(db, name)
        p = db.scalar(select(FilterPartNumber).where(FilterPartNumber.manufacturer_id.in_(ids), FilterPartNumber.normalized_value == normalize_part_number(number))) if ids else None
        return p
    original, replacement = lookup(payload.original_manufacturer, payload.original_part_number), lookup(payload.replacement_manufacturer, payload.replacement_part_number)
    if not original or not replacement: raise HTTPException(status_code=404, detail="Both filter records must exist before linking them.")
    if payload.classification in {"manufacturer_documented", "technically_verified"}:
        raise HTTPException(status_code=403, detail="Verified classifications require evidence and the review workflow.")
    source_url = payload.source_url
    if payload.source_id:
        source = db.get(DataSource, payload.source_id)
        if not source: raise HTTPException(status_code=404, detail="Source not found.")
        source_url = source_url or source.url
    ref = CrossReference(from_filter_id=original.filter_id, to_filter_id=replacement.filter_id,
                         classification=payload.classification, verification_status="unverified",
                         source_id=payload.source_id, source_url=source_url, notes=payload.notes,
                         technical_comparison={"status":"not_assessed"})
    db.add(ref); db.flush(); save_audit(db,"create","cross_reference",ref.id,{"classification":ref.classification,"source_url":source_url}); db.commit()
    return {"id":ref.id,"classification":ref.classification,"verification_status":ref.verification_status}
@app.get("/api/admin/review-queue", dependencies=[Depends(admin_guard)])
def review_queue(db: Session = Depends(get_db)):
    rows = db.scalars(select(CrossReference).where(CrossReference.verification_status != "verified").order_by(CrossReference.id)).all()
    return [{"id":r.id,"from_filter_id":r.from_filter_id,"to_filter_id":r.to_filter_id,"classification":r.classification,"source_url":r.source_url,"notes":r.notes} for r in rows]
@app.post("/api/admin/review-queue/{reference_id}", dependencies=[Depends(admin_guard)])
def review_reference(reference_id: int, payload: ReviewAction, db: Session = Depends(get_db)):
    ref = db.get(CrossReference, reference_id)
    if not ref: raise HTTPException(status_code=404, detail="Cross-reference not found.")
    allowed = {"approve_candidate","mark_conditional","reject","request_evidence","verify_documented","verify_equivalent"}
    if payload.action not in allowed: raise HTTPException(status_code=422, detail="Unsupported review action.")
    if payload.action == "approve_candidate": ref.classification = "candidate"
    elif payload.action == "mark_conditional": ref.classification = "conditional"
    elif payload.action == "reject": ref.classification = "rejected"
    elif payload.action == "verify_documented":
        if not ref.source_url and not ref.source_document_id: raise HTTPException(status_code=422, detail="Documented interchange requires a source.")
        ref.classification = "manufacturer_documented"; ref.verification_status = "verified"
    elif payload.action == "verify_equivalent":
        if not ref.technical_comparison or ref.technical_comparison.get("status") != "reviewed": raise HTTPException(status_code=422, detail="Reviewed technical comparison required.")
        ref.classification = "technically_verified"; ref.verification_status = "verified"
    else: ref.verification_status = "needs_evidence"
    ref.reviewer=payload.reviewer; ref.reviewed_at=datetime.now(timezone.utc)
    db.add(AuditLog(actor=payload.reviewer,action=payload.action,entity_type="cross_reference",entity_id=str(ref.id),changes={"classification":ref.classification,"comments":payload.comments}))
    db.commit(); return {"id":ref.id,"classification":ref.classification,"verification_status":ref.verification_status}
@app.get("/api/admin/dashboard", dependencies=[Depends(admin_guard)])
def dashboard(db: Session = Depends(get_db)):
    count=lambda model: db.scalar(select(func.count()).select_from(model)) or 0
    return {"registered_manufacturers":count(Manufacturer),"manufacturers_with_products":db.scalar(select(func.count(func.distinct(FilterProduct.manufacturer_id))) ) or 0,
            "products":db.scalar(select(func.count(func.distinct(FilterProduct.id)))) or 0,
            "part_numbers":count(FilterPartNumber),"cross_references":count(CrossReference),
            "cross_references_by_classification":{c:db.scalar(select(func.count()).select_from(CrossReference).where(CrossReference.classification==c)) or 0 for c in sorted(CLASSIFICATION_LABELS)},
            "verified_relationships":db.scalar(select(func.count()).select_from(CrossReference).where(CrossReference.verification_status=="verified")) or 0,
            "unresolved_submissions":db.scalar(select(func.count()).select_from(CustomerSubmission).where(CustomerSubmission.status=="unresolved")) or 0,
            "evidence_note":"Seeded case-study entries reflect user-supplied claims; cited page content has not been independently fetched or validated."}
@app.post("/api/compare")
def compare(payload: dict[str,Any]):
    category=payload.get("category")
    if category not in {"air","oil-lubrication","fuel-diesel","hydraulic","water-process"}: raise HTTPException(status_code=422,detail="Supply a supported category slug.")
    return compare_specs(category,payload.get("original",{}),payload.get("candidate",{}))
