"""Pure renderers: (activity, progress, frame, size, theme) -> rich Text.

They have no Textual dependency, so they can be used for --print and tests.
"""

from __future__ import annotations

import math
from functools import lru_cache
from typing import List, Optional, Tuple

from rich.color import Color
from rich.style import Style
from rich.text import Text

from .data import Activity
from .themes import RGB, Theme, blend

PARTIAL = " ▁▂▃▄▅▆▇█"
MONTHS = "JFMAMJJASOND"


@lru_cache(maxsize=4096)
def _style(fg: Optional[RGB], bg: Optional[RGB], bold: bool = False) -> Style:
    return Style(
        color=Color.from_rgb(*fg) if fg else None,
        bgcolor=Color.from_rgb(*bg) if bg else None,
        bold=bold,
    )


def _hash(*xs: int) -> int:
    """Small deterministic integer hash, stable across runs (unlike hash())."""
    h = 2166136261
    for x in xs:
        h = ((h ^ (x & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    return h


class Canvas:
    def __init__(self, width: int, height: int) -> None:
        self.w, self.h = max(width, 1), max(height, 1)
        self.chars = [[" "] * self.w for _ in range(self.h)]
        self.fg: List[List[Optional[RGB]]] = [[None] * self.w for _ in range(self.h)]
        self.bg: List[List[Optional[RGB]]] = [[None] * self.w for _ in range(self.h)]
        self.bold = [[False] * self.w for _ in range(self.h)]

    def put(self, x: int, y: int, ch: str, fg: Optional[RGB] = None, bold: bool = False) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            self.chars[y][x] = ch
            self.fg[y][x] = fg
            self.bold[y][x] = bold

    def text(self, x: int, y: int, s: str, fg: RGB, bold: bool = False) -> None:
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, fg, bold)

    def to_text(self) -> Text:
        out = Text(no_wrap=True, overflow="crop", end="")
        for y in range(self.h):
            run, run_style = [], None
            for x in range(self.w):
                st = _style(self.fg[y][x], self.bg[y][x], self.bold[y][x])
                if st is not run_style and run:
                    out.append("".join(run), run_style)
                    run = []
                run_style = st
                run.append(self.chars[y][x])
            if run:
                out.append("".join(run), run_style)
            if y < self.h - 1:
                out.append("\n")
        return out


# --------------------------------------------------------------------------- landscape


def _smooth(values: List[int], radius: int) -> List[float]:
    out = []
    for i in range(len(values)):
        lo, hi = max(0, i - radius), min(len(values), i + radius + 1)
        out.append(sum(values[lo:hi]) / (hi - lo))
    return out


def render_landscape(
    act: Activity, progress: float, frame: int, width: int, height: int, theme: Theme
) -> Text:
    """The year as terrain: x = week, height = contributions that week."""
    c = Canvas(width, height)
    w, h = c.w, c.h
    counts = [d.count for d in act.days] or [0]
    n = len(counts)
    near = _smooth(counts, 3)  # foreground hills: a week's rolling average
    far = _smooth(counts, 15)  # distant ridge: a month's rolling average
    top = max(max(near), 1e-9)
    top_far = max(max(far), 1e-9)

    label_row = h - 1
    sea_row = h - 2
    sky_rows = max(sea_row, 1)
    max_rise = max(1.0, (h - 3) * 0.72)  # rows the tallest peak rises above the sea
    t_year = min(1.0, progress / max(n, 1))

    # sky gradient
    for y in range(h):
        col = blend(theme.sky_top, theme.sky_bottom, y / sky_rows)
        for x in range(w):
            c.bg[y][x] = col

    if theme.starry_sky:
        for y in range(sky_rows - 2):
            for x in range(w):
                hv = _hash(x, y, 7)
                if hv % 53 == 0:
                    tw = (frame + hv) % 60 < 4
                    c.put(x, y, "+" if tw else "·", theme.stars[4 if tw else 2])

    # sun (or moon) arcs over the sky as the year replays
    sx = int(round((0.06 + 0.88 * t_year) * (w - 1)))
    sy = int(round((sky_rows - 4) * (1 - math.sin(math.pi * t_year)) + 1))
    c.put(sx, sy, "●", theme.sun, bold=True)
    for dx, dy, ch in ((-1, 0, "("), (1, 0, ")")):
        c.put(sx + dx, sy + dy, ch, blend(theme.sun, c.bg[sy][sx] or theme.sky_top, 0.45))

    def sample(series: List[float], x: int) -> Tuple[float, float]:
        f = x / max(w - 1, 1) * (n - 1)
        i = int(f)
        j = min(i + 1, n - 1)
        return series[i] + (series[j] - series[i]) * (f - i), f

    # distant ridge, hazy and always fully visible once revealed
    for x in range(w):
        v, f = sample(far, x)
        if f > progress:
            continue
        rise = 1.5 + (v / top_far) ** 0.8 * max_rise * 0.55
        haze = blend(theme.ground[2], blend(theme.sky_top, theme.sky_bottom, 0.8), 0.72)
        for r in range(int(rise)):
            c.put(x, sea_row - r, "█", haze)
        part = rise - int(rise)
        if part > 0.12:
            c.put(x, sea_row - int(rise), PARTIAL[max(1, int(part * 8))], haze)

    # foreground terrain
    for x in range(w):
        v, f = sample(near, x)
        if f > progress:
            c.put(x, sea_row, "·", blend(theme.label, theme.sky_bottom, 0.6))
            continue

        rise = (v / top) ** 0.75 * max_rise
        if rise < 0.35:
            wave = "≈" if (x + frame // 3) % 7 < 3 else "~"
            hi = (x * 3 + frame) % 23 == 0
            c.put(x, sea_row, wave, theme.water_hi if hi else theme.water)
            c.bg[sea_row][x] = blend(theme.water, theme.sky_bottom, 0.5)
            continue

        full = int(rise)
        part = rise - full
        for r in range(full + 1):
            y = sea_row - r
            if y < 0:
                break
            elev = r / max_rise
            band = theme.ground[min(len(theme.ground) - 1, int(elev * len(theme.ground)))]
            if _hash(x, r) % 11 == 0:  # light texture
                band = blend(band, theme.snow, 0.12)
            col = theme.snow if (r >= full - 1 and elev > 0.7) else band
            if r < full:
                c.put(x, y, "█", col)
            elif part > 0.12:
                c.put(x, y, PARTIAL[max(1, int(part * 8))], col)

    # marker over the replay position
    if progress < n:
        mx = int(round(progress / max(n - 1, 1) * (w - 1)))
        if 0 <= mx < w:
            c.put(mx, 0, "▼", theme.label, bold=True)

    # month labels along the bottom
    seen = set()
    for k, d in enumerate(act.days):
        if d.date.day == 1 or k == 0:
            key = (d.date.year, d.date.month)
            if key in seen:
                continue
            seen.add(key)
            x = int(round(k / max(n - 1, 1) * (w - 1)))
            c.put(x, label_row, MONTHS[d.date.month - 1], theme.label, bold=True)
    return c.to_text()


# --------------------------------------------------------------------------- starfield


X_STRETCH = 2.6  # cells are ~2x taller than wide; a bit extra tilts the galaxy


def _galaxy_geometry(width: int, height: int) -> Tuple[float, float, float]:
    cx, cy = (width - 1) / 2.0, (height - 1) / 2.0
    r_unit = max(1.0, min((width - 2) / (2 * X_STRETCH), (height - 2) / 2.0))
    return cx, cy, r_unit


def _spiral_point(t: float, arm: int, jitter_a: float, jitter_r: float) -> Tuple[float, float]:
    """Logarithmic-ish two-arm spiral; returns (theta, radius as fraction of r_unit)."""
    theta = t * 2.2 * math.pi + arm * math.pi + jitter_a
    r = 0.1 + 0.9 * (math.exp(1.4 * t) - 1) / (math.exp(1.4) - 1) + jitter_r
    return theta, r


def _star_positions(count: int, width: int, height: int) -> List[Tuple[int, int]]:
    cx, cy, r_unit = _galaxy_geometry(width, height)
    pts = []
    for i in range(count):
        hv = _hash(i, 99)
        ja = ((hv % 1000) / 1000.0 - 0.5) * 0.3
        jr = (((hv // 1000) % 1000) / 1000.0 - 0.5) * 0.08
        theta, r = _spiral_point(i / max(count - 1, 1), i % 2, ja, jr)
        pts.append(
            (
                int(round(cx + math.cos(theta) * r * r_unit * X_STRETCH)),
                int(round(cy + math.sin(theta) * r * r_unit)),
            )
        )
    return pts


STAR_CHARS = ["·", ".", "+", "*", "✦"]


def render_starfield(
    act: Activity, progress: float, frame: int, width: int, height: int, theme: Theme
) -> Text:
    """The year as a two-armed spiral galaxy: one star per day, brighter = busier."""
    c = Canvas(width, height)
    w, h = c.w, c.h
    space = theme.sky_top
    for y in range(h):
        for x in range(w):
            c.bg[y][x] = space
            if _hash(x, y, 3) % 97 == 0:
                c.put(x, y, "·", blend(space, theme.stars[1], 0.5))

    n = len(act.days)
    shown = int(min(progress, n))
    gx, gy, r_unit = _galaxy_geometry(w, h)

    # galactic dust along the arms that have formed so far (decoration, not data)
    dust_dim = blend(space, theme.stars[1], 0.45)
    for i in range(0, shown * 3):
        hv = _hash(i, 31)
        ja = ((hv % 1000) / 1000.0 - 0.5) * 0.9
        jr = (((hv // 1000) % 1000) / 1000.0 - 0.5) * 0.22
        theta, r = _spiral_point((i / 3) / max(n - 1, 1), (i // 3) % 2, ja, jr)
        x = int(round(gx + math.cos(theta) * r * r_unit * X_STRETCH))
        y = int(round(gy + math.sin(theta) * r * r_unit))
        if (hv >> 20) % 4 == 0:
            c.put(x, y, "·", dust_dim)

    # bulging core that brightens as the year fills in
    cx, cy = int(round(gx)), int(round(gy))
    core = 0.18 * r_unit * (0.4 + 0.6 * shown / max(n, 1))
    for dy in range(-int(core) - 1, int(core) + 2):
        for dx in range(-int(core * X_STRETCH) - 1, int(core * X_STRETCH) + 2):
            d = math.hypot(dx / X_STRETCH, dy) / max(core, 0.5)
            if d <= 1.0 and _hash(cx + dx, cy + dy, 11) % 3 != 0:
                c.put(cx + dx, cy + dy, "∙" if d < 0.5 else "·", blend(theme.stars[3], space, d * 0.8))
    c.put(cx, cy, "◉", theme.sun, bold=True)

    pts = _star_positions(len(act.days), w, h)
    lvl_at = {}
    for i in range(shown):
        x, y = pts[i]
        lvl = act.level(act.days[i].count)
        if lvl == 0 and _hash(i, 5) % 3:
            continue  # only a sprinkling of empty days, as dim dust
        if lvl_at.get((x, y), -1) > lvl:
            continue
        lvl_at[(x, y)] = lvl
        ch, col, bold = STAR_CHARS[lvl], theme.stars[lvl], lvl >= 3
        hv = _hash(i, 17)
        if lvl >= 2 and (frame + hv) % 45 < 3:  # twinkle
            ch, col, bold = "✧" if lvl == 4 else "*", theme.stars[4], True
        c.put(x, y, ch, col, bold)

    # the newest star flares while the replay runs
    if 0 < shown < len(act.days):
        x, y = pts[shown - 1]
        c.put(x, y, "✸", theme.stars[4], bold=True)
        for dx, dy, ch in ((-1, 0, "-"), (1, 0, "-"), (0, -1, "'"), (0, 1, ",")):
            if (x + dx, y + dy) not in lvl_at:
                c.put(x + dx, y + dy, ch, theme.stars[3])

    # legend
    legend = " less " + "".join(STAR_CHARS) + " more "
    lx = max(0, w - len(legend) - 1)
    c.text(lx, h - 1, " less ", theme.label)
    for k, ch in enumerate(STAR_CHARS):
        c.put(lx + 6 + k, h - 1, ch, theme.stars[k], bold=k >= 3)
    c.text(lx + 6 + len(STAR_CHARS), h - 1, " more ", theme.label)
    return c.to_text()


RENDERERS = {"landscape": render_landscape, "starfield": render_starfield}
