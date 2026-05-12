#!/bin/bash
# Daily Mac Mini cron job — refresh dashboard data and push to Vercel
# Add to crontab: 0 7 * * * /path/to/fix-flip-forecast/cron_refresh.sh >> /tmp/fff-cron.log 2>&1

set -euo pipefail
cd "$(dirname "$0")"

echo "=== Fix & Flip Forecast refresh: $(date) ==="

# 1. Pull latest code first
git pull --ff-only origin main

# 2. Fetch fresh macro data
python pipeline.py

# 3. Export dashboard JSON
python export_json.py

# 4. Commit and push the new JSON (only if changed)
if git diff --quiet dashboard/public/data/dashboard.json; then
  echo "No data changes — skipping commit."
else
  git add dashboard/public/data/dashboard.json
  git commit -m "data: refresh dashboard $(date +%Y-%m-%d)"
  git push origin main
  echo "Pushed — Vercel will redeploy automatically."
fi
