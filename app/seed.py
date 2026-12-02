from sqlalchemy import select
from sqlalchemy.orm import Session
from .models import Manufacturer, ManufacturerBrand, ProductCategory, ProductFamily

TAXONOMY = {
    "air": ("Air filters", ["engine intake", "primary element", "secondary safety element", "radial seal", "axial seal", "panel", "cylindrical", "heavy-duty air cleaner", "industrial ventilation", "HVAC", "cabin", "compressor intake", "turbine", "dust collector cartridge", "baghouse", "HEPA", "ULPA", "breather", "desiccant breather", "vacuum pump"]),
    "oil-lubrication": ("Oil and lubrication filters", ["engine oil", "hydraulic lubrication", "industrial lubrication", "transmission", "gearbox", "turbine oil", "compressor oil", "centrifugal oil", "bypass oil", "cartridge oil", "spin-on oil", "full-flow", "lube oil element"]),
    "fuel-diesel": ("Fuel and diesel filters", ["diesel", "gasoline", "primary fuel", "secondary fuel", "fuel-water separator", "fuel coalescer", "fuel polishing", "cartridge fuel", "spin-on fuel", "high-pressure fuel", "marine fuel", "generator fuel", "industrial fuel", "biodiesel-compatible"]),
    "hydraulic": ("Hydraulic filters", ["pressure-line element", "return-line element", "suction", "tank-top return", "spin-on hydraulic", "hydraulic cartridge", "high-pressure", "low-pressure", "duplex element", "lubrication system", "kidney-loop", "breather", "desiccant breather", "strainer", "servo protection", "mobile hydraulic", "power-unit"]),
    "water-process": ("Water and process filters", ["sediment cartridge", "pleated cartridge", "melt-blown", "string-wound", "spun polypropylene", "activated carbon block", "granular activated carbon", "carbon impregnated", "bag filter", "stainless mesh", "depth filter", "membrane cartridge", "RO prefilter", "reverse osmosis membrane", "ultrafiltration membrane", "microfiltration cartridge", "nanofiltration membrane", "process water", "wastewater", "food and beverage", "pharmaceutical process", "high-purity water", "chemical cartridge"]),
}

# Names are seeded from the project brief only. This is not a claim that a
# manufacturer profile, catalog URL, or product data has been independently verified.
MANUFACTURERS = {
    "air": ["Donaldson", "Fleetguard / Cummins Filtration", "Baldwin Filters", "MANN-FILTER", "WIX Filters", "Luber-finer", "FRAM", "Purolator", "Hengst", "Mahle", "Bosch", "Sakura", "Hifi Filter", "SF-Filter", "Filtron", "UFI", "Sogefi", "Racor", "Separ", "CAT", "John Deere", "Komatsu", "Volvo", "Hitachi", "JCB", "Kubota", "New Holland", "Case", "Perkins", "Deutz", "Isuzu", "Detroit Diesel", "Mercedes-Benz", "Scania", "Volvo Penta"],
    "hydraulic": ["HYDAC", "Pall", "Parker", "Schroeder Industries", "Eaton", "Internormen", "MP Filtri", "Filtrec", "STAUFF", "ARGO-HYTOS", "Mahle Industrial Filtration", "Hy-Pro", "Norman Filter", "Main Filter", "Ikron", "Rexroth", "Vickers", "Taisei Kogyo", "Zinga", "Flow Ezy", "Hilliard", "Kaydon", "Moog", "Filtration Group"],
    "water-process": ["3M", "Pentair", "Pall", "Eaton", "Parker", "Graver Technologies", "Shelco", "Amazon Filters", "Sartorius", "Merck Millipore", "Pentek", "Watts", "Hydronix", "Harmsco", "Cuno", "Everpure", "Atlas Copco", "Porvair", "Cobetter", "Parker domnick hunter"],
}

def seed_database(db: Session) -> None:
    for slug, (name, families) in TAXONOMY.items():
        category = db.scalar(select(ProductCategory).where(ProductCategory.slug == slug))
        if category is None:
            category = ProductCategory(slug=slug, name=name, description="Taxonomy entry; technical attributes are category-specific.")
            db.add(category)
            db.flush()
        for family_name in families:
            if db.scalar(select(ProductFamily.id).where(ProductFamily.category_id == category.id, ProductFamily.name == family_name)) is None:
                db.add(ProductFamily(category_id=category.id, name=family_name))
    db.flush()
    category_names = {slug: name for slug, (name, _) in TAXONOMY.items()}
    for slug, names in MANUFACTURERS.items():
        for name in names:
            manufacturer = db.scalar(select(Manufacturer).where(Manufacturer.official_name == name))
            if manufacturer is None:
                manufacturer = Manufacturer(official_name=name, product_categories=[category_names[slug]], acquisition_permissions="unknown")
                db.add(manufacturer)
                db.flush()
            # Keep brands separate from legal manufacturer identity; known brand
            # aliases are added only where the prompt explicitly provides them.
            aliases = {"Fleetguard / Cummins Filtration": ["Fleetguard", "Cummins Filtration"], "CAT": ["Caterpillar"], "Case": ["CASE Construction"], "Mahle Industrial Filtration": ["Mahle"]}.get(name, [])
            for alias in aliases:
                if db.scalar(select(ManufacturerBrand.id).where(ManufacturerBrand.manufacturer_id == manufacturer.id, ManufacturerBrand.name == alias)) is None:
                    db.add(ManufacturerBrand(manufacturer_id=manufacturer.id, name=alias, alias_type="prompt-provided alias"))
    db.commit()
