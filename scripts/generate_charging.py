#!/usr/bin/env python3
"""
Generates what charges the devices of the plugin: the charging pad in the floor and the energy cell.

In the plugin the cell is an ``minecraft:echo_shard`` and the pad a ``minecraft:red_mushroom_block``, both with
``cyberente:energy_cell`` or ``cyberente:charging_pad`` in ``custom_model_data``: without the pack they look like in vanilla.
The pad in the world is a red mushroom block with skin only on top and bottom. The one without any skin is the ore of Mars
(``generate_ores.py``), all others look like in vanilla.

Adds to files that other scripts write, so it comes after ``generate:ores`` and ``generate:suit-modules``:

- java/assets/minecraft/items/echo_shard.json                  the case of the cell
- java/assets/minecraft/blockstates/red_mushroom_block.json    the state of the pad
- bedrock/textures, geysermc                                   entries

Its own files are ``java/assets/minecraft/items/red_mushroom_block.json`` and the models and textures of both.

Run from the repo root: ``pnpm run generate:charging && pnpm format``. ``--preview <file>`` only draws pad and cell.
No dependencies besides the standard library.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from car_render import cuboid, render  # noqa: E402
from generate_ores import ITEMS, SIDES, draw, mushroom_states, update_json, write_json, write_png  # noqa: E402
from generate_suit_modules import CLEAR, MODULE_ITEM, select  # noqa: E402

PAD = "charging_pad"
CELL = "energy_cell"
PAD_BLOCK = "red_mushroom_block"
MARS_ORE = next(item.ore for item in ITEMS if item.ore and item.ore.block == PAD_BLOCK)

# The sides of the block that have skin in the state of the pad
SKIN = ("up", "down")

GLOW = 15

COLORS = {
    "k": (0x14, 0x1A, 0x26),  # edge
    "d": (0x2B, 0x33, 0x44),  # metal, shadow
    "g": (0x45, 0x50, 0x66),  # metal
    "h": (0x74, 0x82, 0x9C),  # metal, light
    "s": (0xB8, 0xC4, 0xD6),  # silver
    "u": (0x0F, 0x4E, 0x6E),  # glow, faint
    "c": (0x1F, 0xB8, 0xE0),  # glow
    "C": (0x7C, 0xF0, 0xFF),  # glow, bright
    "w": (0xF2, 0xFF, 0xFF),
    "y": (0xFF, 0xD8, 0x4A),  # warning stripes, contacts
}

PAD_SIDES = {
    # a ring of light around a flash
    "top": """
kkkkkkkkkkkkkkkk
kyyhhhhhhhhhhyyk
kyhggggggggggdyk
khgguccccccuggdk
khguCuuuuuuCugdk
khgcuuuuwwuucgdk
khgcuuuwwuuucgdk
khgcuuwwCCuucgdk
khgcuuCCwwuucgdk
khgcuuuwwuuucgdk
khgcuuwwuuuucgdk
khguCuuuuuuCugdk
khgguccccccuggdk
kyhggggggggggdyk
kyyddddddddddyyk
kkkkkkkkkkkkkkkk
""",
    # a plate with a band of light on its base
    "side": """
kkkkkkkkkkkkkkkk
khhhhhhhhhhhhhhk
kggggggggggggggk
kcCCCCCCCCCCCCck
kuuuuuuuuuuuuuuk
kddddddddddddddk
kgghggggggggghgk
kgggggggggggggdk
kggkkkkggkkkkgdk
kggkdddkkdddkgdk
kggkkkkggkkkkgdk
kgggggggggggggdk
kgghggggggggghdk
kddddddddddddddk
kddddddddddddddk
kkkkkkkkkkkkkkkk
""",
    "bottom": "\n".join(["k" * 16, *["k" + "d" * 14 + "k"] * 14, "k" * 16]),
}

CELL_ICON = """
................
......yyyy......
.....kssssk.....
....kkkkkkkk....
...khsssshhgk...
...kkkkkkkkkk...
...kuccccccuk...
...kccccwwcck...
...kcccwwccck...
...kccwwwwcck...
...kccccwwcck...
...kcccwwccck...
...kuccccccuk...
...kkkkkkkkkk...
...khsssshhgk...
....kkkkkkkk....
"""


def texture(pixels: str) -> list:
    return draw(pixels, COLORS, [[CLEAR] * 16] * 16)


def pad_states() -> dict:
    """Those of the ore of Mars and of vanilla, and the pad where only top and bottom have skin."""
    ore, *vanilla = mushroom_states(PAD_BLOCK, MARS_ORE.name)["multipart"]
    pad = {
        "when": {side: str(side in SKIN).lower() for side in SIDES},
        "apply": {"model": f"cyberente:block/{PAD}"},
    }
    no_pad = {"OR": [{side: str(side not in SKIN).lower()} for side in SIDES]}
    return {"multipart": [ore, pad, *({**part, "when": {"AND": [part["when"], no_pad]}} for part in vanilla)]}


def java() -> None:
    vanilla, own = ROOT / "java/assets/minecraft", ROOT / "java/assets/cyberente"
    shards = vanilla / f"items/{MODULE_ITEM}.json"
    item = json.loads(shards.read_text(encoding="utf-8"))
    cell = select({CELL: f"item/{CELL}"}, "")["model"]["cases"]
    others = [case for case in item["model"]["cases"] if case["when"] != f"cyberente:{CELL}"]
    item["model"]["cases"] = others + cell
    write_json(shards, item)
    write_json(
        own / f"models/item/{CELL}.json",
        {"parent": "minecraft:item/generated", "textures": {"layer0": f"cyberente:item/{CELL}"}},
    )
    write_png(own / f"textures/item/{CELL}.png", texture(CELL_ICON))

    write_json(
        vanilla / f"items/{PAD_BLOCK}.json", select({PAD: f"block/{PAD}"}, f"minecraft:block/{PAD_BLOCK}_inventory")
    )
    write_json(vanilla / f"blockstates/{PAD_BLOCK}.json", pad_states())
    whole = {"from": [0, 0, 0], "to": [16, 16, 16]}
    body = {side: {"texture": "#bottom" if side == "down" else "#side", "cullface": side} for side in SIDES if side != "up"}
    top = {"up": {"texture": "#top", "cullface": "up"}}
    write_json(
        own / f"models/block/{PAD}.json",
        {
            "parent": "minecraft:block/block",
            "textures": {"particle": f"cyberente:block/{PAD}_side"}
            | {side: f"cyberente:block/{PAD}_{side}" for side in PAD_SIDES},
            # The top is as bright in the dark as by day; the block itself gives no light
            "elements": [whole | {"faces": body}, whole | {"light_emission": GLOW, "faces": top}],
        },
    )
    for side, pixels in PAD_SIDES.items():
        write_png(own / f"textures/block/{PAD}_{side}.png", texture(pixels))


def bedrock() -> None:
    folder = ROOT / "bedrock/textures"
    write_png(folder / f"item/{CELL}.png", texture(CELL_ICON))
    update_json(
        folder / "item_texture.json", "texture_data", {f"cyberente.{CELL}": {"textures": f"textures/item/{CELL}"}}
    )
    tiles = {}
    for side, pixels in PAD_SIDES.items():
        write_png(folder / f"blocks/{PAD}_{side}.png", texture(pixels))
        tiles[f"cyberente.{PAD}_{side}"] = {"textures": f"textures/blocks/{PAD}_{side}"}
    update_json(folder / "terrain_texture.json", "texture_data", tiles)

    path = ROOT / "geysermc/geyser_mappings.json"
    items = json.loads(path.read_text(encoding="utf-8"))["items"][f"minecraft:{MODULE_ITEM}"]
    name = f"cyberente:{CELL}"
    definition = {
        "bedrock_identifier": name,
        "model": f"minecraft:{MODULE_ITEM}",
        "type": "definition",
        "predicate": {"type": "match", "property": "custom_model_data", "value": name},
        "bedrock_options": {"allow_offhand": True},
    }
    others = [item for item in items if item["bedrock_identifier"] != name]
    update_json(path, "items", {f"minecraft:{MODULE_ITEM}": [*others, definition]})

    def face(side: str) -> dict:
        look = {"texture": f"cyberente.{PAD}_{side}", "render_method": "opaque"}
        return look | {"face_dimming": True, "ambient_occlusion": True}

    # Geyser compares the state as text, in the order of the alphabet
    state = ",".join(f"{side}={str(side in SKIN).lower()}" for side in sorted(SIDES))
    path = ROOT / "geysermc/geyser_block_mappings.json"
    block = json.loads(path.read_text(encoding="utf-8"))["blocks"][f"minecraft:{PAD_BLOCK}"]
    block["state_overrides"][state] = {
        "unit_cube": True,
        "light_emission": GLOW,
        "material_instances": {"*": face("side"), "up": face("top"), "down": face("bottom")},
    }
    update_json(path, "blocks", {f"minecraft:{PAD_BLOCK}": block})


def preview(path: Path) -> None:
    size, background = 20, (0x8B, 0x8B, 0x8B, 255)
    cell = 18 * size
    picture = [[background] * (2 * cell) for _ in range(cell)]
    whole = (0, 0, 16, 16)
    faces = {side: (*whole, texture(PAD_SIDES["side"])) for side in ("north", "east", "south", "west")}
    faces |= {"up": (*whole, texture(PAD_SIDES["top"])), "down": (*whole, texture(PAD_SIDES["bottom"]))}
    block = render(cuboid((0, 0, 0), (1, 1, 1), faces), cell, cell, 230, 145, 35, (0.5, 0.5, 0.5))
    for y, row in enumerate(block):
        for x, pixel in enumerate(row):
            if pixel[3]:
                picture[y][x] = tuple(map(int, pixel))
    for y, row in enumerate(texture(CELL_ICON)):
        for x, pixel in enumerate(row):
            if pixel[3]:
                for offset in range(size * size):
                    picture[size + y * size + offset // size][cell + size + x * size + offset % size] = pixel
    write_png(path, picture)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--preview"]:
        preview(Path(sys.argv[2]))
    else:
        java()
        bedrock()
        print("Charging pad and energy cell generated.")
