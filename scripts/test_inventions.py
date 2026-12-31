#!/usr/bin/env python3
"""
Checks the inventions of Professor Zahnrad: the names and frames that CyberEnte-Space relies on, that no model breaks or flickers, and
that every bench is a state of the mushroom block of its own.

Run from the repo root: ``python3 -I scripts/test_inventions.py``.
"""

import itertools
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from box_models import ANGLES, HIGHEST, LOWEST, MODELS, ROOT  # noqa: E402
from generate_suit_modules import LOOKS, SIDES  # noqa: E402
from invention_design import DUCKLING_FRAMES, boots, duckling, quackophone, umbrella  # noqa: E402
from test_ducks import flickers  # noqa: E402

# The contract with the plugin. Only change it together with CyberEnte-Space.
ITEMS = {"feather_umbrella": "phantom_membrane", "pond_boots": "leather_boots", "wind_up_duckling": "feather", "quackophone": "goat_horn"}
FRAMES = 9
TOWN_BENCH = {"north", "south"}


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def applies(when: dict, state: dict) -> bool:
    if "OR" in when:
        return any(applies(case, state) for case in when["OR"])
    return all(state[side] == value for side, value in when.items())


def shown(skin: set) -> list:
    """The models of the brown mushroom block with skin on these sides."""
    state = {side: str(side in skin).lower() for side in SIDES}
    parts = read(ROOT / "java/assets/minecraft/blockstates/brown_mushroom_block.json")["multipart"]
    return [part["apply"]["model"] for part in parts if applies(part["when"], state)]


class Inventions(unittest.TestCase):
    def test_names_on_java_and_bedrock(self) -> None:
        mappings = read(ROOT / "geysermc/geyser_mappings.json")["items"]
        icons = read(ROOT / "bedrock/textures/item_texture.json")["texture_data"]
        for name, item in ITEMS.items():
            cases = read(ROOT / f"java/assets/minecraft/items/{item}.json")["model"]["cases"]
            self.assertEqual([f"cyberente:{name}"], [case["when"] for case in cases])
            mapped = [entry["predicate"]["value"] for entry in mappings[f"minecraft:{item}"] if entry["bedrock_identifier"] == f"cyberente:{name}"]
            self.assertEqual([f"cyberente:{name}"], mapped)
            self.assertIn(f"cyberente.{name}", icons)

    def test_frames(self) -> None:
        self.assertEqual(FRAMES, DUCKLING_FRAMES)
        case = read(ROOT / "java/assets/minecraft/items/feather.json")["model"]["cases"][0]["model"]
        thresholds = [entry["threshold"] for entry in case["fallback"]["entries"]]
        self.assertEqual([frame / 16 for frame in range(1, FRAMES)], thresholds)

    def test_every_version_can_read_the_models(self) -> None:
        for path in MODELS.glob("*_held*.json"):
            if not path.name.startswith(tuple(ITEMS)):
                continue
            for box in read(path)["elements"]:
                self.assertIn(box.get("rotation", {}).get("angle", 0), ANGLES, path)
                self.assertTrue(all(LOWEST <= value <= HIGHEST for value in (*box["from"], *box["to"])), path)

    def test_nothing_flickers(self) -> None:
        shapes = {"umbrella": umbrella(), "boots": boots(), "quackophone": quackophone()}
        shapes |= {f"duckling {frame}": duckling(frame) for frame in range(DUCKLING_FRAMES)}
        for name, boxes in shapes.items():
            self.assertEqual([], flickers(boxes), name)


class Benches(unittest.TestCase):
    def test_the_bench_of_the_town(self) -> None:
        self.assertEqual(TOWN_BENCH, set(LOOKS["town"]))
        self.assertEqual(["cyberente:block/suit_bench_town"], shown(TOWN_BENCH))

    def test_every_state(self) -> None:
        """Either exactly one block of our own or a mushroom with all of its six sides."""
        own = {frozenset(): "suit_bench", frozenset({"up"}): "glow_resin_block"} | {frozenset(skin): f"suit_bench_{look}" for look, skin in LOOKS.items()}
        for count in range(7):
            for skin in itertools.combinations(SIDES, count):
                models = shown(set(skin))
                if frozenset(skin) in own:
                    self.assertEqual([f"cyberente:block/{own[frozenset(skin)]}"], models)
                else:
                    self.assertEqual(count, models.count("minecraft:block/brown_mushroom_block"), skin)
                    self.assertEqual(6 - count, models.count("minecraft:block/mushroom_block_inside"), skin)


if __name__ == "__main__":
    unittest.main()
