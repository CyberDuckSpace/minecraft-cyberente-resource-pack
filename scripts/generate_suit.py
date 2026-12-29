#!/usr/bin/env python3
"""
Generates the space suits of the plugin: helmet with a mirrored visor, chestplate with control panel, leggings and boots,
from leather, iron, diamond and netherite armor. Stripes and visor have another color for each material. Every
chestplate also exists with a backpack.

What players without the pack see is the armor itself. The plugin gives a part the item model ``cyberente:<suit>_<piece>``
(icon) and the equipment asset ``cyberente:<suit>`` (worn), with ``_backpack`` at the end if there is one, but only for
players with this pack. ``<suit>`` is ``suit`` for netherite, else ``suit_<material>``. Bedrock (Geyser) shows the item model
as a custom item with an attachable; both editions share the layout of the armor textures (64x32). Java has no shape for a
backpack, it is painted on the back; on Bedrock it is a box with a texture of its own.

Writes or updates:

- java/assets/cyberente/equipment                                   worn on Java
- java/assets/cyberente/textures/entity/equipment/humanoid*         textures (leggings have their own)
- java/assets/cyberente/items, models/item, textures/item           icons
- bedrock/attachables                                               worn on Bedrock
- bedrock/models/entity/geometry.cyberente.suit_backpack.geo.json   chestplate with backpack on Bedrock
- bedrock/textures/entity/suit*.png, bedrock/textures/item          textures and icons
- bedrock/textures/item_texture.json, geysermc/geyser_mappings.json    entries

Run from the repo root: ``python3 -I scripts/generate_suit.py && pnpm format``. ``--preview <file>`` only draws the
suits from the front and the back. No dependencies besides the standard library.
"""

import json
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from car_render import cuboid, render  # noqa: E402

# Piece: what Bedrock calls the layer it hides
PIECES = {"helmet": "helmet", "chestplate": "chest", "leggings": "leg", "boots": "boot"}

# Name of the suit: base item, armor points of the pieces (Bedrock shows them itself), stripes, visor, its reflection and
# its shadow
MATERIALS = {
    "suit_leather": ("leather", (1, 3, 2, 1), (0x8C, 0x55, 0x30), (0x7C, 0x8A, 0x99), (0xD3, 0xDC, 0xE4), (0x4C, 0x57, 0x63)),
    "suit_iron": ("iron", (2, 6, 5, 2), (0x55, 0x74, 0xA6), (0x6C, 0xA6, 0xDC), (0xDB, 0xF0, 0xFF), (0x3A, 0x66, 0x97)),
    "suit_diamond": ("diamond", (3, 8, 6, 3), (0x1F, 0xB8, 0xAE), (0x3F, 0xD9, 0xCB), (0xD8, 0xFF, 0xF8), (0x1B, 0x85, 0x80)),
    "suit": ("netherite", (3, 8, 6, 3), (0xF2, 0x7A, 0x1E), (0xF6, 0xB9, 0x3B), (0xFF, 0xE3, 0x8C), (0xB8, 0x77, 0x1C)),
}
BACKPACK = "_backpack"

WIDTH, HEIGHT = 64, 32
CLEAR = (0, 0, 0, 0)

COLORS = {
    "w": (0xEC, 0xEF, 0xF3),  # fabric
    "s": (0xC3, 0xC9, 0xD2),  # seam
    "g": (0x8B, 0x93, 0xA0),  # gray parts
    "d": (0x3A, 0x40, 0x4B),  # dark parts
    "c": (0x3F, 0xE6, 0xF5),  # lights
    "r": (0xF0, 0x3C, 0x35),
    "b": (0x2F, 0x6F, 0xE0),  # badge
    "p": (0x6F, 0x7B, 0x45),  # backpack
    "P": (0x4C, 0x56, 0x2E),  # backpack, seams and straps
    "m": (0x9C, 0x86, 0x5A),  # rolled mat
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
# Over the chestplate, only for the backpack: straps in front, on Java the bag on the back
STRAPS = {
    "front": [".P....P."] * 9 + ["........"] * 3,
    "side": ["...."] * 8 + ["PPPP"] + ["...."] * 3,
    "back": ["........"] * 12,
}
BAG = STRAPS | {
    "back": [
        ".mmmmmm.",
        "PmmPmmPP",
        "PppppppP",
        "PpPPPPpP",
        "PppppppP",
        "PPPPPPPP",
        "PppppppP",
        "PpPPPPpP",
        "PpPooPpP",
        "PpPPPPpP",
        "PPPPPPPP",
        "........",
    ],
}
# The box on Bedrock: size, where its faces are in the texture (the free place of the hat) and what is on them
BOXES = (
    ((-3, 13, 3), (6, 9, 3), (32, 0), {"all": ["pppppp", "PPPPPP"] + ["pppppp"] * 7, "side": ["ppp", "PPP"] + ["ppp"] * 7, "up": ["pppppp"] * 3, "down": ["PPPPPP"] * 3}),
    ((-2, 14, 6), (4, 4, 1), (50, 0), {"all": ["PPPP", "pppp", "poop", "pppp"], "side": ["P", "p", "p", "p"], "up": ["PPPP"], "down": ["PPPP"]}),
    ((-4, 22, 3.5), (8, 2, 2), (32, 12), {"all": ["mmPmmPmm", "mmPmmPmm"], "side": ["mm", "mm"], "up": ["mmPmmPmm"] * 2, "down": ["mmPmmPmm"] * 2}),
)
LEG = {
    "all": ["wwww", "wwww", "wwww", "ssss", "wggw", "wggw", "ssss", "wwww", "wwww", "wwww", "wwww", "wwww"],
    "side": ["wwoo", "wwoo", "wwoo", "ssss", "wwww", "wwww", "ssss", "wwww", "wwww", "wwww", "wwww", "wwww"],
}
HIPS = {"all": ["........"] * 7 + ["dddddddd"] + ["wwwwwwww"] * 4, "side": ["...."] * 7 + ["dddd"] + ["wwww"] * 4}
BOOT = {"all": ["...."] * 7 + ["oooo", "wwww", "wssw", "gggg", "dddd"], "down": ["dddd"] * 4}


def noise(x: int, y: int) -> float:
    """Fixed pseudo random number in 0..1, so every run writes the same texture."""
    return ((x * 73 + y * 151 + 11) * 2654435761 % 2**32) / 2**32


def palette(suit: str) -> dict:
    _, _, stripes, visor, reflection, shadow = MATERIALS[suit]
    return COLORS | {"o": stripes, "y": visor, "Y": reflection, "a": shadow}


def color(colors: dict, letter: str, x: int, y: int, light: float = 1.0) -> tuple:
    if letter == ".":
        return CLEAR
    grain = 1.0 if letter in "yYcr" else 0.97 + 0.05 * noise(x, y)
    return (*(max(0, min(255, round(c * grain * light))) for c in colors[letter]), 255)


def blank(width: int, height: int) -> list:
    return [[CLEAR] * width for _ in range(height)]


def box(image: list, colors: dict, u: int, v: int, size: tuple, faces: dict) -> None:
    """The six faces of a box of the player model, unwrapped like in the game."""
    width, _, depth = size

    def paint(left: int, top: int, rows: list, light: float) -> None:
        for y, row in enumerate(rows):
            for x, letter in enumerate(row):
                # What is painted over something leaves the rest as it is
                if letter != ".":
                    image[top + y][left + x] = color(colors, letter, left + x, top + y, light)

    front = faces.get("front", faces.get("all"))
    side = faces.get("side", faces.get("all"))
    back = faces.get("back", front)
    if "up" in faces:
        paint(u + depth, v, faces["up"], 1.0)
    if "down" in faces:
        paint(u + depth + width, v, faces["down"], 0.8)
    # The front edge of a side touches the front: right side at the end of its rows, left side at the start
    paint(u, v + depth, side, 0.93)
    paint(u + depth, v + depth, front, 1.0)
    paint(u + depth + width, v + depth, [row[::-1] for row in side], 0.93)
    paint(u + 2 * depth + width, v + depth, back, 0.96)


def outer_layer(suit: str, over: dict | None = None) -> list:
    """Helmet, chestplate and boots. ``over`` lies on the chestplate."""
    image, colors = blank(WIDTH, HEIGHT), palette(suit)
    box(image, colors, 0, 0, (8, 8, 8), HEAD | {"down": ["ssssssss"] * 8})
    box(image, colors, 16, 16, (8, 12, 4), BODY)
    if over:
        box(image, colors, 16, 16, (8, 12, 4), over)
    box(image, colors, 40, 16, (4, 12, 4), ARM)
    box(image, colors, 0, 16, (4, 12, 4), BOOT)
    return image


def inner_layer(suit: str) -> list:
    """Leggings."""
    image, colors = blank(WIDTH, HEIGHT), palette(suit)
    box(image, colors, 16, 16, (8, 12, 4), HIPS)
    box(image, colors, 0, 16, (4, 12, 4), LEG)
    return image


def backpack_layer(suit: str) -> list:
    """The chestplate for Bedrock, with the boxes of the backpack."""
    image, colors = outer_layer(suit, STRAPS), palette(suit)
    for _, size, (u, v), faces in BOXES:
        box(image, colors, u, v, size, faces)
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


# Over the icon of the chestplate: the bag behind the shoulders and the straps
ICON_BACKPACK = [
    ".....mmmmmm.....",
    "...PPmmPPmmPP...",
    "................",
    "....P......P....",
    "....P......P....",
    "....P......P....",
    "....P......P....",
    "....P......P....",
    "....P......P....",
    "....PPPPPPPP....",
]


def icon(suit: str, piece: str, has_backpack: bool = False) -> list:
    rows, colors = [row.ljust(16, ".")[:16] for row in ICONS[piece]], palette(suit)
    if has_backpack:
        over = ICON_BACKPACK + ["." * 16] * (16 - len(ICON_BACKPACK))
        rows = ["".join(a if a != "." else b for a, b in zip(*pair, strict=True)) for pair in zip(over, rows, strict=True)]
    # The outline is darker than a seam, so white is seen on every background
    return [[(0x5B, 0x63, 0x70, 255) if c == "s" else color(colors, c, x, y) for x, c in enumerate(row)] for y, row in enumerate(rows)]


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


def items():
    """Every item: its name, suit, piece and whether it has a backpack."""
    for suit in MATERIALS:
        for piece in PIECES:
            yield f"{suit}_{piece}", suit, piece, False
        yield f"{suit}_chestplate{BACKPACK}", suit, "chestplate", True


def java() -> None:
    assets = ROOT / "java/assets/cyberente"
    worn = assets / "textures/entity/equipment"
    for suit in MATERIALS:
        for name, over in ((suit, None), (suit + BACKPACK, BAG)):
            outer, inner = [{"texture": f"cyberente:{name}"}], [{"texture": f"cyberente:{suit}"}]
            write_json(assets / f"equipment/{name}.json", {"layers": {"humanoid": outer, "humanoid_leggings": inner}})
            write_png(worn / f"humanoid/{name}.png", outer_layer(suit, over))
        write_png(worn / f"humanoid_leggings/{suit}.png", inner_layer(suit))
    for item, suit, piece, has_backpack in items():
        write_json(
            assets / f"items/{item}.json", {"model": {"type": "minecraft:model", "model": f"cyberente:item/{item}"}}
        )
        write_json(
            assets / f"models/item/{item}.json",
            {"parent": "minecraft:item/generated", "textures": {"layer0": f"cyberente:item/{item}"}},
        )
        write_png(assets / f"textures/item/{item}.png", icon(suit, piece, has_backpack))


def bedrock_geometry() -> None:
    """The chestplate of Bedrock itself has no place for more boxes, so this one has its body and arms too."""

    def bone(name: str, pivot: list, cubes: list) -> dict:
        return {"name": name, "pivot": pivot, "cubes": cubes}

    arm = {"size": [4, 12, 4], "uv": [40, 16], "inflate": 1}
    body = [{"origin": [-4, 12, -2], "size": [8, 12, 4], "uv": [16, 16], "inflate": 1.01}]
    body += [{"origin": list(origin), "size": list(size), "uv": list(uv)} for origin, size, uv, _ in BOXES]
    write_json(
        ROOT / f"bedrock/models/entity/geometry.cyberente.suit{BACKPACK}.geo.json",
        {
            "format_version": "1.12.0",
            "minecraft:geometry": [
                {
                    "description": {
                        "identifier": f"geometry.cyberente.suit{BACKPACK}",
                        "texture_width": WIDTH,
                        "texture_height": HEIGHT,
                        "visible_bounds_width": 3,
                        "visible_bounds_height": 4,
                        "visible_bounds_offset": [0, 1, 0],
                    },
                    # Named like those of the player, so they move with them
                    "bones": [
                        bone("body", [0, 24, 0], body),
                        bone("rightArm", [-5, 22, 0], [{"origin": [-8, 12, -2], **arm}]),
                        bone("leftArm", [5, 22, 0], [{"origin": [4, 12, -2], **arm, "mirror": True}]),
                    ],
                }
            ],
        },
    )


def bedrock() -> None:
    folder = ROOT / "bedrock"
    for suit in MATERIALS:
        write_png(folder / f"textures/entity/{suit}.png", outer_layer(suit))
        write_png(folder / f"textures/entity/{suit}_leggings.png", inner_layer(suit))
        write_png(folder / f"textures/entity/{suit}{BACKPACK}.png", backpack_layer(suit))
    bedrock_geometry()
    icons_path = folder / "textures/item_texture.json"
    icons = json.loads(icons_path.read_text(encoding="utf-8"))
    mappings_path = ROOT / "geysermc/geyser_mappings.json"
    mappings = json.loads(mappings_path.read_text(encoding="utf-8"))
    for base in {f"minecraft:{MATERIALS[suit][0]}_{piece}" for _, suit, piece, _ in items()}:
        # Combat suits are made of the same armor
        others = [entry for entry in mappings["items"].pop(base, []) if entry["model"].startswith("cyberente:combat_")]
        if others:
            mappings["items"][base] = others
    for item, suit, piece, has_backpack in items():
        material, armor = MATERIALS[suit][:2]
        texture = suit + (BACKPACK if has_backpack else "_leggings" if piece == "leggings" else "")
        # Material, render controller and mostly the geometry are those of Bedrock's own armor
        geometry = f"geometry.cyberente.suit{BACKPACK}" if has_backpack else f"geometry.humanoid.armor.{piece}"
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
                        "geometry": {"default": geometry},
                        "scripts": {"parent_setup": f"variable.{PIECES[piece]}_layer_visible = 0.0;"},
                        "render_controllers": ["controller.render.armor"],
                    }
                },
            },
        )
        write_png(folder / f"textures/item/{item}.png", icon(suit, piece, has_backpack))
        icons["texture_data"][f"cyberente.{item}"] = {"textures": f"textures/item/{item}"}
        mappings["items"].setdefault(f"minecraft:{material}_{piece}", []).append(
            {
                "bedrock_identifier": f"cyberente:{item}",
                "model": f"cyberente:{item}",
                "type": "definition",
                "bedrock_options": {"allow_offhand": False, "protection_value": armor[list(PIECES).index(piece)]},
            }
        )
    write_json(icons_path, icons)
    write_json(mappings_path, mappings)


# ---------------------------------------------------------------- Preview

BACKGROUND = (0x55, 0x60, 0x70, 255)


def model_box(
    texture: list, uv: tuple, low: tuple, size: tuple, grow: float = 0.0, mirror: bool = False, scale: int = 1
) -> list:
    """
    A box of the player model with its faces unwrapped like in the game. Bedrock's x, so +x is its left arm.
    ``scale``: pixels of the texture for each unit of the model.
    """
    (u, v), (w, h, d) = uv, size
    faces = {
        "north": (u + d, v + d, u + d + w, v + d + h, texture),
        "south": (u + 2 * d + w, v + d, u + 2 * d + 2 * w, v + d + h, texture),
        "east": (u, v + d, u + d, v + d + h, texture),
        "west": (u + d + w, v + d, u + 2 * d + w, v + d + h, texture),
        "up": (u + d, v + d, u + d + w, v, texture),
        "down": (u + d + w, v, u + d + 2 * w, v + d, texture),
    }
    if mirror:
        faces["east"], faces["west"] = faces["west"], faces["east"]
        faces = {side: (u1, v0, u0, v1, t) for side, (u0, v0, u1, v1, t) in faces.items()}
    faces = {side: (*(c * scale for c in face[:4]), face[4]) for side, face in faces.items()}
    start = [low[0], low[1], low[2]]
    return cuboid([c - grow for c in start], [c + s + grow for c, s in zip(start, size, strict=True)], faces)


def figure(suit: str, has_backpack: bool, bedrock_shape: bool) -> list:
    over = (STRAPS if bedrock_shape else BAG) if has_backpack else None
    outer = backpack_layer(suit) if has_backpack and bedrock_shape else outer_layer(suit, over)
    helmet, inner = outer_layer(suit), inner_layer(suit)
    quads = model_box(helmet, (0, 0), (-4, 24, -4), (8, 8, 8), 1)
    quads += model_box(inner, (16, 16), (-4, 12, -2), (8, 12, 4), 0.5) + model_box(outer, (16, 16), (-4, 12, -2), (8, 12, 4), 1)
    for x, is_left in ((-8, True), (4, False)):
        quads += model_box(outer, (40, 16), (x, 12, -2), (4, 12, 4), 1, is_left)
    for x, is_left in ((-4, True), (0, False)):
        quads += model_box(inner, (0, 16), (x, 0, -2), (4, 12, 4), 0.5, is_left)
        quads += model_box(helmet, (0, 16), (x, 0, -2), (4, 12, 4), 1, is_left)
    if has_backpack and bedrock_shape:
        for low, size, uv, _ in BOXES:
            quads += model_box(outer, uv, low, size)
    return quads


def preview(path: Path) -> None:
    """A row for each suit: front, back, back with backpack on Java and on Bedrock, and the icons."""
    cell, scale, size = 230, 5.6, 5
    lines = []
    for suit in MATERIALS:
        views = [(False, False, 200), (False, False, 20), (True, False, 200), (True, False, 20), (True, True, 20), (True, True, 60)]
        images = [
            render(figure(suit, bag, shape), cell, cell, scale, yaw, 12, (0, 16, 0)) for bag, shape, yaw in views
        ]
        strip = [[BACKGROUND] * (6 * 16 * size) for _ in range(cell)]
        for index, (_, _, piece, bag) in enumerate(entry for entry in items() if entry[1] == suit):
            for y, row in enumerate(icon(suit, piece, bag)):
                for x, pixel in enumerate(row):
                    for offset in range(size * size):
                        if pixel[3]:
                            strip[70 + y * size + offset // size][index * 18 * size + x * size + offset % size] = pixel
        for y in range(cell):
            lines.append(
                [tuple(map(int, p)) if p[3] else BACKGROUND for image in images for p in image[y]] + strip[y]
            )
    write_png(path, lines)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--preview"]:
        preview(Path(sys.argv[2]))
    else:
        java()
        bedrock()
        print("Space suits generated.")
