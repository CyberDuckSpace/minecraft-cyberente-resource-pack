#!/usr/bin/env python3
"""
Checks which lights Bedrock players see in each state that the plugin tells (``bedrock_lights.state_variables``).

Run from the repo root: ``python3 -I scripts/test_lights.py``.
"""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from bedrock_car_lights import BRAKE_BONE, CLOUD_BONES, FRONT_BONES, REAR_BONE  # noqa: E402
from bedrock_lights import BRAKES, DARK, DRIVEN, HOVER_THRUST  # noqa: E402
from bedrock_preview import Look  # noqa: E402
from generate_car import MODELS, item_name  # noqa: E402
from ship_design import ENGINES  # noqa: E402

FRONT = set(FRONT_BONES)
CLOUDS = set(CLOUD_BONES)
CARS = [item_name(model, "red") for model in MODELS]
BEDROCK = Path(__file__).resolve().parent.parent / "bedrock"
OFF = "the lights are off, see bedrock_lights.render_controllers"


class OneDrawing(unittest.TestCase):
    """Bedrock puts only what the first render controller draws on the head of the armor stand."""

    def test_one_render_controller(self) -> None:
        for path in (BEDROCK / "attachables").glob("*.json"):
            description = json.loads(path.read_text(encoding="utf-8"))["minecraft:attachable"]["description"]
            self.assertEqual(1, len(description["render_controllers"]), path.name)

    def test_lights_are_hidden(self) -> None:
        for name, lights in {"car": FRONT | CLOUDS | {REAR_BONE, BRAKE_BONE}, "ship": {"ship_fire"}, "ufo": {"ufo_shine", "ufo_ring_shine"}}.items():
            path = BEDROCK / f"render_controllers/cyberente.{name}.render_controllers.json"
            (controller,) = json.loads(path.read_text(encoding="utf-8"))["render_controllers"].values()
            hidden = {bone for rule in controller["part_visibility"] for bone, shown in rule.items() if shown is False}
            self.assertEqual(lights, hidden, name)


@unittest.skip(OFF)
class CarLights(unittest.TestCase):
    def check(self, expected: set, **state) -> None:
        for name in CARS:
            with self.subTest(name, **state):
                self.assertEqual(expected, Look(name, **state).visible())

    def test_nobody_drives(self) -> None:
        self.check(set())
        self.check(set(), state=DARK | BRAKES)

    def test_plugin_that_tells_nothing(self) -> None:
        # -1 degrees around X and Z: how an armor stand of Minecraft stands
        self.check(set(), skin_id=10001)

    def test_bright(self) -> None:
        self.check(CLOUDS, state=DRIVEN)

    def test_dark(self) -> None:
        self.check(CLOUDS | FRONT | {REAR_BONE}, state=DRIVEN | DARK)

    def test_braking(self) -> None:
        self.check(CLOUDS | {BRAKE_BONE}, state=DRIVEN | BRAKES)
        self.check(CLOUDS | FRONT | {BRAKE_BONE}, state=DRIVEN | DARK | BRAKES)

    def test_rounding_does_not_change_the_state(self) -> None:
        for degrees in (34, 36):
            self.check(CLOUDS | FRONT | {REAR_BONE}, skin_id=degrees)

    def test_only_engines_smoke(self) -> None:
        for name in CARS:
            smokes = any(bone["cubes"] for bone in Look(name).bones() if bone["name"] in CLOUDS)
            self.assertEqual("rover" not in name and "boat" not in name, smokes, name)

    def test_beams_point_forward(self) -> None:
        for name in CARS:
            beams = next(bone for bone in Look(name).bones() if bone["name"] == FRONT_BONES[1])
            for cube in beams["cubes"]:
                # North is the front
                self.assertAlmostEqual(beams["pivot"][2], cube["origin"][2] + cube["size"][2], delta=1, msg=name)


@unittest.skip(OFF)
class ShipFire(unittest.TestCase):
    def test_fire(self) -> None:
        for ship, engine in ENGINES.items():
            fast = engine.top_speed * 20
            for state, speed, fire in ((0, 0, 0), (0, fast * 0.3, 0), (DRIVEN, 0, HOVER_THRUST), (DRIVEN, fast, 1), (0, fast, 1)):
                with self.subTest(ship, state=state, speed=speed):
                    look = Look(f"{ship}_red", state, speed)
                    self.assertAlmostEqual(fire, look.names["v.fire"], places=2)
                    self.assertEqual({"ship_fire"} if fire else set(), look.visible())


if __name__ == "__main__":
    unittest.main()
