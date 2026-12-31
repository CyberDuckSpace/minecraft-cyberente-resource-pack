#!/usr/bin/env python3
"""
Generates the four spaceships of the plugin (``ship_scout``, ``ship_rescue``, ``ship_freighter``, ``ship_fighter``) in the
16 colors of the cars, and the UFO of ``generate_ufo.py`` in the same colors. The shapes are in ``ship_design.py``. The planes
(``plane_sport``, ``plane_travel``, ``plane_cargo``, ``plane_combat``, shapes in ``plane_design.py``) are made in the same way.

Java players with the pack see an item display (transform ``FIXED``) with the item model ``cyberente:<ship>_<color>``.
Bedrock has no display entities: an invisible armor stand wears the same item (base item ``minecraft:paper``), Geyser
makes an attachable of it. In the inventory a ship is a ``minecraft:nether_star`` with that name in its custom model data,
like the UFO; without the pack it looks like the star.

There is one texture per ship. Its painted parts are gray: Java colors them with a tint in the item definition, for
Bedrock there is a colored copy. Every face of the model has its own piece of the texture, equal faces share one.

Writes or updates:

- java/assets/cyberente/items/<ship>_<color>.json, ufo_<color>.json      item definitions of the displays
- java/assets/minecraft/items/nether_star.json                          the star, or the ship in the inventory
- java/assets/cyberente/models/item/ship/                               models, and one per icon
- java/assets/cyberente/textures/item/ship/                             textures and icons
- bedrock/models/entity/geometry.cyberente.<ship>.geo.json              geometry
- bedrock/animations/cyberente.ship.animation.json                      on the head / hide
- bedrock/attachables/cyberente.<ship>_<color>.json, cyberente.ufo_<color>.json
- bedrock/render_controllers/cyberente.ship.render_controllers.json     translucent glass, glowing lamps, fire
- bedrock/textures/entity/ship/, bedrock/textures/item/ship/            textures, icons
- bedrock/textures/item_texture.json, geysermc/geyser_mappings.json     entries of the ships

Run from the repo root after generate_ufo.py: ``python3 -I scripts/generate_ships.py && pnpm format``. With
``--preview <file>`` it only draws the finished files of the pack, with ``--preview-bedrock <file>`` those for Bedrock; both
draw the planes instead with ``=planes`` after them.
No dependencies besides the standard library.
"""

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import bedrock_lights  # noqa: E402
import generate_ufo as ufo  # noqa: E402
from car_render import cuboid, render, shrink  # noqa: E402
from generate_ufo import mix, noise, r, shade, write_json, write_png  # noqa: E402
from plane_design import PLANE_ENGINES, PLANES  # noqa: E402
from ship_design import ENGINES as SHIP_ENGINES  # noqa: E402
from ship_design import SHIPS  # noqa: E402

# A plane is made like a ship
CRAFTS = SHIPS | PLANES
ENGINES = SHIP_ENGINES | PLANE_ENGINES

# The colors of the concrete the ships are made of without the pack (CarColors in the plugin), as in generate_car.py
COLORS = {
    "red": (0x8E, 0x20, 0x20),
    "blue": (0x2C, 0x2E, 0x8F),
    "light_blue": (0x23, 0x89, 0xC6),
    "green": (0x49, 0x5B, 0x24),
    "yellow": (0xF0, 0xAF, 0x15),
    "orange": (0xE0, 0x61, 0x00),
    "purple": (0x64, 0x20, 0x9C),
    "pink": (0xD5, 0x65, 0x8E),
    "black": (0x1C, 0x1F, 0x26),
    "white": (0xCF, 0xD5, 0xD6),
    "gray": (0x4A, 0x4E, 0x54),
    "cyan": (0x15, 0x77, 0x88),
    "brown": (0x60, 0x3B, 0x1F),
    "light_gray": (0x7D, 0x7D, 0x73),
    "lime": (0x5E, 0xA8, 0x18),
    "magenta": (0xA9, 0x30, 0x9F),
}

# ---------------------------------------------------------------- Textures

PIXELS = 16  # per block, like Minecraft

# A tint can only make things darker: painted parts are stored darker by this and tinted lighter by it
HEADROOM = 1.25

METAL = {
    "hull": (0xB4, 0xBC, 0xC8),
    "white": (0xE4, 0xE9, 0xEE),
    "dark": (0x3A, 0x41, 0x52),
    "trim": (0x8A, 0x93, 0xA6),
    "signal": (0xC8, 0x24, 0x26),
    "yellow_paint": (0xE8, 0xB9, 0x24),
}
LIGHTS = {
    "red": (0xFF, 0x3B, 0x30),
    "yellow": (0xFF, 0xE2, 0x8A),
    "blue": (0x3D, 0x7B, 0xFF),
    "cyan": (0x30, 0xF2, 0xFF),
    "green": (0x4C, 0xFF, 0x6A),
    "orange": (0xFF, 0x8A, 0x1E),
}
# The fire of engines with this glow, as in the Java mod
FIRE = {"cyan": (0x59, 0xBF, 0xFF), "orange": (0xFF, 0x84, 0x26)}
GLASS = {"glass": (0x8F, 0xDC, 0xF5), "glass_green": (0x8C, 0xF0, 0xA8)}
PAINTED = ("paint", "container_paint")
CONTAINER = (0x9A, 0xA3, 0xAE)


def plating(x: int, y: int, width: int, height: int, side: str) -> float:
    """The brightness of a metal plate: light above, dark below, seams with rivets once per block."""
    if side == "side":
        factor = 1.06 - 0.2 * y / max(1, height - 1)
    else:
        factor = 1.05 if side == "top" else 0.8
    factor += 0.03 * (int(noise(x, y, 3) * 3) - 1)
    if min(width, height) < 4:
        return factor
    if y == 0:
        return factor * 1.14
    if y == height - 1:
        return factor * 0.78
    if x in (0, width - 1):
        return factor * (0.86 if side == "side" else 1.08)
    # Seams count from the middle, so both halves of a face look alike
    from_seam = abs(x + 0.5 - width / 2) % 16
    across = abs(y + 0.5 - height / 2) % 16
    if width > 20 and 8 <= from_seam < 9:
        return factor * 0.74
    if height > 20 and 8 <= across < 9:
        return factor * 0.74
    if width > 20 and 9 <= from_seam < 10:
        return factor * 1.1
    if min(width, height) >= 6 and y in (2, height - 3) and from_seam % 4 < 1 and from_seam > 9.5:
        return factor * 1.22
    return factor


def corrugated(x: int, y: int, width: int, height: int, side: str) -> float:
    """The wall of a container."""
    wave = (1.12, 1.0, 0.8, 0.92)[int(abs(x + 0.5 - width / 2)) % 4]
    return wave * (1.04 - 0.14 * y / max(1, height - 1)) * (0.95 if side == "top" else 1)


def light(rgb, x: int, y: int, width: int, height: int) -> tuple:
    distance = max(abs(x + 0.5 - width / 2) / width, abs(y + 0.5 - height / 2) / height) * 2
    return shade(mix((255, 255, 255), rgb, min(1.0, 0.35 + distance * 0.8)), 1.0)


def pixel(role: str, x: int, y: int, width: int, height: int, side: str) -> tuple:
    if role in PAINTED:
        factor = (plating if role == "paint" else corrugated)(x, y, width, height, side)
        return shade((255, 255, 255), min(1.0, factor / HEADROOM))
    if role in METAL:
        return shade(METAL[role], plating(x, y, width, height, side))
    if role == "container":
        return shade(CONTAINER, corrugated(x, y, width, height, side))
    if role in LIGHTS:
        return light(LIGHTS[role], x, y, width, height)
    if role in GLASS:
        shine = 1 - y / max(1, height - 1) if side == "side" else 0.7
        streak = 0.35 if side == "side" and (x + y) % 23 in (4, 5, 6, 9) else 0
        return shade(mix(GLASS[role], (255, 255, 255), min(1, 0.5 * shine**2 + streak)), 1.0, round(52 + 45 * shine**2 + 50 * streak))
    if role == "stripes":
        return shade((0xF2, 0xC2, 0x1C) if (x + y) % 8 < 4 else (0x22, 0x25, 0x2B), 1.0 if y else 1.15)
    if role == "vent":
        return shade((0x23, 0x28, 0x33), 1.5 if y % 3 == 0 else 0.8)
    if role == "heart":
        across, down = (x + 0.5 - width / 2) / width * 2.9, (height / 2 - y - 0.5) / height * 2.9 + 0.12
        inside = (across**2 + down**2 - 1) ** 3 - across**2 * down**3 < 0
        edge = x in (0, width - 1) or y in (0, height - 1)
        return shade((0xD8, 0x1F, 0x26) if inside else (0xF2, 0xF5, 0xF7), 0.82 if edge else 1.0)
    if role == "screen":
        return shade((0x1C, 0x5E, 0x74) if y % 2 else (0x3E, 0xE6, 0xF2), 1.0 if (x * 7 + y * 3) % 5 else 0.6)
    if role == "crate":
        board = 1.0 if y % 5 else 0.68
        return shade((0xA9, 0x7A, 0x42), board * (0.94 + 0.12 * noise(x // 3, y, 9)))
    if role == "cushion":
        return shade((0xD9, 0xB6, 0x4E), 0.8 + 0.35 * noise(x, y, 5))
    if role == "seat":
        return shade((0x4A, 0x2E, 0x2A), 0.75 if x in (0, width - 1) or y in (0, height - 1) else 1.12 if y % 4 == 1 else 1.0)
    raise ValueError(f"No texture for {role}")


FACES = {"+x": "side", "-x": "side", "+z": "side", "-z": "side", "+y": "top", "-y": "bottom"}


def face_pixels(part, face: str) -> tuple:
    """What is drawn on this face: (role, width, height, side) in pixels."""
    size_x, size_y, size_z = part.size
    width = size_z if face[1] == "x" else size_x
    height = size_z if face[1] == "y" else size_y
    return (part.role, max(1, round(width * PIXELS)), max(1, round(height * PIXELS)), FACES[face])


class Atlas:
    """Puts one picture for every kind of face next to each other. ``size``: the smallest texture, in pixels."""

    def __init__(self, parts, size: int = 64) -> None:
        pieces = {face_pixels(part, face) for part in parts for face in part.faces or FACES}
        self.size = size
        while not self.place(sorted(pieces, key=lambda piece: (-piece[2], -piece[1], piece))):
            self.size *= 2

    def place(self, pieces) -> bool:
        self.places = {}
        x = y = row = 0
        for piece in pieces:
            # One pixel around it repeats the edge: nothing of the neighbor shines through
            width, height = piece[1] + 2, piece[2] + 2
            if x + width > self.size:
                x, y, row = 0, y + row, 0
            if x + width > self.size or y + height > self.size:
                return False
            self.places[piece] = (x + 1, y + 1)
            x, row = x + width, max(row, height)
        return True

    def image(self, color=None, paint=pixel) -> list:
        """Painted parts in this color, or gray for the tint. ``paint`` draws one pixel of a role."""
        rows = [[(0, 0, 0, 0)] * self.size for _ in range(self.size)]
        for (role, width, height, side), (left, top) in self.places.items():
            for y in range(-1, height + 1):
                for x in range(-1, width + 1):
                    px = paint(role, min(max(x, 0), width - 1), min(max(y, 0), height - 1), width, height, side)
                    if color and role in PAINTED:
                        px = (*(round(px[i] * tint(color)[i] / 255) for i in range(3)), px[3])
                    rows[top + y][left + x] = px
        return rows

    def uv(self, part, face: str) -> tuple:
        """(left, top, right, bottom) in pixels."""
        piece = face_pixels(part, face)
        left, top = self.places[piece]
        return (left, top, left + piece[1], top + piece[2])


def tint(color) -> tuple:
    return tuple(min(255, round(c * HEADROOM)) for c in color)


# ---------------------------------------------------------------- Java

# Elements may only reach from -16 to 32 and the ships are up to 7 blocks long
JAVA_SCALE = 6.4
JAVA_DISPLAY = 16 / JAVA_SCALE
# The plugin puts pixel 8 one block above the ground, as with the cars and the UFO
JAVA_GROUND = 8 - JAVA_SCALE

# The front points north (-Z): x and z are mirrored
JAVA_FACES = {"+x": "west", "-x": "east", "+y": "up", "-y": "down", "+z": "north", "-z": "south"}


def java_point(point, scale: float = JAVA_SCALE, ground: float = JAVA_GROUND) -> list:
    return [8 - point[0] * scale, ground + point[1] * scale, 8 - point[2] * scale]


def java_element(part, atlas: Atlas, scale: float = JAVA_SCALE, ground: float = JAVA_GROUND) -> dict:
    center, half = java_point(part.center, scale, ground), [size / 2 * scale for size in part.size]
    element = {"from": [r(c - h) for c, h in zip(center, half)], "to": [r(c + h) for c, h in zip(center, half)]}
    if min(element["from"]) < -16 or max(element["to"]) > 32:
        raise ValueError(f"Too big for a Java model: {part}")
    if part.angle:
        element["rotation"] = {
            "origin": [r(c) for c in java_point(part.pivot or part.center, scale, ground)],
            "axis": part.axis,
            "angle": part.angle if part.axis == "y" else -part.angle,
        }
    element["faces"] = {
        JAVA_FACES[face]: {
            "uv": [r(value * 16 / atlas.size) for value in atlas.uv(part, face)],
            "texture": "#ship",
            **({"tintindex": 0} if part.role in PAINTED else {}),
        }
        for face in part.faces or FACES
    }
    if part.role in LIGHTS:
        element["shade"] = False
        element["light_emission"] = 15
    return element


def java_model(name: str, parts, atlas: Atlas) -> None:
    write_json(
        ROOT / f"java/assets/cyberente/models/item/ship/{name}.json",
        {
            "textures": {"ship": f"cyberente:item/ship/{name}", "particle": "#ship"},
            "elements": [java_element(part, atlas) for part in parts],
            "display": {
                "gui": {"rotation": [30, 225, 0], "scale": [0.36, 0.36, 0.36]},
                "ground": {"translation": [0, 2, 0], "scale": [0.3, 0.3, 0.3]},
                # Item display in the plugin: full size
                "fixed": {"scale": [JAVA_DISPLAY] * 3},
                "head": {"scale": [JAVA_DISPLAY] * 3},
                "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.3, 0.3, 0.3]},
                "thirdperson_lefthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.3, 0.3, 0.3]},
                "firstperson_righthand": {"rotation": [0, 45, 0], "scale": [0.3, 0.3, 0.3]},
                "firstperson_lefthand": {"rotation": [0, 225, 0], "scale": [0.3, 0.3, 0.3]},
            },
        },
    )
    write_png(ROOT / f"java/assets/cyberente/textures/item/ship/{name}.png", atlas.image())


def java_item(name: str, model: str, rgb) -> None:
    value = rgb[0] << 16 | rgb[1] << 8 | rgb[2]
    write_json(
        ROOT / f"java/assets/cyberente/items/{name}.json",
        {
            "model": {
                "type": "minecraft:model",
                "model": f"cyberente:item/{model}",
                "tints": [{"type": "minecraft:constant", "value": value}],
            }
        },
    )


def java_inventory(names) -> None:
    """Ships in the inventory: a nether star whose custom model data names one of them."""
    cases = []
    for name, icon in names:
        if icon.startswith("ship/"):
            write_json(
                ROOT / f"java/assets/cyberente/models/item/{icon}_icon.json",
                {"parent": "minecraft:item/generated", "textures": {"layer0": f"cyberente:item/{icon}_icon"}},
            )
        cases.append({"when": f"cyberente:{name}", "model": {"type": "minecraft:model", "model": f"cyberente:item/{icon}_icon"}})
    write_json(
        ROOT / "java/assets/minecraft/items/nether_star.json",
        {
            "model": {
                "type": "minecraft:select",
                "property": "minecraft:custom_model_data",
                "cases": cases,
                "fallback": {"type": "minecraft:model", "model": "minecraft:item/nether_star"},
            }
        },
    )


# ---------------------------------------------------------------- Bedrock

# The front points north (-Z) and the left side to +X; "west" is the face at the largest x there
BEDROCK_FACES = JAVA_FACES


def bedrock_cube(part, atlas: Atlas) -> dict:
    def point(position) -> list:
        return [position[0] * 16, position[1] * 16, -position[2] * 16]

    center, size = point(part.center), [value * 16 for value in part.size]
    cube = {"origin": [r(c - s / 2) for c, s in zip(center, size)], "size": [r(s) for s in size]}
    if part.angle:
        cube["pivot"] = [r(c) for c in point(part.pivot or part.center)]
        turned = part.angle if part.axis == "x" else -part.angle
        cube["rotation"] = [turned if axis == part.axis else 0 for axis in "xyz"]
    cube["uv"] = {}
    for face in part.faces or FACES:
        left, top, right, bottom = atlas.uv(part, face)
        if face[1] == "y":
            # Seen from the other end than in Java
            left, top, right, bottom = right, bottom, left, top
        cube["uv"][BEDROCK_FACES[face]] = {"uv": [left, top], "uv_size": [right - left, bottom - top]}
    return cube


def bedrock_geometry(name: str, parts, atlas: Atlas) -> None:
    def bone(bone_name: str, cubes: list, pivot=(0, 0, 0)) -> dict:
        return {"name": bone_name, "parent": "ship", "pivot": list(pivot), "cubes": cubes}

    def cubes(roles) -> list:
        return [bedrock_cube(part, atlas) for part in parts if part.role in roles]

    engine = ENGINES[name]
    fire = [bedrock_lights.cube(part, atlas.size) for part in bedrock_lights.fire(engine.nozzles(), engine.width())]
    solid = {part.role for part in parts} - set(GLASS) - set(LIGHTS)

    write_json(
        ROOT / f"bedrock/models/entity/geometry.cyberente.{name}.geo.json",
        {
            "format_version": "1.16.0",
            "minecraft:geometry": [
                {
                    "description": {
                        "identifier": f"geometry.cyberente.{name}",
                        "texture_width": atlas.size,
                        "texture_height": atlas.size,
                        "visible_bounds_width": 13,  # with the fire
                        "visible_bounds_height": 5,
                        "visible_bounds_offset": [0, 1, 0],
                    },
                    "bones": [
                        {
                            "name": "ship",
                            "binding": "c.item_slot == 'head' ? 'head' : q.item_slot_to_bone_name(c.item_slot)",
                            "pivot": [0, 0, 0],
                        },
                        # Own bones: the render controllers draw them in another way
                        bone("ship_hull", cubes(solid)),
                        bone("ship_lamps", cubes(LIGHTS)),
                        bone("ship_glass", cubes(GLASS)),
                        # Its pivot is at the nozzles: there the fire starts when it gets longer
                        bone("ship_fire", fire, (0, 0, r(-engine.nozzles()[0][2] * 16))),
                    ],
                }
            ],
        },
    )


def bedrock_shared() -> None:
    write_json(
        ROOT / "bedrock/animations/cyberente.ship.animation.json",
        {
            "format_version": "1.8.0",
            "animations": {
                # On the head of the armor stand: full size, at the height of the ground
                "animation.cyberente.ship.head": {
                    "loop": True,
                    "bones": {"ship": {"position": [0, ufo.BEDROCK_Y_OFFSET, 0]}},
                },
                # In the hand or in first person: do not show it
                "animation.cyberente.ship.hide": {"loop": True, "bones": {"ship": {"scale": 0}}},
                "animation.cyberente.ship.fire": bedrock_lights.fire_animation("ship_fire"),
            },
        },
    )
    write_json(
        ROOT / "bedrock/render_controllers/cyberente.ship.render_controllers.json",
        bedrock_lights.render_controllers("ship", "ship_glass", ["ship_fire"]),
    )
    for glow in {engine.glow for engine in ENGINES.values()}:
        write_png(ROOT / f"bedrock/{fire_texture(glow)}.png", bedrock_lights.texture(FIRE[glow], FIRE[glow]))


def fire_texture(glow: str) -> str:
    return f"textures/entity/ship/fire_{glow}"


def bedrock_attachable(name: str, model: str) -> None:
    engine = ENGINES[model]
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
                        "enchanted": "entity_alphatest_glint",
                    },
                    "textures": {
                        "default": f"textures/entity/ship/{name}",
                        "light": fire_texture(engine.glow),
                        "enchanted": "textures/misc/enchanted_item_glint",
                    },
                    "geometry": {"default": f"geometry.cyberente.{model}"},
                    "scripts": {
                        "pre_animation": [
                            "v.head = c.item_slot == 'head' && !c.is_first_person;",
                            *bedrock_lights.state_variables(),
                            *bedrock_lights.fire_variables(engine.top_speed),
                        ],
                        "animate": [{"head": "v.head"}, {"fire": "v.head"}, {"hide": "!v.head"}],
                    },
                    "animations": {
                        "head": "animation.cyberente.ship.head",
                        "fire": "animation.cyberente.ship.fire",
                        "hide": "animation.cyberente.ship.hide",
                    },
                    "render_controllers": ["controller.render.cyberente.ship"],
                }
            },
        },
    )


def item_texture_json(names) -> None:
    path = ROOT / "bedrock/textures/item_texture.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    kept = {k: v for k, v in data["texture_data"].items() if not is_ship(k.removeprefix("cyberente.").removeprefix("held_"))}
    for name in names:
        # Worn by the stand-in, and in the inventory
        for icon in (name, f"held_{name}"):
            kept[f"cyberente.{icon}"] = {"textures": f"textures/item/ship/{name}"}
    data["texture_data"] = kept
    write_json(path, data)


def is_ship(name: str) -> bool:
    """Whether this script makes it; the UFO without a color comes from generate_ufo.py."""
    return name.startswith(("ship_", "plane_", "ufo_"))


def geyser_mappings(names) -> None:
    path = ROOT / "geysermc/geyser_mappings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    items = data["items"]
    paper = [d for d in items["minecraft:paper"] if not is_ship(d.get("model", "").removeprefix("cyberente:"))]
    held = [d for d in items["minecraft:nether_star"] if d["bedrock_identifier"] == "cyberente:held_ufo"]
    for name in names:
        paper.append(
            {
                "bedrock_identifier": f"cyberente:{name}",
                "model": f"cyberente:{name}",
                "type": "definition",
                "bedrock_options": {"allow_offhand": False},
            }
        )
        held.append(
            {
                "bedrock_identifier": f"cyberente:held_{name}",
                "model": "minecraft:nether_star",
                "type": "definition",
                "predicate": {"type": "match", "property": "custom_model_data", "value": f"cyberente:{name}"},
                "bedrock_options": {"allow_offhand": True},
            }
        )
    items["minecraft:paper"] = paper
    items["minecraft:nether_star"] = held
    write_json(path, data)


# ---------------------------------------------------------------- Icons


def outlined(icon: list) -> list:
    """A dark line around the picture, as the icon of the UFO has."""
    size = len(icon)
    result = [list(row) for row in icon]
    for y in range(size):
        for x in range(size):
            beside = [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
            if icon[y][x][3] < 128:
                seen = any(0 <= i < size and 0 <= j < size and icon[j][i][3] >= 128 for i, j in beside)
                result[y][x] = (24, 28, 40, 255) if seen else (0, 0, 0, 0)
            else:
                result[y][x] = (*icon[y][x][:3], 255)
    return result


def icon(quads, scale=None) -> list:
    """The ship from the front and above in 32×32, as large as it fits, or with so many of 256 pixels for a block."""
    # Glass would show the empty background of the slot
    solid = [(points, uvs, [[(*px[:3], 255) if px[3] else px for px in row] for row in image]) for points, uvs, image in quads]
    points = [point for quad in solid for point in quad[0]]
    middle = [(min(c) + max(c)) / 2 for c in zip(*points)]
    span = max(max(c) - min(c) for c in zip(*points))
    return outlined(shrink(render(solid, 256, 256, scale or 244 / span, yaw=140, pitch=32, center=middle), 8))


def write_icon(name: str, picture: list) -> None:
    write_png(ROOT / f"java/assets/cyberente/textures/item/ship/{name}_icon.png", picture)
    write_png(ROOT / f"bedrock/textures/item/ship/{name}.png", picture)


# ---------------------------------------------------------------- Reading the finished pack, for icons and preview


def cut(image, left, top, right, bottom) -> tuple:
    """The part of a texture on a face, and the corners in it: the renderer tells glass from metal by its first pixel."""
    x0, x1, y0, y1 = min(left, right), max(left, right), min(top, bottom), max(top, bottom)
    piece = [row[int(x0) : math.ceil(x1)] for row in image[int(y0) : math.ceil(y1)]]
    return (left - int(x0), top - int(y0), right - int(x0), bottom - int(y0), piece)


def read(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def java_quads(name: str) -> list:
    from car_render import read_png

    definition = read(f"java/assets/cyberente/items/{name}.json")["model"]
    value = definition.get("tints", [{"value": 0xFFFFFF}])[0]["value"]
    tinted = (value >> 16 & 255, value >> 8 & 255, value & 255)
    model = read(f"java/assets/cyberente/models/{definition['model'].split(':')[1]}.json")
    texture = next(v for v in model["textures"].values() if not v.startswith("#"))
    plain = read_png(ROOT / f"java/assets/cyberente/textures/{texture.split(':')[1]}.png")
    painted = [[(*(px[i] * tinted[i] // 255 for i in range(3)), px[3]) for px in row] for row in plain]
    scale = model["display"]["fixed"]["scale"][0] / 16
    # The plugin puts pixel 8 one block above the ground
    ground = 1 - 8 * scale

    def blocks(point) -> tuple:
        return ((point[0] - 8) * scale, point[1] * scale + ground, (point[2] - 8) * scale)

    quads = []
    for element in model["elements"]:
        faces = {}
        for side, face in element["faces"].items():
            image = painted if "tintindex" in face else plain
            faces[side] = cut(image, *(value * len(image) / 16 for value in face["uv"]))
        turn = element.get("rotation", {"origin": [8, 8, 8], "axis": "x", "angle": 0})
        quads += cuboid(
            blocks(element["from"]), blocks(element["to"]), faces, blocks(turn["origin"]), "xyz".index(turn["axis"]), turn["angle"]
        )
    return quads


def bedrock_quads(name: str) -> list:
    from car_render import read_png

    description = read(f"bedrock/attachables/cyberente.{name}.json")["minecraft:attachable"]["description"]
    model = description["geometry"]["default"].removeprefix("geometry.cyberente.")
    image = read_png(ROOT / f"bedrock/{description['textures']['default']}.png")
    quads = []
    for bone in read(f"bedrock/models/entity/geometry.cyberente.{model}.geo.json")["minecraft:geometry"][0]["bones"]:
        if bone["name"] == "ship_fire":
            continue  # has its own texture and is only there in flight
        for cube in bone.get("cubes", []):
            (x, y, z), size = cube["origin"], cube["size"]
            faces = {}
            for side, uv in cube["uv"].items():
                (u, v), (du, dv) = uv["uv"], uv["uv_size"]
                corners = (u + du, v + dv, u, v) if side in ("up", "down") else (u, v, u + du, v + dv)
                faces[side] = cut(image, *corners)
            low = (-(x + size[0]) / 16, y / 16, z / 16)
            pivot = cube.get("pivot", [0, 0, 0])
            turns = [-c if axis < 2 else c for axis, c in enumerate(cube.get("rotation", [0, 0, 0]))]
            axis = next((i for i, turn in enumerate(turns) if turn), 0)
            quads += cuboid(
                low,
                tuple(low[i] + size[i] / 16 for i in range(3)),
                faces,
                (-pivot[0] / 16, pivot[1] / 16, pivot[2] / 16),
                axis,
                turns[axis],
            )
    return quads


def preview(path: Path, quads_of, names, middle: float = 1.2) -> None:
    """Every ship from the front, from behind and from the side."""
    paper = (0x5C, 0x78, 0x96)
    rows = []
    for name in names:
        quads = quads_of(name)
        views = [
            shrink(render(quads, 1000, 720, 128, yaw=yaw, pitch=pitch, center=(0, middle, 0)), 2)
            for yaw, pitch in ((145, 24), (-35, 30), (90, 6))
        ]
        for lines in zip(*views):
            line = [px for view in lines for px in view]
            rows.append([(*(round(paper[i] + (px[i] - paper[i]) * px[3] / 255) for i in range(3)), 255) for px in line])
    write_png(path, rows)


# ---------------------------------------------------------------- UFO in colors


def ufo_colors() -> None:
    """The UFO of generate_ufo.py: its hull has a tint index, here are the colors for it."""
    gray = ufo.COLORS["hull"]
    for color, rgb in COLORS.items():
        name = f"ufo_{color}"
        java_item(name, "ufo", tuple(min(255, round(255 * c / g)) for c, g in zip(rgb, gray)))
        ufo.COLORS["hull"] = rgb
        write_png(ROOT / f"bedrock/textures/entity/ship/{name}.png", ufo.atlas())
        write_icon(name, ufo.icon())
        ufo.bedrock_attachable(f"ufo_{color}", f"textures/entity/ship/{name}")
    ufo.COLORS["hull"] = gray


def remove_old() -> None:
    """Nothing of earlier versions stays behind."""
    for pattern in (
        "java/assets/cyberente/items/ship_*.json",
        "java/assets/cyberente/items/plane_*.json",
        "java/assets/cyberente/models/item/ship/*.json",
        "java/assets/cyberente/textures/item/ship/*.png",
        "bedrock/textures/entity/ship/*.png",
        "bedrock/textures/item/ship/*.png",
        "bedrock/attachables/cyberente.ship_*.json",
        "bedrock/attachables/cyberente.plane_*.json",
        "bedrock/attachables/cyberente.ufo_*.json",
    ):
        for path in ROOT.glob(pattern):
            path.unlink()


def main() -> None:
    remove_old()
    bedrock_shared()
    names = []
    for ship, (parts, _) in CRAFTS.items():
        atlas = Atlas(parts)
        java_model(ship, parts, atlas)
        bedrock_geometry(ship, parts, atlas)
        for color, rgb in COLORS.items():
            name = f"{ship}_{color}"
            names.append(name)
            java_item(name, f"ship/{ship}", tint(rgb))
            bedrock_attachable(name, ship)
            write_png(ROOT / f"bedrock/textures/entity/ship/{name}.png", atlas.image(rgb))
            write_icon(name, icon(java_quads(name)))
        print(f"{ship}: {len(parts)} parts, texture {atlas.size}")
    ufo_colors()
    names += [f"ufo_{color}" for color in COLORS]
    java_inventory([("ufo", "ufo")] + [(name, f"ship/{name}") for name in names])
    item_texture_json(names)
    geyser_mappings(names)
    print(f"{len(names)} ships generated.")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1].startswith("--preview"):
        # --preview=planes or --preview-bedrock=planes: only the planes
        planes = sys.argv[1].endswith("=planes")
        shown = [f"{craft}_{color}" for craft, (_, color) in (PLANES if planes else SHIPS).items()]
        quads_of = java_quads if sys.argv[1].removesuffix("=planes") == "--preview" else bedrock_quads
        preview(Path(sys.argv[2]), quads_of, shown, 1.6 if planes else 1.2)
    else:
        main()
