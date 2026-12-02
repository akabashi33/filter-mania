# Crossline equipment and fitment catalog

Crossline's existing filter product, part-number, cross-reference, evidence, imagery, and visual-identification records remain the source of truth. This feature adds normalized equipment/vehicle configuration, serial-range, fitment evidence, maintenance-kit, category, and fleet tables without duplicating filter products.

## Data integrity

- A manufacturer registry entry is not a researched application. The new equipment and engine manufacturer records default to `registry_only` and have no inferred product relationships.
- Equipment and vehicle fitments are independent many-to-many links to existing filter records. Product-to-product cross-references do not establish product-to-equipment fitment.
- Fitment classifications are stored separately from review status. Keep unknown configurations unverified; only show application-confirmed results after evidence review.
- Record evidence URL, document title, page, revision, source and reviewer on each fitment. Serial bounds, production dates, engine/hydraulic configurations, regional variants and options belong to configuration-specific records.
- No VIN decoder, ACES/PIES source, catalog crawler, pricing feed, stock feed, fleet authentication, or equipment application has been added by schema creation alone. Integrate licensed sources and secure account authorization before activating those workflows.
- Customer fleet tables contain sensitive identifiers. They must not be exposed until account-scoped authorization, retention and privacy controls are implemented.

## Coverage status

The new tables are schema only. They are intentionally empty at initialization; existing case-study data and all original filter, cross-reference, source, visual and engineering data are preserved. No new equipment fitment is claimed as researched or verified. The requested Bobcat, Ford, John Deere, Kubota, Caterpillar, TCM, Cummins and Atlas Copco applications still require primary-source research and review.

## Expandable category taxonomy

`equipment_categories` is a parent/child hierarchy rather than a fixed enum. Add industry roots and equipment-type descendants as data, and keep it separate from `product_categories` and filter-function taxonomy. Product category remains the filter's technical family; an application fitment's `filter_function` expresses its role on a particular configuration.

## Migration note

The prototype calls SQLAlchemy `create_all()` at startup. Existing installations with a database created before this change need a versioned migration (recommended: Alembic) to create the new tables. `create_all()` does not alter existing tables. Apply and test migrations with a backup before production deployment.
