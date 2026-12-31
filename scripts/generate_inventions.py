#!/usr/bin/env python3
"""
Generates the inventions of Professor Zahnrad (CyberEnte-Space): an umbrella that makes light as a feather, boots with webbed feet, a
duckling to wind up and a horn that quacks. Shapes and icons are in ``invention_design.py``.

Each one is an item of the game with ``cyberente:<name>`` in ``custom_model_data``; without the pack players see that item. Java draws
the icon in the inventory and the model everywhere else. The plugin shows the duckling that walks as an item display of the same item,
with the frame as a number. Bedrock has the icons, and the boots also worn.

Writes or updates:

- java/assets/minecraft/items/<item>.json               as in the game, or ours from custom_model_data
- java/assets/cyberente/models, textures                icons and models
- bedrock/textures, item_texture.json, attachables      icons, the worn boots
- geysermc/geyser_mappings.json                         entries

Run from the repo root: ``python3 -I scripts/generate_inventions.py && pnpm format``. ``--preview <file>`` only draws the files that are
there, with the bench of the town. No dependencies besides the standard library.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import car_render  # noqa: E402
from box_models import MODELS, ROOT, TEXTURES, element, rgb, write_json  # noqa: E402
from generate_suit import box as wrap  # noqa: E402
from generate_suit_modules import bench_picture, benches  # noqa: E402
from invention_design import ATLAS, DUCKLING_FRAMES, ICON_COLORS, ICONS, boots, duckling, quackophone, umbrella  # noqa: E402

UMBRELLA, BOOTS, DUCKLING, HORN = "feather_umbrella", "pond_boots", "wind_up_duckling", "quackophone"

# What players without the pack see
VANILLA = {UMBRELLA: "phantom_membrane", BOOTS: "leather_boots", DUCKLING: "feather", HORN: "goat_horn"}

# The plugin sends frame / STEPS, as for the ducks
STEPS = 16

# Where the middle of the ground is in the file of the model
MIDDLES = {UMBRELLA: (8, -8, 8), BOOTS: (8, 0, 8), DUCKLING: (8, 0, 8), HORN: (8, 2, 8)}
SHAPES = {UMBRELLA: umbrella, BOOTS: boots, DUCKLING: duckling, HORN: quackophone}


def scaled(value: float) -> list:
    return [value] * 3


# How the models are held. In the third person 72 degrees put something upright into the hand, which is stretched out a little
DISPLAY = {
    UMBRELLA: {
        "thirdperson_righthand": {"rotation": [72, 0, 0], "translation": [0, 4.9, 13.6], "scale": scaled(1)},
        "firstperson_righthand": {"rotation": [-10, 0, -15], "translation": [3, 2, -4], "scale": scaled(0.4)},
        "ground": {"translation": [0, 3, 0], "scale": scaled(0.4)},
        "fixed": {"scale": scaled(0.45)},
    },
    BOOTS: {
        "thirdperson_righthand": {"rotation": [72, 0, 0], "translation": [0, 1, 3], "scale": scaled(0.4)},
        "firstperson_righthand": {"rotation": [0, 35, 0], "translation": [1, 3, 0], "scale": scaled(0.5)},
        "ground": {"translation": [0, 3, 0], "scale": scaled(0.5)},
        "fixed": {"rotation": [0, 215, 0], "translation": [0, 2, 0], "scale": scaled(0.8)},
    },
    DUCKLING: {
        "thirdperson_righthand": {"rotation": [72, 0, 0], "translation": [0, 2, 4], "scale": scaled(0.5)},
        "firstperson_righthand": {"rotation": [0, 140, 0], "translation": [1, 3.5, 0], "scale": scaled(0.5)},
        "ground": {"translation": [0, 3, 0], "scale": scaled(0.5)},
        "fixed": {"rotation": [0, 180, 0], "scale": scaled(0.8)},
    },
    HORN: {
        "thirdperson_righthand": {"rotation": [72, 0, 0], "translation": [0, 3.7, 3.1], "scale": scaled(0.5)},
        "firstperson_righthand": {"rotation": [0, 8, 0], "translation": [1, 3, -1.5], "scale": scaled(0.45)},
        "ground": {"translation": [0, 3, 0], "scale": scaled(0.45)},
        "fixed": {"rotation": [0, 215, 0], "scale": scaled(0.6)},
    },
}

# The trims of leather boots; the game lists them in the same way
TRIMS = ("quartz", "iron", "netherite", "redstone", "copper", "gold", "emerald", "diamond", "lapis", "amethyst", "resin")
LEATHER = -6265536

# The boots on the feet of a Bedrock player: a rubber boot with toes, painted on the boots of the game. Unwrapped like all armor
WORN_COLORS = {letter: rgb(color) for letter, color in ICON_COLORS.items()}
WORN = {
    "front": ["...."] * 6 + ["GGGG", "hggG", "gmmg", "gggG", "oggo", "oOOo"],
    "side": ["...."] * 6 + ["GGGG", "gggG", "gggG", "gggg", "gggo", "OOoo"],
    "back": ["...."] * 6 + ["GGGG", "gggG", "gggG", "gggG", "gggG", "OOOO"],
    "down": ["OooO"] * 4,
}

# region Java


def picture_of(name: str) -> list:
    rows = ICONS[name].split()
    return [[(0, 0, 0, 0) if char == "." else (*rgb(ICON_COLORS[char]), 255) for char in row] for row in rows]


def simple(model: str) -> dict:
    return {"type": "minecraft:model", "model": model}


def held(name: str, frame: int = 0) -> str:
    return f"{name}_held" + (f"_{frame}" if frame else "")


def usual(item: str) -> dict:
    """As in the game."""
    if item == "goat_horn":
        return {
            "type": "minecraft:condition",
            "property": "minecraft:using_item",
            "on_false": simple("minecraft:item/goat_horn"),
            "on_true": simple("minecraft:item/tooting_goat_horn"),
        }
    if item == "leather_boots":

        def dyed(model: str) -> dict:
            return simple(f"minecraft:item/{model}") | {"tints": [{"type": "minecraft:dye", "default": LEATHER}]}

        return {
            "type": "minecraft:select",
            "property": "minecraft:trim_material",
            "cases": [{"when": f"minecraft:{trim}", "model": dyed(f"leather_boots_{trim}_trim")} for trim in TRIMS],
            "fallback": dyed("leather_boots"),
        }
    return simple(f"minecraft:item/{item}")


def in_the_world(name: str) -> dict:
    model = simple(f"cyberente:item/{held(name)}")
    if name != DUCKLING:
        return model
    return {
        "type": "minecraft:range_dispatch",
        "property": "minecraft:custom_model_data",
        "entries": [
            {"threshold": frame / STEPS, "model": simple(f"cyberente:item/{held(name, frame)}")} for frame in range(1, DUCKLING_FRAMES)
        ],
        "fallback": model,
    }


def write_model(name: str, model: str, shapes: list) -> None:
    write_json(
        MODELS / f"{model}.json",
        {
            "textures": {"tiles": f"cyberente:item/{ATLAS.name}", "particle": "#tiles"},
            "elements": [element(ATLAS, shape, MIDDLES[name]) for shape in shapes],
            "display": DISPLAY[name],
        },
    )


def java() -> None:
    car_render.write_png(TEXTURES / f"{ATLAS.name}.png", ATLAS.pixels())
    for name, item in VANILLA.items():
        car_render.write_png(TEXTURES / f"{name}.png", picture_of(name))
        write_json(MODELS / f"{name}.json", {"parent": "minecraft:item/generated", "textures": {"layer0": f"cyberente:item/{name}"}})
        write_model(name, held(name), SHAPES[name]())
        own = {
            "type": "minecraft:select",
            "property": "minecraft:display_context",
            "cases": [{"when": "gui", "model": simple(f"cyberente:item/{name}")}],
            "fallback": in_the_world(name),
        }
        write_json(
            ROOT / f"java/assets/minecraft/items/{item}.json",
            {
                "model": {
                    "type": "minecraft:select",
                    "property": "minecraft:custom_model_data",
                    "cases": [{"when": f"cyberente:{name}", "model": own}],
                    "fallback": usual(item),
                }
            },
        )
    for frame in range(1, DUCKLING_FRAMES):
        write_model(DUCKLING, held(DUCKLING, frame), duckling(frame))


# endregion
# region Bedrock


def worn_boots() -> list:
    image = [[(0, 0, 0, 0)] * 64 for _ in range(32)]
    wrap(image, WORN_COLORS, 0, 16, (4, 12, 4), WORN)
    return image


def bedrock() -> None:
    path = ROOT / "bedrock/textures/item_texture.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for name in ICONS:
        data["texture_data"][f"cyberente.{name}"] = {"textures": f"textures/item/{name}"}
        car_render.write_png(ROOT / f"bedrock/textures/item/{name}.png", picture_of(name))
    write_json(path, data)
    car_render.write_png(ROOT / f"bedrock/textures/entity/{BOOTS}.png", worn_boots())
    description = {
        "identifier": f"cyberente:{BOOTS}",
        "materials": {"default": "armor", "enchanted": "armor_enchanted"},
        "textures": {"default": f"textures/entity/{BOOTS}", "enchanted": "textures/misc/enchanted_actor_glint"},
        "geometry": {"default": "geometry.humanoid.armor.boots"},
        "scripts": {"parent_setup": "variable.boot_layer_visible = 0.0;"},
        "render_controllers": ["controller.render.armor"],
    }
    write_json(
        ROOT / f"bedrock/attachables/cyberente.{BOOTS}.json",
        {"format_version": "1.10.0", "minecraft:attachable": {"description": description}},
    )
    mappings()


def mappings() -> None:
    path = ROOT / "geysermc/geyser_mappings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for name, item in VANILLA.items():
        options = {"allow_offhand": False, "protection_value": 1} if name == BOOTS else {"allow_offhand": True, "display_handheld": True}
        entry = {
            "bedrock_identifier": f"cyberente:{name}",
            "model": f"minecraft:{item}",
            "type": "definition",
            "predicate": {"type": "match", "property": "custom_model_data", "value": f"cyberente:{name}"},
            "bedrock_options": options,
        }
        others = [other for other in data["items"].get(f"minecraft:{item}", []) if other["bedrock_identifier"] != entry["bedrock_identifier"]]
        data["items"][f"minecraft:{item}"] = [*others, entry]
    write_json(path, data)


# endregion
# region Pictures

BACKGROUND = (0x46, 0x50, 0x62, 255)
SIZE = 360


def framed(rows: list) -> list:
    return [[(*(round(p[i] * p[3] / 255 + BACKGROUND[i] * (1 - p[3] / 255)) for i in range(3)), 255) for p in row] for row in rows]


def model_picture(model: str, yaw: float, pitch: float) -> list:
    quads = car_render.java_model_quads(f"cyberente:item/{model}")
    views = [car_render.rotate(car_render.rotate(p, (0, 0, 0), 1, yaw), (0, 0, 0), 0, pitch) for quad in quads for p in quad[0]]
    points = [point for quad in quads for point in quad[0]]
    middle = [(min(p[i] for p in points) + max(p[i] for p in points)) / 2 for i in range(3)]
    extent = max(max(p[i] for p in views) - min(p[i] for p in views) for i in (0, 1))
    return framed(car_render.shrink(car_render.render(quads, SIZE * 2, SIZE * 2, SIZE * 1.7 / extent, yaw, pitch, middle), 2))


def icon_picture(name: str) -> list:
    zoom = 14
    edge = (SIZE - 16 * zoom) // 2
    empty, side = [(0, 0, 0, 0)] * SIZE, [(0, 0, 0, 0)] * edge
    pixels = car_render.read_png(TEXTURES / f"{name}.png")
    big = [side + [p for p in row for _ in range(zoom)] + side for row in pixels for _ in range(zoom)]
    return framed(([empty] * edge + big + [empty] * edge)[edge - 20 : edge + 16 * zoom + 20])


def bench_view(sides: dict) -> list:
    return framed(car_render.shrink(bench_picture(sides, SIZE * 2, SIZE * 2, SIZE), 2))


def bench_front(sides: dict, height: int) -> list:
    """Side and top, flat."""
    zoom = 10
    gap = [(0, 0, 0, 0)]
    left = (SIZE - 2 * 16 * zoom - 12) // 2
    rows = [
        gap * left + [p for p in side for _ in range(zoom)] + gap * 12 + [p for p in top for _ in range(zoom)] + gap * (SIZE - left - 332)
        for side, top in zip(sides["side"], sides["top"])
        for _ in range(zoom)
    ]
    above = (height - len(rows)) // 2
    return framed([gap * SIZE] * above + rows + [gap * SIZE] * (height - above - len(rows)))


def preview(path: Path) -> None:
    """Umbrella, boots, duckling, horn and the bench of the town: from the front, from behind and as icons."""
    town = benches()["suit_bench_town"]
    front = [model_picture(held(name), 150, 16) for name in VANILLA] + [bench_view(town)]
    behind = [model_picture(held(name, 3 if name == DUCKLING else 0), 325, 22) for name in VANILLA]
    icons = [icon_picture(name) for name in VANILLA]
    behind.append(bench_front(town, SIZE))
    icons.append(framed([[(0, 0, 0, 0)] * SIZE] * len(icons[0])))
    rows = [sum((image[y] for image in line), []) for line in (front, behind, icons) for y in range(len(line[0]))]
    car_render.write_png(path, rows)


# endregion

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--preview":
        preview(Path(sys.argv[2]))
    else:
        java()
        bedrock()
        print(f"{len(VANILLA)} inventions written.")
