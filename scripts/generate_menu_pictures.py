#!/usr/bin/env python3
"""Copies the flat pictures of our items from the Bedrock pack for the pictures on menu buttons of Java.

Java draws ships and cars in 3D and texts cannot show that. The file name is the name behind "cyberente:" that the item
carries as item model or custom model data. Core lists the names (own-menu-icons.txt), print them with --names.
"""

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "java/assets/cyberente/textures/item/menu"
PREFIX = "cyberente."
# Names of Bedrock have no folders: town_<good> there is town/<good> on Java. The longer ones first
FOLDERS = ("town_marker_", "town_", "symbol_")


def pictures():
    data = json.loads((ROOT / "bedrock/textures/item_texture.json").read_text())["texture_data"]
    for key, entry in sorted(data.items()):
        name = key.removeprefix(PREFIX)
        if key.startswith(PREFIX) and not name.startswith(("held_", "flag_")):
            folder = next((folder for folder in FOLDERS if name.startswith(folder)), "")
            yield folder.replace("_", "/") + name.removeprefix(folder), ROOT / "bedrock" / f"{entry['textures']}.png"


if "--names" in sys.argv:
    print("\n".join(name for name, _ in pictures()))
else:
    shutil.rmtree(TARGET, ignore_errors=True)
    TARGET.mkdir(parents=True)
    for name, source in pictures():
        target = TARGET / f"{name}.png"
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(source, target)
