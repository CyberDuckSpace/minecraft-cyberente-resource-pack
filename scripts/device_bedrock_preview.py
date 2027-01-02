#!/usr/bin/env python3
"""
Draws the devices and the flying bolts as a Bedrock client shows them, from the finished files of the pack: ``images/weapons-bedrock.png``.
``bedrock_hand.py`` evaluates them. It is no Bedrock client, what only a real one can show is in docs/development.md.

Run from the repo root: ``python3 -I scripts/device_bedrock_preview.py``. Only the previews need Pillow and NumPy.
"""

import math
import sys
from functools import cache
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from bedrock_hand import AIMING, HOLDING, SHOULDERS, SUPPORT, aimed, Held, Moment, at, joint, move  # noqa: E402
from car_render import CORNERS  # noqa: E402
from device_bedrock import AWAY, WORKS, cooldowns_of  # noqa: E402
from device_preview import EMPTY, NAMES, PAUSES, SIDES, SMOOTH, Camera, fill, ground, turned, write  # noqa: E402

WIDTH, HEIGHT = 300, 190


@cache
def picture(path: Path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGBA")).astype(float)


def faces(held: Held, root: list | None = None):
    image = picture(held.texture())
    larger = image.shape[0] / held.texture_size()
    for points, uv in held.faces(root):
        yield np.array(points), np.array(uv, float) * larger, image


def plain(color: tuple, low: tuple, high: tuple):
    """A box without a picture."""
    image = np.ones((1, 1, 4)) * np.array((*color, 255.0))
    for corners in CORNERS.values():
        yield np.array([[(low, high)[corner[i]][i] for i in range(3)] for corner in corners], float), np.zeros((4, 2)), image


def draw(canvas: np.ndarray, shapes, camera: Camera) -> None:
    """Like ``device_preview.draw``, but the glow is in the pixels: the less opaque, the more."""
    height, width = canvas.shape[:2]
    depth = np.full((height, width), np.inf)
    focal = height / 2 / math.tan(math.radians(camera.fov / 2))
    for points, uv, image in shapes:
        eyes = points @ camera.turn.T + camera.move
        normal = np.cross(eyes[3] - eyes[1], eyes[2] - eyes[0])
        if (eyes[:, 2] > -0.05).any() or not np.linalg.norm(normal):
            continue
        normal /= np.linalg.norm(normal)
        # The material draws both sides
        normal = -normal if normal @ eyes[0] >= 0 else normal
        up = np.linalg.inv(camera.turn)[1] @ normal
        light = 0.66 + 0.3 * max(0.0, up) + 0.14 * abs(normal[2]) - (0.12 if up < -0.5 else 0)
        glow = 1 - image[..., 3:] / 255
        lit = np.concatenate([np.minimum(255, image[..., :3] * (light + (1 - light) * glow)), image[..., 3:]], -1)
        screen = np.stack([width / 2 - eyes[:, 0] / eyes[:, 2] * focal, height / 2 + eyes[:, 1] / eyes[:, 2] * focal], 1)
        for corners in ((0, 1, 2), (0, 2, 3)):
            fill(canvas, depth, screen[list(corners)], -eyes[list(corners), 2], uv[list(corners)], lit, 1.0)


def panel(shapes, camera: Camera, is_world: bool, text: str) -> Image.Image:
    canvas = ground(WIDTH * SMOOTH, HEIGHT * SMOOTH, is_world)
    draw(canvas, shapes, camera)
    image = Image.fromarray(canvas.reshape(HEIGHT, SMOOTH, WIDTH, SMOOTH, 3).mean((1, 3)).astype(np.uint8))
    if is_world:
        for x, y in [(offset, 0) for offset in range(-4, 5)] + [(0, offset) for offset in range(-4, 5)]:
            image.putpixel((WIDTH // 2 + x, HEIGHT // 2 + y), (255, 255, 255))
    write(image, (8, 6), text)
    return image


# ---------------------------------------------------------------- Scenes

EYES = Camera(np.eye(3), np.zeros(3), 70)


def from_side(name: str) -> Camera:
    """The same view as in the picture for Java: there the item is the middle, here the eyes."""
    camera = SIDES[name]
    middle = np.array((0.56, -0.52, -0.72)) * AWAY
    small = np.eye(3) / AWAY
    return Camera(camera.turn @ small, camera.move - camera.turn @ small @ middle, camera.fov)


def shot(name: str, ticks: float) -> dict:
    left = (PAUSES[name] - ticks) / 20
    return {"cooldowns": dict(zip(cooldowns_of(name), (left, left + PAUSES[name] / 20))), "attack": ticks / 6 if ticks < 6 else 0}


# What is on the sheet: text and what the client knows
GUN = [("in Ruhe", 0), ("Schuss", 0.2), ("Schuss, 0,06 s", 1.2), ("Schuss, 0,13 s", 2.6), ("Aufladen", 0.55), ("Aufladen", 0.9)]
WORK = {WORKS: 1.0}


def moments(name: str) -> list:
    if name in PAUSES:
        ticks = [tick if tick >= 1 or not tick or "Aufladen" not in text else tick * PAUSES[name] for text, tick in GUN]
        return [(text, Moment(0, **(shot(name, tick) if tick else {}))) for (text, _), tick in zip(GUN, ticks)]
    if name == "gravity_laser":
        return [(f"in Ruhe, {index * 0.4:.1f} s".replace(".", ","), Moment(index * 0.4)) for index in range(6)]
    if name == "mining_drill":
        drills = [(f"bohrt, {index * 0.05:.2f} s".replace(".", ","), index) for index in range(1, 6)]
        return [("in Ruhe", Moment(1))] + [
            (text, Moment(1, WORK, index / 6, before={"v.angle": 22.5 * (index - 1)})) for text, index in drills
        ]
    rest = [("in Ruhe, hell", Moment(0)), ("in Ruhe, dunkel", Moment(1.5))]
    return rest + [(f"an, {index * 0.3:.1f} s".replace(".", ","), Moment(index * 0.3, WORK)) for index in range(4)]


SKIN, SHIRT, TROUSERS = (0xC6, 0x8E, 0x6C), (0x3A, 0x6E, 0x9E), (0x3A, 0x3F, 0x5C)


def player(slot: str, is_aimed: bool) -> list:
    """Head, body, legs and arms in blocks; the one that holds something is lifted, with a gun both."""
    boxes = [(SKIN, (-4, 24, -4), (4, 32, 4)), (SHIRT, (-4, 12, -2), (4, 24, 2)), (TROUSERS, (-4, 0, -2), (4, 12, 2))]
    found = [(points / 16, *rest) for color, low, high in boxes for points, *rest in plain(color, low, high)]
    for hand, side in (("main_hand", 1), ("off_hand", -1)):
        usual = HOLDING if hand == slot else (0, 0, 0)
        place = joint(SHOULDERS[hand], rotation=(AIMING if hand == slot else SUPPORT) if is_aimed else usual)
        low, high = sorted((side * 4, side * 8))
        for color, bottom, top in ((SHIRT, 16, 24), (SKIN, 12, 16)):
            for points, *rest in plain(color, (low, bottom, -2), (high, top, 2)):
                found.append((np.array([at(place, point) for point in points]) / 16, *rest))
    return found


def outside(yaw: float, away: float = 2.9) -> Camera:
    """Looks at somebody who looks along -Z."""
    turn = turned(0, 12) @ turned(1, yaw)
    return Camera(turn, np.array([0, 0, -away]) - turn @ np.array([0, 1.05, -0.25]), 42)


def third(name: str, yaw: float, text: str, slot: str = "main_hand", **known) -> Image.Image:
    held = Held(name, Moment(0, slot=slot, is_first=False, **known))
    return panel([*player(slot, slot == "main_hand" and f"cyberente:{name}" in aimed()), *faces(held)], outside(yaw), False, text)


def signal(length: int, pitch: float) -> int:
    """What the plugin says with the leg of the armor stand."""
    return length * 10000 + round((pitch + 90) * 2) * 16


def bolt(name: str, length: int, time: float, camera: Camera, text: str, is_world: bool = False, start=(0, 0, 0)) -> Image.Image:
    """It flies along -Z from ``start``."""
    held = Held(name, Moment(slot="head", is_first=False, skin_id=signal(length, 0), before={"v.time": time}, delta=0.0))
    x, y, z = start
    root = move(x * 16, y * 16, (z - length / 2) * 16)
    return panel(faces(held, root), camera, is_world, text)


def bolts() -> list:
    """In flight, seen by who shoots and from the side."""
    muzzle = (0.3, -0.25, -0.9)
    near = Camera(turned(0, 12) @ turned(1, 118), np.array([0, 0, -3.2]), 50)
    own = [bolt("laser_bolt", 24, 0.15 * part, EYES, f"Flug von hinten, {round(part * 100)} %", True, muzzle) for part in (0.03, 0.2, 0.5)]
    texts = {"laser_bolt": "Laser Gun", "laser_bolt_rifle": "Lasergewehr", "laser_bolt_vehicle": "Fahrzeuge"}
    # Half of the way is done: it is at the armor stand
    return own + [bolt(name, 24, 0.075, near, f"Geschoss: {text}", start=(0, 0, 12)) for name, text in texts.items()]


def sheet(path: Path) -> None:
    rows = []
    for name, title in NAMES.items():
        shown = [(f"{title}: {text}" if index == 0 else text, Held(name, moment)) for index, (text, moment) in enumerate(moments(name))]
        rows.append([panel(faces(held), from_side(name), False, text) for text, held in shown])
        rows.append([panel(faces(held), EYES, True, "") for _, held in shown])
    rows.append(
        [
            third("laser_gun", 215, "Andere sehen: Laser Gun"),
            third("laser_gun_shot", 215, "Schuss"),
            third("laser_rifle", 215, "Lasergewehr"),
            third("mining_drill_on", 215, "Bohrer", attack=0.3),
            third("mining_laser_on", 215, "Mining-Laser an"),
            third("gravity_laser", 215, "Gravitationslaser"),
        ]
    )
    rows.append(
        [
            third("laser_rifle", 120, "Lasergewehr"),
            third("laser_rifle", 20, "von hinten"),
            third("gravity_laser", 145, "in der linken Hand", "off_hand"),
            *(
                panel(faces(Held(name, Moment(1, slot="off_hand"))), EYES, True, "in der linken Hand")
                for name in ("laser_gun", "gravity_laser", "mining_drill")
            ),
        ]
    )
    rows.append(bolts())
    image = Image.new("RGB", (WIDTH * 6, HEIGHT * len(rows)), EMPTY)
    for y, row in enumerate(rows):
        for x, one in enumerate(row):
            image.paste(one, (x * WIDTH, y * HEIGHT))
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    sheet(ROOT / "images/weapons-bedrock.png")
