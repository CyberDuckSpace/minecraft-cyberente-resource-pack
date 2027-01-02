#!/usr/bin/env python3
"""
Checks what CyberEnte-Space needs of the guards (``guards/GuardModel``): the names of the parts, their hinges, and the bones for Bedrock.

Run from the repo root: ``python3 -I scripts/test_guards.py``.
"""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from box_models import ITEMS, MODELS, ROOT  # noqa: E402

# Part → lowest and highest point (pixels from its hinge, up)
PARTS = {
    "station_body": (-1, 13), "station_head": (-1.1, 11.5), "station_leg": (-12.5, 0.7), "station_rifle": (-6.5, 1.1),
    "mars_body": (-1, 13), "mars_head": (-1.1, 11.5), "mars_leg": (-12.5, 0.7), "mars_rifle": (-6.5, 1.1), "mars_baton": (-12.1, 11),
}


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


class Guards(unittest.TestCase):
    def test_parts_hang_on_their_hinges(self) -> None:
        self.assertEqual(set(PARTS), {path.stem for path in (ITEMS / "guard").glob("*.json")})
        for name, (low, high) in PARTS.items():
            model = read(ITEMS / f"guard/{name}.json")["model"]["model"]
            elements = read(MODELS / f"{model.removeprefix('cyberente:item/')}.json")["elements"]
            self.assertAlmostEqual(low, min(each["from"][1] for each in elements) - 8, msg=name)
            self.assertAlmostEqual(high, max(each["to"][1] for each in elements) - 8, msg=name)

    def test_bedrock_knows_both(self) -> None:
        known = {entry["bedrock_identifier"]: entry["model"] for entry in read(ROOT / "geysermc/geyser_mappings.json")["items"]["minecraft:paper"]}
        for name in ("guard_station", "guard_mars"):
            self.assertEqual(f"cyberente:{name}", known[f"cyberente:{name}"])
            self.assertTrue((ITEMS / f"{name}.json").is_file())

    def test_the_mob_moves_what_it_wears(self) -> None:
        bones = read(ROOT / "bedrock/models/entity/geometry.cyberente.guard_mars.geo.json")["minecraft:geometry"][0]["bones"]
        self.assertEqual({"body", "head", "leftLeg", "rightLeg", "leftArm", "rightArm"}, {bone["name"] for bone in bones})
        self.assertFalse(any("binding" in bone for bone in bones))
        # As the game has them: the left is at +X in the files
        pivots = {bone["name"]: bone["pivot"][0] for bone in bones}
        self.assertTrue(pivots["leftArm"] > 0 > pivots["rightArm"] and pivots["leftLeg"] > 0 > pivots["rightLeg"])


if __name__ == "__main__":
    unittest.main()
