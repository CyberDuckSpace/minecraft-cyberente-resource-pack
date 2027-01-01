#!/usr/bin/env python3
"""
Generates the ducks of Quakenburg (CyberEnte-Space) for Java: models with frames, one texture and the items. The shapes are in
``duck_design.py``, ``bedrock_ducks.py`` makes those for Bedrock out of the same.

Writes:

- java/assets/cyberente/items/duck/**.json              the items the plugin shows, they choose the frame
- java/assets/cyberente/models/item/duck/**.json        one model per frame; frames that look alike share one
- java/assets/cyberente/textures/item/duck/ducks.png    all tiles
- java/assets/cyberente/items/duck/bedrock/*.json       the whole ducks that only Bedrock shows
- bedrock/ (attachables, models, textures, …)           the same ducks and the signs over their heads
- geysermc/geyser_mappings.json, item_texture.json      their items, below minecraft:paper

Run from the repo root: ``python3 -I scripts/generate_ducks.py && pnpm format``. ``--preview <file>`` only draws the files that are
there. No dependencies besides the standard library.
"""

import json
import shutil
import sys
from multiprocessing import Pool
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bedrock_ducks  # noqa: E402
import car_render  # noqa: E402
from box_models import ITEMS, MODELS, TEXTURES, element, write_json  # noqa: E402
from duck_design import (  # noqa: E402
    ATLAS,
    CHICK_FRAMES,
    DOWN,
    FRAMES,
    FRIDOLIN,
    OUTFIT_COLORS,
    OUTFITS,
    PLUMAGE,
    ZAHNRAD,
    chick,
    curl,
    duck,
    fridolin,
    posed,
    zahnrad,
)

# The plugin sends frame / STEPS
STEPS = 16
BASE = "cyberente:item/duck/base"
# Only for lists and hands; in the world the plugin shows the ducks without any of it
DISPLAY = {
    "gui": {"rotation": [12, 205, 0], "translation": [0, -2.5, 0], "scale": [0.55, 0.55, 0.55]},
    "ground": {"translation": [0, 2, 0], "scale": [0.4, 0.4, 0.4]},
    "thirdperson_righthand": {"translation": [0, 3, 1], "scale": [0.4, 0.4, 0.4]},
    "firstperson_righthand": {"rotation": [0, 200, 0], "translation": [0, 1, 0], "scale": [0.4, 0.4, 0.4]},
}


def number(color: str) -> int:
    """A colour as the game reads it: 32 bits with the sign, opaque."""
    return int(color.lstrip("#"), 16) - (1 << 24)


def chosen(*colors: str) -> list:
    """Colours of custom_model_data, with these if the item has none."""
    return [
        {"type": "minecraft:custom_model_data", "index": index, "default": number(color)} for index, color in enumerate(colors)
    ]


def fixed(*colors: str) -> list:
    return [{"type": "minecraft:constant", "value": number(color)} for color in colors]


class Figure(NamedTuple):
    shapes: list
    tints: list
    frames: tuple = FRAMES


# By the item below cyberente:duck/
FIGURES = {
    "body": Figure(duck() + curl(), chosen(*PLUMAGE["slate_blue"])),
    "chick": Figure(chick(), chosen(*DOWN["lemon"]), CHICK_FRAMES),
    "fridolin": Figure(fridolin(), fixed(*FRIDOLIN)),
    "zahnrad": Figure(zahnrad(), fixed(*ZAHNRAD)),
    **{
        f"outfit/{role}": Figure(shapes(), chosen(OUTFIT_COLORS[role]) if role in OUTFIT_COLORS else [])
        for role, shapes in OUTFITS.items()
    },
}


def frame_models(name: str) -> list:
    """Id of the model of every frame. Writes each only once."""
    figure = FIGURES[name]
    known, ids = {}, []
    for index, frame in enumerate(figure.frames):
        elements = [element(ATLAS, shape) for shape in posed(figure.shapes, frame)]
        key = json.dumps(elements)
        if key not in known:
            known[key] = f"{name}_{index}"
            write_json(MODELS / f"duck/{name}_{index}.json", {"parent": BASE, "elements": elements})
        ids.append(f"cyberente:item/duck/{known[key]}")
    return ids


def item(name: str) -> dict:
    tints = FIGURES[name].tints
    models = [
        {"type": "minecraft:model", "model": model} | ({"tints": tints} if tints else {}) for model in frame_models(name)
    ]
    return {
        "model": {
            "type": "minecraft:range_dispatch",
            "property": "minecraft:custom_model_data",
            # Half a step before each frame, so nothing depends on rounding
            "entries": [
                {"threshold": (index - 0.5) / STEPS, "model": model} for index, model in enumerate(models) if index > 0
            ],
            "fallback": models[0],
        }
    }


def generate() -> None:
    for folder in (MODELS, ITEMS, TEXTURES):
        shutil.rmtree(folder / "duck", ignore_errors=True)
    car_render.write_png(TEXTURES / f"{ATLAS.name}.png", ATLAS.pixels())
    textures = {"tiles": f"cyberente:item/{ATLAS.name}", "particle": "#tiles"}
    write_json(MODELS / "duck/base.json", {"textures": textures, "display": DISPLAY})
    for name in FIGURES:
        write_json(ITEMS / f"duck/{name}.json", item(name))
    bedrock_ducks.generate()


# region Pictures

BACKGROUND = (0x46, 0x50, 0x62, 255)
# Feathers and items of each row, a duck of the town is a body with one outfit
ROWS = (
    ("slate_blue", ("body", "outfit/kerchief")),
    ("rust", ("body", "outfit/market")),
    (None, ("fridolin",)),
    (None, ("zahnrad",)),
    ("cream", ("body", "outfit/mayor")),
    ("speckled_brown", ("body", "outfit/harbour")),
    ("lilac_grey", ("body", "outfit/banker")),
    ("olive", ("body", "outfit/straw_hat")),
    ("speckled_brown", ("body", "outfit/knit_cap")),
    ("speckled_brown", ("body", "outfit/shawl")),
    ("lemon", ("chick",)),
    ("cocoa", ("chick",)),
    ("apricot", ("chick",)),
)
# Frame, yaw and pitch of each column: from all sides first, then all frames
VIEWS = ((0, 180, 8), (0, 90, 8), (0, 330, 18), *((index, 150, 18) for index in range(len(FRAMES))))
WIDTH, HEIGHT, SCALE = 150, 194, 88
# The chicks are drawn larger than they are
ZOOM = 2.2


def quads(plumage: str | None, names: tuple, frame: int) -> list:
    colors = tuple(car_render.tint_color({"type": "minecraft:constant", "value": number(c)}, ()) for c in (PLUMAGE | DOWN).get(plumage, ()))
    result = []
    for name in names:
        model = json.loads((ITEMS / f"duck/{name}.json").read_text(encoding="utf-8"))["model"]
        result += car_render.java_item_quads(model, frame / STEPS, colors if name in ("body", "chick") else ())
    return result


def picture(job: tuple, width: int = WIDTH, height: int = HEIGHT, scale: float = SCALE) -> list:
    (plumage, names), (frame, yaw, pitch) = job
    zoom = ZOOM if names == ("chick",) else 1
    middle = (0, 0.7 / zoom if zoom > 1 else 0.88, 0)
    drawn = car_render.render(quads(plumage, names, frame), width * 2, height * 2, scale * zoom * 2, yaw, pitch, middle)
    return [[pixel if pixel[3] else BACKGROUND for pixel in row] for row in car_render.shrink(drawn, 2)]


def preview(path: Path) -> None:
    with Pool() as pool:
        pictures = pool.map(picture, [(row, view) for row in ROWS for view in VIEWS])
    rows = []
    for start in range(0, len(pictures), len(VIEWS)):
        line = pictures[start : start + len(VIEWS)]
        rows += [sum((image[y] for image in line), []) for y in range(HEIGHT)]
    car_render.write_png(path, rows)


# endregion

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--preview":
        preview(Path(sys.argv[2]))
    else:
        generate()
        print(f"{len(FIGURES)} ducks and outfits with {len(FRAMES)} frames written.")
