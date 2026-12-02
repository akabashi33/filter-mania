import re
from typing import Any

CLASSIFICATIONS = {
    "manufacturer_documented": 1,
    "technically_verified": 2,
    "conditional": 3,
    "candidate": 4,
    "rejected": 5,
}

# These fields are compared only within the relevant product family. Unknown
# values stay unknown; dimensions or a similarity score never establish approval.
CATEGORY_FIELDS = {
    "oil-lubrication": ["thread_diameter", "thread_pitch", "gasket_od", "gasket_id", "gasket_thickness", "gasket_position", "height", "outside_diameter", "bypass_setting", "anti_drainback", "flow_capacity", "efficiency", "burst_pressure", "operating_pressure", "application"],
    "fuel-diesel": ["thread", "gasket", "inlet_outlet", "micron_rating", "beta_ratio", "water_separation_efficiency", "flow_capacity", "pressure_rating", "fuel_compatibility", "drain", "sensor_configuration", "heater_compatibility", "application"],
    "air": ["outside_diameter", "inside_diameter", "length", "height", "width", "seal_geometry", "end_cap", "airflow_direction", "airflow_capacity", "efficiency", "dust_capacity", "pressure_drop", "element_role", "housing_compatibility"],
    "hydraulic": ["element_design", "outside_diameter", "inside_diameter", "length", "end_cap", "seal_configuration", "media_type", "micron_rating", "test_method", "beta_ratio", "collapse_pressure", "max_differential_pressure", "bypass_setting", "flow_capacity", "fluid_compatibility", "application"],
    "water-process": ["length", "outside_diameter", "inside_diameter", "adapter", "seal_design", "media_type", "micron_rating", "rating_type", "test_method", "flow_capacity", "pressure_rating", "temperature_rating", "chemical_compatibility", "certifications", "membrane_material", "pore_size", "rejection_performance", "application"],
}

def normalize_part_number(value: str) -> str:
    """Search key only. Always retain the original part number unchanged."""
    return re.sub(r"[^A-Z0-9]", "", value.upper())

def compare_specs(category: str, original: dict[str, Any], candidate: dict[str, Any]) -> dict[str, Any]:
    fields = CATEGORY_FIELDS.get(category, [])
    differences, missing = [], []
    for key in fields:
        left, right = original.get(key), candidate.get(key)
        if left is None or right is None:
            missing.append(key)
        elif left != right:
            differences.append({"field": key, "original": left, "candidate": right})
    warnings = []
    if category == "fuel-diesel":
        warnings.append("Particulate micron ratings do not establish equivalent water-separation performance.")
    if category == "hydraulic":
        warnings.append("Micron ratings require test-method and Beta-ratio context; nominal ratings are not assumed equivalent.")
    if category == "water-process":
        warnings.append("Dimensional equivalence alone is insufficient for water/process substitution approval.")
    return {
        "result": "alternative_candidate",
        "differences": differences,
        "missing_information": missing,
        "evidence": [],
        "classification": "candidate",
        "technical_warnings": warnings,
        "engineering_approval_required": True,
        "note": "Automated comparison is a screening aid only; no verified replacement recommendation is generated.",
    }
