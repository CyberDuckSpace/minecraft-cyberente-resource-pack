#!/usr/bin/env python3
"""
Generates the cargo boxes of the players: a small and a large one, in the world and in the inventory.

In the world they are heavy objects like the container of the missions, see ``generate_gravity.py``: an item display on Java, an
attachable on an armor stand on Bedrock. Shape and size are those of ``HeavyKind`` in CyberEnte-Space.
The item is paper that looks like ``minecraft:barrel`` with ``cyberente:cargo_box_small`` or ``cyberente:cargo_box_large`` in
``custom_model_data``; without the pack players see the barrel.

All coordinates are in blocks: +Z is the front, Y goes up from the ground.

Run from the main folder: ``pnpm run generate:cargo-boxes && pnpm format``.
Preview of the finished files: ``python3 -I scripts/generate_cargo_boxes.py --preview images/cargo_boxes.png``.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import generate_gravity as gravity  # noqa: E402
import generate_ships as ships  # noqa: E402
from car_render import read_png, render, shrink  # noqa: E402
from generate_gravity import corners, edges  # noqa: E402
from generate_ufo import shade, write_json, write_png  # noqa: E402
from ship_design import both, box  # noqa: E402

ITEM = "minecraft:paper"
# What the item looks like without the pack
LOOK = "minecraft:barrel"

# ---------------------------------------------------------------- Shapes

SMALL = (
    box("box", 0, 0.5, 0, 0.98, 0.86, 0.98)
    + box("box_band", 0, 0.5, 0, 1.0, 0.16, 1.0)
    + corners("dark", 0.485, 0.5, 0.485, 0.11, 0.78, 0.11)
    + corners("trim", 0.48, 0.06, 0.48, 0.14, 0.12, 0.14)
    + corners("trim", 0.48, 0.94, 0.48, 0.14, 0.12, 0.14)
    + edges("dark", 0.06, 0.54, 0.09)
    + edges("dark", 0.94, 0.54, 0.09)
    # The lid with a handle, a lock with a light in the front
    + both(box("trim", 0.16, 0.955, 0, 0.04, 0.05, 0.08))
    + box("trim", 0, 0.98, 0, 0.36, 0.03, 0.08)
    + box("trim", 0, 0.62, 0.505, 0.22, 0.26, 0.05)
    + box("cyan", 0, 0.66, 0.535, 0.1, 0.06, 0.02)
    # Where the laser gets hold of it
    + both(box("vent", 0.505, 0.62, 0, 0.03, 0.14, 0.36))
)

LARGE = (
    box("box", 0, 0.75, 0, 1.46, 1.3, 1.46)
    + box("box_band", 0, 0.75, 0, 1.49, 0.24, 1.49)
    + corners("dark", 0.72, 0.75, 0.72, 0.16, 1.18, 0.16)
    + both(box("dark", 0.755, 0.75, 0, 0.05, 1.18, 0.12))
    + corners("trim", 0.71, 0.08, 0.71, 0.18, 0.16, 0.18)
    + corners("trim", 0.71, 1.42, 0.71, 0.18, 0.16, 0.18)
    + edges("dark", 0.08, 0.78, 0.13)
    + edges("dark", 1.42, 0.78, 0.13)
    # Two doors with bars, the lock between them
    + box("dark", 0, 0.75, 0.75, 0.05, 1.18, 0.02)
    + both(box("trim", 0.4, 0.75, 0.765, 0.06, 1.18, 0.05))
    + box("trim", 0, 0.75, 0.77, 0.3, 0.34, 0.05)
    + box("cyan", 0, 0.81, 0.795, 0.14, 0.08, 0.01)
    + both(box("vent", 0.755, 1.05, 0.36, 0.03, 0.16, 0.34) + box("vent", 0.755, 1.05, -0.36, 0.03, 0.16, 0.34))
    + box("vent", 0, 1.05, -0.75, 0.5, 0.18, 0.03)
    + box("dark", 0, 1.42, 0, 0.12, 0.06, 1.3)
)

# The large one fills its slot, the small one is smaller there as well
ICON_SCALE = 100

BOXES = {"cargo_box_small": SMALL, "cargo_box_large": LARGE}

# ---------------------------------------------------------------- Textures

BLUE = (0x4F, 0x9F, 0xD6)
WHITE = (0xE4, 0xE9, 0xEE)


def pixel(role: str, x: int, y: int, width: int, height: int, side: str) -> tuple:
    if role in ("box", "box_band"):
        return shade(BLUE if role == "box" else WHITE, ships.corrugated(x, y, width, height, side))
    return gravity.pixel(role, x, y, width, height, side)


# ---------------------------------------------------------------- Item


def java_inventory() -> None:
    """The barrel whose custom model data names a box; all others stay as they are."""
    for name in BOXES:
        write_json(
            ROOT / f"java/assets/cyberente/models/item/{name}_icon.json",
            {"parent": "minecraft:item/generated", "textures": {"layer0": f"cyberente:item/{name}_icon"}},
        )
    vanilla = LOOK.removeprefix("minecraft:")
    write_json(
        ROOT / f"java/assets/minecraft/items/{vanilla}.json",
        {
            "model": {
                "type": "minecraft:select",
                "property": "minecraft:custom_model_data",
                "cases": [
                    {
                        "when": f"cyberente:{name}",
                        "model": {"type": "minecraft:model", "model": f"cyberente:item/{name}_icon"},
                    }
                    for name in BOXES
                ],
                "fallback": {"type": "minecraft:model", "model": f"minecraft:block/{vanilla}"},
            }
        },
    )


def geyser_items() -> None:
    path = ROOT / "geysermc/geyser_mappings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    ours = [
        {
            "bedrock_identifier": f"cyberente:{name}",
            "model": LOOK,
            "type": "definition",
            "predicate": {"type": "match", "property": "custom_model_data", "value": f"cyberente:{name}"},
            "bedrock_options": {"allow_offhand": True},
        }
        for name in BOXES
    ]
    names = {definition["bedrock_identifier"] for definition in ours}
    others = [each for each in data["items"][ITEM] if each["bedrock_identifier"] not in names]
    data["items"][ITEM] = [*others, *ours]
    write_json(path, data)


# ---------------------------------------------------------------- Preview of the finished files


def preview(path: Path, quads_of) -> None:
    """Both boxes at the same scale from the front, from behind and from the side, with their icons."""
    paper = (0x5C, 0x78, 0x96)

    def flat(px) -> tuple:
        return (*(round(paper[i] + (px[i] - paper[i]) * px[3] / 255) for i in range(3)), 255)

    rows = []
    for name in BOXES:
        quads = quads_of(f"heavy_{name}")
        views = [
            shrink(render(quads, 600, 560, 220, yaw=yaw, pitch=pitch, center=(0, 0.75, 0)), 2)
            for yaw, pitch in ((145, 24), (-35, 28), (90, 6))
        ]
        icon = read_png(ROOT / f"java/assets/cyberente/textures/item/{name}_icon.png")
        size = len(views[0]) // len(icon)
        large = [[px for px in row for _ in range(size)] for row in icon for _ in range(size)]
        large += [[(0, 0, 0, 0)] * (size * len(icon))] * (len(views[0]) - len(large))
        rows += [[flat(px) for view in lines for px in view] for lines in zip(*views, large)]
    write_png(path, rows)


def main() -> None:
    names = []
    for item, parts in BOXES.items():
        name = f"heavy_{item}"
        names.append(name)
        atlas = ships.Atlas(parts)
        gravity.java_object(name, parts, atlas, paint=pixel)
        gravity.bedrock_geometry(name, parts, atlas, paint=pixel)
        gravity.bedrock_attachable(name)
        icon = ships.icon(gravity.java_quads(name), ICON_SCALE)
        write_png(ROOT / f"java/assets/cyberente/textures/item/{item}_icon.png", icon)
        for each in (name, item):
            write_png(ROOT / f"bedrock/textures/item/{each}.png", icon)
        print(f"{name}: {len(parts)} parts, texture {atlas.size}")
    java_inventory()
    gravity.item_textures([*names, *BOXES])
    gravity.heavy_mappings(names)
    geyser_items()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--preview":
        preview(Path(sys.argv[2]), gravity.java_quads)
    elif len(sys.argv) == 3 and sys.argv[1] == "--preview-bedrock":
        preview(Path(sys.argv[2]), ships.bedrock_quads)
    else:
        main()
