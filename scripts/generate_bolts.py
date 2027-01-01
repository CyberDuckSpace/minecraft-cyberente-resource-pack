#!/usr/bin/env python3
"""
Generates the flying bolts of lasers for Bedrock. Java players see two block displays for each (``LaserBolt`` in CyberEnte-Space),
Bedrock knows no displays: there one invisible armor stand wears the item, and its attachable flies.

The stand does not move. It is in the middle of the way, where whoever shoots looks at, or the game would not draw it, and turned
along the way. How steep and how long the way is tells its left leg, which nobody sees (Geyser makes the skin ID of it):
degrees around X: length of the way in blocks; around Y and Z: the hundreds and the rest of ``16 * step of the pitch + step of the
yaw``. The steps of the pitch are half a degree from straight up; those of the yaw are parts of what an entity can turn
(360 / 256 degrees). Java rounds the turn of an entity to that, which is too rough for a long way. No angle is 0: no bolt.

All coordinates are in blocks: +Z is the front, the bolt flies around (0, 0, 0).

Run from the main folder: ``pnpm run generate:bolts && pnpm format``. ``scripts/device_bedrock_preview.py`` draws them.
"""

import json
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import generate_ships as ships  # noqa: E402
from device_bedrock import GLOW_ALPHA, MATERIAL, write_geometry  # noqa: E402
from generate_ufo import mix, write_json, write_png  # noqa: E402
from ship_design import box  # noqa: E402

ITEM = "minecraft:paper"

# As in LaserBolt: blocks per second, and how long a tick is
PACE, TICK = 160, 0.05
# It is still seen at its end for a moment
LAST = 0.03


@dataclass(frozen=True)
class Bolt:
    """
    As in the plugin (``LaserBolt.Look``), in blocks.

    :param fine: drawn this much larger, for finer pixels
    """

    core: tuple
    glow: tuple
    core_width: float
    glow_width: float
    length: float
    fine: int


LIME = ((0x9A, 0xF5, 0x4A), (0x80, 0xE0, 0x1F))
RED = ((0xFF, 0x6A, 0x55), (0xF0, 0x28, 0x20))

# The names are those of the items that the plugin gives to the armor stand
BOLTS = {
    "laser_bolt": Bolt(*LIME, 0.07, 0.15, 1.3, 4),
    "laser_bolt_rifle": Bolt(*LIME, 0.13, 0.28, 2.4, 2),
    "laser_bolt_enemy": Bolt(*RED, 0.07, 0.15, 1.3, 4),
    "laser_bolt_vehicle": Bolt(*RED, 0.12, 0.26, 2.2, 2),
}


def shape(bolt: Bolt) -> list:
    """
    The core, and around it pictures of light that cross each other: a material that glows and is half transparent does not exist
    for this. The ones across the way are for whoever looks along it.
    """
    core, glow, length = (value * bolt.fine for value in (bolt.core_width, bolt.glow_width * 1.35, bolt.length))
    thin = 0.01
    parts = (
        box("core", 0, 0, 0, core, core, length * 0.8)
        + box("glow", 0, 0, 0, thin, glow, length, faces=("+x", "-x"))
        + box("glow", 0, 0, 0, glow, thin, length, faces=("+y", "-y"))
    )
    for place in (-0.36, 0, 0.36):
        parts += box("halo", 0, 0, place * length, glow, glow, thin, faces=("+z", "-z"))
    return parts


def painter(bolt: Bolt, alpha: int):
    """:param alpha: of what glows; what is empty is 0"""

    def paint(role, x, y, width, height, side) -> tuple:
        if role == "core":
            return (*bolt.core, alpha)
        across, along = (abs((x + 0.5) / width * 2 - 1), abs((y + 0.5) / height * 2 - 1))
        if role == "halo":
            away = (across**2 + along**2) ** 0.5
        else:
            # The long side is the way, and the ends are round
            if width > height:
                across, along = along, across
            away = (across**2 + max(0.0, (along - 0.86) / 0.14) ** 2) ** 0.5
        return (*(round(v) for v in mix(bolt.core, bolt.glow, min(1, away * 1.3))), alpha) if away <= 1 else (0, 0, 0, 0)

    return paint


def java(name: str, bolt: Bolt, parts: list, atlas) -> None:
    """Nobody has it in Java, but Geyser asks for the model of an item, and every model has to be there."""
    write_json(
        ROOT / f"java/assets/cyberente/models/item/{name}.json",
        {
            "textures": {"ship": f"cyberente:item/{name}", "particle": "#ship"},
            "elements": [{**ships.java_element(part, atlas, 16 / bolt.fine, 8), "light_emission": 15} for part in parts],
            "display": {"fixed": {"scale": [1, 1, 1]}},
        },
    )
    write_json(ROOT / f"java/assets/cyberente/items/{name}.json", {"model": {"type": "minecraft:model", "model": f"cyberente:item/{name}"}})
    picture = atlas.image(paint=painter(bolt, 255))
    write_png(ROOT / f"java/assets/cyberente/textures/item/{name}.png", picture)


def bedrock(name: str, bolt: Bolt, parts: list, atlas) -> None:
    write_geometry(
        name,
        atlas.size,
        [
            {
                "name": "bolt_way",
                "binding": "c.item_slot == 'head' ? 'head' : q.item_slot_to_bone_name(c.item_slot)",
                "pivot": [0, 0, 0],
            },
            {"name": "bolt", "parent": "bolt_way", "pivot": [0, 0, 0], "cubes": [ships.bedrock_cube(part, atlas) for part in parts]},
        ],
        (4, 4),
    )
    write_png(ROOT / f"bedrock/textures/entity/{name}.png", atlas.image(paint=painter(bolt, GLOW_ALPHA)))
    write_json(
        ROOT / f"bedrock/attachables/cyberente.{name}.json",
        {
            "format_version": "1.10.0",
            "minecraft:attachable": {
                "description": {
                    "identifier": f"cyberente:{name}",
                    "materials": {"default": MATERIAL, "enchanted": "entity_alphatest_glint"},
                    "textures": {"default": f"textures/entity/{name}", "enchanted": "textures/misc/enchanted_item_glint"},
                    "geometry": {"default": f"geometry.cyberente.{name}"},
                    "scripts": {"pre_animation": state(bolt), "animate": ["fly"]},
                    "animations": {"fly": "animation.cyberente.laser_bolt.fly"},
                    "render_controllers": ["controller.render.cyberente.laser_bolt"],
                }
            },
        },
    )


def state(bolt: Bolt) -> list:
    return [
        # In a hand there is nothing to see
        "v.signal = c.item_slot == 'head' && !c.is_first_person ? q.skin_id : 0.0;",
        "v.length = math.floor(v.signal / 10000.0);",
        "v.code = math.mod(v.signal, 10000.0);",
        "v.pitch = math.floor(v.code / 16.0) * 0.5 - 90.0;",
        "v.yaw = (math.mod(v.code, 16.0) + 0.5) * 0.087890625;",
        "v.time = (v.time ?? 0.0) + q.delta_time;",
        f"v.flight = math.max(1.0, math.ceil(v.length / {PACE * TICK})) * {TICK};",
        f"v.size = math.min({bolt.length}, v.length);",
        "v.place = (math.min(v.time / v.flight, 1.0) - 0.5) * (v.length - v.size) * 16.0;",
        f"v.scale = {1 / bolt.fine};",
        f"v.long = v.scale * v.size / {bolt.length};",
        f"v.flies = v.length > 0.0 && v.time < v.flight + {LAST};",
    ]


def shared() -> None:
    fly = {"bolt_way": {"rotation": ["v.pitch", "v.yaw", 0]}, "bolt": {"position": [0, 0, "-v.place"], "scale": ["v.scale", "v.scale", "v.long"]}}
    write_json(
        ROOT / "bedrock/animations/cyberente.laser_bolt.animation.json",
        {"format_version": "1.8.0", "animations": {"animation.cyberente.laser_bolt.fly": {"loop": True, "bones": fly}}},
    )
    controller = {
        "geometry": "Geometry.default",
        "materials": [{"*": "Material.default"}],
        "textures": ["Texture.default"],
        "part_visibility": [{"*": "v.flies"}],
    }
    write_json(
        ROOT / "bedrock/render_controllers/cyberente.laser_bolt.render_controllers.json",
        {"format_version": "1.10.0", "render_controllers": {"controller.render.cyberente.laser_bolt": controller}},
    )


def items() -> None:
    path = ROOT / "bedrock/textures/item_texture.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for name in BOLTS:
        # Nobody ever has it in the inventory
        data["texture_data"][f"cyberente.{name}"] = {"textures": f"textures/entity/{name}"}
    write_json(path, data)
    path = ROOT / "geysermc/geyser_mappings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    others = [each for each in data["items"][ITEM] if each["bedrock_identifier"].removeprefix("cyberente:") not in BOLTS]
    data["items"][ITEM] = others + [
        {
            "bedrock_identifier": f"cyberente:{name}",
            "model": f"cyberente:{name}",
            "type": "definition",
            "bedrock_options": {"allow_offhand": False},
        }
        for name in BOLTS
    ]
    write_json(path, data)


def main() -> None:
    for name, bolt in BOLTS.items():
        parts = shape(bolt)
        atlas = ships.Atlas(parts)
        java(name, bolt, parts, atlas)
        bedrock(name, bolt, parts, atlas)
        print(f"{name}: texture {atlas.size}")
    shared()
    items()


if __name__ == "__main__":
    main()
