#!/usr/bin/env python3
"""
Draws the armoured car with its turret as a Bedrock client shows it, from the finished files of the pack:
``images/turret-bedrock.png``. ``bedrock_hand.py`` evaluates them. It is no Bedrock client, what only a real one can show is in
docs/development.md.

Run from the repo root: ``python3 -I scripts/bedrock_turret_preview.py``. Only the previews need Pillow and NumPy.
"""

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from car_render import turret_quads  # noqa: E402
from device_preview import SMOOTH, Camera, fill, turned, write  # noqa: E402
from generate_car import DRIVERS  # noqa: E402
from test_bedrock_turret import TICK, look, seat, signal  # noqa: E402

WIDTH, HEIGHT = 330, 230
SKY, GRASS = (0x8F, 0xB4, 0xD8), ((0x5C, 0x7A, 0x48), (0x64, 0x84, 0x4F))
NEAR = 0.06
DRIVER = DRIVERS["armored"]
# Above the ground; a bit more or less on a real device
EYES = 1.6


def bedrock(skin_id: int, color: str = "red", **more):
    """(corners, pixels of the texture, texture) of each side, the middle of the car is (0, 0, 0) and its front -Z."""
    held = look(skin_id, name=f"car_armored_{color}", **more)
    image = np.asarray(Image.open(held.texture()).convert("RGBA")).astype(float)
    larger = image.shape[0] / held.texture_size()
    return [(np.array(points, float), np.array(uv, float) * larger, image) for points, uv in held.faces(seat())]


def java(yaw: float, pitch: float, color: str = "red"):
    return [(np.array(points, float), np.array(uv, float), np.array(image, float)) for points, uv, image in turret_quads(color, yaw, pitch)]


def turned_around(shapes: list, heading: float) -> list:
    """:param heading: of the car, above 0 = to the right"""
    turn = turned(1, -heading)
    return [(points @ turn.T, uv, image) for points, uv, image in shapes]


def meadow() -> list:
    return [
        (np.array([(x, 0, z), (x + 1, 0, z), (x + 1, 0, z + 1), (x, 0, z + 1)], float), np.zeros((4, 2)), np.ones((1, 1, 4)) * (*GRASS[(x + z) % 2], 255.0))
        for x in range(-14, 14)
        for z in range(-14, 14)
    ]


def in_front(eyes: np.ndarray, uv: np.ndarray) -> tuple:
    """Without what is behind the eyes."""
    points, places = [], []
    for index in range(len(eyes)):
        one, other = eyes[index - 1], eyes[index]
        if (one[2] < -NEAR) != (other[2] < -NEAR):
            part = (-NEAR - one[2]) / (other[2] - one[2])
            points.append(one + (other - one) * part)
            places.append(uv[index - 1] + (uv[index] - uv[index - 1]) * part)
        if other[2] < -NEAR:
            points.append(other)
            places.append(uv[index])
    return np.array(points), np.array(places)


def draw(shapes: list, camera: Camera) -> np.ndarray:
    height, width = HEIGHT * SMOOTH, WIDTH * SMOOTH
    canvas = np.ones((height, width, 1)) * np.array(SKY, float)
    depth = np.full((height, width), np.inf)
    focal = height / 2 / math.tan(math.radians(camera.fov / 2))
    glass = []
    for points, uv, image in shapes:
        eyes = points @ camera.turn.T + camera.move
        normal = np.cross(eyes[3] - eyes[1], eyes[2] - eyes[0])
        long = np.linalg.norm(normal)
        low, high = np.floor(uv.min(0)).astype(int), np.ceil(uv.max(0)).astype(int)
        cut = image[max(0, low[1]) : max(high[1], low[1] + 1), max(0, low[0]) : max(high[0], low[0] + 1), 3]
        is_glass = bool(((cut > 0) & (cut < 255)).any())
        # The material of the car draws one side only, that of the glass both
        if not long or normal @ eyes[0] >= 0 and not is_glass and image.shape[0] > 1:
            continue
        normal /= long
        up = abs(np.linalg.inv(camera.turn)[1] @ normal) if is_glass else np.linalg.inv(camera.turn)[1] @ normal
        light = 1.0 if image.shape[0] == 1 else 0.66 + 0.3 * max(0.0, up) + 0.14 * abs(normal[2]) - (0.12 if up < -0.5 else 0)
        eyes, uv = in_front(eyes, uv)
        if len(eyes) < 3:
            continue
        screen = np.stack([width / 2 - eyes[:, 0] / eyes[:, 2] * focal, height / 2 + eyes[:, 1] / eyes[:, 2] * focal], 1)
        pieces = [(screen[[0, i, i + 1]], -eyes[[0, i, i + 1], 2], uv[[0, i, i + 1]]) for i in range(1, len(eyes) - 1)]
        if is_glass:
            glass.append((eyes[:, 2].mean(), pieces, image, light))
            continue
        for piece in pieces:
            fill(canvas, depth, *piece, image, light)
    for _, pieces, image, light in sorted(glass, key=lambda each: each[0]):
        over = canvas.copy()
        for piece in pieces:
            fill(over, depth.copy(), *piece, image, light)
        canvas = canvas * 0.7 + over * 0.3
    return canvas


def panel(shapes: list, camera: Camera, text: str, aim: bool = False) -> Image.Image:
    canvas = draw(meadow() + shapes, camera)
    image = Image.fromarray(canvas.reshape(HEIGHT, SMOOTH, WIDTH, SMOOTH, 3).mean((1, 3)).astype(np.uint8))
    if aim:
        for x, y in [(offset, 0) for offset in range(-5, 6)] + [(0, offset) for offset in range(-5, 6)]:
            image.putpixel((WIDTH // 2 + x, HEIGHT // 2 + y), (255, 255, 255))
    write(image, (9, 7), text, color="black")
    write(image, (8, 6), text)
    return image


def outside(yaw: float, pitch: float = 20, away: float = 6.4, middle: tuple = (0, 1.3, 0), fov: float = 42) -> Camera:
    """:param yaw: where it stands: 0 = behind the car, 180 = in front of it"""
    turn = turned(0, pitch) @ turned(1, yaw)
    return Camera(turn, np.array([0, 0, -away]) - turn @ np.array(middle, float), fov)


def driver(view: tuple, behind: float = 0) -> Camera:
    """
    The eyes of the driver, who looks at (yaw, pitch) from the front of the car.

    :param behind: this far behind them (F5)
    """
    yaw, pitch = view
    turn = turned(0, pitch) @ turned(1, yaw)
    eyes = np.array([-DRIVER[0], EYES, -DRIVER[1]])
    return Camera(turn, np.array([0, 0, -behind]) - turn @ eyes, 70 if not behind else 60)


def degrees(value: float) -> str:
    return f"{value:g}°"


POSES = (
    (0, 0, "nach vorne"),
    (45, 0, "45° rechts"),
    (90, 0, "90° rechts"),
    (180, 0, "nach hinten"),
    (-90, 0, "90° links"),
    (-30, -45, "45° hoch"),
)


def moving() -> list:
    """Three ticks between two signals, and the turret is never at rest."""
    yaws, held, shown = (0, 18, 36, 54, 72, 90), look(signal(0, 0)), []
    for index, yaw in enumerate(yaws[1:], 1):
        for picture in range(6):
            held = look(signal(yaw, 0), held.variables(), TICK / 3)
            if index in (3, 4) and picture % 2 == 1:
                shown.append(held.names["v.turret_yaw"])
    return shown


def drawn_at(yaw: float) -> list:
    """Between two signals."""
    return bedrock(signal(0, 0), before={"v.last_aim": 46.0, "v.from_yaw": yaw, "v.from_pitch": 0.0, "v.since": 0.0, "v.turret_yaw": yaw, "v.turret_pitch": 0.0})


def sheet(path: Path) -> None:
    rows = [
        [panel(bedrock(signal(yaw, pitch)), outside(145), f"{'Bedrock: ' if not index else ''}{text}") for index, (yaw, pitch, text) in enumerate(POSES)],
        [panel(java(yaw, pitch), outside(145), f"{'Java: ' if not index else ''}{text}") for index, (yaw, pitch, text) in enumerate(POSES)],
        [panel(bedrock(signal(yaw, pitch)), outside(-25, 32), f"{'Von hinten: ' if not index else ''}{text}") for index, (yaw, pitch, text) in enumerate(POSES)],
        [panel(drawn_at(yaw), outside(160, 38, 5.2), f"{'Drehung in Schritten: ' if not index else ''}{yaw:.0f}°") for index, yaw in enumerate(moving())],
        [
            panel(turned_around(bedrock(signal(60 - heading, 0), "blue"), heading), outside(180, 30), f"{'Blick fest, Auto dreht: ' if not index else ''}{degrees(heading)}")
            for index, heading in enumerate((0, 30, 60, 120, 180, 270))
        ],
    ]
    views = ((0, 0, "nach vorne"), (0, -22, "etwas hoch"), (30, -22, "rechts, hoch"), (-50, -10, "links"), (90, 0, "90° rechts"), (180, 0, "nach hinten"))
    rows.append(
        [panel(bedrock(signal(yaw, pitch)), driver((yaw, pitch)), f"{'Fahrer: ' if not index else ''}{text}", True) for index, (yaw, pitch, text) in enumerate(views)]
    )
    rows.append(
        [
            panel(bedrock(signal(yaw, min(pitch, 20))), driver((yaw, pitch + 12), 4.6), f"{'Fahrer, dritte Person: ' if not index else ''}{text}")
            for index, (yaw, pitch, text) in enumerate(((0, 0, "vorne"), (45, 0, "45° rechts"), (90, 0, "90° rechts"), (180, 0, "hinten"), (-90, 0, "90° links"), (20, 30, "runter")))
        ]
    )
    image = Image.new("RGB", (WIDTH * 6, HEIGHT * len(rows)))
    for y, row in enumerate(rows):
        for x, one in enumerate(row):
            image.paste(one, (x * WIDTH, y * HEIGHT))
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    sheet(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "images/turret-bedrock.png")
