#!/usr/bin/env python3
"""
Draws the ducks of Quakenburg as a Bedrock client shows them, from the finished files of the pack: ``images/ducks-bedrock.png``.
``bedrock_hand.py`` evaluates them. It is no Bedrock client, what only a real one can show is in docs/quakenburg.md.

Run from the repo root: ``python3 -I scripts/bedrock_ducks_preview.py``. Only the previews need Pillow and NumPy.
"""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from bedrock_ducks import LOOKS, QUACK, SIT, SWIM, WALK  # noqa: E402
from bedrock_hand import move  # noqa: E402
from bedrock_turret_preview import HEIGHT, WIDTH, outside, panel  # noqa: E402
from box_models import ITEMS  # noqa: E402
from car_render import java_item_quads, rotate  # noqa: E402
from generate_ducks import STEPS  # noqa: E402
from test_bedrock_ducks import look, play  # noqa: E402

# Who has a sign, by the clothes, as in ResidentRole of the plugin
SIGNS = {"market": "shop", "mayor": "missions", "banker": "bank", "harbour": "harbour", "zahnrad": "workshop", "fridolin": "guide"}
COLUMNS = 6
WATER = 0.25


def drawn(held, is_bright: bool = False) -> list:
    image = np.asarray(Image.open(held.texture()).convert("RGBA")).astype(float)
    if is_bright:
        # Less opaque means that it glows, not that one sees through it
        image = image.copy()
        image[..., 3] = np.where(image[..., 3] > 0, 255, 0)
    larger = image.shape[0] / held.texture_size()
    return [(np.array(points, float), np.array(uv, float) * larger, image) for points, uv in held.faces(move(0, 0, 0))]


def duck(name: str) -> list:
    shapes = drawn(look(f"duck_{name}", 0))
    sign = SIGNS.get(LOOKS[name].model)
    return shapes + (drawn(look(f"town_marker_{sign}", 0, time=0.3), True) if sign else [])


def lifted(shapes: list, height: float) -> list:
    return [(points + (0, height, 0), uv, image) for points, uv, image in shapes]


def java(name: str, frame: int, roll: float, pitch: float, lift: float) -> list:
    shapes = []
    for item, colors in LOOKS[name].java:
        model = json.loads((ITEMS / f"duck/{item}.json").read_text(encoding="utf-8"))["model"]
        paints = tuple(tuple(int(color[i : i + 2], 16) for i in (1, 3, 5)) for color in colors)
        for points, uv, image in java_item_quads(model, frame / STEPS, paints):
            moved = []
            for point in points:
                x, y, z = rotate(rotate((-point[0], point[1], -point[2]), (0, 0, 0), 2, roll), (0, 0, 0), 0, pitch)
                moved.append((-x, y + lift, -z))
            shapes.append((np.array(moved, float), np.array(uv, float), np.array(image, float)))
    return shapes


def motions(name: str) -> list:
    """(text, Bedrock, Java) of every frame."""
    found = []
    for text, activity, count in (("watschelt", WALK, 4), ("schwimmt", SWIM, 4), ("quakt", QUACK, 2), ("sitzt", SIT, 1)):
        for index, ((frame, *sway), held) in enumerate(play(f"duck_{name}", activity)):
            if index >= count or activity == SWIM and index % 2 == 0:
                continue
            height = WATER if activity == SWIM else 0
            found.append((f"{text} ({frame})", lifted(drawn(held), height), lifted(java(name, frame, *sway), height)))
    return found


def sheet(path: Path) -> None:
    front, close = outside(150, 14, 5.6, (0, 1.35, 0)), outside(145, 14, 3.6, (0, 0.85, 0))
    panels = [panel(duck(name), front, name) for name in LOOKS]
    small = motions("chick_lemon")
    frames = small + motions("kerchief_rust_5cb8a0")
    frames += [(text, drawn(look("duck_fridolin", 0)), java("fridolin", 0, 0, 0, 0)) for text in ("von hinten", "von links", "von oben")]
    views = [outside(145, 14, 1.5, (0, 0.32, 0))] * len(small) + [close] * (len(frames) - len(small) - 3) + [outside(-20, 14, 3.9, (0, 0.95, 0)), outside(90, 8, 3.9, (0, 0.95, 0)), outside(150, 55, 3.9, (0, 0.8, 0))]
    for start in range(0, len(frames), COLUMNS):
        part = list(zip(frames, views))[start : start + COLUMNS]
        for side, title in ((1, "Bedrock"), (2, "Java")):
            panels += [panel(frame[side], view, f"{title}: {frame[0]}") for frame, view in part]
    rows = (len(panels) + COLUMNS - 1) // COLUMNS
    image = Image.new("RGB", (WIDTH * COLUMNS, HEIGHT * rows))
    for index, one in enumerate(panels):
        image.paste(one, (index % COLUMNS * WIDTH, index // COLUMNS * HEIGHT))
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    sheet(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "images/ducks-bedrock.png")
