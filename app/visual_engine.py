from html import escape
from typing import Any

DISCLAIMER = "Crossline-generated schematic based on documented specifications. Not an original manufacturer engineering drawing. Not for fabrication."
TEMPLATES = {
    "hydraulic": ["cylindrical-cartridge", "spin-on-hydraulic", "return-line", "suction", "pressure-line", "tank-mounted", "strainer", "breather", "inline-assembly", "duplex-assembly"],
    "oil-lubrication": ["spin-on-oil", "cartridge-oil", "full-flow", "bypass", "centrifugal"],
    "fuel-diesel": ["diesel", "fuel-water-separator", "cartridge-fuel", "inline-fuel", "fuel-assembly"],
    "air": ["cylindrical-air", "rectangular-panel", "conical-air", "primary-secondary", "compressor-intake", "air-oil-separator", "cabin-air"],
    "water-process": ["pleated-cartridge", "string-wound", "melt-blown", "membrane", "activated-carbon", "bag-filter", "process-element"],
}
# Convert only explicit numeric quantities with recognized units. Never infer one dimension from another.
def quantities(specs: dict[str, Any], units: str) -> list[tuple[str, str]]:
    out=[]
    for key, raw in specs.items():
        if not any(token in key.lower() for token in ("diameter", "length", "height", "width", "depth", "thread", "gasket", "opening", "flange")):
            continue
        if isinstance(raw, dict) and isinstance(raw.get("value"), (int,float)) and raw.get("unit") in {"mm","cm","m","in","inch","inches"}:
            value=float(raw["value"]); unit=raw["unit"].lower()
            mm=value*25.4 if unit in {"in","inch","inches"} else value*10 if unit=="cm" else value*1000 if unit=="m" else value
            shown=mm if units=="metric" else mm/25.4
            out.append((key.replace("_"," "), f"{shown:g} {'mm' if units=='metric' else 'in'}"))
    return out

def svg_diagram(category: str, template: str, specs: dict[str,Any] | None = None, units="metric", product_label="") -> str:
    specs=specs or {}; dims=quantities(specs, units)
    is_product=bool(dims)
    title="Documented-dimension schematic" if is_product else "Generic measurement guide — not a product drawing"
    safe_title=escape(title); label=escape(product_label or "Unspecified product")
    labels="".join(f'<text x="24" y="{250+i*21}" font-size="13">{escape(k)}: {escape(v)}</text>' for i,(k,v) in enumerate(dims))
    # Distinct simplified outlines identify construction families; not manufacturing geometry.
    if "panel" in template or "bag" in template:
        shape='<rect x="285" y="65" width="155" height="155" rx="8" fill="#e6eee8" stroke="#174638" stroke-width="4"/><path d="M300 75v135m15-135v135m15-135v135m15-135v135m15-135v135m15-135v135m15-135v135m15-135v135" stroke="#8aab96"/>'
    elif "cone" in template:
        shape='<path d="M335 55 L430 215 L240 215 Z" fill="#e6eee8" stroke="#174638" stroke-width="4"/><ellipse cx="335" cy="55" rx="23" ry="8" fill="#fff" stroke="#174638" stroke-width="3"/>'
    elif "assembly" in template or "separator" in template or "spin-on" in template:
        shape='<path d="M300 75 Q300 55 320 55 H400 Q420 55 420 75 L405 95 V205 Q405 220 390 220 H330 Q315 220 315 205 V95 Z" fill="#e6eee8" stroke="#174638" stroke-width="4"/><ellipse cx="360" cy="58" rx="40" ry="10" fill="#fff" stroke="#174638" stroke-width="3"/><path d="M330 97h60" stroke="#174638" stroke-width="4"/>'
    else:
        shape='<path d="M305 60 H415 V218 H305 Z" fill="#e6eee8" stroke="#174638" stroke-width="4"/><path d="M315 75v128m12-128v128m12-128v128m12-128v128m12-128v128m12-128v128m12-128v128m12-128v128" stroke="#8aab96"/><ellipse cx="360" cy="60" rx="55" ry="13" fill="#fff" stroke="#174638" stroke-width="3"/><ellipse cx="360" cy="218" rx="55" ry="13" fill="#e6eee8" stroke="#174638" stroke-width="3"/>'
    dim_caption="Product-specific dimension values are shown only when explicitly stored with units." if is_product else "Not documented — use this generic guide to record measurements."
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 410" role="img" aria-label="{safe_title}"><rect width="760" height="410" fill="#fbfcfa"/><text x="24" y="30" font-size="19" font-family="sans-serif" font-weight="700">{safe_title}</text><text x="24" y="50" font-size="12" font-family="sans-serif">{label} · {escape(category)} · {escape(template)} · {escape(units)}</text>{shape}<path d="M455 65h18v153h-18m-5-153l5 8m-5-8l5-8m-5 161l5 8m-5-8l5-8" fill="none" stroke="#b45b32" stroke-width="2"/><text x="480" y="145" font-size="12">Overall length / height</text><text x="24" y="230" font-size="12" font-family="sans-serif">{escape(dim_caption)}</text>{labels}<text x="24" y="380" font-size="11" font-family="sans-serif">{DISCLAIMER}</text></svg>'''

def compare_products(products: list[dict]) -> dict:
    keys=sorted({k for p in products for k in (p.get("specifications") or {})})
    rows=[]
    for key in keys:
        vals=[(p.get("specifications") or {}).get(key) for p in products]
        present=[v for v in vals if v is not None]
        state="gray" if len(present)<len(vals) else "green" if all(v==present[0] for v in present) else "red"
        rows.append({"field":key,"values":vals,"state":state,"meaning":{"green":"Documented specification match only—not overall compatibility","red":"Documented specification conflict","gray":"Insufficient information"}[state]})
    return {"products":products,"specification_comparison":rows,"physical_fitment_is_not_functional_equivalence":True,"requires_engineering_review":True}
