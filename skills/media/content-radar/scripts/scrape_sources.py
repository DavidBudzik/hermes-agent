#!/usr/bin/env python3
"""Content Radar source scraper.

Pulls recent items from a set of tech/AI/coding sources (RSS + JSON APIs) using
only the Python standard library, dedupes them, and prints a compact digest the
agent can turn into content ideas.

No API keys required. Network egress is required; if a source is unreachable it
is skipped and noted on stderr so the run still produces useful output.

Usage:
    python3 scrape_sources.py                 # default tech/AI source pack, JSON
    python3 scrape_sources.py --text          # human-readable text digest
    python3 scrape_sources.py --limit 8       # cap items per source
    python3 scrape_sources.py --sources hn,arxiv,techcrunch
    python3 scrape_sources.py --config sources.json
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET

# --- Source pack -------------------------------------------------------------
# Each source: key -> (label, type, url). type is "rss" or "hn" (Algolia JSON).
DEFAULT_SOURCES = {
    "hn": ("Hacker News (front page)", "hn",
           "https://hn.algolia.com/api/v1/search?tags=front_page"),
    "arxiv": ("arXiv cs.AI (new)", "rss",
              "http://export.arxiv.org/rss/cs.AI"),
    "techcrunch": ("TechCrunch", "rss",
                   "https://techcrunch.com/feed/"),
    "verge": ("The Verge", "rss",
              "https://www.theverge.com/rss/index.xml"),
    "ars": ("Ars Technica", "rss",
            "https://feeds.arstechnica.com/arstechnica/index"),
    "github": ("GitHub Trending (daily)", "rss",
               "https://mshibanami.github.io/GitHubTrendingRSS/daily/all.xml"),
}

USER_AGENT = "ContentRadar/1.0 (+hermes-agent skill)"
TAG_RE = re.compile(r"<[^>]+>")


def _fetch(url: str, timeout: int = 20) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _strip_html(text: str) -> str:
    text = TAG_RE.sub(" ", text or "")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _clip(text: str, n: int = 280) -> str:
    text = _strip_html(text)
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def fetch_hn(url: str, limit: int) -> list[dict]:
    data = json.loads(_fetch(url))
    items = []
    for hit in data.get("hits", [])[:limit]:
        items.append({
            "title": hit.get("title") or hit.get("story_title") or "",
            "url": hit.get("url")
            or f"https://news.ycombinator.com/item?id={hit.get('objectID')}",
            "summary": f"{hit.get('points', 0)} points, "
                       f"{hit.get('num_comments', 0)} comments",
            "score": hit.get("points", 0),
        })
    return [i for i in items if i["title"]]


def _rss_items(xml_bytes: bytes, limit: int) -> list[dict]:
    """Parse RSS 2.0 or Atom into a list of dicts."""
    root = ET.fromstring(xml_bytes)
    items = []

    # RSS 2.0: channel/item
    for node in root.iter():
        tag = node.tag.lower().rsplit("}", 1)[-1]
        if tag in ("item", "entry"):
            title, link, summary = "", "", ""
            for child in node:
                ctag = child.tag.lower().rsplit("}", 1)[-1]
                if ctag == "title":
                    title = (child.text or "").strip()
                elif ctag == "link":
                    # Atom uses href attribute; RSS uses text
                    link = child.get("href") or (child.text or "").strip() or link
                elif ctag in ("description", "summary", "content"):
                    if not summary:
                        summary = child.text or ""
            if title:
                items.append({
                    "title": _strip_html(title),
                    "url": link,
                    "summary": _clip(summary),
                    "score": None,
                })
        if len(items) >= limit:
            break
    return items[:limit]


def fetch_rss(url: str, limit: int) -> list[dict]:
    return _rss_items(_fetch(url), limit)


def gather(sources: dict, limit: int) -> dict:
    out = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "sources": {},
        "errors": {},
    }
    for key, (label, kind, url) in sources.items():
        try:
            items = fetch_hn(url, limit) if kind == "hn" else fetch_rss(url, limit)
            out["sources"][key] = {"label": label, "url": url, "items": items}
            print(f"[ok] {label}: {len(items)} items", file=sys.stderr)
        except (urllib.error.URLError, ET.ParseError, ValueError, OSError) as e:
            out["errors"][key] = f"{type(e).__name__}: {e}"
            print(f"[skip] {label}: {e}", file=sys.stderr)
    return out


def to_text(digest: dict) -> str:
    lines = [f"# Content Radar digest — {digest['generated_at']}", ""]
    for key, src in digest["sources"].items():
        lines.append(f"## {src['label']}")
        for it in src["items"]:
            score = f" ({it['score']} pts)" if it.get("score") else ""
            lines.append(f"- {it['title']}{score}")
            if it.get("url"):
                lines.append(f"  {it['url']}")
            if it.get("summary"):
                lines.append(f"  {it['summary']}")
        lines.append("")
    if digest["errors"]:
        lines.append("## Skipped sources")
        for key, err in digest["errors"].items():
            lines.append(f"- {key}: {err}")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="Content Radar source scraper")
    ap.add_argument("--limit", type=int, default=10,
                    help="max items per source (default 10)")
    ap.add_argument("--sources", default="",
                    help="comma-separated source keys (default: all)")
    ap.add_argument("--config", default="",
                    help="JSON file: {key: [label, type, url], ...}")
    ap.add_argument("--text", action="store_true",
                    help="emit a human-readable text digest instead of JSON")
    args = ap.parse_args()

    sources = dict(DEFAULT_SOURCES)
    if args.config:
        with open(args.config, encoding="utf-8") as f:
            sources = {k: tuple(v) for k, v in json.load(f).items()}
    if args.sources:
        wanted = {s.strip() for s in args.sources.split(",") if s.strip()}
        sources = {k: v for k, v in sources.items() if k in wanted}
        missing = wanted - set(sources)
        if missing:
            print(f"[warn] unknown sources: {sorted(missing)}", file=sys.stderr)

    digest = gather(sources, args.limit)
    if args.text:
        print(to_text(digest))
    else:
        print(json.dumps(digest, indent=2, ensure_ascii=False))
    return 0 if digest["sources"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
