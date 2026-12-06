# AeK v1.2.0 — Indian Critical Minerals Research Intelligence

AeK is a research workspace for India-focused critical-mineral discovery. The release includes a Next.js frontend and FastAPI backend, with local Qwen inference through Ollama and public metadata integrations.

> **Release integrity note:** “v1.0” means the application and its configured adapters are packaged together. It does not mean every Indian patent, paper, deposit, or institute has been exhaustively ingested. IP India InPASS does not expose a generally available unrestricted bulk API in this project; the application links researchers to the official portal and deliberately does not bypass CAPTCHA, authentication, or access controls. Patent counts remain unavailable until an authorised Indian patent dataset is configured.

## Requirements
- Node.js 20+ recommended
- Python 3.12 recommended
- Ollama installed locally
- Internet access for OpenAlex, Crossref, GDELT and geoBoundaries metadata

## 1. Configure the local Qwen model

Check the installed model tag:

```bash
ollama list
```

Pull the model if it is not already installed:

```bash
ollama pull qwen3:4b
```

Start Ollama (the desktop app normally starts its local service) and verify:

```bash
ollama run qwen3:4b
```

If your installed Qwen tag differs, set `OLLAMA_MODEL` to the exact tag from `ollama list` in `backend/.env` or your shell environment. AeK sends inference requests to `http://localhost:11434/api/chat`; no Hugging Face token is required.

## 2. Start FastAPI

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install --upgrade pip wheel
pip install -r requirements.txt
```

Create `backend/.env` (or export these variables in the shell):

```env
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3:4b  # replace with an exact installed tag from `ollama list`
OPENALEX_MAILTO=your-research-email@example.org
OPENALEX_CACHE_TTL=21600
OPENALEX_STALE_TTL=172800
AEK_ALLOWED_ORIGINS=http://localhost:3000
```

Run the API:

```bash
uvicorn main:app --reload --port 8000
```

Verify `http://127.0.0.1:8000/health` and `http://127.0.0.1:8000/integrations`.

## 3. Start Next.js

In a second terminal, from the AeK project root:

```bash
cp .env.example .env.local
npm install
npm run dev
```

Open http://localhost:3000. For production, set `NEXT_PUBLIC_AEK_API` to the publicly reachable HTTPS URL of the FastAPI service and restrict CORS to the deployed frontend origin.

## Live features in v1

### Chat workspace
- Sends questions to local Ollama/Qwen (`/chat`).
- Retrieves a small sample of India-affiliated OpenAlex works for grounding.
- Returns the model tag, retrieved source records and retrieval status with the answer.
- Does not invent patent counts, reserve figures, citations or coordinates.

### Institute network
- Searches India-affiliated OpenAlex works and builds an institution graph using Jaccard overlap of OpenAlex topic labels.
- Drag nodes, zoom with mouse wheel or controls, reset arrangement, and distinguish institution groups with multiple node colours.
- Two companion insight windows show (1) explore connections and (2) selected institute information. Each window has its own scrollable full-screen mode.
- Graph is a discovery aid, not a complete institutional census. Patent applicants/assignees are not included without an authorised patent dataset.

### Technology gaps
- Compares mineral-specific India-affiliated OpenAlex publication counts.
- Patent chart is explicitly unavailable until an authorised Indian patent corpus is configured.
- Single-mineral evidence is passed to local Qwen to propose candidate research questions. These are hypotheses, not confirmed gaps; review full texts, patent claims and industrial/pilot evidence.

### Citations helper
- Searches India-affiliated OpenAlex candidates and additional Crossref records.
- Crossref matches are labelled global/unverified; the app does not assert that they are Indian.
- Provides DOI/source links and BibTeX snippets. Researchers must verify author names, title, journal, date, DOI, affiliation and retraction status before submission.

### News centre
- Fetches filtered, newest-first news headlines through GDELT DOC 2.0 and links to publisher pages.

### India deposits
- Loads state/UT boundaries from geoBoundaries ADM1.
- Shows cited government-reported GSI exploration blocks, reported resources and state-level occurrence references.
- Does not place invented point coordinates. G3/G4 exploration targets are not proved reserves.

### Other workspace tools
- Research library uses live OpenAlex search for India-affiliated works.
- Patent explorer links to the official IP India InPASS portal. Automated patent ingestion requires explicit permitted access or an authorised bulk dataset.
- Split-screen and light/dark theme remain available.

## API endpoints
- `GET /health` — API health and version
- `GET /integrations` — Ollama model availability and configured provider adapters
- `POST /chat` — local Qwen answer with optional OpenAlex retrieval
- `GET /works?q=...` — India-affiliated OpenAlex search
- `GET /institute-network?q=...&per_page=100` — institution graph data
- `GET /mineral-activity?minerals=Lithium,Graphite` — publication counts and explicit patent-unavailable status
- `GET /gap-evidence?mineral=Lithium` — publication evidence/topics for gap review
- `GET /citation-discovery?q=...` — India-affiliated OpenAlex plus labelled Crossref candidates
- `GET /crossref?q=...` — Crossref metadata
- `GET /news?q=...&limit=30` — GDELT headlines
- `GET /deposits?states=...&mineral=...` — government-reported deposit/exploration evidence
- `GET /india/states` — geoBoundaries India ADM1 GeoJSON

## Provider and data limitations
- **OpenAlex:** public scholarly metadata; India affiliation is derived from institution metadata and can be incomplete. Query-result counts are not an audited unique-paper census.
- **Crossref:** global DOI metadata. Affiliation may be absent or incomplete; Crossref candidates are labelled accordingly.
- **GDELT:** news discovery feed; coverage is not exhaustive and publisher links should be checked.
- **geoBoundaries:** administrative state/UT geometry, not a mineral-deposit dataset. Review the source licence and attribution before redistribution.
- **IP India InPASS:** official patent search portal. No CAPTCHA or login bypass is implemented. Use an authorised API/export/bulk corpus for automated search and defensible counts.
- **GSI / IBM / Ministry of Mines:** current deposit-level coordinates, survey year, coordinate reference system and resource/reserve classification need an authoritative ingest pipeline. Existing examples are evidence references, not a complete national inventory.
- **Ollama:** local inference works only when Ollama is running and the configured model tag is installed on the machine hosting FastAPI. In a remote deployment, localhost refers to the server, not the researcher's laptop.

## Production deployment checklist
1. Configure a managed database (PostgreSQL/PostGIS) and persistent cache; the current OpenAlex cache is in-memory and resets on backend restart.
2. Add an authorised IP India patent data adapter and document its licence, refresh cadence and coverage.
3. Ingest verified GSI/IBM deposit geometries with source date, CRS, confidence and resource/reserve classification.
4. Add authentication, role-based access, audit logs, backups, rate limits and HTTPS before ministry deployment.
5. Run frontend build and browser-based end-to-end tests in the target deployment environment.
6. Validate all model and data provider credentials/network routes in that environment.

The ZIP contains application code and setup templates, not external API credentials, Ollama model weights, a national patent corpus, or a complete mineral occurrence database.


## v1.2.0 reliability fixes

### Citation discovery
- OpenAlex and Crossref are queried independently and concurrently.
- A failure from either provider no longer discards successful results from the other.
- The response includes provider-level status and errors.
- Full abstracts are shortened to a query-sized bibliographic string before provider lookup.
- The frontend displays partial results and provider diagnostics; it no longer uses the old blocking alert.

### Institute network
- Fetches up to three cursor pages of OpenAlex works (up to 300 works) per search, subject to provider limits.
- Institutions are grouped by their most frequent topic and placed into separate spatial communities.
- Nodes are collision-resolved before rendering and are not initially placed at a shared point.
- Similarity edges use topic Jaccard overlap with up to three strongest neighbours per institution.
- The graph has separate topic-cluster colours, mouse-wheel zoom, zoom controls and node dragging.

### Ollama model selection
- `OLLAMA_MODEL` must match an installed model tag.
- If the configured tag is stale, the backend detects installed Qwen tags and selects the largest detected Qwen model automatically.
- `/integrations` reports the selected model and the available tags. If no Qwen model is installed, the backend returns a clear setup error.
- Verify installed tags with `ollama list`.

### BigQuery patent search
- Adds `GET /patents/status` and `GET /patents/search?q=...`.
- Uses Google Application Default Credentials; no service-account key is embedded.
- The table schema is inspected before query construction.
- Queries are restricted to `country_code = 'IN'`; the backend refuses to return unfiltered global patent results.
- Query parameters and `maximum_bytes_billed` are used.
- Patent results come from the Google Patents public dataset snapshot, not a live IP India feed. Confirm legal status and claims against IP India InPASS.

### Run the correct release
Stop older dev servers with Ctrl+C in their terminals. Extract this release into a NEW folder, then run the commands below from that folder. Do not run an old `npm run dev` process in another AeK directory.

Backend:
```bash
cd ~/Desktop/AeK/backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit backend/.env and set OLLAMA_MODEL to the exact tag from `ollama list`.
gcloud auth application-default login
uvicorn main:app --reload --port 8000
```

Frontend, in a second terminal:
```bash
cd ~/Desktop/AeK
cp .env.example .env.local
rm -rf .next
npm install
npm run dev
```

Verify:
- `http://localhost:8000/health` should report version `1.2.0`.
- `http://localhost:8000/openapi.json` should include `/citation-discovery`, `/institute-network`, `/patents/status`, and `/patents/search`.
- `http://localhost:8000/integrations` reports provider status and the detected Ollama model.
- `http://localhost:3000` should show the v1.2 citation provider diagnostics, not the old browser alert.

BigQuery note: the public Google Patents table is in the US multi-region. The configured billing project must have BigQuery enabled and permission to run jobs. Query caps are set to 5 GB by default; increase only after reviewing the query plan and expected bytes billed.


### BigQuery warehouse routes (v1.2.0)
- `GET /patents/status` and `GET /patents/search?q=...` — schema-aware, India-filtered Google Patents public data search.
- `GET /warehouse/status` — checks the AeK research warehouse.
- `POST /warehouse/openalex/sync?q=...&max_works=200` — stores a query-scoped India-affiliated OpenAlex sample in `aek_research.openalex_works`.
- `GET /warehouse/openalex/search?q=...` — searches the synced BigQuery OpenAlex sample.

See `BIGQUERY_SETUP.md` for ADC setup, permissions, query caps and data limitations.
# AeK
