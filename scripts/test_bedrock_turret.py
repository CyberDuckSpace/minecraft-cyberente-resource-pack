#!/usr/bin/env python3
"""
Checks the turret of the armoured car for Bedrock: for every direction that the plugin tells it is where it is on Java, it turns
evenly and on the short way, and without the plugin the car looks as before.

Run from the repo root: ``python3 -I scripts/test_bedrock_turret.py``.
"""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from bedrock_hand import Held, Moment, move  # noqa: E402
from car_render import turret_quads  # noqa: E402
from generate_car import BEDROCK_Y_OFFSET, COLORS, DRIVERS, MODELS, item_name  # noqa: E402

CAR = "car_armored_red"
TURRET, GUN = "car_turret", "car_gun"
TICK = 0.05
# Two ticks between two signals, in which the turret turns by this much at most
INTERVAL, FASTEST = 2, 18


def signal(yaw: float, pitch: float, state: int = 0) -> int:
    """
    The skin ID. The contract with the plugin (BedrockSignal) and Geyser (ArmorStandEntity), see docs/development.md. Only change
    it together with CyberEnte-Space.
    """
    leg = (round(yaw / 2) % 180, round(pitch) + 46, state * 10 + 5 if state else 0)
    return (4_000_000 if leg[0] >= 100 else 0) + leg[0] % 100 * 10000 + leg[1] * 100 + leg[2]


def seat() -> list:
    """The armor stand is at the place of the driver and a bit above the ground. In the middle of the car is (0, 0, 0)."""
    x, z = DRIVERS["armored"]
    return move(-x * 16, -BEDROCK_Y_OFFSET, -z * 16)


def look(skin_id: int, before: dict | None = None, delta: float = 0.0, name: str = CAR, **moment) -> Held:
    return Held(name, Moment(slot="head", **{"is_first": False, **moment}, skin_id=skin_id, before=before or {}, delta=delta))


def points(held: Held) -> set:
    return rounded(point for corners, _ in held.faces(seat()) for point in corners)


def on_java(yaw: float, pitch: float) -> set:
    return rounded(point for corners, _, _ in turret_quads("red", yaw, pitch) for point in corners)


def rounded(found) -> set:
    """The sides of a box share their corners."""
    return {tuple(round(value, 4) for value in point) for point in found}


def direction(held: Held) -> tuple:
    return held.names["v.turret_yaw"], held.names["v.turret_pitch"]


def between(one: float, other: float) -> float:
    return abs((one - other + 180) % 360 - 180)


class Turret(unittest.TestCase):
    def assert_same(self, java: set, bedrock: set, what: str) -> None:
        for some, others in ((java, bedrock), (bedrock, java)):
            far = max(min(math.dist(a, b) for b in others) for a in some)
            self.assertLess(far, 0.002, what)

    def test_same_as_on_java(self) -> None:
        for yaw, pitch in ((0, 0), (44, 0), (90, 20), (178, -45), (180, 7), (-90, -45), (-2, 13), (-136, -20)):
            self.assert_same(on_java(yaw, pitch), points(look(signal(yaw, pitch))), f"{yaw} {pitch}")

    def test_every_direction(self) -> None:
        all_around = [(yaw, pitch) for yaw in range(-180, 181) for pitch in (-45, 0, 20)]
        for yaw, pitch in all_around + [(-160, pitch) for pitch in range(-45, 21)]:
            turned, lifted = direction(look(signal(yaw, pitch, 7)))
            self.assertLessEqual(between(yaw, turned), 1, f"{yaw} {pitch}")
            self.assertEqual(pitch, lifted, f"{yaw} {pitch}")

    def test_the_state_of_the_lights_stays(self) -> None:
        for state in range(8):
            for yaw in (0, 100, 198, 200, -2):
                self.assertEqual(state, look(signal(yaw, 20, state)).names["v.state"])
                # This is how all packs read it, also those before the turret
                self.assertEqual(state, look(signal(yaw, 20, state), name="car_red").names["v.state"])

    def test_points_forward_without_the_plugin(self) -> None:
        # The last one is how an armor stand of Minecraft stands: -1 degree around X and Z
        for state in (0, 15, 35, 10001):
            self.assertEqual((0, 0), direction(look(state)))
            self.assert_same(on_java(0, 0), points(look(state)), "forward")

    def test_hidden_in_first_person(self) -> None:
        held = look(signal(90, 0), is_first=True)
        self.assertEqual((0, 0), direction(held))
        self.assertEqual([0, 0, 0], held.motion("car")["scale"])

    def test_seen_for_the_first_time_it_is_there(self) -> None:
        self.assertLessEqual(between(91, direction(look(signal(90, 0), delta=0.016))[0]), 1)

    def turn(self, yaws: list, frames: int) -> list:
        """What is seen while the plugin tells these one after the other, with this many pictures in each tick."""
        held, seen = look(signal(yaws[0], 0)), []
        for yaw in yaws:
            for _ in range(INTERVAL * frames):
                held = look(signal(yaw, 0), held.variables(), TICK / frames)
                seen.append(direction(held)[0])
        return seen

    def test_turns_evenly(self) -> None:
        for way in (1, -1):
            # Two and a half rounds, past the back in both directions
            yaws = [way * FASTEST * step for step in range(50)]
            for frames in (1, 2, 3, 6):
                seen = self.turn(yaws, frames)
                steps = [(b - a + 180) % 360 - 180 for a, b in zip(seen, seen[1:])][8 * frames : -2 * frames]
                fast = way * FASTEST / INTERVAL / frames
                for step in steps:
                    self.assertAlmostEqual(fast, step, delta=abs(fast) * 0.15, msg=f"{frames} pictures in a tick")

    def test_arrives(self) -> None:
        seen = self.turn([0, 18, 36, 36, 36], 3)
        self.assertAlmostEqual(36, seen[-1])
        self.assertLessEqual(max(seen), 36.001, "not too far")

    def test_the_short_way(self) -> None:
        for start, end in ((170, -170), (-170, 170), (10, -10), (-10, 10), (90, 260)):
            seen = self.turn([start, end, end], 3)
            self.assertLess(between(end, seen[-1]), 1e-6)
            far = between(start, end)
            self.assertTrue(all(between(start, yaw) <= far + 1e-6 for yaw in seen), f"{start} {end}")

    def test_only_the_armoured_car(self) -> None:
        for model in MODELS:
            bones = {bone["name"]: bone.get("parent") for bone in look(0, name=item_name(model, "red")).bones()}
            self.assertEqual(model == "armored", TURRET in bones, model)
            self.assertEqual(model == "armored", GUN in bones, model)
        self.assertEqual(TURRET, {bone["name"]: bone.get("parent") for bone in look(0).bones()}[GUN])

    def test_every_color(self) -> None:
        for color in COLORS:
            held = look(signal(90, 10), name=item_name("armored", color))
            self.assertEqual((90, 10), direction(held))
            self.assertEqual([0, 90, 0], held.motion(TURRET)["rotation"])


if __name__ == "__main__":
    unittest.main()
