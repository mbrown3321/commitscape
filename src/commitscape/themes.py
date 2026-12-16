"""Color themes. Colors are RGB tuples so they can be blended into gradients."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

RGB = Tuple[int, int, int]


@dataclass(frozen=True)
class Theme:
    name: str
    sky_top: RGB
    sky_bottom: RGB
    ground: List[RGB]  # low -> high elevation
    snow: RGB
    water: RGB
    water_hi: RGB
    sun: RGB
    stars: List[RGB]  # level 0..4
    label: RGB
    starry_sky: bool = False


THEMES: List[Theme] = [
    Theme(
        name="dusk",
        sky_top=(18, 20, 52),
        sky_bottom=(236, 128, 92),
        ground=[(38, 92, 52), (64, 128, 62), (112, 108, 86), (146, 134, 122)],
        snow=(244, 244, 255),
        water=(28, 64, 132),
        water_hi=(122, 170, 230),
        sun=(255, 214, 120),
        stars=[(62, 62, 92), (110, 130, 200), (160, 200, 255), (240, 226, 140), (255, 255, 255)],
        label=(250, 220, 200),
    ),
    Theme(
        name="night",
        sky_top=(4, 4, 16),
        sky_bottom=(28, 34, 78),
        ground=[(22, 44, 40), (32, 62, 56), (56, 64, 82), (86, 92, 118)],
        snow=(200, 214, 255),
        water=(10, 26, 60),
        water_hi=(70, 110, 180),
        sun=(236, 236, 214),
        stars=[(44, 44, 70), (90, 110, 170), (150, 180, 255), (220, 220, 255), (255, 255, 255)],
        label=(160, 170, 220),
        starry_sky=True,
    ),
    Theme(
        name="github",
        sky_top=(13, 17, 23),
        sky_bottom=(22, 27, 34),
        ground=[(14, 68, 41), (0, 109, 50), (38, 166, 65), (57, 211, 83)],
        snow=(200, 255, 210),
        water=(22, 27, 34),
        water_hi=(48, 54, 61),
        sun=(57, 211, 83),
        stars=[(33, 38, 45), (14, 68, 41), (0, 109, 50), (38, 166, 65), (57, 211, 83)],
        label=(139, 148, 158),
        starry_sky=True,
    ),
    Theme(
        name="paper",
        sky_top=(250, 246, 236),
        sky_bottom=(232, 224, 206),
        ground=[(120, 112, 98), (92, 86, 76), (66, 62, 56), (40, 38, 36)],
        snow=(20, 20, 20),
        water=(200, 210, 220),
        water_hi=(120, 140, 160),
        sun=(196, 64, 48),
        stars=[(220, 212, 196), (160, 150, 132), (110, 100, 86), (60, 54, 46), (196, 64, 48)],
        label=(80, 72, 60),
    ),
]


def get_theme(name: str) -> Theme:
    for t in THEMES:
        if t.name == name:
            return t
    raise KeyError(name)


def blend(a: RGB, b: RGB, t: float) -> RGB:
    t = max(0.0, min(1.0, t))
    return (
        int(a[0] + (b[0] - a[0]) * t),
        int(a[1] + (b[1] - a[1]) * t),
        int(a[2] + (b[2] - a[2]) * t),
    )
