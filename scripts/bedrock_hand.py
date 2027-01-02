"""
What a Bedrock client shows of an item in a hand: evaluates the Molang of the finished attachable and puts its bones where the
player of the game holds them. ``device_bedrock_preview.py`` draws it, ``test_bedrock_devices.py`` checks it. Only the standard
library.

Places are in blocks around the eyes, which look along -Z, like in ``item_models.py`` and ``device_preview.py`` for Java.
"""

import json
import math
import re
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

from bedrock_preview import Molang
from car_render import CORNERS

ROOT = Path(__file__).resolve().parent.parent / "bedrock"

# ---------------------------------------------------------------- Places


def times(a: list, b: list) -> list:
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def move(x: float, y: float, z: float) -> list:
    return [[1, 0, 0, x], [0, 1, 0, y], [0, 0, 1, z], [0, 0, 0, 1]]


def stretch(x: float, y: float, z: float) -> list:
    return [[x, 0, 0, 0], [0, y, 0, 0], [0, 0, z, 0], [0, 0, 0, 1]]


def turn(axis: int, degrees: float) -> list:
    matrix = move(0, 0, 0)
    a, b = [(1, 2), (2, 0), (0, 1)][axis]
    matrix[a][a] = matrix[b][b] = math.cos(math.radians(degrees))
    matrix[b][a] = math.sin(math.radians(degrees))
    matrix[a][b] = -matrix[b][a]
    return matrix


def joint(pivot, position=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1)) -> list:
    """A bone, or a turned box. X is mirrored in the files, so angles around X and Y are negative."""
    result = move(-pivot[0] - position[0], pivot[1] + position[1], pivot[2] + position[2])
    for axis, sign in ((2, 1), (1, -1), (0, -1)):
        if rotation[axis]:
            result = times(result, turn(axis, sign * rotation[axis]))
    return times(times(result, stretch(*scale)), move(pivot[0], -pivot[1], -pivot[2]))


def at(matrix: list, point) -> tuple:
    return tuple(sum(matrix[i][k] * (*point, 1)[k] for k in range(4)) for i in range(3))


# ---------------------------------------------------------------- Player of the game


def swing(part: float) -> tuple:
    """animation.player.first_person.attack_rotation: what it adds to (position, rotation) of the right arm."""

    def wave(degrees: float) -> float:
        return math.sin(math.radians(degrees))

    fade, late = wave((1 - part) * 180), (1 - part) ** 2
    across = wave(fade * part * 112)
    position = (max(-7, -15.5 * across) * across, wave(fade * late * 200) * 7.5 - fade * part * 15, wave(fade * part * 120) * 1.75)
    turned = wave(fade * late * 280)
    return position, (turned * -60, turned * 40, turned * 20)


SHOULDERS = {"main_hand": (-5, 22, 0), "off_hand": (5, 22, 0)}
HANDS = {"main_hand": (-6, 15, 1), "off_hand": (6, 15, 1)}
# animation.player.first_person.empty_hand and base_pose
ARM = ((13.5, -10, 12), (95, -45, 115))
EYES_Y = 27.41
# animation.player.holding: an arm with something in its hand is lifted a bit
HOLDING = (-18, 0, 0)
# The same with a gun in the main hand, see device_bedrock.player_pose; the other arm comes to the front of it
AIMING = (-93, 0, 0)
SUPPORT = (-93, 42, 0)


def bone_of_item(slot: str, is_first: bool, attack: float, is_aimed: bool = False) -> list:
    """From the files of the attachable to the eyes, or to the player in third person, who stands still."""
    pivot, hand = SHOULDERS[slot], HANDS[slot]
    # The model of an attachable begins 24 pixels below its bone
    held = move(-hand[0], hand[1] - 24, hand[2])
    if not is_first:
        return times(joint(pivot, rotation=AIMING if is_aimed else HOLDING), held)
    arm = move(0, 0, 0)
    if slot == "main_hand":
        more = swing(attack)
        arm = joint(pivot, *([a + b for a, b in zip(base, added)] for base, added in zip(ARM, more)))
    eyes = times(turn(1, 180), move(0, -EYES_Y, 0))
    return times(eyes, times(arm, times(move(0, 0, -1), held)))


# ---------------------------------------------------------------- Item


@cache
def read(pattern: str, key: str) -> dict:
    found = {}
    for path in ROOT.glob(pattern):
        found.update(json.loads(path.read_text(encoding="utf-8"))[key])
    return found


@cache
def description(name: str) -> dict:
    path = ROOT / f"attachables/cyberente.{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))["minecraft:attachable"]["description"]


@cache
def aimed() -> set:
    """All items that lift both arms."""
    pose = read("animations/*.json", "animations")["animation.player.holding"]
    return set(re.findall(r"'(cyberente:\w+)'", pose["bones"]["rightarm"]["rotation"][0]))


@cache
def geometry(identifier: str) -> dict:
    path = ROOT / f"models/entity/{identifier}.geo.json"
    return json.loads(path.read_text(encoding="utf-8"))["minecraft:geometry"][0]


@dataclass(frozen=True)
class Moment:
    """
    What a client knows.

    :param time: seconds
    :param cooldowns: category to seconds that are left
    :param attack: of the moving arm, 0 to 1
    :param before: variables that the item still has from the last picture
    :param delta: seconds since then
    """

    time: float = 0
    cooldowns: dict = field(default_factory=dict)
    attack: float = 0
    slot: str = "main_hand"
    is_first: bool = True
    skin_id: float = 0
    before: dict = field(default_factory=dict)
    delta: float = 0.05


class Held:
    """One picture of an item."""

    def __init__(self, name: str, moment: Moment) -> None:
        self.description = description(name)
        self.moment = moment

        def cooldown(category: str) -> float:
            return moment.cooldowns.get(category.strip("'"), 0.0)

        self.names = {
            **moment.before,
            "c.item_slot": f"'{moment.slot}'",
            "c.is_first_person": float(moment.is_first),
            "c.owning_entity->v.attack_time": moment.attack,
            "c.owning_entity->q.cooldown_time_remaining": cooldown,
            "q.cooldown_time_remaining": cooldown,
            "q.life_time": moment.time,
            "q.anim_time": moment.time,
            "q.delta_time": moment.delta,
            "q.skin_id": moment.skin_id,
        }
        for line in self.description["scripts"]["pre_animation"]:
            variable, expression = line.removesuffix(";").split(" = ", 1)
            self.names[variable] = self.value(expression)

    def value(self, text):
        return Molang.value(text, self.names)

    def variables(self) -> dict:
        return {name: value for name, value in self.names.items() if name.startswith("v.")}

    def controller(self) -> dict:
        (name,) = self.description["render_controllers"]
        return read("render_controllers/*.json", "render_controllers")[name]

    def texture(self) -> Path:
        (which,) = self.controller()["textures"]
        if which.startswith("Array"):
            array, index = which.removesuffix("]").split("[")
            entries = self.controller()["arrays"]["textures"][array]
            # A number that is too large starts again in the game; here it is an error
            which = entries[int(self.value(index))]
        return ROOT / f"{self.description['textures'][which.removeprefix('Texture.')]}.png"

    def visible(self) -> set:
        bones = {bone["name"] for bone in self.bones()}
        shown = set(bones)
        for rule in self.controller().get("part_visibility", []):
            for name, condition in rule.items():
                changed = bones if name == "*" else {name}
                shown = shown | changed if condition is True or self.value(condition) else shown - changed
        return shown

    def bones(self) -> list:
        return geometry(self.description["geometry"]["default"])["bones"]

    def motion(self, bone: str) -> dict:
        """All animations that run, added."""
        found = {"position": [0, 0, 0], "rotation": [0, 0, 0], "scale": [1, 1, 1]}
        for entry in self.description["scripts"]["animate"]:
            for short, condition in entry.items() if isinstance(entry, dict) else [(entry, 1)]:
                if not self.value(condition):
                    continue
                animation = read("animations/*.json", "animations")[self.description["animations"][short]]
                for kind, value in animation["bones"].get(bone, {}).items():
                    values = [self.value(each) for each in (value if isinstance(value, list) else [value] * 3)]
                    if kind == "scale":
                        found[kind] = [a * b for a, b in zip(found[kind], values)]
                    else:
                        found[kind] = [a + b for a, b in zip(found[kind], values)]
        return found

    def places(self, root: list) -> dict:
        """Bone to where it is."""
        found = {}
        for bone in self.bones():
            motion = self.motion(bone["name"])
            own = joint(bone["pivot"], motion["position"], motion["rotation"], motion["scale"])
            found[bone["name"]] = times(found.get(bone.get("parent"), root), own)
        return found

    def faces(self, root: list | None = None):
        """(four corners in blocks, where they are in the texture in pixels of the model) of each side that is seen."""
        for _, box, place in self.boxes(root):
            ends = corners(box)
            low, high = ends[0], ends[-1]
            for side, uv in box["uv"].items():
                points = [at(place, [(low, high)[corner[i]][i] for i in range(3)]) for corner in CORNERS[side]]
                (u, v), (width, height) = uv["uv"], uv["uv_size"]
                # Lying pictures count from the other end than in Java
                left, top, right, bottom = (u + width, v + height, u, v) if side in ("up", "down") else (u, v, u + width, v + height)
                yield points, [(left, top), (right, top), (right, bottom), (left, bottom)]

    def texture_size(self) -> int:
        return geometry(self.description["geometry"]["default"])["description"]["texture_width"]

    def boxes(self, root: list | None = None):
        """(bone, box, where it is) of all that is seen, in blocks. ``root``: where its first bone hangs, usually the hand."""
        is_aimed = self.moment.slot == "main_hand" and self.description["identifier"] in aimed()
        root = root or bone_of_item(self.moment.slot, self.moment.is_first, self.moment.attack, is_aimed)
        places, shown = self.places(times(stretch(1 / 16, 1 / 16, 1 / 16), root)), self.visible()
        for bone in self.bones():
            for box in bone.get("cubes", []) if bone["name"] in shown else []:
                yield bone["name"], box, times(places[bone["name"]], joint(box.get("pivot", (0, 0, 0)), (0, 0, 0), box.get("rotation", (0, 0, 0))))

    def points(self, bone: str | None = None) -> list:
        """All corners, or those of one bone."""
        return [
            at(place, corner)
            for name, box, place in self.boxes()
            if bone in (None, name)
            for corner in corners(box)
        ]


def corners(box: dict) -> list:
    """The one at index 4x + 2y + z is the low or the high one of each axis, as Java sees them."""
    (x, y, z), (width, height, depth) = box["origin"], box["size"]
    return [(a, b, c) for a in (-x - width, -x) for b in (y, y + height) for c in (z, z + depth)]
