#!/usr/bin/env python3
"""
Zeichnet die Automodelle ohne Minecraft: Icons für ``generate_car.py`` und die Vorschau ``images/cars.png``.

Aufruf aus dem Repo-Hauptordner: ``python3 scripts/car_render.py [java|bedrock|turret] [Datei] [Farbe]``. ``java``
(Standard) liest die Item-Modelle aus ``java/``, ``bedrock`` die Geometrien aus ``bedrock/``: So sieht man, was wirklich
im Pack steht. ``turret`` zeichnet den Panzerwagen mit gedrehtem Turm. Nur Standardbibliothek.
"""

import json
import math
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from bedrock_car_lights import CLOUD_BONES, LIGHTS  # noqa: E402

# Seite → Ecken in Lesereihenfolge der Textur (oben links, oben rechts, unten rechts, unten links), je 0/1 pro Achse.
# Wie bei Minecraft-Quadern: Norden ist -Z, Osten +X.
CORNERS = {
    "north": ((1, 1, 0), (0, 1, 0), (0, 0, 0), (1, 0, 0)),
    "south": ((0, 1, 1), (1, 1, 1), (1, 0, 1), (0, 0, 1)),
    "west": ((0, 1, 0), (0, 1, 1), (0, 0, 1), (0, 0, 0)),
    "east": ((1, 1, 1), (1, 1, 0), (1, 0, 0), (1, 0, 1)),
    "up": ((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1)),
    "down": ((0, 0, 1), (1, 0, 1), (1, 0, 0), (0, 0, 0)),
}


def rotate(point, origin, axis: int, angle: float):
    if not angle:
        return point
    a, b = [(1, 2), (2, 0), (0, 1)][axis]
    sin, cos = math.sin(math.radians(angle)), math.cos(math.radians(angle))
    moved = [point[i] - origin[i] for i in range(3)]
    result = list(moved)
    result[a] = moved[a] * cos - moved[b] * sin
    result[b] = moved[a] * sin + moved[b] * cos
    return tuple(result[i] + origin[i] for i in range(3))


def cuboid(low, high, faces, origin=(0, 0, 0), axis=0, angle=0.0):
    """Flächen eines Quaders: (vier Ecken, vier Texturpunkte, Textur). ``faces``: Seite → (u0, v0, u1, v1, Textur)."""
    quads = []
    for face, (u0, v0, u1, v1, texture) in faces.items():
        points = [
            rotate(tuple((low, high)[c[i]][i] for i in range(3)), origin, axis, angle) for c in CORNERS[face]
        ]
        quads.append((points, ((u0, v0), (u1, v0), (u1, v1), (u0, v1)), texture))
    return quads


def subtract(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def render(quads, width: int, height: int, scale: float, yaw: float = 145, pitch: float = 24, center=(0, 1, 0)):
    """Zeilen von (r, g, b, a). Erst die deckenden Pixel, dann das Glas von hinten nach vorne."""
    color = [[(0, 0, 0, 0)] * width for _ in range(height)]
    depth = [[-1e9] * width for _ in range(height)]
    solid, clear = [], []
    for points, uvs, texture in quads:
        normal = cross(subtract(points[3], points[1]), subtract(points[2], points[0]))
        length = math.sqrt(sum(n * n for n in normal)) or 1
        normal = tuple(n / length for n in normal)
        view = [rotate(rotate(subtract(p, center), (0, 0, 0), 1, yaw), (0, 0, 0), 0, pitch) for p in points]
        turned = rotate(rotate(normal, (0, 0, 0), 1, yaw), (0, 0, 0), 0, pitch)
        see_through = texture[0][0][3] not in (0, 255)
        if turned[2] <= 0 and not see_through:
            continue
        light = 0.62 + 0.38 * max(0.0, normal[1]) + 0.16 * abs(normal[2]) + (0 if normal[1] > -0.5 else -0.15)
        screen = [(width / 2 + p[0] * scale, height / 2 - p[1] * scale, p[2]) for p in view]
        entry = (screen, uvs, texture, light)
        (clear if see_through else solid).append((sum(p[2] for p in view), entry))
    for _, entry in solid:
        fill(entry, color, depth, width, height, True)
    for _, entry in sorted(clear, key=lambda item: item[0]):
        fill(entry, color, depth, width, height, False)
    return color


def fill(entry, color, depth, width, height, write_depth: bool) -> None:
    (p0, p1, _, p3), uvs, texture, light = entry
    # Parallelogramm: Punkt = p0 + s·(p1-p0) + t·(p3-p0)
    ax, ay, az = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    bx, by, bz = p3[0] - p0[0], p3[1] - p0[1], p3[2] - p0[2]
    area = ax * by - ay * bx
    if abs(area) < 1e-6:
        return
    xs = (p0[0], p1[0], p3[0], p1[0] + bx)
    ys = (p0[1], p1[1], p3[1], p1[1] + by)
    (u0, v0), (u1, _), (_, v1), _ = uvs
    size_y, size_x = len(texture), len(texture[0])
    for y in range(max(0, int(min(ys))), min(height, int(max(ys)) + 1)):
        for x in range(max(0, int(min(xs))), min(width, int(max(xs)) + 1)):
            dx, dy = x + 0.5 - p0[0], y + 0.5 - p0[1]
            s, t = (dx * by - dy * bx) / area, (ax * dy - ay * dx) / area
            if not (0 <= s <= 1 and 0 <= t <= 1):
                continue
            z = p0[2] + s * az + t * bz
            if z <= depth[y][x]:
                continue
            u, v = u0 + (u1 - u0) * s, v0 + (v1 - v0) * t
            r, g, b, a = texture[min(size_y - 1, max(0, int(v)))][min(size_x - 1, max(0, int(u)))]
            if a == 0:
                continue
            r, g, b = (min(255, c * light) for c in (r, g, b))
            if write_depth:
                depth[y][x] = z
                color[y][x] = (r, g, b, 255)
            else:
                old = color[y][x]
                part = a / 255
                color[y][x] = (*(old[i] * (1 - part) + (r, g, b)[i] * part for i in range(3)), max(old[3], a))


def shrink(rows, factor: int) -> list:
    """Verkleinert um einen ganzen Faktor, das glättet die Kanten."""
    result = []
    for y in range(0, len(rows), factor):
        line = []
        for x in range(0, len(rows[0]), factor):
            block = [rows[y + j][x + i] for j in range(factor) for i in range(factor)]
            alpha = sum(p[3] for p in block)
            if alpha == 0:
                line.append((0, 0, 0, 0))
                continue
            line.append((*(round(sum(p[i] * p[3] for p in block) / alpha) for i in range(3)), round(alpha / len(block))))
        result.append(line)
    return result


# ------------------------------------------------------------- PNG


def write_png(path: Path, pixels) -> None:
    """pixels: Liste von Zeilen, jede Zeile Liste von (r, g, b, a)."""
    raw = b"".join(b"\x00" + bytes(round(c) for px in row for c in px) for row in pixels)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", len(pixels[0]), len(pixels), 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def read_png(path: Path) -> list:
    """Nur für die eigenen Texturen: RGBA ohne Filter, wie ``write_png`` sie schreibt."""
    data = path.read_bytes()
    width, height, bits, kind = struct.unpack(">IIBB", data[16:26])
    if (bits, kind) != (8, 6):
        raise ValueError(f"{path}: keine Textur aus generate_car.py")
    position, packed = 8, b""
    while position < len(data):
        length = struct.unpack(">I", data[position : position + 4])[0]
        if data[position + 4 : position + 8] == b"IDAT":
            packed += data[position + 8 : position + 8 + length]
        position += length + 12
    raw = zlib.decompress(packed)
    rows = []
    for y in range(height):
        start = y * (width * 4 + 1) + 1
        rows.append([tuple(raw[start + x * 4 : start + x * 4 + 4]) for x in range(width)])
    return rows


# ------------------------------------------------------------- Pack lesen


def java_quads(name: str, value: float = 0) -> list:
    """
    Alle Flächen eines Java-Item-Modells in Blöcken, die Räder stehen auf Y = 0. ``value`` ist die Zahl in
    ``custom_model_data``: Mit ihr beißt das Kampfauto, und der Panzerwagen lässt den Turm weg.
    """
    path = ROOT / f"java/assets/cyberente/items/{name}.json"
    return java_item_quads(json.loads(path.read_text(encoding="utf-8"))["model"], value)


def java_item_quads(item: dict, value: float, colors: tuple = ()) -> list:
    """``colors``: die Farben (r, g, b) in ``custom_model_data``; was fehlt, nimmt den Standard des Items."""
    if "models" in item:
        return [quad for model in item["models"] for quad in java_item_quads(model, value, colors)]
    if "entries" in item:
        reached = [entry["model"] for entry in item["entries"] if entry["threshold"] <= value]
        return java_item_quads(reached[-1] if reached else item["fallback"], value, colors)
    if item["model"] == "minecraft:item/air":
        return []
    return java_model_quads(item["model"], [tint_color(tint, colors) for tint in item.get("tints", [])])


def tint_color(tint: dict, colors: tuple) -> tuple:
    index = tint.get("index", 0)
    if tint["type"] == "minecraft:custom_model_data" and index < len(colors):
        return colors[index]
    value = tint["value"] if tint["type"] == "minecraft:constant" else tint["default"]
    return tuple(value >> shift & 255 for shift in (16, 8, 0))


def tinted(image: list, color: tuple) -> list:
    return [[(*(pixel[i] * color[i] / 255 for i in range(3)), pixel[3]) for pixel in row] for row in image]


def turret_quads(color: str, yaw: float, pitch: float) -> list:
    """
    Der Panzerwagen mit gedrehtem Turm, zusammengesetzt wie im Plugin (CarModel.Turret). ``yaw``: über 0 nach rechts,
    ``pitch``: über 0 nach unten.
    """
    data = json.loads((ROOT / "scripts/car_models.json").read_text(encoding="utf-8"))["armored"]["turret"]
    parts = json.loads((ROOT / "java/assets/minecraft/items/air.json").read_text(encoding="utf-8"))["model"]["cases"]
    models = {part["when"]: part["model"]["model"] for part in parts}
    # Im Modell ist links -X und vorne -Z
    _, hinge_y, hinge_z = data["hinge"]
    x, z = data["center"]

    def turn(point, is_gun: bool):
        lifted = rotate(point, (0, hinge_y, -hinge_z), 0, -pitch) if is_gun else point
        return rotate(lifted, (-x, 0, -z), 1, -yaw)

    quads = java_quads(f"car_armored_{color}", 1)
    for name in (f"cyberente:car_armored_turret_{color}", "cyberente:car_armored_gun"):
        for points, uvs, texture in java_model_quads(models[name]):
            quads.append(([turn(point, name.endswith("gun")) for point in points], uvs, texture))
    return quads


def java_model_quads(model_id: str, tints: list = ()) -> list:
    """``tints``: Farben für die Flächen mit ``tintindex``; ohne sie bleibt die Textur, wie sie ist."""
    textures, elements, scale = {}, None, 1
    while model_id:
        path = ROOT / f"java/assets/cyberente/models/{model_id.split(':')[1]}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        textures = {**data.get("textures", {}), **textures}
        elements = elements or data.get("elements")
        scale = data.get("display", {}).get("fixed", {}).get("scale", [scale])[0]
        model_id = data.get("parent")
    images = {}
    for key, value in textures.items():
        while value.startswith("#"):
            value = textures[value[1:]]
        images[key] = read_png(ROOT / f"java/assets/cyberente/textures/{value.split(':')[1]}.png")
    painted = {(key, index): tinted(image, color) for key, image in images.items() for index, color in enumerate(tints)}

    def blocks(point):
        return ((point[0] - 8) * scale / 16, point[1] * scale / 16, (point[2] - 8) * scale / 16)

    quads = []
    for element in elements:
        faces = {}
        for side, face in element["faces"].items():
            key = face["texture"][1:]
            image = painted.get((key, face.get("tintindex")), images[key])
            faces[side] = (*(value * len(image) / 16 for value in face["uv"]), image)
        turn = element.get("rotation", {"origin": [8, 0, 8], "axis": "x", "angle": 0})
        quads += cuboid(
            blocks(element["from"]), blocks(element["to"]), faces, blocks(turn["origin"]), "xyz".index(turn["axis"]), turn["angle"]
        )
    return quads


def bedrock_quads(name: str, color: str) -> list:
    """Alle Flächen einer Bedrock-Geometrie; dort ist +X links und "west" (gespiegelt zu Java), Drehungen um X andersherum."""
    path = ROOT / f"bedrock/models/entity/geometry.cyberente.{name}.geo.json"
    geometry = json.loads(path.read_text(encoding="utf-8"))["minecraft:geometry"][0]
    image = read_png(ROOT / f"bedrock/textures/entity/car/car_{color}.png")
    quads = []
    for bone in geometry["bones"]:
        if bone["name"] in (*LIGHTS, *CLOUD_BONES):
            continue  # eigene Textur und nur mit Fahrer zu sehen, siehe bedrock_preview.py
        for cube in bone.get("cubes", []):
            (x, y, z), (sx, sy, sz) = cube["origin"], cube["size"]
            faces = {}
            for side, uv in cube["uv"].items():
                (u, v), (du, dv) = uv["uv"], uv["uv_size"]
                tile = [row[u // 32 * 32 : u // 32 * 32 + 32] for row in image[v // 32 * 32 : v // 32 * 32 + 32]]
                faces[side] = (u % 32, v % 32, u % 32 + du, v % 32 + dv, tile)
            pivot = cube.get("pivot", [0, 0, 0])
            quads += cuboid(
                (-(x + sx) / 16, y / 16, z / 16),
                (-x / 16, (y + sy) / 16, (z + sz) / 16),
                faces,
                (-pivot[0] / 16, pivot[1] / 16, pivot[2] / 16),
                0,
                -cube.get("rotation", [0, 0, 0])[0],
            )
    return quads


def sheet(cars, columns: int = 4, width: int = 400, height: int = 330) -> list:
    """Alle Autos nebeneinander auf einem hellen Grund."""
    background = (0xDD, 0xE6, 0xEC, 255)
    rows = []
    for start in range(0, len(cars), columns):
        images = []
        for quads, yaw in cars[start : start + columns]:
            middle = [(min(c) + max(c)) / 2 for c in zip(*(p for q in quads for p in q[0]))]
            images.append(shrink(render(quads, width * 2, height * 2, 165, yaw=yaw, center=middle), 2))
        for y in range(height):
            line = []
            for image in images:
                for r, g, b, a in image[y]:
                    line.append((*(round(background[i] * (1 - a / 255) + (r, g, b)[i] * a / 255) for i in range(3)), 255))
            rows.append(line + [background] * (columns * width - len(line)))
    return rows


# Drehung und Neigung des Turms, Blick auf das Auto
TURRET_VIEWS = (
    (0, 0, 148),
    (45, 0, 148),
    (90, 0, 148),
    (180, 0, 148),
    (-90, -45, 148),
    (0, -45, 148),
    (0, 45, 148),
    (-60, 45, 148),
    (0, 0, 90),
    (0, -45, 90),
    (0, 45, 90),
    (135, -20, -35),
)


def main() -> None:
    edition = sys.argv[1] if len(sys.argv) > 1 else "java"
    target = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "images/cars.png"
    if edition == "turret":
        write_png(target, sheet([(turret_quads(sys.argv[3] if len(sys.argv) > 3 else "red", *pose), view) for *pose, view in TURRET_VIEWS]))
        return
    models = json.loads((ROOT / "scripts/car_models.json").read_text(encoding="utf-8"))
    colors = ("red", "yellow", "blue", "light_blue", "orange", "white", "gray", "green", "red", "blue", "green", "yellow")
    cars = []
    for model, color in zip(models, colors):
        color = sys.argv[3] if len(sys.argv) > 3 else color
        name = "car" if model == "classic" else f"car_{model}"
        cars.append((java_quads(f"{name}_{color}") if edition == "java" else bedrock_quads(name, color), 148))
        if model == "battle":
            # Daneben mit offenem Maul, auf Bedrock von hinten
            cars.append((java_quads(f"{name}_{color}", 0.2), 148) if edition == "java" else (cars[-1][0], -35))
    write_png(target, sheet(cars))
    print(f"{target}: {len(models)} Fahrzeuge gezeichnet.")


if __name__ == "__main__":
    main()
