# AeK BigQuery setup

AeK uses BigQuery in two distinct ways:

1. **Patent search** queries the public Google Patents table `patents-public-data.patents.publications`, with a mandatory `country_code = 'IN'` filter.
2. **Research warehouse** stores query-scoped India-affiliated OpenAlex records in your own project, in `aek_research.openalex_works`.

This is not a full mirror of OpenAlex and the Google Patents public table is not a live IP India register.

## 1. Configure Google Cloud

```bash
gcloud init
gcloud config set project mineralintel
gcloud services enable bigquery.googleapis.com --project=mineralintel
gcloud auth application-default login
```

The authenticated Google account needs permission to create BigQuery jobs and, for OpenAlex sync, create datasets/tables and insert rows in `mineralintel`.

## 2. Backend environment

Copy `backend/.env.example` to `backend/.env` and confirm:

```env
AEK_BQ_PROJECT=mineralintel
GOOGLE_CLOUD_PROJECT=mineralintel
AEK_BQ_DATASET=aek_research
AEK_BQ_LOCATION=US
AEK_BQ_PATENT_TABLE=patents-public-data.patents.publications
AEK_BQ_MAX_BYTES_BILLED=5000000000
```

Do not commit `.env` or service-account credentials. AeK uses Application Default Credentials.

## 3. Verify

Start FastAPI and visit:

- `GET /patents/status` — inspects the public patent table schema.
- `GET /warehouse/status` — checks whether the OpenAlex warehouse table exists.
- `GET /integrations` — reports the BigQuery and other provider states.

## 4. Search Indian patent records

```text
GET /patents/search?q=lithium
```

The adapter introspects the table schema and only queries when it can enforce `country_code = 'IN'`. It searches available localized title, abstract, claims and description fields. Queries have a configurable maximum bytes billed limit. If the table schema differs, the endpoint reports the incompatibility instead of falling back to unfiltered global data.

The public Google Patents dataset is a historical snapshot. Verify application/grant details, current legal status, applicant and claims against IP India InPASS before policy or legal use.

## 5. Sync OpenAlex discovery results into your warehouse

```text
POST /warehouse/openalex/sync?q=lithium%20extraction&max_works=200
```

The endpoint fetches a capped sample of India-affiliated OpenAlex works and stores metadata in:

```text
mineralintel.aek_research.openalex_works
```

Search the synced sample:

```text
GET /warehouse/openalex/search?q=lithium
```

Repeated syncs append records. The search endpoint deduplicates by OpenAlex work ID for display. For long-term ingestion, add scheduled incremental syncs and a `MERGE` job keyed by `work_id`.

## Cost and data governance

- The default query cap is 5 GB per BigQuery job. Raise it only after reviewing the query and expected bytes billed.
- Use the US multi-region for the Google Patents public table.
- OpenAlex records are discovery metadata. Verify publisher records and author affiliations before citing.
- Keep source URL, retrieval date, query and data provenance when promoting records into policy datasets.
