#!/usr/bin/env python3
"""
Erzeugt die Autos (klassisch, Sportwagen, Limousine, Kleinwagen, Bus, Raumauto, Kampfauto) und Boote (Rennboot,
Motorboot, Fischerboot) in je 12 Farben für Java und Bedrock.

Grundform und Sitzplätze stehen in ``scripts/car_models.json``, einer Kopie von
``src/main/resources/storage/vehicle-models.json`` aus CyberEnte-Space: Spieler ohne Pack sehen das Auto dort aus
Block-Displays. ``car_design.py`` macht daraus die genauen Modelle, ``car_textures.py`` malt die Texturen,
``car_render.py`` zeichnet Icons und Vorschau.

Java-Spieler mit Pack sehen ein Item-Display mit dem Item-Modell ``cyberente:<name>``. Bedrock kennt keine
Display-Entities, deshalb trägt ein unsichtbarer Rüstungsständer dasselbe Item (Basis-Item ``minecraft:paper``) auf dem
Kopf. Geyser bildet es auf ein Bedrock-Item mit Attachable (3D-Modell) ab. ``<name>`` ist ``car_<farbe>`` für das
klassische Auto und ``car_<modell>_<farbe>`` für die anderen.

Das Auto im Inventar ist ein anderes Item: Basis ``minecraft:flow_banner_pattern`` mit dem Modell ``minecraft:minecart``
und dem Namen des Autos in ``custom_model_data``. Ohne Pack sieht man eine Lore, das Pack zeigt das Auto.

Erzeugt bzw. aktualisiert:

- java/assets/cyberente/items/<name>.json                 Item-Definitionen der Autos in der Welt
- java/assets/minecraft/items/minecart.json               Lore, oder das Auto aus custom_model_data
- java/assets/minecraft/items/air.json                    nichts, oder ein Teil des Panzerturms aus custom_model_data
- java/assets/cyberente/models/item/car/*.json            Basismodell pro Modell + eins pro Farbe, Stufen des Mauls
- java/assets/cyberente/textures/item/car/*.png           eine Textur pro Material und Lackfarbe
- bedrock/models/entity/geometry.cyberente.car*.geo.json  Geometrie pro Modell
- bedrock/animations/cyberente.car.animation.json         Lage auf dem Kopf / ausblenden
- bedrock/attachables/cyberente.<name>.json               ein Attachable pro Modell und Farbe
- bedrock/render_controllers/cyberente.car.render_controllers.json
                                                          Glas halbtransparent, Rest deckend
- bedrock/textures/entity/car/lights.png                  Lichtkegel, Schein und Rauch (bedrock_car_lights.py)
- bedrock/textures/entity/car/car_<farbe>.png             Textur-Atlas (32×32 pro Material, alle Modelle)
- bedrock/textures/item/car/<name>.png                    Inventar-Icon
- bedrock/textures/item_texture.json                      Icon-Einträge cyberente.car_*
- geysermc/geyser_mappings.json                           Einträge unter minecraft:paper und
                                                          minecraft:flow_banner_pattern

Neues oder geändertes Modell: zuerst im Plugin ändern, Datei hierher kopieren, dann erzeugen.
Aufruf aus dem Repo-Hauptordner: ``python3 scripts/generate_car.py && pnpm format``.
Keine Abhängigkeiten außer der Standardbibliothek.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import bedrock_car_lights  # noqa: E402
import bedrock_lights  # noqa: E402
import bedrock_turret  # noqa: E402
from car_design import design, pipes  # noqa: E402
from car_render import cuboid, render, shrink, write_png  # noqa: E402
from car_textures import FIXED_COLORS, MATERIALS, TILE, tile  # noqa: E402

# Farben wie die Betonblöcke, aus denen das Auto ohne Pack besteht (CarColors im Plugin).
COLORS = {
    "red": (0x8E, 0x20, 0x20),
    "blue": (0x2C, 0x2E, 0x8F),
    "light_blue": (0x23, 0x89, 0xC6),
    "green": (0x49, 0x5B, 0x24),
    "yellow": (0xF0, 0xAF, 0x15),
    "orange": (0xE0, 0x61, 0x00),
    "purple": (0x64, 0x20, 0x9C),
    "pink": (0xD5, 0x65, 0x8E),
    "black": (0x10, 0x12, 0x16),
    "white": (0xCF, 0xD5, 0xD6),
    "gray": (0x36, 0x39, 0x3D),
    "cyan": (0x15, 0x77, 0x88),
    "brown": (0x60, 0x3B, 0x1F),
    "light_gray": (0x7D, 0x7D, 0x73),
    "lime": (0x5E, 0xA8, 0x18),
    "magenta": (0xA9, 0x30, 0x9F),
}

# Grundform aus dem Plugin, +Z ist vorne, +X links, Y = 0 ist der Boden unter der Mitte des Autos.
_MODEL_DATA = json.loads((ROOT / "scripts/car_models.json").read_text(encoding="utf-8"))
MODELS = {model: design(model, data) for model, data in _MODEL_DATA.items()}
# Fahrerplatz (x, z): Dort ist der Sitz, auf dem der Rüstungsständer mitfährt. Auf Bedrock wird das
# Modell deshalb um den Fahrerplatz verschoben. Java-Modelle bleiben mittig, dort verschiebt sie das Plugin
# (CarModel#packTransformation).
DRIVERS = {model: tuple(data["driver"]) for model, data in _MODEL_DATA.items()}
# Das klassische Auto behält die Namen von vor 3.0.6 (cyberente:car_<farbe>, geometry.cyberente.car).
DEFAULT_MODEL = "classic"

def base_name(model: str) -> str:
    """car (klassisch) bzw. car_<modell>: Java-Basismodell und Bedrock-Geometrie."""
    return "car" if model == DEFAULT_MODEL else f"car_{model}"


def item_name(model: str, color: str) -> str:
    """car_<farbe> (klassisch) bzw. car_<modell>_<farbe>, wie CarModel.itemModel im Plugin."""
    return f"{base_name(model)}_{color}"


# Seite des Autos → Seite des Quaders. Das Auto schaut im Modell nach Norden (-Z), links ist Westen: auf Java bei -X.
# Bedrock-Geometrien sind gespiegelt, links ist dort +X (wie der linke Arm des Spielers). Die Seite beim größten X heißt
# dort aber auch "west", so wie in den Modellen von Minecraft.
JAVA_SIDES = {"left": "west", "right": "east", "top": "up", "bottom": "down", "front": "north", "back": "south"}

# Icons: Pixel pro Block vor dem Verkleinern auf ein Viertel; Kampfauto, Panzerwagen und Boote sind größer
ICON_SCALE = 36
ICON_SCALES = {"battle": 32, "armored": 31, "motorboat": 31, "fishingboat": 28}

# Bedrock: ein Atlas 128×128 mit 16 Kacheln
ATLAS_COLUMNS = 4
ATLAS_SIZE = ATLAS_COLUMNS * TILE

# Java-Elemente dürfen nur von -16 bis 32 reichen, die Autos sind bis zu 4 Blöcke lang: das Java-Modell
# ist halb so groß und wird in den Display-Einstellungen wieder vergrößert.
JAVA_SCALE = 8.0  # Pixel pro Block im Java-Modell (16 = Originalgröße)

# Das Maul des Kampfautos: So weit schießt es vor (Blöcke), um diese Punkte (y, z) klappen die Kiefer (CarModel im Plugin).
MOUTH_REACH = 0.7
JAW_PIVOTS = {"upper": (0.61, 1.68), "lower": (0.3, 1.68)}
# Winkel der Kiefer: zu, halb offen, weit offen. Feinere gibt es in Java-Modellen älterer Versionen nicht.
SHUT = {}
HALF_OPEN = {"upper": -22.5}
WIDE_OPEN = {"upper": -45, "lower": 22.5}
# Bilder des Mauls: (Zahl in custom_model_data, wie weit draußen, Winkel). Die Zahlen schickt BiteAnimation im Plugin.
# Bis 0,2 reißt es auf und schießt vor, darüber ist es zu und die Zahl sagt, wie weit es draußen ist; 0,95 = kaut.
MOUTH_STAGES = (
    (0.0, 0.0, SHUT),
    (0.05, -0.05, HALF_OPEN),
    (0.1, -0.1, WIDE_OPEN),
    (0.2, 0.43, WIDE_OPEN),
    (0.29, 0.29, SHUT),
    (0.43, 0.43, SHUT),
    (0.57, 0.57, SHUT),
    (0.71, 0.71, SHUT),
    (0.86, 0.86, SHUT),
    (0.95, 1.0, HALF_OPEN),
    (1.0, 1.0, SHUT),
)

# Der Turm des Panzerwagens: "base" dreht sich, "gun" (die Kanone) geht dazu hoch und runter. So heißen die Teile in den
# Namen der Modelle (CarModel.TurretPart im Plugin). Die Kanone hat keinen Lack, es gibt sie nur einmal.
TURRET_MODELS = {"base": "turret", "gun": "gun"}
# Ab dieser Zahl in custom_model_data zeichnet das Plugin den Turm selbst (PackTurret schickt 1), das Auto lässt ihn weg.
TURRET_APART = 0.5
# Zeigt nichts; auch die Mod kann es lesen, anders als "minecraft:empty"
NOTHING = {"type": "minecraft:model", "model": "minecraft:item/air"}

# Bedrock: Ursprung der Geometrie sind die Füße des Rüstungsständers (Marker). Der Ständer fährt
# als Passagier des Sitz-Schweins mit. Geyser setzt ihn auf Hitbox-Höhe des Baby-Schweins × 0,75
# = 0,45 × 0,75 = 0,3375 Blöcke über den Boden (EntityUtils.updateMountOffset; das SCALE-Attribut
# des Sitzes ändert dort nur die gezeichnete Größe, Marker haben keinen eigenen Versatz). Das
# Modell wird um so viel nach unten verschoben. Auf Java wären es 0,634 Blöcke, Java-Spieler sehen
# den Ständer aber nicht. Sitzt das Auto auf Bedrock zu hoch oder zu tief, nur diesen Wert anpassen
# und neu erzeugen.
BEDROCK_Y_OFFSET = -5.4  # Pixel
# Eigene Knochen für das Maul. Auf Bedrock bleibt es zu: Das Attachable erfährt nicht, wann der Server zubeißt.
MOUTH_BONES = {"frame": "car_mouth", "upper": "car_jaw_upper", "lower": "car_jaw_lower"}
BEDROCK_LIGHT_TEXTURE = "textures/entity/car/lights"


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=4, ensure_ascii=False) + "\n", encoding="utf-8")


def r(value: float) -> float:
    return round(value, 4)


def face_uv(part, side: str) -> tuple:
    """
    Ausschnitt der Kachel für eine Seite, 0 bis 1: Muster und Lack behalten ihre Größe (eine Kachel = 2 Blöcke), Lichter,
    Felgen und Kennzeichen füllen die ganze Fläche.
    """
    if part.role not in ("body", "black", "white", "trim", "seat", "grille", "solar", "warning", "mouth"):
        return (0, 0, 1, 1)
    size_x, size_y, size_z = part.size
    wide = {"front": size_x, "back": size_x, "top": size_x, "bottom": size_x}.get(side, size_z)
    high = {"top": size_z, "bottom": size_z}.get(side, size_y)
    if part.role in ("grille", "solar", "warning", "mouth"):
        return (0, 0, clamp(wide), clamp(high))
    if part.role == "body" and side == "top":
        return (0, 0.25, clamp(wide / 2), 0.4)
    # Seiten: der ganze Verlauf von oben nach unten
    return (0, 0, clamp(wide / 2), 1)


def clamp(value: float) -> float:
    """Mindestens zwei Pixel der Kachel, höchstens alle, auf ganze Pixel."""
    return max(2, min(TILE, round(value * TILE))) / TILE


def sides(part) -> tuple:
    return part.faces or tuple(JAVA_SIDES)


# ---------------------------------------------------------------- Java


DISPLAY = {
    "gui": {"rotation": [25, 215, 0], "translation": [0, -1, 0], "scale": [0.62, 0.62, 0.62]},
    "ground": {"translation": [0, 2, 0], "scale": [0.5, 0.5, 0.5]},
    "fixed": {"scale": [2, 2, 2]},
    "head": {"scale": [2, 2, 2]},
    "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.4, 0.4, 0.4]},
    "thirdperson_lefthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.4, 0.4, 0.4]},
    "firstperson_righthand": {"rotation": [0, 45, 0], "scale": [0.4, 0.4, 0.4]},
    "firstperson_lefthand": {"rotation": [0, 225, 0], "scale": [0.4, 0.4, 0.4]},
}


def java_models() -> None:
    folder = ROOT / "java/assets/cyberente"
    for model, parts in MODELS.items():
        base_model = base_name(model)
        java_model(base_model, [part for part in parts if not part.mouth and not part.turret])
        mouth = [part for part in parts if part.mouth]
        if mouth:
            for stage, (_, reach, jaws) in enumerate(MOUTH_STAGES):
                java_model(f"{base_model}_mouth_{stage}", mouth, reach * MOUTH_REACH, jaws)
        if has_turret(model):
            for kind, name in TURRET_MODELS.items():
                java_model(f"{base_model}_{name}", [part for part in parts if part.turret == kind])
            for color in COLORS:
                java_painted(f"{base_model}_{TURRET_MODELS['base']}", color)
        for color in COLORS:
            java_painted(base_model, color)
            write_json(folder / f"items/{item_name(model, color)}.json", {"model": java_item(model, color)})
    java_held_item()
    java_turret_item()


def java_painted(name: str, color: str) -> None:
    """Ein Modell mit dem Lack einer Farbe."""
    write_json(
        ROOT / f"java/assets/cyberente/models/item/car/{name}_{color}.json",
        {"parent": f"cyberente:item/car/{name}", "textures": {"body": f"cyberente:item/car/body_{color}"}},
    )


def has_turret(model: str) -> bool:
    return any(part.turret for part in MODELS[model])


def java_element(part, reach: float, jaws: dict) -> dict:
    x, y, z = part.center
    half_x, half_y, half_z = (size / 2 for size in part.size)
    # Vorne zeigt nach Norden (-Z), links nach Westen (-X); das Modell ist um (8, 0, 8) zentriert.
    center = (8 - x * JAVA_SCALE, y * JAVA_SCALE, 8 - (z + reach) * JAVA_SCALE)
    half = (half_x * JAVA_SCALE, half_y * JAVA_SCALE, half_z * JAVA_SCALE)
    element = {
        "from": [r(c - h) for c, h in zip(center, half)],
        "to": [r(c + h) for c, h in zip(center, half)],
    }
    if min(element["from"]) < -16 or max(element["to"]) > 32:
        raise ValueError(f"Zu groß für ein Java-Modell: {part}")
    if part.angle:
        # Die X-Achse des Modells zeigt nach rechts statt nach links: andersherum drehen
        element["rotation"] = {"origin": [r(c) for c in center], "axis": "x", "angle": -part.angle}
    elif part.mouth in jaws:
        y, z = JAW_PIVOTS[part.mouth]
        pivot = (8, y * JAVA_SCALE, 8 - (z + reach) * JAVA_SCALE)
        element["rotation"] = {"origin": [r(c) for c in pivot], "axis": "x", "angle": -jaws[part.mouth]}
    if part.role == "headlight":
        element["light_emission"] = 12
    element["faces"] = {
        JAVA_SIDES[side]: {"uv": [r(value * 16) for value in face_uv(part, side)], "texture": f"#{part.role}"}
        for side in sides(part)
    }
    return element


def java_model(name: str, parts, reach: float = 0, jaws: dict = SHUT) -> None:
    used = [material for material in FIXED_COLORS if any(part.role == material for part in parts)]
    model = {
        "textures": {
            **{material: f"cyberente:item/car/{material}" for material in used},
            "particle": "cyberente:item/car/trim",
        },
        "elements": [java_element(part, reach, jaws) for part in parts],
        "display": DISPLAY,
    }
    write_json(ROOT / f"java/assets/cyberente/models/item/car/{name}.json", model)


def java_item(model: str, color: str) -> dict:
    """Item-Modell eines Autos; das Maul beißt mit der Zahl in custom_model_data, den Turm lässt sie weg."""
    body = {"type": "minecraft:model", "model": f"cyberente:item/car/{item_name(model, color)}"}
    if has_turret(model):
        turret = {
            "type": "minecraft:range_dispatch",
            "property": "minecraft:custom_model_data",
            "entries": [{"threshold": TURRET_APART, "model": NOTHING}],
            "fallback": {"type": "minecraft:composite", "models": list(java_turret(model, color).values())},
        }
        return {"type": "minecraft:composite", "models": [body, turret]}
    if not any(part.mouth for part in MODELS[model]):
        return body
    values = [value for value, _, _ in MOUTH_STAGES]
    mouth = {
        "type": "minecraft:range_dispatch",
        "property": "minecraft:custom_model_data",
        # Ab der Mitte zwischen zwei Zahlen: So stören Rundungsfehler nicht
        "entries": [
            {"threshold": r((values[stage - 1] + values[stage]) / 2), "model": java_mouth(model, stage)}
            for stage in range(1, len(values))
        ],
        "fallback": java_mouth(model, 0),
    }
    return {"type": "minecraft:composite", "models": [body, mouth]}


def java_mouth(model: str, stage: int) -> dict:
    return {"type": "minecraft:model", "model": f"cyberente:item/car/{base_name(model)}_mouth_{stage}"}


def java_turret(model: str, color: str) -> dict:
    """Die Teile des Turms: Name in custom_model_data → Modell. Sie liegen im Modell so wie am Auto."""
    names = (f"{base_name(model)}_{TURRET_MODELS['base']}_{color}", f"{base_name(model)}_{TURRET_MODELS['gun']}")
    return {f"cyberente:{name}": {"type": "minecraft:model", "model": f"cyberente:item/car/{name}"} for name in names}


def java_turret_item() -> None:
    """
    Der Turm in der Welt: Luft mit dem Namen des Teils in custom_model_data (PackTurret im Plugin). Mit einem Pack, das
    ihn nicht kennt, sieht man dort nichts statt eines schwarz-violetten Würfels.
    """
    parts = {}
    for model in filter(has_turret, MODELS):
        for color in COLORS:
            parts.update(java_turret(model, color))
    select = {
        "type": "minecraft:select",
        "property": "minecraft:custom_model_data",
        "cases": [{"when": name, "model": part} for name, part in parts.items()],
        "fallback": NOTHING,
    }
    write_json(ROOT / "java/assets/minecraft/items/air.json", {"model": select})


def java_held_item() -> None:
    """Das Auto im Inventar: Lore mit custom_model_data ``cyberente:<name>`` (CarItem im Plugin)."""
    cases = [
        {"when": f"cyberente:{item_name(model, color)}", "model": java_item(model, color)}
        for model in MODELS
        for color in COLORS
    ]
    select = {
        "type": "minecraft:select",
        "property": "minecraft:custom_model_data",
        "cases": cases,
        "fallback": {"type": "minecraft:model", "model": "minecraft:item/minecart"},
    }
    write_json(ROOT / "java/assets/minecraft/items/minecart.json", {"model": select})


def java_textures() -> None:
    folder = ROOT / "java/assets/cyberente/textures/item/car"
    for material in FIXED_COLORS:
        write_png(folder / f"{material}.png", tile(material))
    for color, rgb in COLORS.items():
        write_png(folder / f"body_{color}.png", tile("body", rgb))


# ---------------------------------------------------------------- Bedrock


def atlas_slot(material: str) -> tuple:
    row, column = divmod(MATERIALS.index(material), ATLAS_COLUMNS)
    return column * TILE, row * TILE


def bedrock_cube(part, driver) -> dict:
    # Vorne ist -Z, links +X
    center = ((part.center[0] - driver[0]) * 16, part.center[1] * 16, -(part.center[2] - driver[1]) * 16)
    size = [value * 16 for value in part.size]
    cube = {"origin": [r(c - s / 2) for c, s in zip(center, size)], "size": [r(s) for s in size]}
    if part.angle:
        cube["pivot"] = [r(c) for c in center]
        cube["rotation"] = [part.angle, 0, 0]
    slot_u, slot_v = atlas_slot(part.role)
    cube["uv"] = {}
    for side in sides(part):
        u0, v0, u1, v1 = (round(value * TILE) for value in face_uv(part, side))
        cube["uv"][JAVA_SIDES[side]] = {"uv": [slot_u + u0, slot_v + v0], "uv_size": [u1 - u0, v1 - v0]}
    return cube


def bedrock_geometry() -> None:
    for model, parts in MODELS.items():
        bedrock_model_geometry(model, parts)
    bedrock_shared()
    for model in MODELS:
        for color in COLORS:
            bedrock_attachable(model, color)


def is_lamp(part) -> bool:
    """Scheinwerfer und Rücklichter; die Rettungsringe der Boote haben dieselbe Farbe, hängen aber an der Seite."""
    return part.role == "headlight" or part.role == "taillight" and part.size[0] > part.size[2]


def bedrock_bone(part) -> str:
    if part.role == "glass":
        return "car_glass"
    if part.turret:
        return bedrock_turret.BONES[part.turret]
    return "car_lamps" if is_lamp(part) else MOUTH_BONES.get(part.mouth, "car_body")


def bedrock_model_geometry(model: str, parts) -> None:
    moving = (*MOUTH_BONES.values(), *bedrock_turret.BONES.values())
    bones = {"car_body": [], "car_lamps": [], **{bone: [] for bone in moving}, "car_glass": []}
    pivots = bedrock_turret.pivots(_MODEL_DATA[model]["turret"], DRIVERS[model]) if has_turret(model) else {}
    # Die Kanone dreht sich mit dem Turm
    parents = {bedrock_turret.BONES["gun"]: bedrock_turret.BONES["base"]}
    for part in parts:
        bones[bedrock_bone(part)].append(bedrock_cube(part, DRIVERS[model]))
    lamps = [part for part in parts if is_lamp(part)]
    lights = bedrock_car_lights.bones(
        [lamp for lamp in lamps if lamp.role == "headlight"],
        [lamp for lamp in lamps if lamp.role == "taillight"],
        pipes(parts),
        DRIVERS[model],
        _MODEL_DATA[model].get("kind") == "boat",
        ATLAS_SIZE,
    )
    geometry = {
        "format_version": "1.16.0",
        "minecraft:geometry": [
            {
                "description": {
                    "identifier": f"geometry.cyberente.{base_name(model)}",
                    "texture_width": ATLAS_SIZE,
                    "texture_height": ATLAS_SIZE,
                    **bedrock_car_lights.BOUNDS,
                },
                "bones": [
                    {
                        "name": "car",
                        "binding": "c.item_slot == 'head' ? 'head' : q.item_slot_to_bone_name(c.item_slot)",
                        "pivot": [0, 0, 0],
                    },
                    # Im Render-Controller wird car_glass halbtransparent
                    *(
                        {"name": bone, "parent": parents.get(bone, "car"), "pivot": pivots.get(bone, [0, 0, 0]), "cubes": cubes}
                        for bone, cubes in bones.items()
                        if cubes
                    ),
                    *lights,
                ],
            }
        ],
    }
    write_json(ROOT / f"bedrock/models/entity/geometry.cyberente.{base_name(model)}.geo.json", geometry)


def bedrock_shared() -> None:
    """Animation und Render-Controller: gleich für alle Modelle (Knochen car, car_body, car_glass)."""
    animations = {
        "format_version": "1.8.0",
        "animations": {
            # Auf dem Kopf des Rüstungsständers: in Originalgröße, Räder auf dem Boden
            "animation.cyberente.car.head": {
                "loop": True,
                "bones": {"car": {"position": [0, BEDROCK_Y_OFFSET, 0]}},
            },
            # In der Hand oder in der Ego-Perspektive: nicht zeigen (3 Blöcke lang)
            "animation.cyberente.car.hide": {
                "loop": True,
                "bones": {"car": {"scale": 0}},
            },
            "animation.cyberente.car.exhaust": bedrock_car_lights.exhaust_animation(),
            "animation.cyberente.car.turret": bedrock_turret.animation(),
        },
    }
    write_json(ROOT / "bedrock/animations/cyberente.car.animation.json", animations)

    controllers = bedrock_lights.render_controllers(
        "car", "car_glass", [*bedrock_car_lights.LIGHTS, *bedrock_car_lights.CLOUD_BONES]
    )
    write_json(ROOT / "bedrock/render_controllers/cyberente.car.render_controllers.json", controllers)
    write_png(ROOT / f"bedrock/{BEDROCK_LIGHT_TEXTURE}.png", bedrock_car_lights.texture())


def bedrock_attachable(model: str, color: str) -> None:
    name = item_name(model, color)
    turret = has_turret(model)
    attachable = {
        "format_version": "1.10.0",
        "minecraft:attachable": {
            "description": {
                "identifier": f"cyberente:{name}",
                "materials": {
                    "default": "entity_alphatest_one_sided",
                    "glass": "entity_alphablend",
                    "enchanted": "entity_alphatest_glint",
                },
                "textures": {
                    "default": f"textures/entity/car/car_{color}",
                    "light": BEDROCK_LIGHT_TEXTURE,
                    "enchanted": "textures/misc/enchanted_item_glint",
                },
                "geometry": {"default": f"geometry.cyberente.{base_name(model)}"},
                "scripts": {
                    "pre_animation": [
                        "v.head = c.item_slot == 'head' && !c.is_first_person;",
                        *bedrock_lights.state_variables(),
                        *(bedrock_turret.variables() if turret else []),
                    ],
                    "animate": [{"head": "v.head"}, {"exhaust": "v.driven"}, {"hide": "!v.head"}, *(["turret"] if turret else [])],
                },
                "animations": {
                    "head": "animation.cyberente.car.head",
                    "exhaust": "animation.cyberente.car.exhaust",
                    "hide": "animation.cyberente.car.hide",
                    **({"turret": "animation.cyberente.car.turret"} if turret else {}),
                },
                "render_controllers": ["controller.render.cyberente.car"],
            }
        },
    }
    write_json(ROOT / f"bedrock/attachables/cyberente.{name}.json", attachable)


def bedrock_textures() -> None:
    fixed = {material: tile(material) for material in FIXED_COLORS}
    for color, rgb in COLORS.items():
        tiles = dict(fixed, body=tile("body", rgb))
        pixels = [[(0, 0, 0, 0)] * ATLAS_SIZE for _ in range(ATLAS_SIZE)]
        for material in MATERIALS:
            u, v = atlas_slot(material)
            for y, row in enumerate(tiles[material]):
                pixels[v + y][u : u + TILE] = row
        write_png(ROOT / f"bedrock/textures/entity/car/car_{color}.png", pixels)
        for model, parts in MODELS.items():
            write_png(ROOT / f"bedrock/textures/item/car/{item_name(model, color)}.png", icon(parts, tiles, ICON_SCALES.get(model, ICON_SCALE)))


def icon(parts, tiles, scale: float) -> list:
    """Das Auto schräg von vorne, 32×32."""
    quads = []
    for part in parts:
        x, y, z = part.center
        center = (-x, y, -z)
        low, high = ([c + sign * s / 2 for c, s in zip(center, part.size)] for sign in (-1, 1))
        image = tiles[part.role]
        faces = {JAVA_SIDES[side]: (*(value * TILE for value in face_uv(part, side)), image) for side in sides(part)}
        quads += cuboid(low, high, faces, center, 0, -part.angle)
    middle = [(min(c) + max(c)) / 2 for c in zip(*(point for quad in quads for point in quad[0]))]
    return shrink(render(quads, 128, 128, scale, center=middle), 4)


def item_texture_json() -> None:
    path = ROOT / "bedrock/textures/item_texture.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    textures = {}
    for model in MODELS:
        for color in COLORS:
            name = item_name(model, color)
            textures[f"cyberente.{name}"] = {"textures": f"textures/item/car/{name}"}
            # Das Auto im Inventar hat dasselbe Icon
            textures[f"cyberente.held_{name}"] = {"textures": f"textures/item/car/{name}"}
    data["texture_data"] = dict(in_place(data["texture_data"].items(), textures.items(), lambda entry: entry[0] in textures))
    write_json(path, data)


def in_place(before, made, is_old) -> list:
    """Die neuen Einträge dort, wo die alten zuerst standen: So ändert sich in der Datei sonst nichts."""
    before = list(before)
    first = next((index for index, entry in enumerate(before) if is_old(entry)), len(before))
    return [*before[:first], *made, *(entry for entry in before[first:] if not is_old(entry))]


def geyser_mappings() -> None:
    path = ROOT / "geysermc/geyser_mappings.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    paper = []
    held = []
    for model in MODELS:
        for color in COLORS:
            name = item_name(model, color)
            paper.append(
                {
                    "bedrock_identifier": f"cyberente:{name}",
                    "model": f"cyberente:{name}",
                    "type": "definition",
                    "bedrock_options": {"allow_offhand": False},
                }
            )
            held.append(
                {
                    "bedrock_identifier": f"cyberente:held_{name}",
                    "model": "minecraft:minecart",
                    "type": "definition",
                    "predicate": {"type": "match", "property": "custom_model_data", "value": f"cyberente:{name}"},
                    "bedrock_options": {"allow_offhand": True},
                }
            )
    data["items"]["minecraft:paper"] = in_place(
        data["items"].get("minecraft:paper", []), paper, lambda item: item.get("model", "").startswith("cyberente:car_")
    )
    data["items"]["minecraft:flow_banner_pattern"] = held
    write_json(path, data)


def remove_old() -> None:
    """Alte Dateien der Autos, damit nichts von früheren Modellen liegen bleibt."""
    for pattern in (
        "java/assets/cyberente/models/item/car/*.json",
        "java/assets/cyberente/items/car_*.json",
        "java/assets/cyberente/textures/item/car/*.png",
        "bedrock/textures/item/car/*.png",
        "bedrock/attachables/cyberente.car_*.json",
    ):
        for path in ROOT.glob(pattern):
            path.unlink()


if __name__ == "__main__":
    remove_old()
    java_models()
    java_textures()
    bedrock_geometry()
    bedrock_textures()
    item_texture_json()
    geyser_mappings()
    print(f"{len(MODELS)} Fahrzeuge in je {len(COLORS)} Farben erzeugt.")
