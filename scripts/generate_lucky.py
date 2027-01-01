#!/usr/bin/env python3
"""
Generates the Lucky Block of the islands in CyberEnte-Space: a violet block with a frame in the colors of the rainbow, a glowing
question mark on each side and a four-leaf clover on top.

In the world it is a red mushroom block with skin everywhere but below and in the east. That does not grow in nature, and buildings hardly
have it: only where a beam to the east lies on a single pillar. Skin on the four sides, for example, would be the middle of every pillar.
The plugin makes it, see ``LuckyLook`` in CyberEnte-Space. The item is the same block with ``cyberente:lucky_block`` in ``custom_model_data``.
Without the pack both are red mushroom blocks.

Adds to files that other scripts write, so it comes after ``generate:charging``:

- java/assets/minecraft/blockstates/red_mushroom_block.json    the state of the Lucky Block
- java/assets/minecraft/items/red_mushroom_block.json          its case
- bedrock/textures, geysermc                                   entries

Its own files are the model and the textures.

Run from the repo root: ``pnpm run generate:lucky && pnpm format``. ``--preview <file>`` only draws it.
No dependencies besides the standard library.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from car_render import cuboid, render  # noqa: E402
from generate_charging import PAD, PAD_BLOCK, pad_states  # noqa: E402
from generate_ores import SIDES, update_json, write_json, write_png  # noqa: E402
from generate_suit_modules import select  # noqa: E402

LUCKY = "lucky_block"
BLOCK = PAD_BLOCK

# The sides of the block that have skin in this state. Only change it together with the plugin.
SKIN = ("up", "north", "south", "west")

GLOW = 15
SIZE = 16
ICON_SIZE = 64
FINE = 4

# Around the edge, each with its shadow
RAINBOW = (0xFF5A5F, 0xFF9F2E, 0xFFE04A, 0x7BE04E, 0x3FD9D0, 0x4A9BFF, 0xA96BFF, 0xFF7AC8)

COLORS = {
    "v": 0x5A32BE,  # violet
    "V": 0x7145DC,  # violet, light
    "d": 0x3A1F88,  # violet, shadow
    "w": 0xFFFFFF,
    "y": 0xFFF0A0,  # question mark
    "o": 0xFFC23C,  # question mark, below
    "g": 0x4FE07A,  # clover
    "G": 0xB4FFB0,  # clover, light
    "l": 0x23A65C,  # clover, shadow
    "p": 0xFF7AC8,  # confetti
    "c": 0x5CE6F0,
}

# "#" is the frame
PICTURES = {
    "side": """
################
#dddddddddddddd#
#dVVVVVVVVVVVcd#
#dVpVwyyyyVVVVd#
#dVVwyyyyyyVVVd#
#dVVyydddyyoVVd#
#dVVyodVVyyodVd#
#dVVVddVVyyodVd#
#dVcVVVVyyodVVd#
#dVVVVVyyodVVVd#
#dvvvvvyyodvpvd#
#dvvvvvvoddvvvd#
#dvpvvvwyovvvvd#
#dvvvvvyyodvvcd#
#dddddddddddddd#
################
""",
    "top": """
################
#dddddddddddddd#
#dpVVVVVVVVVVcd#
#dVgGgVVVVgGgVd#
#dgGgggVVgGgggd#
#dgggggddgggggd#
#ddggggwwggggdd#
#dVdlgwyywgldVd#
#dVVdgwyywgdVVd#
#dVggggwwggggVd#
#dggggldlgggggd#
#dgGgggdVgGgggd#
#ddgggldVdgggld#
#dcdllddlldlldd#
#dddddddddddddd#
################
""",
    "bottom": """
################
#dddddddddddddd#
#dvvvvvvvvvvvvd#
#dvvvvvvvvvvvvd#
#dvvvvvvvvvvvvd#
#dvvvvvvvvvvvvd#
#dvvvvvvvvvvvvd#
#dvvvvvvvvvvvvd#
#dvvvvvvvvvvvvd#
#dvvvvvvvvvvvvd#
#dvvvvvvvvvvvvd#
#dvvvvvvvvvvvvd#
#dvvvvvvvvvvvvd#
#dvvvvvvvvvvvvd#
#dddddddddddddd#
################
""",
}


# ---------------------------------------------------------------- Drawing


def rgba(value: int, light: float = 1) -> tuple:
    return tuple(min(255, round((value >> shift & 255) * light)) for shift in (16, 8, 0)) + (255,)


def frame(x: int, y: int) -> tuple:
    """The rainbow runs across each face from corner to corner, so the edges of two sides have the same colors."""
    last = SIZE - 1
    color = RAINBOW[(x + y) // 2 % len(RAINBOW)] if y in (0, last) else RAINBOW[((y + (0 if x == 0 else last)) // 2) % len(RAINBOW)]
    return rgba(color, 0.86 if y == last else 1)


def texture(side: str) -> list:
    rows = PICTURES[side].split()
    if len(rows) != SIZE or any(len(row) != SIZE for row in rows):
        raise ValueError(f"{side} needs {SIZE}x{SIZE}")
    return [[frame(x, y) if char == "#" else rgba(COLORS[char]) for x, char in enumerate(row)] for y, row in enumerate(rows)]


def picture(size: int, scale: float, yaw: float = 215, pitch: float = 30) -> list:
    """The block in perspective, with clear pixels around it."""
    whole = (0, 0, SIZE, SIZE)
    faces = {side: (*whole, texture("side")) for side in ("north", "east", "south", "west")}
    faces |= {"up": (*whole, texture("top")), "down": (*whole, texture("bottom"))}
    block = render(cuboid((0, 0, 0), (1, 1, 1), faces), size, size, scale, yaw, pitch, (0.5, 0.5, 0.5))
    return [[tuple(map(int, pixel)) for pixel in row] for row in block]


def icon() -> list:
    """Bedrock shows items flat. Drawn larger first: a single pixel of the frame is smaller than one of the icon."""
    columns = range(0, ICON_SIZE * FINE, FINE)
    fine = picture(ICON_SIZE * FINE, 38 * FINE)
    return [[mean([row[x] for row in fine[top : top + FINE] for x in range(left, left + FINE)]) for left in columns] for top in columns]


def mean(pixels: list) -> tuple:
    """Their color; clear if most of them are."""
    full = [pixel for pixel in pixels if pixel[3]]
    if 2 * len(full) < len(pixels):
        return (0, 0, 0, 0)
    return tuple(round(sum(channel) / len(full)) for channel in list(zip(*full, strict=True))[:3]) + (255,)


# ---------------------------------------------------------------- Java


def lucky_states() -> dict:
    """Those of ``generate_charging.py``, and that of the Lucky Block."""
    ore, pad, *vanilla = pad_states()["multipart"]
    lucky = {
        "when": {side: str(side in SKIN).lower() for side in SIDES},
        "apply": {"model": f"cyberente:block/{LUCKY}"},
    }
    no_lucky = {"OR": [{side: str(side not in SKIN).lower()} for side in SIDES]}
    return {"multipart": [ore, pad, lucky, *({**part, "when": {"AND": [*part["when"]["AND"], no_lucky]}} for part in vanilla)]}


def java() -> None:
    vanilla, own = ROOT / "java/assets/minecraft", ROOT / "java/assets/cyberente"
    write_json(vanilla / f"blockstates/{BLOCK}.json", lucky_states())
    write_json(
        vanilla / f"items/{BLOCK}.json",
        select({PAD: f"block/{PAD}", LUCKY: f"block/{LUCKY}"}, f"minecraft:block/{BLOCK}_inventory"),
    )
    textures = {"up": "#top", "down": "#bottom"}
    faces = {side: {"texture": textures.get(side, "#side"), "cullface": side} for side in SIDES}
    write_json(
        own / f"models/block/{LUCKY}.json",
        {
            "parent": "minecraft:block/block",
            "textures": {"particle": f"cyberente:block/{LUCKY}_side"}
            | {side: f"cyberente:block/{LUCKY}_{side}" for side in PICTURES},
            # As bright in the dark as by day. The light around it comes from the plugin
            "elements": [{"from": [0, 0, 0], "to": [16, 16, 16], "light_emission": GLOW, "faces": faces}],
        },
    )
    for side in PICTURES:
        write_png(own / f"textures/block/{LUCKY}_{side}.png", texture(side))


# ---------------------------------------------------------------- Bedrock and Geyser


def bedrock() -> None:
    folder = ROOT / "bedrock/textures"
    name = f"cyberente:{LUCKY}"
    write_png(folder / f"item/{LUCKY}.png", icon())
    update_json(
        folder / "item_texture.json", "texture_data", {f"cyberente.{LUCKY}": {"textures": f"textures/item/{LUCKY}"}}
    )
    tiles = {}
    for side in PICTURES:
        write_png(folder / f"blocks/{LUCKY}_{side}.png", texture(side))
        tiles[f"cyberente.{LUCKY}_{side}"] = {"textures": f"textures/blocks/{LUCKY}_{side}"}
    update_json(folder / "terrain_texture.json", "texture_data", tiles)

    definition = {
        "bedrock_identifier": name,
        "model": f"minecraft:{BLOCK}",
        "type": "definition",
        "predicate": {"type": "match", "property": "custom_model_data", "value": name},
        "bedrock_options": {"allow_offhand": True},
    }
    update_json(ROOT / "geysermc/geyser_mappings.json", "items", {f"minecraft:{BLOCK}": [definition]})

    def face(side: str) -> dict:
        look = {"texture": f"cyberente.{LUCKY}_{side}", "render_method": "opaque"}
        return look | {"face_dimming": True, "ambient_occlusion": True}

    # Geyser compares the state as text, in the order of the alphabet
    state = ",".join(f"{side}={str(side in SKIN).lower()}" for side in sorted(SIDES))
    path = ROOT / "geysermc/geyser_block_mappings.json"
    block = json.loads(path.read_text(encoding="utf-8"))["blocks"][f"minecraft:{BLOCK}"]
    block["state_overrides"][state] = {
        "unit_cube": True,
        "light_emission": GLOW,
        "material_instances": {"*": face("side"), "up": face("top"), "down": face("bottom")},
    }
    update_json(path, "blocks", {f"minecraft:{BLOCK}": block})


# ---------------------------------------------------------------- Preview


def preview(path: Path) -> None:
    """The block from two sides, its side and top flat, and the icon of Bedrock."""
    cell, background = 320, (0x24, 0x2B, 0x3A, 255)
    flat = 18
    enlarged = [(texture("side"), flat), (texture("top"), flat), (icon(), 4)]
    cells = [picture(cell, 195), picture(cell, 195, 240, 20)]
    for image, scale in enlarged:
        margin = (cell - len(image) * scale) // 2
        canvas = [[(0, 0, 0, 0)] * cell for _ in range(cell)]
        for y in range(len(image) * scale):
            for x in range(len(image) * scale):
                canvas[margin + y][margin + x] = image[y // scale][x // scale]
        cells.append(canvas)
    write_png(path, [[pixel if pixel[3] else background for image in cells for pixel in image[y]] for y in range(cell)])


if __name__ == "__main__":
    if sys.argv[1:2] == ["--preview"]:
        preview(Path(sys.argv[2]))
    else:
        java()
        bedrock()
        print("Lucky Block generated.")
