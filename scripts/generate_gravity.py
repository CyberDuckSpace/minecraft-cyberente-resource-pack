#!/usr/bin/env python3
"""
Generates the gravity laser, the heavy objects it moves (container, engine and satellite), the laser gun, the laser
SMG, the heavy laser rifle and the mining tools.

In the hand the devices are models (device_design.py) that move and glow, on Java (device_motion.py) and on Bedrock
(device_bedrock.py); in the inventory they are pictures.

All devices are breeze rods with their name, like ``cyberente:gravity_laser``, in ``custom_model_data``; without the pack
players see the rod. Only the drill has the item model of an iron pickaxe, so without the pack it looks like one.
Java players see the objects as item displays (transform ``FIXED``, one block is 16 pixels, the ground is at pixel 0).
Bedrock knows no displays: there an invisible armor stand with its feet on the ground wears the item, and Geyser shows it as
a Bedrock item with an attachable.

Shape and size are those of ``HeavyKind`` in CyberEnte-Space, whose simple boxes players without the pack see. All
coordinates are in blocks: +Z is the front, Y goes up from the ground.

Run from the main folder: ``pnpm run generate:gravity && pnpm format``.
Preview of the finished files: ``python3 -I scripts/generate_gravity.py --preview images/gravity.png``.
"""

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import device_bedrock  # noqa: E402
import generate_ships as ships  # noqa: E402
from car_render import cuboid, render, shrink  # noqa: E402
from generate_ufo import mix, noise, r, shade, write_json, write_png  # noqa: E402
from device_motion import HOLD, DeviceLook  # noqa: E402
from ship_design import both, box, tube  # noqa: E402

LASER = "gravity_laser"
GUN = "laser_gun"
SMG = "laser_smg"
RIFLE = "laser_rifle"
DRILL = "mining_drill"
MINING_LASER = "mining_laser"
LASER_ITEM = "minecraft:breeze_rod"
# What a gun is in a hand; it keeps the look of the rod, see two_hands.py
AIMED_ITEM = "minecraft:crossbow"

# What a device looks like without the pack, if that is not the rod
LOOKS = {DRILL: "minecraft:iron_pickaxe"}

# ---------------------------------------------------------------- Shapes


def corners(role, x, y, z, width, height, depth) -> list:
    return both(box(role, x, y, z, width, height, depth) + box(role, x, y, -z, width, height, depth))


def edges(role, y, outer, thick) -> list:
    """A square frame that lies flat."""
    middle = outer - thick / 2
    return (
        box(role, 0, y, middle, 2 * (outer - thick), thick, thick)
        + box(role, 0, y, -middle, 2 * (outer - thick), thick, thick)
        + both(box(role, middle, y, 0, thick, thick, 2 * (outer - thick)))
    )


CONTAINER = (
    box("cargo", 0, 0.75, 0, 1.46, 1.3, 1.46)
    + box("cargo_band", 0, 0.98, 0, 1.5, 0.24, 1.5)
    + corners("dark", 0.72, 0.75, 0.72, 0.16, 1.18, 0.16)
    + corners("yellow_paint", 0.71, 0.08, 0.71, 0.18, 0.16, 0.18)
    + corners("yellow_paint", 0.71, 1.42, 0.71, 0.18, 0.16, 0.18)
    + edges("dark", 0.08, 0.78, 0.13)
    + edges("dark", 1.42, 0.78, 0.13)
    # The doors in the front: a gap and four bars with handles
    + box("dark", 0, 0.75, 0.75, 0.05, 1.18, 0.02)
    + both(box("trim", 0.16, 0.75, 0.765, 0.05, 1.18, 0.05) + box("trim", 0.44, 0.75, 0.765, 0.05, 1.18, 0.05))
    + both(box("signal", 0.3, 0.6, 0.78, 0.24, 0.05, 0.03))
    # Behind: what is in it is dangerous
    + box("stripes", 0, 0.4, -0.76, 1.1, 0.22, 0.03)
    + box("vent", 0.36, 0.72, -0.745, 0.42, 0.22, 0.03)
    + both(box("vent", 0.745, 0.42, 0, 0.03, 0.26, 0.6))
    + box("cyan", 0.5, 1.44, 0, 0.14, 0.1, 0.14)
)

ENGINE = (
    # The cradle it is moved on
    both(box("yellow_paint", 0.62, 0.09, 0, 0.18, 0.18, 1.86))
    + box("dark", 0, 0.12, 0.58, 1.5, 0.16, 0.22)
    + box("dark", 0, 0.12, -0.4, 1.5, 0.16, 0.22)
    + both(box("trim", 0.5, 0.34, 0.58, 0.14, 0.4, 0.2) + box("trim", 0.5, 0.34, -0.4, 0.14, 0.4, 0.2))
    # Hull with rings, the intake in front
    + tube("hull", 0, 0.84, 0.22, 0.54, 0.96)
    + tube("signal", 0, 0.84, 0.34, 0.565, 0.12)
    + tube("trim", 0, 0.84, 0.7, 0.6, 0.14)
    + tube("dark", 0, 0.84, 0.84, 0.46, 0.2)
    + tube("vent", 0, 0.84, 0.95, 0.3, 0.06)
    # The nozzle gets wider and glows inside
    + tube("trim", 0, 0.84, -0.3, 0.6, 0.12)
    + tube("dark", 0, 0.84, -0.46, 0.44, 0.24)
    + tube("nozzle", 0, 0.84, -0.66, 0.58, 0.2)
    + tube("nozzle", 0, 0.84, -0.86, 0.7, 0.22)
    + tube("orange", 0, 0.84, -0.94, 0.54, 0.09)
    # Pipes and a pump
    + both(box("copper", 0.58, 0.98, 0.2, 0.09, 0.09, 0.9) + box("copper", 0.56, 0.7, 0.2, 0.09, 0.09, 0.9))
    + box("white", 0, 1.43, 0.1, 0.44, 0.16, 0.42)
    + box("copper", 0.12, 1.44, -0.22, 0.1, 0.1, 0.3)
    + box("cyan", -0.1, 1.51, 0.16, 0.12, 0.04, 0.12)
)

SATELLITE = (
    # Adapter and body in gold foil
    box("dark", 0, 0.05, 0, 0.8, 0.1, 0.8)
    + box("trim", 0, 0.2, 0, 0.6, 0.22, 0.6)
    + box("foil", 0, 0.83, 0, 0.98, 1.06, 0.98)
    + corners("trim", 0.48, 0.83, 0.48, 0.09, 1.08, 0.09)
    + edges("trim", 0.33, 0.54, 0.08)
    + edges("trim", 1.34, 0.54, 0.08)
    # Folded solar panels on both sides
    + both(box("dark", 0.55, 0.85, 0, 0.12, 0.12, 0.2) + box("trim", 0.61, 0.85, 0, 0.06, 0.94, 0.12))
    + both(box("trim", 0.95, 0.85, 0, 0.7, 1.02, 0.05) + box("solar", 0.95, 0.85, 0, 0.62, 0.94, 0.08))
    # The dish looks up, its receiver on three legs
    + box("dark", 0, 1.42, 0, 0.26, 0.12, 0.26)
    + box("white", 0, 1.5, 0, 0.62, 0.06, 0.62)
    + edges("white", 1.56, 0.42, 0.13)
    + edges("white", 1.64, 0.5, 0.1)
    + box("trim", 0, 1.68, 0, 0.05, 0.3, 0.05)
    + box("signal", 0, 1.84, 0, 0.12, 0.1, 0.12)
    # Instruments in front, thruster behind
    + box("dark", 0, 0.95, 0.52, 0.36, 0.36, 0.1)
    + box("blue", 0, 0.95, 0.575, 0.22, 0.22, 0.03)
    + box("white", 0.28, 0.56, 0.51, 0.16, 0.16, 0.06)
    + box("red", -0.3, 1.2, 0.505, 0.08, 0.08, 0.04)
    + box("green", 0.3, 1.2, 0.505, 0.08, 0.08, 0.04)
    + tube("nozzle", 0, 0.72, -0.54, 0.15, 0.14)
    + box("vent", 0, 1.1, -0.5, 0.5, 0.2, 0.03)
)

OBJECTS = {"container": CONTAINER, "engine": ENGINE, "satellite": SATELLITE}

# ---------------------------------------------------------------- Textures

ORANGE = (0xE0, 0x7A, 0x1F)
CARGO = (0xDD, 0xE2, 0xE8)
COPPER = (0xC0, 0x6C, 0x4A)
NOZZLE = (0x5B, 0x56, 0x5A)
GOLD = (0xE3, 0xA9, 0x2C)
SOLAR = (0x1D, 0x35, 0x7E)


def pixel(role: str, x: int, y: int, width: int, height: int, side: str) -> tuple:
    if role in ("cargo", "cargo_band"):
        return shade(CARGO if role == "cargo" else ORANGE, ships.corrugated(x, y, width, height, side))
    if role == "copper":
        return shade(COPPER, (1.25, 1.0, 0.75)[min(2, 3 * y // max(1, height))] + 0.06 * noise(x, y, 4))
    if role == "nozzle":
        hot = max(0.0, 1 - x / max(1, width - 1)) if side == "side" else 0.4
        return shade(mix(NOZZLE, (0x8A, 0x5A, 0x3C), 0.5 * hot), 0.84 + 0.2 * (y % 3 == 0) + 0.08 * noise(x, y, 6))
    if role == "foil":
        # Crumpled: small areas that catch the light in their own way
        fold = noise((x + y // 2) // 3, (y + x // 3) // 3, 11)
        crease = 0.22 if (x * 2 + y * 3) % 11 == 0 else 0
        return shade(mix(GOLD, (0xFF, 0xE6, 0x9A), 0.55 * fold), 0.76 + 0.32 * fold - crease)
    if role == "solar":
        if x % 5 == 4 or y % 5 == 4:
            return shade((0x9D, 0xB2, 0xD8), 0.9)
        return shade(mix(SOLAR, (0x4E, 0x86, 0xE8), 0.35 * (1 - y / max(1, height)) + 0.25 * ((x + y) % 7 == 0)), 1.0)
    return ships.pixel(role, x, y, width, height, side)


# ---------------------------------------------------------------- Java


def java_object(name: str, parts, atlas, paint=pixel) -> None:
    write_json(
        ROOT / f"java/assets/cyberente/models/item/{name}.json",
        {
            "textures": {"ship": f"cyberente:item/{name}", "particle": "#ship"},
            "elements": [ships.java_element(part, atlas, 16, 0) for part in parts],
            "display": {
                "gui": {"rotation": [30, 225, 0], "scale": [0.45, 0.45, 0.45]},
                "ground": {"translation": [0, 2, 0], "scale": [0.4, 0.4, 0.4]},
                # Item display in the plugin: 16 pixels are one block
                "fixed": {"scale": [1, 1, 1]},
                "thirdperson_righthand": {"scale": [0.4, 0.4, 0.4]},
                "thirdperson_lefthand": {"scale": [0.4, 0.4, 0.4]},
                "firstperson_righthand": {"rotation": [0, 45, 0], "scale": [0.4, 0.4, 0.4]},
                "firstperson_lefthand": {"rotation": [0, 225, 0], "scale": [0.4, 0.4, 0.4]},
            },
        },
    )
    write_json(
        ROOT / f"java/assets/cyberente/items/{name}.json",
        {"model": {"type": "minecraft:model", "model": f"cyberente:item/{name}"}},
    )
    write_png(ROOT / f"java/assets/cyberente/textures/item/{name}.png", atlas.image(paint=paint))


# Devices are drawn twice as large as they are held, see device_design.py
DEVICE_SCALE = 0.5

# Models only reach 1.5 blocks from their middle, the rifle is longer in front of the hand: all devices are this far behind it
DEVICE_BACK = 0.3

DEVICE_DISPLAY = {
    **{view: {**hold, "scale": [scale] * 3} for (view, hold), scale in zip(HOLD.items(), (0.45, DEVICE_SCALE))},
    "ground": {"translation": [0, 2, 0], "scale": [0.35] * 3},
    # Seen from the left side in an item frame
    "fixed": {"rotation": [0, 90, 0], "scale": [DEVICE_SCALE] * 3},
    "head": {"translation": [0, 13, 7], "scale": [DEVICE_SCALE] * 3},
}

JAVA_ITEMS = ROOT / "java/assets/cyberente/models/item"
JAVA_TEXTURES = ROOT / "java/assets/cyberente/textures/item"


def held(name: str) -> str:
    """The model in the hand; the one with the plain name is the picture in the inventory."""
    return f"{name}_held"


def java_device(name: str) -> dict:
    """:return: which model is shown in the hand"""
    look = DeviceLook(name, DEVICE_BACK, DEVICE_DISPLAY)
    look.build()
    for file, model in look.models.items():
        write_json(JAVA_ITEMS / f"{file}.json", model)
    for file, texture in look.textures.items():
        write_png(JAVA_TEXTURES / f"{file}.png", texture.rows())
        if meta := texture.meta():
            write_json(JAVA_TEXTURES / f"{file}.png.mcmeta", meta)
    print(f"{held(name)}: {len(look.models)} models, {len(look.textures)} textures")
    return look.held


def device_model(name: str, in_hand: dict) -> dict:
    return {
        "type": "minecraft:select",
        "property": "minecraft:display_context",
        "cases": [{"when": "gui", "model": {"type": "minecraft:model", "model": f"cyberente:item/{name}"}}],
        "fallback": in_hand,
    }


def java_tools() -> None:
    """The items whose custom model data names a device; all others stay as they are."""
    for folder in (JAVA_ITEMS, JAVA_TEXTURES):
        shutil.rmtree(folder / "device", ignore_errors=True)
    in_hand = {}
    for name in TOOLS:
        in_hand[name] = java_device(name)
        write_json(
            ROOT / f"java/assets/cyberente/models/item/{name}.json",
            {"parent": "minecraft:item/generated", "textures": {"layer0": f"cyberente:item/{name}"}},
        )
    for item in dict.fromkeys([LASER_ITEM, *LOOKS.values()]):
        plain = item.removeprefix("minecraft:")
        # Every shot changes the battery in the description and uses a crossbow (two_hands.py): the hand would go down and up.
        # Pickaxes stay as they are
        still = {"hand_animation_on_swap": False, "swap_animation_scale": 0} if item == LASER_ITEM else {}
        write_json(
            ROOT / f"java/assets/minecraft/items/{plain}.json",
            {
                **still,
                "model": {
                    "type": "minecraft:select",
                    "property": "minecraft:custom_model_data",
                    "cases": [
                        {
                            "when": f"cyberente:{name}",
                            "model": device_model(name, in_hand[name]),
                        }
                        for name in TOOLS
                        if LOOKS.get(name, LASER_ITEM) == item
                    ],
                    "fallback": {"type": "minecraft:model", "model": f"minecraft:item/{plain}"},
                }
            },
        )


# ---------------------------------------------------------------- Bedrock


def bedrock_geometry(name: str, parts, atlas, paint=pixel) -> None:
    write_json(
        ROOT / f"bedrock/models/entity/geometry.cyberente.{name}.geo.json",
        {
            "format_version": "1.16.0",
            "minecraft:geometry": [
                {
                    "description": {
                        "identifier": f"geometry.cyberente.{name}",
                        "texture_width": atlas.size,
                        "texture_height": atlas.size,
                        "visible_bounds_width": 4,
                        "visible_bounds_height": 3,
                        "visible_bounds_offset": [0, 1, 0],
                    },
                    "bones": [
                        {
                            "name": "heavy",
                            "binding": "c.item_slot == 'head' ? 'head' : q.item_slot_to_bone_name(c.item_slot)",
                            "pivot": [0, 0, 0],
                            # The origin are the feet of the armor stand, like the laser head
                            "cubes": [ships.bedrock_cube(part, atlas) for part in parts],
                        }
                    ],
                }
            ],
        },
    )
    write_png(ROOT / f"bedrock/textures/entity/{name}.png", atlas.image(paint=paint))


def bedrock_attachable(name: str) -> None:
    write_json(
        ROOT / f"bedrock/attachables/cyberente.{name}.json",
        {
            "format_version": "1.10.0",
            "minecraft:attachable": {
                "description": {
                    "identifier": f"cyberente:{name}",
                    "materials": {"default": "entity_alphatest_one_sided", "enchanted": "entity_alphatest_glint"},
                    "textures": {
                        "default": f"textures/entity/{name}",
                        "enchanted": "textures/misc/enchanted_item_glint",
                    },
                    "geometry": {"default": f"geometry.cyberente.{name}"},
                    "scripts": {
                        "pre_animation": ["v.head = c.item_slot == 'head' && !c.is_first_person;"],
                        "animate": [{"hide": "!v.head"}],
                    },
                    "animations": {"hide": "animation.cyberente.heavy.hide"},
                    "render_controllers": ["controller.render.cyberente.heavy"],
                }
            },
        },
    )


def bedrock_shared() -> None:
    write_json(
        ROOT / "bedrock/animations/cyberente.heavy.animation.json",
        {
            "format_version": "1.8.0",
            # In the hand or in first person: do not show it
            "animations": {"animation.cyberente.heavy.hide": {"loop": True, "bones": {"heavy": {"scale": 0}}}},
        },
    )
    write_json(
        ROOT / "bedrock/render_controllers/cyberente.heavy.render_controllers.json",
        {
            "format_version": "1.10.0",
            "render_controllers": {
                "controller.render.cyberente.heavy": {
                    "geometry": "Geometry.default",
                    "materials": [{"*": "Material.default"}],
                    "textures": ["Texture.default"],
                }
            },
        },
    )


def item_textures(names) -> None:
    path = ROOT / "bedrock/textures/item_texture.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for name in names:
        data["texture_data"][f"cyberente.{name}"] = {"textures": f"textures/item/{name}"}
    write_json(path, data)


def heavy_mappings(names) -> None:
    """The items that armor stands wear."""
    path = ROOT / "geysermc/geyser_mappings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    paper = data["items"]["minecraft:paper"]
    known = {definition.get("model") for definition in paper}
    for name in names:
        identifier = f"cyberente:{name}"
        if identifier not in known:
            paper.append(
                {
                    "bedrock_identifier": identifier,
                    "model": identifier,
                    "type": "definition",
                    "bedrock_options": {"allow_offhand": False},
                }
            )
    write_json(path, data)


def device_mappings() -> None:
    path = ROOT / "geysermc/geyser_mappings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for item, is_aimed in ((LASER_ITEM, False), (AIMED_ITEM, True)):
        data["items"][item] = [
            {
                "bedrock_identifier": f"cyberente:{name}",
                "model": LOOKS.get(device, LASER_ITEM),
                "type": "definition",
                **device_bedrock.definition(name, device),
            }
            for name, device in device_bedrock.items().items()
            if (name in device_bedrock.AIMED) == is_aimed
        ]
    write_json(path, data)


# ---------------------------------------------------------------- Icons of the devices

LASER_COLORS = {
    ".": (0, 0, 0, 0),
    "o": (0x18, 0x1C, 0x28, 255),
    "d": (0x3A, 0x41, 0x52, 255),
    "D": (0x55, 0x5E, 0x73, 255),
    "h": (0xB4, 0xBC, 0xC8, 255),
    "H": (0xE4, 0xE9, 0xEE, 255),
    "y": (0xE8, 0xB9, 0x24, 255),
    "Y": (0xA8, 0x7E, 0x14, 255),
    "c": (0x1F, 0xA8, 0xC8, 255),
    "C": (0x4F, 0xE3, 0xFF, 255),
    "W": (0xDC, 0xFB, 0xFF, 255),
}

# Points up to the right like every tool: grip, body with a yellow ring, and two prongs that hold the light
LASER_ICON = [
    "...........oo...",
    "..........oHho..",
    ".........oHhoC..",
    "........oHhoCWC.",
    "........ohoCWWCo",
    ".......ooycCWCoh",
    "......oHyYycCohh",
    ".....oHhoyYyohho",
    "....oHhcCoyyhho.",
    "....ohhCcoohho..",
    "....oohhhhhho...",
    "...oDdohhhho....",
    "..oDdo.oooo.....",
    ".oDdo...........",
    ".oddo...........",
    "..oo............",
]


# A pistol: grip and trigger below, a green cell in the body, the barrel with cooling rings and a glowing muzzle
GUN_ICON = [
    "............ooo.",
    "...........oGLGo",
    "..........oHoLLo",
    ".........oHhdoGo",
    "........oHhdhoo.",
    ".......oHodhho..",
    "......oHhdoho...",
    ".....oHgGhho....",
    "....oHgLGho.....",
    "...oHhGghhoo....",
    "..oHhhhhooooo...",
    ".oHhhhhDoo.oo...",
    ".ohhhoDDDooo....",
    "..ooo.oDDDdo....",
    ".......oDDDdo...",
    "........oooo....",
]

# A bit with ridges in a dark chuck, the yellow body with its grip
DRILL_ICON = [
    "..............o.",
    "............ooHo",
    "..........oodho.",
    ".........oHHhdo.",
    ".......ooHdhho..",
    ".....oodHHhdho..",
    "....oDHHdhhho...",
    "....odDHhdhho...",
    "...oyydDhhdo....",
    "..oyyyydDhho....",
    ".odyyyYYdDo.....",
    ".oDdyYYDdo......",
    ".oDDdYYDdo......",
    "..oDdooDdo......",
    "...oo.oDdo......",
    ".......oo.......",
]

# Like the laser gun, but heavier: two claws around the orange light, a window in the white body
MINING_LASER_ICON = [
    "............ooo.",
    "...........oHRwo",
    "..........oHRwRo",
    ".........oHdRRho",
    ".........oHddho.",
    "......ooodhhho..",
    ".....oddHhdoo...",
    "....oHHddho.....",
    "...oHHRhddo.....",
    "..oHHRwhhdo.....",
    ".oHrhRhhho......",
    "oDHhrhhhDdo.....",
    "oDDDhrhDDdo.....",
    ".oDDdhooDdo.....",
    "..oooo.oDdo.....",
    "........oo......",
]

LASER_COLORS |= {
    "g": (0x1E, 0x8C, 0x2A, 255),
    "G": (0x4F, 0xE0, 0x3C, 255),
    "L": (0xD8, 0xFF, 0xC4, 255),
    "r": (0xB8, 0x4A, 0x10, 255),
    "R": (0xFF, 0x8A, 0x1E, 255),
    "w": (0xFF, 0xE2, 0xA8, 255),
}

# Shorter than the rifle: a stock of two rods, the cell in front of the grip, a slotted barrel
SMG_ICON = [
    "................................",
    ".......................ooo......",
    "......................oDLGo.....",
    ".....................oDDLLo.....",
    "....................odDdDdo.....",
    "...................oDddDdo......",
    "..................oHhdDoo.......",
    "............o....oHHhdDo........",
    "...........oGo..oHHhddo.........",
    "...........odoooHHhhdo..........",
    "............ooHHHhhDDoo.........",
    ".............oHHGhdDDggo........",
    "............oHHGhhdDdGLgo.......",
    "...........oHHGhhdDDoGGLgo......",
    "........oo.oHGhhhdDo.oGGLgo.....",
    ".......odooHhhhhdDDo..ogGGLo....",
    "........ooHhhhhdDDo....ogGdo....",
    ".........oHhhhdDDo......odo.....",
    "........oDhhhdDDodo......o......",
    "........oDDhdDDDdDo.............",
    ".......ohoDDdoodDDDo............",
    "......ohodDDo..oDDDdo...........",
    ".....ohohoo.....oDDDdo..........",
    "..oo.hohoo.......oDDDdo.........",
    "..oDoohoo.........oDDDo.........",
    "..oDDooo...........ooo..........",
    "...oDDo.........................",
    "....oDDo........................",
    ".....oDDo.......................",
    "......oo........................",
    "................................",
    "................................",
]

# The big brother of the pistol, with twice as many pixels: stock, scope, a green cell below and a long barrel
RIFLE_ICON = [
    "..........................oo....",
    ".........................oDGo...",
    "........................oDGLLo..",
    ".......................oDDLLGo..",
    ".......................oDDdGdo..",
    ".....................ooHhdddo...",
    "............oo......oddGGDdo....",
    "...........oGGo....ooHddDoo.....",
    "..........oDGGGo..odHGDddo......",
    ".........oDDdGo.oooddGDoo.......",
    "........oDDddo.oHHHhddo.........",
    ".......oDDddddoHHhhDDdo.........",
    "......oDDddoddHHhhhDoo..........",
    ".....oDDddo.oHHhGhhDDo..........",
    "....oDDddo.oHHhGGgDDDo..........",
    "...oDDdddooHHhGLgDDDo...........",
    "...oDdddddHHhGGgDDDGGo..........",
    "....odoodHHhGGgDDDLGGGo.........",
    ".....o.oHHhGLgDDDGLLGGgo........",
    "......oHHhGGgDDDooGLLggo........",
    ".....oDDhhGgDDDo.odGggo.........",
    "....oHDDDhhDDDo.oddogo..........",
    "...oHHhDDDDDDdooddo.o...........",
    "....ohhhDDDDDddddo..............",
    "...oDDhhDDDDDDddo...............",
    "..odDddDDDooDDDddo..............",
    ".oddddddDo..oDDDdo..............",
    "oDDddddoo....oDDo...............",
    ".oDDdddo......oo................",
    "..oDDdddo.......................",
    "...oDDdo........................",
    "....oDo.........................",
]

TOOLS = {
    LASER: LASER_ICON,
    GUN: GUN_ICON,
    SMG: SMG_ICON,
    RIFLE: RIFLE_ICON,
    DRILL: DRILL_ICON,
    MINING_LASER: MINING_LASER_ICON,
}


def tool_icons() -> None:
    for name, icon in TOOLS.items():
        size = 32 if name in (RIFLE, SMG) else 16
        if {len(row) for row in icon} != {size} or len(icon) != size:
            raise ValueError(f"The icon {name} is not {size}×{size}")
        picture = [[LASER_COLORS[c] for c in row] for row in icon]
        write_png(ROOT / f"java/assets/cyberente/textures/item/{name}.png", picture)
        write_png(ROOT / f"bedrock/textures/item/{name}.png", picture)


# ---------------------------------------------------------------- Preview of the finished files


def java_quads(name: str, ground: float = 0) -> list:
    """:param ground: the height in the model that is y = 0, in pixels"""
    from car_render import read_png

    model = ships.read(f"java/assets/cyberente/models/item/{name}.json")
    images = {}
    for key, texture in model["textures"].items():
        if not texture.startswith("#"):
            picture = read_png(ROOT / f"java/assets/cyberente/textures/{texture.removeprefix('cyberente:')}.png")
            # Of an animated one the first frame
            images[f"#{key}"] = picture[: len(picture[0])]

    def blocks(point) -> tuple:
        return ((point[0] - 8) / 16, (point[1] - ground) / 16, (point[2] - 8) / 16)

    quads = []
    for element in model["elements"]:
        faces = {}
        for side, face in element["faces"].items():
            image = images[face["texture"]]
            faces[side] = ships.cut(image, *(v * len(image) / 16 for v in face["uv"]))
        turn = element.get("rotation", {"origin": [8, 8, 8], "axis": "x", "angle": 0})
        quads += cuboid(
            blocks(element["from"]), blocks(element["to"]), faces, blocks(turn["origin"]), "xyz".index(turn["axis"]), turn["angle"]
        )
    return quads


def held_rows(width: int, flat) -> list:
    """The devices from the side, from the front and from behind, as on Java."""
    rows = []
    for name in TOOLS:
        quads = java_quads(held(name), 8)
        scale = 300 if name == RIFLE else 380
        views = [
            shrink(render(quads, 2 * width, 480, scale, yaw=yaw, pitch=pitch, center=(0, 0.2, 0)), 2)
            for yaw, pitch in ((90, 6), (145, 24), (-40, 28))
        ]
        for lines in zip(*views):
            rows.append([flat(px) for view in lines for px in view])
    return rows


def preview(path: Path, quads_of) -> None:
    """Every object from the front, from behind and from the side, below that the devices."""
    paper = (0x5C, 0x78, 0x96)

    def flat(px) -> tuple:
        return (*(round(paper[i] + (px[i] - paper[i]) * px[3] / 255) for i in range(3)), 255)

    rows = []
    for name in OBJECTS:
        quads = quads_of(f"heavy_{name}")
        views = [
            shrink(render(quads, 680, 560, 190, yaw=yaw, pitch=pitch, center=(0, 0.85, 0)), 2)
            for yaw, pitch in ((145, 24), (-35, 28), (90, 6))
        ]
        for lines in zip(*views):
            rows.append([flat(px) for view in lines for px in view])
    if quads_of is java_quads:
        rows += held_rows(len(rows[0]) // 3, flat)
    write_png(path, rows)


def main() -> None:
    names = []
    bedrock_shared()
    for kind, parts in OBJECTS.items():
        name = f"heavy_{kind}"
        names.append(name)
        atlas = ships.Atlas(parts)
        java_object(name, parts, atlas)
        bedrock_geometry(name, parts, atlas)
        bedrock_attachable(name)
        write_png(ROOT / f"bedrock/textures/item/{name}.png", ships.icon(java_quads(name)))
        print(f"{name}: {len(parts)} parts, texture {atlas.size}")
    java_tools()
    device_bedrock.generate(DEVICE_BACK)
    tool_icons()
    item_textures([*names, *TOOLS])
    heavy_mappings(names)
    device_mappings()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--preview":
        preview(Path(sys.argv[2]), java_quads)
    elif len(sys.argv) == 3 and sys.argv[1] == "--preview-bedrock":
        preview(Path(sys.argv[2]), ships.bedrock_quads)
    else:
        main()
