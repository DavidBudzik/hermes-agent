---
name: content-radar
description: "Scrape tech/AI media, surface trends, generate channel content ideas."
version: 1.0.0
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [content, ideation, research, web, scraping, newsletter, short-form, youtube, tiktok, lunarcrush, social-momentum]
    category: media
    related_skills: [youtube-content, ideation]
    requires_toolsets: []
    optional_mcp: [lunarcrush]
---

# Content Radar

## When to use

Use when the user asks for content ideas, "what should I post/write about", a
newsletter topic list, short-form (TikTok/Reels/Shorts) hooks, a content
calendar, or wants to know "what's trending" in their niche. Also runs well on a
cron schedule (e.g. every Monday morning) to deliver a fresh idea batch.

Default niche is **Tech / AI / coding**. Two output formats are produced by
default: **newsletter/blog** and **short-form**. Both the niche and formats are
configurable (see Config).

## What it does

1. **Scrape** recent items from the user's niche across the web.
2. **Cluster** them into the 3–6 strongest *angles* (the storylines worth
   covering), not just a list of links.
3. **Generate** concrete, ready-to-produce content ideas per angle, in the
   requested formats.
4. **Save** a dated markdown brief to the output folder.

## Inputs

- **niche** (default `tech-ai-coding`) — what to scrape and ideate on.
- **formats** (default `newsletter,short-form`) — any of: `newsletter`,
  `short-form`, `youtube`, `x-thread`.
- **output_dir** (default `~/.claude/projects/content-radar/`) — where briefs
  are written, as `YYYY-MM-DD-content-radar.md`.
- **count** (default `8`) — number of ideas to generate.

## Scraping — two paths

The skill works in two kinds of environment. Pick whichever is available; prefer
the agent tools when present because they handle auth, rendering, and rate limits.

**Path A — agent web tools (preferred).** Use the agent's `web_search` /
`web_fetch` toolset (Firecrawl-backed in Hermes via Nous Portal). Run several
targeted queries for the niche, e.g. for tech/AI:

- `"AI model releases <current month/year>"`
- `"trending open source developer tools this week"`
- `"AI agents news <current month/year>"`
- `"<niche keyword> launch OR announcement"`

Then `web_fetch` the 3–5 most promising result URLs to get specifics (names,
numbers, dates) rather than ideating from headlines alone.

**Path B — no-API-key scraper (fallback).** When the agent has no web toolset
but the host allows direct egress, use the bundled script. `SKILL_DIR` is the
directory containing this SKILL.md.

```bash
# JSON digest from the default tech/AI source pack (HN, arXiv, TechCrunch,
# The Verge, Ars Technica, GitHub Trending)
python3 SKILL_DIR/scripts/scrape_sources.py --limit 10

# Human-readable text digest
python3 SKILL_DIR/scripts/scrape_sources.py --text

# Pick specific sources
python3 SKILL_DIR/scripts/scrape_sources.py --sources hn,arxiv,github

# Custom source pack for a different niche
python3 SKILL_DIR/scripts/scrape_sources.py --config my_sources.json
```

`scrape_sources.py` uses only the standard library and skips any unreachable
source (noting it on stderr) so a run always produces output. For a different
niche, pass `--config` with a JSON map of `{key: [label, type, url]}` where
`type` is `"rss"` or `"hn"`.

## Enrichment — LunarCrush social momentum (optional)

When the LunarCrush MCP server is connected **with a valid API key /
subscription**, use it to rank candidate angles by real social momentum (rising
vs. saturated) instead of guessing. This turns "what's new" into "what's new AND
gaining attention" — the difference between an idea that lands and one that's
already played out.

> **Requires a key.** Without a LunarCrush subscription every call returns
> "Subscription required". If so, skip this whole section and rank angles on
> freshness + audience fit alone (Workflow step 4). Never block the run on it,
> and never invent metrics.
>
> **Setup:** get a key from https://lunarcrush.com/pricing, then attach it to the
> LunarCrush MCP server in your Hermes config (the server's `env`/headers, e.g.
> `LUNARCRUSH_API_KEY`). Verify with the server's `auth` tool — it should report
> an active subscription instead of "Not authenticated".

Topics accept arbitrary strings, so tech/AI works (e.g. `artificial
intelligence`, `ai agents`, `openai`, `nvidia`, `$nvda`). Useful calls:

- **Snapshot a topic** — `topic(topic="ai agents")` → current `interactions`,
  `posts_active`, `contributors_active`, `sentiment`, `social_dominance`,
  `topic_rank`. Good for a one-shot "how big is this right now".
- **Momentum (the important one)** — `topic_time_series(topic="ai agents",
  interval="1m", metrics=["interactions","posts_created","sentiment",
  "contributors_active"])`. Compare the last few points to the start of the
  window: rising interactions + rising creators = an angle on the way up.
- **Exact phrase** — `keyword_time_series(keyword="<phrase>", interval="1m")`
  when an angle hinges on a specific term, optionally per `network`
  (x, tiktok, youtube, reddit, news) to match your platform.
- **What's hot in the category** — `list(category="technology-brands",
  sort="interactions", limit=20)` to discover topics you didn't scrape.
- **Driving narrative** — `topic_posts(topic="ai agents", interval="1w",
  limit=20)` to see the actual posts powering the metric (great raw material
  for hooks).

**Momentum heuristic** — for each candidate angle, map it to its closest
LunarCrush topic/keyword, pull the `1m` time series, and tag it:

- 📈 **Rising** — interactions and `contributors_active` trending up over the
  window. Prioritize these.
- 🔥 **Peaking** — very high interactions but flat/declining slope. Cover fast or
  find a contrarian take.
- 💤 **Saturated/declining** — high volume, falling slope. Skip or go niche.
- 🌱 **Emerging** — low absolute volume but sharp upward slope. High-upside bet.

Record the tag + the key numbers next to each angle in the brief so the ranking
is auditable. Match `network` to the user's platform when it matters
(short-form → tiktok/youtube; newsletter → news/x).

## Workflow

1. **Resolve config** — niche, formats, output_dir, count (defaults above).
2. **Scrape** via Path A or B. Aim for 15–40 raw items.
3. **Cluster into angles** — group items into 3–6 storylines. A good angle has a
   clear *why now* (a release, a number, a shift, a debate).
4. **Score angles** — by freshness, audience fit, and (if a LunarCrush key is
   configured) social momentum via the Enrichment section's heuristic. Prefer
   📈 Rising and 🌱 Emerging angles; tag each kept angle. Keep the top angles
   that cover `count` ideas.
5. **Generate ideas** in the requested formats using the templates in
   `references/idea-formats.md`. Every idea must be specific (real names, real
   numbers) and immediately producible — no generic "Top 5 AI tools" filler.
6. **Write the brief** to `output_dir/YYYY-MM-DD-content-radar.md`. Create the
   folder if missing. Include source links so the user can fact-check.
7. **Summarize** the top 3 ideas back to the user in chat. If running on cron,
   deliver the brief to the configured platform.

## Quality bar

- Specific over generic: "Google's Antigravity ships one agent harness across 4
  surfaces" beats "AI agents are evolving".
- Each idea names its hook, its angle, and its source.
- Cite sources. Never fabricate a release, number, or quote — if scraping failed,
  say so and generate fewer, evergreen ideas instead of inventing news.

## Config

Store defaults in `~/.claude/projects/content-radar/config.json` (optional):

```json
{
  "niche": "tech-ai-coding",
  "formats": ["newsletter", "short-form"],
  "count": 8,
  "output_dir": "~/.claude/projects/content-radar"
}
```

## Cron example

Natural-language cron the user can ask Hermes to schedule:

> "Every Monday at 8am, run content-radar for tech/AI and send the brief to my
> Telegram."
