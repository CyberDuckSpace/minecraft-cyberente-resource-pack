"""
Lights of the vehicles for Bedrock: lamps that glow in the dark, soft light around them and the fire of engines.
``generate_car.py``, ``generate_ufo.py`` and ``generate_ships.py`` use it. Java players get the same from the mod.

On the server a vehicle is what an invisible armor stand wears. Such an attachable asks the armor stand, not the ship or
its pilot: it knows how fast it moves, but not whether somebody drives, brakes or how dark it is. So lamps always glow (by
day that is not visible), and fire is only there while the ship really flies. If a client does not know the speed either,
there is no fire, never too much.
"""

import math

from ship_design import Part

# Adds its picture, hides nothing and glows in the dark. Minecraft uses it for the end of the ender dragon.
LIGHT_MATERIAL = "entity_beam_additive"

# Pictures on the texture of the lights: (left, top, width, height)
TEXTURE_WIDTH, TEXTURE_HEIGHT = 128, 64
GLOW, SECOND_GLOW = (0, 0, 32, 32), (32, 0, 32, 32)
FLAME, WHITE_FLAME = (64, 0, 32, 64), (96, 0, 32, 64)
PICTURES = {"glow": GLOW, "second_glow": SECOND_GLOW, "flame": FLAME, "white_flame": WHITE_FLAME}

# Parts of the width of the nozzle, the same as in the Java mod (ShipLights)
FIRE_WIDTH, CORE_WIDTH, FIRE_LENGTH = 1.25, 0.65, 5.0
CORE_LENGTH = 0.55  # of the fire
FIRE_SHINE = 2.2  # of the width of the fire
SPOKES = 4

TICKS_PER_SECOND = 20
CLIMB_SPEED = 15  # blocks per second that need full fire; ships climb with 9
# No fire below this part of the top speed. Backwards a ship reaches a third of it.
MIN_THRUST = 0.35


# ---------------------------------------------------------------- Shapes


def shine(center: tuple, size: float) -> list:
    """Soft light around a lamp: a picture that looks away from the vehicle and one that lies."""
    x, y, z = center
    lying = Part("glow", center, (size, 0, size), faces=("+y", "-y"))
    if not x and not z:
        return [lying]
    outside = math.degrees(math.atan2(x, z))
    return [Part("glow", center, (size, size, 0), "y", outside, faces=("+z", "-z")), lying]


def pool(height: float, size: float) -> list:
    """Light on the ground below the vehicle."""
    return [Part("second_glow", (0, height, 0), (size, 0, size), faces=("+y", "-y"))]


def fire(nozzles: list, width: float) -> list:
    """The fire behind the nozzles at full speed. A nozzle is the middle of the opening."""
    parts = []
    for role, wide, length in (("flame", FIRE_WIDTH, 1), ("white_flame", CORE_WIDTH, CORE_LENGTH)):
        long = width * FIRE_LENGTH * length
        for x, y, z in nozzles:
            for spoke in range(SPOKES):
                size = (width * wide, 0, long)
                parts.append(Part(role, (x, y, z - long / 2), size, "z", 180 / SPOKES * spoke, faces=("+y", "-y")))
    size = width * FIRE_WIDTH * FIRE_SHINE
    return parts + [Part("glow", nozzle, (size, size, 0), faces=("+z", "-z")) for nozzle in nozzles]


def cube(part: Part, atlas_size: int) -> dict:
    """
    A picture of the light texture in a geometry whose UVs count for a square texture of this size.

    The front points north (-Z) and the left side to +X.
    """
    x, y, z = (value * 16 for value in part.center)
    center, size = (x, y, -z), [value * 16 for value in part.size]
    result = {
        "origin": [rounded(c - s / 2) for c, s in zip(center, size)],
        "size": [rounded(s) for s in size],
        "uv": {},
    }
    if part.angle:
        result["pivot"] = [rounded(c) for c in center]
        result["rotation"] = [0, rounded(-part.angle), 0] if part.axis == "y" else [0, 0, rounded(-part.angle)]
    across, along = atlas_size / TEXTURE_WIDTH, atlas_size / TEXTURE_HEIGHT
    left, top, width, height = PICTURES[part.role]
    for face in part.faces:
        side = {"+y": "up", "-y": "down", "+z": "north", "-z": "south"}[face]
        # Seen from above the pictures start at the back, fire has to start in front
        turned = side == "up"
        result["uv"][side] = {
            "uv": [rounded(left * across), rounded((top + height if turned else top) * along)],
            "uv_size": [rounded(width * across), rounded((-height if turned else height) * along)],
        }
    return result


def rounded(value: float) -> float:
    return round(value, 4) + 0.0  # no "-0.0"


# ---------------------------------------------------------------- Texture


def texture(glow: tuple, second: tuple) -> list:
    """Rows of (r, g, b, a). Only the opacity changes, the client adds the color to what is behind it."""
    rows = [[(0, 0, 0, 0)] * TEXTURE_WIDTH for _ in range(TEXTURE_HEIGHT)]
    white = (255, 255, 255)
    for picture, color, opacity in ((GLOW, glow, _glow), (SECOND_GLOW, second, _glow), (FLAME, glow, _flame), (WHITE_FLAME, white, _flame)):
        left, top, width, height = picture
        for y in range(height):
            for x in range(width):
                rows[top + y][left + x] = (*color, round(255 * opacity((x + 0.5) / width, (y + 0.5) / height)))
    return rows


def _smooth(value: float) -> float:
    value = min(1.0, max(0.0, value))
    return value * value * (3 - 2 * value)


def _glow(u: float, v: float) -> float:
    return _smooth(1 - 2 * math.hypot(u - 0.5, v - 0.5)) ** 1.6


def _flame(u: float, v: float) -> float:
    """The nozzle is above, the tip below."""
    width = (1 - v) ** 0.7 * (0.62 + 0.38 * _smooth(v * 5))
    return _smooth(1.15 - 2 * abs(u - 0.5) / max(width, 0.01)) * (1 - v) ** 0.8 * 0.6


# ---------------------------------------------------------------- Client


def render_controllers(name: str, glass: str, lamps: list, lights: dict = None, strength="1.0") -> dict:
    """
    :param name: ``controller.render.cyberente.<name>``
    :param glass: the translucent bone
    :param lamps: bones that glow
    :param lights: bones with the texture of the lights, and when they are visible
    :param strength: of the lights, 0 to 1
    """
    lights = lights or {}
    base = f"controller.render.cyberente.{name}"
    hidden = [{bone: False} for bone in (*lamps, *lights)]
    controllers = {
        # Before the glass, or what glows behind it would be missing
        f"{base}.lamps": {
            "geometry": "Geometry.default",
            "materials": [{"*": "Material.default"}],
            "textures": ["Texture.default"],
            "part_visibility": [{"*": False}, *({bone: True} for bone in lamps)],
            "ignore_lighting": True,
        },
        base: {
            "geometry": "Geometry.default",
            "materials": [{"*": "Material.default"}, {glass: "Material.glass"}],
            "textures": ["Texture.default"],
            "part_visibility": [{"*": True}, *hidden],
        },
    }
    if lights:
        controllers[f"{base}.lights"] = {
            "geometry": "Geometry.default",
            "materials": [{"*": "Material.light"}],
            "textures": ["Texture.light"],
            "part_visibility": [{"*": False}, *({bone: visible} for bone, visible in lights.items())],
            "color": {"r": 1.0, "g": 1.0, "b": 1.0, "a": strength},
            "ignore_lighting": True,
        }
    return {"format_version": "1.10.0", "render_controllers": controllers}


def fire_variables(top_speed: float) -> list:
    """``v.fire`` = length of the fire, 0 = off. ``top_speed`` in blocks per tick as in the plugin."""
    blocks_per_second = round(top_speed * TICKS_PER_SECOND, 2)
    return [
        f"v.thrust = math.clamp(math.max(q.ground_speed / {blocks_per_second}, q.vertical_speed / {CLIMB_SPEED}), 0.0, 1.0);",
        f"v.fire = v.head && v.thrust > {MIN_THRUST} ? v.thrust : 0.0;",
    ]


def fire_animation(bone: str) -> dict:
    """The fire gets longer with the speed and flickers."""
    flicker = "1.0 + 0.09 * (math.sin(q.anim_time * 2400.0) + math.sin(q.anim_time * 1490.0))"
    return {"loop": True, "bones": {bone: {"scale": [1.0, 1.0, f"v.fire * ({flicker})"]}}}
