#!/usr/bin/env python3
"""
Erzeugt aus einem einzigen Bild (``images/cyberente.png``) das Logo im Pack.

Neues Logo: das Bild ersetzen und ``pnpm run generate:logo`` ausführen. Es muss ein PNG mit 8 Bit je Farbe sein (RGB oder
RGBA, ohne Interlace), am besten mit durchsichtigem Hintergrund. Ist der Hintergrund deckend, wird die Farbe der Ecke
vom Rand aus entfernt.

Erzeugt:

- java/assets/cyberente/textures/font/logo.png   Bild der Schriftzeichen, zugeschnitten
- java/assets/cyberente/font/logo.json           Schriftart ``cyberente:logo``: \\uE000 hängt unter der Zeile (Kopf der
                                                 Tabliste), \\uE001 steht auf der Zeile (Titel der Seitenleiste)
- java/assets/cyberente/lang/en_us.json          ``cyberente.logo``: Daran erkennt der Client, ob das Pack das Logo hat.
                                                 Minecraft liest en_us in jeder Sprache mit
- java/pack.png, bedrock/pack_icon.png           Bild des Packs, mit Hintergrund

``--check`` schreibt nichts und meldet, ob die Dateien zum Bild passen. Keine Abhängigkeiten außer der Standardbibliothek.
"""

import json
import struct
import sys
import zlib
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "images/cyberente.png"
ASSETS = ROOT / "java/assets/cyberente"
TEXTURE = ASSETS / "textures/font/logo.png"
FONT = ASSETS / "font/logo.json"
LANGUAGE = ASSETS / "lang/en_us.json"
ICONS = (ROOT / "java/pack.png", ROOT / "bedrock/pack_icon.png")

ICON_SIZE = 64
# Höhe des Zeichens in der größten Darstellung mal vier: scharf bis GUI-Größe 4
TEXTURE_HEIGHT = 144
# Minecraft legt Zeichen auf Blätter mit 256 x 256 Pixeln
MAX_TEXTURE_WIDTH = 254

# Vier Zeilen (je 9 Pixel) unter der eigenen
BELOW_LINE = {"char": "\\uE000", "height": 36, "ascent": 8}
# Wächst nach oben
ON_LINE = {"char": "\\uE001", "height": 26, "ascent": 24}

# So weit darf ein Pixel vom Hintergrund abweichen (Summe über Rot, Grün und Blau)
BACKGROUND_TOLERANCE = 150

Pixels = list[list[tuple[int, int, int, int]]]


# --- PNG -------------------------------------------------------------------------------------


def read_png(path: Path) -> Pixels:
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path.name} ist kein PNG")
    pos, body, header = 8, b"", None
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos : pos + 4])
        kind, chunk = data[pos + 4 : pos + 8], data[pos + 8 : pos + 8 + length]
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", chunk)
        elif kind == b"IDAT":
            body += chunk
        pos += 12 + length
    if header is None:
        raise ValueError(f"{path.name} ist kaputt")
    width, height, depth, color, _, _, interlace = header
    if depth != 8 or color not in (2, 6) or interlace:
        raise ValueError(f"{path.name}: gebraucht wird ein PNG mit 8 Bit, RGB oder RGBA, ohne Interlace")
    size = 3 if color == 2 else 4
    rows = unfilter(zlib.decompress(body), width * size, height, size)
    alpha = (255,) if color == 2 else ()
    return [[(*row[x : x + size], *alpha) for x in range(0, width * size, size)] for row in rows]


def unfilter(raw: bytes, stride: int, height: int, size: int) -> list[bytearray]:
    rows, above = [], bytearray(stride)
    for y in range(height):
        start = y * (stride + 1)
        kind, line = raw[start], bytearray(raw[start + 1 : start + 1 + stride])
        for i in range(stride):
            left = line[i - size] if i >= size else 0
            if kind == 1:
                line[i] = (line[i] + left) & 0xFF
            elif kind == 2:
                line[i] = (line[i] + above[i]) & 0xFF
            elif kind == 3:
                line[i] = (line[i] + ((left + above[i]) >> 1)) & 0xFF
            elif kind == 4:
                corner = above[i - size] if i >= size else 0
                line[i] = (line[i] + paeth(left, above[i], corner)) & 0xFF
        rows.append(line)
        above = line
    return rows


def paeth(left: int, above: int, corner: int) -> int:
    guess = left + above - corner
    by_left, by_above, by_corner = abs(guess - left), abs(guess - above), abs(guess - corner)
    if by_left <= by_above and by_left <= by_corner:
        return left
    return above if by_above <= by_corner else corner


def write_png(path: Path, pixels: Pixels) -> None:
    raw = b"".join(b"\x00" + bytes(c for px in row for c in px) for row in pixels)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", len(pixels[0]), len(pixels), 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


# --- Bild ------------------------------------------------------------------------------------


def without_background(pixels: Pixels) -> Pixels:
    """Macht alles durchsichtig, was vom Rand aus mit der Farbe der Ecke zusammenhängt."""
    if any(px[3] < 255 for row in pixels for px in row):
        return pixels
    height, width = len(pixels), len(pixels[0])
    red, green, blue, _ = pixels[0][0]
    result = [list(row) for row in pixels]
    border = [(x, y) for x in range(width) for y in (0, height - 1)]
    border += [(x, y) for y in range(height) for x in (0, width - 1)]
    queue = deque(border)
    while queue:
        x, y = queue.popleft()
        if not (0 <= x < width and 0 <= y < height):
            continue
        r, g, b, a = result[y][x]
        if a == 0 or abs(r - red) + abs(g - green) + abs(b - blue) > BACKGROUND_TOLERANCE:
            continue
        result[y][x] = (0, 0, 0, 0)
        queue.extend(((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
    return result


def cropped(pixels: Pixels) -> Pixels:
    rows = [y for y, row in enumerate(pixels) if any(px[3] for px in row)]
    columns = [x for x in range(len(pixels[0])) if any(row[x][3] for row in pixels)]
    if not rows:
        raise ValueError(f"{SOURCE.name} ist leer")
    return [row[columns[0] : columns[-1] + 1] for row in pixels[rows[0] : rows[-1] + 1]]


def spans(source: int, target: int) -> list[list[tuple[int, float]]]:
    """Welche Pixel der Quelle mit welchem Anteil in jedes Pixel des Ziels fallen."""
    step = source / target
    result = []
    for i in range(target):
        start, end = i * step, min((i + 1) * step, source)
        cells = range(int(start), min(int(end - 1e-9) + 1, source))
        result.append([(cell, min(cell + 1, end) - max(cell, start)) for cell in cells])
    return result


def scaled(pixels: Pixels, width: int, height: int) -> Pixels:
    """Mittelt die Flächen, durchsichtige Pixel färben nicht ab."""
    across, down = spans(len(pixels[0]), width), spans(len(pixels), height)
    result = []
    for lines in down:
        row = []
        for cells in across:
            red = green = blue = alpha = area = 0.0
            for y, tall in lines:
                line = pixels[y]
                for x, wide in cells:
                    r, g, b, a = line[x]
                    weight = tall * wide
                    area += weight
                    weight *= a
                    red, green, blue, alpha = red + r * weight, green + g * weight, blue + b * weight, alpha + weight
            if alpha == 0:
                row.append((0, 0, 0, 0))
            else:
                row.append((round(red / alpha), round(green / alpha), round(blue / alpha), round(alpha / area)))
        result.append(row)
    return result


def texture(pixels: Pixels) -> Pixels:
    logo = cropped(without_background(pixels))
    width = max(1, round(len(logo[0]) * TEXTURE_HEIGHT / len(logo)))
    if width > MAX_TEXTURE_WIDTH:
        raise ValueError(f"{SOURCE.name} ist zu breit, höchstens {MAX_TEXTURE_WIDTH / TEXTURE_HEIGHT:.2f} mal so breit wie hoch")
    return scaled(logo, width, TEXTURE_HEIGHT)


# --- Dateien ---------------------------------------------------------------------------------


def font_json() -> str:
    providers = [
        {
            "type": "bitmap",
            "file": "cyberente:font/logo.png",
            "ascent": glyph["ascent"],
            "height": glyph["height"],
            "chars": [glyph["char"]],
        }
        for glyph in (BELOW_LINE, ON_LINE)
    ]
    # Die Zeichen stehen als \uXXXX in der Datei, damit man sie sieht
    return to_json({"providers": providers}).replace("\\\\u", "\\u")


def language() -> dict[str, str]:
    """Die anderen Texte bleiben."""
    texts = json.loads(LANGUAGE.read_text(encoding="utf-8")) if LANGUAGE.is_file() else {}
    return {**texts, "cyberente.logo": "%1$s"}


def to_json(data) -> str:
    return json.dumps(data, indent=4, ensure_ascii=False) + "\n"


def main() -> int:
    check = "--check" in sys.argv[1:]
    try:
        source = read_png(SOURCE)
        images = {TEXTURE: texture(source)}
        icon = scaled(source, ICON_SIZE, ICON_SIZE)
    except ValueError as problem:
        print(f"[FEHLER] {problem}", file=sys.stderr)
        return 1
    images.update({path: icon for path in ICONS})
    texts = {FONT: json.loads(font_json()), LANGUAGE: language()}
    if check:
        wrong = [path for path, pixels in images.items() if not path.is_file() or read_png(path) != pixels]
        wrong += [
            path
            for path, data in texts.items()
            if not path.is_file() or json.loads(path.read_text(encoding="utf-8")) != data
        ]
        for path in wrong:
            print(f"[FEHLER] {path.relative_to(ROOT)} passt nicht zu {SOURCE.name}: pnpm run generate:logo", file=sys.stderr)
        if not wrong:
            print("Logo OK.")
        return 1 if wrong else 0
    for path, pixels in images.items():
        write_png(path, pixels)
    for path, text in {FONT: font_json(), LANGUAGE: to_json(texts[LANGUAGE])}.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    for path in (*images, *texts):
        print(path.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
