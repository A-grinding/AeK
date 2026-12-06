# AeK v1.2.0 release notes

## Fixed
- Citation helper now queries OpenAlex and Crossref independently; partial success is preserved.
- Citation helper exposes provider-level diagnostics and no longer displays the old blocking prototype alert.
- Institute network now samples up to 300 OpenAlex works using cursor pagination.
- Institute nodes are assigned to topic communities and spatially packed with collision resolution.
- Graph node colors represent dominant research-topic clusters; zoom and drag controls remain available.
- Ollama model selection detects installed Qwen tags if the configured tag is stale.
- Added a real BigQuery-backed Indian patent search adapter with schema inspection, country_code=IN guard, query parameters and maximum bytes billed.
- Patent explorer now searches BigQuery rather than only opening the InPASS portal.

## Data integrity
- OpenAlex affiliation is discovery metadata, not an exhaustive list of Indian institutions.
- Crossref candidates are not asserted to be Indian unless affiliation is separately verified.
- Google Patents public data is a historical snapshot, not a live IP India register.
- BigQuery patent search is disabled until ADC authentication and billing project setup are complete.
- No patent, deposit, citation or institutional counts are fabricated.

## Verification
- Python syntax compilation and FastAPI route smoke checks.
- TypeScript/TSX syntax transpilation.
- ZIP archive integrity check.
- Live provider credentials, local Ollama model availability and BigQuery billing permissions must be verified on the user's Mac.
