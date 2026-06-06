#!/usr/bin/env bash
# Glen Ridge Modernization Advocate — refresh primitive ("always updating").
#
# What it does:
#   1) Regenerates the addresses+sentiment dataset with today's datestamp.
#   2) Prints the live source checklist the advocate agent must re-pull before
#      producing any deliverable (the web fetch itself is done by the agent so
#      results are reviewable, not silently cached).
#
# Usage:
#   ./refresh.sh                  # default 160-row snapshot, today's date
#   ROWS=250 SEED=7 ./refresh.sh  # override size/seed
#
# Wire this to cron / a CI schedule to keep the dataset perpetually current.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROWS="${ROWS:-160}"
SEED="${SEED:-42}"
TODAY="$(date -u +%Y-%m-%d)"

echo "== Glen Ridge Advocate refresh — ${TODAY} (UTC) =="
echo

echo "[1/2] Regenerating sentiment dataset (${ROWS} rows, seed ${SEED})..."
python3 "${HERE}/generate_sentiment_dataset.py" --rows "${ROWS}" --seed "${SEED}" --date "${TODAY}"
echo

echo "[2/2] Live sources to re-pull before advocating (agent re-fetches these):"
cat <<'SOURCES'
  - https://www.glenridgenj.org/building-department/      (permits / process changes)
  - https://www.glenridgenj.org/planbrdminutes/           (Planning Board minutes)
  - https://www.glenridgenj.org/pworks/                   (water/sewer/gas-lamp capital work)
  - https://www.glenridgenj.org/                          (announcements / budget)
  - https://library.municode.com/nj/glen_ridge_borough    (Building Code 15.04 / Zoning 17)
  - https://essexnewsdaily.com/news/glenridge             (council actions, last 90 days)
  - https://www.census.gov/quickfacts/glenridgeboroughnewjersey  (demographic drift)
SOURCES
echo
echo "Refresh complete. Lead every deliverable with: 'Last refreshed: ${TODAY} (UTC)'."
