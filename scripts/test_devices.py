#!/usr/bin/env python3
"""
Checks how the devices in the hand move: that every moment has its model, what others see and the plugin relies on, that the
target stays free, and that nothing flickers.

Run from the repo root: ``python3 -I scripts/test_devices.py``.
"""

import json
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from box_models import ANGLES, HIGHEST, LOWEST  # noqa: E402
from car_render import read_png, rotate  # noqa: E402
from item_models import ASSETS, Moment, model, path_of, read, shown  # noqa: E402
from two_hands import ARM, ASIDE, TO_ITEM, TURNED, at, times, turn  # noqa: E402

# The contract with the plugin, see docs/development.md. Only change it together with CyberEnte-Space:
# ticks between two shots, without upgrades and with all of them
PAUSES = {"laser_gun": (15, 10), "laser_smg": (4, 2), "laser_rifle": (50, 20)}
# This one shoots ten times a second at most, so its lights hardly change
FAST = "laser_smg"
BUTTONS = {"mining_drill": "key.attack", "mining_laser": "key.use"}
DEVICES = (*PAUSES, *BUTTONS, "gravity_laser")

HAND = "firstperson_righthand"
VIEWS = (HAND, "firstperson_lefthand", "thirdperson_righthand", "thirdperson_lefthand", "ground", "fixed", "head")

# From the hand to the eyes (blocks), and half of what is seen from top to bottom, as in the game
EYES = (0.56, -0.52, -0.72)
HALF_VIEW = math.tan(math.radians(35))

TICKS_PER_SECOND = 20


def look(name: str, view: str = HAND, **moment) -> list:
    return shown("iron_pickaxe" if name == "mining_drill" else "breeze_rod", f"cyberente:{name}", view, Moment(**moment))


def rest(name: str) -> list:
    return [f"cyberente:item/{name}_held"]


def shot(pause: int) -> list:
    """What is left of the cooldown in each tick, as the game calculates it."""
    return [(pause - tick) / pause for tick in range(pause)]


def points(identifier: str, view: str = HAND) -> list:
    """All corners in front of the eyes (blocks)."""
    data = model(identifier)
    hold = data["display"][view]
    found = []
    for box in data["elements"]:
        turn = box.get("rotation", {"origin": (8, 8, 8), "axis": "x", "angle": 0})
        for corner in ((x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)):
            point = tuple((box["from"], box["to"])[corner[i]][i] for i in range(3))
            point = rotate(point, turn["origin"], "xyz".index(turn["axis"]), turn["angle"])
            point = tuple((point[i] / 16 - 0.5) * hold["scale"][i] for i in range(3))
            for axis in (2, 1, 0):
                point = rotate(point, (0, 0, 0), axis, hold["rotation"][axis])
            found.append(tuple(point[i] + hold["translation"][i] / 16 + EYES[i] for i in range(3)))
    return found


def lit(identifier: str) -> float:
    """How bright the lights of a model are, all pixels together."""
    texture = model(identifier)["textures"]["glow"]
    return sum(sum(px[:3]) * (px[3] > 0) for row in read_png(path_of(texture, "textures", ".png")) for px in row)


class Guns(unittest.TestCase):
    def test_ready(self) -> None:
        for name in PAUSES:
            for view in VIEWS:
                self.assertEqual(rest(name), look(name, view))

    def test_a_shot_kicks_and_flashes_shortly(self) -> None:
        for name, pauses in PAUSES.items():
            for pause in range(pauses[1], pauses[0] + 1):
                looks = [look(name, cooldown=left) for left in shot(pause)]
                self.assertIn(f"cyberente:item/device/{name}_flash_0", looks[0])
                flashes = [index for index, models in enumerate(looks) if len(models) > 1]
                self.assertEqual(list(range(len(flashes))), flashes, f"{name} {pause}")
                self.assertLessEqual(len(flashes), 2)
                hold = model(rest(name)[0])["display"][HAND]
                kicks = [model(models[0])["display"][HAND]["translation"][2] - hold["translation"][2] for models in looks]
                self.assertGreater(kicks[0], 1)
                self.assertEqual(sorted(kicks, reverse=True), kicks)
                # Still again long before the next shot
                self.assertEqual({0}, set(kicks[len(kicks) // 2 :]), f"{name} {pause}")

    def test_the_lights_fill_up(self) -> None:
        for name, (pause, _) in PAUSES.items():
            levels = [lit(look(name, cooldown=left)[0]) for left in shot(pause)]
            self.assertEqual(sorted(levels), levels, name)
            self.assertGreater(lit(rest(name)[0]) / 2, 0)
            if name == FAST:
                self.assertGreater(levels[0], levels[-1] * 0.7)
            else:
                self.assertLess(levels[0], levels[-1] / 2)

    def test_others_see_the_same(self) -> None:
        """Their client does not know the cooldown, so the plugin sends it as a number."""
        for name, (pause, _) in PAUSES.items():
            for left in shot(pause):
                self.assertEqual(look(name, cooldown=left), look(name, "thirdperson_righthand", is_own=False, number=left))

    def test_the_target_stays_free(self) -> None:
        for name, (pause, _) in PAUSES.items():
            for left in shot(pause):
                for identifier in look(name, cooldown=left):
                    for x, y, z in points(identifier):
                        # What is behind the eyes nobody sees
                        if z > -0.05:
                            continue
                        across, up = x / -z / HALF_VIEW, y / -z / HALF_VIEW
                        self.assertFalse(across < 0.25 and up > -0.2, f"{identifier}: {across:.2f} {up:.2f}")

    def test_the_flash_is_at_the_muzzle(self) -> None:
        for name in PAUSES:
            gun, flash = look(name, cooldown=1)
            muzzle, light = min(points(gun), key=lambda p: p[2]), points(flash)
            self.assertAlmostEqual(muzzle[2], max(p[2] for p in light), delta=0.04)
            self.assertLess(abs(sum(p[1] for p in light) / len(light) - muzzle[1]), 0.08)


class TwoHands(unittest.TestCase):
    """CyberEnte-Space makes the guns in a hand loaded crossbows, so both arms are lifted."""

    def test_the_own_view_stays(self) -> None:
        for name, (pause, _) in PAUSES.items():
            for left in (0, *shot(pause)):
                usual, aimed = look(name, cooldown=left), look(name, cooldown=left, is_aimed=True)
                self.assertEqual([f"cyberente:item/device/{one.split('/')[-1]}_aimed" for one in usual], aimed)
                for one, other in zip(usual, aimed):
                    for point, held in zip(points(one), points(other)):
                        # What the game does to a loaded crossbow
                        moved = at(turn(1, TURNED), [held[i] - EYES[i] for i in range(3)])
                        seen = (moved[0] + EYES[0] + ASIDE / 16, moved[1] + EYES[1], moved[2] + EYES[2])
                        self.assertLess(math.dist(point, seen), 0.001, one)

    def test_the_gun_points_to_the_front(self) -> None:
        view = "thirdperson_righthand"
        for name, (pause, _) in PAUSES.items():
            for left in (0, *shot(pause)):
                body = look(name, view, is_own=False, number=left, is_aimed=True)[0]
                rotation = model(body)["display"][view]["rotation"]
                item = times(turn(1, ARM[1]), turn(0, ARM[0]), *(turn(axis, degrees) for axis, degrees in TO_ITEM))
                # The muzzle is at -Z
                front = at(times(item, *(turn(axis, rotation[axis]) for axis in range(3))), (0, 0, -1))
                self.assertGreater(-front[2], 0.99, body)
                self.assertLess(abs(front[0]), 0.01, body)

    def test_only_in_the_hand(self) -> None:
        for name in PAUSES:
            self.assertEqual([f"cyberente:item/{name}"], look(name, "gui", is_aimed=True))

    def test_the_hand_stays_up_while_shooting(self) -> None:
        """The game lowers the hand whenever somebody uses a crossbow."""
        item = read(ASSETS / "minecraft/items/breeze_rod.json")
        self.assertEqual(0, item["swap_animation_scale"])


class Tools(unittest.TestCase):
    def test_they_work_while_the_button_is_down(self) -> None:
        for name, button in BUTTONS.items():
            self.assertEqual(rest(name), look(name))
            self.assertIn(f"cyberente:item/device/{name}_on", look(name, keys=frozenset([button])))
            other = set(BUTTONS.values()) - {button}
            self.assertEqual(rest(name), look(name, keys=frozenset(other)))

    def test_not_with_an_empty_battery(self) -> None:
        """The plugin leaves the last bit of the bar, or the game would call it broken."""
        for name, button in BUTTONS.items():
            self.assertEqual(rest(name), look(name, keys=frozenset([button]), damage=0.99))
            self.assertNotEqual(rest(name), look(name, keys=frozenset([button]), damage=0.98))

    def test_others_do_not_follow_the_own_button(self) -> None:
        for name, button in BUTTONS.items():
            keys = frozenset([button])
            self.assertEqual(rest(name), look(name, "thirdperson_righthand", keys=keys, is_own=False))
            self.assertEqual(look(name, keys=keys), look(name, "thirdperson_righthand", is_own=False, number=1))

    def test_one_place_of_the_bit_at_a_time(self) -> None:
        data = model("cyberente:item/device/mining_drill_on")
        pixels = read_png(path_of(data["textures"]["turn"], "textures", ".png"))
        size = len(pixels[0])
        bit = [box for box in data["elements"] if box["faces"]["north"]["texture"] == "#turn"]
        rings = len({box["from"][2] for box in bit})
        self.assertEqual(4 * rings, len(bit))
        seen = []
        for frame in range(len(pixels) // size):

            def is_solid(face: dict) -> bool:
                left, top = (min(face["uv"][i], face["uv"][i + 2]) * size / 16 for i in (0, 1))
                return pixels[frame * size + int(top)][int(left)][3] == 255

            shown_now = [box for box in bit if is_solid(box["faces"]["north"])]
            self.assertEqual(rings, len({box["from"][2] for box in shown_now}))
            self.assertEqual(rings, len(shown_now))
            self.assertTrue(all(len({is_solid(face) for face in box["faces"].values()}) == 1 for box in bit))
            seen.append([box["rotation"]["angle"] if "rotation" in box else 0 for box in shown_now])
        self.assertEqual(4, len({tuple(angles) for angles in seen}))


class Files(unittest.TestCase):
    def test_pictures_in_the_inventory(self) -> None:
        for name in DEVICES:
            moment = {"cooldown": 1, "keys": frozenset(BUTTONS.values()), "number": 1}
            self.assertEqual([f"cyberente:item/{name}"], look(name, "gui", **moment))

    def test_other_items_stay(self) -> None:
        for item in ("breeze_rod", "iron_pickaxe"):
            self.assertEqual([f"minecraft:item/{item}"], shown(item, "", HAND, Moment(number=1, cooldown=1)))

    def test_every_version_can_read_them(self) -> None:
        for path in (*(ASSETS / "cyberente/models/item/device").glob("*.json"), *ASSETS.glob("cyberente/models/item/*_held.json")):
            for box in read(path).get("elements", []):
                self.assertIn(box.get("rotation", {}).get("angle", 0), ANGLES, path)
                self.assertTrue(all(LOWEST <= value <= HIGHEST for value in (*box["from"], *box["to"])), path)

    def test_everything_is_used(self) -> None:
        models = {path.stem for path in (ASSETS / "cyberente/models/item/device").glob("*.json")}
        text = "".join((ASSETS / f"minecraft/items/{item}.json").read_text() for item in ("breeze_rod", "iron_pickaxe"))
        self.assertEqual(set(), {name for name in models if f'device/{name}"' not in text})

    def test_lights_change_slowly(self) -> None:
        """Bright and dark at most three times in two seconds, and blended. Only the bit is faster, and as bright in every frame."""
        found = 0
        for path in (ASSETS / "cyberente/textures/item/device").glob("*.mcmeta"):
            animation = json.loads(path.read_text(encoding="utf-8"))["animation"]
            pixels = read_png(path.with_suffix(""))
            count, rest_of = divmod(len(pixels), len(pixels[0]))
            self.assertEqual(0, rest_of, path)
            self.assertGreater(count, 1)
            found += 1
            if path.name.startswith("mining_drill_turn"):
                continue
            self.assertTrue(animation["interpolate"], path)
            self.assertGreaterEqual(count * animation["frametime"], TICKS_PER_SECOND, path)
        self.assertGreaterEqual(found, len(DEVICES) + 1)


if __name__ == "__main__":
    unittest.main()
