# AeK v1.0 release notes

## Institute Network
- Reworked the side information area into two companion windows: Explore connections and Institute information.
- Each companion window has an independent full-screen, scrollable mode.
- Added wheel zoom and zoom controls, reset zoom, colour-coded institution nodes, and more spread-out initial positioning.
- Preserved drag-to-arrange and reset layout.

## Live integrations
- Added local Ollama/Qwen `/chat` endpoint with optional OpenAlex retrieval and source records.
- Added `/integrations` live provider connectivity checks.
- Added 6-hour OpenAlex in-memory caching, stale-cache fallback up to 48 hours, retry/backoff and explicit 429/502 responses.
- Wired the citation helper to OpenAlex India-affiliated records and separately labelled Crossref global candidates.
- Wired Research Library search to OpenAlex.
- Gap synthesis now calls the same local Ollama endpoint using already-retrieved evidence.

## Honest coverage boundaries
- IP India InPASS remains an official external portal; no CAPTCHA/login bypass or unapproved scraping is included. Automated patent search/counts need authorised access or a permitted dataset export.
- geoBoundaries supplies state/UT boundaries; government deposit evidence is still a curated evidence list, not a complete national coordinate database.
- OpenAlex and GDELT are public third-party services and can rate-limit or change. The integration status endpoint reports provider connectivity but cannot guarantee complete corpus coverage.
- The ZIP does not contain Ollama model weights, API credentials, patent bulk data or confidential Ministry data.
