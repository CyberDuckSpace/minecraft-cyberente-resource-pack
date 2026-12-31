"""
Java item models from coloured boxes: shapes, painted tiles on one texture and the elements of a model. Used by ``generate_ducks.py``
and ``generate_town_items.py``.

A shape is given in pixels: 16 are one block, 0/0/0 is the middle of the ground, the front is at -Z (north in the model, so an item
display looks where its yaw points). Angles are only multiples of 22.5 up to 45 degrees: Minecraft 26.3 takes any angle, but the pack
also serves older versions, and those drop the whole model otherwise.
"""

import json
import random
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "java/assets/cyberente/models/item"
ITEMS = ROOT / "java/assets/cyberente/items"
TEXTURES = ROOT / "java/assets/cyberente/textures/item"

SIDES = ("north", "east", "south", "west", "up", "down")
ANGLES = (-45, -22.5, 0, 22.5, 45)
# Where a model may reach, in the coordinates of its file
LOWEST, HIGHEST = -16, 32

# region Shapes


class Shape(NamedTuple):
    low: tuple
    high: tuple
    tile: str
    # Moves together with everything of the same name
    bone: str = ""
    origin: tuple = (0, 0, 0)
    axis: str = "x"
    angle: float = 0

    def moved(self, offset: tuple) -> "Shape":
        low, high, origin = (tuple(p[i] + offset[i] for i in range(3)) for p in (self.low, self.high, self.origin))
        return self._replace(low=low, high=high, origin=origin)

    def mirrored(self, bone: str) -> "Shape":
        """On the other side, left and right."""
        return self._replace(
            low=(-self.high[0], *self.low[1:]),
            high=(-self.low[0], *self.high[1:]),
            origin=(-self.origin[0], *self.origin[1:]),
            angle=self.angle if self.axis == "x" else -self.angle,
            bone=bone,
        )


def radial(axis: str, middle: tuple, step: int, near: float, far: float, half: float, low: float, high: float, tile: str) -> Shape:
    """
    A box that points away from an axis, 16 steps are a full turn.

    :param near: distance of its inner end from the axis, ``far`` of its outer end, ``half`` of its width
    :param low: where it starts along the axis, measured from the middle
    """
    along = "xyz".index(axis)
    first, second = (along + 1) % 3, (along + 2) % 3
    quarter, rest = divmod(step % 16 + 1, 4)
    out, side = ((first, second), (second, first))[quarter % 2]
    sign = 1 if quarter % 4 < 2 else -1
    start, end = [0.0] * 3, [0.0] * 3
    start[out], end[out] = sorted((sign * near, sign * far))
    start[side], end[side] = -half, half
    start[along], end[along] = low, high
    shape = Shape(tuple(start), tuple(end), tile, axis=axis, angle=(rest - 1) * 22.5)
    return shape.moved(middle)


def ring(axis: str, middle: tuple, near: float, far: float, low: float, high: float, tile: str) -> list:
    """16 boxes around an axis; from 0 on it is a disc. Boxes that overlap differ a hair in height, so no two faces share a place."""
    half = far * 0.2
    return [
        radial(axis, middle, step, near, far, half, low + step % 8 * 0.012, high - step % 8 * 0.012, tile)
        for step in range(16)
    ]


# endregion
# region Tiles


def rgb(color: str) -> tuple:
    return tuple(int(color.lstrip("#")[i : i + 2], 16) for i in (0, 2, 4))


def bright(color: str) -> tuple:
    """A little lighter than wanted, because the game darkens every side but the top. Keeps the hue."""
    parts = rgb(color)
    factor = min(1.22, 255 / max(parts))
    return tuple(round(value * factor) for value in parts)


def plain(x: int, y: int, rng: random.Random) -> float:
    return 1


def cloth(x: int, y: int, rng: random.Random) -> float:
    return (1.0 if (x + y) % 2 else 0.94) + rng.uniform(-0.02, 0.02)


def straw(x: int, y: int, rng: random.Random) -> float:
    """Woven: short strips, across and along in turns."""
    across = (x // 4 + y // 4) % 2
    return (0.84 if (y if across else x) % 4 == 3 else 1.0) - rng.uniform(0, 0.05)


def leather(x: int, y: int, rng: random.Random) -> float:
    return 0.97 + rng.uniform(-0.05, 0.03) - (0.06 if (x * 7 + y * 13) % 29 == 0 else 0)


def wood(x: int, y: int, rng: random.Random) -> float:
    return 0.96 - (0.12 if (x + (y // 7) % 3) % 5 == 0 else 0) + rng.uniform(-0.03, 0.03)


def metal(x: int, y: int, rng: random.Random) -> float:
    return 1.06 if (x + y) % 16 in (3, 4) else 0.97 + rng.uniform(-0.02, 0.02)


def knit(x: int, y: int, rng: random.Random) -> float:
    """Small V stitches."""
    return 0.8 if (y + abs(x % 4 - 2)) % 4 == 0 else 0.98


# How far down a feather reaches in each of its eight columns
ROUND = (1, 3, 4, 5, 5, 4, 3, 1)


def feathers(x: int, y: int, rng: random.Random) -> float:
    """Rows of round feathers that overlap like shingles."""
    row, down_to = divmod(y, 5)
    edge = ROUND[(x + 4 * (row % 2)) % 8]
    if down_to == edge - 1:
        return 0.85
    return (0.98 if down_to < edge else 0.93) + rng.uniform(-0.015, 0.015)


def quills(x: int, y: int, rng: random.Random) -> float:
    """Long feathers side by side, as at the tips of the wings."""
    return 0.55 if x % 4 == 0 else 0.68 + rng.uniform(-0.02, 0.02)


def stripes(x: int, y: int, rng: random.Random) -> float:
    return 0.84 if x % 4 == 0 else 1.0 + rng.uniform(-0.03, 0.03)


def down(x: int, y: int, rng: random.Random) -> float:
    """Soft, with a few small feathers."""
    return 0.92 if y % 6 == 2 and (x + y // 6 * 3) % 6 in (1, 3) or y % 6 == 3 and (x + y // 6 * 3) % 6 == 2 else 0.99


class Atlas:
    """One texture out of square tiles with two pixels per model pixel."""

    TILE = 32
    DENSITY = 2
    # Keeps the neighbours out, in pixels
    GAP = 0.05

    def __init__(self, name: str, tiles: dict) -> None:
        """:param tiles: name → (pattern, colour), and behind it which colour of the item paints it, if any"""
        self.name = name
        self.tiles = tiles
        self.columns = next(count for count in (1, 2, 4, 8) if count * count >= len(tiles))
        self.size = self.columns * self.TILE

    def corner(self, tile: str) -> tuple:
        index = list(self.tiles).index(tile)
        return index % self.columns * self.TILE, index // self.columns * self.TILE

    def tint(self, tile: str) -> int | None:
        entry = self.tiles[tile]
        return entry[2] if len(entry) > 2 else None

    def pixels(self) -> list:
        rows = [[(0, 0, 0, 0)] * self.size for _ in range(self.size)]
        for name, (pattern, color, *_) in self.tiles.items():
            rng, base = random.Random(name), bright(color)
            left, top = self.corner(name)
            for y in range(self.TILE):
                for x in range(self.TILE):
                    shade = pattern(x, y, rng)
                    rows[top + y][left + x] = (*(max(0, min(255, round(value * shade))) for value in base), 255)
        return rows

    def face(self, tile: str, width: float, height: float) -> dict:
        """A piece of the tile as big as the side: from the middle, and from the top down."""
        left, top = self.corner(tile)
        wide, high = (max(0.4, min(self.TILE - 2 * self.GAP, value * self.DENSITY)) for value in (width, height))
        left += (self.TILE - wide) / 2
        top += self.GAP
        uv = [round(value * 16 / self.size, 4) for value in (left, top, left + wide, top + high)]
        tint = self.tint(tile)
        return {"uv": uv, "texture": "#tiles"} | ({} if tint is None else {"tintindex": tint})


# endregion
# region Files


def element(atlas: Atlas, shape: Shape, middle: tuple = (8, 0, 8)) -> dict:
    low, high = ([round(point[i] + middle[i], 3) for i in range(3)] for point in (shape.low, shape.high))
    if any(a >= b for a, b in zip(low, high)):
        raise ValueError(f"empty shape: {shape}")
    if not all(LOWEST <= value <= HIGHEST for value in (*low, *high)):
        raise ValueError(f"too big for a model: {shape}")
    if shape.angle not in ANGLES:
        raise ValueError(f"older versions cannot turn this: {shape}")
    x, y, z = (high[i] - low[i] for i in range(3))
    sizes = {"north": (x, y), "south": (x, y), "east": (z, y), "west": (z, y), "up": (x, z), "down": (x, z)}
    result = {"from": low, "to": high}
    if shape.angle:
        origin = [round(shape.origin[i] + middle[i], 3) for i in range(3)]
        result["rotation"] = {"origin": origin, "axis": shape.axis, "angle": shape.angle}
    return result | {"faces": {side: atlas.face(shape.tile, *sizes[side]) for side in SIDES}}


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")


# endregion
