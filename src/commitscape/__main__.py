"""Command line entry point: `commitscape [user] [--offline] ...`."""

from __future__ import annotations

import argparse
import shutil
import sys
from typing import List, Optional

from . import __version__
from .data import FetchError, fetch, load_sample, viewer_login
from .render import RENDERERS
from .themes import THEMES, get_theme


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="commitscape",
        description="Your GitHub contributions as animated terminal art.",
    )
    p.add_argument(
        "user",
        nargs="?",
        help="GitHub login (default: you, if a token is available; else the offline sample)",
    )
    p.add_argument("--offline", action="store_true", help="use the bundled sample data")
    p.add_argument("--year", type=int, help="calendar year instead of the last 365 days")
    p.add_argument("--view", choices=list(RENDERERS), default="landscape")
    p.add_argument("--theme", choices=[t.name for t in THEMES], default="dusk")
    p.add_argument("--no-cache", action="store_true", help="ignore the 1-hour local cache")
    p.add_argument("--no-replay", action="store_true", help="start with the full year shown")
    p.add_argument(
        "--print",
        dest="print_frame",
        action="store_true",
        help="print one finished frame to stdout and exit (no TUI)",
    )
    p.add_argument("--width", type=int, help="width for --print (default: terminal)")
    p.add_argument("--height", type=int, help="height for --print (default: 24)")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    notice = None
    # Without a real terminal (pipes, editor "run" boxes) a full-screen TUI can't draw,
    # so print one finished frame instead of hanging.
    if not args.print_frame and not (sys.stdin.isatty() and sys.stdout.isatty()):
        args.print_frame = True
    if not args.user and not args.offline:
        try:
            args.user = viewer_login()
        except FetchError:
            args.user = None
    if args.offline or not args.user:
        activity = load_sample()
    else:
        try:
            activity = fetch(args.user, year=args.year, use_cache=not args.no_cache)
        except FetchError as e:
            if args.print_frame:
                print(f"commitscape: {e}", file=sys.stderr)
                return 1
            notice = f"Could not load @{args.user}: {e}. Showing the offline sample."
            activity = load_sample()

    if args.print_frame:
        from rich.console import Console

        cols = args.width or shutil.get_terminal_size((100, 24)).columns
        rows = args.height or 24
        frame = RENDERERS[args.view](
            activity, float(len(activity.days)), 0, cols, rows, get_theme(args.theme)
        )
        console = Console(width=cols)
        console.print(f"commitscape @{activity.user} · {activity.total:,} contributions")
        console.print(frame)
        return 0

    from .app import run

    run(
        activity,
        view=args.view,
        theme_name=args.theme,
        notice=notice,
        autoplay=not args.no_replay,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
