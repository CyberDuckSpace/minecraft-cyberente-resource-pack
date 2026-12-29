#!/usr/bin/env python3
"""
Generates what glows on the rare animals of Verdania: the mushrooms of the glowing panda, antlers and back of the crystal deer, the
crest of the glowing parrot and the mist around the fog cat.

The bodies are animals of the game. On Java the plugin (``VerdaniaAnimal``) lets displays ride along that show a block or a plant of
the game with a name in ``custom_model_data``; this pack only replaces those with that name, so without it nothing is missing.
Bedrock knows no displays: there an invisible armor stand rides along and wears everything as one item ``cyberente:<animal>``.

Writes:

- java/assets/minecraft/items/<block>.json                        which look a block has
- java/assets/cyberente/models/item/<look>.json                   the models
- java/assets/cyberente/items/<animal>.json                       the item of the armor stand
- java/assets/cyberente/textures/item/verdania_*.png              one texture for what glows, one for the mist
- bedrock/models, animations, attachables, render_controllers, textures   the same for Bedrock
- geysermc/geyser_mappings.json                                   entries below minecraft:paper

Run from the repo root: ``python3 -I scripts/generate_verdania_animals.py && pnpm format``. ``--preview <file>`` only draws them, on
rough bodies. No dependencies besides the standard library.
"""

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import car_render  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TILE = 16
SIDES = ("north", "east", "south", "west", "up", "down")

# ---------------------------------------------------------------- Texture


def mixed(low: int, high: int, amount: float) -> tuple:
    amount = max(0.0, min(1.0, amount))
    return tuple(round((low >> s & 255) * (1 - amount) + (high >> s & 255) * amount) for s in (16, 8, 0))


def soft(low: int, high: int):
    """Bright in the middle."""

    def paint(x: int, y: int, rng: random.Random) -> tuple:
        middle = 1 - max(abs(x - 7.5), abs(y - 7.5)) / 7.5
        return (*mixed(low, high, 0.25 + 0.75 * middle + rng.uniform(-0.08, 0.08)), 255)

    return paint


def cap(x: int, y: int, rng: random.Random) -> tuple:
    """A mushroom with bright dots."""
    dots = ((3, 3), (10, 2), (6, 8), (12, 10), (2, 12))
    if any(left <= x < left + 3 and top <= y < top + 3 for left, top in dots):
        return (0xF2, 0xFF, 0xC8, 255)
    return (*mixed(0x12A87C, 0x3FF0B4, y / 20 + rng.uniform(0, 0.25)), 255)


def crystal(low: int, middle: int, high: int):
    """Cut faces with bright edges."""

    def paint(x: int, y: int, rng: random.Random) -> tuple:
        if x in (0, 15) or y == 0:
            return (*mixed(middle, high, 0.8), 255)
        if (x + y // 2) % 11 == 3:
            return (*mixed(middle, high, 0.6), 255)
        return (*(mixed(low, middle, y / 18) if x < 8 else mixed(low, middle, 0.6 + y / 40)), 255)

    return paint


def feather(x: int, y: int, rng: random.Random) -> tuple:
    if x in (7, 8):
        return (0xFF, 0xF6, 0xB0, 255)
    barb = 0.12 if (x + y) % 4 == 0 else 0
    return (*mixed(0xFFC83A, 0xFF4A1E, y / 15 + barb), 255)


def mist(alpha: int):
    def paint(x: int, y: int, rng: random.Random) -> tuple:
        edge = min(x, y, 15 - x, 15 - y)
        cloud = 1 if (x // 3 + y // 2 * 2) % 5 < 2 else 0.6
        return (*mixed(0xA8DDF2, 0xF4FDFF, cloud - 0.3), round(alpha * cloud * min(1.0, 0.35 + edge / 5)))

    return paint


GLOWING = {
    "cap": cap,
    "stem": soft(0xBFE8C8, 0xF4FFE8),
    "stripe": soft(0x17B889, 0x8DFFD2),
    "crystal": crystal(0x7A4BD6, 0xB48CFF, 0xF3E8FF),
    "tip": crystal(0x4FC4E8, 0xA6F0FF, 0xFFFFFF),
    "feather": feather,
    "ember": soft(0xFF7A1E, 0xFFF08A),
    "gem": soft(0x59E0FF, 0xFFFFFF),
}
# On a texture of its own: the game sorts everything that shares one with something see-through
MIST = {"mist": mist(110), "wisp": mist(165)}
TEXTURES = {"glow": ("verdania_glow", GLOWING, 4), "mist": ("verdania_mist", MIST, 2)}

# Alpha of the material entity_emissive_alpha: 255 is lit by the world, 0 shines fully
EMISSIVE_ALPHA = 60


def texture(key: str) -> list:
    _, tiles, columns = TEXTURES[key]
    rows = [[(0, 0, 0, 0)] * (columns * TILE) for _ in range(columns * TILE)]
    for index, paint in enumerate(tiles.values()):
        rng = random.Random(index)
        left, top = index % columns * TILE, index // columns * TILE
        for y in range(TILE):
            for x in range(TILE):
                rows[top + y][left + x] = paint(x, y, rng)
    return rows


def key_of(tile: str) -> str:
    return "mist" if tile in MIST else "glow"


def corner(tile: str) -> tuple:
    """Upper left corner on its texture, in pixels."""
    _, tiles, columns = TEXTURES[key_of(tile)]
    index = list(tiles).index(tile)
    return index % columns * TILE, index // columns * TILE


# ---------------------------------------------------------------- Shapes
# A box is (low, high, tile) in pixels of the animal: 0 is the ground below its middle, the front is at -Z.


def mushroom(x: float, z: float, bottom: float, stem: float, width: float) -> list:
    half, top = width / 2, bottom + stem
    return [
        ((x - 0.9, bottom - 1, z - 0.9), (x + 0.9, top, z + 0.9), "stem"),
        ((x - half, top, z - half), (x + half, top + width * 0.32, z + half), "cap"),
        ((x - half * 0.66, top + width * 0.32, z - half * 0.66), (x + half * 0.66, top + width * 0.52, z + half * 0.66), "cap"),
    ]


def spike(x: float, z: float, bottom: float, height: float, width: float = 2.4) -> list:
    half, waist = width / 2, bottom + height * 0.62
    return [
        ((x - half, bottom, z - half), (x + half, waist, z + half), "crystal"),
        ((x - half * 0.55, waist, z - half * 0.55), (x + half * 0.55, bottom + height, z + half * 0.55), "tip"),
    ]


def glow_panda() -> list:
    bands = [((-9.8, 8.0, z), (9.8, 20.8, z + 1.3), "stripe") for z in (-8.5, -0.6, 7.3)]
    spots = [
        ((side - 0.25, y, z), (side + 0.25, y + 2.2, z + 2.2), "stem")
        for side in (-9.75, 9.75)
        for y, z in ((10.0, -5.5), (14.5, -3.6), (11.5, 3.0), (15.0, 10.2))
    ]
    return (
        bands
        + spots
        + mushroom(-4.2, -6.0, 20.5, 3.2, 6.4)
        + mushroom(4.4, -2.2, 20.5, 4.6, 5.2)
        + mushroom(-2.6, 3.6, 20.5, 2.2, 4.4)
        + mushroom(3.6, 6.2, 20.5, 3.4, 7.0)
        + mushroom(-5.2, 9.4, 20.5, 2.6, 3.6)
    )


def crystal_antlers() -> list:
    right = [
        ((1.8, 32.6, -8.0), (3.6, 37.4, -6.2), "crystal"),
        ((3.0, 36.6, -7.9), (4.8, 42.0, -6.3), "crystal"),
        ((4.4, 41.2, -7.8), (6.0, 46.4, -6.4), "crystal"),
        ((5.6, 45.8, -7.6), (6.8, 50.5, -6.6), "tip"),
        # Tines: to the front, inside and outside
        ((3.2, 38.0, -11.6), (4.4, 39.2, -7.8), "crystal"),
        ((3.3, 39.0, -11.6), (4.3, 42.4, -10.6), "tip"),
        ((2.4, 41.0, -7.6), (3.4, 45.8, -6.6), "tip"),
        ((5.8, 43.0, -7.6), (8.6, 44.2, -6.6), "crystal"),
        ((7.8, 44.0, -7.6), (8.8, 48.0, -6.6), "tip"),
    ]
    left = [((-high[0], low[1], low[2]), (-low[0], high[1], high[2]), tile) for low, high, tile in right]
    return right + left + [((-1.1, 31.3, -12.6), (1.1, 32.9, -11.9), "gem")]


def crystal_back() -> list:
    shapes = [((-6.3, 16.0, -5.4), (6.3, 22.3, -4.4), "tip"), ((-6.3, 16.0, 5.0), (6.3, 22.3, 6.0), "tip")]
    for x, z, height, width in (
        (0.2, -5.6, 7.0, 2.6),
        (-2.8, -2.4, 5.0, 2.0),
        (1.9, -1.6, 10.0, 3.0),
        (-1.8, 1.8, 8.4, 2.8),
        (3.0, 2.8, 5.2, 2.0),
        (0.6, 5.2, 6.6, 2.4),
        (-2.6, 7.6, 3.8, 1.8),
    ):
        shapes += spike(x, z, 21.5, height, width)
    return shapes


def glow_parrot() -> list:
    return [
        # Crest, the longest feather in the middle
        ((-0.35, 10.2, -3.6), (0.35, 13.4, -2.8), "feather"),
        ((-0.4, 9.8, -2.8), (0.4, 15.2, -1.9), "feather"),
        ((-0.35, 9.4, -1.9), (0.35, 13.8, -1.1), "feather"),
        ((-1.5, 9.8, -2.7), (-0.8, 12.6, -2.0), "feather"),
        ((0.8, 9.8, -2.7), (1.5, 12.6, -2.0), "feather"),
        # Collar and the ends of the wings
        ((-1.75, 6.5, -4.7), (1.75, 7.3, -1.3), "ember"),
        ((-2.7, 3.4, -0.2), (-2.3, 6.2, 1.4), "ember"),
        ((2.3, 3.4, -0.2), (2.7, 6.2, 1.4), "ember"),
    ]


def fog_cat() -> list:
    return [
        ((-2.9, 2.6, -5.4), (2.9, 9.2, 7.4), "mist"),
        ((-5.2, 0.2, -4.0), (-1.4, 2.6, 2.2), "wisp"),
        ((1.2, 0.2, -1.4), (5.4, 2.8, 6.0), "wisp"),
        ((-3.6, 0.3, 4.6), (1.0, 3.4, 11.2), "wisp"),
        ((-2.0, 3.2, 9.4), (2.4, 6.2, 14.6), "mist"),
        ((-1.0, 6.0, 13.0), (1.6, 8.4, 17.0), "mist"),
        ((-4.4, 7.4, -1.0), (-1.6, 9.8, 4.0), "mist"),
        ((1.4, 8.2, 1.0), (4.0, 10.4, 5.8), "mist"),
    ]


class Part:
    """One display. Middle and size are those in ``VerdaniaAnimal`` of the plugin, here in pixels."""

    def __init__(self, item: str, plain: str, shapes, size: tuple, height: float, forward: float) -> None:
        self.item, self.plain, self.shapes = item, plain, shapes
        self.size = tuple(value * 16 for value in size)
        self.middle = (0, height * 16, -forward * 16)


# Look: block or plant of the game that carries it, its model there, shapes, and where the plugin puts it (blocks)
PARTS = {
    "glow_panda": Part("shroomlight", "block/shroomlight", glow_panda, (0.6,) * 3, 1.15, 0),
    "crystal_antlers": Part("amethyst_cluster", "item/amethyst_cluster", crystal_antlers, (0.9,) * 3, 2.5, 0.5625),
    "crystal_back": Part("large_amethyst_bud", "item/large_amethyst_bud", crystal_back, (0.7,) * 3, 1.625, -0.0625),
    "glow_parrot": Part("torchflower", "item/torchflower", glow_parrot, (0.45,) * 3, 0.8, 0.15),
    "fog_cat": Part("light_blue_stained_glass", "block/light_blue_stained_glass", fog_cat, (0.36, 0.36, 0.85), 0.35, -0.05),
}

# Animal: its parts and the height of its body in blocks. Geyser puts the armor stand 0.75 of that above the ground, like
# BEDROCK_Y_OFFSET in generate_cow_helmet.py. Too high or too low on Bedrock: only change this number.
ANIMALS = {
    "glow_panda": (("glow_panda",), 1.25),
    "crystal_deer": (("crystal_antlers", "crystal_back"), 1.87),
    "glow_parrot": (("glow_parrot",), 0.9),
    "fog_cat": (("fog_cat",), 0.7),
}

# ---------------------------------------------------------------- Files


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")


def java_element(part: Part, low, high, tile: str) -> dict:
    key = key_of(tile)
    size, gap = 16 / TEXTURES[key][2], 0.02
    left, top = (value / TILE * size for value in corner(tile))
    uv = [round(value, 3) for value in (left + gap, top + gap, left + size - gap, top + size - gap)]
    place = [[round((point[i] - part.middle[i]) * 16 / part.size[i] + 8, 3) for i in range(3)] for point in (low, high)]
    if not all(-16 <= value <= 32 for point in place for value in point):
        raise ValueError(f"too big for a model: {part.item} {place}")
    return {
        "from": place[0],
        "to": place[1],
        "light_emission": 8 if key == "mist" else 15,
        "faces": {side: {"uv": uv, "texture": f"#{key}"} for side in SIDES},
    }


def java() -> None:
    assets = ROOT / "java/assets"
    for key, (file, _, _) in TEXTURES.items():
        car_render.write_png(assets / f"cyberente/textures/item/{file}.png", texture(key))
    for name, part in PARTS.items():
        shapes = part.shapes()
        key = key_of(shapes[0][2])
        textures = {key: f"cyberente:item/{TEXTURES[key][0]}", "particle": f"#{key}"}
        elements = [java_element(part, *shape) for shape in shapes]
        write_json(assets / f"cyberente/models/item/{name}.json", {"textures": textures, "elements": elements})
        case = {"when": f"cyberente:{name}", "model": {"type": "minecraft:model", "model": f"cyberente:item/{name}"}}
        write_json(
            assets / f"minecraft/items/{part.item}.json",
            {
                "model": {
                    "type": "minecraft:select",
                    "property": "minecraft:custom_model_data",
                    "cases": [case],
                    "fallback": {"type": "minecraft:model", "model": f"minecraft:{part.plain}"},
                }
            },
        )
    for animal, (parts, _) in ANIMALS.items():
        write_json(
            assets / f"cyberente/items/{animal}.json",
            {"model": {"type": "minecraft:model", "model": f"cyberente:item/{parts[0]}"}},
        )


def bedrock_cube(low, high, tile: str, sink: float) -> dict:
    left, top = corner(tile)
    return {
        "origin": [round(low[0], 3), round(low[1] - sink, 3), round(low[2], 3)],
        "size": [round(high[i] - low[i], 3) for i in range(3)],
        "uv": {side: {"uv": [left, top], "uv_size": [TILE, TILE]} for side in SIDES},
    }


def bedrock() -> None:
    folder = ROOT / "bedrock"
    for key, (file, _, _) in TEXTURES.items():
        alpha = EMISSIVE_ALPHA if key == "glow" else None
        pixels = [[(*p[:3], alpha if alpha and p[3] else p[3]) for p in row] for row in texture(key)]
        car_render.write_png(folder / f"textures/entity/{file}.png", pixels)
    write_json(
        folder / "animations/cyberente.verdania_animal.animation.json",
        {
            "format_version": "1.8.0",
            # In the hand or seen with the own eyes: hidden, it would be in the wrong place
            "animations": {"animation.cyberente.verdania_animal.hide": {"loop": True, "bones": {"look": {"scale": 0}}}},
        },
    )
    write_json(
        folder / "render_controllers/cyberente.verdania_animal.render_controllers.json",
        {
            "format_version": "1.10.0",
            "render_controllers": {
                "controller.render.cyberente.verdania_animal": {
                    "geometry": "Geometry.default",
                    "materials": [{"*": "Material.default"}],
                    "textures": ["Texture.default"],
                }
            },
        },
    )
    for animal, (parts, height) in ANIMALS.items():
        bedrock_animal(folder, animal, [shape for part in parts for shape in PARTS[part].shapes()], height)


def bedrock_animal(folder: Path, animal: str, shapes: list, height: float) -> None:
    key = key_of(shapes[0][2])
    file, _, columns = TEXTURES[key]
    geometry = f"geometry.cyberente.{animal}"
    write_json(
        folder / f"models/entity/{geometry}.geo.json",
        {
            "format_version": "1.16.0",
            "minecraft:geometry": [
                {
                    "description": {
                        "identifier": geometry,
                        "texture_width": columns * TILE,
                        "texture_height": columns * TILE,
                        "visible_bounds_width": 3,
                        "visible_bounds_height": 5,
                        "visible_bounds_offset": [0, 0.5, 0],
                    },
                    "bones": [
                        {
                            "name": "look",
                            "binding": "c.item_slot == 'head' ? 'head' : q.item_slot_to_bone_name(c.item_slot)",
                            "pivot": [0, 0, 0],
                            "cubes": [bedrock_cube(*shape, height * 0.75 * 16) for shape in shapes],
                        }
                    ],
                }
            ],
        },
    )
    write_json(
        folder / f"attachables/cyberente.{animal}.json",
        {
            "format_version": "1.10.0",
            "minecraft:attachable": {
                "description": {
                    "identifier": f"cyberente:{animal}",
                    "materials": {
                        "default": "entity_alphablend" if key == "mist" else "entity_emissive_alpha",
                        "enchanted": "entity_alphatest_glint",
                    },
                    "textures": {
                        "default": f"textures/entity/{file}",
                        "enchanted": "textures/misc/enchanted_item_glint",
                    },
                    "geometry": {"default": geometry},
                    "scripts": {
                        "pre_animation": ["v.head = c.item_slot == 'head' && !c.is_first_person;"],
                        "animate": [{"hide": "!v.head"}],
                    },
                    "animations": {"hide": "animation.cyberente.verdania_animal.hide"},
                    "render_controllers": ["controller.render.cyberente.verdania_animal"],
                }
            },
        },
    )


def update_lists() -> None:
    path = ROOT / "bedrock/textures/item_texture.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for animal in ANIMALS:
        data["texture_data"][f"cyberente.{animal}"] = {"textures": f"textures/item/{animal}"}
        car_render.write_png(ROOT / f"bedrock/textures/item/{animal}.png", icon(animal))
    write_json(path, data)
    path = ROOT / "geysermc/geyser_mappings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    names = [f"cyberente:{animal}" for animal in ANIMALS]
    paper = [entry for entry in data["items"].get("minecraft:paper", []) if entry.get("model") not in names]
    paper += [
        {"bedrock_identifier": name, "model": name, "type": "definition", "bedrock_options": {"allow_offhand": False}}
        for name in names
    ]
    data["items"]["minecraft:paper"] = paper
    write_json(path, data)


# ---------------------------------------------------------------- Pictures

# Rough bodies in pixels, only for the pictures
BODIES = {
    "glow_panda": [
        ((-9.5, 7.5, -13), (9.5, 20.5, 13), 0xE8E6DE),
        ((-9.6, 7.4, -13.1), (9.6, 20.4, -6.5), 0x2A2A30),
        ((-6.5, 11.5, -22), (6.5, 21.5, -13), 0xE8E6DE),
        ((-8.5, 19.5, -17.5), (-3.5, 23.5, -16.5), 0x2A2A30),
        ((3.5, 19.5, -17.5), (8.5, 23.5, -16.5), 0x2A2A30),
        ((-5, 15.5, -22.2), (-2, 18, -22), 0x2A2A30),
        ((2, 15.5, -22.2), (5, 18, -22), 0x2A2A30),
        ((-1.5, 13.5, -22.6), (1.5, 15, -22), 0x3A3036),
        *(((x, 0, z), (x + 6, 9, z + 6), 0x2A2A30) for x in (-8.5, 2.5) for z in (-12, 6)),
    ],
    "crystal_deer": [
        ((-6, 12, -8), (6, 22, 10), 0xD9C6A0),
        ((-4, 15, -12), (4, 33, -6), 0xE6D8B8),
        ((-2, 27, -16), (2, 31, -7), 0xF0E6CC),
        ((-4, 33, -10), (-1, 36, -8), 0xCDB68C),
        ((1, 33, -10), (4, 36, -8), 0xCDB68C),
        ((-3, 29, -12.2), (-1.8, 30.4, -12), 0x2A2A30),
        ((1.8, 29, -12.2), (3, 30.4, -12), 0x2A2A30),
        *(((x, 0, z), (x + 4, 14, z + 4), 0xCDB68C) for x in (-5.5, 1.5) for z in (-7, 5)),
    ],
    "glow_parrot": [
        ((-1.5, 2.2, -3.6), (1.5, 7.6, 0.2), 0xD8322C),
        ((-1, 6.8, -3.8), (1, 9.8, -1.8), 0xD8322C),
        ((-1, 9.4, -4.9), (1, 10.3, -1.8), 0xD8322C),
        ((-0.5, 7.6, -4.9), (0.5, 9.4, -3.8), 0x3A3A40),
        ((-2.4, 2.6, -2.6), (-1.5, 7.2, 0.8), 0x2F6FD0),
        ((1.5, 2.6, -2.6), (2.4, 7.2, 0.8), 0x2F6FD0),
        ((-1.5, 0.8, 0.2), (1.5, 3.4, 3.6), 0xB02622),
        ((-1.2, 0, -1.6), (-0.4, 2.4, -0.8), 0x4A4A50),
        ((0.4, 0, -1.6), (1.2, 2.4, -0.8), 0x4A4A50),
    ],
    "fog_cat": [
        ((-1.6, 3.2, -5.6), (1.6, 8, 7.2), 0x7F8B98),
        ((-2, 5.4, -9.6), (2, 8.6, -5.6), 0x8C98A5),
        ((-1.6, 8.6, -7.4), (-0.8, 9.6, -6.4), 0x6F7A86),
        ((0.8, 8.6, -7.4), (1.6, 9.6, -6.4), 0x6F7A86),
        ((-1.5, 6.8, -9.7), (-0.7, 7.6, -9.6), 0xFFD86A),
        ((0.7, 6.8, -9.7), (1.5, 7.6, -9.6), 0xFFD86A),
        ((-0.4, 6.8, 7.2), (0.4, 7.6, 14), 0x6F7A86),
        *(((x, 0, z), (x + 1.4, 4, z + 1.4), 0x7F8B98) for x in (-1.6, 0.2) for z in (-4.6, 5)),
    ],
}


def quads(animal: str) -> list:
    images = {key: texture(key) for key in TEXTURES}
    result = []
    for part in ANIMALS[animal][0]:
        for low, high, tile in PARTS[part].shapes():
            left, top = corner(tile)
            uv = (left, top, left + TILE, top + TILE, images[key_of(tile)])
            result += car_render.cuboid(low, high, {side: uv for side in SIDES})
    return result


def body(animal: str) -> list:
    result = []
    for low, high, color in BODIES[animal]:
        uv = (0, 0, 1, 1, [[(*mixed(color, color, 0), 255)]])
        result += car_render.cuboid(low, high, {side: uv for side in SIDES})
    return result


# Middle and pixels per pixel of the animal
VIEWS = {"glow_panda": ((0, 15, -3), 21), "crystal_deer": ((0, 26, -1), 13), "glow_parrot": ((0, 7.5, -1), 44), "fog_cat": ((0, 5.5, 2), 34)}


def icon(animal: str) -> list:
    shapes = [point for part in ANIMALS[animal][0] for low, high, _ in PARTS[part].shapes() for point in (low, high)]
    middle = [(min(p[i] for p in shapes) + max(p[i] for p in shapes)) / 2 for i in range(3)]
    size = max(max(p[i] for p in shapes) - min(p[i] for p in shapes) for i in range(3))
    return car_render.shrink(car_render.render(quads(animal), 128, 128, 100 / size, 215, 24, middle), 4)


def preview(path: Path) -> None:
    rows = []
    for animals in (("glow_panda", "crystal_deer"), ("glow_parrot", "fog_cat")):
        line = []
        for animal in animals:
            middle, scale = VIEWS[animal]
            for yaw in (215, 35):
                drawn = car_render.render(body(animal) + quads(animal), 760, 760, scale, yaw, 18, middle)
                line.append(car_render.shrink(drawn, 2))
        rows += [sum((picture[y] for picture in line), []) for y in range(len(line[0]))]
    night = (0x1C, 0x26, 0x36, 255)
    car_render.write_png(path, [[pixel if pixel[3] else night for pixel in row] for row in rows])


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--preview":
        preview(Path(sys.argv[2]))
    else:
        java()
        bedrock()
        update_lists()
        print("Animals of Verdania written.")
