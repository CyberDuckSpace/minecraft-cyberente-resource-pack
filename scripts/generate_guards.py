#!/usr/bin/env python3
"""
Generates the guards of CyberEnte-Space: those of the stations and those of the missions on Mars. Shapes: ``guard_design.py``.

- **Java:** every part is an item ``cyberente:guard/<skin>_<part>`` with its hinge in the middle of the model. The plugin shows it as an item
  display without transform and turns it. Who has no pack sees the mobs of the game.
- **Bedrock** knows no displays. At a station an invisible armor stand wears the whole guard as ``cyberente:guard_station``. In missions
  the mob itself wears ``cyberente:guard_mars`` as a helmet: its bones have the names of those of the mob, so they move with it, and it can
  be hit as ever.

Writes java/…/guard, bedrock/…/guard_*, the entries in item_texture.json and geysermc/geyser_mappings.json.

Run from the repo root: ``pnpm run generate:guards && pnpm format``. Preview of the finished files:
``python3 -I scripts/generate_guards.py --preview images/guards.png``.
"""

import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bedrock_ducks as bedrock  # noqa: E402
import car_render  # noqa: E402
from box_models import ITEMS, MODELS, ROOT, TEXTURES, Shape, element, write_json  # noqa: E402
from guard_design import GLOWS, HINGES, PARTS, atlas, body, head, leg, rifle  # noqa: E402

PAPER = "minecraft:paper"
# A guard of a station stands in an iron golem and is as large; GuardModel has the same number
STATION_SIZE = 1.35
# Geyser lets the stand float a little, as in ``bedrock_ducks.py``: only change this number if it is too high or low (pixels)
STAND_OFFSET = 0.0
# Bones of zombies and skeletons, and where they turn
WORN = {
    "body": (0, 24, 0),
    "head": (0, 24, 0),
    "rightLeg": (1.9, 12, 0),
    "leftLeg": (-1.9, 12, 0),
    "rightArm": (5, 22, 0),
    "leftArm": (-5, 22, 0),
}


def java() -> None:
    for folder in (MODELS, ITEMS, TEXTURES):
        shutil.rmtree(folder / "guard", ignore_errors=True)
    for name, (skin, hinge, shapes) in PARTS.items():
        sheet = atlas(skin)
        car_render.write_png(TEXTURES / f"{sheet.name}.png", sheet.pixels())
        x, y, z = HINGES[hinge]
        elements = [
            element(sheet, shape.moved((-x, -y, -z)), (8, 8, 8)) | ({"light_emission": 15} if shape.tile in GLOWS else {}) for shape in shapes
        ]
        textures = {"tiles": f"cyberente:item/{sheet.name}", "particle": "#tiles"}
        write_json(MODELS / f"guard/{name}.json", {"textures": textures, "elements": elements})
        write_json(ITEMS / f"guard/{name}.json", {"model": {"type": "minecraft:model", "model": f"cyberente:item/guard/{name}"}})


def other_leg() -> list:
    return [shape.mirrored(shape.bone) for shape in leg()]


def scaled(shape, size: float):
    low, high, origin = (tuple(value * size for value in point) for point in (shape.low, shape.high, shape.origin))
    return shape._replace(low=low, high=high, origin=origin)


def worn_arm() -> list:
    """Hangs down in the files, the mob lifts it. What the mob holds stays in its hand."""
    return [
        Shape((4, 20, -2.6), (9, 25, 2.6), "hull", "arm"),
        Shape((3.6, 11.4, -2.4), (8.4, 20.4, 2.4), "panel", "arm"),
        Shape((3.4, 12.6, -2.6), (8.6, 16.6, 2.6), "hull", "arm"),
        Shape((3.9, 19.6, -2.7), (9.1, 20.6, 2.7), "stripe", "arm"),
    ]


def write_guard(name: str, skin: str, bones: list) -> None:
    sheet = atlas(skin)
    # Less opaque means that it glows
    pixels = [[(*pixel[:3], 255) for pixel in row] for row in sheet.pixels()]
    for tile in GLOWS:
        left, top = sheet.corner(tile)
        for row in pixels[top : top + sheet.TILE]:
            row[left : left + sheet.TILE] = [(*pixel[:3], 64) for pixel in row[left : left + sheet.TILE]]
    car_render.write_png(bedrock.BEDROCK / f"textures/entity/{name}.png", pixels)
    bedrock.write_geometry(name, sheet, bones, (3, 4, 1.5))
    scripts = {"pre_animation": ["v.head = c.item_slot == 'head' && !c.is_first_person;"]}
    bedrock.write_attachable(name, f"textures/entity/{name}", name, "entity_emissive_alpha", scripts, {}, "guard")


def for_bedrock() -> None:
    bedrock.write_controller("guard", [{"*": "v.head"}])
    station = atlas("station")
    shapes = [scaled(shape, STATION_SIZE) for shape in (*body(), *head(), *leg(), *other_leg(), *rifle())]
    shapes = [shape.moved((0, STAND_OFFSET, 0)) for shape in shapes]
    cubes = [bedrock.cube(station, shape) for shape in shapes]
    write_guard("guard_station", "station", [{"name": "guard", "binding": bedrock.BINDING, "pivot": [0, 0, 0], "cubes": cubes}])
    mars = atlas("mars")
    parts = {
        "body": body(),
        "head": [shape.moved((0, -0.5, 0)) for shape in head()],
        "rightLeg": leg(),
        "leftLeg": other_leg(),
        "rightArm": worn_arm(),
        "leftArm": [shape.mirrored(shape.bone) for shape in worn_arm()],
    }
    bones = [
        {"name": name, "pivot": bedrock.numbers((-x, y, z)), "cubes": [bedrock.cube(mars, shape) for shape in parts[name]]}
        for name, (x, y, z) in WORN.items()
    ]
    write_guard("guard_mars", "mars", bones)
    update_lists()


def update_lists() -> None:
    names = ("guard_station", "guard_mars")
    path = ROOT / "bedrock/textures/item_texture.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for name in names:
        data["texture_data"][f"cyberente.{name}"] = {"textures": f"textures/item/{name}"}
        car_render.write_png(bedrock.BEDROCK / f"textures/item/{name}.png", icon(name.removeprefix("guard_")))
    write_json(path, data)
    path = ROOT / "geysermc/geyser_mappings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    ids = [f"cyberente:{name}" for name in names]
    entries = [
        {"bedrock_identifier": name, "model": name, "type": "definition", "bedrock_options": {"allow_offhand": False}} for name in ids
    ]
    data["items"][PAPER] = [entry for entry in data["items"][PAPER] if entry["bedrock_identifier"] not in ids] + entries
    write_json(path, data)
    # The armor stand and the mob wear them by these names, on Java nobody sees them
    for name in names:
        model = f"cyberente:item/guard/{name.removeprefix('guard_')}_body"
        write_json(ITEMS / f"{name}.json", {"model": {"type": "minecraft:model", "model": model}})


# region Pictures


def posed(skin: str, arms: str, step: float = 0, pitch: float = 0) -> list:
    """Blocks, from the finished files, as the plugin puts the parts together."""
    places = [("body", "body", 1, 0), ("head", "head", 1, pitch), (arms, "arms", 1, pitch), ("leg", "leg", 1, step), ("leg", "leg", -1, -step)]
    quads = []
    for name, hinge, side, turn in places:
        x, y, z = (value / 16 for value in HINGES[hinge])
        for points, uv, image in car_render.java_model_quads(f"cyberente:item/guard/{skin}_{name}"):
            turned = [car_render.rotate((px, py - 0.5, pz), (0, 0, 0), 0, turn) for px, py, pz in points]
            quads.append(([(side * x + px, y + py, z + pz) for px, py, pz in turned], uv, image))
    return quads


def icon(skin: str) -> list:
    rows = car_render.render(posed(skin, "rifle"), 128, 128, 54, yaw=150, pitch=12, center=(0, 1.08, 0))
    return car_render.shrink(rows, 4)


def preview(path: Path) -> None:
    views = [
        (posed("station", "rifle"), 145), (posed("station", "rifle", 24, 20), 90), (posed("station", "rifle"), -30),
        (posed("mars", "rifle", 24), 145), (posed("mars", "baton"), 150), (posed("mars", "baton", 24), 60),
    ]
    sheets = [car_render.shrink(car_render.render(quads, 560, 760, 300, yaw=yaw, pitch=12, center=(0, 1.1, 0)), 2) for quads, yaw in views]
    back = (0x3A, 0x42, 0x50)
    flat = [[tuple(round(back[i] + (px[i] - back[i]) * px[3] / 255) for i in range(3)) + (255,) for view in rows for px in view] for rows in zip(*sheets)]
    car_render.write_png(path, flat)
    print(path)


# endregion

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--preview":
        preview(Path(sys.argv[2]))
    else:
        java()
        for_bedrock()
        print(f"guards: {', '.join(PARTS)}")
