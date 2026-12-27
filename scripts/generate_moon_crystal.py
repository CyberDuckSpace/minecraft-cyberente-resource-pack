#!/usr/bin/env python3
"""
Erzeugt Mondkristall-Erz und Mondkristall (``cyberente:moon_crystal``, Basis-Item ``minecraft:paper``).

Der Erzblock ist im Plugin (``space/moon/crystal/CrystalOre``) ein Pilzstiel, der auf keiner Seite Rinde
hat. Dieser Zustand entsteht sonst nur, wenn ein Pilzstiel rundum von Pilzstielen umgeben war. Alle
anderen Zustände des Pilzstiels sehen aus wie in Vanilla.

Erzeugt bzw. aktualisiert:

- java/assets/minecraft/blockstates/mushroom_stem.json           Vanilla und der Zustand des Erzes
- java/assets/cyberente/models/block/moon_crystal_ore.json       Block-Modell
- java/assets/cyberente/textures/block/moon_crystal_ore.png      Block-Textur
- java/assets/cyberente/items/moon_crystal.json                  Item-Definition
- java/assets/cyberente/models/item/moon_crystal.json            Item-Modell
- java/assets/cyberente/textures/item/moon_crystal.png           Item-Textur
- bedrock/textures/terrain_texture.json                          Block-Textur-Eintrag
- bedrock/textures/blocks/moon_crystal_ore.png                   Block-Textur (wie Java)
- bedrock/textures/item/moon_crystal.png                         Item-Textur (wie Java)
- bedrock/textures/item_texture.json                             Icon-Eintrag cyberente.moon_crystal
- geysermc/geyser_mappings.json                                  Eintrag unter minecraft:paper
- geysermc/geyser_block_mappings.json                            Erzblock; Geyser liest Blöcke nur im
                                                                 Format 1, Items stehen im Format 2

Aufruf aus dem Repo-Hauptordner: ``python3 scripts/generate_moon_crystal.py && pnpm format``.
Keine Abhängigkeiten außer der Standardbibliothek.
"""

import json
import random
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

ITEM = "moon_crystal"
ORE = "moon_crystal_ore"
IDENTIFIER = f"cyberente:{ITEM}"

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

SEED = 11

ROCK = [(0x3A, 0x3A, 0x40), (0x46, 0x46, 0x4C), (0x50, 0x50, 0x57), (0x5C, 0x5C, 0x64)]

COLORS = {
    "o": (0x1F, 0x4E, 0x68),  # Rand
    "d": (0x3F, 0x9F, 0xC4),
    "m": (0x7F, 0xDC, 0xF0),
    "w": (0xE8, 0xFC, 0xFF),  # Glanz
}

ORE_PIXELS = """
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

ITEM_PIXELS = """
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


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")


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


def rock():
    """Dunkles Gestein mit waagerechten Schlieren, wie Tiefenschiefer."""
    rng = random.Random(SEED)
    rows = []
    for _ in range(16):
        row = []
        shade = rng.randrange(len(ROCK))
        for _ in range(16):
            if rng.random() < 0.4:
                shade = min(len(ROCK) - 1, max(0, shade + rng.choice((-1, 1))))
            row.append((*ROCK[shade], 255))
        rows.append(row)
    return rows


def draw(pixels: str, background):
    rows = pixels.split()
    assert len(rows) == 16 and all(len(row) == 16 for row in rows)
    return [
        [background[y][x] if char == "." else (*COLORS[char], 255) for x, char in enumerate(row)]
        for y, row in enumerate(rows)
    ]


def textures() -> None:
    ore = draw(ORE_PIXELS, rock())
    write_png(ROOT / f"java/assets/cyberente/textures/block/{ORE}.png", ore)
    write_png(ROOT / f"bedrock/textures/blocks/{ORE}.png", ore)
    item = draw(ITEM_PIXELS, [[(0, 0, 0, 0)] * 16] * 16)
    write_png(ROOT / f"java/assets/cyberente/textures/item/{ITEM}.png", item)
    write_png(ROOT / f"bedrock/textures/item/{ITEM}.png", item)


# ---------------------------------------------------------------- Java


def java_block() -> None:
    parts = [
        {
            "when": {side: "false" for side in SIDES},
            "apply": {"model": f"cyberente:block/{ORE}"},
        }
    ]
    for side in SIDES:
        rotation = ROTATIONS[side]
        uvlock = {"uvlock": True} if rotation else {}
        parts.append(
            {
                "when": {side: "true"},
                "apply": {"model": "minecraft:block/mushroom_stem", **uvlock, **rotation},
            }
        )
        # Vanilla zeigt die Poren auf jeder Seite ohne Rinde, hier nur, wenn es nicht das Erz ist
        parts.append(
            {
                "when": {"OR": [{side: "false", other: "true"} for other in SIDES if other != side]},
                "apply": {"model": "minecraft:block/mushroom_block_inside", **rotation},
            }
        )
    write_json(ROOT / "java/assets/minecraft/blockstates/mushroom_stem.json", {"multipart": parts})
    write_json(
        ROOT / f"java/assets/cyberente/models/block/{ORE}.json",
        {"parent": "minecraft:block/cube_all", "textures": {"all": f"cyberente:block/{ORE}"}},
    )


def java_item() -> None:
    write_json(
        ROOT / f"java/assets/cyberente/items/{ITEM}.json",
        {"model": {"type": "minecraft:model", "model": f"cyberente:item/{ITEM}"}},
    )
    write_json(
        ROOT / f"java/assets/cyberente/models/item/{ITEM}.json",
        {"parent": "minecraft:item/generated", "textures": {"layer0": f"cyberente:item/{ITEM}"}},
    )


# ---------------------------------------------------------------- Bedrock und Geyser


def bedrock_textures() -> None:
    write_json(
        ROOT / "bedrock/textures/terrain_texture.json",
        {
            "resource_pack_name": "cyberente",
            "texture_name": "atlas.terrain",
            "padding": 8,
            "num_mip_levels": 4,
            "texture_data": {f"cyberente.{ORE}": {"textures": f"textures/blocks/{ORE}"}},
        },
    )
    path = ROOT / "bedrock/textures/item_texture.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["texture_data"][f"cyberente.{ITEM}"] = {"textures": f"textures/item/{ITEM}"}
    write_json(path, data)


def geyser_mappings() -> None:
    path = ROOT / "geysermc/geyser_mappings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    paper = [d for d in data["items"].get("minecraft:paper", []) if d.get("model") != IDENTIFIER]
    paper.append({"bedrock_identifier": IDENTIFIER, "model": IDENTIFIER, "type": "definition"})
    data["items"]["minecraft:paper"] = paper
    write_json(path, data)

    # Geyser vergleicht den Zustand als Text, die Eigenschaften müssen nach dem Alphabet stehen
    state = ",".join(f"{side}=false" for side in sorted(SIDES))
    write_json(
        ROOT / "geysermc/geyser_block_mappings.json",
        {
            "format_version": 1,
            "blocks": {
                "minecraft:mushroom_stem": {
                    "name": ORE,
                    "only_override_states": True,
                    "state_overrides": {
                        state: {
                            "unit_cube": True,
                            "material_instances": {
                                "*": {
                                    "texture": f"cyberente.{ORE}",
                                    "render_method": "opaque",
                                    "face_dimming": True,
                                    "ambient_occlusion": True,
                                }
                            },
                        }
                    },
                }
            },
        },
    )


if __name__ == "__main__":
    textures()
    java_block()
    java_item()
    bedrock_textures()
    geyser_mappings()
    print("Mondkristall erzeugt.")
