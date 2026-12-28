"""
Lights and exhaust of the cars and boats for Bedrock: headlights with a beam and light on the road, rear lights, brake
lights and small clouds from the exhaust pipes. ``generate_car.py`` uses it.

All of it depends on what the plugin tells the model (``bedrock_lights.state_variables``). Without a driver, or with a plugin
that tells nothing, everything here is hidden. Looks and sizes are those of the Bedrock addon (``car_lights.py`` there).
"""

import math
from dataclasses import replace

from bedrock_lights import Sheet, cube, picture_rows, rounded, spot
from ship_design import Part

WARM_WHITE, RED, SMOKE = (255, 243, 207), (255, 42, 26), (176, 176, 176)

SHEET = Sheet(
    128,
    128,
    {
        "front_glow": (0, 0, 32, 32),
        "brake_glow": (32, 0, 32, 32),
        "rear_glow": (64, 0, 32, 32),
        "front_lamp": (96, 0, 8, 8),
        "brake_lamp": (104, 0, 8, 8),
        "rear_lamp": (112, 0, 8, 8),
        "smoke": (96, 16, 8, 8),
        "road": (0, 32, 88, 96),
        "beam": (96, 32, 32, 64),
    },
    from_behind=("beam",),
)
REAR_STRENGTH = 0.45  # in the dark, 1 = braking

# Blocks
SHINE = 0.3  # around a lamp
GAP = 0.01  # the light is in front of the glass
BEAM_LENGTH, BEAM_WIDTH, BEAM_TILT = 4.5, 1.7, 5  # the tilt in degrees down
ROAD_HEIGHT, ROAD_WIDTH, ROAD_LENGTH = 0.05, 8, 11
# Lamps on the roof only shine, these many blocks above the lowest ones
ROOF = 0.3

# Clouds of one pipe. Each has its own bone, so it can grow around its middle.
MAX_PIPES, CLOUDS = 2, 3
CLOUD_SIZE = 0.11
CLOUDS_PER_SECOND = 0.9  # rounds of one cloud
CLOUD_WAY, CLOUD_RISE = 13, 4  # pixels

FRONT_BONES = ("car_headlights", "car_beams")
REAR_BONE, BRAKE_BONE = "car_rear_lights", "car_brake_lights"
CLOUD_BONES = [f"car_cloud_{pipe}_{cloud}" for pipe in range(MAX_PIPES) for cloud in range(CLOUDS)]

# Large enough for the light on the road, or it disappears together with the car at the edge of the screen
BOUNDS = {"visible_bounds_width": 27, "visible_bounds_height": 5, "visible_bounds_offset": [0, 1, 0]}


# ---------------------------------------------------------------- Shapes


def bones(headlights: list, rear_lights: list, pipes: list, driver: tuple, is_boat: bool, atlas_size: int) -> list:
    """
    :param headlights: parts of ``car_design.py``, the same for the rear lights
    :param pipes: where the smoke comes out
    :param driver: the origin of the Bedrock model (x, z)
    """

    def bone(name: str, parts: list, **more) -> dict:
        moved = [replace(part, center=in_model(part.center)) for part in parts]
        return {"name": name, "parent": "car", "pivot": [0, 0, 0], **more, "cubes": [cube(part, atlas_size, SHEET) for part in moved]}

    def in_model(place: tuple) -> tuple:
        return (place[0] - driver[0], place[1], place[2] - driver[1])

    def pivot(place: tuple) -> list:
        x, y, z = in_model(place)
        return [rounded(x * 16), rounded(y * 16), rounded(-z * 16)]

    lowest = min(lamp.center[1] for lamp in headlights)
    low = [lamp for lamp in headlights if lamp.center[1] < lowest + ROOF]
    front = [quad for lamp in headlights for quad in lit(lamp, "front", 1)]
    if not is_boat:
        front.append(road(low[0]))
    # All beams start at the same height, so they tilt around one line. Boats keep them above the water.
    tilt = {"pivot": pivot(low[0].center), "rotation": [0 if is_boat else BEAM_TILT, 0, 0]}
    result = [
        bone(FRONT_BONES[0], front),
        bone(FRONT_BONES[1], [quad for lamp in low for quad in beam(lamp)], **tilt),
        bone(REAR_BONE, [quad for lamp in rear_lights for quad in lit(lamp, "rear", -1)]),
        bone(BRAKE_BONE, [quad for lamp in rear_lights for quad in lit(lamp, "brake", -1)]),
    ]
    for index, name in enumerate(CLOUD_BONES):
        pipe = index // CLOUDS
        if pipe < len(pipes):
            result.append(bone(name, [Part("smoke", pipes[pipe], (CLOUD_SIZE,) * 3)], pivot=pivot(pipes[pipe])))
        else:
            # The render controller names it for every model
            result.append(bone(name, []))
    return result


def lit(lamp, kind: str, forward: int) -> list:
    x, y, z = lamp.center
    width, height, depth = lamp.size
    surface = z + forward * (depth / 2 + GAP)
    face = "+z" if forward > 0 else "-z"
    return [
        Part(f"{kind}_lamp", (x, y, surface), (width, height, 0), faces=(face,)),
        Part(f"{kind}_glow", (x, y, surface + forward * GAP), (width + 2 * SHINE, height + 2 * SHINE, 0), faces=("+z", "-z")),
    ]


def beam(lamp) -> list:
    """Two pictures that cross each other along the beam."""
    x, y, z = lamp.center
    center = (x, y, z + lamp.size[2] / 2 + GAP + BEAM_LENGTH / 2)
    return [Part("beam", center, (BEAM_WIDTH, 0, BEAM_LENGTH), "z", angle, faces=("+y", "-y")) for angle in (0, 90)]


def road(lamp) -> Part:
    return Part("road", (0, ROAD_HEIGHT, lamp.center[2] + ROAD_LENGTH / 2), (ROAD_WIDTH, 0, ROAD_LENGTH), faces=("+y",))


# ---------------------------------------------------------------- Texture


def texture() -> list:
    def round_light(strength: float):
        return lambda u, v: strength * max(0.0, 1 - 2 * math.hypot(u - 0.5, v - 0.5)) ** 2

    def flat(strength: float):
        return lambda u, v: strength

    return picture_rows(
        SHEET,
        {
            "front_glow": (WARM_WHITE, round_light(0.7)),
            "brake_glow": (RED, round_light(0.9)),
            "rear_glow": (RED, round_light(0.7 * REAR_STRENGTH)),
            "front_lamp": (WARM_WHITE, flat(0.9)),
            "brake_lamp": (RED, flat(0.9)),
            "rear_lamp": (RED, flat(0.9 * REAR_STRENGTH)),
            "smoke": (SMOKE, lambda u, v: 0.42 if spot(u, v) else 0.3),
            "road": (WARM_WHITE, round_light(0.4)),
            "beam": (WARM_WHITE, _beam),
        },
    )


def _beam(u: float, v: float) -> float:
    """Narrow and bright at the lamp, wide and faint at its end."""
    half_width = 0.09 + 0.41 * v
    return 0.32 * max(0.0, 1 - abs(u - 0.5) / half_width) * (1 - v) ** 1.4


# ---------------------------------------------------------------- Client

# When the bones with the texture of the lights are visible
LIGHTS = {
    **{bone: "v.driven && v.dark" for bone in FRONT_BONES},
    REAR_BONE: "v.driven && v.dark && !v.brakes",
    BRAKE_BONE: "v.driven && v.brakes",
}


def exhaust_controller(name: str) -> dict:
    return {
        f"controller.render.cyberente.{name}.exhaust": {
            "geometry": "Geometry.default",
            "materials": [{"*": "Material.glass"}],
            "textures": ["Texture.light"],
            "part_visibility": [{"*": False}, *({bone: "v.driven"} for bone in CLOUD_BONES)],
        }
    }


def exhaust_animation() -> dict:
    """The clouds of a pipe come one after the other: they go back and up, grow and disappear."""
    animated = {}
    for index, bone in enumerate(CLOUD_BONES):
        # The second pipe is a little later, or both would look the same
        start = round((index % CLOUDS) / CLOUDS + index // CLOUDS * 0.17, 2)
        age = f"math.mod(q.anim_time * {CLOUDS_PER_SECOND} + {start}, 1.0)"
        animated[bone] = {
            "position": [0, f"{CLOUD_RISE} * {age}", f"{CLOUD_WAY} * {age}"],
            "scale": f"(0.5 + 1.4 * {age}) * math.min(1.0, 4.0 - 4.0 * {age})",
        }
    return {"loop": True, "bones": animated}
