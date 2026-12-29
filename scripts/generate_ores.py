#!/usr/bin/env python3
"""
Erzeugt die Erze der Planeten mit ihren Items und den Datenspeicher der Sonden (Basis-Item ``minecraft:paper``):

- ``cyberente:moon_crystal``  Mondkristall, Erzblock: Pilzstiel
- ``cyberente:mars_ore``      Marserz, Erzblock: roter Pilzblock
- ``cyberente:glow_resin``    Leuchtharz von Verdania, Block: brauner Pilzblock
- ``cyberente:probe_data``    Datenspeicher, ohne Block

Ein Erzblock ist im Plugin (``space/ores/PlanetOre``) ein Pilzblock, der auf keiner Seite Rinde hat. Dieser
Zustand entsteht sonst nur, wenn ein Pilzblock rundum von gleichen Pilzblöcken umgeben war. Alle anderen
Zustände sehen aus wie in Vanilla. Der braune Pilzblock ohne Rinde ist die Upgrade-Bank, das Leuchtharz hat deshalb oben Rinde; seinen
Zustand und seinen Geyser-Eintrag schreibt ``generate_suit_modules.py`` mit denen der Bank.

Erzeugt bzw. aktualisiert (NAME = Name des Items, BLOCK = Pilzblock):

- java/assets/minecraft/blockstates/BLOCK.json              Vanilla und der Zustand des Erzes
- java/assets/cyberente/models/block/NAME_ore.json          Block-Modell (Marserz: mars_ore_block)
- java/assets/cyberente/textures/block/…                    Block-Textur
- java/assets/cyberente/items/NAME.json                     Item-Definition
- java/assets/cyberente/models/item/NAME.json               Item-Modell
- java/assets/cyberente/textures/item/NAME.png              Item-Textur
- bedrock/textures/terrain_texture.json                     Block-Textur-Einträge
- bedrock/textures/blocks/…, bedrock/textures/item/…        Texturen wie Java
- bedrock/textures/item_texture.json                        Icon-Einträge
- geysermc/geyser_mappings.json                             Einträge unter minecraft:paper
- geysermc/geyser_block_mappings.json                       Erzblöcke; Geyser liest Blöcke nur im Format 1,
                                                            Items stehen im Format 2

Aufruf aus dem Repo-Hauptordner: ``pnpm run generate:ores && pnpm format``.
Keine Abhängigkeiten außer der Standardbibliothek.
"""

import json
import random
import struct
import zlib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SIDES = ("north", "east", "south", "west", "up", "down")

# Drehung der Vanilla-Modelle, die eine Seite nach Norden zeigen
ROTATIONS = {
    "north": {},
    "east": {"y": 90},
    "south": {"y": 180},
    "west": {"y": 270},
    "up": {"x": 270},
    "down": {"x": 90},
}

MOON_ROCK = [(0x3A, 0x3A, 0x40), (0x46, 0x46, 0x4C), (0x50, 0x50, 0x57), (0x5C, 0x5C, 0x64)]
MARS_ROCK = [(0x9C, 0x4A, 0x1C), (0xAA, 0x54, 0x20), (0xB6, 0x5E, 0x27), (0xC2, 0x6A, 0x30)]

VERDANIA_ROCK = [(0x4A, 0x3A, 0x2A), (0x58, 0x46, 0x33), (0x4B, 0x55, 0x35), (0x5C, 0x6A, 0x3E)]

CRYSTAL_COLORS = {
    "o": (0x1F, 0x4E, 0x68),  # Rand
    "d": (0x3F, 0x9F, 0xC4),
    "m": (0x7F, 0xDC, 0xF0),
    "w": (0xE8, 0xFC, 0xFF),  # Glanz
}

MARS_COLORS = {
    "o": (0x4A, 0x14, 0x10),  # Rand
    "d": (0x9E, 0x24, 0x1C),
    "m": (0xE8, 0x4A, 0x2A),
    "w": (0xFF, 0xC8, 0x7A),  # Glut
    "r": (0x7A, 0x38, 0x18),  # Gestein am Brocken
    "s": (0xA8, 0x54, 0x24),
}

RESIN_COLORS = {
    "o": (0x0E, 0x4A, 0x3A),  # Rand
    "d": (0x1F, 0x9A, 0x72),
    "m": (0x5D, 0xFF, 0xB0),
    "w": (0xEA, 0xFF, 0xE8),  # Glanz
    "y": (0xD8, 0xFF, 0x6A),  # eingeschlossenes Licht
}

DATA_COLORS = {
    "o": (0x1C, 0x1E, 0x28),  # Rand
    "g": (0x5A, 0x60, 0x70),  # Gehäuse
    "h": (0x8C, 0x94, 0xA6),
    "p": (0xB3, 0x88, 0xFF),  # Anzeige
    "w": (0xEC, 0xE0, 0xFF),
    "y": (0xE8, 0xB8, 0x3C),  # Kontakte
}

CRYSTAL_ORE_PIXELS = """
................
...o............
..owo.......o...
..omdo.....owo..
.ommdo....owmdo.
.omddo....ommdo.
..odo.....omddo.
...o.......odo..
......o.....o...
.....owo........
....owmdo....o..
....ommdo...owo.
....omddo..ommdo
.....oddo..omddo
......oo....odo.
................
"""

CRYSTAL_ITEM_PIXELS = """
................
........oo......
.......owwo.....
......owwmdo....
......owmmdo....
..oo..owmmdo....
.owwo.ommmdo....
.owmdoommddo.oo.
.ommdoommddoowwo
.ommdoommddoowdo
..omdoomdddoomdo
..omddomdddomddo
...oddomddooddo.
....oooddddodo..
......ooooooo...
................
"""


MARS_ORE_PIXELS = """
................
..oo............
.owmo.....oo....
.omddo...owmo...
..oddmo.ommddo..
...oomwoomddo...
.....omdoddo....
......odooo.....
..oo...oo...oo..
.owmo......owmo.
.omddo....omwdo.
..oddmo...oddmo.
...oomdo...odo..
.....odo....o...
......o.........
................
"""

MARS_ITEM_PIXELS = """
................
................
......oooo......
....oossmmoo....
...ossrmwmdso...
..osrrmwwmdrso..
..orrdmwmddrro..
.osrdmmmddrrsro.
.orrdmdddrrmmro.
.orrrdddrrmwmdo.
.osrrrrrrdmmddo.
..orsrrrrrdddo..
..oorrsrrrrdoo..
....oorrrroo....
......oooo......
................
"""

RESIN_ORE_PIXELS = """
................
...ooo..........
..odmmo....oo...
..omwmmo..odmo..
..ommymo..omwmo.
..odmmmo..odmmo.
...odmo....omo..
....omo....omo..
....odo.....o...
.....o...oo.....
.......oodmoo...
..oo..odmmmmdo..
.odmo.ommwmymo..
.ommo.odmmmmdo..
..oo...oodmoo...
.........oo.....
"""

RESIN_ITEM_PIXELS = """
................
.......oo.......
......odmo......
......ommo......
.....odmmdo.....
.....ommmmo.....
....odmwmmdo....
...odmwwmmmdo...
...ommwmmmmmo...
..odmmmmymmmdo..
..ommmmyyymmmo..
..ommmmmymmmmo..
..odmmmmmmmmdo..
...oddmmmmddo...
....ooddddoo....
......oooo......
"""

DATA_ITEM_PIXELS = """
................
................
...oooooooooo...
..ohhhhhhhhhgo..
..ohooooooohgo..
..ohoppppwohgo..
..ohopppwpohgo..
..ohoppwppohgo..
..ohooooooohgo..
..ohhhhhhhhhgo..
..ohhohhpphggo..
..oggggggggggo..
..ogygygygyggo..
..ooyoyoyoyooo..
....y.y.y.y.....
................
"""


@dataclass(frozen=True)
class Ore:
    """Ein Erzblock: der Pilzblock ohne Rinde, oder nur oben mit Rinde (``top``)."""

    block: str
    name: str
    pixels: str
    rock: list
    seed: int
    top: bool = False


@dataclass(frozen=True)
class Item:
    name: str
    pixels: str
    colors: dict
    ore: Ore | None = None


ITEMS = (
    Item(
        "moon_crystal",
        CRYSTAL_ITEM_PIXELS,
        CRYSTAL_COLORS,
        Ore("mushroom_stem", "moon_crystal_ore", CRYSTAL_ORE_PIXELS, MOON_ROCK, 11),
    ),
    Item(
        "mars_ore",
        MARS_ITEM_PIXELS,
        MARS_COLORS,
        Ore("red_mushroom_block", "mars_ore_block", MARS_ORE_PIXELS, MARS_ROCK, 4),
    ),
    Item(
        "glow_resin",
        RESIN_ITEM_PIXELS,
        RESIN_COLORS,
        Ore("brown_mushroom_block", "glow_resin_block", RESIN_ORE_PIXELS, VERDANIA_ROCK, 7, True),
    ),
    Item("probe_data", DATA_ITEM_PIXELS, DATA_COLORS),
)
ORES = tuple(item.ore for item in ITEMS if item.ore)
RESIN = next(ore for ore in ORES if ore.top)

GLOW = 12


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")


def update_json(path: Path, key: str, entries: dict) -> None:
    """Ergänzt oder ersetzt Einträge in einer Datei, die mehrere Skripte füllen."""
    data = json.loads(path.read_text(encoding="utf-8"))
    data[key] |= entries
    write_json(path, data)


def write_png(path: Path, pixels) -> None:
    """pixels: Liste von Zeilen, jede Zeile Liste von (r, g, b, a)."""
    raw = b"".join(b"\x00" + bytes(c for px in row for c in px) for row in pixels)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", len(pixels[0]), len(pixels), 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


# ---------------------------------------------------------------- Texturen


def rock(ore: Ore):
    """Gestein mit waagerechten Schlieren, wie Tiefenschiefer oder Sandstein."""
    rng = random.Random(ore.seed)
    rows = []
    for _ in range(16):
        row = []
        shade = rng.randrange(len(ore.rock))
        for _ in range(16):
            if rng.random() < 0.4:
                shade = min(len(ore.rock) - 1, max(0, shade + rng.choice((-1, 1))))
            row.append((*ore.rock[shade], 255))
        rows.append(row)
    return rows


def draw(pixels: str, colors: dict, background):
    rows = pixels.split()
    assert len(rows) == 16 and all(len(row) == 16 for row in rows)
    return [
        [background[y][x] if char == "." else (*colors[char], 255) for x, char in enumerate(row)]
        for y, row in enumerate(rows)
    ]


def textures(item: Item) -> None:
    icon = draw(item.pixels, item.colors, [[(0, 0, 0, 0)] * 16] * 16)
    write_png(ROOT / f"java/assets/cyberente/textures/item/{item.name}.png", icon)
    write_png(ROOT / f"bedrock/textures/item/{item.name}.png", icon)
    if item.ore:
        block = draw(item.ore.pixels, item.colors, rock(item.ore))
        write_png(ROOT / f"java/assets/cyberente/textures/block/{item.ore.name}.png", block)
        write_png(ROOT / f"bedrock/textures/blocks/{item.ore.name}.png", block)


# ---------------------------------------------------------------- Java


def mushroom_states(block: str, name: str, top: str | None = None) -> dict:
    """Die Zustände eines Pilzblocks: ohne Rinde das eigene Modell ``name``, nur oben mit Rinde ``top``, sonst wie in Vanilla."""
    parts = [
        {
            "when": {side: "false" for side in SIDES},
            "apply": {"model": f"cyberente:block/{name}"},
        }
    ]
    if top:
        parts.append(
            {
                "when": {side: str(side == "up").lower() for side in SIDES},
                "apply": {"model": f"cyberente:block/{top}"},
            }
        )
    for side in SIDES:
        rotation = ROTATIONS[side]
        uvlock = {"uvlock": True} if rotation else {}
        parts.append(
            {
                "when": {"OR": [{"up": "true", other: "true"} for other in SIDES if other != "up"]}
                if top and side == "up"
                else {side: "true"},
                "apply": {"model": f"minecraft:block/{block}", **uvlock, **rotation},
            }
        )
        # Vanilla zeigt die Poren auf jeder Seite ohne Rinde, hier nur, wenn es nicht das eigene Modell ist
        parts.append(
            {
                "when": {
                    "OR": [
                        {side: "false", other: "true"}
                        for other in SIDES
                        if other != side and not (top and other == "up")
                    ]
                },
                "apply": {"model": "minecraft:block/mushroom_block_inside", **rotation},
            }
        )
    return {"multipart": parts}


def java_block(ore: Ore) -> None:
    model = ROOT / f"java/assets/cyberente/models/block/{ore.name}.json"
    textures = {"all": f"cyberente:block/{ore.name}"}
    if ore.top:
        # Leuchtet im Dunkeln; der Block selbst gibt kein Licht
        faces = {side: {"texture": "#all", "cullface": side} for side in SIDES}
        element = {"from": [0, 0, 0], "to": [16, 16, 16], "light_emission": GLOW, "faces": faces}
        textures["particle"] = "#all"
        write_json(model, {"parent": "minecraft:block/block", "textures": textures, "elements": [element]})
        return
    states = mushroom_states(ore.block, ore.name)
    write_json(ROOT / f"java/assets/minecraft/blockstates/{ore.block}.json", states)
    write_json(model, {"parent": "minecraft:block/cube_all", "textures": textures})


def java_item(item: Item) -> None:
    write_json(
        ROOT / f"java/assets/cyberente/items/{item.name}.json",
        {"model": {"type": "minecraft:model", "model": f"cyberente:item/{item.name}"}},
    )
    write_json(
        ROOT / f"java/assets/cyberente/models/item/{item.name}.json",
        {"parent": "minecraft:item/generated", "textures": {"layer0": f"cyberente:item/{item.name}"}},
    )


# ---------------------------------------------------------------- Bedrock und Geyser


def bedrock_textures() -> None:
    tiles = {f"cyberente.{ore.name}": {"textures": f"textures/blocks/{ore.name}"} for ore in ORES}
    update_json(ROOT / "bedrock/textures/terrain_texture.json", "texture_data", tiles)
    icons = {f"cyberente.{item.name}": {"textures": f"textures/item/{item.name}"} for item in ITEMS}
    update_json(ROOT / "bedrock/textures/item_texture.json", "texture_data", icons)


def geyser_items() -> None:
    path = ROOT / "geysermc/geyser_mappings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    paper = data["items"].setdefault("minecraft:paper", [])
    known = {definition.get("model") for definition in paper}
    for item in ITEMS:
        identifier = f"cyberente:{item.name}"
        if identifier not in known:
            paper.append({"bedrock_identifier": identifier, "model": identifier, "type": "definition"})
    write_json(path, data)


def geyser_blocks() -> None:
    blocks = {
        f"minecraft:{ore.block}": {
            "name": ore.name,
            "only_override_states": True,
            "state_overrides": {geyser_state(ore): geyser_shape(ore)},
        }
        for ore in ORES
        if not ore.top
    }
    update_json(ROOT / "geysermc/geyser_block_mappings.json", "blocks", blocks)


def geyser_state(ore: Ore) -> str:
    """Geyser vergleicht den Zustand als Text, die Eigenschaften müssen nach dem Alphabet stehen."""
    return ",".join(f"{side}={str(ore.top and side == 'up').lower()}" for side in sorted(SIDES))


def geyser_shape(ore: Ore) -> dict:
    shape = {
        "unit_cube": True,
        "material_instances": {
            "*": {
                "texture": f"cyberente.{ore.name}",
                "render_method": "opaque",
                "face_dimming": True,
                "ambient_occlusion": True,
            }
        },
    }
    return shape | {"light_emission": GLOW} if ore.top else shape


if __name__ == "__main__":
    for entry in ITEMS:
        textures(entry)
        java_item(entry)
    for planet_ore in ORES:
        java_block(planet_ore)
    bedrock_textures()
    geyser_items()
    geyser_blocks()
    print("Erze und Datenspeicher erzeugt.")
