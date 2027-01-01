"""
The turret of the armoured car for Bedrock: two bones of the model that turn. ``generate_car.py`` uses it.

An attachable does not know where the driver looks. The plugin tells it with the left leg of the armor stand that wears the car
(``BedrockSignal`` in CyberEnte-Space), Geyser makes the skin ID of it: degrees around X: half of the yaw of the turret, around Y:
its pitch + ``LEVEL``. Around Z is the state for the lights (``bedrock_lights.py``). 0 around Y is no signal: the turret points
forward, also with a plugin that does not know this. An older pack only reads Z.

The plugin tells a new direction at most every second tick, and in steps. In between the client turns the turret by itself.
"""

BONES = {"base": "car_turret", "gun": "car_gun"}

# As in BedrockSignal. Geyser cuts an angle to two digits; one of 100 and more around X adds HUNDRED to the skin ID instead
YAW_STEP, LEVEL = 2, 46
HUNDRED = 4_000_000

# A little longer than the two ticks between two signals, so a late packet does not show as a jerk (seconds)
SMOOTH = 0.12


def pivots(data: dict, driver: tuple) -> dict:
    """Bone to what it turns around (pixels). ``data``: the turret in ``car_models.json``."""
    (x, z), (hinge_x, hinge_y, hinge_z) = data["center"], data["hinge"]
    places = {"base": (x, 0, z), "gun": (hinge_x, hinge_y, hinge_z)}
    return {BONES[kind]: [round((x - driver[0]) * 16, 4), round(y * 16, 4), round(-(z - driver[1]) * 16, 4)] for kind, (x, y, z) in places.items()}


def variables() -> list:
    """``v.turret_yaw`` (above 0 = to the right) and ``v.turret_pitch`` (above 0 = down)."""
    return [
        # All that is above the two digits of the state
        "v.aim = v.head ? math.floor(q.skin_id / 100.0) : 0.0;",
        "v.side = math.floor(v.aim / 100.0);",
        "v.lift = math.mod(v.aim, 100.0);",
        "v.is_told = v.lift > 0.5;",
        f"v.aim_yaw = v.is_told ? (v.side >= {HUNDRED // 10000}.0 ? v.side - {HUNDRED // 10000 - 100}.0 : v.side) * {YAW_STEP}.0 : 0.0;",
        f"v.aim_pitch = v.is_told ? v.lift - {LEVEL}.0 : 0.0;",
        # From where it is now to the new direction. What is seen for the first time is there at once
        "v.is_new = (v.last_aim ?? v.aim) != v.aim;",
        "v.last_aim = v.aim;",
        "v.from_yaw = v.is_new ? math.mod((v.turret_yaw ?? 0.0) + 720.0, 360.0) : (v.from_yaw ?? v.aim_yaw);",
        "v.from_pitch = v.is_new ? (v.turret_pitch ?? 0.0) : (v.from_pitch ?? v.aim_pitch);",
        f"v.since = (v.is_new ? 0.0 : (v.since ?? {SMOOTH})) + q.delta_time;",
        f"v.part = math.min(v.since / {SMOOTH}, 1.0);",
        # On the short way
        "v.turret_yaw = v.from_yaw + (math.mod(v.aim_yaw - v.from_yaw + 540.0, 360.0) - 180.0) * v.part;",
        "v.turret_pitch = v.from_pitch + (v.aim_pitch - v.from_pitch) * v.part;",
    ]


def animation() -> dict:
    return {
        "loop": True,
        "bones": {
            BONES["base"]: {"rotation": [0, "v.turret_yaw", 0]},
            # It hangs on the other one
            BONES["gun"]: {"rotation": ["v.turret_pitch", 0, 0]},
        },
    }
