#!/usr/bin/env python3
"""
Generates the combat suits of the plugin: massive plates and a narrow visor, from leather, chain mail, copper, iron,
diamond and netherite armor. ``combat_suit_design.py`` draws them. Accents and visor have the color of the player.

Like the space suits (``generate_suit.py``): the plugin gives a part the item model ``cyberente:combat_<material>_<piece>`` and
the equipment asset ``cyberente:combat_<material>``, with ``_backpack`` at the end if there is one, but only for players with
this pack. Java colors the gray layer with ``minecraft:dyed_color``. Bedrock cannot do that for custom items, so there every
color is an item of its own, chosen by the name of the dye in ``custom_model_data``; without one it is orange.

Also draws the pale pictures of suit parts and modules for empty slots of the suit bench (Java only, the bench is a list
on Bedrock): ``cyberente:empty_<name>``.

Run from the repo root after ``generate:suit`` and ``generate:suit-modules``: ``python3 -I scripts/generate_combat_suit.py &&
pnpm format``. ``--preview <file>`` only draws a picture. No dependencies besides the standard library.
"""

import json
import sys
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from car_render import render  # noqa: E402
from combat_suit_design import CLEAR, LEVELS, S, dyed, icon, inner_layer, outer_layer  # noqa: E402
from generate_suit import (  # noqa: E402
    BACKPACK,
    BAG,
    BOXES,
    COLORS,
    HEIGHT,
    PIECES,
    STRAPS,
    WIDTH,
    blank,
    box,
    model_box,
    write_json,
    write_png,
)
from generate_suit_modules import SYMBOLS  # noqa: E402
from generate_suit_modules import icon as module_icon  # noqa: E402

PREFIX = "combat_"
ACCENT = "_accent"
EMPTY = "empty_"
UNDYED = "orange"

# Base item and armor points of the pieces (Bedrock shows them itself)
ARMOR = {
    "leather": ("leather", (1, 3, 2, 1)),
    "chain": ("chainmail", (2, 5, 4, 1)),
    "copper": ("copper", (2, 4, 3, 1)),
    "iron": ("iron", (2, 6, 5, 2)),
    "diamond": ("diamond", (3, 8, 6, 3)),
    "netherite": ("netherite", (3, 8, 6, 3)),
}

# The dyes of the game, as the plugin puts them into dyed_color (org.bukkit.DyeColor)
DYES = {
    "white": (0xF9, 0xFF, 0xFE),
    "orange": (0xF9, 0x80, 0x1D),
    "magenta": (0xC7, 0x4E, 0xBD),
    "light_blue": (0x3A, 0xB3, 0xDA),
    "yellow": (0xFE, 0xD8, 0x3D),
    "lime": (0x80, 0xC7, 0x1F),
    "pink": (0xF3, 0x8B, 0xAA),
    "gray": (0x47, 0x4F, 0x52),
    "light_gray": (0x9D, 0x9D, 0x97),
    "cyan": (0x16, 0x9C, 0x9C),
    "purple": (0x89, 0x32, 0xB8),
    "blue": (0x3C, 0x44, 0xAA),
    "brown": (0x83, 0x54, 0x32),
    "green": (0x5E, 0x7C, 0x16),
    "red": (0xB0, 0x2E, 0x26),
    "black": (0x1D, 0x1D, 0x21),
}

# ---------------------------------------------------------------- Sheets


def over(base: list, accent: list, small: list) -> tuple:
    """Lays a picture in the resolution of the game over both sheets."""
    base, accent = [row[:] for row in base], [row[:] for row in accent]
    for y, row in enumerate(base):
        for x in range(len(row)):
            pixel = small[y // S][x // S]
            if pixel[3]:
                row[x], accent[y][x] = pixel, CLEAR
    return base, accent


@cache
def outer(material: str, bag: str = "") -> tuple:
    """Helmet, chestplate and boots. ``bag``: empty, "java" (painted on the back) or "bedrock" (boxes)."""
    sheet = outer_layer(material)
    if not bag:
        return sheet.base, sheet.accent
    small, colors = blank(WIDTH, HEIGHT), COLORS | {"o": COLORS["m"]}
    box(small, colors, 16, 16, (8, 12, 4), BAG if bag == "java" else STRAPS)
    if bag == "bedrock":
        for _, size, (u, v), faces in BOXES:
            box(small, colors, u, v, size, faces)
    return over(sheet.base, sheet.accent, small)


@cache
def inner(material: str) -> tuple:
    sheet = inner_layer(material)
    return sheet.base, sheet.accent


def items():
    """Every item: its name, material, piece and whether it has a backpack."""
    for material in LEVELS:
        for piece in PIECES:
            yield f"{PREFIX}{material}_{piece}", material, piece, False
        yield f"{PREFIX}{material}_chestplate{BACKPACK}", material, "chestplate", True


def pale(picture: list) -> list:
    """Only a gray hint of it, like in the slots of a smithing table."""

    def pixel(p: tuple) -> tuple:
        if not p[3]:
            return CLEAR
        gray = (p[0] * 3 + p[1] * 6 + p[2]) // 10
        return (*[0x50 + gray // 3] * 3, 0x8C)

    return [[pixel(p) for p in row] for row in picture]


# ---------------------------------------------------------------- Java


def argb(dye: tuple) -> int:
    """A color as the signed number the game wants."""
    return (0xFF << 24 | dye[0] << 16 | dye[1] << 8 | dye[2]) - (1 << 32)


def java() -> None:
    assets = ROOT / "java/assets/cyberente"
    worn = assets / "textures/entity/equipment"
    undyed = argb(DYES[UNDYED])

    def layers(name: str) -> list:
        return [
            {"texture": f"cyberente:{name}"},
            {"texture": f"cyberente:{name}{ACCENT}", "dyeable": {"color_when_undyed": undyed}},
        ]

    def sheets(folder: Path, name: str, pictures: tuple) -> None:
        for end, picture in zip(("", ACCENT), pictures, strict=True):
            write_png(folder / f"{name}{end}.png", picture)

    for material in LEVELS:
        name = PREFIX + material
        for end, bag in (("", ""), (BACKPACK, "java")):
            sheets(worn / "humanoid", name + end, outer(material, bag))
            write_json(
                assets / f"equipment/{name}{end}.json",
                {"layers": {"humanoid": layers(name + end), "humanoid_leggings": layers(name)}},
            )
        sheets(worn / "humanoid_leggings", name, inner(material))
    for item, material, piece, has_backpack in items():
        tints = [{"type": "minecraft:constant", "value": -1}, {"type": "minecraft:dye", "default": undyed}]
        model = {"type": "minecraft:model", "model": f"cyberente:item/{item}", "tints": tints}
        write_json(assets / f"items/{item}.json", {"model": model})
        textures = {"layer0": f"cyberente:item/{item}", "layer1": f"cyberente:item/{item}{ACCENT}"}
        write_json(assets / f"models/item/{item}.json", {"parent": "minecraft:item/generated", "textures": textures})
        sheets(assets / "textures/item", item, icon(material, piece, has_backpack))
    empty_slots(assets)


def empty_slots(assets: Path) -> None:
    pictures = {f"suit_{piece}": dyed(*icon("iron", piece), DYES["white"]) for piece in PIECES}
    pictures |= {f"suit_module_{module}": module_icon(module) for module in SYMBOLS}
    for name, picture in pictures.items():
        name = EMPTY + name
        write_json(
            assets / f"items/{name}.json", {"model": {"type": "minecraft:model", "model": f"cyberente:item/{name}"}}
        )
        write_json(
            assets / f"models/item/{name}.json",
            {"parent": "minecraft:item/generated", "textures": {"layer0": f"cyberente:item/{name}"}},
        )
        write_png(assets / f"textures/item/{name}.png", pale(picture))


# ---------------------------------------------------------------- Bedrock


def attachable(item: str, piece: str, texture: str, has_backpack: bool) -> dict:
    """Material, render controller and mostly the geometry are those of Bedrock's own armor."""
    geometry = f"geometry.cyberente.suit{BACKPACK}" if has_backpack else f"geometry.humanoid.armor.{piece}"
    description = {
        "identifier": f"cyberente:{item}",
        "materials": {"default": "armor", "enchanted": "armor_enchanted"},
        "textures": {"default": f"textures/entity/{texture}", "enchanted": "textures/misc/enchanted_actor_glint"},
        "geometry": {"default": geometry},
        "scripts": {"parent_setup": f"variable.{PIECES[piece]}_layer_visible = 0.0;"},
        "render_controllers": ["controller.render.armor"],
    }
    return {"format_version": "1.10.0", "minecraft:attachable": {"description": description}}


def bedrock() -> None:
    folder = ROOT / "bedrock"
    for old in folder.glob(f"attachables/cyberente.{PREFIX}*.json"):
        old.unlink()
    icons_path, mappings_path = folder / "textures/item_texture.json", ROOT / "geysermc/geyser_mappings.json"
    icons = json.loads(icons_path.read_text(encoding="utf-8"))
    mappings = json.loads(mappings_path.read_text(encoding="utf-8"))
    for base, entries in mappings["items"].items():
        mappings["items"][base] = [e for e in entries if not e["model"].startswith(f"cyberente:{PREFIX}")]
    for material in LEVELS:
        name = PREFIX + material
        sheets = {"": outer(material), "_leggings": inner(material), BACKPACK: outer(material, "bedrock")}
        for end, sheet in sheets.items():
            for color, dye in DYES.items():
                write_png(folder / f"textures/entity/{name}{end}_{color}.png", dyed(*sheet, dye))
    for item, material, piece, has_backpack in items():
        base, armor = ARMOR[material]
        write_png(folder / f"textures/item/{item}.png", dyed(*icon(material, piece, has_backpack), DYES[UNDYED]))
        icons["texture_data"][f"cyberente.{item}"] = {"textures": f"textures/item/{item}"}
        end = BACKPACK if has_backpack else "_leggings" if piece == "leggings" else ""
        options = {
            "icon": f"cyberente.{item}",
            "allow_offhand": False,
            "protection_value": armor[list(PIECES).index(piece)],
        }
        for color in (None, *(color for color in DYES if color != UNDYED)):
            own = f"{item}_{color}" if color else item
            texture = f"{PREFIX}{material}{end}_{color or UNDYED}"
            write_json(folder / f"attachables/cyberente.{own}.json", attachable(own, piece, texture, has_backpack))
            entry = {"bedrock_identifier": f"cyberente:{own}", "model": f"cyberente:{item}", "type": "definition"}
            if color:
                entry["predicate"] = {"type": "match", "property": "custom_model_data", "value": color}
            entry["bedrock_options"] = options
            mappings["items"].setdefault(f"minecraft:{base}_{piece}", []).append(entry)
    write_json(icons_path, icons)
    write_json(mappings_path, mappings)


# ---------------------------------------------------------------- Preview

BACKGROUND = (0x4B, 0x50, 0x5C, 255)
SHOWN = ("orange", "red", "light_blue", "lime", "yellow", "purple")


def figure(material: str, color: str, bag: str) -> list:
    dye = DYES[color]
    body, plain, legs = dyed(*outer(material, bag), dye), dyed(*outer(material), dye), dyed(*inner(material), dye)
    quads = model_box(plain, (0, 0), (-4, 24, -4), (8, 8, 8), 1, scale=S)
    quads += model_box(legs, (16, 16), (-4, 12, -2), (8, 12, 4), 0.5, scale=S)
    quads += model_box(body, (16, 16), (-4, 12, -2), (8, 12, 4), 1, scale=S)
    for x, is_left in ((-8, True), (4, False)):
        quads += model_box(body, (40, 16), (x, 12, -2), (4, 12, 4), 1, is_left, S)
    for x, is_left in ((-4, True), (0, False)):
        quads += model_box(legs, (0, 16), (x, 0, -2), (4, 12, 4), 0.5, is_left, S)
        quads += model_box(plain, (0, 16), (x, 0, -2), (4, 12, 4), 1, is_left, S)
    if bag == "bedrock":
        for low, size, uv, _ in BOXES:
            quads += model_box(body, uv, low, size, scale=S)
    return quads


def preview(path: Path) -> None:
    """A row for each material: front and back, with the backpack on Java and Bedrock, another color, the icons."""
    cell, size, lines = 260, 5, []
    for material, color in zip(LEVELS, SHOWN, strict=True):
        views = [("orange", "", 200), ("orange", "", 20), ("orange", "java", 20), ("orange", "bedrock", 40)]
        views += [(color if color != "orange" else "white", "", 160)]
        images = [render(figure(material, c, bag), cell, cell, 6.6, yaw, 12, (0, 16, 0)) for c, bag, yaw in views]
        strip = [[BACKGROUND] * (5 * 18 * size) for _ in range(cell)]
        for index, (_, _, piece, bag) in enumerate(entry for entry in items() if entry[1] == material):
            for y, row in enumerate(dyed(*icon(material, piece, bag), DYES["orange"])):
                for x, pixel in enumerate(row):
                    for offset in range(size * size if pixel[3] else 0):
                        strip[90 + y * size + offset // size][(index * 18 + x) * size + offset % size] = pixel
        for y in range(cell):
            shown = [tuple(map(int, p)) if p[3] else BACKGROUND for image in images for p in image[y]]
            lines.append(shown + strip[y])
    write_png(path, lines)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--preview"]:
        preview(Path(sys.argv[2]))
    else:
        java()
        bedrock()
        print("Combat suits generated.")
