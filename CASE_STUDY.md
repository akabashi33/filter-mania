# Case-study imports and verification status

The Donaldson P566660, TCM 23457-52221, alternate part numbers, and cross-reference/application assertions requested in the case-study prompt are seeded by `app/case_study.py` at application startup. The supplied citations are preserved, but this implementation does **not** fetch the PDF, SF-Filter page, or Reddit post. Therefore every listed interchange is stored as a candidate requiring evidence review, not as verified/manufacturer-confirmed compatibility. The community TCM FG20N7/25597-60301 information is stored as an unverified application/part lead; 25597-60301 is not promoted to an actual product record.

## Search behavior

`GET /api/search?q=...` finds manufacturer-specific part records by original or punctuation-insensitive normalized part number, returns reverse cross-reference edges, and includes separate `equipment_leads` and `community_leads` collections. Manufacturer alias lookup uses the brand registry. Case-study searches include P566660, PR3087, HC2206FKS6H, 0110D010BN4HC, 23457-52221, 2345752221, HY 9238, TCM FG20N7, and 25597-60301. A community lead is explicitly not a product result.

Seeded case-study counts, excluding the broader prompt-only manufacturer registry:

- 10 distinct filter product records: 7 hydraulic part records for the Donaldson-listed family (Donaldson, two Pall numbers, HYDAC, Parker, two Schroeder) and 3 TCM/SF-Filter/HELI listed-part records.
- 8 candidate cross-reference relationships: six attributed to the user-cited Donaldson guide and two attributed to the user-cited SF-Filter lookup.
- 1 additional TCM part-number alias (2345752221) is attached to the TCM 23457-52221 record, not counted as another product.
- 0 verified relationships and 0 independently fetched/validated source documents.
- 25597-60301 is one community research lead, not a counted product or interchange.

All counts above describe seeded user-provided claims, not independently validated catalog coverage. Confirm the cited source content/page and exact row before changing any classification.
