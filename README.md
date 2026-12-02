# Filter Mania

Evidence-first research database foundation for industrial and commercial filter products. This repository implements the first working phase: normalized catalog records, manufacturer/category registry, source and rights metadata, candidate cross-references, category-specific comparison screening, searchable UI/API, unmatched lookup capture, audit events, and a reviewer queue.

> **Important:** the manufacturer directory is seeded only from names in the supplied project brief. It does not claim that those profiles, websites, catalogs, product records, or relationships have been independently researched. No filter part records or cross-references are fabricated. Current product and relationship coverage starts at zero.

## Run locally

Python 3.12+:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open <http://localhost:8000>. Interactive API documentation is at <http://localhost:8000/docs>. By default, a local SQLite database is created as `filterworld.db`; set `DATABASE_URL` to use PostgreSQL.

For PostgreSQL with Docker Compose:

```bash
export ADMIN_API_TOKEN='use-a-long-private-token'
docker compose up --build
```

The compose file has a development password. Replace it, protect secrets, configure backups and use TLS before any deployment. `create_all` is currently used for the initial prototype; use versioned Alembic migrations before production data operations.

## Implemented

- Five category roots and 85+ category-family entries (taxonomy seeds).
- Manufacturer registry seeded from supplied names, with carefully limited aliases only where the prompt states them. Incomplete profile fields remain unset; acquisition permission is `unknown`.
- Product records, preserved original part numbers, normalized search keys, and manufacturer-scoped deduplication.
- Source/source-permission/document records with rights and reuse status fields.
- Cross-reference classifications: manufacturer-documented, technically verified, conditional, candidate, rejected. New relationships default to unverified. Direct API creation blocks verified classifications; review actions require evidence for manufacturer-documented interchange and an explicit reviewed technical comparison for independent verification.
- Category-specific comparison field sets and warnings for diesel water separation, hydraulic test method/Beta ratio, and water/process technical restrictions. Screening always returns a candidate and requires engineering approval.
- Search, lookup submission, bulk lookup (up to 500), source/product/cross-reference admin endpoints, dashboard counts, review queue, and audit records.
- Minimal search/submission web interface. Product searches that do not match are recorded as unresolved research opportunities.

## API overview

Public:

- `GET /api/categories`
- `GET /api/manufacturers?q=...`
- `GET /api/search?q=...&category=...`
- `POST /api/lookups/bulk` with `{"part_numbers":[...]}`
- `POST /api/submissions`
- `POST /api/compare` with category and original/candidate spec maps

Admin endpoints require `X-Admin-Token: <ADMIN_API_TOKEN>`:

- `POST /api/admin/products`
- `POST /api/admin/sources`
- `POST /api/admin/cross-references`
- `GET /api/admin/review-queue`
- `POST /api/admin/review-queue/{id}`
- `GET /api/admin/dashboard`

A cross-reference record is a directed relationship from the original filter to the proposed replacement. Provide sources and technical evidence before review. The current review process is a prototype, not a substitute for documented engineering sign-off, access control policy, or legal review. Do not expose the admin token to browser code.

## Data ingestion and rights

No crawler or AI extractor currently downloads third-party catalogs. Source registry fields are designed to track owner, access method, access date, rights status, reuse permission, coverage and reliability. Only ingest sources you are authorized to use; do not bypass authentication, CAPTCHA, access restrictions, or site terms. Preserve exact URLs, document/page references, retrieval timestamps, original part-number formatting, and rights status. Store source documents in controlled object storage in a production deployment, with hashes and access controls.

Unknown values should remain absent/null. Do not copy proprietary catalogs or claim commercial reuse based only on public availability.

## Safety and data quality notes

- Normalized part numbers are search keys only; the entered/original value is preserved. The normalization removes punctuation and spaces for discovery and must not be used by itself to merge products.
- Same dimensions do not merge records or establish interchangeability.
- Nominal micron values are not treated as equivalent hydraulic performance. Fuel particulate rating does not prove water separation. Water/process substitution needs category-specific chemical, process, certification and membrane-performance checks.
- Never turn an AI/similarity score into a verified recommendation. Compatibility decisions require traceable evidence and qualified review.
- Inventory is not implemented as live supplier data; when added, display source/check time and mark stale data accordingly.

## Tests

```bash
pytest
```

## Next production milestones

1. Add Alembic migrations, stronger account-based role access, rate limiting, secure upload/object storage, backups, and monitoring.
2. Add a reviewed source ingestion workflow for licensed manufacturer/distributor catalogs, PDF/CSV/XLSX extraction with page/cell provenance, conflict detection, and a human review queue.
3. Add detailed technical schemas and unit normalization per category; improve comparison rules to account for tolerances, operating envelope, test standards, and application constraints.
4. Add equipment models/applications, product comparison, photograph candidate extraction, exports, and admin coverage/conflict dashboards.
5. Add supplier and inventory feeds only under appropriate agreements; surface freshness and rights metadata.

The 100 manufacturers / 10,000 products / 5,000 relationships in the project brief are targets, not current coverage claims.
