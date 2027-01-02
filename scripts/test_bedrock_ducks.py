#!/usr/bin/env python3
"""
Checks the ducks of Quakenburg for Bedrock: every side of every duck is where it is on Java and has the same colours, in every frame and
while it sways, and without the plugin they stand. Java is the measure, see test_ducks.py.

Run from the repo root: ``python3 -I scripts/test_bedrock_ducks.py``.
"""

import json
import math
import sys
import unittest
from functools import cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from bedrock_ducks import BEDROCK_Y_OFFSET, LOOKS, MARKER_HEIGHT, MARKER_SIZE, QUACK, SIT, STAND, SWIM, WALK  # noqa: E402
from bedrock_hand import Held, Moment, description, geometry, move  # noqa: E402
from box_models import ITEMS, ROOT  # noqa: E402
from car_render import java_item_quads, read_png, rotate  # noqa: E402
from generate_ducks import STEPS  # noqa: E402

# The contract with the plugin, see docs/quakenburg.md. Only change it together with CyberEnte-Space (DuckLook, Townsfolk).
NAMES = {
    "fridolin",
    "zahnrad",
    "mayor_cream",
    "harbour_brown",
    "market_rust",
    "market_brown",
    "market_lilac",
    "market_cream",
    "banker_lilac",
    "knit_cap_brown",
    "knit_cap_slate_9a9aa5",
    "knit_cap_olive_4e9a57",
    "straw_hat_olive",
    "straw_hat_slate",
    "kerchief_slate",
    "kerchief_rust_5cb8a0",
    "kerchief_cream_4f86d9",
    "kerchief_lilac_e56fa5",
    "shawl_brown",
    "shawl_olive_d9a441",
    "shawl_slate_8a6bb8",
    "chick_lemon",
    "chick_cocoa",
    "chick_apricot",
}
SIGNS = {"shop", "missions", "workshop", "bank", "harbour", "guide", "sell", "flags", "lucky", "recipes", "races", "auction", "storage", "station_chest", "crate", "bench"}
# What the plugin shows one after the other (DuckAnimation): frame, roll to the right, pitch forward and blocks up, each for 0.2 seconds
WAVES = [(5, 0, 3, 0.03), (5, 0, 3, 0.03), (6, 0, -3, 0), (6, 0, -3, 0)]
MOTIONS = {
    STAND: [(0, 0, 0, 0)] * 3,
    WALK: [(1, 5, 0, 0), (2, 0, 0, 0.04), (3, -5, 0, 0), (4, 0, 0, 0.04)] * 2,
    SWIM: WAVES * 2,
    QUACK: [(frame, 0, 0, 0) for frame in (7, 8, 7, 0, 7, 8, 0, 0)],
    SIT: [(9, 0, 0, 0)] * 3,
}
# Pictures in each frame, and how long after its beginning the first one is drawn (seconds), as no number is exact there
PICTURES, LATE = 5, 0.01
DELTA = 0.2 / PICTURES


def signal(activity: int) -> int:
    """The skin ID that Geyser makes of the left leg."""
    return activity * 10 + 5 if activity else 0


def look(name: str, skin_id: float, before: dict | None = None, delta: float = 0.0, slot: str = "head", is_first: bool = False, time: float = 0) -> Held:
    return Held(name, Moment(time=time, slot=slot, is_first=is_first, skin_id=skin_id, before=before or {}, delta=delta))


def play(name: str, activity: int, before: dict | None = None):
    """(frame that should be seen, picture at its end), after it has done something else."""
    held = look(name, signal(activity), before or look(name, 0).variables(), DELTA - LATE)
    held = look(name, signal(activity), held.variables(), LATE)
    for index, expected in enumerate(MOTIONS[activity]):
        for picture in range(PICTURES):
            if index or picture:
                held = look(name, signal(activity), held.variables(), DELTA)
        yield expected, held


@cache
def pixels(path: Path) -> list:
    return read_png(path)


def side(points, uv, image: list) -> tuple:
    """Its corners and a few of its colours, to compare."""
    corners = tuple(tuple(round(value + 0.00013, 3) for value in point) for point in points)
    (left, top), _, (right, bottom), _ = uv
    colors = []
    for across, along in ((0.1, 0.1), (0.9, 0.1), (0.5, 0.5), (0.1, 0.9), (0.9, 0.9)):
        # Not where two pixels meet
        x, y = left + (right - left) * across + 0.003, top + (bottom - top) * along + 0.003
        colors.append(tuple(image[int(y)][int(x)][:3]))
    return corners, colors


def on_bedrock(held: Held) -> dict:
    image = pixels(held.texture())
    return dict(side(points, uv, image) for points, uv in held.faces(move(0, 0, 0)))


def on_java(name: str, frame: int, roll: float = 0, pitch: float = 0, lift: float = 0) -> dict:
    """As the displays of the plugin show it (DuckBody.transformation), seen from the south like the file."""
    sides = {}
    for item, colors in LOOKS[name].java:
        model = json.loads((ITEMS / f"duck/{item}.json").read_text(encoding="utf-8"))["model"]
        paints = tuple(tuple(int(color[i : i + 2], 16) for i in (1, 3, 5)) for color in colors)
        for points, uv, image in java_item_quads(model, frame / STEPS, paints):
            moved = []
            for point in points:
                # A display turns its item around; there +Z is the front and the turns of the plugin follow
                x, y, z = rotate(rotate((-point[0], point[1], -point[2]), (0, 0, 0), 2, roll), (0, 0, 0), 0, pitch)
                moved.append((-x, y + lift, -z))
            corners, seen = side(moved, uv, image)
            sides[corners] = seen
    return sides


class SameAsJava(unittest.TestCase):
    def assert_same(self, java: dict, bedrock: dict, what: str) -> None:
        self.assertEqual(len(java), len(bedrock), what)
        left = dict(bedrock)
        for corners, colors in java.items():
            found = corners if corners in left else min(left, key=lambda other: math.dist(sum(other, ()), sum(corners, ())))
            self.assertLess(math.dist(sum(found, ()), sum(corners, ())), 0.008, f"{what}: {corners}")
            for one, other in zip(colors, left.pop(found)):
                self.assertLessEqual(max(abs(a - b) for a, b in zip(one, other)), 1, f"{what}: {corners}")

    def test_every_model_in_every_frame(self) -> None:
        for name in {look.model: name for name, look in LOOKS.items()}.values():
            seen = set()
            for activity in MOTIONS:
                for (frame, roll, pitch, lift), held in play(f"duck_{name}", activity):
                    self.assertEqual(frame, held.names["v.frame"], f"{name} {activity}")
                    if (activity, frame) in seen:
                        continue
                    seen.add((activity, frame))
                    self.assert_same(on_java(name, frame, roll, pitch, lift), on_bedrock(held), f"{name} {frame}")
            self.assertEqual(set(range(10)), {frame for _, frame in seen})

    def test_every_look(self) -> None:
        for name in NAMES:
            self.assert_same(on_java(name, 0), on_bedrock(look(f"duck_{name}", 0)), name)

    def test_stays_in_time(self) -> None:
        for activity in MOTIONS:
            for (frame, *sway), held in play("duck_fridolin", activity):
                self.assertEqual(frame, held.names["v.frame"])
                for wanted, name in zip(sway, ("roll", "pitch", "lift")):
                    self.assertAlmostEqual(wanted, held.names[f"v.{name}"], 5, f"{activity} {frame} {name}")

    def test_changes_softly(self) -> None:
        """From each thing it does to each other one: the frame changes at once, the body never jumps."""
        for before in MOTIONS:
            *_, (_, held) = play("duck_fridolin", before)
            for after in MOTIONS:
                if after == before:
                    continue
                last = held.variables()
                for _, now in play("duck_fridolin", after, last):
                    pass
                first = look("duck_fridolin", signal(after), last, 0.016)
                self.assertEqual(MOTIONS[after][0][0], first.names["v.frame"])
                self.assertLess(abs(first.names["v.roll"] - last["v.roll"]), 0.5)
                self.assertLess(abs(first.names["v.pitch"] - last["v.pitch"]), 0.5)
                self.assertLess(abs(first.names["v.lift"] - last["v.lift"]), 0.005)

    def test_stands_without_the_plugin(self) -> None:
        # The last one is how an armor stand of Minecraft stands: -1 degree around X and Z
        for skin_id in (0, 10001):
            self.assert_same(on_java("mayor_cream", 0), on_bedrock(look("duck_mayor_cream", skin_id)), "stands")

    def test_the_sole_is_at_the_feet_of_the_stand(self) -> None:
        self.assertEqual(0, BEDROCK_Y_OFFSET, "the stand is where the duck is")
        for name in NAMES:
            lowest = min(point[1] for corners in on_bedrock(look(f"duck_{name}", 0)) for point in corners)
            self.assertAlmostEqual(0, lowest, 3, name)


class Files(unittest.TestCase):
    def test_names(self) -> None:
        self.assertEqual(NAMES, set(LOOKS))
        self.assertEqual(NAMES, {path.stem for path in (ITEMS / "duck/bedrock").glob("*.json")})
        mappings = json.loads((ROOT / "geysermc/geyser_mappings.json").read_text(encoding="utf-8"))["items"]["minecraft:paper"]
        found = {entry["model"]: entry["bedrock_identifier"] for entry in mappings}
        icons = json.loads((ROOT / "bedrock/textures/item_texture.json").read_text(encoding="utf-8"))["texture_data"]
        wanted = {f"cyberente:duck/bedrock/{name}": f"cyberente:duck_{name}" for name in NAMES}
        wanted |= {f"cyberente:town/marker/{name}": f"cyberente:town_marker_{name}" for name in SIGNS}
        for model, identifier in wanted.items():
            self.assertEqual(identifier, found.get(model))
            self.assertEqual(identifier, description(identifier.removeprefix("cyberente:"))["identifier"])
            self.assertIn(identifier.replace(":", "."), icons)
        ours = {each for each in found.values() if each.startswith(("cyberente:duck_", "cyberente:town_marker_"))}
        self.assertEqual(set(wanted.values()), ours)

    def test_one_controller(self) -> None:
        """What a second one draws is not on the head, see docs/development.md."""
        for name in (*(f"duck_{name}" for name in NAMES), *(f"town_marker_{name}" for name in SIGNS)):
            self.assertEqual(1, len(description(name)["render_controllers"]), name)

    def test_no_bone_of_the_game(self) -> None:
        """The game would move bones that are called like those of an armor stand."""
        for name in NAMES:
            bones = [bone["name"] for bone in geometry(description(f"duck_{name}")["geometry"]["default"])["bones"]]
            self.assertTrue(all(bone == "duck" or bone.startswith("duck_") for bone in bones), bones)
            self.assertEqual(len(bones), len(set(bones)))

    def test_hidden_everywhere_else(self) -> None:
        for name in ("duck_fridolin", "town_marker_shop"):
            self.assertEqual(set(), look(name, 0, slot="main_hand").visible())
            self.assertEqual(set(), look(name, 0, is_first=True).visible())


class Signs(unittest.TestCase):
    def test_same_as_on_java(self) -> None:
        for name in SIGNS:
            model = json.loads((ITEMS / f"town/marker/{name}.json").read_text(encoding="utf-8"))["model"]
            java = {
                tuple(round(value, 3) for value in (x * MARKER_SIZE, (y - 0.5) * MARKER_SIZE + MARKER_HEIGHT, z * MARKER_SIZE))
                for points, _, _ in java_item_quads(model, 0)
                for x, y, z in points
            }
            bedrock = {point for corners in on_bedrock(look(f"town_marker_{name}", 0)) for point in corners}
            for some, others in ((java, bedrock), (bedrock, java)):
                self.assertLess(max(min(math.dist(a, b) for b in others) for a in some), 0.003, name)

    def test_turns(self) -> None:
        for time, wanted in ((0, 0), (1.5, 90), (6, 0), (7.5, 90)):
            self.assertAlmostEqual(wanted, look("town_marker_guide", 0, time=time).motion("town_marker")["rotation"][1])


if __name__ == "__main__":
    unittest.main()
