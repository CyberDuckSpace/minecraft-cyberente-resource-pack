#!/usr/bin/env python3
"""
Checks the devices and bolts for Bedrock: in the hand they are where they are on Java and move in the same way, without the plugin they
rest, and a bolt flies along its whole way. Java is the measure, see test_devices.py.

Run from the repo root: ``python3 -I scripts/test_bedrock_devices.py``.
"""

import json
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from bedrock_preview import Molang  # noqa: E402
from bedrock_hand import AIMING, HOLDING, ROOT, SHOULDERS, Held, Moment, aimed, at, corners, description, joint, move, read, times, turn  # noqa: E402
from car_render import read_png  # noqa: E402
from item_models import model  # noqa: E402
from test_devices import DEVICES, EYES, HALF_VIEW, PAUSES, look, points  # noqa: E402

# The contract with the plugin, see docs/development.md. Only change it together with CyberEnte-Space
SHOTS = {name: f"cyberente:{name}" for name in PAUSES}
WORKS = "cyberente:works"
SHOWN = {
    "laser_gun_shot": ("laser_gun", 1),
    "laser_smg_shot": ("laser_smg", 1),
    "laser_rifle_shot": ("laser_rifle", 1),
    "mining_drill_on": ("mining_drill", 1),
    "mining_laser_on": ("mining_laser", 1),
}
# Length of the bolts in the plugin (blocks)
BOLTS = {"laser_bolt": 1.3, "laser_bolt_rifle": 2.4, "laser_bolt_enemy": 1.3, "laser_bolt_vehicle": 2.2}
TURN = 360 / 256

TICKS_PER_SECOND = 20
# In front of the eyes everything is larger and further away by this, which looks the same
AWAY = 1.5


def shot(name: str, pause: int, tick: float, is_told: bool = True) -> dict:
    """The cooldowns this long after a shot (ticks)."""
    left = (pause - tick) / TICKS_PER_SECOND
    return {SHOTS[name]: left, **({f"{SHOTS[name]}_charge": left + pause / TICKS_PER_SECOND} if is_told else {})}


def on_java(name: str, **moment) -> list:
    """Corners in front of the eyes, as large as on Bedrock."""
    return [tuple(value * AWAY for value in point) for found in look(name, **moment) for point in points(found)]


def lights(held: Held) -> int:
    """How bright everything is that glows."""
    return sum(sum(px[:3]) for row in read_png(held.texture()) for px in row if 0 < px[3] < 255)


def mappings() -> dict:
    data = json.loads((ROOT.parent / "geysermc/geyser_mappings.json").read_text(encoding="utf-8"))
    return {each["bedrock_identifier"]: each for definitions in data["items"].values() for each in definitions}


class SameAsJava(unittest.TestCase):
    def assert_same(self, java: list, bedrock: list, what: str) -> None:
        for some, others in ((java, bedrock), (bedrock, java)):
            far = max(min(math.dist(a, b) for b in others) for a in some)
            self.assertLess(far, 0.002, what)

    def test_at_rest(self) -> None:
        for name in DEVICES:
            self.assert_same(on_java(name), Held(name, Moment()).points(), name)

    def test_a_moving_arm_does_not_move_them(self) -> None:
        for name in DEVICES:
            for part in (0.01, 0.2, 0.5, 0.8, 0.99):
                held = Held(name, Moment(attack=part, before={"v.angle": 0.0}, delta=0.0))
                self.assert_same(on_java(name), held.points(), f"{name} {part}")

    def test_in_the_left_hand(self) -> None:
        for name in DEVICES:
            java = self.around_the_hand(name, "firstperson_righthand", -1)
            java = [tuple((value / 16 + place) * AWAY for value, place in zip(point, (-EYES[0], *EYES[1:]))) for point in java]
            self.assert_same(java, Held(name, Moment(slot="off_hand")).points(), name)

    def test_recoil_and_flash(self) -> None:
        for name, (pause, fastest) in PAUSES.items():
            for tick in range(pause):
                held = Held(name, Moment(cooldowns=shot(name, pause, tick + 1e-6)))
                self.assert_same(on_java(name, cooldown=(pause - tick) / pause), held.points(), f"{name} {tick}")
                # A faster one does all of it in less time
                upgraded = Held(name, Moment(cooldowns=shot(name, fastest, (tick + 1e-6) * fastest / pause)))
                self.assertAlmostEqual(held.names["v.kick"], upgraded.names["v.kick"], delta=0.001)
                self.assertEqual(held.texture(), upgraded.texture())

    def test_seen_by_others(self) -> None:
        """In the hand of somebody who stands still, as the game puts it there on Java."""
        for name in DEVICES:
            for slot, side in (("main_hand", 1), ("off_hand", -1)):
                arm = joint(SHOULDERS[slot], rotation=HOLDING)
                java = []
                for x, y, z in self.around_the_hand(name, "thirdperson_righthand", side):
                    java.append(tuple(value / 16 for value in at(arm, (side * 6 + x, 12 + z, -y - 2))))
                bedrock = Held(name, Moment(slot=slot, is_first=False)).points()
                if name in PAUSES and slot == "main_hand":
                    # Both arms are lifted: it points to the same side, but it is higher and further in front
                    way = [max(p[i] for p in bedrock) - max(p[i] for p in java) for i in range(3)]
                    self.assertTrue(abs(way[0]) < 0.01 and 0.3 < way[1] < 0.8 and -0.7 < way[2] < -0.2, f"{name} {way}")
                    java = [tuple(a + b for a, b in zip(point, way)) for point in java]
                self.assert_same(java, bedrock, f"{name} {slot}")

    @staticmethod
    def around_the_hand(name: str, view: str, side: int) -> list:
        """
        In pixels. For the left hand the game mirrors how it is held, but not its shape.

        :param side: 1 = right, -1 = left
        """
        data = model(f"cyberente:item/{name}_held")
        hold = data["display"][view]
        (across, up, near), (x, y, z) = hold["translation"], hold["rotation"]
        place = times(move(side * across, up, near), times(turn(0, x), times(turn(1, side * y), turn(2, side * z))))
        found = []
        for box in data["elements"]:
            turned = box.get("rotation", {"origin": (8, 8, 8), "axis": "x", "angle": 0})
            origin = turned["origin"]
            own = times(move(*origin), times(turn("xyz".index(turned["axis"]), turned["angle"]), move(*(-v for v in origin))))
            for corner in ((a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1)):
                point = at(own, [(box["from"], box["to"])[corner[i]][i] for i in range(3)])
                found.append(at(place, [(point[i] - 8) * hold["scale"][i] for i in range(3)]))
        return found


class TwoHands(unittest.TestCase):
    """Guns lift both arms, like a loaded crossbow. Java players have them as one, which Geyser sees as another item."""

    def test_all_guns_lift_the_arms(self) -> None:
        usual = [f"cyberente:{gun}{shot}" for gun in PAUSES for shot in ("", "_shot")]
        self.assertEqual({*usual, *(f"{name}_aimed" for name in usual)}, aimed())
        self.assertEqual(set(), aimed() - set(mappings()))

    def test_every_other_item_is_held_as_ever(self) -> None:
        for bone, side in (("rightarm", "right"), ("leftarm", "left")):
            rotation = read("animations/*.json", "animations")["animation.player.holding"]["bones"][bone]["rotation"]
            for item, holds, expected in (("stick", 1.0, -24.0), ("stick", 0.0, 0.0), ("cyberente:laser_gun", 1.0, AIMING[0] - 12 + 20)):
                names = {
                    "q.is_item_name_any": lambda slot, *items, held=item: float(f"'{held}'" in items),
                    f"v.is_holding_{side}": holds,
                    "q.is_swimming": 0.0,
                    "q.is_sneaking": 0.0,
                    "q.target_x_rotation": 20.0,
                    "q.target_y_rotation": 0.0,
                    "this": 12.0,
                }
                self.assertAlmostEqual(expected, Molang.value(rotation[0], names), msg=f"{bone} {item}")

    def test_they_look_like_the_gun(self) -> None:
        known = mappings()
        for name in aimed():
            name = name.removeprefix("cyberente:")
            if not name.endswith("_aimed"):
                continue
            item, usual = (known[f"cyberente:{each}"] for each in (name, name.removesuffix("_aimed")))
            self.assertEqual((usual["model"], usual["predicate"]), (item["model"], item["predicate"]))
            self.assertIn("icon", item["bedrock_options"])
            ours, theirs = ({key: value for key, value in description(each).items() if key != "identifier"} for each in (name, name.removesuffix("_aimed")))
            self.assertEqual(theirs, ours)


class States(unittest.TestCase):
    def test_without_the_plugin_they_rest(self) -> None:
        for name in DEVICES:
            held = Held(name, Moment())
            self.assertFalse(held.visible() & {"device_flash_0", "device_flash_1", "device_beam"}, name)
            for variable in ("v.kick", "v.swing"):
                self.assertEqual(0, held.names[variable], name)

    def test_only_the_hand_that_shoots(self) -> None:
        for name, (pause, _) in PAUSES.items():
            held = Held(name, Moment(cooldowns=shot(name, pause, 0), slot="off_hand"))
            self.assertEqual(Held(name, Moment(slot="off_hand")).points(), held.points())

    def test_guns_do_not_mix(self) -> None:
        other = shot("laser_rifle", 50, 10)
        self.assertEqual(Held("laser_gun", Moment()).names["v.kick"], Held("laser_gun", Moment(cooldowns=other)).names["v.kick"])
        both = Held("laser_gun", Moment(cooldowns={**other, **shot("laser_gun", 10, 5)}))
        self.assertAlmostEqual(7.5, both.names["v.tick"])

    def test_an_older_plugin_tells_no_pause(self) -> None:
        for name, (pause, _) in PAUSES.items():
            for tick in range(pause):
                told, old = (Held(name, Moment(cooldowns=shot(name, pause, tick + 0.01, is_told))) for is_told in (True, False))
                self.assertAlmostEqual(told.names["v.kick"], old.names["v.kick"])
                self.assertEqual(told.visible(), old.visible())
                self.assertEqual(told.texture(), old.texture())

    def test_the_lights_fill_up(self) -> None:
        for name, (pause, _) in PAUSES.items():
            bright = [lights(Held(name, Moment(cooldowns=shot(name, pause, tick + 0.01)))) for tick in range(pause)]
            self.assertEqual(sorted(bright), bright, name)
            self.assertGreater(lights(Held(name, Moment())), bright[0])

    def test_tools_work(self) -> None:
        on = Moment(cooldowns={WORKS: 0.5}, before={"v.angle": 10.0})
        laser = Held("mining_laser", on)
        self.assertIn("device_beam", laser.visible())
        self.assertGreater(lights(laser), lights(Held("mining_laser", Moment())))
        for working in (on, Moment(attack=0.5, before={"v.angle": 10.0})):
            drill = Held("mining_drill", working)
            self.assertAlmostEqual(10 + 450 * working.delta, drill.names["v.angle"])
            self.assertGreater(lights(drill), lights(Held("mining_drill", Moment(1.5))))
        # It stays where it stops
        self.assertEqual(10, Held("mining_drill", Moment(before={"v.angle": 10.0})).names["v.angle"])

    def test_what_only_others_see(self) -> None:
        for name, (device, _) in SHOWN.items():
            self.assertEqual(description(device)["geometry"], description(name)["geometry"])
            held, rest = (Held(each, Moment(is_first=False)) for each in (name, device))
            self.assertNotEqual(rest.texture(), held.texture())
            if device in PAUSES:
                self.assertEqual(1, held.names["v.kick"])
                self.assertEqual({"device_flash_0"}, held.visible() - rest.visible())

    def test_the_target_stays_free(self) -> None:
        for name in DEVICES:
            moments = [Moment(attack=part / 10, cooldowns={WORKS: 1}) for part in range(10)]
            moments += [Moment(attack=min(tick / 6, 0.99), cooldowns=shot(name, pause, tick)) for pause in PAUSES.get(name, ()) for tick in range(6)]
            for moment in moments:
                for x, y, z in Held(name, moment).points():
                    if z < -0.05:
                        self.assertFalse(x / -z / HALF_VIEW < 0.25 and y / -z / HALF_VIEW > -0.2, f"{name} {moment}")

    def test_lights_change_slowly(self) -> None:
        """Bright and dark at most three times in two seconds; no picture is missing at any time."""
        for name in DEVICES:
            for cooldowns in ({}, {WORKS: 1}):
                bright = [lights(Held(name, Moment(tick / 20, cooldowns))) for tick in range(61)]
                turns = [b - a for a, b in zip(bright, bright[1:]) if a != b]
                changes = sum(a * b < 0 for a, b in zip(turns, turns[1:]))
                self.assertLessEqual(changes, 9, f"{name} {cooldowns}")


class Bolts(unittest.TestCase):
    @staticmethod
    def told(way: tuple) -> tuple:
        """What the plugin does: (turn of the armor stand, skin ID that Geyser makes of its leg)."""
        x, y, z = way
        yaw = math.degrees(math.atan2(-x, z)) % 360
        pitch = math.degrees(math.atan2(-y, math.hypot(x, z)))
        step, part = divmod(yaw / TURN, 1)
        code = round((pitch + 90) * 2) * 16 + int(part * 16)
        return step * TURN, max(1, round(math.hypot(*way))) * 10000 + code

    def places(self, name: str, way: tuple, time: float) -> list:
        """Corners of the bolt in the world, from the start of its way."""
        yaw, skin_id = self.told(way)
        held = Held(name, Moment(slot="head", is_first=False, skin_id=skin_id, before={"v.time": time}, delta=0.0))
        # Yaw 0 looks along +Z and grows to the right; the model looks along -Z
        stand = times(move(*(value * 8 for value in way)), turn(1, 180 - yaw))
        return [at(place, corner) for _, box, place in held.boxes(stand) for corner in corners(box)]

    def test_it_flies_from_the_muzzle_to_the_end(self) -> None:
        ways = [(0, 0, 32), (20, 3, -11), (-17.3, -25, 0.4), (3, 40, 2), (-50, 8, 61), (0.5, 0.1, 0.4), (1, -79, 1)]
        for name, size in BOLTS.items():
            for way in ways:
                length = math.hypot(*way)
                ahead = [value / length for value in way]
                flight = max(1, math.ceil(round(length) / 8)) / TICKS_PER_SECOND
                for time, start in ((0, 0), (flight, length - min(size, length))):
                    points = self.places(name, way, time)
                    along = [sum(a * b for a, b in zip(point, ahead)) for point in points]
                    self.assertAlmostEqual(start, min(along), delta=0.6, msg=f"{name} {way}")
                    self.assertAlmostEqual(start + min(size, length), max(along), delta=0.6, msg=f"{name} {way}")
                    beside = max(math.dist(p, [a * value for value in ahead]) for p, a in zip(points, along))
                    self.assertLess(beside, 0.3 + 0.006 * length, f"{name} {way}")

    def test_it_is_gone_at_the_end(self) -> None:
        for name in BOLTS:
            for skin_id, time in ((0, 0), (320000 + 2880, 1)):
                held = Held(name, Moment(slot="head", is_first=False, skin_id=skin_id, before={"v.time": time}))
                self.assertEqual(set(), held.visible())
            self.assertEqual(set(), Held(name, Moment(skin_id=322880)).visible(), "in a hand")

    def test_it_starts_when_it_appears(self) -> None:
        held = Held("laser_bolt", Moment(slot="head", is_first=False, skin_id=322880, delta=0.01))
        self.assertEqual(0.01, held.names["v.time"])
        self.assertIn("bolt", held.visible())


class Files(unittest.TestCase):
    def test_items_that_players_have_stay(self) -> None:
        known = mappings()
        for name in DEVICES:
            item = known[f"cyberente:{name}"]
            self.assertEqual({"type": "match", "property": "custom_model_data", "value": f"cyberente:{name}"}, item["predicate"])
            self.assertEqual({"allow_offhand": True, "display_handheld": True}, item["bedrock_options"])

    def test_geyser_takes_the_special_one(self) -> None:
        """It asks the definitions with more conditions first."""
        known = mappings()
        for name, (device, number) in SHOWN.items():
            item, usual = known[f"cyberente:{name}"], known[f"cyberente:{device}"]
            self.assertEqual(usual["model"], item["model"])
            self.assertEqual(usual["predicate"], item["predicate"][0])
            self.assertTrue(0 < item["predicate"][1]["threshold"] <= number)
            # The picture of the device, if it is ever seen in an inventory
            self.assertEqual(f"cyberente.{device}", item["bedrock_options"]["icon"])

    def test_every_item_has_its_model(self) -> None:
        for name in (*DEVICES, *SHOWN, *BOLTS):
            found = description(name)
            self.assertEqual(f"cyberente:{name}", found["identifier"])
            self.assertIn(f"cyberente:{name}", mappings())
            # A second one would be at another height
            self.assertEqual(1, len(found["render_controllers"]))

    def test_boxes_are_in_the_texture(self) -> None:
        for name in (*DEVICES, *BOLTS):
            held = Held(name, Moment())
            size = held.texture_size()
            for bone in held.bones():
                for box in bone.get("cubes", []):
                    for uv in box["uv"].values():
                        ends = [uv["uv"][i] + part * uv["uv_size"][i] for i in (0, 1) for part in (0, 1)]
                        self.assertTrue(all(0 <= end <= size for end in ends), f"{name} {box}")

    def test_no_texture_is_left_over(self) -> None:
        used = {Path(path).name for name in DEVICES for path in description(name)["textures"].values()}
        self.assertEqual(set(), {path.stem for path in (ROOT / "textures/entity/device").glob("*.png")} - used)


if __name__ == "__main__":
    unittest.main()
