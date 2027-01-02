#!/usr/bin/env python3
"""
Draws how the devices of device_motion.py move, from the finished files of the pack: it reads the item definitions, models and
animated textures the way the game does.

- ``images/weapon-animations.gif``: all devices at rest, at work and while they charge; on the left from the side, on the right as
  the player sees them, at 20 pictures a second like the game.
- ``images/weapon-animations.png``: the key frames.

Run from the repo root: ``python3 -I scripts/device_preview.py``. Only this preview needs Pillow and NumPy.
"""

import math
import sys
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from car_render import CORNERS  # noqa: E402
from item_models import Moment, model, path_of, read, shown  # noqa: E402

SMOOTH = 2  # drawn this much larger
EMPTY = (0x2A, 0x30, 0x3C)

# ---------------------------------------------------------------- Pictures


@cache
def frames(identifier: str) -> tuple:
    path = path_of(identifier, "textures", ".png")
    image = np.asarray(Image.open(path).convert("RGBA")).astype(float)
    size = image.shape[1]
    meta = path.with_name(f"{path.name}.mcmeta")
    animation = read(meta)["animation"] if meta.exists() else {}
    return [image[top : top + size] for top in range(0, image.shape[0], size)], animation


def texture(identifier: str, tick: int) -> np.ndarray:
    pictures, animation = frames(identifier)
    ticks = animation.get("frametime", 1)
    index, part = divmod(tick / ticks, 1)
    now, after = pictures[int(index) % len(pictures)], pictures[(int(index) + 1) % len(pictures)]
    return now * (1 - part) + after * part if animation.get("interpolate") else now


# ---------------------------------------------------------------- Drawing


def turned(axis: int, degrees: float) -> np.ndarray:
    a, b = [(1, 2), (2, 0), (0, 1)][axis]
    matrix = np.eye(3)
    matrix[a, a] = matrix[b, b] = math.cos(math.radians(degrees))
    matrix[b, a] = math.sin(math.radians(degrees))
    matrix[a, b] = -matrix[b, a]
    return matrix


def quads(identifier: str, view: str, tick: int):
    """Four corners in blocks where the hand holds it, where they are in the picture, the picture, and whether it glows."""
    data = model(identifier)
    hold = data["display"][view]
    rotation = turned(0, hold["rotation"][0]) @ turned(1, hold["rotation"][1]) @ turned(2, hold["rotation"][2])
    pictures = {f"#{key}": value for key, value in data["textures"].items()}
    for box in data["elements"]:
        low, high = np.array(box["from"]), np.array(box["to"])
        turn = box.get("rotation")
        for side, face in box["faces"].items():
            points = np.array([[(low, high)[corner[i]][i] for i in range(3)] for corner in CORNERS[side]], float)
            if turn:
                origin = np.array(turn["origin"])
                points = (points - origin) @ turned("xyz".index(turn["axis"]), turn["angle"]).T + origin
            points = (points / 16 - 0.5) * hold["scale"] @ rotation.T + np.array(hold["translation"]) / 16
            picture = texture(pictures[face["texture"]], tick)
            u0, v0, u1, v1 = (value * picture.shape[0] / 16 for value in face["uv"])
            yield points, np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)]), picture, box.get("light_emission", 0) > 0


@dataclass(frozen=True)
class Camera:
    """:param turn, move: from the place of the item to the eyes, which look along -Z"""

    turn: np.ndarray
    move: np.ndarray
    fov: float


# As in the game: the item is held at this place in front of the eyes
FIRST_PERSON = Camera(np.eye(3), np.array([0.56, -0.52, -0.72]), 70)


def side(across: float, away: float) -> Camera:
    """From the left. Every device has another length, so it is moved into the middle."""
    return Camera(turned(0, 16) @ turned(1, 118), np.array([across, -0.09, -away]), 36)


SIDES = {
    "laser_gun": side(0, 1.25),
    "laser_smg": side(0.05, 1.4),
    "laser_rifle": side(0.12, 1.75),
    "gravity_laser": side(0.03, 1.25),
    "mining_drill": side(0.13, 1.5),
    "mining_laser": side(0.03, 1.25),
}


def draw(canvas: np.ndarray, name: str, camera: Camera, moment: Moment) -> None:
    """Into rows of (r, g, b) floats."""
    height, width = canvas.shape[:2]
    depth = np.full((height, width), np.inf)
    focal = height / 2 / math.tan(math.radians(camera.fov / 2))
    item = "iron_pickaxe" if name == "mining_drill" else "breeze_rod"
    view = "firstperson_righthand"
    for identifier in shown(item, f"cyberente:{name}", view, moment):
        for points, uv, picture, glows in quads(identifier, view, moment.tick):
            eyes = points @ camera.turn.T + camera.move
            if (eyes[:, 2] > -0.05).any():
                continue
            normal = np.cross(eyes[3] - eyes[1], eyes[2] - eyes[0])
            if normal @ eyes[0] >= 0:
                continue
            normal /= np.linalg.norm(normal) or 1
            up = np.linalg.inv(camera.turn)[1] @ normal
            light = 1.0 if glows else 0.66 + 0.3 * max(0.0, up) + 0.14 * abs(normal[2]) - (0.12 if up < -0.5 else 0)
            screen = np.stack([width / 2 - eyes[:, 0] / eyes[:, 2] * focal, height / 2 + eyes[:, 1] / eyes[:, 2] * focal], 1)
            for corners in ((0, 1, 2), (0, 2, 3)):
                fill(canvas, depth, screen[list(corners)], -eyes[list(corners), 2], uv[list(corners)], picture, light)


def fill(canvas, depth, screen, far, uv, picture, light: float) -> None:
    height, width = depth.shape
    (x0, y0), (x1, y1) = np.floor(screen.min(0)).astype(int), np.ceil(screen.max(0)).astype(int)
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, width), min(y1, height)
    (ax, ay), (bx, by), (cx, cy) = screen
    area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    if x0 >= x1 or y0 >= y1 or abs(area) < 1e-9:
        return
    y, x = np.mgrid[y0:y1, x0:x1] + 0.5
    b = ((x - ax) * (cy - ay) - (y - ay) * (cx - ax)) / area
    c = ((bx - ax) * (y - ay) - (by - ay) * (x - ax)) / area
    weights = np.stack([1 - b - c, b, c], -1)
    inside = (weights >= -1e-6).all(-1)
    near = weights / far
    distance = 1 / np.where(inside, near.sum(-1), 1)
    place = (near @ uv) * distance[..., None]
    limit = picture.shape[0] - 1
    pixels = picture[np.clip(place[..., 1].astype(int), 0, limit), np.clip(place[..., 0].astype(int), 0, limit)]
    seen = inside & (pixels[..., 3] > 25) & (distance < depth[y0:y1, x0:x1])
    depth[y0:y1, x0:x1][seen] = distance[seen]
    canvas[y0:y1, x0:x1][seen] = np.minimum(255, pixels[..., :3] * light)[seen]


# ---------------------------------------------------------------- Scenes

NAMES = {
    "laser_gun": "Laser Gun",
    "laser_smg": "Laser-SMG",
    "laser_rifle": "Lasergewehr",
    "gravity_laser": "Gravitationslaser",
    "mining_drill": "Bohrer",
    "mining_laser": "Mining-Laser",
}
# Ticks between two shots without upgrades
PAUSES = {"laser_gun": 15, "laser_smg": 4, "laser_rifle": 50}
SHOTS = {"laser_gun": (30, 45, 60), "laser_smg": tuple(range(30, 70, 4)), "laser_rifle": (30,)}
KEYS = {"mining_drill": "key.attack", "mining_laser": "key.use"}
WORK = range(30, 90)
LENGTH = 120


def moment(name: str, tick: int) -> tuple:
    """(what the client knows at this tick, what the picture says about it)"""
    if name in SHOTS:
        since = [tick - shot for shot in SHOTS[name] if 0 <= tick - shot < PAUSES[name]]
        if since:
            text = "Schuss" if since[0] < 5 else "Aufladen"
            return Moment(tick, cooldown=1 - since[0] / PAUSES[name]), text
    if name in KEYS and tick in WORK:
        return Moment(tick, keys=frozenset([KEYS[name]])), "bohrt" if name == "mining_drill" else "an"
    return Moment(tick), "in Ruhe"


@cache
def font(size: int):
    return ImageFont.load_default(size)


def ground(width: int, height: int, is_world: bool) -> np.ndarray:
    if not is_world:
        return np.ones((height, width, 1)) * np.array(EMPTY)
    # Wall and floor of a cave, a target in the middle
    y, x = np.mgrid[0:height, 0:width]
    size = height // 9
    stone = 92 + 12 * ((x // size * 7 + y // size * 13) % 5 - 2) / 2 - 10 * ((x % size < 2) | (y % size < 2))
    stone = np.where(y > height * 0.62, stone * 0.72, stone)
    picture = np.repeat(stone[..., None], 3, -1)
    half = height // 11
    target = (abs(x - width / 2) < half) & (abs(y - height / 2) < half * 1.3)
    picture[target] = (0x7A, 0x9A, 0x58)
    return picture


def panel(name: str, camera: Camera, now: Moment, width: int, height: int) -> Image.Image:
    canvas = ground(width * SMOOTH, height * SMOOTH, camera is FIRST_PERSON)
    draw(canvas, name, camera, now)
    small = canvas.reshape(height, SMOOTH, width, SMOOTH, 3).mean((1, 3))
    image = Image.fromarray(small.astype(np.uint8))
    if camera is FIRST_PERSON:
        pen, x, y = ImageDraw.Draw(image), width // 2, height // 2
        pen.line((x - 4, y, x + 4, y), "white")
        pen.line((x, y - 4, x, y + 4), "white")
    return image


def write(image: Image.Image, place: tuple, text: str, size: int = 13, color: str = "white") -> None:
    ImageDraw.Draw(image).text(place, text, color, font(size))


def nearest(picture: np.ndarray, palette: np.ndarray) -> np.ndarray:
    """The number of the most similar color for every pixel. Pillow only looks at a rough grid, which tints white."""
    colors, places = np.unique(picture.reshape(-1, 3), axis=0, return_inverse=True)
    distance = ((colors[:, None].astype(int) - palette[None]) ** 2).sum(-1)
    return distance.argmin(1)[places].reshape(picture.shape[:2])


def palette_of(pictures: list) -> np.ndarray:
    """One for all pictures, so nothing flickers that does not flicker in the game: half of it for the lights, half for the rest."""
    pixels = np.concatenate([np.asarray(picture).reshape(-1, 3) for picture in pictures[::6]] + [np.asarray(pictures[31]).reshape(-1, 3)])
    spread = pixels.max(1).astype(int) - pixels.min(1)
    colors = []
    for part, count in ((np.unique(pixels[spread > 70], axis=0), 135), (np.unique(pixels[spread <= 70], axis=0), 120)):
        sample = Image.fromarray(part[None].astype(np.uint8), "RGB").quantize(count, Image.Quantize.MEDIANCUT)
        colors += sample.getpalette()[: count * 3]
    return np.array(colors).reshape(-1, 3)


def film(path: Path, height: int = 200) -> None:
    left, eyes = height * 2, height * 16 // 9
    pictures = []
    for tick in range(LENGTH):
        image = Image.new("RGB", (left + eyes, height * len(NAMES)))
        for row, name in enumerate(NAMES):
            now, text = moment(name, tick)
            image.paste(panel(name, SIDES[name], now, left, height), (0, row * height))
            image.paste(panel(name, FIRST_PERSON, now, eyes, height), (left, row * height))
            write(image, (8, row * height + 6), NAMES[name])
            write(image, (8, (row + 1) * height - 20), text, 11, "#b8c4d6")
        pictures.append(image)
    palette = palette_of(pictures)
    small = [nearest(np.asarray(picture), palette) for picture in pictures]
    # Only what changes is saved, the rest is transparent
    same = 255
    changes = [small[0], *(np.where(now == before, same, now) for before, now in zip(small, small[1:]))]
    images = [Image.fromarray(change.astype(np.uint8), "P") for change in changes]
    for image in images:
        image.putpalette(palette.flatten().tolist())
    images[0].save(path, save_all=True, append_images=images[1:], duration=50, loop=0, disposal=1, transparency=same, optimize=False)
    print(f"{path}: {path.stat().st_size / 1e6:.1f} MB")


# Which ticks are on the sheet
KEY_FRAMES = {
    "laser_gun": (0, 30, 31, 33, 39, 44),
    "laser_smg": (0, 30, 31, 33, 34, 35),
    "laser_rifle": (0, 30, 31, 34, 50, 74),
    "gravity_laser": (0, 8, 16, 24, 32, 40),
    "mining_drill": (0, 30, 31, 32, 33, 34),
    "mining_laser": (0, 15, 30, 36, 42, 48),
}


def sheet(path: Path, height: int = 190) -> None:
    """Every device in two rows: from the side, and as the player sees it."""
    width = height * 16 // 9
    image = Image.new("RGB", (width * 6, height * 2 * len(NAMES)))
    for row, (name, ticks) in enumerate(KEY_FRAMES.items()):
        for column, tick in enumerate(ticks):
            now, text = moment(name, tick)
            place = (column * width, row * 2 * height)
            image.paste(panel(name, SIDES[name], now, width, height), place)
            image.paste(panel(name, FIRST_PERSON, now, width, height), (place[0], place[1] + height))
            since = f"{text}, {(tick - 30) / 20:.2f} s" if tick >= 30 and text != "in Ruhe" else f"{text}, {tick / 20:.2f} s"
            write(image, (place[0] + 8, place[1] + 6), f"{NAMES[name]}: {since}" if column == 0 else since)
    image.save(path, optimize=True)
    print(path)


if __name__ == "__main__":
    sheet(ROOT / "images/weapon-animations.png")
    if "--sheet" not in sys.argv:
        film(ROOT / "images/weapon-animations.gif")
