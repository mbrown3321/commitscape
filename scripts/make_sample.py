"""Regenerate the bundled offline sample (a fictional user, deterministic)."""
import json
import math
import random
from datetime import date, timedelta
from pathlib import Path

rng = random.Random(42)
start = date(2026, 1, 1)
days = []
for i in range(365):
    d = start + timedelta(days=i)
    weekday = d.weekday() < 5
    season = 0.6 + 0.4 * math.sin(i / 365 * 2 * math.pi * 1.5)
    base = (6 if weekday else 1.5) * season
    if 70 <= i < 84 or 210 <= i < 224:  # two holidays
        base = 0.15
    if 120 <= i < 150 or 290 <= i < 305:  # launch crunches
        base *= 2.6
    count = 0 if rng.random() < (0.15 if weekday else 0.55) else int(rng.expovariate(1 / max(base, 0.1)))
    days.append({"date": d.isoformat(), "count": min(count, 48)})

out = Path(__file__).resolve().parent.parent / "src" / "commitscape" / "data" / "sample.json"
out.write_text(json.dumps({"user": "sample-dev", "days": days}, separators=(",", ":")) + "\n")
print(f"wrote {out} ({sum(d['count'] for d in days)} contributions)")
