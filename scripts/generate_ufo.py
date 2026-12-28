#!/usr/bin/env python3
"""
Generates the UFO of the plugin (base item ``minecraft:paper``): a flying saucer with a glass dome and
a rotating ring underneath.

Java players see two item displays (transform ``FIXED``): ``cyberente:ufo`` is the hull without the
ring, ``cyberente:ufo_ring`` only the ring, which the plugin turns around the vertical axis. Both use
the convention of the car models (generate_car.py): 8 pixels per block, ``display.fixed`` scales by 2,
pixel 8 (the item's center) is at the display origin, so the model is drawn one block lower than the
ground below the UFO.

Bedrock has no display entities: an invisible armor stand (marker) wears ``cyberente:ufo`` on its head.
That attachable holds hull and ring; the ring is its own bone, turned by a looping animation.

Writes or updates:

- java/assets/cyberente/items/ufo.json, ufo_ring.json          item definitions of the displays
- java/assets/cyberente/models/item/ufo.json, ufo_ring.json    models
- java/assets/cyberente/textures/item/ufo.png                  texture atlas (both models)
- bedrock/models/entity/geometry.cyberente.ufo.geo.json        geometry
- bedrock/animations/cyberente.ufo.animation.json              on the head / spin the ring / hide
- bedrock/attachables/cyberente.ufo.json                       attachable
- bedrock/render_controllers/cyberente.ufo.render_controllers.json
                                                               translucent glass, glowing lamps, soft light
- bedrock/textures/entity/ufo.png                              texture atlas (same as Java)
- bedrock/textures/entity/ufo_light.png                        soft light
- bedrock/textures/item/ufo.png                                inventory icon (both editions)
- bedrock/textures/item_texture.json                           icon entry cyberente.ufo
- geysermc/geyser_mappings.json                                entries under minecraft:paper and nether_star

The UFO in the inventory is another item: a ``minecraft:nether_star`` with ``cyberente:ufo`` in its custom model data
(ShipItem in the plugin). Without the pack it looks like the star. ``generate_ships.py`` makes the other ships and the
colors of this one; run it afterwards.

Run from the repo root: ``python3 scripts/generate_ufo.py && pnpm generate:ships && pnpm format``; a file name as argument also writes a
preview.
No dependencies besides the standard library.
"""

import json
import math
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import bedrock_lights  # noqa: E402
import car_render  # noqa: E402

NAME = "ufo"
RING_NAME = "ufo_ring"
IDENTIFIER = f"cyberente:{NAME}"

# Java elements may only reach from -16 to 32 and the saucer is 5 blocks wide: same half size as the
# cars, scaled back up in the display settings.
JAVA_SCALE = 8.0  # pixels per block in the Java model

# Bedrock: the origin of the geometry is the feet of the armor stand marker. Same value as the cars
# (generate_car.py): it assumes the stand rides the plugin's baby pig seat, 0.3375 blocks above the
# ground. Not checked in game: if the UFO sits too high or too low on Bedrock, change only this value.
BEDROCK_Y_OFFSET = -5.4  # pixels

SPIN_SECONDS = 2.0  # one turn of the ring on Bedrock

# ---------------------------------------------------------------- Shape
#
# All coordinates are in blocks relative to the ground below the UFO's center: +Z is the front, +X the
# left side, Y goes up. A part is (role, x range, y range, z range, faces); faces = None means all six.
# Flat parts (a range of size 0) are single-sided glass panes, seen from outside only, so players in
# the dome have a free view.

SIDES = ("north", "east", "south", "west", "up", "down")


# Corners of a stepped circle with radius 1: up to this x the circle reaches out to the z beside it
STEPS = [(0.26, 1.0), (0.57, 0.87), (0.76, 0.76), (0.87, 0.57), (1.0, 0.26)]


def disc(radius: float) -> list:
    """A stepped, round disc as non-overlapping rectangles (x0, x1, z0, z1)."""
    rects = []
    inner = 0.0
    for x, z in STEPS:
        x0, x1, z1 = inner * radius, x * radius, z * radius
        rects += [(-x1, x1, -z1, z1)] if inner == 0 else [(-x1, -x0, -z1, z1), (x0, x1, -z1, z1)]
        inner = x
    return rects


def outline(radius: float) -> list:
    """The outer edge of disc(radius) as (normal axis, sign, distance, from, to)."""
    segments = []
    inner = 0.0
    for along, distance in STEPS:
        a, b, d = inner * radius, along * radius, distance * radius
        segments += [(d, -b, b)] if inner == 0 else [(d, a, b), (d, -b, -a)]
        inner = along
    return [(axis, sign, d, t0, t1) for axis in "xz" for sign in (1, -1) for d, t0, t1 in segments]


def subtract(rect, hole) -> list:
    """The parts of a rectangle outside another one."""
    x0, x1, z0, z1 = rect
    hx0, hx1, hz0, hz1 = max(x0, hole[0]), min(x1, hole[1]), max(z0, hole[2]), min(z1, hole[3])
    if hx0 >= hx1 or hz0 >= hz1:
        return [rect]
    pieces = [(x0, hx0, z0, z1), (hx1, x1, z0, z1), (hx0, hx1, z0, hz0), (hx0, hx1, hz1, z1)]
    return [p for p in pieces if p[1] - p[0] > 1e-9 and p[3] - p[2] > 1e-9]


def slab(role: str, radius: float, y0: float, y1: float) -> list:
    """A solid disc."""
    return [(role, (x0, x1), (y0, y1), (z0, z1), None) for x0, x1, z0, z1 in disc(radius)]


def edge_box(axis: str, sign: int, outer: float, depth: float, t0: float, t1: float) -> tuple:
    """(x range, z range) of a box along an outline segment, from outer - depth to outer."""
    normal = tuple(sorted((sign * (outer - depth), sign * outer)))
    return (normal, (t0, t1)) if axis == "x" else ((t0, t1), normal)


def base_ring(radius: float, y0: float, y1: float, thickness: float) -> list:
    """The metal ring at the foot of the dome."""
    parts = []
    for axis, sign, distance, t0, t1 in outline(radius):
        x, z = edge_box(axis, sign, distance, thickness, t0, t1)
        parts.append(("trim", x, (y0, y1), z, None))
    return parts


def dome() -> list:
    """The glass dome as a hollow shell: walls of each tier and the roof between two tiers."""
    # radius, y0, y1
    tiers = [(1.5, 1.2, 1.6), (1.36, 1.6, 1.95), (1.08, 1.95, 2.25), (0.66, 2.25, 2.42)]
    face_of = {("x", 1): "+x", ("x", -1): "-x", ("z", 1): "+z", ("z", -1): "-z"}
    parts = []
    for index, (radius, y0, y1) in enumerate(tiers):
        for axis, sign, distance, t0, t1 in outline(radius):
            x, z = edge_box(axis, sign, distance, 0, t0, t1)
            parts.append(("glass", x, (y0, y1), z, (face_of[axis, sign],)))
        roof = disc(radius)
        if index + 1 < len(tiers):
            for hole in disc(tiers[index + 1][0]):
                roof = [piece for rect in roof for piece in subtract(rect, hole)]
        parts += [("glass", (x0, x1), (y1, y1), (z0, z1), ("+y",)) for x0, x1, z0, z1 in roof]
    # The cap on top with its little lamp
    parts += slab("trim", 0.3, 2.42, 2.47)
    parts.append(("cyan", (-0.0625, 0.0625), (2.47, 2.6), (-0.0625, 0.0625), None))
    return parts


def rim_lights(radius: float) -> list:
    """Twelve small coloured lights around the rim, 1/16 block proud of it."""
    # (normal axis, sign, distance of the rim face, position along the face)
    places = [(axis, sign, radius, 0.0) for axis in "xz" for sign in (1, -1)]
    places += [
        (axis, sign, 0.87 * radius, t) for axis in "xz" for sign in (1, -1) for t in (-0.415 * radius, 0.415 * radius)
    ]

    def angle(place) -> float:
        axis, sign, distance, t = place
        x, z = (sign * distance, t) if axis == "x" else (t, sign * distance)
        return math.atan2(z, x)

    parts = []
    for index, (axis, sign, distance, t) in enumerate(sorted(places, key=angle)):
        role = ("red", "yellow", "blue")[index % 3]
        x, z = edge_box(axis, sign, distance + 0.0625, 0.125, t - 0.125, t + 0.125)
        parts.append((role, x, (0.7, 0.82), z, None))
    return parts


def ring_lights() -> list:
    """Eight glowing lights under the ring, alternating cyan and green so the rotation shows."""
    parts = []
    for index in range(8):
        angle = math.radians(45 * index)
        x, z = 1.25 * math.cos(angle), 1.25 * math.sin(angle)
        role = "cyan" if index % 2 == 0 else "green"
        parts.append((role, (x - 0.125, x + 0.125), (0.25, 0.35), (z - 0.125, z + 0.125), None))
    return parts


def struts() -> list:
    """Four fins on the hull that hold the dome."""
    parts = []
    for sign in (1, -1):
        along = tuple(sorted((sign * 1.5, sign * 1.95)))
        parts.append(("trim", along, (1.05, 1.18), (-0.09, 0.09), None))
        parts.append(("trim", (-0.09, 0.09), (1.05, 1.18), along, None))
    return parts


def front_line() -> list:
    """
    The blue line in the cockpit that shows the pilot where the front is: from the seat over the floor to the foot of the
    dome and up on it. It only lies on what is there. It is not painted into the picture of the hull, because that one
    takes the color of the UFO.
    """
    x, above = (-0.11, 0.11), 0.004
    foot = 1.55 - 0.15
    return [
        ("front_line", x, (1.05 + above, 1.05 + above), (0.2, foot - above), ("+y",)),
        ("front_line", x, (1.05 + above, 1.2 + above), (foot - above, foot - above), ("-z",)),
        ("front_line", x, (1.2 + above, 1.2 + above), (foot - above, 1.5), ("+y",)),
    ]


RIM_RADIUS = 2.4375  # plus the lights: 2.5

HULL = (
    slab("hull_dark", 1.7, 0.5, 0.58)
    + slab("hull_dark", 2.1, 0.58, 0.68)
    + slab("hull", RIM_RADIUS, 0.68, 0.84)
    + slab("hull", 2.2, 0.84, 0.95)
    + slab("hull", 1.9, 0.95, 1.05)
    + rim_lights(RIM_RADIUS)
    + struts()
    + front_line()
    + base_ring(1.55, 1.05, 1.2, 0.15)
    + dome()
)
# Only here is the lower step of the ring below y 0.35, so it stays clear of the lights
RING = slab("dark", 1.5, 0.35, 0.5) + slab("dark", 1.0, 0.2, 0.35) + ring_lights()

# Soft light on Bedrock, in blocks and like in the Java mod: around the lamps, and green below the UFO
LAMP_SHINE, RING_SHINE = 0.9, 0.8
SHINE_GAP = 0.14  # a little outside of the lamp
# Above the ground when it stands. Higher than in the mod: how high the armor stand sits is not exactly known
POOL_HEIGHT = 0.12
POOL_WIDTH = 6.0
SHINE_COLOR, POOL_COLOR = (0xD8, 0xF7, 0xFF), (0x7D, 0xFF, 0xB2)
# Goes up and down once in 2.5 seconds
SHINE_STRENGTH = "0.5 + 0.12 * math.sin(q.life_time * 144.0)"

GLOWING = {"red", "yellow", "blue", "cyan", "green", "front_line"}

# ---------------------------------------------------------------- Textures

ATLAS = 256

# Flat parts of the hull show one large picture each, seen from above or below, so that panels and rings go on over all
# boxes. All pictures are symmetric: it does not matter from which side a face is seen.
# role: (u, v, size in pixels, pixels per block); the center of the picture is the axis of the UFO
PLATES = {"hull": (0, 0, 160, 32), "hull_dark": (160, 0, 96, 22), "dark": (160, 96, 96, 31)}

# Sides: strips along the edge, their full height on every step. role: (v, height), all from u 0, 32 pixels per block
STRIPS = {"hull": (160, 8), "hull_dark": (168, 8), "dark": (176, 8), "trim": (184, 8)}
STRIP_WIDTH, STRIP_SCALE = 160, 32

# Everything else shows its whole tile on every face. role: (u, v, size)
TILES = {
    "glass": (0, 200, 32),
    "trim": (32, 200, 16),
    "red": (48, 200, 16),
    "yellow": (64, 200, 16),
    "blue": (80, 200, 16),
    "cyan": (96, 200, 16),
    "green": (112, 200, 16),
    "front_line": (128, 200, 16),
}
COLORS = {
    "hull": (0xC4, 0xCB, 0xD6),
    "hull_dark": (0x6E, 0x77, 0x88),
    "trim": (0x8A, 0x93, 0xA6),
    "glass": (0x8F, 0xDC, 0xF5),
    "dark": (0x3A, 0x41, 0x52),
    "red": (0xFF, 0x3B, 0x30),
    "yellow": (0xFF, 0xD6, 0x2E),
    "blue": (0x3D, 0x7B, 0xFF),
    "cyan": (0x30, 0xF2, 0xFF),
    "green": (0x4C, 0xFF, 0x6A),
    "front_line": (0x1E, 0x6B, 0xFF),
}
ACCENT = (0x2F, 0xC9, 0xE8)

# Glass: opacity (0-255), translucent so the players stay visible
GLASS_ALPHA = 46


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")


def write_png(path: Path, pixels) -> None:
    """pixels: list of rows, each a list of (r, g, b, a)."""
    raw = b"".join(b"\x00" + bytes(c for px in row for c in px) for row in pixels)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", len(pixels[0]), len(pixels), 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def r(value: float) -> float:
    return round(value, 4) + 0.0  # no "-0.0"


def shade(rgb, factor: float, alpha: int = 255) -> tuple:
    return (*(max(0, min(255, round(c * factor))) for c in rgb), alpha)


def noise(x: int, y: int, seed: int) -> float:
    """Fixed pseudo random number in 0..1, so every run writes the same texture."""
    return ((x * 73 + y * 151 + seed * 37) * 2654435761 % 2**32) / 2**32


def mix(a, b, part: float) -> tuple:
    return tuple(a[i] + (b[i] - a[i]) * part for i in range(3))


def plate(role: str, distance: float, angle: float, grain: float) -> tuple:
    """The metal at this distance (blocks) from the axis: panels between seams, rivets, gradients and coloured rings."""
    base = COLORS[role]
    # Twelve mirrored panels; 0 at the middle of a panel, 1 at its seam
    turn = abs((math.degrees(angle) % 30) - 15) / 15
    seam_width = 0.035 / max(distance, 0.2) / math.radians(15)
    near_seam = turn > 1 - seam_width
    factor = 0.96 + 0.025 * grain + 0.04 * math.cos(math.radians(math.degrees(angle) * 6))

    if role == "hull":
        rings = (1.62, 1.9, 2.2)
        factor *= 1.1 - 0.12 * (distance - 1.5)
        if 1.72 < distance < 1.79:
            return shade(ACCENT, 0.95 + 0.1 * grain)
        # A dark vent in every second panel
        panel = int(math.degrees(angle) % 360 // 30)
        if panel in (1, 4, 7, 10) and 1.98 < distance < 2.12 and turn < 0.5:
            return shade(COLORS["dark"], 1.25 if int(distance * 32) % 2 else 0.8)
        rivets = (2.02, 2.32)
    elif role == "hull_dark":
        rings = (1.7, 1.55)
        factor *= 0.9 + 0.15 * distance / 2.1
        rivets = (1.62, 1.95)
    else:
        rings = (1.0, 0.62)
        factor *= 1.15 - 0.2 * distance / 1.5
        # The glowing drive in the middle
        if distance < 0.5:
            return shade(mix((255, 255, 255), COLORS["cyan"], min(1, distance / 0.32)), 1.0 - 0.35 * max(0, distance - 0.32))
        if distance < 0.57:
            return shade(base, 0.6)
        rivets = (0.84, 1.42)

    if any(abs(distance - ring) < 0.02 for ring in rings) or near_seam:
        return shade(base, 0.7)
    if any(ring < distance - 0.02 < ring + 0.035 for ring in rings) or turn > 1 - 2 * seam_width:
        return shade(base, factor * 1.07)
    for ring in rivets:
        across = distance * math.radians(15) * (1 - turn)  # blocks from the seam
        if abs(distance - ring) < 0.035 and abs(across - 0.1) < 0.035:
            return shade(base, 1.28 if distance > ring else 0.68)
    return shade(base, factor)


def strip(role: str, x: float, y: int, height: int) -> tuple:
    """The side of a slab: light above, dark below, a seam every half block."""
    base = COLORS[role]
    if y == 0:
        return shade(base, 1.22)
    if y == height - 1:
        return shade(base, 0.6)
    from_seam = abs(x) % 0.5
    if from_seam < 0.032:
        return shade(base, 0.6)
    factor = 1.05 - 0.22 * y / (height - 1) + 0.04 * noise(int(abs(x) * 32), y, 5)
    if y == height // 2 and abs(from_seam - 0.1) < 0.02:
        factor = 1.3
    return shade(base, factor)


def tile(role: str, size: int) -> list:
    """Glass with a soft shine, a light with a bright center, the line in the cockpit, or plain metal with an edge."""
    rows = []
    for y in range(size):
        row = []
        for x in range(size):
            edge = min(x, y, size - 1 - x, size - 1 - y)
            if role == "glass":
                shine = 1 - y / (size - 1)
                row.append(shade(mix(COLORS[role], (255, 255, 255), 0.5 * shine**2), 1.0, round(GLASS_ALPHA + 45 * shine**2)))
            elif role == "front_line":
                # A light edge on both sides, so that it is seen in a blue UFO as well
                row.append(shade(mix(COLORS[role], (255, 255, 255), 0.85 if min(x, size - 1 - x) < 2 else 0), 1.0))
            elif role in GLOWING:
                distance = math.hypot(x - (size - 1) / 2, y - (size - 1) / 2) / (size / 2)
                row.append(shade(mix((255, 255, 255), COLORS[role], min(1, distance * 1.3)), 0.8 if edge == 0 else 1.0))
            else:
                row.append(shade(COLORS[role], 0.68 if edge == 0 else 1.18 if edge == 1 else 0.97 + 0.06 * noise(x, y, 3)))
        rows.append(row)
    return rows


def atlas() -> list:
    """The texture of both models."""
    atlas = [[(0, 0, 0, 0)] * ATLAS for _ in range(ATLAS)]
    for role, (u, v, size, scale) in PLATES.items():
        for y in range(size):
            for x in range(size):
                # Symmetric: every quarter is the mirrored first one
                dx, dz = abs(x + 0.5 - size / 2) / scale, abs(y + 0.5 - size / 2) / scale
                grain = noise(round(dx * scale), round(dz * scale), 7)
                atlas[v + y][u + x] = plate(role, math.hypot(dx, dz), math.atan2(dz, dx), grain)
    for role, (v, height) in STRIPS.items():
        for y in range(height):
            for x in range(STRIP_WIDTH):
                atlas[v + y][x] = strip(role, (x + 0.5 - STRIP_WIDTH / 2) / STRIP_SCALE, y, height)
    for role, (u, v, size) in TILES.items():
        for y, row in enumerate(tile(role, size)):
            atlas[v + y][u : u + size] = row
    return atlas


def textures() -> None:
    pixels = atlas()
    write_png(ROOT / f"java/assets/cyberente/textures/item/{NAME}.png", pixels)
    write_png(ROOT / f"bedrock/textures/entity/{NAME}.png", pixels)


def uv_of(role: str, side: str, x, y, z) -> tuple:
    """
    The part of the texture on a face, as (left, top, right, bottom) in pixels like in a Java model.

    ``x``, ``y`` and ``z`` are the ranges of the box in the model: north is -Z, east +X.
    """
    if side in ("up", "down") and role in PLATES:
        u, v, size, scale = PLATES[role]
        center = size / 2
        top, bottom = (z[0], z[1]) if side == "up" else (-z[1], -z[0])
        return (u + center + x[0] * scale, v + center + top * scale, u + center + x[1] * scale, v + center + bottom * scale)
    if side in ("north", "south", "east", "west") and role in STRIPS:
        v, height = STRIPS[role]
        left, right = {
            "north": (-x[1], -x[0]),
            "south": (x[0], x[1]),
            "west": (z[0], z[1]),
            "east": (-z[1], -z[0]),
        }[side]
        center = STRIP_WIDTH / 2
        return (center + left * STRIP_SCALE, v, center + right * STRIP_SCALE, v + height)
    u, v, size = TILES[role]
    return (u, v, u + size, v + size)


# ---------------------------------------------------------------- Java

# Front points north (-Z) like the cars: x and z are mirrored
JAVA_FACES = {"+x": "west", "-x": "east", "+y": "up", "-y": "down", "+z": "north", "-z": "south"}


def java_element(part) -> dict:
    role, (x0, x1), (y0, y1), (z0, z1), faces = part
    sides = SIDES if faces is None else [JAVA_FACES[face] for face in faces]
    box = ((-x1, -x0), (y0, y1), (-z1, -z0))
    # Java UVs are in 16ths of the texture
    uvs = {side: [r(c * 16 / ATLAS) for c in uv_of(role, side, *box)] for side in sides}
    element = {
        "from": [r(8 - x1 * JAVA_SCALE), r(y0 * JAVA_SCALE), r(8 - z1 * JAVA_SCALE)],
        "to": [r(8 - x0 * JAVA_SCALE), r(y1 * JAVA_SCALE), r(8 - z0 * JAVA_SCALE)],
        "faces": {side: {"uv": uv, "texture": "#ufo"} for side, uv in uvs.items()},
    }
    if role == "hull":
        # generate_ships.py colors it; without a tint in the item it stays as it is
        for face in element["faces"].values():
            face["tintindex"] = 0
    if role in GLOWING:
        element["shade"] = False
        element["light_emission"] = 15
    return element


def java_model(name: str, parts) -> None:
    write_json(
        ROOT / f"java/assets/cyberente/models/item/{name}.json",
        {
            "textures": {"ufo": f"cyberente:item/{NAME}", "particle": "#ufo"},
            "elements": [java_element(part) for part in parts],
            "display": {
                "gui": {"rotation": [30, 225, 0], "scale": [0.36, 0.36, 0.36]},
                "ground": {"translation": [0, 2, 0], "scale": [0.25, 0.25, 0.25]},
                # Item display in the plugin: twice the model, so full size
                "fixed": {"scale": [2, 2, 2]},
                "head": {"scale": [2, 2, 2]},
                "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.25, 0.25, 0.25]},
                "thirdperson_lefthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.25, 0.25, 0.25]},
                "firstperson_righthand": {"rotation": [0, 45, 0], "scale": [0.25, 0.25, 0.25]},
                "firstperson_lefthand": {"rotation": [0, 225, 0], "scale": [0.25, 0.25, 0.25]},
            },
        },
    )
    write_json(
        ROOT / f"java/assets/cyberente/items/{name}.json",
        {"model": {"type": "minecraft:model", "model": f"cyberente:item/{name}"}},
    )


def java_inventory() -> None:
    """The UFO in the inventory; generate_ships.py lists it with the other ships in nether_star.json."""
    write_json(
        ROOT / f"java/assets/cyberente/models/item/{NAME}_icon.json",
        {"parent": "minecraft:item/generated", "textures": {"layer0": f"cyberente:item/{NAME}_icon"}},
    )


def model_quads() -> list:
    """The whole UFO for the renderer of the cars, which reads the finished model files."""
    quads = []
    for points, uvs, texture in car_render.java_quads(NAME) + car_render.java_quads(RING_NAME):
        # Only the part on the face: the renderer tells glass from metal by the first pixel
        u, v = int(min(p[0] for p in uvs)), int(min(p[1] for p in uvs))
        right, bottom = math.ceil(max(p[0] for p in uvs)), math.ceil(max(p[1] for p in uvs))
        part = [row[u:right] for row in texture[v:bottom]]
        quads.append((points, tuple((x - u, y - v) for x, y in uvs), part))
    return quads


def icon() -> list:
    """The saucer from the side in 32×32, drawn for this size: clear shapes, a dark outline, few colours."""
    size = 32
    icon = [[(0, 0, 0, 0)] * size for _ in range(size)]

    def ellipse(cx: float, cy: float, rx: float, ry: float, color, top: int = 0, bottom: int = size) -> None:
        for y in range(top, bottom):
            for x in range(size):
                dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                if dx * dx + dy * dy <= 1:
                    icon[y][x] = (*color(dx, dy), 255)

    def metal(role: str, bright: float, dark: float):
        return lambda dx, dy: shade(COLORS[role], bright + (dark - bright) * (dy + 1) / 2 - 0.12 * max(0, dx))[:3]

    def glass(dx, dy):
        return tuple(round(c) for c in mix((0xD8, 0xF6, 0xFF), (0x3F, 0x9F, 0xCC), min(1, max(0, (dx + dy + 1.1) / 1.7))))

    ellipse(16, 23, 8, 4, metal("dark", 1.3, 0.8))
    ellipse(16, 20.5, 12, 4.5, metal("hull_dark", 1.1, 0.8))
    ellipse(16, 18.5, 15, 4.5, metal("hull", 1.15, 0.72))
    ellipse(16, 16, 10, 2.6, metal("trim", 1.0, 0.75))
    ellipse(16, 15.5, 8.5, 10, glass, 0, 17)
    for x, y in ((11, 9), (10, 10), (10, 11), (12, 8), (9, 12)):
        icon[y][x] = (255, 255, 255, 255)
    for x, y, role in ((3, 18, "red"), (8, 20, "yellow"), (15, 21, "blue"), (22, 20, "red"), (27, 18, "yellow")):
        for dx in range(2):
            icon[y][x + dx] = (*COLORS[role], 255)
            icon[y - 1][x + dx] = (*(round(c) for c in mix(COLORS[role], (255, 255, 255), 0.45)), 255)
    for x, role in ((11, "cyan"), (15, "green"), (19, "cyan")):
        for dx in range(2):
            icon[25][x + dx] = (*COLORS[role], 255)

    outlined = [list(row) for row in icon]
    for y in range(size):
        for x in range(size):
            beside = [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
            if not icon[y][x][3] and any(0 <= i < size and 0 <= j < size and icon[j][i][3] for i, j in beside):
                outlined[y][x] = (24, 28, 40, 255)
    return outlined


def icons() -> None:
    picture = icon()
    write_png(ROOT / f"java/assets/cyberente/textures/item/{NAME}_icon.png", picture)
    write_png(ROOT / f"bedrock/textures/item/{NAME}.png", picture)


def preview(path: Path) -> None:
    """The UFO from the front, from above and from below."""
    views = [
        car_render.shrink(car_render.render(model_quads(), 1200, 800, 190, 150, pitch, (0, 1.2, 0)), 2)
        for pitch in (16, 48, -32)
    ]
    paper = (38, 44, 60)
    rows = []
    for view in views:
        for row in view:
            rows.append([(*(round(paper[i] + (px[i] - paper[i]) * px[3] / 255) for i in range(3)), 255) for px in row])
    write_png(path, rows)


# ---------------------------------------------------------------- Bedrock

LIGHT_TEXTURE = f"textures/entity/{NAME}_light"

# Bedrock models look north (-Z), and in the geometry file "east" is the face at the smallest x
BEDROCK_FACES = {"+x": "east", "-x": "west", "+y": "up", "-y": "down", "+z": "north", "-z": "south"}


def bedrock_uv(role: str, side: str, box) -> dict:
    left, top, right, bottom = uv_of(role, side, *box)
    if side in ("up", "down"):
        # Seen from the other end than in Java
        left, top, right, bottom = right, bottom, left, top
    return {"uv": [r(left), r(top)], "uv_size": [r(right - left), r(bottom - top)]}


def bedrock_cube(part) -> dict:
    role, (x0, x1), (y0, y1), (z0, z1), faces = part
    sides = SIDES if faces is None else [BEDROCK_FACES[face] for face in faces]
    # The x axis of the file is mirrored
    box = ((x0, x1), (y0, y1), (-z1, -z0))
    return {
        "origin": [r(-x1 * 16), r(y0 * 16), r(-z1 * 16)],
        "size": [r((x1 - x0) * 16), r((y1 - y0) * 16), r((z1 - z0) * 16)],
        "uv": {side: bedrock_uv(role, side, box) for side in sides},
    }


def shine(parts, size: float) -> list:
    """The soft light around the lamps in these parts."""
    lights = []
    for role, x, y, z, _ in parts:
        if role not in GLOWING - {"front_line"}:
            continue
        middle = [sum(side) / 2 for side in (x, y, z)]
        distance = math.hypot(middle[0], middle[2])
        outside = 1 + SHINE_GAP / distance if distance else 1
        lights += bedrock_lights.shine((middle[0] * outside, middle[1], middle[2] * outside), size)
    return lights


def bedrock_geometry() -> None:
    def bone(name: str, cubes: list, parent: str = NAME) -> dict:
        # The pivot is on the vertical axis: the ring turns in place
        return {"name": name, "parent": parent, "pivot": [0, 0, 0], "cubes": cubes}

    def model(parts, glowing: bool) -> list:
        return [bedrock_cube(p) for p in parts if p[0] != "glass" and (p[0] in GLOWING) == glowing]

    def light(parts) -> list:
        return [bedrock_lights.cube(part, ATLAS) for part in parts]

    write_json(
        ROOT / f"bedrock/models/entity/geometry.cyberente.{NAME}.geo.json",
        {
            "format_version": "1.16.0",
            "minecraft:geometry": [
                {
                    "description": {
                        "identifier": f"geometry.cyberente.{NAME}",
                        "texture_width": ATLAS,
                        "texture_height": ATLAS,
                        "visible_bounds_width": 7,
                        "visible_bounds_height": 4,
                        "visible_bounds_offset": [0, 1, 0],
                    },
                    "bones": [
                        {
                            "name": NAME,
                            "binding": "c.item_slot == 'head' ? 'head' : q.item_slot_to_bone_name(c.item_slot)",
                            "pivot": [0, 0, 0],
                        },
                        # Own bones: the render controllers draw them in another way
                        bone("ufo_hull", model(HULL, False)),
                        bone("ufo_lamps", model(HULL, True)),
                        bone("ufo_ring", model(RING, False)),
                        bone("ufo_ring_lamps", model(RING, True), "ufo_ring"),
                        bone("ufo_glass", [bedrock_cube(p) for p in HULL if p[0] == "glass"]),
                        bone("ufo_shine", light(shine(HULL, LAMP_SHINE) + bedrock_lights.pool(POOL_HEIGHT, POOL_WIDTH))),
                        bone("ufo_ring_shine", light(shine(RING, RING_SHINE)), "ufo_ring"),
                    ],
                }
            ],
        },
    )


def bedrock_shared() -> None:
    write_json(
        ROOT / f"bedrock/animations/cyberente.{NAME}.animation.json",
        {
            "format_version": "1.8.0",
            "animations": {
                # On the head of the armor stand: full size, at the height of the ground
                f"animation.cyberente.{NAME}.head": {
                    "loop": True,
                    "bones": {NAME: {"position": [0, BEDROCK_Y_OFFSET, 0]}},
                },
                f"animation.cyberente.{NAME}.spin": {
                    "loop": True,
                    "animation_length": SPIN_SECONDS,
                    "bones": {"ufo_ring": {"rotation": {"0.0": [0, 0, 0], str(SPIN_SECONDS): [0, 360, 0]}}},
                },
                # In the hand or in first person: do not show it (5 blocks wide)
                f"animation.cyberente.{NAME}.hide": {"loop": True, "bones": {NAME: {"scale": 0}}},
            },
        },
    )
    write_json(
        ROOT / f"bedrock/render_controllers/cyberente.{NAME}.render_controllers.json",
        bedrock_lights.render_controllers(
            NAME,
            "ufo_glass",
            ["ufo_lamps", "ufo_ring_lamps"],
            {"ufo_shine": True, "ufo_ring_shine": True},
            SHINE_STRENGTH,
        ),
    )
    write_png(ROOT / f"bedrock/{LIGHT_TEXTURE}.png", bedrock_lights.texture(SHINE_COLOR, POOL_COLOR))


def bedrock_attachable(name: str, texture: str) -> None:
    """The UFO on the head of its stand-in; generate_ships.py uses it for the colors too."""
    write_json(
        ROOT / f"bedrock/attachables/cyberente.{name}.json",
        {
            "format_version": "1.10.0",
            "minecraft:attachable": {
                "description": {
                    "identifier": f"cyberente:{name}",
                    "materials": {
                        "default": "entity_alphatest_one_sided",
                        "glass": "entity_alphablend",
                        "light": bedrock_lights.LIGHT_MATERIAL,
                        "enchanted": "entity_alphatest_glint",
                    },
                    "textures": {
                        "default": texture,
                        "light": LIGHT_TEXTURE,
                        "enchanted": "textures/misc/enchanted_item_glint",
                    },
                    "geometry": {"default": f"geometry.cyberente.{NAME}"},
                    "scripts": {
                        "pre_animation": ["v.head = c.item_slot == 'head' && !c.is_first_person;"],
                        "animate": [{"head": "v.head"}, {"spin": "v.head"}, {"hide": "!v.head"}],
                    },
                    "animations": {
                        "head": f"animation.cyberente.{NAME}.head",
                        "spin": f"animation.cyberente.{NAME}.spin",
                        "hide": f"animation.cyberente.{NAME}.hide",
                    },
                    "render_controllers": [
                        f"controller.render.cyberente.{NAME}.lamps",
                        f"controller.render.cyberente.{NAME}",
                        f"controller.render.cyberente.{NAME}.lights",
                    ],
                }
            },
        },
    )


def item_texture_json() -> None:
    path = ROOT / "bedrock/textures/item_texture.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    # Worn by the stand-in, and in the inventory
    for icon in (NAME, f"held_{NAME}"):
        data["texture_data"][f"cyberente.{icon}"] = {"textures": f"textures/item/{NAME}"}
    write_json(path, data)


def geyser_mappings() -> None:
    path = ROOT / "geysermc/geyser_mappings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    paper = [d for d in data["items"].get("minecraft:paper", []) if d.get("model") != IDENTIFIER]
    paper.append(
        {
            "bedrock_identifier": IDENTIFIER,
            "model": IDENTIFIER,
            "type": "definition",
            "bedrock_options": {"allow_offhand": False},
        }
    )
    data["items"]["minecraft:paper"] = paper
    ships = [d for d in data["items"]["minecraft:nether_star"] if d["bedrock_identifier"] != f"cyberente:held_{NAME}"]
    data["items"]["minecraft:nether_star"] = [
        {
            "bedrock_identifier": f"cyberente:held_{NAME}",
            "model": "minecraft:nether_star",
            "type": "definition",
            "predicate": {"type": "match", "property": "custom_model_data", "value": IDENTIFIER},
            "bedrock_options": {"allow_offhand": True},
        },
        *ships,
    ]
    write_json(path, data)


if __name__ == "__main__":
    java_model(NAME, HULL)
    java_model(RING_NAME, RING)
    bedrock_geometry()
    bedrock_shared()
    bedrock_attachable(NAME, f"textures/entity/{NAME}")
    textures()
    java_inventory()
    icons()
    item_texture_json()
    geyser_mappings()
    if len(sys.argv) > 1:
        preview(Path(sys.argv[1]))
    print("UFO generated.")
