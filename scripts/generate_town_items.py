#!/usr/bin/env python3
"""
Generates the things of Quakenburg (CyberEnte-Space): what floats over ducks and people who offer something, the gears and apparatus of the
workshop of Professor Zahnrad, and the goods of the market. The inventions come later.

Writes:

- java/assets/cyberente/items/town/**.json              all of them
- java/assets/cyberente/models/item/town/**.json        in 3D, the goods as flat pictures
- java/assets/cyberente/textures/item/town/*.png        one texture for everything in 3D, one picture per good
- bedrock/textures/item/town/*.png, item_texture.json   the goods
- geysermc/geyser_mappings.json                         the goods, below minecraft:paper

Run from the repo root: ``python3 -I scripts/generate_town_items.py && pnpm format``. ``--preview <file>`` only draws the files that
are there. No dependencies besides the standard library.
"""

import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import car_render  # noqa: E402
from box_models import (  # noqa: E402
    ITEMS,
    MODELS,
    ROOT,
    TEXTURES,
    Atlas,
    Shape,
    cloth,
    element,
    metal,
    plain,
    radial,
    ring,
    rgb,
    stripes,
    wood,
    write_json,
)

BASE = "cyberente:item/town/base"
ATLAS = Atlas(
    "town/town",
    {
        "brass": (metal, "#D9A441"),
        "dark_brass": (metal, "#9C6F2A"),
        "copper": (metal, "#C8703A"),
        "winding": (stripes, "#C8703A"),
        "patina": (metal, "#5FA08C"),
        "iron": (metal, "#8D949E"),
        "dark_iron": (metal, "#4B515B"),
        "wood": (wood, "#8A5A34"),
        "dark_wood": (wood, "#5B3A22"),
        "glass": (plain, "#8FE0EE"),
        "spark": (plain, "#FFF3A8"),
        "ember": (plain, "#FF8A3C"),
        "paper": (cloth, "#EFE3C2"),
        "ink": (plain, "#4A3A2A"),
        "red": (cloth, "#C8453B"),
        "green": (cloth, "#4FA36B"),
        "canvas": (cloth, "#E8E2D0"),
        "sea": (metal, "#3E7FA8"),
        "yellow": (cloth, "#F2C230"),
        "gold": (metal, "#F0C04A"),
        "sack": (cloth, "#B88A56"),
        "violet": (cloth, "#6B45C6"),
        "orange": (cloth, "#E8863A"),
    },
)

# region Markers

# The middle is the middle of the item, so they can turn. A pixel is one box, equal ones in a row are joined.
MARKER_COLORS = {
    "w": "wood",
    "d": "dark_wood",
    "r": "red",
    "c": "canvas",
    "p": "paper",
    "i": "ink",
    "s": "iron",
    "k": "dark_iron",
    "g": "gold",
    "b": "brass",
    "B": "dark_brass",
    "a": "sea",
    "y": "yellow",
    "n": "green",
    "S": "sack",
    "v": "violet",
    "o": "orange",
}
# The first ones are over the ducks; those behind them came with pack 7.1.0
DUCK_MARKERS = 6
# Name → picture and a second, thicker layer
MARKERS = {
    # A stall with its awning
    "shop": (
        """
        .rrccrrccrr.
        rrrccrrccrrr
        rrrccrrccrrr
        rr.cc.rr.ccr
        .d........d.
        .d........d.
        .dwwwwwwwwd.
        .wwwwwwwwww.
        .wwwwwwwwww.
        .d........d.
        """,
        """
        ............
        rrrccrrccrrr
        rrrccrrccrrr
        rr.cc.rr.ccr
        ............
        ............
        ............
        .wwwwwwwwww.
        ............
        ............
        """,
    ),
    # A notice with a call on it
    "missions": (
        """
        .dddddddddd.
        ..pppppppp..
        ..pppppppp..
        ..pppppppp..
        ..pppppppp..
        ..pppppppp..
        ..pppppppp..
        ..pppppppp..
        ..pppppppp..
        ..pppppppp..
        .dddddddddd.
        """,
        """
        dddddddddddd
        ............
        .....rr.....
        .....rr.....
        .....rr.....
        .....rr.....
        ............
        .....rr.....
        .....rr.....
        ............
        dddddddddddd
        """,
    ),
    # A wrench
    "workshop": (
        """
        ........ss..
        .......ss...
        .......ss..s
        .......sssss
        ......ssssss
        .....sssss..
        ....sss.....
        ...sss......
        ..sss.......
        .sss........
        sss.........
        ss..........
        """,
        """
        ............
        ............
        ............
        ........ss..
        .......sss..
        ............
        ....kk......
        ...kk.......
        ..kk........
        .kk.........
        ............
        ............
        """,
    ),
    # A coin with the head of a duck
    "bank": (
        """
        ...bbbbbb...
        ..bggggggb..
        .bggggggggb.
        bggggggggggb
        bggggggggggb
        bggggggggggb
        bggggggggggb
        bggggggggggb
        bggggggggggb
        .bggggggggb.
        ..bggggggb..
        ...bbbbbb...
        """,
        """
        ............
        ............
        ....BBB.....
        ...BB.BB....
        .BBBBBBB....
        ...BBBBB....
        ....BBB.....
        ....BBBBBB..
        ....BBBBB...
        ............
        ............
        ............
        """,
    ),
    # An anchor
    "harbour": (
        """
        .....aa.....
        ....a..a....
        ....a..a....
        .....aa.....
        ..aaaaaaaa..
        .....aa.....
        .....aa.....
        .....aa.....
        a....aa....a
        aa...aa...aa
        .aa..aa..aa.
        ..aaaaaaaa..
        ....aaaa....
        """,
        """
        ............
        ............
        ............
        ............
        ..cccccccc..
        ............
        ............
        ............
        ............
        ............
        ............
        ............
        ............
        """,
    ),
    # The pennant of Fridolin on a signpost
    "guide": (
        """
        ..d.........
        ..dyyyyyyy..
        ..dyyyyyyyy.
        ..dyyyyyyyyy
        ..dyyyyyyyy.
        ..dyyyyyyy..
        ..d.........
        ..d.........
        ..d.........
        ..d.........
        ..d.........
        .ddd........
        """,
        """
        ............
        ............
        .....rr.....
        ....rrrr....
        .....rr.....
        ............
        ............
        ............
        ............
        ............
        ............
        .ddd........
        """,
    ),
    # A sack with a coin on it: here one gets money
    "sell": (
        """
        ...SSSSSS...
        ....SSSS....
        ....SSSS....
        ...SSSSSS...
        ..SSSSSSSS..
        .SSSSSSSSSS.
        .SSSSSSSSSS.
        SSSSSSSSSSSS
        SSSSSSSSSSSS
        SSSSSSSSSSSS
        .SSSSSSSSSS.
        ..SSSSSSSS..
        """,
        """
        ............
        ............
        ...dddddd...
        ............
        .....gg.....
        ...gggggg...
        ...ggaagg...
        ..ggaaaagg..
        ..ggaaaagg..
        ...ggaagg...
        ...gggggg...
        .....gg.....
        """,
    ),
    # Two flags with crossed poles
    "flags": (
        """
        .rrd....daa.
        rrrd....daaa
        cccd....dccc
        rrrrd..daaaa
        ccccd..dcccc
        rrrrd..daaaa
        .ccc.dd.ccc.
        .....dd.....
        .....dd.....
        ....d..d....
        ....d..d....
        ...d....d...
        """,
        """
        ............
        ............
        ............
        ............
        ............
        ............
        ............
        .....gg.....
        ............
        ............
        ............
        ............
        """,
    ),
    # The Lucky Block
    "lucky": (
        """
        rrrooyynnnaa
        rvvvvvvvvvva
        rvvvvvvvvvva
        ovvvvvvvvvvn
        ovvvvvvvvvvn
        yvvvvvvvvvvy
        yvvvvvvvvvvy
        nvvvvvvvvvvo
        nvvvvvvvvvvo
        avvvvvvvvvvr
        avvvvvvvvvvr
        aannnyyoorrr
        """,
        """
        ............
        ............
        ....yyyy....
        ...yy..yy...
        .......yy...
        ......yy....
        .....yy.....
        .....yy.....
        ............
        .....yy.....
        ............
        ............
        """,
    ),
    # The grid of a crafting table, colorful all over
    "recipes": (
        """
        dddddddddddd
        dwwwwwwwwwwd
        dwwwwwwwwwwd
        dwwwwwwwwwwd
        dwwwwwwwwwwd
        dwwwwwwwwwwd
        dwwwwwwwwwwd
        dwwwwwwwwwwd
        dwwwwwwwwwwd
        dwwwwwwwwwwd
        dwwwwwwwwwwd
        dddddddddddd
        """,
        """
        ............
        ............
        ..rr.yy.aa..
        ..rr.yy.aa..
        ............
        ..nn.vv.oo..
        ..nn.vv.oo..
        ............
        ..yy.aa.rr..
        ..yy.aa.rr..
        ............
        ............
        """,
    ),
    # The checkered flag
    "races": (
        """
        .d..........
        .dkkcc..cckk
        .dkkcckkcckk
        .dcckkcckkcc
        .dcckkcckkcc
        .dkkcckkcckk
        .dkkcckkcckk
        .dcckkcckkcc
        .d..kkcckk..
        .d..........
        .d..........
        ddd.........
        """,
        """
        .g..........
        ............
        ............
        ............
        ............
        ............
        ............
        ............
        ............
        ............
        ............
        ddd.........
        """,
    ),
    # The hammer of an auctioneer over its block
    "auction": (
        """
        .wwwww......
        .wwwww......
        .wwwww......
        .wwwwwdddddd
        .wwwwwdddddd
        .wwwww......
        .wwwww......
        .wwwww......
        ............
        .ddddd......
        ddddddd.....
        """,
        """
        ............
        ggggggg.....
        ............
        .........ggd
        .........ggd
        ............
        ggggggg.....
        ............
        ............
        ............
        ddddddd.....
        """,
    ),
    # From here on with pack 7.2.0. A chest with a padlock: only you see what is in it
    "storage": (
        """
        ............
        ....ssss....
        ....s..s....
        wwwwwwwwwwww
        wwwwwwwwwwww
        dddddddddddd
        wwwwwwwwwwww
        wwwwwwwwwwww
        wwwwwwwwwwww
        wwwwwwwwwwww
        dddddddddddd
        """,
        """
        ............
        ....ssss....
        ....s..s....
        ....s..s....
        ...gggggg...
        ...gggggg...
        ...ggiigg...
        ...ggiigg...
        ...gggggg...
        ............
        ............
        """,
    ),
    # Two people behind a chest: it belongs to all of them
    "station_chest": (
        """
        .SSS....SSS.
        .SSS....SSS.
        .SSS....SSS.
        aaaaa..nnnnn
        aaaaa..nnnnn
        wwwwwwwwwwww
        wwwwwwwwwwww
        dddddddddddd
        wwwwwwwwwwww
        wwwwwwwwwwww
        dddddddddddd
        """,
        """
        ............
        ............
        ............
        ............
        ............
        wwwwwwwwwwww
        ............
        .....gg.....
        .....gg.....
        ............
        dddddddddddd
        """,
    ),
    # A parcel with a label and an arrow: it goes on a journey
    "crate": (
        """
        ............
        wwwwwwwwwwww
        wwwwwwwwwwww
        wwwwwwwwwwww
        wwwwwwwwwwww
        wwwwwwwwwwww
        wwwwwwwwwwww
        wwwwwwwwwwww
        wwwwwwwwwwww
        wwwwwwwwwwww
        ............
        """,
        """
        ............
        dddddddddddd
        d..........d
        d.....rr...d
        d.....rrr..d
        d.rrrrrrrr.d
        d.rrrrrrrr.d
        d.....rrr..d
        d.....rr...d
        dddddddddddd
        ............
        """,
    ),
    # An arrow up over a workbench: here things get better
    "bench": (
        """
        .....nn.....
        ....nnnn....
        ...nnnnnn...
        ..nnnnnnnn..
        .nnnnnnnnnn.
        ....nnnn....
        ....nnnn....
        ....nnnn....
        ............
        ssssssssssss
        .kk......kk.
        .kk......kk.
        """,
        """
        ............
        ............
        ............
        ............
        ............
        ............
        ............
        ............
        ............
        ssssssssssss
        ............
        ............
        """,
    ),
}


def extruded(rows: list, depth: float) -> list:
    """Boxes for a picture of letters, as few as possible, around 0/0/0."""
    width, height = len(rows[0]), len(rows)
    if any(len(row) != width for row in rows):
        raise ValueError(f"rows of different length: {rows}")
    free = {(x, y): color for y, row in enumerate(rows) for x, color in enumerate(row) if color != "."}
    result = []
    while free:
        x, y = min(free, key=lambda point: (point[1], point[0]))
        color, right, below = free[x, y], x + 1, y + 1
        while free.get((right, y)) == color:
            right += 1
        while all(free.get((column, below)) == color for column in range(x, right)):
            below += 1
        for column in range(x, right):
            for row in range(y, below):
                del free[column, row]
        # Seen from the front (-Z) the left is at +X
        low = (width / 2 - right, height / 2 - below, -depth / 2)
        high = (width / 2 - x, height / 2 - y, depth / 2)
        result.append(Shape(low, high, MARKER_COLORS[color]))
    return result


def marker(name: str) -> list:
    picture, relief = (layer.split() for layer in MARKERS[name])
    # The second layer goes all the way through, so nothing is left below it
    rest = ["".join("." if over != "." else under for under, over in zip(*rows)) for rows in zip(picture, relief)]
    return extruded(rest, 2) + extruded(relief, 3)


def marker_picture(name: str) -> list:
    """The same from the front, flat and 16 x 16, for windows on Bedrock and buttons on Java."""
    under, over = (layer.split() for layer in MARKERS[name])
    over += ["." * len(under[0])] * (len(under) - len(over))
    rows = ["".join(front if front != "." else back for back, front in zip(*pair)) for pair in zip(under, over)]
    left, top = (16 - len(rows[0])) // 2, (16 - len(rows)) // 2
    result = [[(0, 0, 0, 0)] * 16 for _ in range(16)]
    for y, row in enumerate(rows):
        for x, color in enumerate(row):
            if color != ".":
                result[top + y][left + x] = (*rgb(ATLAS.tiles[MARKER_COLORS[color]][1]), 255)
    return result


# endregion
# region Workshop


def gear(radius: float, teeth: int, thick: float, tiles: tuple) -> list:
    """Stands upright and turns around Z, its middle is the middle of the item."""
    rim, hub = tiles
    half = thick / 2
    rim_from = radius * 0.62
    step = 16 // teeth
    return [
        *ring("z", (0, 0, 0), rim_from, radius * 0.84, -half, half, rim),
        *(
            radial("z", (0, 0, 0), index * step, radius * 0.8, radius, radius * (0.14 if teeth == 8 else 0.09), -half + 0.15, half - 0.15, rim)
            for index in range(teeth)
        ),
        *(
            radial("z", (0, 0, 0), index, radius * 0.1, radius * 0.66, radius * 0.08, -half * 0.55, half * 0.55, rim)
            for index in range(0, 16, 4 if teeth == 8 else 2)
        ),
        *ring("z", (0, 0, 0), 0, radius * 0.24, -half * 1.25, half * 1.25, hub),
        *ring("z", (0, 0, 0), 0, radius * 0.1, -half * 1.6, half * 1.6, "dark_iron"),
    ]


def boiler() -> list:
    """A copper boiler on legs over a fire, with a gauge, a wheel and a crooked chimney. 32 pixels high."""
    legs = [
        Shape((x - 0.8, 0, z - 0.8), (x + 0.8, 7, z + 0.8), "dark_iron") for x in (-5, 5) for z in (-5, 5)
    ]
    gauge = (0, 14, -7.4)
    return [
        *legs,
        Shape((-6.4, 1.2, -6.4), (6.4, 2, 6.4), "dark_iron"),
        Shape((-3.4, 2, -3.4), (3.4, 3.6, 3.4), "dark_wood"),
        Shape((-2.2, 3.6, -2.2), (2.2, 5.6, 2.2), "ember"),
        *ring("y", (0, 0, 0), 0, 7, 6.2, 20, "copper"),
        *ring("y", (0, 0, 0), 0, 7.5, 7.4, 8.8, "dark_brass"),
        *ring("y", (0, 0, 0), 0, 7.5, 17.4, 18.8, "dark_brass"),
        *ring("y", (0, 0, 0), 0, 5.2, 20, 22, "copper"),
        *ring("y", (0, 0, 0), 0, 3, 22, 23.4, "brass"),
        # Chimney: up, aside, up again
        Shape((-1.4, 23.4, -1.4), (1.4, 27, 1.4), "patina"),
        Shape((-1.35, 25.6, -1.35), (4.6, 28.2, 1.35), "patina"),
        Shape((2.0, 28.2, -1.3), (4.6, 31, 1.3), "patina"),
        Shape((1.6, 31, -1.7), (5, 32, 1.7), "dark_brass"),
        # Gauge
        *ring("z", gauge, 0, 2.6, -0.4, 1.2, "brass"),
        *ring("z", gauge, 0, 2.0, -0.6, 0, "paper"),
        Shape((-0.2, 14, -8.15), (0.2, 15.7, -7.9), "red", origin=(0, 14, -8), axis="z", angle=-22.5),
        # Pipe on the side with a wheel
        Shape((6.4, 9.6, -0.8), (9.2, 11.2, 0.8), "brass"),
        Shape((7.6, 11.2, -0.75), (9.15, 15, 0.75), "brass"),
        Shape((6.2, 15, -0.8), (9.2, 16.6, 0.8), "brass"),
        *ring("x", (10, 13, 0), 1.5, 2.3, -0.3, 0.3, "red"),
        *(radial("x", (10, 13, 0), step, 0, 1.6, 0.25, -0.2, 0.2, "red") for step in (0, 4, 8, 12)),
        Shape((9, 12.7, -0.3), (10.4, 13.3, 0.3), "dark_iron"),
        # Small tap on the other side
        Shape((-9, 9.4, -0.6), (-6.4, 10.6, 0.6), "brass"),
        Shape((-9, 8, -0.55), (-7.8, 9.4, 0.55), "brass"),
        Shape((-8.7, 10.6, -1.4), (-8.1, 11.1, 1.4), "red"),
    ]


def telescope() -> list:
    """A brass telescope on a wooden tripod, it looks up to the front. About 28 pixels high."""
    pivot = (0, 16, 0)

    def tube(z_from: float, z_to: float, radius: float, tile: str) -> list:
        """An eight-sided tube along Z, turned up: every box can only turn around one axis, so it is square with cut edges."""
        inner = radius * 0.62
        return [
            Shape((-radius, 16 - inner, z_from), (radius, 16 + inner, z_to), tile, "", pivot, "x", 22.5),
            Shape((-inner, 16 - radius, z_from + 0.01), (inner, 16 + radius, z_to - 0.01), tile, "", pivot, "x", 22.5),
            Shape(
                (-radius * 0.82, 16 - radius * 0.82, z_from + 0.02), (radius * 0.82, 16 + radius * 0.82, z_to - 0.02), tile, "", pivot, "x", 22.5
            ),
        ]

    legs = [
        Shape((-0.9, -0.2, -0.8), (0.9, 14.4, 0.8), "wood", "", (0, 13.6, 0), "x", 22.5),
        Shape((-0.8, -0.2, -0.9), (0.8, 14.4, 0.9), "wood", "", (0, 13.6, 0), "z", 22.5),
        Shape((-0.8, -0.2, -0.9), (0.8, 14.4, 0.9), "wood", "", (0, 13.6, 0), "z", -22.5),
    ]
    return [
        *legs,
        *ring("y", (0, 6.6, 0), 0, 1.6, -0.4, 0.4, "dark_brass"),
        *ring("y", (0, 13, 0), 0, 2.2, 0, 1.4, "dark_brass"),
        Shape((-1, 14.2, -1), (1, 16, 1), "brass"),
        *tube(-12, -4, 2.7, "brass"),
        *tube(-12.8, -11.6, 3.2, "dark_brass"),
        *tube(-4.6, 4, 2.1, "brass"),
        *tube(-4.7, -3.7, 2.9, "dark_brass"),
        *tube(4, 9, 1.5, "copper"),
        *tube(3.6, 4.4, 2.3, "dark_brass"),
        *tube(9, 10, 1.9, "dark_wood"),
        Shape((-1.9, 14.1, -12.9), (1.9, 17.9, -12.7), "glass", "", pivot, "x", 22.5),
        # Finder on top and a small gear to focus
        Shape((-0.6, 18.2, -5), (0.6, 19.4, 2.4), "dark_brass", "", pivot, "x", 22.5),
        *ring("x", (2.6, 15.6, 0.4), 0, 1.5, -0.3, 0.5, "copper"),
        *(radial("x", (2.6, 15.6, 0.4), step, 1.3, 2.0, 0.3, -0.2, 0.4, "copper") for step in range(0, 16, 2)),
    ]


def coil() -> list:
    """Two copper coils with a spark between their balls, on a wooden box with levers. 30 pixels high."""
    result = [
        Shape((-9, 0, -5), (9, 1.4, 5), "dark_wood"),
        Shape((-8.4, 1.4, -4.4), (8.4, 6, 4.4), "wood"),
        Shape((-8.7, 6, -4.7), (8.7, 7, 4.7), "dark_wood"),
        # Dial, two lamps and a lever at the front
        *ring("z", (0, 3.8, -4.4), 0, 1.7, -0.5, 0.2, "paper"),
        Shape((-0.15, 3.8, -5.1), (0.15, 5.1, -4.8), "red", "", (0, 3.8, -5), "z", 45),
        Shape((-6.6, 3.2, -4.9), (-5.2, 4.6, -4.3), "ember"),
        Shape((-4.4, 3.2, -4.9), (-3, 4.6, -4.3), "spark"),
        Shape((4.6, 2.6, -4.8), (6.2, 5, -4.2), "dark_iron"),
        Shape((5.1, 3.6, -7), (5.7, 4.2, -4.6), "brass"),
        Shape((4.8, 3.3, -7.9), (6, 4.5, -7), "red"),
    ]
    for x in (-5, 5):
        result += [
            *ring("y", (x, 0, 0), 0, 3.2, 7, 8.2, "dark_iron"),
            *ring("y", (x, 0, 0), 0, 1.5, 8.2, 21, "dark_iron"),
            *(shape for y in range(9, 20, 2) for shape in ring("y", (x, 0, 0), 0, 2.5, y, y + 1.3, "winding")),
            *ring("y", (x, 0, 0), 0, 2.2, 21, 22, "brass"),
            Shape((x - 0.5, 22, -0.5), (x + 0.5, 24, 0.5), "brass"),
            Shape((x - 1.9, 23.9, -1.9), (x + 1.9, 27.7, 1.9), "brass"),
            Shape((x - 1.3, 23.4, -1.3), (x + 1.3, 28.2, 1.3), "brass"),
            Shape((x - 2.4, 24.5, -1.3), (x + 2.4, 27.1, 1.3), "brass"),
            Shape((x - 1.3, 24.5, -2.4), (x + 1.3, 27.1, 2.4), "brass"),
        ]
    # The spark jumps in a zigzag
    spark = ((-2.7, -1.2, 25.4), (-1.4, 0.2, 26.4), (0, 1.5, 25.0), (1.3, 2.7, 26.0))
    result += [Shape((left, y - 0.35, -0.35), (right, y + 0.35, 0.35), "spark") for left, right, y in spark]
    joints = ((-1.35, 25.6, 26.2), (0.1, 25.2, 26.2), (1.4, 25.2, 25.8))
    return result + [Shape((x - 0.3, low, -0.3), (x + 0.3, high, 0.3), "spark") for x, low, high in joints]


def trash_can() -> list:
    """A bin with a lid, smaller than a block. It hides the flower pot it stands around."""
    size = 8.1
    result = [Shape((-size, 0.5, -size), (size, 15, size), "iron")]
    for y in (0, 7, 14.2):
        result.append(Shape((-size - 0.4, y, -size - 0.4), (size + 0.4, y + 1.2, size + 0.4), "dark_iron"))
    for x in (-5, 5):
        for z in (-size - 0.2, size):
            result.append(Shape((x - 0.7, 1.2, z), (x + 0.7, 14.2, z + 0.2), "dark_iron"))
    result += [
        Shape((-size - 0.7, 15.4, -size - 0.7), (size + 0.7, 17, size + 0.7), "patina"),
        Shape((-6.5, 17, -6.5), (6.5, 18.2, 6.5), "patina"),
        Shape((-4, 18.2, -4), (4, 19, 4), "patina"),
        *(Shape((x - 0.5, 19, -0.6), (x + 0.5, 20.5, 0.6), "dark_iron") for x in (-2, 2)),
        Shape((-2.5, 20.5, -0.6), (2.5, 21.4, 0.6), "dark_iron"),
        # A label with an arrow down into it
        Shape((-3.6, 2.6, -size - 0.5), (3.6, 12, -size), "paper"),
        Shape((-0.7, 6.4, -size - 0.7), (0.7, 11, -size - 0.5), "green"),
        Shape((-2.2, 5.6, -size - 0.7), (2.2, 6.4, -size - 0.5), "green"),
        Shape((-1.5, 4.8, -size - 0.7), (1.5, 5.6, -size - 0.5), "green"),
        Shape((-0.7, 4, -size - 0.7), (0.7, 4.8, -size - 0.5), "green"),
    ]
    width, height = 0.68, 0.74
    return [
        shape._replace(**{
            end: (corner[0] * width, corner[1] * height, corner[2] * width)
            for end, corner in (("low", shape.low), ("high", shape.high))
        })
        for shape in result
    ]


APPARATUS = {
    "gear_small": lambda: gear(8, 8, 3, ("brass", "dark_brass")),
    "gear_large": lambda: gear(20, 16, 4, ("copper", "brass")),
    "apparatus_boiler": boiler,
    "apparatus_telescope": telescope,
    "apparatus_coil": coil,
    "trash_can": trash_can,
}
# These turn around their middle, everything else stands on the ground
CENTERED = ("gear_small", "gear_large")
GLOWING = {"spark": 15, "ember": 13}

# endregion
# region Goods

GOODS_COLORS = {
    "k": "#33261F",
    "w": "#FBF7EC",
    "W": "#DAD2C0",
    "l": "#B7C9E0",
    "L": "#7F9CC2",
    "b": "#B98046",
    "B": "#8A5A2E",
    "h": "#DDAA68",
    "g": "#6FB35C",
    "G": "#3F7D41",
    "p": "#F2A6C0",
    "P": "#FBE3EA",
    "y": "#F6CB45",
    "Y": "#C8912B",
    "o": "#FFE79A",
    "t": "#9CCB7A",
    "T": "#6DA45C",
    "c": "#D97B42",
    "C": "#9C4A24",
    "a": "#F7B384",
    "s": "#A9B0BA",
    "S": "#6B727D",
    "r": "#C8453B",
    "x": "#5B3A22",
}
GOODS = {
    # A down pillow with stripes and a feather that peeks out
    "pillow": """
        ................
        ............ww..
        ...........wWw..
        ..kk......wWk...
        .kwwkkkkkkkkwk..
        .kwwlwwwlwwwwwk.
        ..kwlwwwlwwwlwk.
        ..kwlwwwlwwwlwk.
        ..kwlwwwlwwwlwk.
        ..kwlwwwlwwwlwk.
        ..kWlwwwlwwwlwk.
        .kwWLWWWLWWWLWwk
        .kwWWkkkkkkkWWwk
        ..kkk.......kkk.
        ................
        ................
    """,
    # A basket of reed with a handle
    "reed_basket": """
        ................
        .....kkkkkk.....
        ....khhbbbbk....
        ...khk....kbk...
        ..khk......kbk..
        ..khk......kbk..
        .kkbkkkkkkkkbkk.
        khhbbhhbbhhbbhBk
        kBBBBBBBBBBBBBBk
        .khbbhhbbhhbbBk.
        .kbhhbbhhbbhhBk.
        .khbbhhbbhhbbBk.
        ..kbhhbbhhbbBk..
        ..kBBBBBBBBBBk..
        ...kkkkkkkkkk...
        ................
    """,
    # A cup of tea with a water lily in it
    "water_lily_tea": """
        .....W....W.....
        ....W......W....
        .....WppW.......
        .....pPPp.......
        ....pPyyPp......
        ..kkppPPppkk....
        .kwwGGppGGwwk...
        .kwtTGGGGtTwkkk.
        .kwkttTTttkwwwwk
        .kwwkkkkkkwwkkwk
        .kwwwwwwwwwWk.wk
        .kwwwGwwGwwWkwwk
        .kwwwwGGwwwWwwk.
        ..kwwwwwwwWWkk..
        ...kWWWWWWWk....
        ....kkkkkkk.....
    """,
    # Two biscuits with the print of a webbed foot
    "pond_biscuits": """
        ................
        ......kkkkk.....
        ....kkhhhhhkk...
        ...khhhhhhhhhk..
        ...khhhhhhBhhbk.
        ..khhkkkkkhhhbk.
        ..kkkhhhhhkkhbk.
        .khhhhhBhhhhkbk.
        .khhBhhBhhBhbkk.
        khhhhBhBhBhhhbk.
        khhhhBBBBBhhhbk.
        khhhhhBBBhhhhbk.
        .khhhhhBhhhhbk..
        .kbhhhhhhhhbbk..
        ..kkbbbbbbbkk...
        ....kkkkkkk.....
    """,
    "brass_gear": """
        ......kkkk......
        ..kk..koyk..kk..
        .koykkkoykkkoyk.
        .kyyyoooyyyyyYk.
        ..kyoyyyyyyyYk..
        ..koyyykkyyyyk..
        kkkoyyk..kyyykkk
        kooyyk....kyyyYk
        kyyyyk....kyyYYk
        kkkyyyk..kyyYkkk
        ..kyyyykkyyyYk..
        ..kyyyyyyyyyYk..
        .kyyyyyyyYYYyYk.
        .kyYkkkyYkkkYYk.
        ..kk..kyYk..kk..
        ......kkkk......
    """,
    "copper_spring": """
        ................
        ....kkkkkkkk....
        ...kaaacccccCk..
        ...kkkkkkkkcCk..
        ....kaaccccCk...
        ...kacCkkkkk....
        ...kkaacccCkk...
        ....kkkkkkcCk...
        ....kaaccccCk...
        ...kacCkkkkk....
        ...kkaacccCkk...
        ....kkkkkkcCk...
        ....kaaccccCk...
        ...kacCkkkkkkk..
        ...kCCCCCCCCCk..
        ....kkkkkkkkk...
    """,
    # Gears in a small case, with a key to wind them up
    "clockwork": """
        ............kkk.
        ...........kyyYk
        ..kkkkkkkk.kykYk
        .kooyyyyyYkkyyYk
        kokkkkkkkkYkkkk.
        kyksSkkSskYkyk..
        kyssSSSSsskYkyk.
        kykSSkkSSkkYYYk.
        kykSSkkSSkkYkkk.
        kyssSSSSsskYk...
        kyksSkcSckkYk...
        kykkkkccccCkk...
        kykkkcckkcCYk...
        kokkkkccccCYk...
        .kYYYYYcYCYk....
        ..kkkkkkkkk.....
    """,
}


# Geyser has to know what one can eat; the values are those of PondBiscuits in Space
EDIBLE = {
    "pond_biscuits": {
        "components": {
            "minecraft:consumable": {"animation": "eat", "consume_seconds": 1.6},
            "minecraft:food": {"nutrition": 2, "saturation": 0.4, "can_always_eat": True},
        }
    }
}


def good_picture(name: str) -> list:
    rows = GOODS[name].split()
    if len(rows) != 16 or any(len(row) != 16 for row in rows):
        raise ValueError(f"{name} is not 16 x 16: {[len(row) for row in rows]}")
    return colored(rows)


def colored(rows: list) -> list:
    return [[(0, 0, 0, 0) if char == "." else (*rgb(GOODS_COLORS[char]), 255) for char in row] for row in rows]


# endregion
# region Symbols

# Flat pictures that stand for a kind of thing and are nothing one can have: in front of the groups of the shop. Without the dark
# edge, which every one of them gets
SYMBOLS = {
    # A backpack
    "basics": """
        ......CC......
        .....C..C.....
        ...cccccccc...
        ..cccccccccc..
        ..cccccccccc..
        ..CCCCCCCCCC..
        ..cccCyyCccc..
        .ccccCyyCcccc.
        .cccccccccccc.
        .ccCCCCCCCCcc.
        .ccChhhhhhCcc.
        .ccChhhhhhCcc.
        ..cCCCCCCCCc..
        ..cccccccccc..
    """,
    # Somebody in a space suit
    "space_suit": """
        .....wwww.....
        ....wwwwww....
        ....wLLLLw....
        ....wLLllw....
        ....wwwwww....
        ...WwwwwwwW...
        ..wwwwrrwwww..
        .wwWwwwwwwWww.
        .ww.wwwwww.ww.
        .ss.WwwwwW.ss.
        ....wwwwww....
        ....www.ww....
        ....wwW.ww....
        ....sss.sss...
    """,
    # A steering wheel
    "vehicles": """
        ....SSSSSS....
        ..SSSSSSSSSS..
        .SSS......SSS.
        .SS........SS.
        SS..........SS
        SS....rr....SS
        SSSSSrrrrSSSSS
        SSSSSrrrrSSSSS
        SS....rr....SS
        SS....SS....SS
        .SS...SS...SS.
        .SSS..SS..SSS.
        ..SSSSSSSSSS..
        ....SSSSSS....
    """,
    # The hook of a crane
    "cargo": """
        ......SS......
        ......SS......
        ......SS......
        ....yyyyyy....
        ....yyyyyy....
        ....YYYYYY....
        ......ss......
        ......ss......
        .......ss.....
        ........ss....
        ..s.....ss....
        ..ss....ss....
        ...ssssss.....
        ....ssss......
    """,
    # A planet with a ring
    "spaceships": """
        ............hh
        .....cccc..hhh
        ...cccccccchh.
        ..caaccccchhc.
        ..caccccchhcc.
        .ccccccchhcccc
        .ccccchhhcccc.
        .ccchhhcccccc.
        .chhhcccccccC.
        .hhcccccccccC.
        hhccccccccCC..
        hh..ccccCCC...
        h....CCCC.....
        ..............
    """,
    # A paper plane
    "planes": """
        ..............
        ............ww
        ..........wwww
        ........wwwWw.
        ......wwwwWww.
        ....wwwwwWwww.
        ..wwwwwwWwww..
        wwwwwwwWwwww..
        .WwwwwWwwww...
        ...WwWwwwww...
        ....LLwwww....
        ....LL.www....
        ....L...w.....
        ..............
    """,
    # A gear
    "tools": """
        .....ssss.....
        .....ssss.....
        ..ss.ssss.ss..
        .ssssssssssss.
        ..ssssssssss..
        ..sssSSSSsss..
        sssssS..Ssssss
        sssssS..Ssssss
        ..sssSSSSsss..
        ..ssssssssss..
        .ssssssssssss.
        ..ss.ssss.ss..
        .....ssss.....
        .....ssss.....
    """,
    # A mountain with a tunnel
    "mining": """
        ......ww......
        .....wwww.....
        .....wSSw.....
        ....SSSSSS....
        ....SSSSSS..s.
        ...SSSSSSSSsss
        ..SSSSSSSSSsss
        ..SSSSkkSSSsss
        .SSSBBkkBBSSss
        .SSSBkkkkBSSss
        SSSSBkkkkBSSSs
        SSSSBkkkkBSSSs
        SSSSBhhhhBSSSs
        SSSSBkkkkBSSSs
    """,
    # A target
    "combat": """
        ....rrrrrr....
        ..rrrrrrrrrr..
        .rrwwwwwwwwrr.
        .rwwwwwwwwwwr.
        rrwwwrrrrwwwrr
        rrwwrrrrrrwwrr
        rrwwrryyrrwwrr
        rrwwrryyrrwwrr
        rrwwrrrrrrwwrr
        rrwwwrrrrwwwrr
        .rwwwwwwwwwwr.
        .rrwwwwwwwwrr.
        ..rrrrrrrrrr..
        ....rrrrrr....
    """,
    # A bolt of lightning
    "power": """
        ......yyyyyy..
        .....yyyyyy...
        .....yyyyy....
        ....yyyyyy....
        ....yyyyy.....
        ...yyyyyyyyy..
        ...yyyyyyyy...
        .......yyy....
        ......yyy.....
        ......yy......
        .....yy.......
        .....y........
        ....y.........
        ..............
    """,
    # A sign that hangs in the air
    "floating_text": """
        ..............
        .wwwwwwwwwwww.
        wwwwwwwwwwwwww
        wwkkkkkwkkkkww
        wwwwwwwwwwwwww
        wwkkkwkkkkkkww
        wwwwwwwwwwwwww
        wwkkkkkkkwwwww
        wwwwwwwwwwwwww
        .wwwwwwwwwwww.
        ..............
        ....llllll....
        ...l......l...
        ....llllll....
    """,
    # The head of a duck
    "duck_market": """
        ....yyyyyy....
        ...yyyyyyyy...
        ..yyyyyyyyyy..
        ..yykkyyyyyy..
        ..yykkyyyyyy..
        .cccyyyyyyyy..
        cccccyyyyyyy..
        CCCCCyyyyyyy..
        ..yyyyyyyyyY..
        ...yyyyyyyY...
        ....rrrrrr....
        ...rrrrrrrrr..
        ...yyrrryyyyy.
        ..yyyrryyyyyy.
    """,
}


def symbol_picture(name: str) -> list:
    rows = SYMBOLS[name].split()
    if len(rows) != 14 or any(len(row) != 14 for row in rows):
        raise ValueError(f"{name} is not 14 x 14: {[len(row) for row in rows]}")
    empty = "." * 16
    rows = [empty, *(f".{row}." for row in rows), empty]

    def char(x: int, y: int) -> str:
        around = ((x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if rows[y][x] == "." and any(0 <= a < 16 and 0 <= b < 16 and rows[b][a] != "." for a, b in around):
            return "k"
        return rows[y][x]

    return colored(["".join(char(x, y) for x in range(16)) for y in range(16)])


# endregion
# region Files

# Everything in 3D below cyberente:town/
SHAPES = {**{f"marker/{name}": lambda name=name: marker(name) for name in MARKERS}, **APPARATUS}


def write_item(name: str) -> None:
    write_json(ITEMS / f"town/{name}.json", {"model": {"type": "minecraft:model", "model": f"cyberente:item/town/{name}"}})


def shape_element(shape: Shape, middle: tuple) -> dict:
    light = GLOWING.get(shape.tile)
    return element(ATLAS, shape, middle) | ({"light_emission": light} if light else {})


def java() -> None:
    for folder in (MODELS, ITEMS, TEXTURES):
        shutil.rmtree(folder / "town", ignore_errors=True)
    car_render.write_png(TEXTURES / f"{ATLAS.name}.png", ATLAS.pixels())
    display = {
        "gui": {"rotation": [15, 205, 0], "scale": [0.6, 0.6, 0.6]},
        "ground": {"translation": [0, 2, 0], "scale": [0.4, 0.4, 0.4]},
    }
    textures = {"tiles": f"cyberente:item/{ATLAS.name}", "particle": "#tiles"}
    write_json(MODELS / "town/base.json", {"textures": textures, "display": display})
    for name, shapes in SHAPES.items():
        middle = (8, 8, 8) if name in CENTERED or name.startswith("marker/") else (8, 0, 8)
        write_json(MODELS / f"town/{name}.json", {"parent": BASE, "elements": [shape_element(shape, middle) for shape in shapes()]})
        write_item(name)
    for name in GOODS:
        car_render.write_png(TEXTURES / f"town/{name}.png", good_picture(name))
        flat = {"parent": "minecraft:item/generated", "textures": {"layer0": f"cyberente:item/town/{name}"}}
        write_json(MODELS / f"town/{name}.json", flat)
        write_item(name)
    for folder in (MODELS, ITEMS, TEXTURES):
        shutil.rmtree(folder / "symbol", ignore_errors=True)
    for name in SYMBOLS:
        car_render.write_png(TEXTURES / f"symbol/{name}.png", symbol_picture(name))
        flat = {"parent": "minecraft:item/generated", "textures": {"layer0": f"cyberente:item/symbol/{name}"}}
        write_json(MODELS / f"symbol/{name}.json", flat)
        write_json(ITEMS / f"symbol/{name}.json", {"model": {"type": "minecraft:model", "model": f"cyberente:item/symbol/{name}"}})


def bedrock() -> None:
    """Only goods and symbols. Names of Bedrock have no folders, so they are cyberente:town_<good> there."""
    path = ROOT / "bedrock/textures/item_texture.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for name in GOODS:
        data["texture_data"][f"cyberente.town_{name}"] = {"textures": f"textures/item/town/{name}"}
        car_render.write_png(ROOT / f"bedrock/textures/item/town/{name}.png", good_picture(name))
    for name in SYMBOLS:
        data["texture_data"][f"cyberente.symbol_{name}"] = {"textures": f"textures/item/symbol/{name}"}
        car_render.write_png(ROOT / f"bedrock/textures/item/symbol/{name}.png", symbol_picture(name))
    write_json(path, data)
    path = ROOT / "geysermc/geyser_mappings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    models = {f"cyberente:town/{name}": f"cyberente:town_{name}" for name in GOODS}
    models |= {f"cyberente:symbol/{name}": f"cyberente:symbol_{name}" for name in SYMBOLS}
    paper = [entry for entry in data["items"]["minecraft:paper"] if entry.get("model") not in models]
    paper += [
        {"bedrock_identifier": name, "model": model, "type": "definition"} | EDIBLE.get(model.removeprefix("cyberente:town/"), {})
        for model, name in models.items()
    ]
    data["items"]["minecraft:paper"] = paper
    write_json(path, data)


# endregion
# region Pictures

BACKGROUND = (0x46, 0x50, 0x62, 255)
SIZE = 200


def framed(rows: list) -> list:
    return [[(*(round(p[i] * p[3] / 255 + BACKGROUND[i] * (1 - p[3] / 255)) for i in range(3)), 255) for p in row] for row in rows]


def picture(name: str, yaw: float = 150, pitch: float = 18) -> list:
    if name in GOODS:
        zoom, edge = 10, (SIZE - 160) // 2
        empty = [(0, 0, 0, 0)] * SIZE
        pixels = car_render.read_png(TEXTURES / f"town/{name}.png")
        big = [[(0, 0, 0, 0)] * edge + [p for p in row for _ in range(zoom)] + [(0, 0, 0, 0)] * edge for row in pixels for _ in range(zoom)]
        return framed([empty] * edge + big + [empty] * edge)
    model = json.loads((ITEMS / f"town/{name}.json").read_text(encoding="utf-8"))["model"]
    quads = car_render.java_item_quads(model, 0)
    points = [point for quad in quads for point in quad[0]]
    low, high = ([edge(point[i] for point in points) for i in range(3)] for edge in (min, max))
    middle = [(a + b) / 2 for a, b in zip(low, high)]
    scale = SIZE * 1.6 / max(b - a for a, b in zip(low, high))
    return framed(car_render.shrink(car_render.render(quads, SIZE * 2, SIZE * 2, scale, yaw, pitch, middle), 2))


def preview(path: Path) -> None:
    """Markers of the ducks and of the stations; decoration from the front, with the gears twice and the apparatus also from behind; goods."""
    lines = (
        [picture(f"marker/{name}") for name in list(MARKERS)[:DUCK_MARKERS]],
        [picture(f"marker/{name}") for name in list(MARKERS)[DUCK_MARKERS:]],
        [picture(name) for name in APPARATUS],
        [picture(name, 330) for name in APPARATUS],
        [picture(name) for name in GOODS],
    )
    columns, rows = max(len(line) for line in lines), []
    for line in lines:
        line += [[[BACKGROUND] * SIZE] * SIZE] * (columns - len(line))
        rows += [sum((image[y] for image in line), []) for y in range(SIZE)]
    car_render.write_png(path, rows)


# endregion

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--preview":
        preview(Path(sys.argv[2]))
    else:
        java()
        bedrock()
        print(f"{len(SHAPES)} models and {len(GOODS)} goods of Quakenburg written.")
