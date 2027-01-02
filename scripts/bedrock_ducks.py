"""
The ducks of Quakenburg and the signs over their heads for Bedrock, from the same shapes, colours and frames as on Java
(``duck_design.py``, ``generate_town_items.py``). ``generate_ducks.py`` uses it, ``test_bedrock_ducks.py`` compares both.

Bedrock knows no displays: an invisible armor stand wears the whole duck as one item, and a second one the sign.

- **Colours:** Geyser does not pass on the colours of an item, and an attachable could not use them. So every look that somebody in the
  town has is an item of its own (``LOOKS``). Ducks with the same clothes share a model and only differ in a small texture.
- **Movement:** the plugin only tells what a duck does, with the left leg of the stand that nobody sees (like ``bedrock_lights.py``, Geyser
  makes the skin ID of it): ``STEP * activity + STEP / 2`` degrees around Z, 0 is standing. The frames and how the body sways
  run here by themselves. A plugin that tells nothing gets ducks that stand.

The contract with CyberEnte-Space is in docs/quakenburg.md.
"""

import json
import shutil

from box_models import ITEMS, ROOT, SIDES, Atlas, Shape, rgb, write_json
from car_render import write_png
from duck_design import (
    ATLAS,
    CHICK_FRAMES,
    DOWN,
    FRAMES,
    FRIDOLIN,
    OUTFIT_COLORS,
    OUTFITS,
    PARENTS,
    PLUMAGE,
    SELDOM,
    ZAHNRAD,
    base,
    chick,
    curl,
    duck,
    fridolin,
    zahnrad,
)
from generate_town_items import ATLAS as TOWN_ATLAS
from generate_town_items import MARKERS, marker, marker_picture

BEDROCK = ROOT / "bedrock"
ITEM = "minecraft:paper"

# The stand is at the feet of the duck. Too high or too low on Bedrock: only change this number (pixels)
BEDROCK_Y_OFFSET = 0.0

# region Looks

# Plumage in the plugin: the name there and here
FEATHERS = {
    "slate": "slate_blue",
    "rust": "rust",
    "brown": "speckled_brown",
    "cream": "cream",
    "olive": "olive",
    "lilac": "lilac_grey",
}
# Who wears what in the town (Townsfolk in CyberEnte-Space): clothes, feathers, and the cloth if it is not the usual one
DRESSED = (
    ("mayor", "cream", None),
    ("harbour", "brown", None),
    ("market", "rust", None),
    ("market", "brown", None),
    ("market", "lilac", None),
    ("market", "cream", None),
    ("banker", "lilac", None),
    ("knit_cap", "brown", None),
    ("knit_cap", "slate", "#9A9AA5"),
    ("knit_cap", "olive", "#4E9A57"),
    ("straw_hat", "olive", None),
    ("straw_hat", "slate", None),
    ("kerchief", "slate", None),
    ("kerchief", "rust", "#5CB8A0"),
    ("kerchief", "cream", "#4F86D9"),
    ("kerchief", "lilac", "#E56FA5"),
    ("shawl", "brown", None),
    ("shawl", "olive", "#D9A441"),
    ("shawl", "slate", "#8A6BB8"),
)


class Look:
    """
    :param model: name of its geometry; those with the same one only differ in their colours
    :param shapes: all of it
    :param paints: colour of each tile that has none of its own
    :param java: its items on Java, with the colours of each
    :param kind: whose movement it has, see ``KINDS``
    """

    def __init__(self, model: str, shapes: list, paints: dict, java: list, kind: str = "duck") -> None:
        self.model, self.shapes, self.paints, self.java, self.kind = model, shapes, paints, java, kind


def dressed(outfit: str, feathers: str, cloth: str | None) -> Look:
    plumage = PLUMAGE[FEATHERS[feathers]]
    clothes = [cloth or OUTFIT_COLORS[outfit]] if outfit in OUTFIT_COLORS else []
    shapes = OUTFITS[outfit]()
    return Look(
        outfit,
        duck() + curl() + shapes,
        painted(duck() + curl(), plumage) | painted(shapes, clothes),
        [("body", plumage), (f"outfit/{outfit}", clothes)],
    )


def painted(shapes: list, colors) -> dict:
    return {shape.tile: colors[ATLAS.tint(shape.tile)] for shape in shapes if ATLAS.tint(shape.tile) is not None}


def name_of(outfit: str, feathers: str, cloth: str | None) -> str:
    """As in DuckLook of the plugin."""
    return f"{outfit}_{feathers}" + (f"_{cloth.lstrip('#').lower()}" if cloth else "")


# The frames of each; what they do and when is the same
KINDS = {"duck": FRAMES, "chick": CHICK_FRAMES}
LOOKS = {
    "fridolin": Look("fridolin", fridolin(), painted(fridolin(), FRIDOLIN), [("fridolin", FRIDOLIN)]),
    "zahnrad": Look("zahnrad", zahnrad(), painted(zahnrad(), ZAHNRAD), [("zahnrad", ZAHNRAD)]),
    **{name_of(*each): dressed(*each) for each in DRESSED},
    **{f"chick_{down}": Look("chick", chick(), painted(chick(), colors), [("chick", colors)], "chick") for down, colors in DOWN.items()},
}

# endregion
# region Movement

# What the plugin tells (DuckAnimation.Activity), and between two of them (degrees)
STAND, WALK, SWIM, QUACK, SIT = range(5)
STEP = 10

# As in DuckAnimation of the plugin: seconds of a frame and of a wave, and how the body sways (degrees and blocks)
FRAME, WAVE = 0.2, 0.4
LEAN, STEP_LIFT = 5, 0.04
WAVE_TILT, WAVE_LIFT = 3, 0.03


def towards(name: str, goal: str, speed: float) -> str:
    """On Java the body gets there within a frame, too."""
    way = f"{round(speed, 3)} * q.delta_time"
    return f"v.{name} = (v.{name} ?? 0.0) + math.clamp({goal} - (v.{name} ?? 0.0), -{way}, {way});"


def variables() -> list:
    return [
        # In a hand there is nothing to see
        "v.head = c.item_slot == 'head' && !c.is_first_person;",
        # Only the two digits for Z. An armor stand of the game has 1 degree there
        f"v.act = v.head ? math.floor(math.mod(q.skin_id, 100.0) / {STEP}.0) : 0.0;",
        "v.since = (v.last_act ?? v.act) == v.act ? (v.since ?? 0.0) + q.delta_time : 0.0;",
        "v.last_act = v.act;",
        f"v.step = math.floor(v.since / {FRAME});",
        f"v.is_up = math.mod(math.floor(v.since / {WAVE}), 2.0) == 0.0;",
        # Two quacks: 7, 8, 7, 0, 7, 8
        "v.quack = v.step > 5.0 || v.step == 3.0 ? 0.0 : (v.step == 1.0 || v.step == 5.0 ? 8.0 : 7.0);",
        f"v.rest = v.act == {SIT}.0 ? 9.0 : (v.act == {QUACK}.0 ? v.quack : 0.0);",
        f"v.frame = v.act == {WALK}.0 ? 1.0 + math.mod(v.step, 4.0) : (v.act == {SWIM}.0 ? (v.is_up ? 5.0 : 6.0) : v.rest);",
        towards("roll", f"(v.frame == 1.0 ? {LEAN}.0 : (v.frame == 3.0 ? -{LEAN}.0 : 0.0))", LEAN / FRAME),
        towards("pitch", f"(v.frame == 5.0 ? {WAVE_TILT}.0 : (v.frame == 6.0 ? -{WAVE_TILT}.0 : 0.0))", 2 * WAVE_TILT / FRAME),
        towards("lift", f"(v.frame == 2.0 || v.frame == 4.0 ? {STEP_LIFT} : (v.frame == 5.0 ? {WAVE_LIFT} : 0.0))", STEP_LIFT / FRAME),
    ]


def bone(name: str) -> str:
    """Not as the game calls those of an armor stand."""
    return f"duck_{name}"


ROOT_BONE = "duck"
BINDING = "c.item_slot == 'head' ? 'head' : q.item_slot_to_bone_name(c.item_slot)"


def hinges(frames: tuple) -> dict:
    """Bone to what it turns around."""
    found = {}
    for frame in frames:
        for name, (hinge, _, _) in frame.turns.items():
            if found.setdefault(name, hinge) != hinge:
                raise ValueError(f"{name} turns around two hinges")
    return found


def numbers(values) -> list:
    return [round(value, 4) + 0.0 for value in values]


def pose(frame) -> dict:
    """Where the bones are in a frame. +X of Java is -X in the files, so turns around X and Y are the other way round."""
    bones = {}
    for name, (x, y, z) in frame.moves.items():
        bones.setdefault(bone(name), {})["position"] = numbers((-x, y, z))
    for name, (_, axis, angle) in frame.turns.items():
        bones.setdefault(bone(name), {})["rotation"] = numbers((angle if axis == "z" else -angle) if axis == each else 0 for each in "xyz")
    return bones


def sway() -> dict:
    return {ROOT_BONE: {"position": [0, f"v.lift * 16.0 + {BEDROCK_Y_OFFSET}", 0], "rotation": ["v.pitch", 0, "-v.roll"]}}


def seen() -> list:
    """Only in some frames: the lids, the inside of the bill, and no legs on who sits."""
    names = sorted({shape.bone for shape in duck()})
    rules = [{"*": "v.head"}]
    for name in names:
        shown = [index for index, frame in enumerate(FRAMES) if base(name) in frame.shown]
        hidden = [index for index, frame in enumerate(FRAMES) if base(name) in frame.hidden]
        if base(name) in SELDOM:
            rules.append({bone(name): f"v.head && ({' || '.join(f'v.frame == {index}.0' for index in shown)})"})
        elif hidden:
            rules.append({bone(name): f"v.head && {' && '.join(f'v.frame != {index}.0' for index in hidden)}"})
    return rules


# endregion
# region Model


def cube(atlas: Atlas, shape: Shape) -> dict:
    low, high = shape.low, shape.high
    wide, tall, deep = (high[i] - low[i] for i in range(3))
    sizes = {"north": (wide, tall), "south": (wide, tall), "east": (deep, tall), "west": (deep, tall), "up": (wide, deep), "down": (wide, deep)}
    made = {"origin": numbers((-high[0], low[1], low[2])), "size": numbers((wide, tall, deep))}
    if shape.angle:
        x, y, z = shape.origin
        made["pivot"] = numbers((-x, y, z))
        made["rotation"] = numbers((shape.angle if shape.axis == "z" else -shape.angle) if shape.axis == axis else 0 for axis in "xyz")
    made["uv"] = {}
    for side in SIDES:
        left, top, right, bottom = (value * atlas.size / 16 for value in atlas.face(shape.tile, *sizes[side])["uv"])
        if side in ("up", "down"):
            # Lying pictures count from the other end than in Java
            left, top, right, bottom = right, bottom, left, top
        made["uv"][side] = {"uv": numbers((left, top)), "uv_size": numbers((right - left, bottom - top))}
    return made


def used(atlas: Atlas, shapes: list) -> Atlas:
    """Only the tiles that are needed."""
    tiles = {shape.tile for shape in shapes}
    return Atlas(atlas.name, {name: entry for name, entry in atlas.tiles.items() if name in tiles})


def texture(atlas: Atlas, paints: dict, alpha: int = 255) -> list:
    """What Java paints when it draws is in the picture here."""
    rows = [[(*pixel[:3], alpha if pixel[3] else 0) for pixel in row] for row in atlas.pixels()]
    for tile, color in paints.items():
        (left, top), paint = atlas.corner(tile), rgb(color)
        for row in rows[top : top + atlas.TILE]:
            for x in range(left, left + atlas.TILE):
                row[x] = (*(round(value * part / 255) for value, part in zip(row[x], paint)), row[x][3])
    return rows


def bones(atlas: Atlas, shapes: list, frames: tuple) -> list:
    """Parents first."""
    turning, result, done = hinges(frames), [{"name": ROOT_BONE, "binding": BINDING, "pivot": [0, 0, 0]}], set()

    def add(name: str) -> None:
        if name in done:
            return
        done.add(name)
        parent = PARENTS.get(base(name))
        if parent:
            add(parent)
        x, y, z = turning.get(name, (0, 0, 0))
        cubes = [cube(atlas, shape) for shape in shapes if shape.bone == name]
        result.append({"name": bone(name), "parent": bone(parent) if parent else ROOT_BONE, "pivot": numbers((-x, y, z)), "cubes": cubes})

    for shape in shapes:
        add(shape.bone)
    return result


def write_geometry(name: str, atlas: Atlas, parts: list, bounds: tuple) -> None:
    """:param bounds: width, height and middle (blocks): outside of it the game draws nothing"""
    description = {
        "identifier": f"geometry.cyberente.{name}",
        "texture_width": atlas.size,
        "texture_height": atlas.size,
        "visible_bounds_width": bounds[0],
        "visible_bounds_height": bounds[1],
        "visible_bounds_offset": [0, bounds[2], 0],
    }
    write_json(
        BEDROCK / f"models/entity/geometry.cyberente.{name}.geo.json",
        {"format_version": "1.16.0", "minecraft:geometry": [{"description": description, "bones": parts}]},
    )


def write_attachable(name: str, picture: str, model: str, material: str, scripts: dict, animations: dict, controller: str) -> None:
    write_json(
        BEDROCK / f"attachables/cyberente.{name}.json",
        {
            "format_version": "1.10.0",
            "minecraft:attachable": {
                "description": {
                    "identifier": f"cyberente:{name}",
                    "materials": {"default": material, "enchanted": "entity_alphatest_glint"},
                    "textures": {"default": picture, "enchanted": "textures/misc/enchanted_item_glint"},
                    "geometry": {"default": f"geometry.cyberente.{model}"},
                    "scripts": scripts,
                    "animations": animations,
                    "render_controllers": [f"controller.render.cyberente.{controller}"],
                }
            },
        },
    )


def write_controller(name: str, visibility: list) -> None:
    controller = {
        "geometry": "Geometry.default",
        "materials": [{"*": "Material.default"}],
        "textures": ["Texture.default"],
        "part_visibility": visibility,
    }
    write_json(
        BEDROCK / f"render_controllers/cyberente.{name}.render_controllers.json",
        {"format_version": "1.10.0", "render_controllers": {f"controller.render.cyberente.{name}": controller}},
    )


# endregion
# region Ducks


def frame_name(index: int) -> str:
    return f"frame_{index}"


def write_ducks() -> None:
    moving = [index for index, frame in enumerate(FRAMES) if frame.moves or frame.turns]
    shorts = ["sway", *map(frame_name, moving)]
    for kind, frames in KINDS.items():
        animations = {"sway": sway(), **{frame_name(index): pose(frames[index]) for index in moving}}
        write_json(
            BEDROCK / f"animations/cyberente.{kind}.animation.json",
            {
                "format_version": "1.8.0",
                "animations": {f"animation.cyberente.{kind}.{name}": {"loop": True, "bones": parts} for name, parts in animations.items()},
            },
        )
    write_controller("duck", seen())
    scripts = {
        "pre_animation": variables(),
        "animate": ["sway", *({frame_name(index): f"v.frame == {index}.0"} for index in moving)],
    }
    models = {}
    for name, look in LOOKS.items():
        atlas = used(ATLAS, look.shapes)
        if look.model not in models:
            models[look.model] = atlas
            write_geometry(f"duck_{look.model}", atlas, bones(atlas, look.shapes, KINDS[look.kind]), (3, 3, 1))
        write_png(BEDROCK / f"textures/entity/duck/{name}.png", texture(atlas, look.paints))
        write_attachable(
            f"duck_{name}",
            f"textures/entity/duck/{name}",
            f"duck_{look.model}",
            "entity_alphatest_one_sided",
            scripts,
            {short: f"animation.cyberente.{look.kind}.{short}" for short in shorts},
            "duck",
        )
        write_json(ITEMS / f"duck/bedrock/{name}.json", java_item(look))


def java_item(look: Look) -> dict:
    """Nobody gets it on Java, but every item that Geyser knows has to be there. It stands."""

    def part(name: str, colors) -> dict:
        tints = [{"type": "minecraft:constant", "value": int(color.lstrip("#"), 16) - (1 << 24)} for color in colors]
        return {"type": "minecraft:model", "model": f"cyberente:item/duck/{name}_0"} | ({"tints": tints} if tints else {})

    parts = [part(*each) for each in look.java]
    return {"model": parts[0] if len(parts) == 1 else {"type": "minecraft:composite", "models": parts}}


# endregion
# region Signs

# As in DuckBody of the plugin (blocks)
MARKER_HEIGHT, MARKER_SIZE = 2.7, 0.6
# On Java it turns to whoever looks. An attachable does not know where that is, so it turns all the time (degrees per second)
MARKER_TURN = 60
# Material entity_emissive_alpha: the less opaque, the more it glows by itself. On Java it is as bright as by day
MARKER_MATERIAL, MARKER_ALPHA = "entity_emissive_alpha", 60


def write_markers() -> None:
    turning = {
        "town_marker": {
            "position": [0, MARKER_HEIGHT * 16 + BEDROCK_Y_OFFSET, 0],
            "rotation": [0, f"math.mod(q.life_time * {MARKER_TURN}.0, 360.0)", 0],
            "scale": MARKER_SIZE,
        }
    }
    write_json(
        BEDROCK / "animations/cyberente.town_marker.animation.json",
        {"format_version": "1.8.0", "animations": {"animation.cyberente.town_marker.turn": {"loop": True, "bones": turning}}},
    )
    write_controller("town_marker", [{"*": "v.head"}])
    for name in MARKERS:
        shapes = marker(name)
        atlas = used(TOWN_ATLAS, shapes)
        parts = [
            {"name": "town_marker", "binding": BINDING, "pivot": [0, 0, 0], "cubes": [cube(atlas, shape) for shape in shapes]},
        ]
        write_geometry(f"town_marker_{name}", atlas, parts, (2, 4, 2))
        write_png(BEDROCK / f"textures/entity/town_marker/{name}.png", texture(atlas, {}, MARKER_ALPHA))
        write_png(BEDROCK / f"textures/item/town_marker/{name}.png", marker_picture(name))
        write_attachable(
            f"town_marker_{name}",
            f"textures/entity/town_marker/{name}",
            f"town_marker_{name}",
            MARKER_MATERIAL,
            {"pre_animation": ["v.head = c.item_slot == 'head' && !c.is_first_person;"], "animate": ["turn"]},
            {"turn": "animation.cyberente.town_marker.turn"},
            "town_marker",
        )


# endregion


def clear() -> None:
    """What an earlier run has written, if somebody has other clothes now."""
    for folder in ("duck", "town_marker"):
        for kind in ("entity", "item"):
            shutil.rmtree(BEDROCK / f"textures/{kind}/{folder}", ignore_errors=True)
        for path in (*BEDROCK.glob(f"attachables/cyberente.{folder}_*.json"), *BEDROCK.glob(f"models/entity/geometry.cyberente.{folder}_*.json")):
            path.unlink()


def update_lists() -> None:
    pictures = {f"duck_{name}": f"duck/{name}" for name in LOOKS} | {f"town_marker_{name}": f"town_marker/{name}" for name in MARKERS}
    models = {f"duck_{name}": f"duck/bedrock/{name}" for name in LOOKS} | {f"town_marker_{name}": f"town/marker/{name}" for name in MARKERS}

    def is_ours(name: str, sign: str) -> bool:
        return name.startswith((f"cyberente{sign}duck_", f"cyberente{sign}town_marker_"))

    path = BEDROCK / "textures/item_texture.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["texture_data"] = {name: entry for name, entry in data["texture_data"].items() if not is_ours(name, ".")}
    for name, picture in pictures.items():
        # Nobody ever has a duck in the inventory; a marker also says in windows what something is
        folder = "item" if picture.startswith("town_marker/") else "entity"
        data["texture_data"][f"cyberente.{name}"] = {"textures": f"textures/{folder}/{picture}"}
    write_json(path, data)
    path = ROOT / "geysermc/geyser_mappings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["items"][ITEM] = [entry for entry in data["items"][ITEM] if not is_ours(entry["bedrock_identifier"], ":")] + [
        {"bedrock_identifier": f"cyberente:{name}", "model": f"cyberente:{model}", "type": "definition", "bedrock_options": {"allow_offhand": False}}
        for name, model in models.items()
    ]
    write_json(path, data)


def generate() -> None:
    clear()
    write_ducks()
    write_markers()
    update_lists()
