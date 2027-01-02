"""
The devices in the hand for Bedrock: the same shapes (device_design.py), lights and movements (device_motion.py) as on Java.

Bedrock holds an item with an attachable: a model on a bone of the player. All states are in one model: one texture for each
state of the lights, and the flash, the light between the claws and the bit are bones of their own. Molang picks what is seen:

- At rest from the time.
- A gun after the own shot from its cooldown, which Geyser passes on. How long the pause was nobody tells, so the plugin starts a
  second cooldown, twice as long and of no item (``cooldowns_of``); what one has more than the other is the pause.
- A tool from a cooldown that only lasts while it works (WORKS), the bit also from the moving arm.
- Others have no cooldown. For a shot and for a working tool the plugin shows them an item of its own (SHOWN).
- Guns are held in both hands like a loaded crossbow: ``player_pose`` lifts the arms of everybody with one of GUN_ITEMS in the hand.

Without the plugin everything stays at rest. The contract is in docs/development.md, test_bedrock_devices.py checks it.

Where a model is held: +X of Java is -X in the files, angles around X and Y are negative. Numbers here are those of the files.
"""

import math
from dataclasses import dataclass, replace
from pathlib import Path

import generate_ships as ships
from device_design import BEAM_CORE, DEVICES, DRILL_BODY, bit, flash
from device_motion import FLASHES, GUNS, HOLD, METER, RING_REST, charging, flashing, is_light, resting, working
from generate_ufo import r, write_json, write_png
from two_hands import USUAL_ARM

ROOT = Path(__file__).resolve().parent.parent
BEDROCK = ROOT / "bedrock"
ANIMATION = "animation.cyberente.device"

# The material entity_emissive_alpha: the less opaque a pixel is, the more it glows by itself; 255 is lit like everything
MATERIAL = "entity_emissive_alpha"
GLOW_ALPHA = 60

# Cooldown of a working tool, which CyberEnte-Space starts for who holds it. Those of a gun have its name
WORKS = "cyberente:works"

# Items that only others see in a hand: the number in custom_model_data from which on they are shown
SHOWN = {
    **{f"{gun}_shot": (gun, 0.97) for gun in GUNS},
    "mining_drill_on": ("mining_drill", 0.5),
    "mining_laser_on": ("mining_laser", 0.5),
}

# Java players hold a gun as a loaded crossbow, see two_hands.py. For Geyser that is another item with the same look
AIMED = {f"{name}_aimed": name for gun in GUNS for name in (gun, f"{gun}_shot")}
GUN_ITEMS = [name for pair in AIMED.items() for name in pair]

# Pictures of the pulsing lights from bright to dark, and of a working laser; Bedrock does not blend them
PULSES = 6
PULSE_SECONDS = 3
WAVES = 12
WAVE_SECONDS = 1.2
# Degrees per second of the bit, as on Java
TURNS = 450


@dataclass(frozen=True)
class Look:
    """
    :param paints: all pictures of the lights of one device, the first ones at rest
    :param frame: Molang, which of them is shown
    """

    paints: list
    frame: str


def pulse(index: int):
    """From bright (0) to dark."""
    return resting(math.acos(1 - 2 * index / (PULSES - 1)) / (2 * math.pi))


REST_FRAME = f"math.round((0.5 - 0.5 * math.cos(q.life_time * {360 // PULSE_SECONDS})) * {PULSES - 1})"


def look(name: str) -> Look:
    if name == "gravity_laser":
        frames, ticks = RING_REST
        return Look([resting(index / frames) for index in range(frames)], f"math.floor(math.mod(q.life_time * {20 / ticks}, {frames}))")
    rest = [pulse(index) for index in range(PULSES)]
    if name in GUNS:
        gun = GUNS[name]
        strips = [charging(level, gun) for level in range(gun.steps)]
        return Look([*rest, *strips], f"v.fires ? {PULSES} + math.floor(v.tick * {gun.steps} / {gun.pause}) : {REST_FRAME}")
    if name == "mining_drill":
        return Look([*rest, working(0)], f"v.works ? {PULSES} : {REST_FRAME}")
    wave = f"{PULSES} + math.floor(math.mod(q.life_time * {r(WAVES / WAVE_SECONDS)}, {WAVES}))"
    return Look([*rest, *(working(index / WAVES) for index in range(WAVES))], f"v.works ? {wave} : {REST_FRAME}")


# ---------------------------------------------------------------- Model


def parts_of(name: str) -> dict:
    """Bone to parts; None is the device itself."""
    parts = {None: DEVICES[name]}
    if name in GUNS:
        for index, size in enumerate(FLASHES):
            parts[f"flash_{index}"] = flash(GUNS[name].muzzle, size)
    elif name == "mining_drill":
        parts = {None: DRILL_BODY, "bit": bit()}
    elif name == "mining_laser":
        parts["beam"] = BEAM_CORE
    return parts


def cube(part, atlas) -> dict:
    made = ships.bedrock_cube(part, atlas)
    face = ships.BEDROCK_FACES["-x"]
    if part.role.endswith(METER) and face in made["uv"]:
        # As on Java: on one side front and back have to change places
        side = made["uv"][face]
        (left, top), (width, height) = side["uv"], side["uv_size"]
        made["uv"][face] = {"uv": [left + width, top], "uv_size": [-width, height]}
    return made


# From the arm to the device. Each one turns around one axis, so that together they can undo a turn of the arm
CHAIN = ("device_hand", "device_arm_y", "device_arm_z", "device_aim", "device_kick", "device")
# Around the shoulder, from the place where an item is held
SHOULDER = (1, 31, 0)
# The bit turns around this line
AXIS_Y = 0.34 * 16


def geometry(name: str, parts: dict, atlas, behind) -> None:
    bones = []
    for bone in CHAIN:
        bones.append({"name": bone, "pivot": list(SHOULDER) if bone in CHAIN[:3] else [0, 0, 0]})
        if len(bones) > 1:
            bones[-1]["parent"] = bones[-2]["name"]
    bones[0]["binding"] = "q.item_slot_to_bone_name(c.item_slot)"
    for bone, shapes in parts.items():
        cubes = [cube(part, atlas) for part in behind(shapes)]
        if bone is None:
            bones[-1]["cubes"] = cubes
        else:
            pivot = [0, r(AXIS_Y), 0] if bone == "bit" else [0, 0, 0]
            bones.append({"name": f"device_{bone}", "parent": CHAIN[-1], "pivot": pivot, "cubes": cubes})
    write_geometry(name, atlas.size, bones, (4, 4))


def write_geometry(name: str, size: int, bones: list, bounds: tuple) -> None:
    description = {
        "identifier": f"geometry.cyberente.{name}",
        "texture_width": size,
        "texture_height": size,
        "visible_bounds_width": bounds[0],
        "visible_bounds_height": bounds[1],
        "visible_bounds_offset": [0, 0, 0],
    }
    write_json(
        BEDROCK / f"models/entity/geometry.cyberente.{name}.geo.json",
        {"format_version": "1.16.0", "minecraft:geometry": [{"description": description, "bones": bones}]},
    )


def glowing(paint):
    """Lights glow, everything else is lit by the world."""

    def painted(role, x, y, width, height, side) -> tuple:
        if not is_light(role):
            return ships.pixel(role, x, y, width, height, side)
        # The flash and the light between the claws are only seen while it is used, so their picture is always the same
        special = flashing if role.startswith("flash") else working(0) if role.startswith("beam") else paint
        return (*special(role, x, y, width, height, side)[:3], GLOW_ALPHA)

    return painted


# ---------------------------------------------------------------- Movement

# How the player of the game holds an item in first person, and where its eyes are (pixels)
ARM = {"position": (13.5, -10, 12), "rotation": (95, -45, 115)}
ITEM = {"main": (-6, -9, 0), "off": (6, -9, 0)}
EYES_Y = 27.41
# From the eyes to the middle of the item on Java (pixels), on the right side
PLACE = (0.56 * 16, -0.52 * 16, -0.72 * 16)
# Larger and as much further away looks the same, and it does not get too close to the eyes
AWAY = 1.5

FADE = "math.sin((1 - v.swing) * 180)"
LATE = "(1 - v.swing) * (1 - v.swing)"
# What the game adds to the arm during a swing: animation.player.first_person.attack_rotation
SWING = {
    "position": (
        "math.clamp(-15.5 * math.sin(v.fade * v.swing * 112), -7, 999) * math.sin(v.fade * v.swing * 112)",
        "math.sin(v.fade * v.late * 200) * 7.5 - v.fade * v.swing * 15",
        "math.sin(v.fade * v.swing * 120) * 1.75",
    ),
    "rotation": ("v.turned * -60", "v.turned * 40", "v.turned * 20"),
}


def minus(number: float, motion: str | None = None) -> float | str:
    """The opposite of a place or an angle and what moves there."""
    return f"{r(-number)} - ({motion})" if motion else r(-number)


def first_person(hand: str) -> dict:
    """Undoes the arm of the player, then holds the device in front of the eyes as Java does."""
    side = 1 if hand == "main" else -1
    right, up, near = (value * AWAY for value in PLACE)
    # The eyes look along +Z
    place = (side * right, EYES_Y + up, -near)
    place = tuple(value - of for value, of in zip(place, ITEM[hand]))
    hold = HOLD["firstperson_righthand"]
    (x, y, z), (tilt, turn, _) = hold["translation"], hold["rotation"]
    bones = {
        "device_aim": {"position": [r(v) for v in place], "rotation": [0, 180, 0], "scale": AWAY},
        "device_kick": {
            "position": [r(-side * x), f"{y} + v.up * v.kick", f"{z} + v.back * v.kick"],
            "rotation": [f"{-tilt} - v.turn * v.kick", 0, 0],
        },
        "device": {"rotation": [0, -side * turn, 0], "scale": 0.5},
    }
    if hand == "main":
        moved, turned = SWING["position"], SWING["rotation"]
        bones["device_aim"]["position"] = [minus(ARM["position"][i] - place[i], moved[i]) for i in range(3)]
        bones |= {
            "device_hand": {"rotation": [minus(ARM["rotation"][0], turned[0]), 0, 0]},
            "device_arm_y": {"rotation": [0, minus(ARM["rotation"][1], turned[1]), 0]},
            "device_arm_z": {"rotation": [0, 0, minus(ARM["rotation"][2], turned[2])]},
        }
    return {"loop": True, "bones": bones}


def third_person(hand: str) -> dict:
    side = 1 if hand == "main" else -1
    hold = HOLD["thirdperson_righthand"]
    (x, y, z), (tilt, turn, _) = hold["translation"], hold["rotation"]
    return {
        "loop": True,
        "bones": {
            # From the hand of Bedrock to that of Java
            "device_aim": {"position": [0, 21, -3], "rotation": [90, 0, 0]},
            "device_kick": {
                "position": [r(-side * x), f"{y} - v.back * v.kick", f"{z} + v.up * v.kick"],
                "rotation": [f"{-tilt} - v.turn * v.kick", 0, 0],
            },
            "device": {"rotation": [0, r(-side * turn), 0], "scale": 0.45},
        },
    }


# animation.player.crossbow_hold: how far the arm is lifted
AIMING = -93
# So the grip lies in the fist of the lifted arm (pixels along the arm and above it)
FIST = (-1.2, 2.6)


def two_hands() -> dict:
    """In the main hand of somebody with both arms lifted: the gun still points to the front."""
    pose = third_person("main")
    aim = pose["bones"]["device_aim"]
    lifted = USUAL_ARM[0] - AIMING
    (x, y, z), turned = aim["position"], aim["rotation"][0]
    aim |= {"position": [x, r(y + FIST[0]), r(z + FIST[1])], "rotation": [r(turned + lifted), 0, 0]}
    return pose


def player_pose() -> dict:
    """
    Replaces the animation of the game for an arm with something in its hand. Without a gun it is the one of the game, with a gun
    that of a loaded crossbow (animation.player.crossbow_hold), which the game itself only shows for its own crossbow.
    """
    names = ", ".join(f"'cyberente:{name}'" for name in GUN_ITEMS)
    gun = f"q.is_item_name_any('slot.weapon.mainhand', {names})"
    lifted = f"(q.is_swimming ? 0.0 : {AIMING}.0 + q.target_x_rotation - q.is_sneaking * 27.0 - this)"

    def arm(holding: str, turned: str, tilted: str) -> dict:
        usual = f"({holding} ? (-this * 0.5 - 18.0) : 0.0)"
        aside = f"{gun} ? (q.is_swimming ? 0.0 : {turned} - this) : 0.0"
        return {"rotation": [f"{gun} ? {lifted} : {usual}", aside, tilted]}

    left = arm("v.is_holding_left", "42.0 + math.clamp(q.target_y_rotation, -45.0, 5.0)", f"{gun} ? q.is_sneaking * -15.0 : 0.0")
    right = arm("v.is_holding_right", "math.clamp(q.target_y_rotation, -60.0, 45.0)", 0.0)
    return {"loop": True, "bones": {"leftarm": left, "rightarm": right}}


def animations() -> None:
    poses = {"first_person": first_person, "third_person": third_person}
    made = {f"{ANIMATION}.{view}_{hand}": pose(hand) for view, pose in poses.items() for hand in ("main", "off")}
    made[f"{ANIMATION}.two_hands"] = two_hands()
    made[f"{ANIMATION}.turn"] = {"loop": True, "bones": {"device_bit": {"rotation": [0, 0, "v.angle"]}}}
    write_json(BEDROCK / "animations/cyberente.device.animation.json", {"format_version": "1.8.0", "animations": made})
    write_json(
        BEDROCK / "animations/cyberente.player.animation.json",
        {"format_version": "1.8.0", "animations": {"animation.player.holding": player_pose()}},
    )


# ---------------------------------------------------------------- State


def rest_of_kick(gun) -> str:
    """Straight lines between the ticks of Java."""
    points = (*gun.rest, 0)
    text = "0.0"
    for tick in reversed(range(len(points) - 1)):
        text = f"v.tick < {tick + 1} ? math.lerp({points[tick]:.2f}, {points[tick + 1]:.2f}, v.tick - {tick}) : ({text})"
    return text


def cooldowns_of(gun: str) -> tuple:
    """(of the gun itself, what the plugin starts to tell the pause)."""
    return f"cyberente:{gun}", f"cyberente:{gun}_charge"


def cooldown(variable: str, category: str) -> list:
    """Seconds that are left, 0 for others and in the other hand. Asked in both ways that Bedrock knows: one that fails is 0."""
    asked = f"q.cooldown_time_remaining('{category}')"
    return [
        f"{variable} = 0.0;",
        "v.asked = 0.0;",
        f"v.asked = c.owning_entity->{asked};",
        f"{variable} = {asked};",
        f"{variable} = v.main ? math.max({variable}, v.asked) : 0.0;",
    ]


def state_of_gun(name: str, is_shot: bool) -> list:
    gun = GUNS[name]
    shot, pause = cooldowns_of(name)
    lines = [f"v.{key} = {value};" for key, value in vars(gun.kick).items()]
    if is_shot:
        # It is only shown for a moment
        return [*lines, "v.fires = 1.0;", "v.tick = 0.0;", "v.kick = 1.0;"]
    return [
        *lines,
        *cooldown("v.left", shot),
        *cooldown("v.double", pause),
        "v.fires = v.left > 0.0;",
        f"v.pause = v.double - v.left > {min(0.2, gun.pause / 80)} ? math.min(v.double - v.left, 10.0) : {gun.pause / 20};",
        f"v.tick = v.fires ? math.clamp(1.0 - v.left / v.pause, 0.0, 0.999) * {gun.pause} : {gun.pause}.0;",
        f"v.kick = {rest_of_kick(gun)};",
    ]


def state_of_tool(name: str, is_on: bool) -> list:
    lines = ["v.kick = 0.0;", "v.back = 0.0;", "v.up = 0.0;", "v.turn = 0.0;"]
    if name == "gravity_laser":
        return lines
    if is_on:
        lines.append("v.works = 1.0;")
    else:
        lines += [*cooldown("v.left", WORKS), "v.works = v.left > 0.0;"]
    if name == "mining_drill":
        lines += [
            "v.works = v.works || v.arm > 0.0;",
            # It stays where it stops
            f"v.angle = math.mod((v.angle ?? 0.0) + (v.works ? q.delta_time * {TURNS} : 0.0), 360.0);",
        ]
    return lines


def state(name: str, is_shown: bool) -> list:
    return [
        "v.main = c.item_slot == 'main_hand';",
        "v.first = c.is_first_person;",
        "v.arm = 0.0;",
        "v.arm = v.main ? c.owning_entity->v.attack_time : 0.0;",
        # A tap moves the arm across the whole picture. The devices hold still against it, so the target stays free
        "v.swing = v.first ? v.arm : 0.0;",
        f"v.fade = {FADE};",
        f"v.late = {LATE};",
        "v.turned = math.sin(v.fade * v.late * 280);",
        *(state_of_gun if name in GUNS else state_of_tool)(name, is_shown),
        f"v.frame = {look(name).frame};",
    ]


def attachable(name: str, device: str) -> None:
    """:param name: of the item; another one than that of the device for what only others see"""
    pictures = {f"light_{index}": f"textures/entity/device/{device}_{index}" for index in range(len(look(device).paints))}
    views = {f"{view}_{hand}": f"{ANIMATION}.{view}_{hand}" for view in ("first_person", "third_person") for hand in ("main", "off")}
    if device in GUNS:
        views["third_person_main"] = f"{ANIMATION}.two_hands"
    turn = {"turn": f"{ANIMATION}.turn"} if device == "mining_drill" else {}
    write_json(
        BEDROCK / f"attachables/cyberente.{name}.json",
        {
            "format_version": "1.10.0",
            "minecraft:attachable": {
                "description": {
                    "identifier": f"cyberente:{name}",
                    "materials": {"default": MATERIAL, "enchanted": "entity_alphatest_glint"},
                    "textures": {**pictures, "enchanted": "textures/misc/enchanted_item_glint"},
                    "geometry": {"default": f"geometry.cyberente.{device}"},
                    "scripts": {
                        "pre_animation": state(device, AIMED.get(name, name) != device),
                        "animate": [
                            {"first_person_main": "v.first && v.main"},
                            {"first_person_off": "v.first && !v.main"},
                            {"third_person_main": "!v.first && v.main"},
                            {"third_person_off": "!v.first && !v.main"},
                            *turn,
                        ],
                    },
                    "animations": {**views, **turn},
                    "render_controllers": [f"controller.render.cyberente.{device}"],
                }
            },
        },
    )


def render_controller(name: str, bones) -> dict:
    visible = {"flash_0": "v.fires && v.tick < 1.0", "flash_1": "v.fires && v.tick >= 1.0 && v.tick < 2.0", "beam": "v.works"}
    rules = [{f"device_{bone}": visible[bone]} for bone in bones if bone in visible]
    return {
        "arrays": {"textures": {"Array.lights": [f"Texture.light_{index}" for index in range(len(look(name).paints))]}},
        "geometry": "Geometry.default",
        "materials": [{"*": "Material.default"}],
        "textures": ["Array.lights[v.frame]"],
        **({"part_visibility": [{"*": True}, *rules]} if rules else {}),
    }


# ---------------------------------------------------------------- Files


def items() -> dict:
    """All Bedrock items to their devices."""
    usual = {**{name: name for name in DEVICES}, **{name: device for name, (device, _) in SHOWN.items()}}
    return {**usual, **{name: usual[of] for name, of in AIMED.items()}}


def definition(name: str, device: str) -> dict:
    """When Geyser shows the item, and how. The ones that only others see are never in an inventory."""
    is_device = {"type": "match", "property": "custom_model_data", "value": f"cyberente:{device}"}
    options = {"allow_offhand": True, "display_handheld": True}
    if name in DEVICES:
        return {"predicate": is_device, "bedrock_options": options}
    shown = SHOWN.get(AIMED.get(name, name))
    predicate = is_device
    if shown:
        predicate = [is_device, {"type": "range_dispatch", "property": "custom_model_data", "index": 0, "threshold": shown[1]}]
    return {"predicate": predicate, "bedrock_options": {"icon": f"cyberente.{device}", **options}}


def generate(back: float) -> None:
    """:param back: all parts are this far behind the hand (blocks)"""
    for path in (BEDROCK / "textures/entity/device").glob("*.png"):
        path.unlink()

    def behind(parts) -> list:
        def moved(point):
            return point and (*point[:2], point[2] - back)

        return [replace(part, center=moved(part.center), pivot=moved(part.pivot)) for part in parts]

    controllers = {}
    for name in DEVICES:
        parts = parts_of(name)
        atlas = ships.Atlas(behind([part for shapes in parts.values() for part in shapes]))
        geometry(name, parts, atlas, behind)
        paints = look(name).paints
        for index, paint in enumerate(paints):
            write_png(BEDROCK / f"textures/entity/device/{name}_{index}.png", atlas.image(paint=glowing(paint)))
        controllers[f"controller.render.cyberente.{name}"] = render_controller(name, parts)
        print(f"{name} for Bedrock: {len(paints)} textures of {atlas.size}")
    for name, device in items().items():
        attachable(name, device)
    write_json(
        BEDROCK / "render_controllers/cyberente.device.render_controllers.json",
        {"format_version": "1.10.0", "render_controllers": controllers},
    )
    animations()
