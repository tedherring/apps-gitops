"""forum-miner — search motorcycle builder/repair forums for pain signals.

v0: queries Reddit's public search JSON across builder-heavy subreddits,
scores threads by pain keywords, renders a simple HTML report. Read-only,
no auth. Metrics on /metrics for Prometheus.
"""

import asyncio
from html import escape

import httpx
from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse, PlainTextResponse
from prometheus_client import Counter, generate_latest

app = FastAPI(title="forum-miner")

SEARCHES = Counter("forumminer_searches_total", "Search requests", ["query"])

SUBREDDITS = [
    "motorcycles",
    "custommotorcycles",
    "bikewrench",
    "sportbikes",
    "AdventureBikes",
    "mechanicadvice",
]

PAIN_KEYWORDS = [
    "work order", "track", "tracking", "spreadsheet", "parts", "inventory",
    "customer", "paper", "record", "records", "invoice", "quote", "shop",
    "software", "system", "app", "manage", "management", "dyno", "tune",
    "history", "lost", "find", "organiz", "document", "log",
]

QUERIES = [
    "shop software",
    "work order tracking",
    "parts inventory",
    "customer records",
    "build tracking",
    "service history",
    "how do you track",
]

REDDIT_UA = {"User-Agent": "forum-miner/0.1 (homelab research tool)"}

# The full query set fans out to 42 pullpush calls — cache it so page
# loads and probes aren't brutal.
import time
_cache = {"ts": 0, "data": []}
CACHE_TTL = 900  # 15 min


async def cached_searches(queries: list[str]) -> list[dict]:
    key = ",".join(queries)
    if _cache["data"] and time.time() - _cache["ts"] < CACHE_TTL and _cache.get("key") == key:
        return _cache["data"]
    data = await run_searches(queries)
    _cache.update(ts=time.time(), data=data, key=key)
    return data


def score(text: str) -> int:
    t = text.lower()
    return sum(t.count(k) for k in PAIN_KEYWORDS)


# pullpush.io is a Pushshift mirror of Reddit — no auth, and historical
# threads are arguably better pain signal than fresh posts anyway.
PULLPUSH_URL = "https://api.pullpush.io/reddit/search/submission/"


async def search_reddit(client: httpx.AsyncClient, subreddit: str, query: str) -> list[dict]:
    try:
        r = await client.get(PULLPUSH_URL, params={
            "subreddit": subreddit, "q": query, "size": 15,
        }, timeout=20)
        r.raise_for_status()
        return r.json().get("data", [])
    except Exception:
        return []


async def run_searches(queries: list[str]) -> list[dict]:
    seen, out = set(), []
    async with httpx.AsyncClient() as client:
        tasks = [search_reddit(client, sub, q) for sub in SUBREDDITS for q in queries]
        for children in await asyncio.gather(*tasks):
            for p in children:
                pid = p.get("id")
                if not pid or pid in seen:
                    continue
                seen.add(pid)
                text = f"{p.get('title','')} {p.get('selftext','')[:500]}"
                permalink = p.get("permalink") or f"/r/{p.get('subreddit','')}/comments/{pid}/"
                out.append({
                    "title": p.get("title", ""),
                    "subreddit": p.get("subreddit", ""),
                    "url": "https://reddit.com" + permalink,
                    "score_num": score(text),
                    "comments": p.get("num_comments", 0),
                    "created": p.get("created_utc", 0),
                })
    out.sort(key=lambda x: (-x["score_num"], -x["comments"]))
    return out[:40]


@app.get("/api/search")
async def api_search(q: str = Query(default=",".join(QUERIES))):
    queries = [x.strip() for x in q.split(",") if x.strip()]
    SEARCHES.labels(query=q[:50]).inc()
    return {"results": await cached_searches(queries)}


@app.get("/", response_class=HTMLResponse)
async def index():
    results = await cached_searches(QUERIES)
    rows = []
    for r in results:
        rows.append(
            f'<tr><td>{r["score_num"]}</td>'
            f'<td><a href="{escape(r["url"])}">{escape(r["title"])}</a></td>'
            f'<td>r/{escape(r["subreddit"])}</td>'
            f'<td>{r["comments"]}</td></tr>'
        )
    return f"""<!doctype html><meta charset=utf-8><title>forum-miner</title>
<h1>forum-miner</h1>
<p>Motorcycle builder/repair forum pain signals — {len(results)} threads scored.</p>
<table border=1 cellpadding=4 cellspacing=0>
<tr><th>score</th><th>thread</th><th>sub</th><th>comments</th></tr>
{''.join(rows)}
</table>"""


@app.get("/healthz")
async def healthz():
    return {"ok": True}


@app.get("/metrics", response_class=PlainTextResponse)
async def metrics():
    return generate_latest()
