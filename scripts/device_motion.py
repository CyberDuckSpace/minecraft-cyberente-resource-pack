"""
What moves and glows on the devices in the hand on Java; their shapes are in device_design.py. Bedrock takes the
same numbers and colors, see device_bedrock.py.

- At rest the lights pulse, and one runs around the ring of the gravity laser: an animated texture.
- A shot starts the cooldown of a gun, and the client knows how much of it is left: a list of models with recoil, flash and
  light strips that fill up again. Nothing has to be sent for that.
- In the hand the guns are loaded crossbows, so the arms are lifted (two_hands.py); these have the same models held in another way.
- The bit of the drill turns while the player presses the button to attack, the mining laser glows brighter while they press
  the one to use.

A client knows neither the cooldown nor the buttons of others. For these the plugin sends a number, the first one in
``custom_model_data``: what is left of the cooldown (1 = just shot, 0 = ready), or 1 while a tool works. Without it
others see the device at rest. The contract with CyberEnte-Space is in docs/development.md, test_devices.py checks it.
"""

import math
from dataclasses import dataclass, replace

import generate_ships as ships
import two_hands
from device_design import BEAM_CORE, BIT_ANGLES, DEVICES, DRILL_BODY, RING_LIGHTS, bit, flash
from generate_ufo import mix, shade

FOLDER = "cyberente:item/device"

# How bright the lights are right after a shot
SPENT = 0.5

# In pixels, where the game holds minecraft:item/handheld. In third person +Y is forward and +Z up along the arm, which
# is lifted a bit; in first person -Z is forward. The game mirrors all of it for the left hand.
HOLD = {
    "thirdperson_righthand": {"rotation": [72, 0, 0], "translation": [0, 0.72, 0.77]},
    "firstperson_righthand": {"rotation": [2, 4, 0], "translation": [0.96, 0.68, -1.4]},
}


@dataclass(frozen=True)
class Kick:
    """How far a shot throws the gun back (pixels) and its muzzle up (degrees)."""

    back: float
    up: float
    turn: float

    def moved(self, view: str, part: float) -> dict:
        """:param part: 1 = all of it"""
        hold = HOLD[view]
        x, y, z = hold["translation"]
        tilt, *rest = hold["rotation"]
        if view.startswith("first"):
            y, z = y + self.up * part, z + self.back * part
        else:
            y, z = y - self.back * part, z + self.up * part
        return {"rotation": [ships.r(tilt + self.turn * part), *rest], "translation": [ships.r(v) for v in (x, y, z)]}


@dataclass(frozen=True)
class Gun:
    """
    :param pause: ticks between two shots without upgrades; with a shorter one all of it is faster
    :param kick: at the shot
    :param rest: how much of it is left in each tick after that; then the gun is still
    :param steps: pixels of the light strip
    :param muzzle: its front end, see device_design.py
    :param dark: how bright the strips and the other lights are right after a shot. A fast gun must not flicker
    """

    pause: int
    kick: Kick
    rest: tuple
    steps: int
    muzzle: float
    dark: tuple = (0.22, SPENT)


GUNS = {
    "laser_gun": Gun(15, Kick(1.9, 0.25, 6), (1, 0.7, 0.42, 0.2, 0.07), 5, 0.99),
    "laser_smg": Gun(4, Kick(1.1, 0.12, 1.6), (1,), 2, 1.15, (0.8, 0.9)),
    "laser_rifle": Gun(50, Kick(2.6, 0.2, 4), (1, 0.92, 0.75, 0.56, 0.39, 0.25, 0.14, 0.06), 10, 1.72),
}

# The size of the flash in the first ticks after a shot
FLASHES = (1.0, 0.6)


@dataclass(frozen=True)
class State:
    """
    :param threshold: from how much of the cooldown on
    :param kick: how much of the recoil is left
    :param level: lit pixels of the strip
    :param flash: index in FLASHES
    """

    threshold: float
    kick: float
    level: int
    flash: int | None


def states(gun: Gun) -> list:
    """From the shot on, one for every tick in which something changes."""
    found = []
    for tick in range(gun.pause):
        look = (
            gun.rest[tick] if tick < len(gun.rest) else 0,
            gun.steps * tick // gun.pause,
            tick if tick < len(FLASHES) else None,
        )
        # Half a tick less, so rounding does not matter
        threshold = round((gun.pause - tick - 0.5) / gun.pause, 4)
        if found and look == (found[-1].kick, found[-1].level, found[-1].flash):
            found[-1] = replace(found[-1], threshold=threshold)
        else:
            found.append(State(threshold, *look))
    return found


# ---------------------------------------------------------------- Lights

METER = "_meter"
GROOVE = (0x16, 0x4A, 0x58)
FLASH_COLORS = {"flash": (0x9C, 0xFF, 0x8E), "flash_core": (0xEC, 0xFF, 0xE4)}
BEAM_COLORS = {"beam": (0xFF, 0xB0, 0x40), "beam_core": (0xFF, 0xF2, 0xC8)}
HOT = (0xFF, 0xF0, 0xA8)

# How dark the lights get between two pulses
PULSE = 0.74
# A light with a tail, behind it the ring is dark; there are two of them
TAIL = (1.0, 0.62, 0.32, 0.12, 0, 0, 0, 0)

# (frames, ticks for each) of the animated textures; the game blends them
REST = (2, 30)
RING_REST = (16, 4)
WORKING = (6, 4)
# One picture for each place of the bit, not blended
TURNING = (len(BIT_ANGLES), 1)


def is_light(role: str) -> bool:
    return role.removesuffix(METER) in ships.LIGHTS or role.startswith(("ring_", "flash", "beam"))


def color_of(role: str, x: int, y: int, width: int, height: int) -> tuple:
    return ships.light(ships.LIGHTS[role.removesuffix(METER)], x, y, width, height)


def dimmed(px: tuple, factor: float) -> tuple:
    return shade(px[:3], factor, px[3])


def along(x: int, y: int, width: int, height: int, side: str) -> tuple:
    """(pixels from the start of a light strip, its length); it starts at the back, or below if it stands upright."""
    if side == "top":
        return height - 1 - y, height
    if side == "bottom":
        return y, height
    return (width - 1 - x, width) if width > height else (height - 1 - y, height)


def resting(phase: float):
    """:param phase: 0 to 1, of one pulse"""

    def paint(role, x, y, width, height, side) -> tuple:
        if role.startswith("ring_"):
            # Two rounds of the light for one pulse
            behind = (round(phase * RING_REST[0]) - int(role.removeprefix("ring_"))) % len(TAIL)
            return shade(mix(GROOVE, ships.LIGHTS["cyan"], TAIL[behind]), 1.0)
        bright = PULSE + (1 - PULSE) * (0.5 + 0.5 * math.cos(2 * math.pi * phase))
        return dimmed(color_of(role, x, y, width, height), bright)

    return paint


def charging(level: int, gun: Gun):
    """After a shot: strips are lit up to a level, all other lights get brighter with it."""

    def paint(role, x, y, width, height, side) -> tuple:
        px = color_of(role, x, y, width, height)
        strip, others = gun.dark
        if role.endswith(METER):
            place, length = along(x, y, width, height, side)
            return px if place < length * level // gun.steps else dimmed(px, strip)
        return dimmed(px, others + (1 - others) * level / gun.steps)

    return paint


def working(phase: float):
    """Hot, and waves run through the strips to the front. Nothing gets darker than at rest."""

    def paint(role, x, y, width, height, side) -> tuple:
        if role in BEAM_COLORS:
            return shade(BEAM_COLORS[role], 0.93 + 0.07 * math.cos(2 * math.pi * phase))
        heat = 0.35
        if role.endswith(METER):
            place, length = along(x, y, width, height, side)
            heat = 0.4 + 0.4 * math.cos(2 * math.pi * (place / length - phase))
        return shade(mix(color_of(role, x, y, width, height), HOT, heat), 1.0)

    return paint


def flashing(role, x, y, width, height, side) -> tuple:
    return shade(FLASH_COLORS[role], 1.0)


def turning(shown: int):
    """All places of the bit are in the model, only one of them can be seen."""

    def paint(role, x, y, width, height, side) -> tuple:
        place, metal = role.split(":")
        return ships.pixel(metal, x, y, width, height, side) if int(place) == shown else (0, 0, 0, 0)

    return paint


# ---------------------------------------------------------------- Models and textures


@dataclass(frozen=True)
class Texture:
    """
    :param frames: rows of pixels, one picture below the other
    :param ticks: for each frame; 0 = it stands still
    """

    frames: list
    ticks: int = 0
    blend: bool = True

    def rows(self) -> list:
        return [row for frame in self.frames for row in frame]

    def meta(self) -> dict | None:
        if len(self.frames) < 2:
            return None
        return {"animation": {"frametime": self.ticks, **({"interpolate": True} if self.blend else {})}}


def animated(atlas, paint_at, timing: tuple, blend: bool = True) -> Texture:
    frames, ticks = timing
    pictures = [atlas.image(paint=paint_at(index / frames if blend else index)) for index in range(frames)]
    return Texture(pictures, ticks, blend)


def element(part, atlas, texture: str, scale: float = 16) -> dict:
    """One box of a model, with its picture from another texture than the body."""
    made = ships.java_element(part, atlas, scale, 8)
    for side, face in made["faces"].items():
        face["texture"] = f"#{texture}"
        if part.role.endswith(METER) and side == "east":
            # Both sides of the device have the same picture, so on one of them front and back have to change places
            left, top, right, bottom = face["uv"]
            face["uv"] = [right, top, left, bottom]
    if texture != "turn":
        made |= {"shade": False, "light_emission": 15}
    return made


class DeviceLook:
    """All models and textures of one device, by their names without folder."""

    def __init__(self, name: str, back: float, display: dict) -> None:
        """
        :param back: all parts are this far behind the hand (blocks)
        :param display: how it is held at rest
        """
        self.name = name
        self.back = back
        self.display = display
        self.models: dict = {}
        self.textures: dict = {}

        parts = self.placed(DEVICES[name])
        self.lights = ships.Atlas([part for part in parts if is_light(part.role)], 16)
        self.body = ships.Atlas([part for part in parts if not is_light(part.role)])
        self.textures[f"{name}_held"] = Texture([self.body.image()])
        self.textures[f"device/{name}_rest"] = animated(self.lights, resting, RING_REST if name == "gravity_laser" else REST)
        self.models[f"{name}_held"] = {
            "textures": {"ship": f"cyberente:item/{name}_held", "glow": f"{FOLDER}/{name}_rest", "particle": "#ship"},
            "elements": self.elements(parts),
            "display": display,
        }
        self.held = self.model()

    def placed(self, parts) -> list:
        return [replace(part, center=self.behind(part.center), pivot=part.pivot and self.behind(part.pivot)) for part in parts]

    def behind(self, point: tuple) -> tuple:
        return (*point[:2], point[2] - self.back)

    def elements(self, parts) -> list:
        return [
            element(part, self.lights, "glow") if is_light(part.role) else ships.java_element(part, self.body, 16, 8)
            for part in parts
        ]

    def build(self) -> None:
        """What it looks like while it is used."""
        if self.name in GUNS:
            usual = self.gun(GUNS[self.name])
            self.held = {
                "type": "minecraft:select",
                "property": "minecraft:charge_type",
                "cases": [{"when": "arrow", "model": self.aimed(usual)}],
                "fallback": usual,
            }
        elif self.name == "mining_drill":
            self.held = self.tool("key.attack", self.drill())
        elif self.name == "mining_laser":
            self.held = self.tool("key.use", self.beam())

    def model(self, name: str | None = None) -> dict:
        return {"type": "minecraft:model", "model": f"{FOLDER}/{name}" if name else f"cyberente:item/{self.name}_held"}

    # -------------------------------- Guns

    def gun(self, gun: Gun) -> dict:
        entries = []
        for level in range(gun.steps):
            self.textures[f"device/{self.name}_charge_{level}"] = Texture([self.lights.image(paint=charging(level, gun))])
        for index, state in enumerate(states(gun)):
            entries.append({"threshold": state.threshold, "model": self.shot(gun, state, index)})
        # The lowest first, as the game sorts them
        entries.reverse()

        def dispatch(source: dict, fallback: dict) -> dict:
            return {"type": "minecraft:range_dispatch", **source, "entries": entries, "fallback": fallback}

        others = dispatch({"property": "minecraft:custom_model_data", "index": 0}, self.model())
        return dispatch({"property": "minecraft:cooldown"}, others)

    def aimed(self, node: dict) -> dict:
        """The same models in both hands."""
        if node["type"] == "minecraft:model":
            name = node["model"].removeprefix("cyberente:item/").removeprefix("device/")
            model = self.models.get(f"device/{name}") or self.models[name]
            display = model.get("display", self.display)
            self.models[f"device/{name}_aimed"] = {
                "parent": node["model"],
                "display": {view: two_hands.held(view, display[view]) for view in HOLD},
            }
            return self.model(f"{name}_aimed")
        changed = dict(node)
        for key in ("models", "entries"):
            if key in node:
                changed[key] = [
                    {**child, "model": self.aimed(child["model"])} if "threshold" in child else self.aimed(child) for child in node[key]
                ]
        if "fallback" in node:
            changed["fallback"] = self.aimed(node["fallback"])
        return changed

    def kicked(self, gun: Gun, part: float, scale: float = 1) -> dict:
        return {
            view: {**gun.kick.moved(view, part), "scale": [ships.r(v * scale) for v in self.display[view]["scale"]]}
            for view in HOLD
        }

    def shot(self, gun: Gun, state: State, index: int) -> dict:
        name = f"{self.name}_shot_{index}"
        look = {
            "parent": f"cyberente:item/{self.name}_held",
            "textures": {"glow": f"{FOLDER}/{self.name}_charge_{state.level}"},
        }
        if state.kick:
            look["display"] = self.kicked(gun, state.kick)
        self.models[f"device/{name}"] = look
        if state.flash is None:
            return self.model(name)
        parts = self.placed(flash(gun.muzzle, FLASHES[state.flash]))
        atlas = ships.Atlas(parts, 16)
        self.textures[f"device/{self.name}_flash_{state.flash}"] = Texture([atlas.image(paint=flashing)])
        texture = f"{FOLDER}/{self.name}_flash_{state.flash}"
        self.models[f"device/{self.name}_flash_{state.flash}"] = {
            "textures": {"glow": texture, "particle": "#glow"},
            # Half as large and shown twice as large: it is further away than models may reach
            "elements": [element(part, atlas, "glow", 8) for part in parts],
            "display": self.kicked(gun, state.kick, 2),
        }
        return {"type": "minecraft:composite", "models": [self.model(name), self.model(f"{self.name}_flash_{state.flash}")]}

    # -------------------------------- Tools

    def tool(self, button: str, on: dict) -> dict:
        """
        Who holds it in their own view knows the button, for others the plugin says when it works. With an empty battery (the
        bar below the item) the button does nothing.
        """
        pressed = {
            "type": "minecraft:range_dispatch",
            "property": "minecraft:damage",
            "entries": [{"threshold": 0.985, "model": self.model()}],
            "fallback": on,
        }
        told = {
            "type": "minecraft:range_dispatch",
            "property": "minecraft:custom_model_data",
            "index": 0,
            "entries": [{"threshold": 0.5, "model": on}],
            "fallback": self.model(),
        }
        own = {
            "type": "minecraft:condition",
            "property": "minecraft:keybind_down",
            "keybind": button,
            "on_true": pressed,
            "on_false": told,
        }
        return {"type": "minecraft:condition", "property": "minecraft:view_entity", "on_true": own, "on_false": told}

    def drill(self) -> dict:
        """The bit at all its places at once, of which the texture shows one after another."""
        places = [
            replace(part, role=f"{place}:{part.role}") for place in range(len(BIT_ANGLES)) for part in self.placed(bit(place))
        ]
        atlas = ships.Atlas(places)
        self.textures["device/mining_drill_turn"] = animated(atlas, turning, TURNING, blend=False)
        self.textures["device/mining_drill_glow"] = Texture([self.lights.image(paint=working(0))])
        self.models["device/mining_drill_on"] = {
            "textures": {
                "ship": "cyberente:item/mining_drill_held",
                "glow": f"{FOLDER}/mining_drill_glow",
                "turn": f"{FOLDER}/mining_drill_turn",
                "particle": "#ship",
            },
            "elements": [*self.elements(self.placed(DRILL_BODY)), *(element(part, atlas, "turn") for part in places)],
            "display": self.display,
        }
        return self.model("mining_drill_on")

    def beam(self) -> dict:
        self.textures["device/mining_laser_glow"] = animated(self.lights, working, WORKING)
        self.models["device/mining_laser_on"] = {
            "parent": "cyberente:item/mining_laser_held",
            "textures": {"glow": f"{FOLDER}/mining_laser_glow"},
        }
        parts = self.placed(BEAM_CORE)
        atlas = ships.Atlas(parts, 16)
        self.textures["device/mining_laser_beam"] = animated(atlas, working, WORKING)
        self.models["device/mining_laser_beam"] = {
            "textures": {"glow": f"{FOLDER}/mining_laser_beam", "particle": "#glow"},
            "elements": [element(part, atlas, "glow") for part in parts],
            "display": self.display,
        }
        models = [self.model("mining_laser_on"), self.model("mining_laser_beam")]
        return {"type": "minecraft:composite", "models": models}
