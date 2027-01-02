#!/usr/bin/env python3
"""
Draws how players hold the guns on Java, from the finished files of the pack: ``images/weapons-held.png``. The arms are those of
``two_hands.py``; the last picture of each row is the own view.

Run from the repo root: ``python3 -I scripts/two_hands_preview.py``. Only the previews need Pillow and NumPy.
"""

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from car_render import CORNERS  # noqa: E402
from device_motion import GUNS  # noqa: E402
from device_preview import EMPTY, NAMES, SMOOTH, Camera, fill, ground, quads, turned, write  # noqa: E402
from item_models import Moment, shown  # noqa: E402
from two_hands import ARM, ASIDE, TO_ITEM, TURNED  # noqa: E402

WIDTH, HEIGHT = 300, 260
SKIN, SHIRT, TROUSERS = (0xC6, 0x8E, 0x6C), (0x3A, 0x6E, 0x9E), (0x3A, 0x3F, 0x5C)

# Models of the game have Y down and look along -Z; the picture has Y up
UP = turned(2, 180)
SHOULDERS = {"right": (-5, 2, 0), "left": (5, 2, 0)}
# AnimationUtils.animateCrossbowHold: what the other arm does (degrees)
SUPPORT = (math.degrees(-1.5), math.degrees(0.6), 0)


def limb(rotation, pitch: float) -> np.ndarray:
    return turned(2, rotation[2]) @ turned(1, rotation[1]) @ turned(0, rotation[0] + pitch)


def plain(color: tuple, low: tuple, high: tuple):
    image = np.ones((1, 1, 4)) * np.array((*color, 255.0))
    for corners in CORNERS.values():
        yield np.array([[(low, high)[corner[i]][i] for i in range(3)] for corner in corners], float), np.zeros((4, 2)), image, False


def body(pitch: float):
    """All in pixels of the model."""
    yield from plain(SHIRT, (-4, 0, -2), (4, 12, 2))
    yield from plain(TROUSERS, (-4, 12, -2), (4, 24, 2))
    for points, *rest in plain(SKIN, (-4, -8, -4), (4, 0, 4)):
        yield points @ turned(0, pitch).T, *rest
    for side, rotation, left in (("right", ARM, -3), ("left", SUPPORT, -1)):
        matrix = limb(rotation, pitch)
        for color, top, bottom in ((SHIRT, -2, 6), (SKIN, 6, 10)):
            for points, *rest in plain(color, (left, top, -2), (left + 4, bottom, 2)):
                yield points @ matrix.T + SHOULDERS[side], *rest


def gun(name: str, pitch: float, moment: Moment):
    matrix = limb(ARM, pitch)
    for axis, degrees in TO_ITEM:
        matrix = matrix @ turned(axis, degrees)
    view = "thirdperson_righthand"
    for identifier in shown("breeze_rod", f"cyberente:{name}", view, moment):
        for points, uv, picture, glows in quads(identifier, view, moment.tick):
            yield (points * 16 + (1, 2, -10)) @ matrix.T + SHOULDERS["right"], uv, picture, glows


def own(name: str, moment: Moment):
    """As the game draws a loaded crossbow in front of the eyes."""
    view = "firstperson_righthand"
    for identifier in shown("breeze_rod", f"cyberente:{name}", view, moment):
        for points, uv, picture, glows in quads(identifier, view, moment.tick):
            yield points @ turned(1, TURNED).T + np.array([0.56 + ASIDE / 16, -0.52, -0.72]), uv, picture, glows


def draw(canvas: np.ndarray, shapes, camera: Camera) -> None:
    height, width = canvas.shape[:2]
    depth = np.full((height, width), np.inf)
    focal = height / 2 / math.tan(math.radians(camera.fov / 2))
    for points, uv, picture, glows in shapes:
        eyes = points @ camera.turn.T + camera.move
        normal = np.cross(eyes[3] - eyes[1], eyes[2] - eyes[0])
        if (eyes[:, 2] > -0.05).any() or not np.linalg.norm(normal):
            continue
        normal /= np.linalg.norm(normal)
        normal = -normal if normal @ eyes[0] >= 0 else normal
        up = np.linalg.inv(camera.turn)[1] @ normal
        light = 1.0 if glows else 0.66 + 0.3 * max(0.0, up) + 0.14 * abs(normal[2])
        screen = np.stack([width / 2 - eyes[:, 0] / eyes[:, 2] * focal, height / 2 + eyes[:, 1] / eyes[:, 2] * focal], 1)
        for corners in ((0, 1, 2), (0, 2, 3)):
            fill(canvas, depth, screen[list(corners)], -eyes[list(corners), 2], uv[list(corners)], picture, light)


def panel(shapes, camera: Camera, is_world: bool, text: str) -> Image.Image:
    canvas = ground(WIDTH * SMOOTH, HEIGHT * SMOOTH, is_world)
    draw(canvas, shapes, camera)
    image = Image.fromarray(canvas.reshape(HEIGHT, SMOOTH, WIDTH, SMOOTH, 3).mean((1, 3)).astype(np.uint8))
    write(image, (8, 6), text)
    return image


def outside(yaw: float, tilt: float = 10) -> Camera:
    turn = turned(0, tilt) @ turned(1, yaw)
    return Camera(turn, np.array([0, 0, -3.0]) - turn @ np.array([0, 1.15, -0.35]), 40)


def standing(name: str, pitch: float, moment: Moment):
    for points, *rest in (*body(pitch), *gun(name, pitch, moment)):
        # On the ground, in blocks
        yield (points @ UP.T + (0, 24, 0)) / 16, *rest


def sheet(path: Path) -> None:
    ready, shot = Moment(is_aimed=True), Moment(is_aimed=True, is_own=False, number=1)
    image = Image.new("RGB", (WIDTH * 6, HEIGHT * len(GUNS)), EMPTY)
    for row, name in enumerate(GUNS):
        views = [
            panel(standing(name, 0, ready), outside(215), False, NAMES[name]),
            panel(standing(name, 0, ready), outside(90, 0), False, "von der Seite"),
            panel(standing(name, 0, shot), outside(145), False, "Schuss"),
            panel(standing(name, -35, ready), outside(90, 0), False, "nach oben"),
            panel(standing(name, 0, ready), outside(20, 25), False, "von hinten"),
            panel(own(name, ready), Camera(np.eye(3), np.zeros(3), 70), True, "eigene Sicht"),
        ]
        for column, view in enumerate(views):
            image.paste(view, (column * WIDTH, row * HEIGHT))
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    sheet(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "images/weapons-held.png")
