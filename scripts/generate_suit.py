#!/usr/bin/env python3
"""
Generates the space suit of the plugin: helmet with a mirrored gold visor, chestplate with control panel and
backpack, leggings and boots. The base items are netherite armor, which is what players without the pack see.

The plugin gives a piece the item model ``cyberente:suit_<piece>`` (icon) and the equipment asset
``cyberente:suit`` (worn), but only for players with this pack. Bedrock (Geyser) shows the item model as a custom
item with an attachable; both editions share the layout of the armor textures (64x32).

Writes or updates:

- java/assets/cyberente/equipment/suit.json                         worn on Java
- java/assets/cyberente/textures/entity/equipment/humanoid*/suit.png    textures (leggings have their own)
- java/assets/cyberente/items, models/item, textures/item           icons
- bedrock/attachables/cyberente.suit_<piece>.json                   worn on Bedrock
- bedrock/textures/entity/suit*.png, bedrock/textures/item          textures and icons
- bedrock/textures/item_texture.json, geysermc/geyser_mappings.json    entries

Run from the repo root: ``python3 -I scripts/generate_suit.py && pnpm format``. ``--preview <file>`` only draws the
suit from the front and the back. No dependencies besides the standard library.
"""

import json
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

NAME = "suit"
# Piece: base item, armor points (like netherite; Bedrock shows them itself), what Bedrock calls the layer it hides
PIECES = {
    "helmet": ("minecraft:netherite_helmet", 3, "helmet"),
    "chestplate": ("minecraft:netherite_chestplate", 8, "chest"),
    "leggings": ("minecraft:netherite_leggings", 6, "leg"),
    "boots": ("minecraft:netherite_boots", 3, "boot"),
}

WIDTH, HEIGHT = 64, 32
CLEAR = (0, 0, 0, 0)

COLORS = {
    "w": (0xEC, 0xEF, 0xF3),  # fabric
    "s": (0xC3, 0xC9, 0xD2),  # seam
    "g": (0x8B, 0x93, 0xA0),  # gray parts
    "d": (0x3A, 0x40, 0x4B),  # dark parts
    "o": (0xF2, 0x7A, 0x1E),  # stripes
    "y": (0xF6, 0xB9, 0x3B),  # visor
    "Y": (0xFF, 0xE3, 0x8C),  # visor, reflection
    "a": (0xB8, 0x77, 0x1C),  # visor, shadow
    "c": (0x3F, 0xE6, 0xF5),  # lights
    "r": (0xF0, 0x3C, 0x35),
    "b": (0x2F, 0x6F, 0xE0),  # badge
}

# ---------------------------------------------------------------- Worn
#
# A face is a list of rows, one letter per pixel; "." stays empty.

HEAD = {
    "front": ["wwwwwwww", "wddddddw", "dyyyyaad", "dyYYyyad", "dyYyyyad", "dyyyyyad", "wddddddw", "swwggwws"],
    "side": ["wwwwwwww", "wwwwwwww", "wwsssswd", "wwsggswd", "wwsgcswd", "wwsssswd", "wwwwwwww", "ssssssss"],
    "back": ["wwwwwwww", "wwwwwwww", "wwssssww", "wwsoosww", "wwsoosww", "wwssssww", "wwwwwwww", "ssssssss"],
    "up": ["wwwwwwww", "wwwoowww", "wwwoowww", "wwwoowww", "wwwoowww", "wwwoowww", "wwwoowww", "wwwwwwww"],
}
BODY = {
    "front": [
        "gggggggg",
        "wwwwwwww",
        "wbbwwwww",
        "wbbwwoow",
        "wwwwwwww",
        "wsddddsw",
        "wsdcrdsw",
        "wsdccdsw",
        "wsddddsw",
        "wwwwwwww",
        "oooooooo",
        "gggddggg",
    ],
    "side": ["gggg", "wwww", "wwww", "wssw", "wwww", "wwww", "wssw", "wwww", "wwww", "wwww", "oooo", "gggg"],
    "back": [
        "gggggggg",
        "wggggggw",
        "wgssssgw",
        "wgsccsgw",
        "wgssssgw",
        "wgdggdgw",
        "wgdggdgw",
        "wgdggdgw",
        "wggggggw",
        "wwwwwwww",
        "oooooooo",
        "gggggggg",
    ],
    "up": ["gggggggg"] * 4,
}
ARM = {
    "all": ["wwww", "wwww", "oooo", "wwww", "wwww", "ssss", "wwww", "wwww", "ssss", "oooo", "dddd", "dddd"],
    "up": ["wwww", "wggw", "wggw", "wwww"],
    "down": ["dddd"] * 4,
}
LEG = {
    "all": ["wwww", "wwww", "wwww", "ssss", "wggw", "wggw", "ssss", "wwww", "wwww", "wwww", "wwww", "wwww"],
    "side": ["wwoo", "wwoo", "wwoo", "ssss", "wwww", "wwww", "ssss", "wwww", "wwww", "wwww", "wwww", "wwww"],
}
HIPS = {"all": ["........"] * 7 + ["dddddddd"] + ["wwwwwwww"] * 4, "side": ["...."] * 7 + ["dddd"] + ["wwww"] * 4}
BOOT = {"all": ["...."] * 7 + ["oooo", "wwww", "wssw", "gggg", "dddd"], "down": ["dddd"] * 4}


def noise(x: int, y: int) -> float:
    """Fixed pseudo random number in 0..1, so every run writes the same texture."""
    return ((x * 73 + y * 151 + 11) * 2654435761 % 2**32) / 2**32


def color(letter: str, x: int, y: int, light: float = 1.0) -> tuple:
    if letter == ".":
        return CLEAR
    grain = 1.0 if letter in "yYcr" else 0.97 + 0.05 * noise(x, y)
    return (*(max(0, min(255, round(c * grain * light))) for c in COLORS[letter]), 255)


def blank(width: int, height: int) -> list:
    return [[CLEAR] * width for _ in range(height)]


def paint(image: list, u: int, v: int, rows: list, light: float) -> None:
    for y, row in enumerate(rows):
        for x, letter in enumerate(row):
            image[v + y][u + x] = color(letter, u + x, v + y, light)


def box(image: list, u: int, v: int, size: tuple, faces: dict) -> None:
    """The six faces of a box of the player model, unwrapped like in the game."""
    width, height, depth = size
    front = faces.get("front", faces.get("all"))
    side = faces.get("side", faces.get("all"))
    back = faces.get("back", front)
    if "up" in faces:
        paint(image, u + depth, v, faces["up"], 1.0)
    if "down" in faces:
        paint(image, u + depth + width, v, faces["down"], 0.8)
    # The front edge of a side touches the front: right side at the end of its rows, left side at the start
    paint(image, u, v + depth, side, 0.93)
    paint(image, u + depth, v + depth, front, 1.0)
    paint(image, u + depth + width, v + depth, [row[::-1] for row in side], 0.93)
    paint(image, u + 2 * depth + width, v + depth, back, 0.96)


def outer_layer() -> list:
    """Helmet, chestplate and boots."""
    image = blank(WIDTH, HEIGHT)
    box(image, 0, 0, (8, 8, 8), HEAD | {"down": ["ssssssss"] * 8})
    box(image, 16, 16, (8, 12, 4), BODY)
    box(image, 40, 16, (4, 12, 4), ARM)
    box(image, 0, 16, (4, 12, 4), BOOT)
    return image


def inner_layer() -> list:
    """Leggings."""
    image = blank(WIDTH, HEIGHT)
    box(image, 16, 16, (8, 12, 4), HIPS)
    box(image, 0, 16, (4, 12, 4), LEG)
    return image


# ---------------------------------------------------------------- Icons

ICONS = {
    "helmet": [
        "................",
        "................",
        "....ssssssss....",
        "...swwwwwwwws...",
        "..swwwwoowwwws..",
        "..swddddddddws..",
        "..sdyyyyyyaads..",
        "..sdyYYyyyyads..",
        "..sdyYyyyyyads..",
        "..sdyyyyyyyads..",
        "..sdayyyyyaads..",
        "..swddddddddws..",
        "...swwwggwwws...",
        "....ssssssss....",
        "................",
        "................",
    ],
    "chestplate": [
        "................",
        "..sss.gggg.sss..",
        ".swwwsggggswwws.",
        ".swwwwwwwwwwwws.",
        ".sooswbbwwwsoos.",
        ".swwswbbwooswws.",
        ".swwswwwwwwswws.",
        ".swwswddddwswws.",
        ".sooswdcrdwsoos.",
        ".sddswdccdwsdds.",
        ".sddswddddwsdds.",
        "....swwwwwws....",
        "....soooooos....",
        "....sggddggs....",
        "....ssssssss....",
        "................",
    ],
    "leggings": [
        "................",
        "...ssssssssss...",
        "...sdddddddds...",
        "...swwwwwwwws...",
        "...sowwwwwwos...",
        "...sowwsswwos...",
        "...sowws.swwos..",
        "...swwws.swwws..",
        "...sgggs.sgggs..",
        "...sgggs.sgggs..",
        "...swwws.swwws..",
        "...swwws.swwws..",
        "...swwws.swwws..",
        "...sssss.sssss..",
        "................",
        "................",
    ],
    "boots": [
        "................",
        "................",
        "................",
        "...ssss..ssss...",
        "...soos..soos...",
        "...swws..swws...",
        "...swws..swws...",
        "...swws..swws...",
        "..sswws..swwss..",
        ".swwwws..swwwws.",
        ".sggggs..sggggs.",
        ".sdddds..sdddds.",
        ".ssssss..ssssss.",
        "................",
        "................",
        "................",
    ],
}


def icon(piece: str) -> list:
    rows = [row.ljust(16, ".")[:16] for row in ICONS[piece]]
    # The outline is darker than a seam, so white is seen on every background
    return [[(0x5B, 0x63, 0x70, 255) if c == "s" else color(c, x, y) for x, c in enumerate(row)] for y, row in enumerate(rows)]


# ---------------------------------------------------------------- Files


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")


def write_png(path: Path, pixels: list) -> None:
    """pixels: list of rows, each a list of (r, g, b, a)."""
    raw = b"".join(b"\x00" + bytes(c for px in row for c in px) for row in pixels)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", len(pixels[0]), len(pixels), 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def java() -> None:
    assets = ROOT / "java/assets/cyberente"
    texture = [{"texture": f"cyberente:{NAME}"}]
    write_json(assets / f"equipment/{NAME}.json", {"layers": {"humanoid": texture, "humanoid_leggings": texture}})
    write_png(assets / f"textures/entity/equipment/humanoid/{NAME}.png", outer_layer())
    write_png(assets / f"textures/entity/equipment/humanoid_leggings/{NAME}.png", inner_layer())
    for piece in PIECES:
        item = f"{NAME}_{piece}"
        write_json(
            assets / f"items/{item}.json", {"model": {"type": "minecraft:model", "model": f"cyberente:item/{item}"}}
        )
        write_json(
            assets / f"models/item/{item}.json",
            {"parent": "minecraft:item/generated", "textures": {"layer0": f"cyberente:item/{item}"}},
        )
        write_png(assets / f"textures/item/{item}.png", icon(piece))


def bedrock() -> None:
    folder = ROOT / "bedrock"
    write_png(folder / f"textures/entity/{NAME}.png", outer_layer())
    write_png(folder / f"textures/entity/{NAME}_leggings.png", inner_layer())
    icons_path = folder / "textures/item_texture.json"
    icons = json.loads(icons_path.read_text(encoding="utf-8"))
    mappings_path = ROOT / "geysermc/geyser_mappings.json"
    mappings = json.loads(mappings_path.read_text(encoding="utf-8"))
    for piece, (base, armor, layer) in PIECES.items():
        item = f"{NAME}_{piece}"
        texture = f"{NAME}_leggings" if piece == "leggings" else NAME
        # Material, geometry and render controller are those of Bedrock's own armor
        write_json(
            folder / f"attachables/cyberente.{item}.json",
            {
                "format_version": "1.10.0",
                "minecraft:attachable": {
                    "description": {
                        "identifier": f"cyberente:{item}",
                        "materials": {"default": "armor", "enchanted": "armor_enchanted"},
                        "textures": {
                            "default": f"textures/entity/{texture}",
                            "enchanted": "textures/misc/enchanted_actor_glint",
                        },
                        "geometry": {"default": f"geometry.humanoid.armor.{piece}"},
                        "scripts": {"parent_setup": f"variable.{layer}_layer_visible = 0.0;"},
                        "render_controllers": ["controller.render.armor"],
                    }
                },
            },
        )
        write_png(folder / f"textures/item/{item}.png", icon(piece))
        icons["texture_data"][f"cyberente.{item}"] = {"textures": f"textures/item/{item}"}
        mappings["items"][base] = [
            {
                "bedrock_identifier": f"cyberente:{item}",
                "model": f"cyberente:{item}",
                "type": "definition",
                "bedrock_options": {"allow_offhand": False, "protection_value": armor},
            }
        ]
    write_json(icons_path, icons)
    write_json(mappings_path, mappings)


# ---------------------------------------------------------------- Preview


def preview(path: Path) -> None:
    """The suit from the front and the back, and the icons."""
    outer, inner = outer_layer(), inner_layer()
    canvas = [[(0x55, 0x60, 0x70, 255)] * 60 for _ in range(36)]

    def copy(image, u, v, width, height, x, y, mirror=False):
        for dy in range(height):
            for dx in range(width):
                pixel = image[v + dy][u + (width - 1 - dx if mirror else dx)]
                if pixel[3]:
                    canvas[y + dy][x + dx] = pixel

    for left, back in ((2, False), (22, True)):
        copy(outer, 24 if back else 8, 8, 8, 8, left + 4, 2)
        for image in (inner, outer):
            leg = 12 if back else 4
            copy(image, leg, 20, 4, 12, left + 4, 22)
            copy(image, leg, 20, 4, 12, left + 8, 22, True)
        body = 32 if back else 20
        copy(inner, body, 20, 8, 12, left + 4, 10)
        copy(outer, body, 20, 8, 12, left + 4, 10)
        arm = 52 if back else 44
        copy(outer, arm, 20, 4, 12, left, 10)
        copy(outer, arm, 20, 4, 12, left + 12, 10, True)
    scale = 14
    big = [[canvas[y // scale][x // scale] for x in range(60 * scale)] for y in range(36 * scale)]
    for index, piece in enumerate(PIECES):
        for dy, row in enumerate(icon(piece)):
            for dx, pixel in enumerate(row):
                for sy in range(7):
                    for sx in range(7):
                        big[12 + index * 120 + dy * 7 + sy][640 + dx * 7 + sx] = (
                            pixel if pixel[3] else (0x55, 0x60, 0x70, 255)
                        )
    write_png(path, big)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--preview"]:
        preview(Path(sys.argv[2]))
    else:
        java()
        bedrock()
        print("Space suit generated.")
