#!/usr/bin/env python3
"""
Checks the files for Quakenburg: the names and frames that CyberEnte-Space relies on, and that no model breaks or flickers.

Run from the repo root: ``python3 -I scripts/test_ducks.py``.
"""

import itertools
import json
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from box_models import ANGLES, HIGHEST, ITEMS, LOWEST, MODELS, ROOT  # noqa: E402
from car_render import rotate  # noqa: E402
from duck_design import CHICK_FRAMES, FRAMES, OUTFITS, SELDOM, base, chick, curl, duck, fridolin, posed, zahnrad  # noqa: E402
from generate_ducks import FIGURES, STEPS  # noqa: E402
from generate_town_items import GOODS, SHAPES  # noqa: E402

# The contract with the plugin, see docs/quakenburg.md. Only change it together with CyberEnte-Space.
FRAME_COUNT = 10
DUCKS = {
    "body",
    "chick",
    "fridolin",
    "zahnrad",
    *(f"outfit/{role}" for role in ("market", "harbour", "mayor", "banker", "straw_hat", "kerchief", "knit_cap", "shawl")),
}
GOOD_NAMES = {"pillow", "reed_basket", "water_lily_tea", "pond_biscuits", "brass_gear", "copper_spring", "clockwork"}
TOWN = {
    *(f"marker/{name}" for name in ("shop", "missions", "workshop", "bank", "harbour", "guide", "sell", "flags", "lucky", "recipes", "races", "auction", "storage", "station_chest", "crate", "bench")),
    "gear_small",
    "gear_large",
    "apparatus_boiler",
    "apparatus_telescope",
    "apparatus_coil",
    "trash_can",
    *GOOD_NAMES,
}
TINTED = {"body": 2, "chick": 2, "fridolin": 2, "zahnrad": 2, "outfit/kerchief": 1, "outfit/knit_cap": 1, "outfit/shawl": 1}


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def names(folder: str) -> set:
    return {path.relative_to(ITEMS / folder).with_suffix("").as_posix() for path in (ITEMS / folder).rglob("*.json")}


def model_file(model: dict) -> Path:
    return MODELS / f"{model['model'].removeprefix('cyberente:item/')}.json"


def shown(name: str, frame: int) -> dict:
    """The model the game takes for a frame. It reads the number as a float of 32 bits."""
    (value,) = struct.unpack("f", struct.pack("f", frame / STEPS))
    dispatch = read(ITEMS / f"duck/{name}.json")["model"]
    reached = [entry for entry in dispatch["entries"] if entry["threshold"] <= value]
    return max(reached, key=lambda entry: entry["threshold"])["model"] if reached else dispatch["fallback"]


class Contract(unittest.TestCase):
    def test_names(self) -> None:
        # Those for Bedrock are in test_bedrock_ducks.py
        self.assertEqual(DUCKS, {name for name in names("duck") if not name.startswith("bedrock/")})
        self.assertEqual(TOWN, names("town"))
        self.assertEqual(GOOD_NAMES, set(GOODS))

    def test_every_frame_has_its_model(self) -> None:
        self.assertEqual(FRAME_COUNT, len(FRAMES))
        for name in DUCKS:
            self.assertEqual(FRAME_COUNT - 1, len(read(ITEMS / f"duck/{name}.json")["model"]["entries"]), name)
            for frame in range(FRAME_COUNT):
                elements = read(model_file(shown(name, frame)))["elements"]
                self.assertEqual(len(posed(FIGURES[name].shapes, FIGURES[name].frames[frame])), len(elements), f"{name} {frame}")

    def test_the_body_moves_in_every_frame(self) -> None:
        for name in ("body", "chick", "fridolin", "zahnrad"):
            self.assertEqual(FRAME_COUNT, len({shown(name, frame)["model"] for frame in range(FRAME_COUNT)}), name)

    def test_colors(self) -> None:
        for name in DUCKS:
            model = shown(name, 0)
            self.assertEqual(TINTED.get(name, 0), len(model.get("tints", [])), name)
            used = {face.get("tintindex") for box in read(model_file(model))["elements"] for face in box["faces"].values()}
            self.assertEqual(set(range(TINTED.get(name, 0))), used - {None}, name)

    def test_goods_on_bedrock(self) -> None:
        paper = read(ROOT / "geysermc/geyser_mappings.json")["items"]["minecraft:paper"]
        icons = read(ROOT / "bedrock/textures/item_texture.json")["texture_data"]
        for name in GOOD_NAMES:
            found = [entry["bedrock_identifier"] for entry in paper if entry["model"] == f"cyberente:town/{name}"]
            self.assertEqual([f"cyberente:town_{name}"], found)
            self.assertIn(f"cyberente.town_{name}", icons)

    def test_quack(self) -> None:
        self.assertIn("duck.quack", read(ROOT / "java/assets/cyberente/sounds.json"))
        self.assertIn("cyberente:duck.quack", read(ROOT / "bedrock/sounds/sound_definitions.json")["sound_definitions"])
        for path in ("java/assets/cyberente/sounds/duck/quack.ogg", "bedrock/sounds/duck/quack.ogg"):
            self.assertTrue((ROOT / path).is_file(), path)


def flickers(boxes: list) -> list:
    """
    Pairs of different tiles whose sides lie in the same plane, look the same way and overlap. Sides inside another box do not count.
    Boxes that turn are left out.
    """
    straight = [shape for shape in boxes if not shape.angle]
    found = []
    for one, two in itertools.combinations(straight, 2):
        if one.tile == two.tile:
            continue
        for axis in range(3):
            a, b = (axis + 1) % 3, (axis + 2) % 3
            area = [(max(one.low[i], two.low[i]), min(one.high[i], two.high[i])) for i in (a, b)]
            if any(high - low < 0.05 for low, high in area):
                continue
            for side, out in ((one.low, two.low), -1), ((one.high, two.high), 1):
                if abs(side[0][axis] - side[1][axis]) >= 0.009:
                    continue
                point = [0.0] * 3
                point[axis] = side[0][axis] + out * 0.02
                point[a], point[b] = (sum(edges) / 2 for edges in area)
                if not any(all(box.low[i] < point[i] < box.high[i] for i in range(3)) for box in straight):
                    found.append((one, two))
    return found


class Models(unittest.TestCase):
    def test_every_version_can_read_them(self) -> None:
        for path in (*(MODELS / "duck").rglob("*.json"), *(MODELS / "town").rglob("*.json")):
            for box in read(path).get("elements", []):
                self.assertIn(box.get("rotation", {}).get("angle", 0), ANGLES, path)
                self.assertTrue(all(LOWEST <= value <= HIGHEST for value in (*box["from"], *box["to"])), path)

    def test_nothing_flickers(self) -> None:
        """Body and outfit are at the same place, so they count together."""
        figures = {"fridolin": fridolin(), "zahnrad": zahnrad()}
        figures |= {name: duck() + curl() + outfit() for name, outfit in OUTFITS.items()}
        for name, shapes in figures.items():
            for index, frame in enumerate(FRAMES):
                self.assertEqual([], flickers(posed(shapes, frame)), f"{name} {index}")
        for index, frame in enumerate(CHICK_FRAMES):
            self.assertEqual([], flickers(posed(chick(), frame)), f"chick {index}")
        for name, shapes in SHAPES.items():
            self.assertEqual([], flickers(shapes()), name)

    def test_nothing_floats(self) -> None:
        """Every bone still touches another one in every frame."""
        figures = [(duck(), frame) for frame in FRAMES] + [(chick(), frame) for frame in CHICK_FRAMES]
        for index, (shapes, frame) in enumerate(figures):
            boxes = posed(shapes, frame)
            for shape in boxes:
                near = [
                    other
                    for other in boxes
                    if other is not shape and all(other.low[i] <= shape.high[i] + 0.1 and shape.low[i] <= other.high[i] + 0.1 for i in range(3))
                ]
                self.assertTrue(near, f"{index}: {shape}")

    def test_the_curl_fits_below_the_hats(self) -> None:
        """Only what is above the hat's lowest edge counts, the rest is inside the head."""
        for role in ("market", "straw_hat", "harbour", "knit_cap"):
            hat = [shape for shape in OUTFITS[role]() if shape.bone == "head"]
            for hair in curl():
                for corner in itertools.product(*zip(hair.low, hair.high)):
                    x, y, z = rotate(corner, hair.origin, "xyz".index(hair.axis), hair.angle)
                    covered = y < 22 or any(all(b.low[i] <= p <= b.high[i] for i, p in enumerate((x, y, z))) for b in hat)
                    self.assertTrue(covered, f"{role}: {x:.2f} {y:.2f} {z:.2f}")

    def test_seldom_parts_are_used(self) -> None:
        self.assertEqual(set(SELDOM), {bone for frame in FRAMES for bone in frame.shown})
        self.assertTrue(set(SELDOM) <= {base(shape.bone) for shape in duck()})

    def test_a_chick_is_a_little_duck(self) -> None:
        """The same bones, so both move in the same way, and small enough to walk in a row (0.62 blocks each, ChickRow in the plugin)."""
        self.assertEqual({shape.bone for shape in duck()}, {shape.bone for shape in chick()})
        for index, frame in enumerate(CHICK_FRAMES):
            self.assertEqual((FRAMES[index].shown, FRAMES[index].hidden), (frame.shown, frame.hidden))
            self.assertEqual(FRAMES[index].moves.keys(), frame.moves.keys())
            lowest = min(shape.low[1] for shape in posed(chick(), frame))
            self.assertTrue(-1 < lowest < 0.1, f"{index}: {lowest}")
        high = max(shape.high[1] for shape in chick())
        long = max(shape.high[2] for shape in chick()) - min(shape.low[2] for shape in chick())
        self.assertTrue(8 < high < 10 and long < 0.62 * 16, f"{high} {long}")


if __name__ == "__main__":
    unittest.main()
