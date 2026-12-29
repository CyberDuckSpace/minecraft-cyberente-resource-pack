#!/usr/bin/env python3
"""
Generates the things for fights: energy blade, energy shield, space ration and med kit.

Each one is a normal item (iron sword, shield, steak, golden apple) with ``cyberente:<id>`` in ``custom_model_data``; without
the pack players see that item. Java draws the energy shield in 3D like the normal one and moves it the same way while it
blocks. Bedrock shows all four as flat icons.

Run from the main folder: ``pnpm run generate:combat && pnpm run generate:menu-pictures && pnpm format``.
Preview of the finished files: ``python3 -I scripts/generate_combat.py --preview images/combat.png``.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import generate_ships as ships  # noqa: E402
from car_render import cuboid, read_png, render, shrink  # noqa: E402
from generate_ufo import mix, noise, shade, write_json, write_png  # noqa: E402

COLORS = {
    ".": (0, 0, 0, 0),
    "o": (0x18, 0x1C, 0x28, 255),
    "d": (0x3A, 0x41, 0x52, 255),
    "D": (0x55, 0x5E, 0x73, 255),
    "h": (0xB4, 0xBC, 0xC8, 255),
    "H": (0xE4, 0xE9, 0xEE, 255),
    "b": (0x12, 0x6C, 0x9A, 255),
    "c": (0x1F, 0xA8, 0xC8, 255),
    "C": (0x4F, 0xE3, 0xFF, 255),
    "W": (0xDC, 0xFB, 0xFF, 255),
    "y": (0xE8, 0xB9, 0x24, 255),
    "r": (0x9E, 0x1C, 0x24, 255),
    "R": (0xE0, 0x36, 0x3C, 255),
    "m": (0x6E, 0x38, 0x22, 255),
    "M": (0xA8, 0x5C, 0x36, 255),
}

# The light comes out of the grip, up to the right like every tool
BLADE = [
    ".............ccc",
    "............cCWc",
    "...........cCWCc",
    "..........cCWCc.",
    ".........cCWCc..",
    "........cCWCc...",
    ".......cCWCc....",
    "......cCWCc.....",
    ".oo..cCWCc......",
    ".oDocCWCc.......",
    "..oDhCCc........",
    "...ohDho........",
    "...oyohDo.......",
    "..oDo.oDDo......",
    ".oDo...ooo......",
    ".oo.............",
]

# Dark frame, a field of light with a bright middle
SHIELD = [
    "................",
    "...oooooooooo...",
    "..oHhhhhhhhhDo..",
    "..ohcCCCCCCbDo..",
    "..ohCcccWcccDo..",
    "..ohCccWWWccDo..",
    "..ohCcWWCWWcDo..",
    "..ohCcccWcccDo..",
    "..ohCcccWcccDo..",
    "..ohCcccCcccDo..",
    "..oDbCcccccbDo..",
    "...oDbCcccbDo...",
    "....oDbCcbDo....",
    ".....oDDDDo.....",
    "......oooo......",
    "................",
]

# A silver bag with a steak on its label
RATION = [
    "................",
    "...oooooooooo...",
    "..oHhHhHhHhHho..",
    "..ohDhDhDhDhDo..",
    "...ohhhhhhhho...",
    "...oHHHHHHHho...",
    "...oHccccccho...",
    "...oHcmmmcCho...",
    "...oHmMMMmcho...",
    "...oHmMWMmcho...",
    "...oHcmmmmcho...",
    "...oHccccccho...",
    "...oHHHHHHhho...",
    "..oHhDhDhDhDho..",
    "...oooooooooo...",
    "................",
]

MED_KIT = [
    "................",
    ".....oooooo.....",
    ".....oDooDo.....",
    ".oooooooooooooo.",
    ".oHHHHHHHHHHHho.",
    ".oHHHHHRRHHHHho.",
    ".oHHHHHRRHHHHho.",
    ".oHHHRRRRRRHHho.",
    ".oHHHRRRRRRHHho.",
    ".oHHHHHRRHHHHho.",
    ".odyddddddddydo.",
    ".oHyHHHRRHHHyho.",
    ".oHHHHHHHHHHHho.",
    ".ohhhhhhhhhhhho.",
    ".oooooooooooooo.",
    "................",
]

ICONS = {"energy_blade": BLADE, "energy_shield": SHIELD, "space_ration": RATION, "med_kit": MED_KIT}
ITEMS = {"energy_blade": "iron_sword", "energy_shield": "shield", "space_ration": "cooked_beef", "med_kit": "golden_apple"}
SWORD, BIG = "energy_blade", "energy_shield"

# ---------------------------------------------------------------- Icons


def icons() -> None:
    for name, icon in ICONS.items():
        if {len(row) for row in icon} != {16} or len(icon) != 16:
            raise ValueError(f"The icon {name} is not 16×16")
        picture = [[COLORS[c] for c in row] for row in icon]
        write_png(ROOT / f"bedrock/textures/item/{name}.png", picture)
        # The one of Java is in 3D
        if name != BIG:
            write_png(ROOT / f"java/assets/cyberente/textures/item/{name}.png", picture)


# ---------------------------------------------------------------- The shield of Java

# Texture 64×64: front and back of the plate next to each other, below them the plain colour of edges and handle
SIZE = 64
PLATE = (24, 44)
EDGE = (0, 48)
DARK = (8, 48)

STEEL = (0x6E, 0x78, 0x8C)
FIELD = (0x1F, 0xA8, 0xC8)
LIGHT = (0xDC, 0xFB, 0xFF)


def front(x: int, y: int) -> tuple:
    """A steel frame with bolts around a field of light in small cells."""
    width, height = PLATE
    edge = min(x, y, width - 1 - x, height - 1 - y)
    if edge == 0:
        return shade(STEEL, 0.55)
    if edge < 3:
        bolt = edge == 1 and (y % 10 == 5 or (x in (6, width - 7) and y < 3) or (x in (6, width - 7) and y > height - 4))
        return shade(STEEL, 1.5 if bolt else 1.05 + 0.1 * noise(x, y, 3) - 0.15 * (edge == 2))
    if edge == 3:
        return shade(FIELD, 0.5)
    middle_x, middle_y = (width - 1) / 2, (height - 1) / 2
    glow = max(0.0, 1 - (((x - middle_x) / 10) ** 2 + ((y - middle_y) / 19) ** 2) ** 0.5)
    row = y // 5
    line = y % 5 == 0 or (x + 3 * (row % 2)) % 6 == 0
    return shade(mix(FIELD, LIGHT, min(1, 0.75 * glow + 0.3 * line)), 0.9 + 0.1 * noise(x, y, 5))


def back(x: int, y: int) -> tuple:
    width, height = PLATE
    if min(x, y, width - 1 - x, height - 1 - y) < 2:
        return shade(STEEL, 0.6)
    strut = abs(x - width / 2 + 0.5) < 3 or abs(y - height / 2 + 0.5) < 3
    lamp = strut and y in (8, 9) and abs(x - width / 2 + 0.5) < 1
    return shade(FIELD, 1.3) if lamp else shade(STEEL, 0.85 if strut else 0.5 + 0.08 * noise(x, y, 9))


def shield_texture() -> list:
    rows = [[(0, 0, 0, 0)] * SIZE for _ in range(SIZE)]
    for y in range(PLATE[1]):
        for x in range(PLATE[0]):
            rows[y][x] = (*front(x, y)[:3], 255)
            rows[y][x + PLATE[0]] = (*back(x, y)[:3], 255)
    for y in range(8):
        for x in range(8):
            rows[EDGE[1] + y][EDGE[0] + x] = (*shade(STEEL, 0.8 + 0.1 * noise(x, y, 1))[:3], 255)
            rows[DARK[1] + y][DARK[0] + x] = (*shade(STEEL, 0.4 + 0.1 * noise(x, y, 2))[:3], 255)
    return rows


def faces(sides: dict) -> dict:
    return {side: {"uv": [v * 16 / SIZE for v in uv], "texture": "#shield"} for side, uv in sides.items()}


def plain(place: tuple) -> dict:
    x, y = place
    return {side: [x, y, x + 8, y + 8] for side in ("north", "south", "east", "west", "up", "down")}


def shield_model() -> None:
    """At the same place as the normal shield, whose position in the hand it takes over."""
    width, height = PLATE
    plate = plain(EDGE) | {"south": [0, 0, width, height], "north": [width, 0, 2 * width, height]}
    elements = [
        {"from": [-6, -11, 1], "to": [6, 11, 2], "faces": faces(plate)},
        {"from": [-1, -3, -5], "to": [1, 3, 1], "faces": faces(plain(DARK))},
    ]
    for name, parent in ((BIG, "shield"), (f"{BIG}_blocking", "shield_blocking")):
        write_json(
            ROOT / f"java/assets/cyberente/models/item/{name}.json",
            {
                "parent": f"minecraft:item/{parent}",
                "textures": {"shield": f"cyberente:item/{BIG}", "particle": "#shield"},
                "elements": elements,
            },
        )
    write_png(ROOT / f"java/assets/cyberente/textures/item/{BIG}.png", shield_texture())


# ---------------------------------------------------------------- Java


def simple(name: str) -> dict:
    return {"type": "minecraft:model", "model": name}


def blocking(on_false: dict, on_true: dict) -> dict:
    return {
        "type": "minecraft:condition",
        "property": "minecraft:using_item",
        "on_false": on_false,
        "on_true": on_true,
    }


def usual_shield() -> dict:
    """As in Minecraft: the game draws it itself, with its banner. Versions before 26 do not know the turn and need none."""

    def special(base: str) -> dict:
        return {"type": "minecraft:special", "base": base, "model": {"type": "minecraft:shield"}}

    return blocking(special("minecraft:item/shield"), special("minecraft:item/shield_blocking")) | {
        "transformation": {
            "left_rotation": [0, 0, 0, 1],
            "right_rotation": [0, 0, 0, 1],
            "scale": [1, -1, -1],
            "translation": [0, 0, 0],
        }
    }


def java() -> None:
    """Only the items with our name in the custom model data look different."""
    for name, item in ITEMS.items():
        if name == BIG:
            own = blocking(simple(f"cyberente:item/{BIG}"), simple(f"cyberente:item/{BIG}_blocking"))
            usual = usual_shield()
        else:
            own, usual = simple(f"cyberente:item/{name}"), simple(f"minecraft:item/{item}")
            parent = "handheld" if name == SWORD else "generated"
            write_json(
                ROOT / f"java/assets/cyberente/models/item/{name}.json",
                {"parent": f"minecraft:item/{parent}", "textures": {"layer0": f"cyberente:item/{name}"}},
            )
        write_json(
            ROOT / f"java/assets/minecraft/items/{item}.json",
            {
                "model": {
                    "type": "minecraft:select",
                    "property": "minecraft:custom_model_data",
                    "cases": [{"when": f"cyberente:{name}", "model": own}],
                    "fallback": usual,
                }
            },
        )


# ---------------------------------------------------------------- Bedrock


def bedrock() -> None:
    path = ROOT / "bedrock/textures/item_texture.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for name in ITEMS:
        data["texture_data"][f"cyberente.{name}"] = {"textures": f"textures/item/{name}"}
    write_json(path, data)
    path = ROOT / "geysermc/geyser_mappings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for name, item in ITEMS.items():
        data["items"][f"minecraft:{item}"] = [
            {
                "bedrock_identifier": f"cyberente:{name}",
                "model": f"minecraft:{item}",
                "type": "definition",
                "predicate": {"type": "match", "property": "custom_model_data", "value": f"cyberente:{name}"},
                "bedrock_options": {"allow_offhand": True, "display_handheld": name == SWORD},
            }
        ]
    write_json(path, data)


# ---------------------------------------------------------------- Preview of the finished files

PAPER = (0x5C, 0x78, 0x96)


def flat(px) -> tuple:
    return (*(round(PAPER[i] + (px[i] - PAPER[i]) * px[3] / 255) for i in range(3)), 255)


def shield_quads() -> list:
    model = json.loads((ROOT / f"java/assets/cyberente/models/item/{BIG}.json").read_text(encoding="utf-8"))
    image = read_png(ROOT / f"java/assets/cyberente/textures/item/{BIG}.png")
    quads = []
    for element in model["elements"]:
        pictures = {
            side: ships.cut(image, *(v * SIZE / 16 for v in face["uv"])) for side, face in element["faces"].items()
        }
        low, high = ([v / 16 for v in element[key]] for key in ("from", "to"))
        quads += cuboid(tuple(low), tuple(high), pictures, (0, 0, 0), 1, 0)
    return quads


def preview(path: Path) -> None:
    """The four icons, and below them the shield of Java from the front and from behind."""
    size = 14
    images = [read_png(ROOT / f"bedrock/textures/item/{name}.png") for name in ICONS]
    rows = []
    for y in range(16):
        rows += [[flat(px) for image in images for px in image[y] for _ in range(size)]] * size
    half = len(rows[0]) // 2
    views = [
        shrink(render(shield_quads(), 2 * half, 700, 420, yaw=yaw, pitch=12, center=(0, 0, 0)), 2) for yaw in (-30, 150)
    ]
    for lines in zip(*views):
        rows.append([flat(px) for view in lines for px in view])
    write_png(path, rows)


def main() -> None:
    icons()
    shield_model()
    java()
    bedrock()
    print(f"{len(ITEMS)} items for fights generated.")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--preview":
        preview(Path(sys.argv[2]))
    else:
        main()
