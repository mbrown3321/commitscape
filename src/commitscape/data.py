"""Loading contribution data: GitHub GraphQL, a local cache, or the bundled sample."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import date, timedelta
from importlib import resources
from pathlib import Path
from typing import Dict, List, Optional

GRAPHQL_URL = "https://api.github.com/graphql"
CACHE_TTL_SECONDS = 60 * 60

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    login
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


class FetchError(Exception):
    """Raised when live data cannot be loaded."""


@dataclass
class Day:
    date: date
    count: int


@dataclass
class Activity:
    user: str
    days: List[Day]
    source: str  # "github", "cache" or "sample"
    _stats: Optional[Dict[str, object]] = field(default=None, repr=False)
    _quartiles: Optional[List[int]] = field(default=None, repr=False)

    @property
    def total(self) -> int:
        return sum(d.count for d in self.days)

    @property
    def max_count(self) -> int:
        return max((d.count for d in self.days), default=0)

    def weeks(self) -> List[int]:
        """Contribution totals in 7-day chunks from the first day."""
        return [sum(d.count for d in self.days[i : i + 7]) for i in range(0, len(self.days), 7)]

    def level(self, count: int) -> int:
        """Bucket a day's count into 0..4 by quartiles of active days, like GitHub's shades."""
        if count <= 0:
            return 0
        if self._quartiles is None:
            active = sorted(d.count for d in self.days if d.count) or [1]
            self._quartiles = [active[len(active) * k // 4] for k in (1, 2, 3)]
        return 1 + sum(1 for q in self._quartiles if count > q)

    def stats(self) -> Dict[str, object]:
        if self._stats is None:
            longest = current = 0
            for d in self.days:
                current = current + 1 if d.count else 0
                longest = max(longest, current)
            busiest = max(self.days, key=lambda d: d.count) if self.days else None
            self._stats = {
                "total": self.total,
                "active_days": sum(1 for d in self.days if d.count),
                "longest_streak": longest,
                "current_streak": current,
                "busiest": busiest,
            }
        return self._stats


def load_sample() -> Activity:
    raw = json.loads(resources.files("commitscape").joinpath("data/sample.json").read_text())
    days = [Day(date.fromisoformat(d["date"]), int(d["count"])) for d in raw["days"]]
    return Activity(raw["user"], days, "sample")


def find_token() -> Optional[str]:
    """GITHUB_TOKEN / GH_TOKEN, else whatever `gh auth token` prints. Never stored."""
    for var in ("GITHUB_TOKEN", "GH_TOKEN"):
        if os.environ.get(var):
            return os.environ[var]
    if shutil.which("gh"):
        try:
            out = subprocess.run(
                ["gh", "auth", "token"], capture_output=True, text=True, timeout=5, check=False
            )
            if out.returncode == 0 and out.stdout.strip():
                return out.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            pass
    return None


def date_range(year: Optional[int]) -> "tuple[date, date]":
    if year:
        return date(year, 1, 1), min(date(year, 12, 31), date.today())
    end = date.today()
    return end - timedelta(days=364), end


def _cache_path(user: str, start: date, end: date) -> Path:
    base = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "commitscape"
    return base / f"{user.lower()}-{start}-{end}.json"


def _parse(user: str, payload: dict, start: date, end: date, source: str) -> Activity:
    if payload.get("errors"):
        raise FetchError("; ".join(e.get("message", "?") for e in payload["errors"]))
    node = (payload.get("data") or {}).get("user")
    if not node:
        raise FetchError(f"GitHub user '{user}' not found")
    weeks = node["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [
        Day(date.fromisoformat(d["date"]), int(d["contributionCount"]))
        for w in weeks
        for d in w["contributionDays"]
    ]
    days = [d for d in days if start <= d.date <= end]
    return Activity(node.get("login", user), days, source)


def _graphql(token: str, query: str, variables: dict) -> dict:
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "commitscape",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        raise FetchError(f"GitHub API returned HTTP {e.code}") from e
    except (urllib.error.URLError, OSError) as e:
        raise FetchError(f"network error: {e}") from e


def viewer_login() -> Optional[str]:
    """The login that owns the available token, or None without a token."""
    token = find_token()
    if not token:
        return None
    payload = _graphql(token, "query { viewer { login } }", {})
    return ((payload.get("data") or {}).get("viewer") or {}).get("login")


def fetch(user: str, year: Optional[int] = None, use_cache: bool = True) -> Activity:
    start, end = date_range(year)
    cache = _cache_path(user, start, end)
    if use_cache and cache.exists() and time.time() - cache.stat().st_mtime < CACHE_TTL_SECONDS:
        return _parse(user, json.loads(cache.read_text()), start, end, "cache")

    token = find_token()
    if not token:
        raise FetchError(
            "GitHub's GraphQL API needs a token: set GITHUB_TOKEN or run `gh auth login`"
        )
    payload = _graphql(
        token,
        QUERY,
        {"login": user, "from": f"{start}T00:00:00Z", "to": f"{end}T23:59:59Z"},
    )

    activity = _parse(user, payload, start, end, "github")
    try:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(payload))
    except OSError:
        pass
    return activity
