from sqlalchemy import select
from sqlalchemy.orm import Session
from .models import (CrossReference, DataSource, EquipmentApplication, EquipmentManufacturer,
                     EquipmentModel, FilterApplication, FilterPartNumber, FilterProduct,
                     Manufacturer, ManufacturerBrand, ProductCategory, ProductFamily,
                     TechnicalDocument, CustomerSubmission)
from .matching import normalize_part_number
from .seed import TAXONOMY

DONALDSON_GUIDE = "https://afs.donaldson.com/content/dam/donaldson/engine-hydraulics-bulk/catalogs/Hydraulic/North-America/F112100-ENG/Hydraulic-Filtration-Product-Guide.pdf"
SF_SEARCH = "https://www.sf-filter.com/en/cross-reference-list?searchValue=23457-52221"


def _get_or_create_source(db, owner, source_type, url, notes, reliability="unverified"):
    row = db.scalar(select(DataSource).where(DataSource.url == url)) if url else None
    if row:
        return row
    row = DataSource(owner=owner, source_type=source_type, url=url,
                     access_method="user-provided citation; content not independently fetched",
                     rights_status="unknown", commercial_reuse_permitted=None,
                     reliability=reliability, notes=notes)
    db.add(row)
    db.flush()
    return row


def _manufacturer(db, name, categories=None):
    row = db.scalar(select(Manufacturer).where(Manufacturer.official_name == name))
    if row is None:
        row = Manufacturer(official_name=name, product_categories=categories or [], acquisition_permissions="unknown")
        db.add(row)
        db.flush()
    return row


def _product(db, manufacturer_name, part_number, category_slug, *, description=None, family_name=None):
    manufacturer = _manufacturer(db, manufacturer_name)
    category = db.scalar(select(ProductCategory).where(ProductCategory.slug == category_slug))
    if category is None:
        display_name = TAXONOMY[category_slug][0]
        category = ProductCategory(slug=category_slug, name=display_name)
        db.add(category)
        db.flush()
    normalized = normalize_part_number(part_number)
    existing = db.scalar(select(FilterPartNumber).where(
        FilterPartNumber.manufacturer_id == manufacturer.id,
        FilterPartNumber.normalized_value == normalized))
    if existing:
        return db.get(FilterProduct, existing.filter_id), existing
    family = None
    if family_name:
        family = db.scalar(select(ProductFamily).where(ProductFamily.category_id == category.id,
                                                        ProductFamily.name == family_name))
    product = FilterProduct(manufacturer_id=manufacturer.id, category_id=category.id,
                             family_id=family.id if family else None,
                             canonical_name=description, lifecycle_status="unknown",
                             specifications={"description": description} if description else {})
    db.add(product)
    db.flush()
    number = FilterPartNumber(filter_id=product.id, manufacturer_id=manufacturer.id,
                              original_value=part_number, normalized_value=normalized,
                              number_type="manufacturer", is_primary=True)
    db.add(number)
    db.flush()
    return product, number


def _relationship(db, source, original, replacement, classification="candidate", notes=""):
    existing = db.scalar(select(CrossReference).where(
        CrossReference.from_filter_id == original.id,
        CrossReference.to_filter_id == replacement.id,
        CrossReference.classification == classification))
    if existing:
        return existing
    row = CrossReference(from_filter_id=original.id, to_filter_id=replacement.id,
                         classification=classification, verification_status="needs_evidence",
                         source_id=source.id, source_url=source.url,
                         technical_comparison={"status": "not_assessed"}, notes=notes)
    db.add(row)
    return row


def seed_case_study_records(db: Session) -> None:
    """Import only user-supplied case-study assertions, explicitly unverified.

    URLs and page citations are preserved, but have not been independently fetched
    or validated in this seed routine. The source permissions remain unknown.
    """
    donaldson_source = _get_or_create_source(
        db, "Donaldson", "manufacturer_catalog_claim", DONALDSON_GUIDE,
        "User supplied citation: Donaldson Hydraulic Filtration Product Guide, page 155. "
        "Catalog bytes/page content not independently retrieved or checked; cited relationships require review.")
    sf_source = _get_or_create_source(
        db, "SF-Filter", "third_party_cross_reference_claim", SF_SEARCH,
        "User supplied SF-Filter cross-reference lookup URL. Page content not independently retrieved or checked.")
    community_source = _get_or_create_source(
        db, "Reddit community (exact post URL not supplied)", "community_lead", None,
        "User reports a Reddit discussion for the TCM FG20N7 application and 25597-60301 inline return filter. "
        "No post URL, author, or evidence supplied; lead is not compatibility proof.")

    # Donaldson product and six distinct manufacturer-specific candidate products.
    donaldson, _ = _product(db, "Donaldson", "P566660", "hydraulic",
                            description="DT-0110-D-14UM", family_name="hydraulic cartridge")
    _relationship(db, donaldson_source, donaldson,
                  _product(db, "Pall", "HC2206FKS6H", "hydraulic")[0],
                  notes="Cross-reference reported by user from Donaldson guide p.155; guide content not independently verified.")
    _relationship(db, donaldson_source, donaldson,
                  _product(db, "Pall", "HC2206FKS6Z", "hydraulic")[0],
                  notes="Cross-reference reported by user from Donaldson guide p.155; guide content not independently verified.")
    _relationship(db, donaldson_source, donaldson,
                  _product(db, "HYDAC", "0110D010BN4HC", "hydraulic")[0],
                  notes="Cross-reference reported by user from Donaldson guide p.155; guide content not independently verified.")
    _relationship(db, donaldson_source, donaldson,
                  _product(db, "Parker", "PR3087", "hydraulic")[0],
                  notes="Cross-reference reported by user from Donaldson guide p.155; guide content not independently verified.")
    _relationship(db, donaldson_source, donaldson,
                  _product(db, "Schroeder Industries", "SBF-0110D-Z10B", "hydraulic")[0],
                  notes="Cross-reference reported by user from Donaldson guide p.155; guide content not independently verified.")
    _relationship(db, donaldson_source, donaldson,
                  _product(db, "Schroeder Industries", "SBF-0110D-Z10V", "hydraulic")[0],
                  notes="Cross-reference reported by user from Donaldson guide p.155; guide content not independently verified.")
    if db.scalar(select(TechnicalDocument).where(TechnicalDocument.url == DONALDSON_GUIDE,
                                                 TechnicalDocument.page_reference == "155")) is None:
        db.add(TechnicalDocument(filter_id=donaldson.id, source_id=donaldson_source.id,
                                 title="Donaldson Hydraulic Filtration Product Guide",
                                 url=DONALDSON_GUIDE, document_type="product guide",
                                 page_reference="155", rights_status="unknown"))

    # TCM original and the listed SF-Filter / HELI part records are separate products.
    tcm, tcm_number = _product(db, "TCM", "23457-52221", "hydraulic", description="Hydraulic filter")
    if db.scalar(select(FilterPartNumber).where(FilterPartNumber.manufacturer_id == tcm_number.manufacturer_id,
                                                FilterPartNumber.normalized_value == normalize_part_number("2345752221"))) is None:
        db.add(FilterPartNumber(filter_id=tcm.id, manufacturer_id=tcm_number.manufacturer_id,
                                original_value="2345752221", normalized_value=normalize_part_number("2345752221"),
                                number_type="listed original-number alias", is_primary=False))
    _relationship(db, sf_source, tcm, _product(db, "SF-Filter", "HY 9238", "hydraulic")[0],
                  notes="SF-Filter replacement reported by user; third-party listing, not manufacturer-confirmed; page content unverified.")
    heli = _manufacturer(db, "HELI", ["Hydraulic filters"])
    if db.scalar(select(ManufacturerBrand.id).where(ManufacturerBrand.manufacturer_id == heli.id,
                                                   ManufacturerBrand.name == "HELI")) is None:
        db.add(ManufacturerBrand(manufacturer_id=heli.id, name="HELI", alias_type="brand name from user-reported listing"))
    _relationship(db, sf_source, tcm, _product(db, "HELI", "2345752221", "hydraulic")[0],
                  notes="Additional original number/brand reported by user from SF-Filter listing; exact manufacturer attribution needs confirmation.")

    # Equipment model and community-origin application/filter lead.
    equip_maker = db.scalar(select(EquipmentManufacturer).where(EquipmentManufacturer.name == "TCM"))
    if equip_maker is None:
        equip_maker = EquipmentManufacturer(name="TCM")
        db.add(equip_maker)
        db.flush()
    model = db.scalar(select(EquipmentModel).where(EquipmentModel.manufacturer_id == equip_maker.id,
                                                    EquipmentModel.model_name == "FG20N7"))
    if model is None:
        model = EquipmentModel(manufacturer_id=equip_maker.id, model_name="FG20N7",
                               model_year_start=1978, model_year_end=1981)
        db.add(model)
        db.flush()
    application = db.scalar(select(EquipmentApplication).where(
        EquipmentApplication.equipment_model_id == model.id,
        EquipmentApplication.system_name == "Hydraulic filtration (community lead)"))
    if application is None:
        application = EquipmentApplication(equipment_model_id=model.id,
            system_name="Hydraulic filtration (community lead)",
            notes="Reported 1978–1981 application; Reddit/community lead only. Manufacturer application documentation not supplied.")
        db.add(application)
        db.flush()
    if db.scalar(select(FilterApplication).where(FilterApplication.filter_id == tcm.id,
                                                 FilterApplication.equipment_application_id == application.id)) is None:
        db.add(FilterApplication(filter_id=tcm.id, equipment_application_id=application.id,
                                 source_id=community_source.id, verification_status="unverified",
                                 notes="Community-sourced application lead; requires verification."))
    if db.scalar(select(CustomerSubmission).where(CustomerSubmission.submission_type == "community_part_lead",
                                                  CustomerSubmission.part_number == "25597-60301")) is None:
        db.add(CustomerSubmission(submission_type="community_part_lead", part_number="25597-60301",
                                  manufacturer=None,
                                  details={"category": "hydraulic", "description": "small inline return-line filter",
                                           "equipment": "TCM FG20N7", "years": "1978-1981",
                                           "source_id": community_source.id,
                                           "evidence_status": "community lead; exact Reddit URL not supplied; unverified"},
                                  status="unresolved"))
    db.commit()
