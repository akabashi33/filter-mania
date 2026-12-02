# Crossline visual system

This increment adds provenance-aware visual-asset metadata, on-demand SVG measurement schematics, template-specific generic measurement guides, a visual comparison endpoint, and an identification-request intake form while retaining the existing UI and search routes.

## Evidence and real coverage

No exact-product photographs, manufacturer drawings, equipment diagrams, or CAD files were researched or imported by this change. The case-study product dimensions are absent, so their generated drawings are explicitly generic measurement guides with every product dimension marked **Not documented**. No sample art is presented as an authentic product image. Visual assets are displayed only when their association is verified and rights status is permitted, licensed, or owned. The admin visual dashboard reports database-backed counts, not targets or mock data.

The system supports metadata for exact manufacturer-confirmed photos, authorized supplier images, verified inventory photography, representative family images, manufacturer engineering drawings, generated schematics, equipment diagrams and CAD. Asset review/history and verification statuses are modeled. Full secure object storage, thumbnail generation, duplicate-image review automation and robust change migrations remain deployment work.

## Implemented endpoints

- `GET /api/products/{filter_id}/visual-assets`: eligible permitted/licensed/owned verified media only; otherwise says “Verified product photograph unavailable.”
- `GET /api/products/{filter_id}/dimensional-schematic.svg?units=metric|imperial`: creates a non-fabrication SVG. Product-specific labels are included only for explicitly stored numeric dimensions of shape `{"value": 100, "unit": "mm"}` (or recognized imperial units). Missing data stays missing.
- `GET /api/measurement-guide/{category}/{template}.svg`: generic guide templates for supported construction types.
- `POST /api/visual/compare`: compare 2–4 existing product IDs; field colors indicate only documented value equality, conflict, or missing information. It always says fitment is not functional equivalence and engineering review is required.
- `POST /api/visual/identify`: accepts up to ten JPEG/PNG/WebP files up to 8 MB each plus manual-input JSON; calculates checksums in memory and discards file bytes. Exact typed part number can return candidates. OCR, image recognition, dimensional ranking, persistent secure image storage, and automatic compatibility determination are not configured.
- `GET /api/admin/visual-dashboard`: database counts; requires `X-Admin-Token`.

## Local database migration note

New visual tables are created by SQLAlchemy `create_all` on fresh startup. Existing tables are not altered. Before deploying a changed schema against a persistent existing database, introduce/run Alembic migrations. The current intake does not retain uploaded image files; configure access-controlled object storage, retention policy, user consent, malware scanning, and licensing/review controls before retention or public display.

## Counts at implementation

- Exact verified photographs: 0 imported.
- Representative photographs: 0 imported.
- Original manufacturer drawings: 0 imported.
- Stored generated dimensional schematics: 0 (schematics are generated on demand; current case-study specs are insufficient).
- Equipment diagrams: 0 imported.
- CAD models: 0 imported.
- Products missing verified visual documentation: all current product records.
- Verification failures: 0 known (no assets imported).
- Outstanding licensing review: no visual asset licenses established; all future asset rights must be reviewed.
- OCR/vision and persistent image-storage dependencies: not implemented/configured.
