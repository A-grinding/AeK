"""AeK v1.2.0 research API.

OpenAlex/Crossref provide publication metadata; BigQuery provides a guarded,
India-filtered Google Patents public-data adapter; GDELT and geoBoundaries provide
news and administrative geometry. Official IP India legal status still requires
verification against the InPASS register.
"""
import os, re, time, asyncio, copy, json
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).with_name(".env"))
from collections import defaultdict
from typing import Any
import httpx
from fastapi import FastAPI, Query, HTTPException
from pydantic import BaseModel, Field
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="AeK Research Data API", version="1.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("AEK_ALLOWED_ORIGINS", "http://localhost:3000").split(","),
    allow_methods=["*"], allow_headers=["*"]
)
OPENALEX = "https://api.openalex.org"
GDELT = "https://api.gdeltproject.org/api/v2/doc/doc"
MINERALS = ["Antimony","Beryllium","Bismuth","Cobalt","Copper","Gallium","Germanium","Graphite","Hafnium","Indium","Lithium","Molybdenum","Niobium","Nickel","PGE","Phosphorous","Potash","REE","Rhenium","Silicon","Strontium","Tantalum","Tellurium","Tin","Titanium","Tungsten","Vanadium","Zirconium","Selenium","Cadmium"]

@app.get("/health")
def health():
    return {"status":"ok","service":"AeK","version":"1.2.0","minerals":len(MINERALS)}

@app.get("/minerals")
def minerals():
    return {"source":"Government of India critical minerals list (2023)","minerals":MINERALS}

# OpenAlex request cache and rate-limit protection.
# Fresh results are cached for 6 hours; stale results can be served for up to 48 hours
# if OpenAlex is temporarily rate-limiting or unavailable.
OA_CACHE_TTL = int(os.getenv("OPENALEX_CACHE_TTL", "21600"))
OA_STALE_TTL = int(os.getenv("OPENALEX_STALE_TTL", "172800"))
OA_MAX_CACHE_ITEMS = int(os.getenv("OPENALEX_MAX_CACHE_ITEMS", "300"))
_OA_CACHE: dict[str, tuple[float, float, dict]] = {}
_OA_LOCKS: dict[str, asyncio.Lock] = {}

def _oa_cache_key(path: str, params: dict) -> str:
    stable = json.dumps({"path": path, "params": params}, sort_keys=True, default=str)
    return stable

def _retry_delay(response: httpx.Response | None, attempt: int) -> float:
    if response is not None:
        raw = response.headers.get("Retry-After")
        if raw:
            try:
                return max(0.0, min(float(raw), 8.0))
            except ValueError:
                try:
                    dt = parsedate_to_datetime(raw)
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=timezone.utc)
                    return max(0.0, min((dt - datetime.now(timezone.utc)).total_seconds(), 8.0))
                except Exception:
                    pass
    return min(1.5 * (2 ** attempt), 6.0)

def _cache_put(key: str, data: dict) -> None:
    now = time.monotonic()
    _OA_CACHE[key] = (now + OA_CACHE_TTL, now + OA_STALE_TTL, copy.deepcopy(data))
    if len(_OA_CACHE) > OA_MAX_CACHE_ITEMS:
        # Drop the entries with the earliest stale expiry.
        oldest = sorted(_OA_CACHE.items(), key=lambda item: item[1][1])
        for old_key, _ in oldest[:len(_OA_CACHE) - OA_MAX_CACHE_ITEMS]:
            _OA_CACHE.pop(old_key, None)

def _cache_get(key: str, allow_stale: bool = False):
    item = _OA_CACHE.get(key)
    if not item:
        return None
    fresh_until, stale_until, data = item
    now = time.monotonic()
    if now <= fresh_until:
        return copy.deepcopy(data), False
    if allow_stale and now <= stale_until:
        return copy.deepcopy(data), True
    if now > stale_until:
        _OA_CACHE.pop(key, None)
    return None

async def oa_get(path: str, params: dict):
    params = dict(params or {})

    api_key = os.getenv("OPENALEX_API_KEY")

    if api_key:
        params["api_key"] = api_key


    request_params = {**params}
    if os.getenv("OPENALEX_MAILTO"):
        request_params["mailto"] = os.getenv("OPENALEX_MAILTO")

    key = _oa_cache_key(path, request_params)
    cached = _cache_get(key)
    if cached:
        return cached[0]

    # A per-query lock prevents duplicate concurrent requests for the same search.
    lock = _OA_LOCKS.setdefault(key, asyncio.Lock())
    async with lock:
        cached = _cache_get(key)
        if cached:
            return cached[0]

        headers = {
            "User-Agent": "AeK-Research/0.3 (mailto:" + os.getenv("OPENALEX_MAILTO", "contact@example.org") + ")",
            "Accept": "application/json",
        }
        last_status = None
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(25.0, connect=10.0),
            headers=headers,
            follow_redirects=True,
        ) as client:
            for attempt in range(3):
                try:
                    response = await client.get(
                        f"{OPENALEX}{path}",
                        params=request_params,
                    )
                    last_status = response.status_code

                    if response.status_code == 429:
                        if attempt < 2:
                            delay = _retry_delay(response, attempt)
                            # Do not hold the caller for a long Retry-After interval.
                            if delay <= 6:
                                await asyncio.sleep(delay)
                                continue
                        stale = _cache_get(key, allow_stale=True)
                        if stale:
                            result = stale[0]
                            result["_aek_cache"] = "stale_rate_limit_fallback"
                            return result
                        retry_after = response.headers.get("Retry-After", "60")
                        raise HTTPException(
                            status_code=429,
                            detail={
                                "message": "OpenAlex rate limit reached. AeK has no cached result for this exact search yet.",
                                "provider": "OpenAlex",
                                "retry_after": retry_after,
                                "suggestion": "Wait briefly and retry. Repeatedly clicking Explore Graph will not help.",
                            },
                            headers={"Retry-After": retry_after},
                        )

                    if response.status_code in (500, 502, 503, 504) and attempt < 2:
                        await asyncio.sleep(_retry_delay(response, attempt))
                        continue

                    response.raise_for_status()
                    payload = response.json()
                    _cache_put(key, payload)
                    return payload

                except HTTPException:
                    raise
                except httpx.HTTPStatusError as exc:
                    status = exc.response.status_code
                    if status == 429:
                        raise HTTPException(
                            status_code=429,
                            detail="OpenAlex rate limit reached. Please retry later.",
                            headers={"Retry-After": exc.response.headers.get("Retry-After", "60")},
                        )
                    raise HTTPException(
                        status_code=502,
                        detail=f"OpenAlex returned HTTP {status}. Please retry later.",
                    )
                except (httpx.TimeoutException, httpx.NetworkError) as exc:
                    if attempt < 2:
                        await asyncio.sleep(_retry_delay(None, attempt))
                        continue
                    stale = _cache_get(key, allow_stale=True)
                    if stale:
                        result = stale[0]
                        result["_aek_cache"] = "stale_network_fallback"
                        return result
                    raise HTTPException(
                        status_code=502,
                        detail=f"Could not reach OpenAlex ({type(exc).__name__}). Please retry later.",
                    )
                except ValueError:
                    raise HTTPException(
                        status_code=502,
                        detail="OpenAlex returned an unreadable response.",
                    )

        raise HTTPException(
            status_code=502,
            detail=f"OpenAlex request failed (last status: {last_status}).",
        )

@app.get("/works")
async def works(q: str = Query(..., min_length=2), per_page: int = 15):
    data = await oa_get("/works", {
        "search": q, "filter":"authorships.institutions.country_code:IN",
        "per-page":min(max(per_page,1),50),
        "select":"id,doi,title,publication_year,type,authorships,topics,primary_location,cited_by_count"
    })
    return {"query":q,"count":data.get("meta",{}).get("count",0),"results":data.get("results",[]),
            "notice":"India affiliation is based on OpenAlex institution metadata; verify affiliation and primary records."}

def concepts_for(work: dict) -> set:
    vals=set()
    for t in work.get("topics",[]) or []:
        name=(t.get("display_name") or "").lower().strip()
        if name: vals.add(name)
    return vals


async def crossref_institute_network(q: str, rows: int = 100):
    """Crossref fallback; affiliations are not country-verified."""
    mailto = os.getenv("OPENALEX_MAILTO", "")
    headers = {"User-Agent": f"AeK-Research/1.3 (mailto:{mailto})" if mailto else "AeK-Research/1.3"}
    async with httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=10.0),
                                 headers=headers, follow_redirects=True) as client:
        response = await client.get(
            "https://api.crossref.org/works",
            params={"query.bibliographic": re.sub(r"\s+", " ", q).strip()[:400],
                    "rows": min(max(rows, 1), 100)},
        )
        response.raise_for_status()
        payload = response.json().get("message", {})

    records = payload.get("items", []) or []
    nodes = {}
    pair_counts = defaultdict(int)
    pair_topics = defaultdict(set)

    for work in records:
        affiliation_ids = set()
        subjects = {str(s).strip().lower() for s in (work.get("subject") or []) if str(s).strip()}
        for author in work.get("author", []) or []:
            for affiliation in author.get("affiliation", []) or []:
                name = (affiliation.get("name") or "").strip()
                if not name:
                    continue
                key = re.sub(r"[^a-z0-9]+", "_", name.casefold()).strip("_")
                if not key:
                    continue
                affiliation_ids.add(key)
                if key not in nodes:
                    nodes[key] = {
                        "id": "crossref_" + key, "name": name,
                        "country_code": None,
                        "type": "Crossref affiliation (country unverified)",
                        "works": 0, "topics": set(),
                        "topic_counts": defaultdict(int), "examples": [],
                    }

        title_values = work.get("title") or []
        title = title_values[0] if title_values else ""
        dates = (work.get("published", {}).get("date-parts")
                 or work.get("published-print", {}).get("date-parts") or [[None]])
        year = dates[0][0] if dates and dates[0] else None
        doi = work.get("DOI")

        for key in affiliation_ids:
            node = nodes[key]
            node["works"] += 1
            node["topics"].update(subjects)
            for subject in subjects:
                node["topic_counts"][subject] += 1
            if len(node["examples"]) < 5 and title:
                node["examples"].append({"title": title, "year": year, "doi": doi})

        keys = sorted(affiliation_ids)
        for i, left in enumerate(keys):
            for right in keys[i + 1:]:
                pair_counts[(left, right)] += 1
                pair_topics[(left, right)].update(subjects)

    node_list = []
    for node in nodes.values():
        ranked = sorted(node["topic_counts"].items(), key=lambda x: (-x[1], x[0]))
        node["topics"] = sorted(node["topics"])
        node["cluster"] = ranked[0][0] if ranked else "Crossref research"
        node["cluster_strength"] = ranked[0][1] if ranked else 0
        node.pop("topic_counts", None)
        node_list.append(node)

    node_list.sort(key=lambda x: (-x["works"], x["name"].casefold()))
    node_list = node_list[:55]
    retained = {n["id"] for n in node_list}
    edges = []
    for (left, right), shared in pair_counts.items():
        source, target = "crossref_" + left, "crossref_" + right
        if source not in retained or target not in retained:
            continue
        union = nodes[left]["works"] + nodes[right]["works"] - shared
        score = shared / union if union else 0
        if score >= 0.01:
            edges.append({
                "source": source, "target": target,
                "similarity": round(score, 3),
                "shared_topics": sorted(pair_topics[(left, right)])[:8],
                "shared_publications": shared,
            })
    edges.sort(key=lambda x: -x["similarity"])
    edges = edges[:220]

    clusters = defaultdict(int)
    for node in node_list:
        clusters[node["cluster"]] += 1

    return {
        "query": q, "total_works": payload.get("total-results", len(records)),
        "works_scanned": len(records), "pages_scanned": 1,
        "nodes": node_list, "edges": edges,
        "clusters": [{"topic": k, "institutions": v}
                     for k, v in sorted(clusters.items(), key=lambda x: -x[1])],
        "source": "Crossref", "fallback": True, "partial": False,
        "method": "Crossref author affiliation candidates connected when they appear in the same publication.",
        "scope": "Global affiliation candidates; Indian institutional identity and country are not verified.",
        "notice": "Crossref fallback metadata is not country-verified. Do not present these candidates as a confirmed Indian institutional network.",
    }


@app.get("/institute-network")
async def institute_network(q: str = Query(..., min_length=2),
                            per_page: int = 100, max_pages: int = 3):
    """India-affiliated OpenAlex graph with automatic Crossref fallback."""
    page_size = min(max(per_page, 50), 100)
    page_limit = min(max(max_pages, 1), 4)
    cursor = "*"
    works = []
    total_matching = 0
    pages_scanned = 0
    openalex_error = None

    # Primary provider: OpenAlex.
    for page_no in range(page_limit):
        params = {
            "search": q,
            "filter": "authorships.institutions.country_code:IN",
            "per-page": page_size,
            "cursor": cursor,
            "select": "id,title,publication_year,doi,authorships,topics,cited_by_count",
        }
        try:
            data = await oa_get("/works", params)
        except Exception as exc:
            openalex_error = str(getattr(exc, "detail", exc))[:300]
            break

        if page_no == 0:
            total_matching = data.get("meta", {}).get("count", 0)
        batch = data.get("results", []) or []
        if not batch:
            break
        works.extend(batch)
        pages_scanned += 1
        cursor = (data.get("meta") or {}).get("next_cursor")
        if not cursor:
            break
        if page_no < page_limit - 1:
            await asyncio.sleep(0.5)

    # Fallback if OpenAlex fails or has no matching works.
    if not works:
        try:
            fallback = await crossref_institute_network(q, rows=100)
            fallback["fallback_reason"] = openalex_error or "OpenAlex returned no matching works."
            return fallback
        except Exception as crossref_error:
            raise HTTPException(status_code=502, detail={
                "message": "OpenAlex and Crossref both failed or returned no usable data.",
                "openalex": openalex_error or "No matching works",
                "crossref": f"{type(crossref_error).__name__}: {str(crossref_error)[:250]}",
            })

    nodes = {}
    for work in works:
        topics = concepts_for(work)
        for authorship in work.get("authorships", []) or []:
            for inst in authorship.get("institutions", []) or []:
                if (inst.get("country_code") or "").upper() != "IN":
                    continue
                iid = inst.get("id")
                if not iid:
                    continue
                if iid not in nodes:
                    nodes[iid] = {
                        "id": iid, "name": inst.get("display_name") or "Unknown institution",
                        "country_code": inst.get("country_code"), "type": inst.get("type"),
                        "works": 0, "topics": set(),
                        "topic_counts": defaultdict(int), "examples": [],
                    }
                node = nodes[iid]
                node["works"] += 1
                node["topics"].update(topics)
                for topic in topics:
                    node["topic_counts"][topic] += 1
                if len(node["examples"]) < 5 and work.get("title"):
                    node["examples"].append({
                        "title": work["title"], "year": work.get("publication_year"),
                        "doi": work.get("doi"),
                    })

    node_list = []
    for node in nodes.values():
        ranked = sorted(node["topic_counts"].items(), key=lambda x: (-x[1], x[0]))
        node["topics"] = sorted(node["topics"])
        node["cluster"] = ranked[0][0] if ranked else "Other research"
        node["cluster_strength"] = ranked[0][1] if ranked else 0
        node.pop("topic_counts", None)
        node_list.append(node)

    node_list.sort(key=lambda x: (-x["works"], x["name"].casefold()))
    node_list = node_list[:55]
    cluster_sizes = defaultdict(int)
    for node in node_list:
        cluster_sizes[node["cluster"]] += 1
    top_clusters = {k for k, _ in sorted(cluster_sizes.items(), key=lambda x: -x[1])[:8]}
    for node in node_list:
        if node["cluster"] not in top_clusters:
            node["cluster"] = "Other research"

    candidate_edges = []
    best_by_node = defaultdict(list)
    for i, left in enumerate(node_list):
        left_topics = set(left["topics"])
        if not left_topics:
            continue
        for right in node_list[i + 1:]:
            right_topics = set(right["topics"])
            if not right_topics:
                continue
            common = left_topics & right_topics
            union = left_topics | right_topics
            score = len(common) / len(union) if union else 0
            if score >= 0.035 and common:
                edge = {
                    "source": left["id"], "target": right["id"],
                    "similarity": round(score, 3),
                    "shared_topics": sorted(common)[:8],
                }
                candidate_edges.append(edge)
                best_by_node[left["id"]].append(edge)
                best_by_node[right["id"]].append(edge)

    keep = set()
    for edge in candidate_edges:
        if edge["similarity"] >= 0.07:
            keep.add((edge["source"], edge["target"]))
    for institution_id, options in best_by_node.items():
        for edge in sorted(options, key=lambda x: -x["similarity"])[:3]:
            keep.add((edge["source"], edge["target"]))
    edges = [e for e in candidate_edges if (e["source"], e["target"]) in keep]
    edges.sort(key=lambda x: -x["similarity"])
    edges = edges[:220]

    clusters = defaultdict(int)
    for node in node_list:
        clusters[node["cluster"]] += 1

    return {
        "query": q, "total_works": total_matching,
        "works_scanned": len(works), "pages_scanned": pages_scanned,
        "nodes": node_list, "edges": edges,
        "clusters": [{"topic": k, "institutions": v}
                     for k, v in sorted(clusters.items(), key=lambda x: -x[1])],
        "source": "OpenAlex", "fallback": False,
        "partial": bool(openalex_error), "provider_warning": openalex_error,
        "method": "Institution nodes are grouped by their most frequent OpenAlex topic. Edges use Jaccard overlap of topic labels, with up to three strongest neighbours per institution.",
        "scope": "Indian-affiliated publication institutions only. Patent applicants and assignees require a separately ingested patent dataset.",
        "notice": "OpenAlex affiliation and topic metadata are incomplete. This is a research-discovery graph, not an exhaustive institutional census.",
    }

@app.get("/mineral-activity")
async def mineral_activity(minerals: str = Query(..., description="Comma-separated mineral names")):
    selected=[m.strip() for m in minerals.split(",") if m.strip()][:10]
    rows=[]
    for mineral in selected:
        data=await oa_get("/works",{"filter":f"title_and_abstract.search:{mineral},authorships.institutions.country_code:IN",
            "per-page":1,"select":"id"})
        rows.append({"mineral":mineral,"publications":data.get("meta",{}).get("count",0),"patents":None,
                     "patent_status":"Not connected: official patent ingestion not configured"})
    return {"results":rows,"source":"OpenAlex","notice":"Counts are search-result counts for India-affiliated works, not validated unique papers. Patent counts are intentionally unavailable rather than fabricated."}

@app.get("/gap-evidence")
async def gap_evidence(mineral: str = Query(..., min_length=2)):
    data=await oa_get("/works",{"search":f"{mineral} extraction processing beneficiation recycling India",
        "filter":"authorships.institutions.country_code:IN","per-page":30,
        "select":"id,title,publication_year,doi,authorships,topics,cited_by_count,primary_location"})
    evidence=[]
    topic_counts=defaultdict(int)
    for w in data.get("results",[]):
        for t in w.get("topics",[]) or []:
            if t.get("display_name"): topic_counts[t["display_name"]]+=1
        evidence.append({"title":w.get("title"),"year":w.get("publication_year"),"doi":w.get("doi"),
                         "url":w.get("doi") or w.get("id"),"cited_by_count":w.get("cited_by_count"),
                         "topics":[t.get("display_name") for t in (w.get("topics") or [])[:5]]})
    return {"mineral":mineral,"matched_works":data.get("meta",{}).get("count",0),
            "evidence":evidence,"topic_distribution":sorted([{"topic":k,"works":v} for k,v in topic_counts.items()],key=lambda x:x["works"],reverse=True)[:15],
            "notice":"This is evidence discovery, not a definitive gap assessment. Review abstracts, full texts, patent claims, pilot evidence and contradictory findings before asserting a research gap."}

@app.get("/news")
async def news(
    q: str = "critical minerals OR lithium OR rare earth OR graphite OR cobalt OR nickel OR mineral processing",
    limit: int = 20,
):
    """Use GDELT first and Google News RSS as a normalized fallback."""
    safe_limit = min(max(limit, 1), 50)
    clean_query = re.sub(r"\s+", " ", q).strip()[:500]
    if not clean_query:
        raise HTTPException(status_code=422, detail="Enter a news search query.")

    headers = {"User-Agent": "AeK-News/0.4 (+local research prototype)"}
    gdelt_error = None

    # Primary: GDELT DOC 2.0.
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(18.0, connect=7.0),
            headers=headers,
            follow_redirects=True,
        ) as client:
            response = await client.get(
                GDELT,
                params={
                    "query": f"({clean_query}) sourcecountry:IN",
                    "mode": "ArtList",
                    "format": "json",
                    "maxrecords": safe_limit,
                    "sort": "DateDesc",
                },
            )
            response.raise_for_status()
            payload = response.json()

        articles = []
        for item in payload.get("articles", []) or []:
            title = (item.get("title") or "").strip()
            url = (item.get("url") or "").strip()
            if not title or not url:
                continue
            articles.append({
                "title": title, "url": url,
                "domain": item.get("domain") or urlparse(url).netloc,
                "date": item.get("seendate"),
                "language": item.get("language"),
                "source_country": item.get("sourcecountry"),
            })

        if articles:
            return {
                "query": clean_query, "articles": articles[:safe_limit],
                "source": "GDELT DOC 2.0", "fallback": False,
                "providers": {"gdelt": "ok", "google_news_rss": "not_needed"},
                "notice": "Headlines are discovered from monitored news sources. Open the original publisher link for the full story.",
            }
        gdelt_error = "GDELT returned no usable articles for this query."
    except Exception as exc:
        gdelt_error = f"{type(exc).__name__}: {str(exc)[:220]}"

    # Fallback: Google News RSS India edition. No extra package is needed.
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(20.0, connect=8.0),
            headers=headers,
            follow_redirects=True,
        ) as client:
            response = await client.get(
                "https://news.google.com/rss/search",
                params={"q": clean_query, "hl": "en-IN", "gl": "IN", "ceid": "IN:en"},
            )
            response.raise_for_status()

        root = ET.fromstring(response.content)
        rss_articles = []
        for item in root.findall(".//item"):
            title = (item.findtext("title") or "").strip()
            url = (item.findtext("link") or "").strip()
            if not title or not url:
                continue
            source_element = item.find("source")
            source_name = (source_element.text or "").strip() if source_element is not None else ""
            domain = (
                urlparse(source_element.get("url", "")).netloc
                if source_element is not None and source_element.get("url")
                else urlparse(url).netloc
            )
            published = (item.findtext("pubDate") or "").strip()
            try:
                published = parsedate_to_datetime(published).astimezone(timezone.utc).isoformat()
            except Exception:
                pass
            rss_articles.append({
                "title": title, "url": url, "domain": source_name or domain,
                "date": published or None, "language": "en",
                "source_country": "IN (regional RSS edition; publisher location not verified)",
            })

        seen_urls = set()
        unique_articles = []
        for article in rss_articles:
            if article["url"] not in seen_urls:
                seen_urls.add(article["url"])
                unique_articles.append(article)

        return {
            "query": clean_query, "articles": unique_articles[:safe_limit],
            "source": "Google News RSS", "fallback": True,
            "providers": {
                "gdelt": f"unavailable: {gdelt_error}",
                "google_news_rss": "ok" if unique_articles else "ok_no_matches",
            },
            "notice": (
                "GDELT was unavailable or returned no usable matches. Headlines are from Google News RSS. "
                "The India edition is a regional search preference, not proof that every publisher is India-based. "
                "Open the original publisher link and verify the article before citing."
            ),
        }
    except Exception as rss_exc:
        raise HTTPException(status_code=502, detail={
            "message": "Both news providers failed.",
            "gdelt": gdelt_error,
            "google_news_rss": f"{type(rss_exc).__name__}: {str(rss_exc)[:220]}",
        })


@app.get("/crossref")
async def crossref(q: str = Query(..., min_length=2), rows: int = 10):
    async with httpx.AsyncClient(timeout=25, headers={"User-Agent":"AeK-Research/0.3.1 (mailto:research@example.org)"}) as client:
        r=await client.get("https://api.crossref.org/works",params={"query":q,"rows":min(max(rows,1),50)})
        r.raise_for_status(); data=r.json()
    return {"query":q,"results":[{"title":(x.get("title") or [""])[0],
        "year":(x.get("published",{}).get("date-parts") or [[None]])[0][0],
        "doi":x.get("DOI"),"authors":x.get("author",[]),"url":x.get("URL")}
        for x in data.get("message",{}).get("items",[])],
        "notice":"Crossref is global metadata. Verify Indian affiliation for each record."}



class ChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=12000)
    history: list[dict[str, str]] = Field(default_factory=list, max_length=12)
    retrieve: bool = True


async def resolve_ollama_model():
    base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    configured = os.getenv("OLLAMA_MODEL", "qwen3:4b")
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{base}/api/tags")
            response.raise_for_status()
            tags = [m.get("name") for m in response.json().get("models", []) if m.get("name")]
        if configured in tags:
            return configured, tags, False
        qwen_tags = [tag for tag in tags if tag.casefold().startswith("qwen")]
        if qwen_tags:
            # If the configured tag is stale, use the installed Qwen model with
            # the largest parameter-size token where possible.
            def size_score(tag):
                match = re.search(r"(?i)(\d+(?:\.\d+)?)b", tag)
                return float(match.group(1)) if match else 0.0
            chosen = sorted(qwen_tags, key=size_score, reverse=True)[0]
            return chosen, tags, True
        return configured, tags, False
    except Exception:
        return configured, [], False

async def ollama_chat(messages: list[dict[str, str]]) -> str:
    base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    model, available_models, auto_selected = await resolve_ollama_model()
    if available_models and model not in available_models:
        configured = os.getenv("OLLAMA_MODEL", "qwen3:4b")
        raise HTTPException(status_code=503, detail=f"No installed Qwen model was found. Configured model: {configured}. Run ollama list and set OLLAMA_MODEL to an installed tag.")
    payload = {"model": model, "messages": messages, "stream": False,
               "options": {"temperature": 0.2, "num_ctx": 8192}, "think": False}
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(180.0, connect=5.0)) as client:
            r = await client.post(f"{base}/api/chat", json=payload)
            r.raise_for_status()
            data = r.json()
            answer = (data.get("message") or {}).get("content", "").strip()
            if not answer:
                raise HTTPException(status_code=502, detail="Ollama returned an empty answer.")
            return answer
    except HTTPException:
        raise
    except httpx.ConnectError:
        raise HTTPException(status_code=503, detail=f"Cannot connect to Ollama at {base}. Start Ollama and pull {model}.")
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="The local Qwen model timed out. Try a shorter question or a smaller model.")
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail=f"Ollama returned HTTP {exc.response.status_code}. Check that model {model} is available.")

@app.get("/integrations")
async def integrations():
    """Lightweight live dependency checks; no API secrets are returned."""
    result = {"ollama": {"status": "unavailable", "model": os.getenv("OLLAMA_MODEL", "qwen3:4b")},
              "openalex": {"status": "configured", "cache_ttl_seconds": OA_CACHE_TTL},
              "crossref": {"status": "configured"}, "gdelt": {"status": "configured"},
              "geoboundaries": {"status": "configured"},
              "ip_india": {"status": "manual_or_authorised_bulk_access_required"}}
    base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    async def probe(name: str, url: str, params: dict | None = None):
        try:
            async with httpx.AsyncClient(timeout=5.0, follow_redirects=True) as client:
                response = await client.get(url, params=params)
                if response.status_code == 429:
                    return name, {"status": "rate_limited", "http_status": 429}
                response.raise_for_status()
                return name, {"status": "connected", "http_status": response.status_code}
        except httpx.TimeoutException:
            return name, {"status": "timeout"}
        except Exception as exc:
            return name, {"status": "unreachable", "error": type(exc).__name__}
    async def ollama_probe():
        try:
            model, tags, auto_selected = await resolve_ollama_model()
            configured = os.getenv("OLLAMA_MODEL", "qwen3:4b")
            if not tags:
                return {"status": "unreachable", "model": configured, "available_models": []}
            if model not in tags:
                return {"status": "model_not_pulled", "model": configured, "available_models": tags}
            return {"status": "connected", "model": model, "configured_model": configured,
                    "auto_selected": auto_selected, "available_models": tags}
        except Exception:
            return {"status": "unreachable", "model": result["ollama"]["model"]}
    checks = await asyncio.gather(
        ollama_probe(),
        probe("openalex", f"{OPENALEX}/works", {"search": "critical minerals India", "per-page": 1}),
        probe("crossref", "https://api.crossref.org/works", {"rows": 1}),
        probe("gdelt", GDELT, {"query": "critical minerals sourcecountry:IN", "mode": "ArtList", "format": "json", "maxrecords": 1}),
        probe("geoboundaries", "https://www.geoboundaries.org/api/current/gbOpen/IND/ADM1/"),
    )
    result["ollama"] = checks[0]
    for name, status in checks[1:]:
        result[name] = status
    try:
        result["bigquery"] = await asyncio.to_thread(patents_status)
        result["warehouse"] = await asyncio.to_thread(warehouse_status)
    except Exception as exc:
        result["bigquery"] = {"status": "error", "message": type(exc).__name__}
    return {"service": "AeK", "version": "1.2.0", "integrations": result,
            "note": "Provider connectivity is checked at request time. Connected does not certify data completeness. IP India patent access still requires an authorised export/API or permitted interactive access."}

@app.post("/chat")
async def chat(req: ChatRequest):
    """Ground Qwen answers in a compact set of India-affiliated OpenAlex records."""
    user_question = req.message.strip()
    context_records = []
    if req.retrieve:
        try:
            data = await oa_get("/works", {
                "search": user_question,
                "filter": "authorships.institutions.country_code:IN",
                "per-page": 8,
                "select": "id,doi,title,publication_year,authorships,topics,primary_location,cited_by_count"
            })
            for work in data.get("results", []):
                doi = work.get("doi")
                context_records.append({"title": work.get("title"), "year": work.get("publication_year"),
                    "doi": doi, "url": doi or work.get("id"),
                    "institutions": sorted({i.get("display_name") for a in work.get("authorships", [])
                        for i in (a.get("institutions") or []) if i.get("country_code") == "IN" and i.get("display_name")}),
                    "topics": [t.get("display_name") for t in (work.get("topics") or [])[:4]]})
        except HTTPException as exc:
            # If OpenAlex is throttled, allow the local model to answer transparently without live retrieval.
            if exc.status_code not in (429, 502, 503):
                raise
    system = ("You are AeK, a research assistant focused on critical minerals in India. "
        "Use only the supplied records for claims about specific Indian publications or institutions. "
        "Clearly distinguish verified evidence, inference and research hypotheses. Never invent patents, "
        "deposits, coordinates, reserves, citations or numeric counts. If evidence is absent, say so. "
        "For any source list, include title, year, institution where known, and the supplied DOI/URL. "
        "Do not claim that the retrieved sample is exhaustive.")
    history = [{"role": m.get("role"), "content": m.get("content", "")[:4000]}
               for m in req.history if m.get("role") in ("user", "assistant")][-8:]
    messages = [{"role": "system", "content": system},
                {"role": "system", "content": "India-affiliated OpenAlex records (may be empty):\n" + json.dumps(context_records, ensure_ascii=False)},
                *history, {"role": "user", "content": user_question}]
    answer = await ollama_chat(messages)
    return {"answer": answer, "model": os.getenv("OLLAMA_MODEL", "qwen3:4b"),
            "retrieved_count": len(context_records), "sources": context_records,
            "retrieval_status": "live_india_affiliated_openalex" if context_records else "no_live_records_or_provider_unavailable",
            "notice": "OpenAlex results are discovery metadata, not a complete Indian literature corpus. Verify primary sources."}


async def _citation_openalex(q: str, rows: int):
    # OpenAlex search works best with a concise bibliographic query rather than a
    # full multi-paragraph abstract. Keep enough terms to preserve the topic.
    compact = re.sub(r"\s+", " ", q).strip()[:420]
    data = await oa_get("/works", {
        "search": compact,
        "filter": "authorships.institutions.country_code:IN",
        "per-page": min(max(rows, 1), 30),
        "select": "id,doi,title,publication_year,authorships,cited_by_count,primary_location",
    })
    items = []
    for w in data.get("results", []):
        insts = sorted({
            i.get("display_name")
            for a in (w.get("authorships") or [])
            for i in (a.get("institutions") or [])
            if i.get("country_code") == "IN" and i.get("display_name")
        })
        items.append({
            "title": w.get("title"), "year": w.get("publication_year"),
            "doi": w.get("doi"), "url": w.get("doi") or w.get("id"),
            "institutions": insts,
            "authors": [a.get("author", {}).get("display_name")
                        for a in (w.get("authorships") or [])
                        if a.get("author", {}).get("display_name")],
            "cited_by_count": w.get("cited_by_count"),
            "source": "OpenAlex • India-affiliated",
        })
    return items, {"status": "ok", "returned": len(items),
                   "total_matching": data.get("meta", {}).get("count")}

async def _citation_crossref(q: str, rows: int):
    compact = re.sub(r"\s+", " ", q).strip()[:900]
    mailto = os.getenv("OPENALEX_MAILTO", "")
    headers = {"User-Agent": f"AeK-Research/1.2 (mailto:{mailto})" if mailto else "AeK-Research/1.2"}
    async with httpx.AsyncClient(timeout=httpx.Timeout(25.0, connect=8.0),
                                 headers=headers, follow_redirects=True) as client:
        response = await client.get(
            "https://api.crossref.org/works",
            params={"query.bibliographic": compact, "rows": min(max(rows, 1), 30)},
        )
        response.raise_for_status()
        payload = response.json()
    items = []
    for x in payload.get("message", {}).get("items", []):
        title = (x.get("title") or [""])[0]
        date_parts = (x.get("published", {}).get("date-parts") or
                      x.get("published-print", {}).get("date-parts") or [[None]])[0]
        doi = x.get("DOI")
        items.append({
            "title": title, "year": date_parts[0] if date_parts else None,
            "doi": doi, "url": x.get("URL") or (f"https://doi.org/{doi}" if doi else None),
            "institutions": [],
            "authors": [((a.get("given") or "") + " " + (a.get("family") or "")).strip()
                        for a in x.get("author", [])],
            "source": "Crossref • affiliation not verified",
            "container_title": (x.get("container-title") or [""])[0],
        })
    return items, {"status": "ok", "returned": len(items)}

@app.get("/citation-discovery")
async def citation_discovery(q: str = Query(..., min_length=3), rows: int = 15):
    """Query OpenAlex and Crossref independently; either provider can succeed alone."""
    q = q.strip()
    if len(q) < 3:
        raise HTTPException(status_code=422, detail="Enter at least three characters.")
    oa_task = _citation_openalex(q, rows)
    cr_task = _citation_crossref(q, rows)
    oa_result, cr_result = await asyncio.gather(oa_task, cr_task, return_exceptions=True)

    india_items, crossref_items = [], []
    providers = {}
    if isinstance(oa_result, Exception):
        if isinstance(oa_result, HTTPException):
            providers["openalex"] = {
                "status": "error", "http_status": oa_result.status_code,
                "message": str(oa_result.detail),
            }
        else:
            providers["openalex"] = {"status": "error", "message": type(oa_result).__name__}
    else:
        india_items, providers["openalex"] = oa_result

    if isinstance(cr_result, Exception):
        providers["crossref"] = {
            "status": "error",
            "http_status": cr_result.response.status_code
                if isinstance(cr_result, httpx.HTTPStatusError) else None,
            "message": (f"Crossref HTTP {cr_result.response.status_code}"
                        if isinstance(cr_result, httpx.HTTPStatusError)
                        else type(cr_result).__name__),
        }
    else:
        crossref_items, providers["crossref"] = cr_result

    if not india_items and not crossref_items:
        return {
            "query": q, "india_affiliated": [], "crossref_unverified": [],
            "providers": providers, "partial": False,
            "notice": "Both reference providers failed. Check backend connectivity and try again.",
        }

    return {
        "query": q,
        "india_affiliated": india_items,
        "crossref_unverified": crossref_items,
        "providers": providers,
        "partial": bool(providers.get("openalex", {}).get("status") == "error"
                        or providers.get("crossref", {}).get("status") == "error"),
        "notice": "OpenAlex results are India-affiliated candidates. Crossref results are global metadata and their Indian affiliation is not verified. Verify every record before citing.",
    }


# Optional BigQuery adapter. Uses Application Default Credentials (gcloud ADC).
# It introspects the public table schema so field differences fail visibly rather
# than silently returning invented patent counts.
def _bq_client():
    try:
        from google.cloud import bigquery
    except ImportError:
        raise HTTPException(status_code=503, detail="BigQuery client is not installed. Install backend requirements.")
    project = os.getenv("AEK_BQ_PROJECT") or os.getenv("GOOGLE_CLOUD_PROJECT")
    if not project:
        raise HTTPException(status_code=503, detail="Set AEK_BQ_PROJECT to your Google Cloud billing project.")
    try:
        return bigquery.Client(project=project, location=os.getenv("AEK_BQ_LOCATION", "US"))
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"BigQuery authentication failed: {type(exc).__name__}. Run gcloud auth application-default login.")

@app.get("/patents/status")
def patents_status():
    project = os.getenv("AEK_BQ_PROJECT") or os.getenv("GOOGLE_CLOUD_PROJECT")
    table = os.getenv("AEK_BQ_PATENT_TABLE", "patents-public-data.patents.publications")
    try:
        client = _bq_client()
        table_obj = client.get_table(table)
        fields = {field.name for field in table_obj.schema}
        return {
            "status": "connected", "billing_project": project,
            "source_table": table, "location": os.getenv("AEK_BQ_LOCATION", "US"),
            "row_count_metadata": table_obj.num_rows,
            "available_fields": sorted(fields),
            "india_filter_available": "country_code" in fields,
            "note": "Public Google Patents snapshot; verify dataset freshness and Indian coverage before treating counts as current.",
        }
    except HTTPException as exc:
        return {"status": "not_ready", "billing_project": project, "source_table": table,
                "message": exc.detail}
    except Exception as exc:
        return {"status": "error", "billing_project": project, "source_table": table,
                "message": f"{type(exc).__name__}: {str(exc)[:300]}"}

@app.get("/patents/search")
async def patents_search(q: str = Query(..., min_length=2), limit: int = 25):
    try:
        from google.cloud import bigquery
    except ImportError:
        raise HTTPException(status_code=503, detail="Install google-cloud-bigquery from backend/requirements.txt.")
    client = _bq_client()
    table_id = os.getenv("AEK_BQ_PATENT_TABLE", "patents-public-data.patents.publications")
    try:
        table_obj = await asyncio.to_thread(client.get_table, table_id)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Could not inspect patent table: {type(exc).__name__}: {str(exc)[:250]}")
    schema = {field.name: field for field in table_obj.schema}
    if "country_code" not in schema:
        raise HTTPException(status_code=502, detail="Patent table has no country_code field; refusing to return unfiltered global results.")
    text_fields = []
    for name in ("title_localized", "abstract_localized", "claims_localized", "description_localized"):
        field = schema.get(name)
        if not field:
            continue
        if field.field_type == "STRING" or any(child.name == "text" for child in getattr(field, "fields", [])):
            text_fields.append(name)
    if not text_fields:
        raise HTTPException(status_code=502, detail="No supported searchable title/abstract/claims fields were found in the patent table.")
    select_fields = [name for name in (
        "publication_number", "country_code", "filing_date", "grant_date",
        "priority_date", "title_localized", "abstract_localized", "assignee",
        "inventor", "family_id", "kind_code"
    ) if name in schema]
    select_sql = ", ".join(f"`{name}`" for name in select_fields)
    search_conditions = []
    for name in text_fields:
        field = schema[name]
        if field.field_type == "RECORD" and field.mode == "REPEATED":
            search_conditions.append(
                f"EXISTS (SELECT 1 FROM UNNEST(`{name}`) AS item WHERE LOWER(COALESCE(item.text, '')) LIKE @pattern)"
            )
        elif field.field_type == "STRING":
            search_conditions.append(f"LOWER(COALESCE(`{name}`, '')) LIKE @pattern")
    if not search_conditions:
        raise HTTPException(status_code=502, detail="Patent table text fields could not be queried safely.")
    where_sql = " AND (" + " OR ".join(search_conditions) + ")"
    sql = f"SELECT {select_sql} FROM `{table_id}` WHERE `country_code` = 'IN'{where_sql} LIMIT @row_limit"
    max_bytes = int(os.getenv("AEK_BQ_MAX_BYTES_BILLED", "5000000000"))
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("pattern", "STRING", f"%{q.strip().lower()}%"),
            bigquery.ScalarQueryParameter("row_limit", "INT64", min(max(limit, 1), 100)),
        ],
        maximum_bytes_billed=max_bytes,
    )
    try:
        job = await asyncio.to_thread(client.query, sql, job_config=job_config)
        result_rows = await asyncio.to_thread(lambda: list(job.result()))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"BigQuery patent query failed: {type(exc).__name__}: {str(exc)[:400]}")
    results = []
    for row in result_rows:
        def json_safe(value):
            if isinstance(value, (list, tuple)):
                return [json_safe(v) for v in value]
            if hasattr(value, "items"):
                return {str(k): json_safe(v) for k, v in value.items()}
            if hasattr(value, "isoformat"):
                return value.isoformat()
            if isinstance(value, (str, int, float, bool)) or value is None:
                return value
            return str(value)
        item = {str(k): json_safe(v) for k, v in row.items()}
        title_value = item.get("title_localized")
        if isinstance(title_value, list):
            item["title"] = next((v.get("text") for v in title_value if isinstance(v, dict) and v.get("text")), "")
        elif isinstance(title_value, str):
            item["title"] = title_value
        else:
            item["title"] = ""
        abstract_value = item.get("abstract_localized")
        if isinstance(abstract_value, list):
            item["abstract"] = " ".join(v.get("text", "") for v in abstract_value if isinstance(v, dict))
        else:
            item["abstract"] = abstract_value or ""
        results.append(item)
    return {
        "query": q, "count": len(results), "results": results,
        "source": table_id, "country_code": "IN",
        "notice": "Results are from the Google Patents public dataset snapshot, not a live IP India feed. Validate publication number, legal status, applicant and claims against official Indian patent records.",
        "bytes_billed_limit": max_bytes,
    }


def _aek_warehouse_refs():
    project = os.getenv("AEK_BQ_PROJECT") or os.getenv("GOOGLE_CLOUD_PROJECT")
    dataset = os.getenv("AEK_BQ_DATASET", "aek_research")
    if not project:
        raise HTTPException(status_code=503, detail="Set AEK_BQ_PROJECT before using the AeK research warehouse.")
    return project, dataset, f"{project}.{dataset}.openalex_works"

def _ensure_openalex_warehouse_table(client):
    from google.cloud import bigquery
    project, dataset_name, table_id = _aek_warehouse_refs()
    dataset_id = f"{project}.{dataset_name}"
    try:
        client.get_dataset(dataset_id)
    except Exception:
        dataset = bigquery.Dataset(dataset_id)
        dataset.location = os.getenv("AEK_BQ_LOCATION", "US")
        client.create_dataset(dataset, exists_ok=True)
    schema = [
        bigquery.SchemaField("work_id", "STRING", mode="REQUIRED"),
        bigquery.SchemaField("query_text", "STRING"),
        bigquery.SchemaField("title", "STRING"),
        bigquery.SchemaField("doi", "STRING"),
        bigquery.SchemaField("publication_year", "INT64"),
        bigquery.SchemaField("cited_by_count", "INT64"),
        bigquery.SchemaField("institution_names", "STRING", mode="REPEATED"),
        bigquery.SchemaField("topic_names", "STRING", mode="REPEATED"),
        bigquery.SchemaField("record_json", "STRING"),
        bigquery.SchemaField("synced_at", "TIMESTAMP"),
    ]
    client.create_table(bigquery.Table(table_id, schema=schema), exists_ok=True)
    return table_id

@app.get("/warehouse/status")
def warehouse_status():
    try:
        client = _bq_client()
        project, dataset, table_id = _aek_warehouse_refs()
        table = client.get_table(table_id)
        return {"status": "connected", "project": project, "dataset": dataset,
                "table": table_id, "rows": table.num_rows,
                "purpose": "Cached India-affiliated OpenAlex work records"}
    except HTTPException as exc:
        return {"status": "not_ready", "message": exc.detail}
    except Exception as exc:
        return {"status": "not_initialized", "message": f"{type(exc).__name__}: {str(exc)[:250]}"}

@app.post("/warehouse/openalex/sync")
async def warehouse_openalex_sync(q: str = Query(..., min_length=2), max_works: int = 200):
    """Fetch an India-affiliated OpenAlex search sample and append it to the BigQuery warehouse."""
    client = _bq_client()
    table_id = await asyncio.to_thread(_ensure_openalex_warehouse_table, client)
    target = min(max(max_works, 1), 300)
    page_size = min(target, 100)
    cursor = "*"
    fetched = []
    while len(fetched) < target:
        data = await oa_get("/works", {
            "search": q,
            "filter": "authorships.institutions.country_code:IN",
            "per-page": min(page_size, target - len(fetched)),
            "cursor": cursor,
            "select": "id,title,doi,publication_year,cited_by_count,authorships,topics",
        })
        batch = data.get("results", []) or []
        fetched.extend(batch)
        cursor = (data.get("meta") or {}).get("next_cursor")
        if not batch or not cursor:
            break
        await asyncio.sleep(0.5)

    from datetime import datetime, timezone
    rows = []
    row_ids = []
    for work in fetched[:target]:
        institutions = sorted({
            inst.get("display_name")
            for auth in (work.get("authorships") or [])
            for inst in (auth.get("institutions") or [])
            if inst.get("country_code") == "IN" and inst.get("display_name")
        })
        topics = sorted({t.get("display_name") for t in (work.get("topics") or []) if t.get("display_name")})
        wid = work.get("id")
        if not wid:
            continue
        rows.append({
            "work_id": wid, "query_text": q, "title": work.get("title"),
            "doi": work.get("doi"), "publication_year": work.get("publication_year"),
            "cited_by_count": work.get("cited_by_count"),
            "institution_names": institutions, "topic_names": topics,
            "record_json": json.dumps(work, ensure_ascii=False, separators=(",", ":")),
            "synced_at": datetime.now(timezone.utc).isoformat(),
        })
        row_ids.append(wid)
    errors = await asyncio.to_thread(client.insert_rows_json, table_id, rows, row_ids=row_ids)
    if errors:
        raise HTTPException(status_code=502, detail={"message": "BigQuery rejected one or more rows.", "errors": errors[:5]})
    return {
        "status": "synced", "query": q, "fetched": len(fetched[:target]),
        "inserted": len(rows), "table": table_id,
        "note": "This is a query-scoped sample of India-affiliated OpenAlex records, not a full mirror of OpenAlex. Repeated syncs can append duplicate work IDs; deduplicate by work_id when analysing.",
    }

@app.get("/warehouse/openalex/search")
async def warehouse_openalex_search(q: str = Query(..., min_length=2), limit: int = 50):
    try:
        from google.cloud import bigquery
    except ImportError:
        raise HTTPException(status_code=503, detail="Install google-cloud-bigquery from backend/requirements.txt.")
    client = _bq_client()
    project, dataset, table_id = _aek_warehouse_refs()
    try:
        client.get_table(table_id)
    except Exception:
        raise HTTPException(status_code=404, detail="The BigQuery OpenAlex warehouse is not initialized. Run POST /warehouse/openalex/sync?q=...")
    sql = f"""SELECT work_id, title, doi, publication_year, cited_by_count,
       institution_names, topic_names, synced_at
       FROM `{table_id}`
       WHERE LOWER(COALESCE(title, '')) LIKE @pattern
          OR EXISTS (SELECT 1 FROM UNNEST(topic_names) AS topic WHERE LOWER(topic) LIKE @pattern)
       QUALIFY ROW_NUMBER() OVER (PARTITION BY work_id ORDER BY synced_at DESC) = 1
       ORDER BY publication_year DESC
       LIMIT @row_limit"""
    config = bigquery.QueryJobConfig(query_parameters=[
        bigquery.ScalarQueryParameter("pattern", "STRING", f"%{q.strip().lower()}%"),
        bigquery.ScalarQueryParameter("row_limit", "INT64", min(max(limit, 1), 100)),
    ], maximum_bytes_billed=int(os.getenv("AEK_BQ_MAX_BYTES_BILLED", "5000000000")))
    try:
        job = await asyncio.to_thread(client.query, sql, job_config=config)
        rows = await asyncio.to_thread(lambda: list(job.result()))
        results = []
        for row in rows:
            results.append({k: (v.isoformat() if hasattr(v, "isoformat") else list(v) if isinstance(v, tuple) else v)
                            for k, v in row.items()})
        return {"query": q, "count": len(results), "results": results,
                "source": table_id, "notice": "Deduplicated by OpenAlex work ID within the synced query sample."}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"BigQuery warehouse search failed: {type(exc).__name__}: {str(exc)[:300]}")

# Government-reported state / block evidence. These are not point coordinates.
# Keep evidence class explicit so exploration targets are not misrepresented as reserves.
DEPOSIT_EVIDENCE = [
 {"state":"Gujarat","district":"Sabarkantha","block":"Nadri","minerals":["Tin","Tungsten","Tantalum","Niobium"],"stage":"G3","kind":"GSI exploration block","source":"https://www.pib.gov.in/PressReleasePage.aspx?PRID=2042603"},
 {"state":"Arunachal Pradesh","district":"East Kameng","block":"Seppa","minerals":["Tantalum","Cesium"],"stage":"G4","kind":"GSI exploration block","source":"https://www.pib.gov.in/PressReleasePage.aspx?PRID=2042603"},
 {"state":"Rajasthan","district":"Alwar","block":"Dadikar, Harsora and Khairthal","minerals":["REE","Rare metals","Tungsten","Tin","Niobium","Beryllium","Tantalum","Hafnium"],"stage":"G4","kind":"GSI exploration block","source":"https://www.pib.gov.in/PressReleasePage.aspx?PRID=2042603"},
 {"state":"Chhattisgarh","district":"Gaurella-Pendra-Murmur and Korba","block":"Uran-Kotmi Khurd","minerals":["Niobium","Tantalum","REE","Lithium"],"stage":"G4","kind":"GSI exploration block","source":"https://www.pib.gov.in/PressReleasePage.aspx?PRID=2042603"},
 {"state":"Bihar","district":"Jamui","block":"Kairi-Jhura-Murbaro","minerals":["Lithium","Niobium","Tantalum","REE","Rare metals"],"stage":"G4","kind":"GSI exploration block","source":"https://www.pib.gov.in/PressReleasePage.aspx?PRID=2042603"},
 {"state":"Karnataka","district":"Chitradurga","block":"Chikjajur-Janakal","minerals":["Lithium","Cesium","Niobium","Tantalum","Tungsten"],"stage":"G4","kind":"GSI exploration block","source":"https://www.pib.gov.in/PressReleasePage.aspx?PRID=2042603"},
 {"state":"Rajasthan","district":"Nagaur","block":"Rewat Hill","minerals":["Niobium","Tantalum"],"stage":"GSI resource established","kind":"Reported resource","detail":"16.42 million tonnes at an average grade of 144 ppm (Nb+Ta)2O5 at 100 ppm cut-off","source":"https://www.pib.gov.in/PressReleasePage.aspx?PRID=2042603"},
 {"state":"Jammu and Kashmir","district":"Reasi","block":"Salal-Haimana","minerals":["Lithium"],"stage":"G3 exploration / inferred resource announcement","kind":"Reported lithium resource","detail":"GSI announced 5.9 million tonnes of inferred lithium ore resource; not equivalent to economically mineable reserves","source":"https://www.pib.gov.in/PressReleasePage.aspx?PRID=1907239"},
 {"state":"Odisha","district":"State-level","block":"Cobalt and nickel occurrences associated with copper ores","minerals":["Cobalt","Nickel"],"stage":"State-level occurrence reference","kind":"Reported occurrence","source":"https://www.pib.gov.in/PressReleasePage.aspx?PRID=2041804"},
 {"state":"Jharkhand","district":"State-level","block":"Cobalt and nickel occurrences associated with copper ores","minerals":["Cobalt","Nickel"],"stage":"State-level occurrence reference","kind":"Reported occurrence","source":"https://www.pib.gov.in/PressReleasePage.aspx?PRID=2041804"},
 {"state":"Andhra Pradesh","district":"Coastal placer belts","block":"Monazite-bearing heavy mineral sands","minerals":["REE"],"stage":"State-level occurrence reference","kind":"Reported occurrence","source":"https://www.pib.gov.in/PressReleasePage.aspx?PRID=2041804"},
 {"state":"Karnataka","district":"State-level","block":"Rare-earth-bearing occurrences","minerals":["REE"],"stage":"State-level occurrence reference","kind":"Reported occurrence","source":"https://www.pib.gov.in/PressReleasePage.aspx?PRID=2041804"},
 {"state":"Odisha","district":"Coastal placer belts","block":"Monazite-bearing heavy mineral sands","minerals":["REE"],"stage":"State-level occurrence reference","kind":"Reported occurrence","source":"https://www.pib.gov.in/PressReleasePage.aspx?PRID=2041804"},
 {"state":"Kerala","district":"Coastal placer belts","block":"Monazite-bearing heavy mineral sands","minerals":["REE"],"stage":"State-level occurrence reference","kind":"Reported occurrence","source":"https://www.pib.gov.in/PressReleasePage.aspx?PRID=2041804"},
]

@app.get("/deposits")
def deposits(states: str = "", mineral: str = ""):
    selected_states={x.strip().casefold() for x in states.split(",") if x.strip()}
    selected_mineral=mineral.strip().casefold()
    rows=DEPOSIT_EVIDENCE
    if selected_states:
        rows=[r for r in rows if r["state"].casefold() in selected_states]
    if selected_mineral:
        rows=[r for r in rows if any(selected_mineral in m.casefold() for m in r["minerals"])]
    return {"records":rows,"count":len(rows),
            "notice":"Government-reported GSI exploration blocks, reported resources and state-level occurrence references. G3/G4 exploration targets are not proved reserves. State-level records are not deposit-point coordinates; no exact point is inferred.",
            "sources":["https://www.pib.gov.in/PressReleasePage.aspx?PRID=2042603","https://www.pib.gov.in/PressReleasePage.aspx?PRID=2041804","https://www.pib.gov.in/PressReleasePage.aspx?PRID=1907239"]}

@app.get("/india/states")
async def india_states():
    """Proxy current geoBoundaries India ADM1 simplified GeoJSON."""
    try:
        async with httpx.AsyncClient(timeout=45,follow_redirects=True) as client:
            meta_r=await client.get("https://www.geoboundaries.org/api/current/gbOpen/IND/ADM1/")
            meta_r.raise_for_status()
            meta=meta_r.json()
            if isinstance(meta,list): meta=meta[0]
            url=meta.get("simplifiedGeometryGeoJSON") or meta.get("gjDownloadURL")
            geo_r=await client.get(url); geo_r.raise_for_status()
            geo=geo_r.json()
        return {"type":"FeatureCollection","features":geo.get("features",[]),
                "metadata":{"source":"geoBoundaries gbOpen India ADM1","year":meta.get("boundaryYearRepresented"),
                            "license":meta.get("boundaryLicense"),"source_url":meta.get("boundarySourceURL"),
                            "attribution":"geoBoundaries; check source licence before redistribution."}}
    except Exception as e:
        raise HTTPException(status_code=502,detail=f"India boundary service unavailable: {type(e).__name__}")
