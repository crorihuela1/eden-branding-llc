# Glen Ridge Modernization Advocacy — Eden Branding LLC

A standalone package that positions Eden Branding LLC as a **community advocate
for modernizing the Borough of Glen Ridge, NJ (07028)** — improving the
experience for the city and its citizens (permitting, renovations, gas-lamp
streetscape, water/sewer infrastructure, the train commute, downtown vitality,
and resilience) **without erasing what makes Glen Ridge worth protecting.**

Everything here is designed to **stay current** ("always refreshing"): the
advocate agent re-pulls live public sources on every run, and the dataset
regenerates with a single command.

## What's in the box

| Path | What it is |
|---|---|
| `agent/glen-ridge-modernization-advocate.md` | **The agent application.** A community-advocate agent (frontmatter + system prompt) with a **Refresh Protocol** that re-pulls live borough sources before every deliverable, triages resident pain points by topic, and drafts council-ready language. |
| `research/market-research.md` | **Market research & addressable opportunity** — borough profile, five documented pain points, and a transparent TAM/SAM/SOM sizing of the modernization work. Fully sourced. |
| `artifact/glen-ridge-modernization-brief.html` | **The distinct artifact** — a self-contained, printable one-page brief. Open in any browser; use *Print → Save as PDF* to share. No build step, no dependencies. |
| `data/glen-ridge-addresses-sentiment.csv` / `.json` | **The dataset** — 160 records pairing real Glen Ridge addresses with a topic, sentiment label/score, and a plain-language "sentence." |
| `scripts/generate_sentiment_dataset.py` | Regenerates the dataset (real geography, modeled sentiment). |
| `scripts/refresh.sh` | The **"always updating"** primitive: regenerates the dataset with today's date and prints the live-source checklist the agent must re-pull. |

## Quick start

```bash
# 1) Refresh the dataset + print the live-source checklist
cd glen-ridge-advocacy/scripts
./refresh.sh                      # or: ROWS=250 SEED=7 ./refresh.sh

# 2) Open the artifact
open ../artifact/glen-ridge-modernization-brief.html   # macOS
# xdg-open on Linux / double-click on Windows

# 3) Run the advocate agent
# Point your Claude Code / Agent SDK agent loader at:
#   agent/glen-ridge-modernization-advocate.md
# It will run its Refresh Protocol (re-pull borough sources) before advocating.
```

## How "always refreshing" works

1. **Agent layer** — `glen-ridge-modernization-advocate.md` runs a *Refresh
   Protocol* first thing on every engagement: re-pull `glenridgenj.org`
   (Building Dept., Planning Board minutes, Public Works), Municode (Building
   Code 15.04 / Zoning 17), local press (last 90 days), and Census QuickFacts;
   diff against its baseline; timestamp every deliverable.
2. **Data layer** — `refresh.sh` / the generator re-stamp and regenerate the
   address+sentiment corpus so it never goes stale. Wire it to cron or CI for a
   perpetual refresh.

## Honesty & guardrails

- **Sentiment data is synthetic & representative.** The streets, ZIP, and number
  ranges are real Glen Ridge geography; the individual sentiments are *modeled
  archetypes*, **not** opinions collected from the real residents at those
  addresses. Replace with real survey/intake data before any public-facing or
  decision-making use. No real names are ever paired with sentiments.
- **Sizing figures are transparent estimates**, not official borough data;
  assumptions are shown in `research/market-research.md` so they can be
  challenged.
- Every deliverable separates **cited fact** from **modeled sample** from
  **proposal**.

## Primary sources

Borough of Glen Ridge (Building Department, Public Works, Planning Board
minutes, 2020 Master Plan Reexamination), Municode (Building Code 15.04 / Zoning
Title 17), U.S. Census QuickFacts for Glen Ridge borough, and ZIP 07028
demographic/housing profiles. Full links are listed in
`research/market-research.md`.

---
*Eden Branding LLC — Civic Modernization Practice. This package advocates and
informs; it does not impersonate the borough or claim official authority.*
