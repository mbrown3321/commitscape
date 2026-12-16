"""The Textual app: two animated views of one year of contributions."""

from __future__ import annotations

import os
from typing import List, Optional

from rich.text import Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widget import Widget
from textual.widgets import Footer, Static

from .data import Activity
from .render import RENDERERS
from .themes import THEMES

FPS = 15
SPEEDS = [0.5, 1.0, 2.0, 4.0, 8.0]
BASE_DAYS_PER_SECOND = 30.0  # a full year replays in ~12 s at 1x
VIEWS = list(RENDERERS)


class ArtView(Widget):
    def render(self) -> Text:
        app: CommitscapeApp = self.app  # type: ignore[assignment]
        renderer = RENDERERS[app.view]
        return renderer(
            app.activity, app.progress, app.frame, self.size.width, self.size.height, app.theme_obj
        )


class CommitscapeApp(App):
    TITLE = "commitscape"
    CSS = """
    Screen { layout: vertical; background: #0d1117; }
    #header { height: 1; padding: 0 1; background: #161b22; color: #c9d1d9; }
    #art { height: 1fr; }
    #scrubber { height: 1; padding: 0 1; background: #161b22; color: #8b949e; }
    """
    BINDINGS = [
        Binding("space", "toggle_play", "Play/Pause"),
        Binding("r", "restart", "Replay"),
        Binding("left", "scrub(-7)", "-1 wk", show=False),
        Binding("right", "scrub(7)", "+1 wk", show=False),
        Binding("plus,equals_sign", "speed(1)", "Faster", key_display="+"),
        Binding("minus", "speed(-1)", "Slower", key_display="-"),
        Binding("tab", "next_view", "View", priority=True),
        Binding("1", "set_view(0)", "Landscape", show=False),
        Binding("2", "set_view(1)", "Starfield", show=False),
        Binding("t", "next_theme", "Theme"),
        Binding("s", "snapshot", "Save SVG"),
        Binding("q", "quit", "Quit"),
    ]

    def __init__(
        self,
        activity: Activity,
        view: str = "landscape",
        theme_name: str = "dusk",
        notice: Optional[str] = None,
        autoplay: bool = True,
    ) -> None:
        super().__init__()
        self.activity = activity
        self.view = view
        self.theme_index = next((i for i, t in enumerate(THEMES) if t.name == theme_name), 0)
        self.progress = 0.0 if autoplay else float(len(activity.days))
        self.playing = autoplay
        self.speed_index = 1
        self.frame = 0
        self._notice = notice

    @property
    def theme_obj(self):
        return THEMES[self.theme_index]

    def compose(self) -> ComposeResult:
        yield Static(self._header_text(), id="header")
        yield ArtView(id="art")
        yield Static(id="scrubber")
        yield Footer()

    def on_mount(self) -> None:
        self.set_interval(1 / FPS, self._tick)
        self._update_scrubber()
        if self._notice:
            self.notify(self._notice, severity="warning", timeout=6)

    # ------------------------------------------------------------------ loop

    def _tick(self) -> None:
        self.frame += 1
        if self.playing:
            self.progress += BASE_DAYS_PER_SECOND * SPEEDS[self.speed_index] / FPS
            if self.progress >= len(self.activity.days):
                self.progress = float(len(self.activity.days))
                self.playing = False
        self.query_one(ArtView).refresh()
        self._update_scrubber()

    def _header_text(self) -> Text:
        a = self.activity
        s = a.stats()
        busiest = s["busiest"]
        tag = {"github": "live", "cache": "cached", "sample": "sample"}[a.source]
        t = Text()
        t.append("commitscape ", style="bold #39d353")
        t.append(f"@{a.user} ", style="bold")
        if a.days:
            t.append(f"{a.days[0].date:%b %y}–{a.days[-1].date:%b %y}  ", style="#8b949e")
        t.append(f"{s['total']:,} contributions", style="bold")
        t.append(f" · {s['active_days']} active days · best streak {s['longest_streak']}d")
        if busiest is not None and busiest.count:
            t.append(f" · peak {busiest.date:%d %b} ({busiest.count})")
        t.append(f"  [{tag}]", style="#8b949e")
        return t

    def _update_scrubber(self) -> None:
        days = self.activity.days
        n = max(len(days), 1)
        idx = min(int(self.progress), n - 1)
        width = max(10, self.size.width - 46)
        pos = int(self.progress / n * (width - 1))
        bar = "━" * pos + "●" + "─" * max(0, width - pos - 1)
        state = "▶" if self.playing else "❚❚"
        when = f"{days[idx].date:%Y-%m-%d}" if days else "—"
        t = Text()
        t.append(f"{state} {when} ", style="bold #c9d1d9")
        t.append(bar, style="#39d353")
        t.append(
            f"  {SPEEDS[self.speed_index]:g}x · {self.view} · {self.theme_obj.name}",
            style="#8b949e",
        )
        self.query_one("#scrubber", Static).update(t)

    # ------------------------------------------------------------------ actions

    def action_toggle_play(self) -> None:
        if self.progress >= len(self.activity.days):
            self.progress = 0.0
        self.playing = not self.playing

    def action_restart(self) -> None:
        self.progress = 0.0
        self.playing = True

    def action_scrub(self, days: int) -> None:
        self.playing = False
        self.progress = max(0.0, min(float(len(self.activity.days)), self.progress + days))

    def action_speed(self, step: int) -> None:
        self.speed_index = max(0, min(len(SPEEDS) - 1, self.speed_index + step))

    def action_next_view(self) -> None:
        self.view = VIEWS[(VIEWS.index(self.view) + 1) % len(VIEWS)]

    def action_set_view(self, index: int) -> None:
        self.view = VIEWS[index]

    def action_next_theme(self) -> None:
        self.theme_index = (self.theme_index + 1) % len(THEMES)

    def action_snapshot(self) -> None:
        name = f"commitscape-{self.activity.user}-{self.view}-{self.frame}.svg"
        path = self.save_screenshot(filename=name, path=os.getcwd())
        self.notify(f"Saved {path}")


def run(activity: Activity, **kwargs) -> None:
    CommitscapeApp(activity, **kwargs).run()


__all__: List[str] = ["CommitscapeApp", "run"]
