#!/usr/bin/env python3
"""
Checks the Lucky Block and Felix: the names and the state of the block that CyberEnte-Space relies on, on Java and Bedrock, and that every
other state of the red mushroom block looks like before.

Run from the repo root: ``python3 -I scripts/test_lucky.py``.
"""

import itertools
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from generate_lucky import LUCKY, PICTURES, ROOT, SIDES  # noqa: E402
from generate_npcs import CLEAR, FELIX, FOLDER, HEAD, PARTS, TURBO, TILDA, corners, skin  # noqa: E402

# The contract with the plugin. Only change it together with CyberEnte-Space (LuckyLook, NpcSkin).
NAME = "cyberente:lucky_block"
BLOCK = "red_mushroom_block"
LUCKY_SKIN = frozenset({"up", "north", "south", "west"})
OWN = {frozenset(): "mars_ore_block", frozenset({"up", "down"}): "charging_pad", LUCKY_SKIN: LUCKY}

BRIGHTEST = 15


def read(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def applies(when: dict, state: dict) -> bool:
    if "OR" in when:
        return any(applies(case, state) for case in when["OR"])
    if "AND" in when:
        return all(applies(case, state) for case in when["AND"])
    return all(state[side] == value for side, value in when.items())


def shown(skin_sides: frozenset) -> list:
    """The models of the block with skin on these sides."""
    state = {side: str(side in skin_sides).lower() for side in SIDES}
    parts = read(f"java/assets/minecraft/blockstates/{BLOCK}.json")["multipart"]
    return [part["apply"]["model"] for part in parts if applies(part["when"], state)]


class Block(unittest.TestCase):
    def test_every_state(self) -> None:
        """Either exactly one block of our own or a mushroom with all of its six sides."""
        for count in range(len(SIDES) + 1):
            for sides in map(frozenset, itertools.combinations(SIDES, count)):
                models = shown(sides)
                if sides in OWN:
                    self.assertEqual([f"cyberente:block/{OWN[sides]}"], models)
                else:
                    self.assertEqual(count, models.count(f"minecraft:block/{BLOCK}"), sides)
                    self.assertEqual(6 - count, models.count("minecraft:block/mushroom_block_inside"), sides)

    def test_it_glows_on_java_and_bedrock(self) -> None:
        elements = read(f"java/assets/cyberente/models/block/{LUCKY}.json")["elements"]
        self.assertEqual([BRIGHTEST], [element["light_emission"] for element in elements])
        states = read("geysermc/geyser_block_mappings.json")["blocks"][f"minecraft:{BLOCK}"]["state_overrides"]
        self.assertEqual(len(OWN), len(states))
        state = ",".join(f"{side}={str(side in LUCKY_SKIN).lower()}" for side in sorted(SIDES))
        self.assertEqual(BRIGHTEST, states[state]["light_emission"])
        tiles = read("bedrock/textures/terrain_texture.json")["texture_data"]
        for look in states[state]["material_instances"].values():
            self.assertIn(look["texture"], tiles)

    def test_the_item_on_java_and_bedrock(self) -> None:
        model = read(f"java/assets/minecraft/items/{BLOCK}.json")["model"]
        self.assertEqual(["cyberente:charging_pad", NAME], [case["when"] for case in model["cases"]])
        self.assertEqual(f"minecraft:block/{BLOCK}_inventory", model["fallback"]["model"])
        mapped = read("geysermc/geyser_mappings.json")["items"][f"minecraft:{BLOCK}"]
        self.assertEqual([NAME], [entry["predicate"]["value"] for entry in mapped])
        self.assertIn(NAME.replace(":", "."), read("bedrock/textures/item_texture.json")["texture_data"])

    def test_both_editions_have_the_same_pictures(self) -> None:
        for side in PICTURES:
            java = ROOT / f"java/assets/cyberente/textures/block/{LUCKY}_{side}.png"
            bedrock = ROOT / f"bedrock/textures/blocks/{LUCKY}_{side}.png"
            self.assertEqual(java.read_bytes(), bedrock.read_bytes(), side)


class Hosts(unittest.TestCase):
    """Those who lead to the games of CyberEnte-Space."""

    def test_their_skins_are_there(self) -> None:
        for name in ("felix", "tilda", "turbo"):
            self.assertEqual([f"{name}.png"], [file.name for file in FOLDER.glob(f"{name}*")])

    def test_the_inner_layer_has_no_holes(self) -> None:
        for character in (FELIX, TILDA, TURBO):
            image = skin(character)
            for part, (size, inner, _) in PARTS.items():
                for u, v, width, height in corners(size, inner).values():
                    for y, x in itertools.product(range(v, v + height), range(u, u + width)):
                        self.assertNotEqual(CLEAR, image[y][x], f"{part} at {x}, {y}")

    def test_nobody_sees_through_the_hat_of_felix(self) -> None:
        image = skin(FELIX)
        u, v, width, depth = corners(HEAD, PARTS["head"][2])["up"]
        self.assertTrue(all(image[v + y][u + x][3] for y in range(depth) for x in range(width)))


if __name__ == "__main__":
    unittest.main()
