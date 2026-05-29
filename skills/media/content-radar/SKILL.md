---
name: content-radar
description: "Scrape tech/AI media, surface trends, generate channel content ideas."
version: 1.0.0
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [content, ideation, research, web, scraping, newsletter, short-form, youtube, tiktok]
    category: media
    related_skills: [youtube-content, ideation]
    requires_toolsets: []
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

**Optional enrichment — social trend signal.** If a social-listening tool (e.g.
LunarCrush) is connected, pull topic/keyword time-series for the niche to rank
angles by momentum (rising vs. saturated). Treat this as a tiebreaker, not the
primary source.

## Workflow

1. **Resolve config** — niche, formats, output_dir, count (defaults above).
2. **Scrape** via Path A or B. Aim for 15–40 raw items.
3. **Cluster into angles** — group items into 3–6 storylines. A good angle has a
   clear *why now* (a release, a number, a shift, a debate).
4. **Score angles** — by freshness, audience fit, and (if available) social
   momentum. Keep the top angles that cover `count` ideas.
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
