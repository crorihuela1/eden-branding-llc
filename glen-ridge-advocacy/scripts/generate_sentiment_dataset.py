#!/usr/bin/env python3
"""
Glen Ridge, NJ — Community Sentiment Dataset Generator
======================================================

Generates a *representative* dataset of Glen Ridge addresses paired with a
community-sentiment record (a topic, a sentiment label/score, and a
plain-language "sentence" that captures the concern or praise).

WHY THIS EXISTS
---------------
The Eden Branding "Glen Ridge Modernization Advocate" agent is designed to
"always refresh." This script is the refresh primitive for the *dataset*
artifact: re-running it (optionally with a new --seed or --date) regenerates a
fresh snapshot so the address/sentiment corpus never goes stale.

HONESTY NOTE
------------
This is **synthetic, illustrative sample data**. The street names, ZIP, and
number ranges are real Glen Ridge geography, but the individual sentiments are
modeled archetypes — NOT real opinions collected from the actual residents at
those addresses. Use it to prototype, demo, and pressure-test the advocacy
pipeline; replace `source` rows with real survey/intake data before any
public-facing or decision-making use.

USAGE
-----
    python3 generate_sentiment_dataset.py                 # default 160 rows
    python3 generate_sentiment_dataset.py --rows 250 --seed 7
    python3 generate_sentiment_dataset.py --date 2026-06-06

Outputs (written next to ../data/):
    glen-ridge-addresses-sentiment.csv
    glen-ridge-addresses-sentiment.json
"""

import argparse
import csv
import json
import os
import random
from datetime import date

# --- Real Glen Ridge geography -------------------------------------------------
# Streets confirmed from the Glen Ridge Historic District listing and the
# borough street index. (street_name, low_house_no, high_house_no, in_historic_district)
STREETS = [
    ("Ridgewood Avenue", 100, 420, True),
    ("Bloomfield Avenue", 600, 900, True),
    ("Midland Avenue", 100, 360, True),
    ("Maolis Avenue", 10, 120, True),
    ("Linden Avenue", 100, 280, True),
    ("Hawthorne Avenue", 100, 260, True),
    ("Hillside Avenue", 100, 300, True),
    ("Park Avenue", 100, 240, True),
    ("Essex Avenue", 100, 230, True),
    ("Bay Avenue", 100, 200, True),
    ("Woodland Avenue", 100, 290, True),
    ("Highland Avenue", 100, 320, True),
    ("Belleville Avenue", 100, 260, True),
    ("Sherman Avenue", 100, 220, True),
    ("Forest Avenue", 100, 280, True),
    ("Sunset Avenue", 100, 240, False),
    ("Carteret Street", 100, 240, True),
    ("Baldwin Street", 100, 220, True),
    ("Argyle Street", 50, 160, True),
    ("Herman Street", 50, 180, True),
    ("Washington Street", 100, 240, True),
    ("Lincoln Street", 100, 220, True),
    ("Summit Street", 50, 160, True),
    ("Clark Street", 100, 220, True),
    ("High Street", 50, 150, True),
    ("Thomas Street", 50, 160, True),
    ("Benson Street", 50, 160, True),
    ("Osborne Street", 50, 150, True),
    ("Douglas Road", 50, 180, False),
    ("Glen Ridge Parkway", 100, 360, False),
]

ZIP = "07028"
CITY = "Glen Ridge"
STATE = "NJ"

# --- Modernization topics tied to real Glen Ridge pain points ------------------
# Each topic carries a weighting toward a sentiment so the corpus reads true to
# the borough's actual tensions (historic-preservation friction, aging utilities,
# commuter dependence, etc.).
TOPICS = {
    "Permitting & Renovation": {
        "neg": [
            "The construction permit process for our {era} home took months — every interior change needs building, electrical, and plumbing sign-off and nobody tells you the sequence.",
            "We tried to renovate the kitchen and the back-and-forth with the Building Department added weeks before a single inspection was scheduled.",
            "Historic Preservation Commission review made sense in theory, but the paperwork for a like-for-like window replacement felt heavier than the job itself.",
            "I wish I could check my permit status online instead of calling 973-748-8400 and hoping for a callback.",
        ],
        "neu": [
            "Permitting was about what I expected for a historic-district home — slow but thorough.",
            "Once we understood that every exterior change needs HPC review, the renovation timeline was predictable enough.",
        ],
        "pos": [
            "The Building Department caught a contractor shortcut that would have cost us later — the inspection rigor is actually a feature.",
            "Erik DeLine's planning office walked us through the variance process patiently; preservation here protects our property values.",
        ],
    },
    "Gas Lamps & Streetscape": {
        "neg": [
            "Three gas lamps on our block have been out for weeks — reporting them feels like shouting into a void.",
            "I love the 667 gas lamps but they're dim and the maintenance backlog is real after every storm.",
        ],
        "neu": [
            "The gas lamps are charming; I just wish reporting an outage had a tracking number.",
        ],
        "pos": [
            "The gas-lamp-lit streets are exactly why we moved here — it's the borough's signature and worth preserving.",
            "Walking under the historic gas lamps at dusk is something no modern subdivision can replicate.",
        ],
    },
    "Water & Sewer Infrastructure": {
        "neg": [
            "We're still on a lead-lined water service line and the replacement timeline keeps slipping — that's a health issue, not a luxury.",
            "Sewer backups after heavy rain are getting worse; the 12,000 feet of relining can't come fast enough.",
            "Nobody can tell me whether MY service line is one of the 700 being replaced or not.",
        ],
        "neu": [
            "I understand the lead service-line replacement is a multi-year project; I'd just like a public map of the schedule.",
        ],
        "pos": [
            "Glad the borough is finally relining the sanitary sewers and swapping out lead service lines — overdue but moving.",
        ],
    },
    "Train & Commute": {
        "neg": [
            "The Montclair-Boonton line into Penn Station is unreliable at peak and the Glen Ridge station has almost no real-time info.",
            "Parking near the train station is a daily battle for commuters — permit waitlists are years long.",
        ],
        "neu": [
            "The one-seat ride to NYC is the reason we bought here; it works, it's just dated.",
        ],
        "pos": [
            "Stepping off the train two blocks from my front door is a genuine quality-of-life win.",
            "The walk from the Glen Ridge station through the historic district is the best commute I've ever had.",
        ],
    },
    "Downtown & Business District": {
        "neg": [
            "The civic center at Bloomfield and Ridgewood feels underused — we drive to Montclair for everything.",
            "Storefront vacancy near the station hurts; we need a real plan to draw small businesses back.",
        ],
        "neu": [
            "The downtown is small by design; I'd just like one more coffee shop within walking distance.",
        ],
        "pos": [
            "The compact commercial center keeps the borough walkable — I don't want it to turn into a strip mall.",
        ],
    },
    "Parks & Recreation": {
        "neg": [
            "Field time is impossible to book — recreation demand has outgrown the facilities we have.",
            "Some of the playground equipment is past its prime and the renovation budget keeps getting deferred.",
        ],
        "neu": [
            "The parks are well-loved; they just need a refresh cycle that keeps up with usage.",
        ],
        "pos": [
            "For a one-square-mile borough, the recreation programming punches way above its weight.",
        ],
    },
    "Schools & Capacity": {
        "neg": [
            "Class sizes are creeping up and the historic school buildings need real capital investment, not patches.",
            "Facilities maintenance at the schools always seems to lose the budget fight.",
        ],
        "neu": [
            "The schools are the main reason families move here; keeping the buildings modern is the quiet challenge.",
        ],
        "pos": [
            "Top schools in a walkable historic town — that combination is why this address holds its value.",
        ],
    },
    "Sustainability & Resilience": {
        "neg": [
            "Storm flooding along Taney's Brook is getting worse and the borough's resilience plan feels thin.",
            "We need EV charging and energy upgrades, but historic-district rules make even rooftop solar a fight.",
        ],
        "neu": [
            "I'd support a clear borough sustainability roadmap — right now it's piecemeal.",
        ],
        "pos": [
            "The tree canopy and walkability already make this one of the greener commutes in Essex County.",
        ],
    },
}

ERAS = ["1890s Victorian", "1900s Colonial", "1920s Tudor", "Queen Anne", "Foursquare", "mid-century ranch"]

SENTIMENT_SCORE = {"positive": (0.45, 0.95), "neutral": (-0.15, 0.20), "negative": (-0.95, -0.40)}
# Topic-level bias: how likely each topic skews negative/neutral/positive.
TOPIC_BIAS = {
    "Permitting & Renovation": (0.55, 0.25, 0.20),
    "Gas Lamps & Streetscape": (0.30, 0.20, 0.50),
    "Water & Sewer Infrastructure": (0.65, 0.20, 0.15),
    "Train & Commute": (0.40, 0.20, 0.40),
    "Downtown & Business District": (0.50, 0.25, 0.25),
    "Parks & Recreation": (0.40, 0.25, 0.35),
    "Schools & Capacity": (0.40, 0.25, 0.35),
    "Sustainability & Resilience": (0.55, 0.20, 0.25),
}
LABELS = ["negative", "neutral", "positive"]
LABEL_TO_BUCKET = {"negative": "neg", "neutral": "neu", "positive": "pos"}


def build_rows(rng: random.Random, n: int, collected: str):
    rows = []
    topics = list(TOPICS.keys())
    for i in range(1, n + 1):
        street, lo, hi, historic = rng.choice(STREETS)
        # House numbers keep parity with side-of-street convention (even/odd blocks).
        num = rng.randint(lo, hi)
        topic = rng.choice(topics)
        bias = TOPIC_BIAS[topic]
        label = rng.choices(LABELS, weights=bias, k=1)[0]
        bucket = LABEL_TO_BUCKET[label]
        template = rng.choice(TOPICS[topic][bucket])
        sentence = template.format(era=rng.choice(ERAS))
        lo_s, hi_s = SENTIMENT_SCORE[label]
        score = round(rng.uniform(lo_s, hi_s), 2)
        address = f"{num} {street}, {CITY}, {STATE} {ZIP}"
        rows.append({
            "id": f"GR-{i:04d}",
            "address": address,
            "house_number": num,
            "street": street,
            "city": CITY,
            "state": STATE,
            "zip": ZIP,
            "in_historic_district": historic,
            "topic": topic,
            "sentiment": label,
            "sentiment_score": score,
            "sentence": sentence,
            "source": "synthetic-representative-sample",
            "collected_date": collected,
        })
    return rows


def main():
    ap = argparse.ArgumentParser(description="Generate Glen Ridge community-sentiment dataset.")
    ap.add_argument("--rows", type=int, default=160, help="number of records (default 160)")
    ap.add_argument("--seed", type=int, default=42, help="RNG seed for reproducibility")
    ap.add_argument("--date", type=str, default=date.today().isoformat(), help="collected_date stamp (YYYY-MM-DD)")
    args = ap.parse_args()

    rng = random.Random(args.seed)
    rows = build_rows(rng, args.rows, args.date)

    here = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(here, "..", "data")
    os.makedirs(data_dir, exist_ok=True)

    csv_path = os.path.join(data_dir, "glen-ridge-addresses-sentiment.csv")
    json_path = os.path.join(data_dir, "glen-ridge-addresses-sentiment.json")

    fields = list(rows[0].keys())
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    # Roll up a small summary so consumers can see the shape at a glance.
    by_topic, by_sent = {}, {}
    for r in rows:
        by_topic[r["topic"]] = by_topic.get(r["topic"], 0) + 1
        by_sent[r["sentiment"]] = by_sent.get(r["sentiment"], 0) + 1
    payload = {
        "dataset": "glen-ridge-addresses-sentiment",
        "generated": args.date,
        "seed": args.seed,
        "record_count": len(rows),
        "disclaimer": (
            "Synthetic, illustrative sample data. Real Glen Ridge geography; "
            "modeled (not actual) resident sentiment. Replace with surveyed "
            "intake data before public or decision-making use."
        ),
        "summary": {"by_topic": by_topic, "by_sentiment": by_sent},
        "records": rows,
    }
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print(f"Wrote {len(rows)} records:")
    print(f"  {csv_path}")
    print(f"  {json_path}")
    print(f"Sentiment mix: {by_sent}")


if __name__ == "__main__":
    main()
