#!/usr/bin/env python3
"""
Generates what the creatures on moon and Mars wear: the space suit of the moon cows, the helmets of the raiders and of
their leader, and the head of the boulder.

The plugin gives them a block of the game with a name in ``custom_model_data``: white concrete, red and black stained glass and
chiseled red sandstone. This pack only replaces the blocks with that name. Without the pack, or with an old one, the block stays, so a
missing texture is never seen. Bedrock players see the suit as part of the glass helmet (``generate_cow_helmet.py``).

Writes:

- java/assets/minecraft/items/<block>.json                 which look a block has
- java/assets/cyberente/models/item/<look>.json            the models
- java/assets/cyberente/textures/item/space_life*.png      one texture for all of them, one for the glass

Run from the repo root: ``python3 -I scripts/generate_space_life.py && pnpm format``. ``--preview <file>`` only draws them. No
dependencies besides the standard library.
"""

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import car_render  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

TILE = 16
SIDES = ("north", "east", "south", "west", "up", "down")

# Size of the coat in the plugin (CowHelmet.COAT), in pixels of the cow: the model is stretched to it
COAT = (12.8, 10.88, 15.04)


# ---------------------------------------------------------------- Texture


def shade(color: int, amount: float) -> tuple:
    parts = (color >> 16 & 255, color >> 8 & 255, color & 255)
    return (*(max(0, min(255, round(part * amount))) for part in parts), 255)


def plain(color: int, noise: float = 0.03):
    """One color with a soft edge and a bit of noise."""

    def paint(x: int, y: int, rng: random.Random) -> tuple:
        edge = 0.9 if x in (0, 15) or y in (0, 15) else 1.0
        return shade(color, edge + rng.uniform(-noise, noise))

    return paint


def quilt(x: int, y: int, rng: random.Random) -> tuple:
    """White cloth with seams."""
    if x % 8 == 0 or y % 8 == 0:
        return shade(0xBFC8D4, 1)
    if x % 8 == 1 or y % 8 == 1:
        return shade(0xFFFFFF, 1)
    return shade(0xE9EDF2, 1 + rng.uniform(-0.02, 0.02))


def panel(x: int, y: int, rng: random.Random) -> tuple:
    """A small device with lights."""
    if x in (0, 15) or y in (0, 15):
        return shade(0x47536A, 1)
    lights = {(3, 3): 0xFF5A4A, (7, 3): 0x5BFF6A, (11, 3): 0x3FE0FF}
    for (left, top), color in lights.items():
        if left <= x < left + 2 and top <= y < top + 3:
            return shade(color, 1)
    if 3 <= x <= 12 and 8 <= y <= 12:
        return shade(0x1D3A4A if (y - 8) % 2 else 0x3FC8DC, 1)
    return shade(0x8D98AA, 1)


def visor(color: int, alpha: int, shine: int):
    """Tinted glass with two reflections."""

    def paint(x: int, y: int, rng: random.Random) -> tuple:
        bright = x - y in (3, 4) or x - y == -6
        return (*shade(color, 1.5 if bright else 1)[:3], shine if bright else alpha)

    return paint


def rock(x: int, y: int, rng: random.Random) -> tuple:
    layer = (0.94, 1.04, 0.98, 1.08)[(y + (x // 5) % 2) // 2 % 4]
    crack = (x * 3 + y * 5) % 23 == 0 or (x - 2 * y) % 29 == 0
    return shade(0xA5521F, (0.62 if crack else layer) + rng.uniform(-0.05, 0.05))


def ember(x: int, y: int, rng: random.Random) -> tuple:
    middle = 1 - max(abs(x - 7.5), abs(y - 7.5)) / 7.5
    return (255, round(120 + 120 * middle), round(20 + 100 * middle), 255)


TILES = {
    "cloth": quilt,
    "white": plain(0xF2F5F9),
    "steel": plain(0xAEB8C6, 0.05),
    "dark": plain(0x3A4356),
    "blue": plain(0x2FA9C9),
    "orange": plain(0xF08A24),
    "red": plain(0xD8322C),
    "gold": plain(0xF2C230, 0.05),
    "panel": panel,
    "rock": rock,
    "ember": ember,
    "rust": plain(0x6E3A22, 0.08),
}

# On a texture of their own: the game sorts everything that shares one with something see-through
GLASS = {"raider_glass": visor(0xB01C1C, 120, 190), "leader_glass": visor(0x1A1420, 170, 210)}

# Name in the models: file, tiles, tiles beside each other
TEXTURES = {"life": ("space_life", TILES, 4), "glass": ("space_life_glass", GLASS, 2)}


def texture(key: str) -> list:
    _, tiles, columns = TEXTURES[key]
    rows = [[(0, 0, 0, 0)] * (columns * TILE) for _ in range(columns * TILE)]
    for index, paint in enumerate(tiles.values()):
        rng = random.Random(index)
        left, top = index % columns * TILE, index // columns * TILE
        for y in range(TILE):
            for x in range(TILE):
                rows[top + y][left + x] = paint(x, y, rng)
    return rows


def face(tile: str) -> dict:
    """The whole tile, a bit smaller so that nothing of the next one shows."""
    key = "glass" if tile in GLASS else "life"
    _, tiles, columns = TEXTURES[key]
    index = list(tiles).index(tile)
    size, gap = 16 / columns, 0.02
    left, top = index % columns * size, index // columns * size
    uv = [round(value, 3) for value in (left + gap, top + gap, left + size - gap, top + size - gap)]
    return {"uv": uv, "texture": f"#{key}"}


# ---------------------------------------------------------------- Models


def box(low, high, tile: str, glow: int = 0, **sides) -> dict:
    """A cuboid; ``sides`` have another tile, or none if it is empty."""
    faces = {}
    for side in SIDES:
        name = sides.get(side, tile)
        if name:
            faces[side] = face(name)
    element = {"from": [round(v, 3) for v in low], "to": [round(v, 3) for v in high], "faces": faces}
    if glow:
        element["light_emission"] = glow
    return element


def on_cow(low, high, tile: str, glow: int = 0, **sides) -> dict:
    """In pixels of the cow around the middle of the coat; the front is at -Z."""
    return box(
        [low[i] * 16 / COAT[i] + 8 for i in range(3)], [high[i] * 16 / COAT[i] + 8 for i in range(3)], tile, glow, **sides
    )


def cow_suit() -> list:
    x, y, z = (side / 2 for side in COAT)
    elements = [
        on_cow((-x, -y, -z), (x, y, z), "cloth"),
        # Collar towards the helmet, a stripe around the body and the end of the coat
        on_cow((-4.8, -3.2, -z - 0.7), (4.8, y + 0.3, -z), "blue", south=None),
        on_cow((-x - 0.25, -y - 0.2, 2.2), (x + 0.25, y + 0.25, 4.2), "blue"),
        on_cow((-x - 0.15, -y - 0.15, z - 0.8), (x + 0.15, y + 0.15, z + 0.15), "steel"),
        # Hose from the tanks to the helmet
        on_cow((-0.7, y, -z - 0.4), (0.7, y + 1.4, -4.5), "dark"),
        # Aerial
        on_cow((4.6, y, 5.0), (5.1, y + 6.5, 5.5), "steel"),
        on_cow((4.2, y + 6.5, 4.6), (5.5, y + 7.8, 5.9), "red", 12),
    ]
    for left in (-4.4, 0.6):
        elements += [
            on_cow((left, y, -4.0), (left + 3.8, y + 3.6, 1.6), "white"),
            on_cow((left - 0.15, y, -4.6), (left + 3.95, y + 3.75, -3.4), "orange"),
            on_cow((left - 0.15, y, 0.6), (left + 3.95, y + 3.75, 1.8), "orange"),
        ]
    for low, high, side in ((x, x + 0.9, "east"), (-x - 0.9, -x, "west")):
        elements.append(on_cow((low, -1.6, -5.6), (high, 2.6, -1.2), "steel", **{side: "panel"}))
    return elements


def helmet(glass: str, trim: str) -> list:
    """Around the head of an illager: the bright front is open to the visor, the back is solid."""
    return [
        box((0.4, 1.5, 0.4), (15.6, 14.5, 15.6), glass, up=None, down=None),
        box((-0.4, -0.8, -0.4), (16.4, 1.6, 16.4), "dark"),
        box((-0.2, 14.2, -0.2), (16.2, 16.2, 16.2), "dark"),
        box((-0.3, 1.5, 9.5), (16.3, 14.4, 16.3), "steel"),
        box((6.6, 15.8, -0.4), (9.4, 17.0, 16.4), trim),
        box((-1.6, 4.5, 6.0), (0.0, 10.5, 12.0), trim),
        box((16.0, 4.5, 6.0), (17.6, 10.5, 12.0), trim),
    ]


def raider_helmet() -> list:
    return helmet("raider_glass", "red")


def raider_leader_helmet() -> list:
    crest = [
        box((7.0, 16.5, 1.0), (9.0, 21.0, 4.0), "gold"),
        box((7.0, 16.5, 5.5), (9.0, 23.0, 8.5), "gold"),
        box((7.0, 16.5, 10.0), (9.0, 21.0, 13.0), "gold"),
        box((16.6, 10.0, 8.6), (17.2, 22.0, 9.2), "steel"),
        box((16.3, 22.0, 8.3), (17.5, 23.2, 9.5), "red", 12),
    ]
    return helmet("leader_glass", "gold") + crest


def boulder_head() -> list:
    return [
        box((1, 0, 1), (15, 14, 15), "rock"),
        # Brow, chin and cheeks stand out
        box((0, 9.5, -0.8), (16, 13.0, 4), "rust"),
        box((2.5, -0.8, -1.2), (13.5, 3.0, 5), "rust"),
        box((-0.8, 3, 4), (2, 10, 13), "rock"),
        box((14, 2, 3), (16.8, 9, 12), "rock"),
        box((3, 13, 5), (10, 17, 13), "rock"),
        box((9, 13, 3), (13, 15.6, 9), "rust"),
        # Eyes and glowing cracks
        box((3.2, 6.4, 0.6), (6.2, 8.8, 1.4), "ember", 14),
        box((9.8, 6.4, 0.6), (12.8, 8.8, 1.4), "ember", 14),
        box((7.4, 13.8, 0.8), (8.4, 14.2, 13), "ember", 10),
    ]


# Look: the block of the game that carries it, its model
LOOKS = {
    "cow_suit": ("white_concrete", cow_suit),
    "raider_helmet": ("red_stained_glass", raider_helmet),
    "raider_leader_helmet": ("black_stained_glass", raider_leader_helmet),
    "boulder_head": ("chiseled_red_sandstone", boulder_head),
}


# ---------------------------------------------------------------- Files


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=4) + "\n", encoding="utf-8")


def write() -> None:
    for key, (file, _, _) in TEXTURES.items():
        car_render.write_png(ROOT / f"java/assets/cyberente/textures/item/{file}.png", texture(key))
    for name, (block, elements) in LOOKS.items():
        parts = elements()
        used = {side["texture"][1:] for part in parts for side in part["faces"].values()}
        textures = {key: f"cyberente:item/{TEXTURES[key][0]}" for key in sorted(used, reverse=True)}
        write_json(
            ROOT / f"java/assets/cyberente/models/item/{name}.json",
            {"textures": {**textures, "particle": "#life"}, "elements": parts},
        )
        case = {"when": f"cyberente:{name}", "model": {"type": "minecraft:model", "model": f"cyberente:item/{name}"}}
        write_json(
            ROOT / f"java/assets/minecraft/items/{block}.json",
            {
                "model": {
                    "type": "minecraft:select",
                    "property": "minecraft:custom_model_data",
                    "cases": [case],
                    "fallback": {"type": "minecraft:model", "model": f"minecraft:block/{block}"},
                }
            },
        )


def quads(name: str, size=(16, 16, 16)) -> list:
    """The model with its middle at 0, in blocks; ``size`` in pixels is what a full block is stretched to."""
    images = {f"#{key}": texture(key) for key in TEXTURES}
    result = []
    for element in LOOKS[name][1]():
        faces = {}
        for side, part in element["faces"].items():
            image = images[part["texture"]]
            faces[side] = (*(v * len(image) / 16 for v in part["uv"]), image)
        low, high = ([(point[i] - 8) / 16 * size[i] / 16 for i in range(3)] for point in (element["from"], element["to"]))
        result += car_render.cuboid(low, high, faces)
    return result


def preview(path: Path) -> None:
    rows = None
    for name in LOOKS:
        size = COAT if name == "cow_suit" else (16, 16, 16)
        line = []
        for yaw in (145, 215, 325):
            drawn = car_render.render(quads(name, size), 640, 560, 300, yaw, 22, (0, 0.1, 0))
            line.append(car_render.shrink(drawn, 2))
        part = [sum((picture[y] for picture in line), []) for y in range(len(line[0]))]
        rows = part if rows is None else rows + part
    car_render.write_png(path, [[pixel if pixel[3] else (58, 64, 78, 255) for pixel in row] for row in rows])


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--preview":
        preview(Path(sys.argv[2]))
    else:
        write()
        print("Space life written.")
