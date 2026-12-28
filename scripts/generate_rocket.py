#!/usr/bin/env python3
"""
Generates the rocket of the fighter: the ammunition in the inventory and the rocket in flight.

The ammunition is paper that looks like ``minecraft:firework_rocket`` with ``cyberente:ship_rocket`` in ``custom_model_data``;
without the pack players see the firework rocket. In flight Java players see ``cyberente:ship_rocket`` as an item display
(transform ``FIXED``, one block is 16 pixels, the middle of the rocket is the middle of the item). Bedrock knows no displays:
there an invisible armor stand wears the item, and Geyser shows it as a Bedrock item with an attachable.

All coordinates are in blocks: +Z is the front, the rocket flies around (0, 0, 0).

Run from the main folder: ``pnpm run generate:rocket && pnpm format``.
Preview of the finished files: ``python3 -I scripts/generate_rocket.py --preview images/rocket.png``.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import generate_gravity as gravity  # noqa: E402
import generate_ships as ships  # noqa: E402
from car_render import cuboid, read_png, render, shrink  # noqa: E402
from generate_ufo import write_json, write_png  # noqa: E402
from ship_design import both, box, tube  # noqa: E402

NAME = "ship_rocket"
# What the ammunition is, and what it looks like without the pack
ITEM = "minecraft:paper"
LOOK = "minecraft:firework_rocket"

CENTER = 8  # Pixel of a Java item around which displays turn it

# An attachable does not know where its armor stand flies to. The plugin turns the left leg by PITCH_STEP * step + PITCH_STEP / 2
# degrees around Z (RocketBody), Geyser puts them into the last two digits of the skin ID. The half step keeps the step right
# however the number is rounded. Without a signal the step is 0 and the rocket lies level.
PITCH_STEP, LEVEL, DEGREES = 4, 13, 7.5

ROCKET = (
    tube("white", 0, 0, 0.0, 0.115, 0.62)
    + tube("signal", 0, 0, 0.2, 0.122, 0.07)
    + tube("dark", 0, 0, -0.17, 0.122, 0.05)
    # The nose gets thinner
    + tube("signal", 0, 0, 0.355, 0.1, 0.1)
    + tube("signal", 0, 0, 0.435, 0.07, 0.08)
    + tube("trim", 0, 0, 0.495, 0.035, 0.06)
    # Nozzle and fire
    + tube("dark", 0, 0, -0.35, 0.085, 0.1)
    + tube("nozzle", 0, 0, -0.42, 0.105, 0.06)
    + tube("orange", 0, 0, -0.47, 0.075, 0.06)
    # Four fins at the back, two small ones in front
    + both(box("signal", 0.2, 0, -0.25, 0.2, 0.03, 0.2) + box("dark", 0.29, 0, -0.33, 0.05, 0.035, 0.18))
    + box("signal", 0, 0.2, -0.25, 0.03, 0.2, 0.2)
    + box("signal", 0, -0.2, -0.25, 0.03, 0.2, 0.2)
    + box("dark", 0, 0.29, -0.33, 0.035, 0.05, 0.18)
    + box("dark", 0, -0.29, -0.33, 0.035, 0.05, 0.18)
    + both(box("trim", 0.15, 0, 0.12, 0.1, 0.025, 0.08))
)

# ---------------------------------------------------------------- Java


def java(atlas) -> None:
    write_json(
        ROOT / f"java/assets/cyberente/models/item/{NAME}.json",
        {
            "textures": {"ship": f"cyberente:item/{NAME}", "particle": "#ship"},
            "elements": [ships.java_element(part, atlas, 16, CENTER) for part in ROCKET],
            "display": {"fixed": {"scale": [1, 1, 1]}},
        },
    )
    write_json(
        ROOT / f"java/assets/cyberente/items/{NAME}.json",
        {"model": {"type": "minecraft:model", "model": f"cyberente:item/{NAME}"}},
    )
    write_png(ROOT / f"java/assets/cyberente/textures/item/{NAME}.png", atlas.image(paint=gravity.pixel))


def java_inventory() -> None:
    """The firework rocket whose custom model data names ours; all others stay as they are."""
    write_json(
        ROOT / f"java/assets/cyberente/models/item/{NAME}_icon.json",
        {"parent": "minecraft:item/generated", "textures": {"layer0": f"cyberente:item/{NAME}_icon"}},
    )
    vanilla = LOOK.removeprefix("minecraft:")
    write_json(
        ROOT / f"java/assets/minecraft/items/{vanilla}.json",
        {
            "model": {
                "type": "minecraft:select",
                "property": "minecraft:custom_model_data",
                "cases": [
                    {
                        "when": f"cyberente:{NAME}",
                        "model": {"type": "minecraft:model", "model": f"cyberente:item/{NAME}_icon"},
                    }
                ],
                "fallback": {"type": "minecraft:model", "model": f"minecraft:item/{vanilla}"},
            }
        },
    )


# ---------------------------------------------------------------- Bedrock


def bedrock_geometry(atlas) -> None:
    write_json(
        ROOT / f"bedrock/models/entity/geometry.cyberente.{NAME}.geo.json",
        {
            "format_version": "1.16.0",
            "minecraft:geometry": [
                {
                    "description": {
                        "identifier": f"geometry.cyberente.{NAME}",
                        "texture_width": atlas.size,
                        "texture_height": atlas.size,
                        "visible_bounds_width": 2,
                        "visible_bounds_height": 2,
                        "visible_bounds_offset": [0, 0, 0],
                    },
                    "bones": [
                        {
                            "name": "rocket",
                            "binding": "c.item_slot == 'head' ? 'head' : q.item_slot_to_bone_name(c.item_slot)",
                            "pivot": [0, 0, 0],
                            # The origin are the feet of the armor stand, like the laser head
                            "cubes": [ships.bedrock_cube(part, atlas) for part in ROCKET],
                        }
                    ],
                }
            ],
        },
    )
    write_png(ROOT / f"bedrock/textures/entity/{NAME}.png", atlas.image(paint=gravity.pixel))


def bedrock_attachable() -> None:
    write_json(
        ROOT / f"bedrock/animations/cyberente.{NAME}.animation.json",
        {
            "format_version": "1.8.0",
            "animations": {
                # In the hand or in first person: do not show it
                f"animation.cyberente.{NAME}.hide": {"loop": True, "bones": {"rocket": {"scale": 0}}},
                f"animation.cyberente.{NAME}.fly": {"loop": True, "bones": {"rocket": {"rotation": ["v.pitch", 0, 0]}}},
            },
        },
    )
    write_json(
        ROOT / f"bedrock/attachables/cyberente.{NAME}.json",
        {
            "format_version": "1.10.0",
            "minecraft:attachable": {
                "description": {
                    "identifier": f"cyberente:{NAME}",
                    "materials": {"default": "entity_alphatest_one_sided", "enchanted": "entity_alphatest_glint"},
                    "textures": {
                        "default": f"textures/entity/{NAME}",
                        "enchanted": "textures/misc/enchanted_item_glint",
                    },
                    "geometry": {"default": f"geometry.cyberente.{NAME}"},
                    "scripts": {
                        "pre_animation": [
                            "v.head = c.item_slot == 'head' && !c.is_first_person;",
                            f"v.step = v.head ? math.floor(math.mod(q.skin_id, 100.0) / {PITCH_STEP}.0) : 0.0;",
                            f"v.pitch = v.step > 0.5 ? (v.step - {LEVEL}.0) * {DEGREES} : 0.0;",
                        ],
                        "animate": [{"hide": "!v.head"}, "fly"],
                    },
                    "animations": {
                        "hide": f"animation.cyberente.{NAME}.hide",
                        "fly": f"animation.cyberente.{NAME}.fly",
                    },
                    # One texture, one geometry: the one of the heavy objects
                    "render_controllers": ["controller.render.cyberente.heavy"],
                }
            },
        },
    )


def bedrock_items() -> None:
    path = ROOT / "bedrock/textures/item_texture.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for name in (NAME, f"held_{NAME}"):
        data["texture_data"][f"cyberente.{name}"] = {"textures": f"textures/item/{NAME}"}
    write_json(path, data)
    path = ROOT / "geysermc/geyser_mappings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    flying = {
        "bedrock_identifier": f"cyberente:{NAME}",
        "model": f"cyberente:{NAME}",
        "type": "definition",
        "bedrock_options": {"allow_offhand": False},
    }
    held = {
        "bedrock_identifier": f"cyberente:held_{NAME}",
        "model": LOOK,
        "type": "definition",
        "predicate": {"type": "match", "property": "custom_model_data", "value": f"cyberente:{NAME}"},
        "bedrock_options": {"allow_offhand": True},
    }
    ours = {definition["bedrock_identifier"] for definition in (flying, held)}
    others = [each for each in data["items"][ITEM] if each["bedrock_identifier"] not in ours]
    data["items"][ITEM] = [*others, flying, held]
    write_json(path, data)


# ---------------------------------------------------------------- Preview of the finished files


def java_quads() -> list:
    model = ships.read(f"java/assets/cyberente/models/item/{NAME}.json")
    image = read_png(ROOT / f"java/assets/cyberente/textures/item/{NAME}.png")

    def blocks(point) -> tuple:
        return tuple((value - CENTER) / 16 for value in point)

    quads = []
    for element in model["elements"]:
        faces = {side: ships.cut(image, *(v * len(image) / 16 for v in face["uv"])) for side, face in element["faces"].items()}
        turn = element.get("rotation", {"origin": [CENTER] * 3, "axis": "x", "angle": 0})
        quads += cuboid(
            blocks(element["from"]), blocks(element["to"]), faces, blocks(turn["origin"]), "xyz".index(turn["axis"]), turn["angle"]
        )
    return quads


def bedrock_quads() -> list:
    return ships.bedrock_quads(NAME)


def preview(path: Path, quads: list) -> None:
    """The rocket from the front, from behind and from the side, and its icon."""
    paper = (0x5C, 0x78, 0x96)

    def flat(px) -> tuple:
        return (*(round(paper[i] + (px[i] - paper[i]) * px[3] / 255) for i in range(3)), 255)

    views = [
        shrink(render(quads, 680, 560, 560, yaw=yaw, pitch=pitch, center=(0, 0, 0)), 2)
        for yaw, pitch in ((145, 24), (-35, 28), (90, 6))
    ]
    icon = read_png(ROOT / f"java/assets/cyberente/textures/item/{NAME}_icon.png")
    size = len(views[0]) // len(icon)
    empty = [(0, 0, 0, 0)] * (size * len(icon))
    large = [[px for px in row for _ in range(size)] for row in icon for _ in range(size)]
    large += [empty] * (len(views[0]) - len(large))
    write_png(path, [[flat(px) for view in lines for px in view] for lines in zip(*views, large)])


def main() -> None:
    atlas = ships.Atlas(ROCKET)
    java(atlas)
    java_inventory()
    bedrock_geometry(atlas)
    bedrock_attachable()
    bedrock_items()
    icon = ships.icon(java_quads())
    write_png(ROOT / f"java/assets/cyberente/textures/item/{NAME}_icon.png", icon)
    write_png(ROOT / f"bedrock/textures/item/{NAME}.png", icon)
    print(f"{NAME}: {len(ROCKET)} parts, texture {atlas.size}")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--preview":
        preview(Path(sys.argv[2]), java_quads())
    elif len(sys.argv) == 3 and sys.argv[1] == "--preview-bedrock":
        preview(Path(sys.argv[2]), bedrock_quads())
    else:
        main()
