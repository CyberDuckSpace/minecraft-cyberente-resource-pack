#!/usr/bin/env python3
"""
Erzeugt das Item für Geld: eine Goldmünze mit einem Ringplaneten.

Im Plugin (``money/CoinStack`` von Core) ist es ein ``minecraft:gold_nugget`` mit ``cyberente:space_coin`` in
``custom_model_data``. Ohne Pack sieht man einen Goldklumpen, das Pack zeigt die Münze. Normale Goldklumpen bleiben, wie sie
sind.

Erzeugt bzw. aktualisiert:

- java/assets/minecraft/items/gold_nugget.json              Goldklumpen, oder die Münze aus custom_model_data
- java/assets/cyberente/models/item/space_coin.json         Item-Modell
- java/assets/cyberente/textures/item/space_coin.png        Textur
- bedrock/textures/item/space_coin.png                      dieselbe Textur
- bedrock/textures/item_texture.json                        Icon-Eintrag
- geysermc/geyser_mappings.json                             Eintrag unter minecraft:gold_nugget

Aufruf aus dem Repo-Hauptordner: ``pnpm run generate:space-coin && pnpm format``. ``--preview <datei>`` schreibt nur die
Textur in groß. Keine Abhängigkeiten außer der Standardbibliothek.
"""

import argparse
import json
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

NAME = "space_coin"
MATERIAL = "gold_nugget"
PREVIEW_SCALE = 16

COLORS = {
    "o": (0x5C, 0x2E, 0x0A),  # Rand
    "w": (0xFF, 0xFB, 0xC9),  # Glanz
    "h": (0xFF, 0xE9, 0x5E),
    "y": (0xFA, 0xC4, 0x2C),  # Gold
    "m": (0xE0, 0x97, 0x1B),
    "d": (0xB2, 0x66, 0x11),  # Schatten
    "n": (0x2A, 0x2C, 0x6E),  # Planet: Rand
    "b": (0x4E, 0x6B, 0xD8),
    "c": (0x9A, 0xD8, 0xFF),  # Licht auf dem Planeten
    "r": (0xF4, 0xF6, 0xFF),  # Ring
}

PIXELS = """
................
.....oooooo.....
...oowwhhhhoo...
..owhhyyyyyymo..
..ohyyyyyyyymo..
.owhyynnnnyrrmo.
.ohyynccbbryymo.
.ohyyncbrrnyydo.
.ohyynrrbbnymdo.
.ohyyrbbbbnymdo.
.ohrrynnnnyymdo.
..oyyyyyyyymdo..
..ommyyyymmddo..
...oommddddoo...
.....oooooo.....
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


def texture():
    rows = PIXELS.split()
    assert len(rows) == 16 and all(len(row) == 16 for row in rows)
    return [[(0, 0, 0, 0) if char == "." else (*COLORS[char], 255) for char in row] for row in rows]


def java() -> None:
    write_json(
        ROOT / f"java/assets/minecraft/items/{MATERIAL}.json",
        {
            "model": {
                "type": "minecraft:select",
                "property": "minecraft:custom_model_data",
                "cases": [
                    {
                        "when": f"cyberente:{NAME}",
                        "model": {"type": "minecraft:model", "model": f"cyberente:item/{NAME}"},
                    }
                ],
                "fallback": {"type": "minecraft:model", "model": f"minecraft:item/{MATERIAL}"},
            }
        },
    )
    write_json(
        ROOT / f"java/assets/cyberente/models/item/{NAME}.json",
        {"parent": "minecraft:item/generated", "textures": {"layer0": f"cyberente:item/{NAME}"}},
    )
    write_png(ROOT / f"java/assets/cyberente/textures/item/{NAME}.png", texture())


def bedrock() -> None:
    write_png(ROOT / f"bedrock/textures/item/{NAME}.png", texture())
    path = ROOT / "bedrock/textures/item_texture.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["texture_data"][f"cyberente.{NAME}"] = {"textures": f"textures/item/{NAME}"}
    write_json(path, data)


def geyser() -> None:
    path = ROOT / "geysermc/geyser_mappings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["items"][f"minecraft:{MATERIAL}"] = [
        {
            "bedrock_identifier": f"cyberente:{NAME}",
            "model": f"minecraft:{MATERIAL}",
            "type": "definition",
            "predicate": {"type": "match", "property": "custom_model_data", "value": f"cyberente:{NAME}"},
            "bedrock_options": {"allow_offhand": True},
        }
    ]
    write_json(path, data)


def preview(path: Path) -> None:
    """Die Textur groß, daneben auf dem Grau eines Inventars."""
    slot = (0x8B, 0x8B, 0x8B, 255)
    rows = [row + [pixel if pixel[3] else slot for pixel in row] for row in texture()]
    big = [[pixel for pixel in row for _ in range(PREVIEW_SCALE)] for row in rows for _ in range(PREVIEW_SCALE)]
    write_png(path, big)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Münze für Space Coins als Item")
    parser.add_argument("--preview", type=Path, help="nur ein großes Bild der Textur schreiben")
    arguments = parser.parse_args()
    if arguments.preview:
        preview(arguments.preview)
    else:
        java()
        bedrock()
        geyser()
        print("Space-Coin-Item erzeugt.")
