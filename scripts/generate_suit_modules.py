#!/usr/bin/env python3
"""
Generates the modules of the space suits as items, and the suit bench in the stations.

In the plugin a module is an ``minecraft:echo_shard`` and the bench a ``minecraft:brown_mushroom_block``, both with
``cyberente:suit_module_<module>`` or ``cyberente:suit_bench`` in ``custom_model_data``: without the pack they look like in
vanilla, and other echo shards and mushrooms stay as they are. The bench in the world is a mushroom block without skin on
any side, like the ores (``generate_ores.py``). Those of the other main stations have skin on exactly one side, that of Quakenburg on
two (``LOOKS``, drawn in ``suit_bench_design.py``); the plugin places them only when it knows that this pack is there, see ``BenchPack`` in CyberEnte-Space.

Writes or updates:

- java/assets/minecraft/items/echo_shard.json, brown_mushroom_block.json    vanilla, or ours from custom_model_data
- java/assets/minecraft/blockstates/brown_mushroom_block.json               vanilla, the states of the benches and that of
                                                                          the glow resin (generate_ores.py)
- java/assets/cyberente/models, textures                                    icons, block
- bedrock/textures                                                          the same textures and their entries
- geysermc/geyser_mappings.json, geyser_block_mappings.json                 entries

Run from the repo root: ``python3 -I scripts/generate_suit_modules.py && pnpm format``. ``--preview <file>`` only draws the
icons and the bench, ``--preview-benches <file>`` the benches of all stations. No dependencies besides the standard library.
"""

import json
import sys
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from car_render import cuboid, render  # noqa: E402
from generate_ores import (  # noqa: E402
    RESIN,
    SIDES,
    draw,
    geyser_shape,
    geyser_state,
    mushroom_states,
    update_json,
    write_json,
    write_png,
)
from suit_bench_design import textures as station_bench  # noqa: E402

CLEAR = (0, 0, 0, 0)
COLORS = {
    "k": (0x1B, 0x20, 0x2B),  # edge
    "g": (0x59, 0x63, 0x74),  # case
    "h": (0x8E, 0x99, 0xAB),  # case, light
    "d": (0x39, 0x41, 0x50),  # case, shadow
    "n": (0x10, 0x16, 0x22),  # screen
    "t": (0xE8, 0xB8, 0x3C),  # contacts
    "T": (0xA8, 0x7A, 0x1E),
    "w": (0xF4, 0xF8, 0xFF),
    "c": (0x3F, 0xE6, 0xF5),
    "b": (0x3A, 0x7B, 0xF0),
    "u": (0x25, 0x4C, 0xA8),
    "y": (0xFF, 0xD8, 0x4A),
    "o": (0xF2, 0x7A, 0x1E),
    "r": (0xE8, 0x3A, 0x34),
    "l": (0x5F, 0xE0, 0x6A),
    "p": (0x8A, 0x98, 0x58),
    "P": (0x55, 0x61, 0x34),
    "s": (0xA9, 0xB3, 0xC2),
}

# The case of a module with an empty screen of 10x8
CASE = """
................
.kkkkkkkkkkkkkk.
.khhhhhhhhhhhgk.
.khnnnnnnnnnngk.
.khnnnnnnnnnngk.
.khnnnnnnnnnngk.
.khnnnnnnnnnngk.
.khnnnnnnnnnngk.
.khnnnnnnnnnngk.
.khnnnnnnnnnngk.
.khnnnnnnnnnngk.
.kgggggggggggdk.
.kkkkkkkkkkkkkk.
..ktktktktktkt..
..kTkTkTkTkTkT..
................
"""
SCREEN = (3, 3)

SYMBOLS = {
    # an eye
    "night_vision": [
        "..........",
        "...llll...",
        ".ll.ww.ll.",
        "l..wllw..l",
        "l..wllw..l",
        ".ll.ww.ll.",
        "...llll...",
        "..........",
    ],
    # rings around an ore
    "scanner": [
        "...cccc...",
        ".cc....cc.",
        "c...cc...c",
        "c..cwoc..c",
        "c..coyc..c",
        "c...cc...c",
        ".cc....cc.",
        "...cccc...",
    ],
    # bubbles
    "air": [
        ".......cc.",
        "..ccc.c..c",
        ".cw..cc..c",
        ".c...c.cc.",
        ".c...c....",
        "..ccc..cc.",
        "......cw.c",
        ".......cc.",
    ],
    "backpack": [
        "...PPPP...",
        "..PppppP..",
        ".PppppppP.",
        ".PPPPPPPP.",
        ".PppyyppP.",
        ".PpPPPPpP.",
        ".PppppppP.",
        ".PPPPPPPP.",
    ],
    # two tanks with flames
    "jetpack": [
        "..ss...ss.",
        ".swws.swws",
        ".swws.swws",
        ".swws.swws",
        ".ssss.ssss",
        "..yy...yy.",
        "..oo...oo.",
        "..r.....r.",
    ],
    "shield": [
        ".bbbbbbbb.",
        ".bccccuub.",
        ".bccccuub.",
        ".bccccuub.",
        ".bccccuub.",
        "..bccuub..",
        "...bcub...",
        "....bb....",
    ],
    # arrows forward
    "speed": [
        ".y...y....",
        ".yy..yy...",
        "..yy..yy..",
        "...yy..yy.",
        "...yy..yy.",
        "..yy..yy..",
        ".yy..yy...",
        ".y...y....",
    ],
    # a pickaxe
    "mining": [
        "..cccc....",
        ".....cc...",
        "......cc..",
        ".....ocwc.",
        "....oo..c.",
        "...oo...c.",
        "..oo....c.",
        ".oo.......",
    ],
    # a swimmer over waves
    "swimming": [
        ".......ww.",
        "..www..ww.",
        "....www...",
        ".wwwwww...",
        "..........",
        ".bb..bb..b",
        "b..bb..bb.",
        ".cc..cc..c",
    ],
    # a boot with flames
    "jump_jets": [
        "..www.....",
        "..wsw.....",
        "..wsw.....",
        "..wsswww..",
        "..wssssw..",
        "..wwwwww..",
        "...y..y...",
        "...o..o...",
    ],
    # a feather over the ground
    "soft_landing": [
        "......ww..",
        ".....wsww.",
        "....wsww..",
        "...wsww...",
        "...sww....",
        "..s.......",
        "..........",
        ".llllllll.",
    ],
    # its ends are bare
    "magnet": [
        ".www..www.",
        ".www..www.",
        ".rrr..rrr.",
        ".rrr..rrr.",
        ".rrr..rrr.",
        ".rrrrrrrr.",
        "..rrrrrr..",
        "..........",
    ],
}

BENCH = "suit_bench"
BENCH_BLOCK = "brown_mushroom_block"
MODULE_ITEM = "echo_shard"

# The sides of the block with skin in each main station but that of the moon and in Quakenburg, as in ``BenchLook`` of the plugin.
# With skin only on top it is the glow resin.
TOWN = ("north", "south")
LOOKS = {"earth": ("north",), "mars": ("east",), "nether": ("south",), "end": ("west",), "verdania": ("down",), "town": TOWN}

BENCH_SIDES = {
    # a drawer over a cabinet with a suit behind glass
    "side": """
khhhhhhhhhhhhhhk
kgggggggggggggdk
kdddddddddddddgk
kooooooooooooook
kgkkkkkkkkkkkkgk
kgknnnnnnnnnnkgk
kgknnnwwwwnnnkgk
kgknnwyyyywnnkgk
kgknnwyyyywnnkgk
kgknnnwwwwnnnkgk
kgknwwwbcwwwnkgk
kgknwnwwwwnwnkgk
kgknnnwwwwnnnkgk
kgkkkkkkkkkkkkgk
kddddddddddddddk
kkkkkkkkkkkkkkkk
""",
    # a mat with a module, tools and a lamp
    "top": """
kkkkkkkkkkkkkkkk
khhhhhhhhhhhhhhk
khuuuuuuuuuuuugk
khukkkkkkuuuwugk
khukhggdkuuswugk
khukgccdkuusuugk
khukgccdkuuouugk
khukdddtkuuouugk
khukkkkkkuuuuugk
khuuuuuuuuuuuugk
khuuyyuuuusssugk
khuyyyyuuusuuugk
khuuyyuuuusssugk
khuuuuuuuuuuuugk
kggggggggggggggk
kkkkkkkkkkkkkkkk
""",
    "bottom": "\n".join(["k" * 16, *["k" + "d" * 14 + "k"] * 14, "k" * 16]),
}


def icon(module: str) -> list:
    rows = [list(row) for row in CASE.split()]
    assert len(SYMBOLS[module]) == 8 and all(len(row) == 10 for row in SYMBOLS[module]), module
    for y, row in enumerate(SYMBOLS[module]):
        for x, letter in enumerate(row):
            if letter != ".":
                rows[SCREEN[1] + y][SCREEN[0] + x] = letter
    return draw("\n".join("".join(row) for row in rows), COLORS, [[CLEAR] * 16] * 16)


def bench(side: str) -> list:
    return draw(BENCH_SIDES[side], COLORS, [[CLEAR] * 16] * 16)


def benches() -> dict:
    """The textures of each bench, by its name."""
    normal = {side: bench(side) for side in BENCH_SIDES}
    return {BENCH: normal} | {f"{BENCH}_{look}": station_bench(look) for look in LOOKS}


def bench_states() -> dict:
    """The normal bench and the glow resin, the benches of the stations, and vanilla for all others."""
    normal, resin, *vanilla = mushroom_states(BENCH_BLOCK, BENCH, RESIN.name)["multipart"]
    stations = [
        {
            "when": {side: str(side in skin).lower() for side in SIDES},
            "apply": {"model": f"cyberente:block/{BENCH}_{look}"},
        }
        for look, skin in LOOKS.items()
    ]
    # What is left has skin on two sides or more, but not only on those of the bench of the town. In turn for each side: its skin,
    # and its pores if it has none
    mushroom = []
    for index, part in enumerate(vanilla):
        side = SIDES[index // 2]
        others = [other for other in SIDES if other != side]
        cases = (
            [{side: "true", other: "true"} for other in others if {side, other} != set(TOWN)]
            if index % 2 == 0
            else [{side: "false", one: "true", two: "true"} for one, two in combinations(others, 2) if {one, two} != set(TOWN)]
        )
        mushroom.append({**part, "when": {"OR": cases}})
    return {"multipart": [normal, resin, *stations, *mushroom]}


def select(cases: dict, fallback: str) -> dict:
    """An item of vanilla that looks different with one of these texts in custom_model_data."""
    return {
        "model": {
            "type": "minecraft:select",
            "property": "minecraft:custom_model_data",
            "cases": [
                {"when": f"cyberente:{name}", "model": {"type": "minecraft:model", "model": f"cyberente:{model}"}}
                for name, model in cases.items()
            ],
            "fallback": {"type": "minecraft:model", "model": fallback},
        }
    }


def java() -> None:
    vanilla, own = ROOT / "java/assets/minecraft", ROOT / "java/assets/cyberente"
    names = [f"suit_module_{module}" for module in SYMBOLS]
    write_json(
        vanilla / f"items/{MODULE_ITEM}.json",
        select({name: f"item/{name}" for name in names}, f"minecraft:item/{MODULE_ITEM}"),
    )
    for module, name in zip(SYMBOLS, names, strict=True):
        write_json(
            own / f"models/item/{name}.json",
            {"parent": "minecraft:item/generated", "textures": {"layer0": f"cyberente:item/{name}"}},
        )
        write_png(own / f"textures/item/{name}.png", icon(module))
    write_json(
        vanilla / f"items/{BENCH_BLOCK}.json",
        select({BENCH: f"block/{BENCH}"}, f"minecraft:block/{BENCH_BLOCK}_inventory"),
    )
    write_json(vanilla / f"blockstates/{BENCH_BLOCK}.json", bench_states())
    for name, sides in benches().items():
        write_json(
            own / f"models/block/{name}.json",
            {
                "parent": "minecraft:block/cube_bottom_top",
                "textures": {side: f"cyberente:block/{name}_{side}" for side in sides},
            },
        )
        for side, pixels in sides.items():
            write_png(own / f"textures/block/{name}_{side}.png", pixels)


def bedrock() -> None:
    folder = ROOT / "bedrock/textures"
    icons, tiles, definitions = {}, {}, []
    for module in SYMBOLS:
        name = f"suit_module_{module}"
        write_png(folder / f"item/{name}.png", icon(module))
        icons[f"cyberente.{name}"] = {"textures": f"textures/item/{name}"}
        definitions.append(
            {
                "bedrock_identifier": f"cyberente:{name}",
                "model": f"minecraft:{MODULE_ITEM}",
                "type": "definition",
                "predicate": {"type": "match", "property": "custom_model_data", "value": f"cyberente:{name}"},
                "bedrock_options": {"allow_offhand": True},
            }
        )
    for name, sides in benches().items():
        for side, pixels in sides.items():
            write_png(folder / f"blocks/{name}_{side}.png", pixels)
            tiles[f"cyberente.{name}_{side}"] = {"textures": f"textures/blocks/{name}_{side}"}
    update_json(folder / "item_texture.json", "texture_data", icons)
    update_json(folder / "terrain_texture.json", "texture_data", tiles)
    update_json(ROOT / "geysermc/geyser_mappings.json", "items", {f"minecraft:{MODULE_ITEM}": definitions})

    def face(name: str, side: str) -> dict:
        texture = {"texture": f"cyberente.{name}_{side}", "render_method": "opaque"}
        return texture | {"face_dimming": True, "ambient_occlusion": True}

    def shape(name: str) -> dict:
        faces = {"*": face(name, "side"), "up": face(name, "top"), "down": face(name, "bottom")}
        return {"unit_cube": True, "material_instances": faces}

    def state(skin: tuple) -> str:
        """Geyser compares the state as text, in the order of the alphabet."""
        return ",".join(f"{side}={str(side in skin).lower()}" for side in sorted(SIDES))

    states = {state(()): shape(BENCH), geyser_state(RESIN): geyser_shape(RESIN)}
    states |= {state(skin): shape(f"{BENCH}_{look}") for look, skin in LOOKS.items()}
    block = {"name": BENCH, "only_override_states": True, "state_overrides": states}
    update_json(ROOT / "geysermc/geyser_block_mappings.json", "blocks", {f"minecraft:{BENCH_BLOCK}": block})


def bench_picture(sides: dict, width: int, height: int, scale: float) -> list:
    whole = (0, 0, 16, 16)
    faces = {side: (*whole, sides["side"]) for side in ("north", "east", "south", "west")}
    faces |= {"up": (*whole, sides["top"]), "down": (*whole, sides["bottom"])}
    return render(cuboid((0, 0, 0), (1, 1, 1), faces), width, height, scale, 145, 30, (0.5, 0.5, 0.5))


def preview_benches(path: Path) -> None:
    """Moon, earth, Mars, Nether, End, Verdania and Quakenburg in a row."""
    cell = 300
    picture = []
    blocks = [bench_picture(sides, cell, cell, 170) for sides in benches().values()]
    for y in range(cell):
        row = [pixel for block in blocks for pixel in block[y]]
        picture.append([tuple(map(int, pixel)) if pixel[3] else (0x8B, 0x8B, 0x8B, 255) for pixel in row])
    write_png(path, picture)


def preview(path: Path) -> None:
    size, background = 8, (0x8B, 0x8B, 0x8B, 255)
    columns = 4
    rows = -(-len(SYMBOLS) // columns)
    cell = 18 * size
    picture = [[background] * (columns * cell + 3 * cell) for _ in range(rows * cell)]
    for index, module in enumerate(SYMBOLS):
        left, top = index % columns * cell + size, index // columns * cell + size
        for y, row in enumerate(icon(module)):
            for x, pixel in enumerate(row):
                if pixel[3]:
                    for offset in range(size * size):
                        picture[top + y * size + offset // size][left + x * size + offset % size] = pixel
    block = bench_picture(benches()[BENCH], 3 * cell, rows * cell, 230)
    for y, row in enumerate(block):
        for x, pixel in enumerate(row):
            if pixel[3]:
                picture[y][columns * cell + x] = tuple(map(int, pixel))
    write_png(path, picture)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--preview"]:
        preview(Path(sys.argv[2]))
    elif sys.argv[1:2] == ["--preview-benches"]:
        preview_benches(Path(sys.argv[2]))
    else:
        java()
        bedrock()
        print("Suit modules and bench generated.")
