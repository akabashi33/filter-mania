import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from .case_study import seed_case_study_records
from .database import Base, engine, get_db
from .matching import compare_specs, normalize_part_number
from .models import (AuditLog, CrossReference, CustomerSubmission, DataSource, EquipmentApplication,
                     EquipmentManufacturer, EquipmentModel, FilterApplication, FilterPartNumber,
                     FilterProduct, Manufacturer, ManufacturerBrand, ProductCategory, ProductImage,
                     TechnicalDocument)
from .seed import seed_database
from .visual_models import VisualAsset, VisualAssetReview, VisualIdentificationRequest
from .visual_engine import DISCLAIMER, TEMPLATES, compare_products, svg_diagram

app = FastAPI(title="Crossline", version="0.3.0", description="Evidence-first industrial filter research and visual identification")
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
CLASSIFICATIONS={"manufacturer_documented","technically_verified","conditional","candidate","rejected"}

def admin_guard(x_admin_token: str | None = Header(default=None)):
    expected=os.getenv("ADMIN_API_TOKEN")
    if not expected or x_admin_token!=expected: raise HTTPException(401,"Admin authorization required")
def audit(db,action,kind,entity_id,changes):
    db.add(AuditLog(actor="api",action=action,entity_type=kind,entity_id=str(entity_id),changes=changes))
def manufacturer_ids(db,q):
    ids=set(db.scalars(select(Manufacturer.id).where(Manufacturer.official_name.ilike(f"%{q}%")).all())
    ids.update(db.scalars(select(ManufacturerBrand.manufacturer_id).where(ManufacturerBrand.name.ilike(f"%{q}%")).all())
    return ids
def product_payload(db,part):
    product=db.get(FilterProduct,part.filter_id); maker=db.get(Manufacturer,product.manufacturer_id); cat=db.get(ProductCategory,product.category_id)
    nums=db.scalars(select(FilterPartNumber).where(FilterPartNumber.filter_id==product.id)).all()
    return {"filter_id":product.id,"manufacturer":maker.official_name,"part_number":part.original_value,"part_numbers":[n.original_value for n in nums],"category":cat.slug,"category_name":cat.name,"description":product.canonical_name,"specifications":product.specifications or {},"lifecycle_status":product.lifecycle_status}
def relationship_payload(db,pid):
    edges=db.scalars(select(CrossReference).where(or_(CrossReference.from_filter_id==pid,CrossReference.to_filter_id==pid))).all(); out=[]
    for edge in edges:
        other_id=edge.to_filter_id if edge.from_filter_id==pid else edge.from_filter_id; p=db.get(FilterProduct,other_id)
        nums=db.scalars(select(FilterPartNumber).where(FilterPartNumber.filter_id==other_id)).all()
        out.append({"classification":edge.classification,"verification_status":edge.verification_status,"direction":"listed replacement" if edge.from_filter_id==pid else "reverse cross-reference","product":{"filter_id":other_id,"manufacturer":db.get(Manufacturer,p.manufacturer_id).official_name,"part_numbers":[n.original_value for n in nums]},"source_url":edge.source_url,"notes":edge.notes})
    return out

@app.get("/",include_in_schema=False)
def home(): return FileResponse("app/static/index.html")
@app.get("/health")
def health(): return {"status":"ok","service":"crossline","database":"connected"}
@app.get("/api/categories")
def categories(db:Session=Depends(get_db)):
    return [{"slug":c.slug,"name":c.name} for c in db.scalars(select(ProductCategory).order_by(ProductCategory.name)).all()]
@app.get("/api/manufacturers")
def manufacturers(q:str|None=None,limit:int=Query(100,ge=1,le=500),db:Session=Depends(get_db)):
    stmt=select(Manufacturer).order_by(Manufacturer.official_name)
    if q:
        ids=manufacturer_ids(db,q); stmt=stmt.where(Manufacturer.id.in_(ids)) if ids else stmt.where(Manufacturer.id==-1)
    return [{"id":m.id,"name":m.official_name,"website":m.website,"country":m.country,"categories":m.product_categories,"acquisition_permissions":m.acquisition_permissions} for m in db.scalars(stmt.limit(limit)).all()]
@app.get("/api/search")
def search(q:str=Query(min_length=1,max_length=200),manufacturer:str|None=None,category:str|None=None,db:Session=Depends(get_db)):
    norm=normalize_part_number(q); stmt=select(FilterPartNumber).join(FilterProduct,FilterProduct.id==FilterPartNumber.filter_id).join(Manufacturer,Manufacturer.id==FilterPartNumber.manufacturer_id).join(ProductCategory,ProductCategory.id==FilterProduct.category_id)
    clauses=[FilterPartNumber.original_value.ilike(f"%{q}%")]
    if norm: clauses.append(FilterPartNumber.normalized_value.ilike(f"%{norm}%"))
    mids=manufacturer_ids(db,q)
    if mids: clauses.append(FilterPartNumber.manufacturer_id.in_(mids))
    if manufacturer:
        mids=manufacturer_ids(db,manufacturer); clauses.append(FilterPartNumber.manufacturer_id.in_(mids) if mids else Manufacturer.official_name.ilike(f"%{manufacturer}%"))
    if category: clauses.append(ProductCategory.slug==category)
    parts=db.scalars(stmt.where(or_(*clauses)).limit(100)).all(); results=[]; seen=set()
    for part in parts:
        if part.filter_id in seen: continue
        rec=product_payload(db,part); rec["cross_references"]=relationship_payload(db,part.filter_id); seen.add(part.filter_id); results.append(rec)
    equipment=[]
    models=db.execute(select(EquipmentModel,EquipmentManufacturer,EquipmentApplication,FilterApplication,FilterProduct).join(EquipmentManufacturer,EquipmentManufacturer.id==EquipmentModel.manufacturer_id).join(EquipmentApplication,EquipmentApplication.equipment_model_id==EquipmentModel.id).join(FilterApplication,FilterApplication.equipment_application_id==EquipmentApplication.id).join(FilterProduct,FilterProduct.id==FilterApplication.filter_id).where(or_(EquipmentModel.model_name.ilike(f"%{q}%"),EquipmentManufacturer.name.ilike(f"%{q}%")))).all()
    for model,maker,appn,link,product in models:
        nums=db.scalars(select(FilterPartNumber).where(FilterPartNumber.filter_id==product.id)).all()
        equipment.append({"equipment":f"{maker.name} {model.model_name}","years":[model.model_year_start,model.model_year_end],"product":{"filter_id":product.id,"manufacturer":db.get(Manufacturer,product.manufacturer_id).official_name,"part_numbers":[n.original_value for n in nums]},"application":appn.system_name,"verification_status":link.verification_status,"notes":link.notes})
    community=[]
    for lead in db.scalars(select(CustomerSubmission).where(CustomerSubmission.submission_type=="community_part_lead")).all():
        text=f"{lead.part_number or ''} {lead.details or ''} {lead.manufacturer or ''}"
        if q.casefold() in text.casefold() or (norm and norm in normalize_part_number(text)):
            community.append({"part_number":lead.part_number,"record_type":"unverified community lead","details":lead.details,"source":"User-reported Reddit discussion; exact URL not supplied"})
    if not results and not equipment and not community:
        db.add(CustomerSubmission(submission_type="part_lookup",part_number=q,manufacturer=manufacturer,details={"category":category} if category else {})); db.commit()
    return {"query":q,"normalized_query":norm,"results":results,"equipment_leads":equipment,"community_leads":community,"unmatched":not(results or equipment or community)}
@app.post("/api/lookups/bulk")
def bulk(payload:dict[str,Any],db:Session=Depends(get_db)):
    nums=payload.get("part_numbers",[])
    if not isinstance(nums,list) or not nums or len(nums)>500 or any(not isinstance(n,str) or not n.strip() for n in nums): raise HTTPException(422,"Provide 1–500 non-empty part_numbers strings.")
    out=[]
    for n in nums:
        hits=db.scalars(select(FilterPartNumber).where(or_(FilterPartNumber.original_value.ilike(n),FilterPartNumber.normalized_value==normalize_part_number(n))).limit(20)).all()
        out.append({"input":n,"matches":[{**product_payload(db,p),"cross_references":relationship_payload(db,p.filter_id)} for p in hits],"unmatched":not hits})
    return {"count":len(out),"results":out}
@app.post("/api/submissions")
def submit(payload:LookupSubmission,db:Session=Depends(get_db)):
    row=CustomerSubmission(submission_type="part_lookup",part_number=payload.part_number,manufacturer=payload.manufacturer,details=payload.details,contact_email=payload.contact_email); db.add(row); db.commit(); db.refresh(row)
    return {"id":row.id,"status":row.status,"message":"Submission received for research; not a compatibility determination."}
@app.post("/api/admin/products",dependencies=[Depends(admin_guard)])
def create_product(payload:ProductCreate,db:Session=Depends(get_db)):
    maker=db.scalar(select(Manufacturer).where(Manufacturer.official_name.ilike(payload.manufacturer))); cat=db.scalar(select(ProductCategory).where(ProductCategory.slug==payload.category))
    if not maker or not cat: raise HTTPException(404,"Manufacturer or category not found.")
    norm=normalize_part_number(payload.part_number)
    if db.scalar(select(FilterPartNumber).where(FilterPartNumber.manufacturer_id==maker.id,FilterPartNumber.normalized_value==norm)): raise HTTPException(409,"Part number already exists.")
    p=FilterProduct(manufacturer_id=maker.id,category_id=cat.id,specifications=payload.specifications,lifecycle_status=payload.lifecycle_status); db.add(p); db.flush(); db.add(FilterPartNumber(filter_id=p.id,manufacturer_id=maker.id,original_value=payload.part_number,normalized_value=norm)); audit(db,"create","filter",p.id,{"part_number":payload.part_number}); db.commit(); return {"filter_id":p.id,"status":"created"}
@app.post("/api/admin/sources",dependencies=[Depends(admin_guard)])
def source(payload:SourceCreate,db:Session=Depends(get_db)):
    row=DataSource(**payload.model_dump()); db.add(row); db.flush(); audit(db,"create","source",row.id,{"url":row.url}); db.commit(); return {"id":row.id}
@app.post("/api/admin/cross-references",dependencies=[Depends(admin_guard)])
def create_ref(payload:CrossReferenceCreate,db:Session=Depends(get_db)):
    if payload.classification not in CLASSIFICATIONS or payload.classification in {"manufacturer_documented","technically_verified"}: raise HTTPException(422,"Only unverified classifications may be added directly.")
    def lookup(m,n):
        ids=manufacturer_ids(db,m); return db.scalar(select(FilterPartNumber).where(FilterPartNumber.manufacturer_id.in_(ids),FilterPartNumber.normalized_value==normalize_part_number(n))) if ids else None
    a,b=lookup(payload.original_manufacturer,payload.original_part_number),lookup(payload.replacement_manufacturer,payload.replacement_part_number)
    if not a or not b: raise HTTPException(404,"Both filter records must exist.")
    row=CrossReference(from_filter_id=a.filter_id,to_filter_id=b.filter_id,classification=payload.classification,verification_status="unverified",source_id=payload.source_id,source_url=payload.source_url,notes=payload.notes,technical_comparison={"status":"not_assessed"}); db.add(row); db.flush(); audit(db,"create","cross_reference",row.id,{}); db.commit(); return {"id":row.id,"verification_status":row.verification_status}
@app.get("/api/admin/review-queue",dependencies=[Depends(admin_guard)])
def review_queue(db:Session=Depends(get_db)):
    return [{"id":r.id,"from_filter_id":r.from_filter_id,"to_filter_id":r.to_filter_id,"classification":r.classification,"source_url":r.source_url,"notes":r.notes} for r in db.scalars(select(CrossReference).where(CrossReference.verification_status!="verified")).all()]
@app.post("/api/admin/review-queue/{rid}",dependencies=[Depends(admin_guard)])
def review(rid:int,payload:ReviewAction,db:Session=Depends(get_db)):
    row=db.get(CrossReference,rid)
    if not row: raise HTTPException(404,"Cross-reference not found.")
    if payload.action=="verify_documented" and (not row.source_url and not row.source_document_id): raise HTTPException(422,"Documented interchange requires a source.")
    if payload.action=="verify_equivalent" and (row.technical_comparison or {}).get("status")!="reviewed": raise HTTPException(422,"Reviewed technical comparison required.")
    actions={"approve_candidate":"candidate","mark_conditional":"conditional","reject":"rejected","verify_documented":"manufacturer_documented","verify_equivalent":"technically_verified","request_evidence":row.classification}
    if payload.action not in actions: raise HTTPException(422,"Unsupported review action.")
    row.classification=actions[payload.action]; row.verification_status="verified" if payload.action.startswith("verify_") else "needs_evidence" if payload.action=="request_evidence" else "unverified"; row.reviewer=payload.reviewer; row.reviewed_at=datetime.now(timezone.utc); db.add(row); audit(db,payload.action,"cross_reference",rid,{"comments":payload.comments}); db.commit(); return {"id":rid,"classification":row.classification,"verification_status":row.verification_status}
@app.get("/api/admin/dashboard",dependencies=[Depends(admin_guard)])
def dashboard(db:Session=Depends(get_db)):
    cnt=lambda model:db.scalar(select(func.count()).select_from(model)) or 0
    return {"registered_manufacturers":cnt(Manufacturer),"manufacturers_with_products":db.scalar(select(func.count(func.distinct(FilterProduct.manufacturer_id))) or 0,"products":cnt(FilterProduct),"part_numbers":cnt(FilterPartNumber),"cross_references":cnt(CrossReference),"verified_relationships":db.scalar(select(func.count()).select_from(CrossReference).where(CrossReference.verification_status=="verified")) or 0}
@app.post("/api/compare")
def compare(payload:dict[str,Any]):
    category=payload.get("category")
    if category not in {"air","oil-lubrication","fuel-diesel","hydraulic","water-process"}: raise HTTPException(422,"Supply a supported category slug.")
    return compare_specs(category,payload.get("original",{}),payload.get("candidate",{}))

@app.get("/api/products/{filter_id}/visual-assets")
def visual_assets(filter_id:int,db:Session=Depends(get_db)):
    if not db.get(FilterProduct,filter_id): raise HTTPException(404,"Product not found.")
    assets=db.scalars(select(VisualAsset).where(VisualAsset.filter_id==filter_id).order_by(VisualAsset.id)).all()
    # Only verified assets are eligible for display. Unverified submissions remain moderation-only.
    return {"filter_id":filter_id,"assets":[{"id":a.id,"type":a.asset_type,"source_url":a.source_url,"page":a.source_page,"verification_status":a.verification_status,"association_type":a.association_type,"rights_status":a.rights_status,"attribution":a.attribution,"storage_uri":a.storage_uri,"drawing_number":a.drawing_number,"revision_date":a.revision_date} for a in assets if a.verification_status=="verified" and a.rights_status in {"permitted","licensed","owned"}],"photograph_status":"Verified product photograph unavailable" if not any(a.asset_type=="photograph" and a.verification_status=="verified" and a.rights_status in {"permitted","licensed","owned"} for a in assets) else "verified photo available"}
@app.get("/api/products/{filter_id}/dimensional-schematic.svg")
def dimensional_schematic(filter_id:int,units:str="metric",db:Session=Depends(get_db)):
    product=db.get(FilterProduct,filter_id)
    if not product: raise HTTPException(404,"Product not found.")
    if units not in {"metric","imperial"}: raise HTTPException(422,"units must be metric or imperial")
    maker=db.get(Manufacturer,product.manufacturer_id); parts=db.scalars(select(FilterPartNumber).where(FilterPartNumber.filter_id==filter_id)).all()
    svg=svg_diagram(db.get(ProductCategory,product.category_id).slug,"cylindrical-cartridge",product.specifications or {},units,f"{maker.official_name} {' / '.join(p.original_value for p in parts)}")
    return Response(svg,media_type="image/svg+xml")
@app.get("/api/measurement-guide/{category}/{template}.svg")
def measurement_guide(category:str,template:str,units:str="metric"):
    if category not in TEMPLATES or template not in TEMPLATES[category]: raise HTTPException(404,"Unknown measurement template.")
    if units not in {"metric","imperial"}: raise HTTPException(422,"units must be metric or imperial")
    return Response(svg_diagram(category,template,{},units),media_type="image/svg+xml")
@app.post("/api/visual/compare")
def visual_compare(payload:dict[str,Any],db:Session=Depends(get_db)):
    ids=payload.get("filter_ids")
    if not isinstance(ids,list) or not 2<=len(ids)<=4: raise HTTPException(422,"Supply 2–4 filter_ids.")
    products=[]
    for pid in ids:
        p=db.get(FilterProduct,pid)
        if not p: raise HTTPException(404,f"Product {pid} not found.")
        maker=db.get(Manufacturer,p.manufacturer_id); nums=db.scalars(select(FilterPartNumber).where(FilterPartNumber.filter_id==pid)).all()
        verified=db.scalars(select(VisualAsset).where(VisualAsset.filter_id==pid,VisualAsset.asset_type=="photograph",VisualAsset.verification_status=="verified",VisualAsset.rights_status.in_(["permitted","licensed","owned"]))).all()
        products.append({"filter_id":pid,"manufacturer":maker.official_name,"part_numbers":[n.original_value for n in nums],"specifications":p.specifications or {},"photographs":[a.storage_uri for a in verified]})
    return compare_products(products)
@app.post("/api/visual/identify")
async def visual_identify(images:list[UploadFile]=File(default=[]),manual_inputs:str=Form(default="{}"),contact_email:str|None=Form(default=None),db:Session=Depends(get_db)):
    import json,hashlib
    try: fields=json.loads(manual_inputs)
    except (ValueError,TypeError): raise HTTPException(422,"manual_inputs must be valid JSON")
    if not isinstance(fields,dict): raise HTTPException(422,"manual_inputs must be a JSON object")
    if len(images)>10: raise HTTPException(422,"Maximum 10 images")
    # Safe metadata-only intake: files are not retained or served until storage/retention policy is configured.
    image_meta=[]
    for image in images:
        if image.content_type not in {"image/jpeg","image/png","image/webp"}: raise HTTPException(415,"Images must be JPEG, PNG or WebP")
        data=await image.read(8*1024*1024+1)
        if len(data)>8*1024*1024: raise HTTPException(413,"Each image must be 8 MB or smaller")
        image_meta.append({"filename":image.filename,"content_type":image.content_type,"sha256":hashlib.sha256(data).hexdigest(),"bytes":len(data),"retained":False})
    candidates=[]; pn=fields.get("part_number")
    if isinstance(pn,str) and pn.strip():
        candidates=db.scalars(select(FilterPartNumber).where(FilterPartNumber.normalized_value==normalize_part_number(pn)).limit(20)).all()
    ids=[]
    for p in candidates: ids.append(p.filter_id)
    req=VisualIdentificationRequest(manual_inputs={**fields,"image_metadata":image_meta,"ocr_status":"not_configured","visual_classifier_status":"not_configured"},candidate_filter_ids=ids,contact_email=contact_email,status="needs_human_review"); db.add(req); db.flush()
    db.add(CustomerSubmission(submission_type="visual_identification",part_number=pn,details={"request_id":req.id,"image_count":len(images),"manual_inputs":fields,"candidate_filter_ids":ids},contact_email=contact_email,status="unresolved")); db.commit()
    return {"request_id":req.id,"status":"needs_human_review","images_received":len(images),"image_files_retained":False,"ocr_or_image_recognition":"not configured; no visual claims made","candidates":[product_payload(db,db.get(FilterPartNumber,pid)) for pid in ids for _ in [0] if db.get(FilterPartNumber,pid)],"candidate_explanation":"Candidates are exact typed-part-number matches only. Image similarity, dimensions, and equipment application have not been evaluated.","compatibility_determined":False}
@app.get("/api/admin/visual-dashboard",dependencies=[Depends(admin_guard)])
def visual_dashboard(db:Session=Depends(get_db)):
    all_assets=db.scalars(select(VisualAsset)).all(); products=db.scalar(select(func.count()).select_from(FilterProduct)) or 0
    exact=sum(a.verification_status=="verified" and a.association_type in {"exact_manufacturer_confirmed","exact_authorized_supplier","verified_inventory"} and a.asset_type=="photograph" and a.rights_status in {"permitted","licensed","owned"} for a in all_assets)
    return {"products":products,"exact_verified_photographs":exact,"representative_photographs":sum(a.association_type=="representative_family" and a.verification_status=="verified" for a in all_assets),"original_manufacturer_drawings":sum(a.asset_type=="engineering_drawing" and a.verification_status=="verified" for a in all_assets),"generated_dimensional_schematics":0,"equipment_parts_diagrams":sum(a.asset_type=="equipment_diagram" and a.verification_status=="verified" for a in all_assets),"cad_models":sum(a.asset_type=="cad" and a.verification_status=="verified" for a in all_assets),"products_missing_visual_documentation":max(products-len({a.filter_id for a in all_assets if a.filter_id and a.verification_status=="verified"}),0),"verification_failures":sum(a.verification_status in {"rejected","conflict"} for a in all_assets),"licensing_unknown_or_restricted":sum(a.rights_status not in {"permitted","licensed","owned"} for a in all_assets),"outstanding_ocr_and_vision_dependency":True,"note":"Counts are database-backed, not estimated. Product schematics are generated on demand and are not counted as stored assets."}
