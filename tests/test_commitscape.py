"""Run with: python -m unittest discover tests"""

import asyncio
import unittest

from commitscape.app import CommitscapeApp
from commitscape.data import Activity, Day, load_sample
from commitscape.render import RENDERERS
from commitscape.themes import THEMES


class DataTests(unittest.TestCase):
    def test_sample_loads(self):
        a = load_sample()
        self.assertEqual(a.source, "sample")
        self.assertEqual(len(a.days), 365)
        self.assertGreater(a.total, 0)

    def test_levels_cover_0_to_4(self):
        a = load_sample()
        levels = {a.level(d.count) for d in a.days}
        self.assertEqual(levels, {0, 1, 2, 3, 4})

    def test_streaks(self):
        from datetime import date, timedelta

        start = date(2026, 1, 1)
        counts = [1, 1, 0, 1, 1, 1, 0]
        a = Activity("t", [Day(start + timedelta(i), c) for i, c in enumerate(counts)], "sample")
        self.assertEqual(a.stats()["longest_streak"], 3)


class RenderTests(unittest.TestCase):
    def test_every_view_theme_and_size_renders_exact_dimensions(self):
        a = load_sample()
        for name, render in RENDERERS.items():
            for theme in THEMES:
                for w, h in ((20, 6), (80, 24), (160, 48)):
                    for progress in (0.0, 100.0, float(len(a.days))):
                        text = render(a, progress, 7, w, h, theme)
                        lines = text.plain.split("\n")
                        self.assertEqual(len(lines), h, (name, theme.name, w, h))
                        self.assertTrue(all(len(line) == w for line in lines), (name, w, h))

    def test_empty_year_renders(self):
        a = Activity("empty", [], "sample")
        for render in RENDERERS.values():
            render(a, 0.0, 0, 40, 10, THEMES[0])


class AppTests(unittest.TestCase):
    def test_keys(self):
        async def go():
            app = CommitscapeApp(load_sample())
            async with app.run_test(size=(100, 30)) as pilot:
                await pilot.pause(0.5)
                self.assertGreater(app.progress, 0)
                await pilot.press("space")
                self.assertFalse(app.playing)
                await pilot.press("tab")
                self.assertEqual(app.view, "starfield")
                await pilot.press("t")
                self.assertEqual(app.theme_obj.name, THEMES[1].name)
                await pilot.press("right")
                await pilot.press("plus")
                self.assertEqual(app.speed_index, 2)
                await pilot.press("r")
                self.assertTrue(app.playing)

        asyncio.run(go())


if __name__ == "__main__":
    unittest.main()
