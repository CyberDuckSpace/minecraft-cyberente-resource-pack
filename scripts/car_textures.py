"""Texturen der Automodelle: 32×32 Pixel pro Material, gleich für Java (einzelne Dateien) und Bedrock (ein Atlas)."""

import math

TILE = 32

FIXED_COLORS = {
    "glass": (0x9C, 0xC8, 0xDC),
    "tire": (0x1C, 0x1C, 0x1F),
    "rim": (0xB4, 0xB8, 0xBE),
    "trim": (0xA6, 0xA9, 0xAD),
    "black": (0x1B, 0x1C, 0x20),
    "white": (0xE6, 0xE6, 0xE0),
    "headlight": (0xF8, 0xF5, 0xD8),
    "taillight": (0xC8, 0x14, 0x14),
    "indicator": (0xF0, 0x8A, 0x12),
    "grille": (0x2A, 0x2C, 0x30),
    "plate": (0xEE, 0xEE, 0xE8),
    "seat": (0x6B, 0x45, 0x2C),
    "solar": (0x1B, 0x2F, 0x6B),
    "warning": (0xF0, 0xC0, 0x18),
    "mouth": (0x9E, 0x1E, 0x24),
}
MATERIALS = ("body", *FIXED_COLORS)

# Glas: Deckkraft innen und am Rahmen (0–255). Halbtransparent, damit man den Fahrer sieht.
GLASS_ALPHA = 70
GLASS_FRAME_ALPHA = 150

CLEAR = (0, 0, 0, 0)

# "ENTE" für das Kennzeichen, 3×5 Pixel pro Buchstabe
LETTERS = {
    "E": ("###", "#..", "##.", "#..", "###"),
    "N": ("##.", "#.#", "#.#", "#.#", "#.#"),
    "T": ("###", ".#.", ".#.", ".#.", ".#."),
}


def noise(x: int, y: int, seed: int) -> float:
    """Feste Pseudo-Zufallszahl 0..1 pro Pixel (gleiche Ausgabe bei jedem Lauf)."""
    n = (x * 374761393 + y * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 0xFFFF


def shade(rgb, factor: float, alpha: int = 255) -> tuple:
    return (*(max(0, min(255, round(c * factor))) for c in rgb), alpha)


def body(rgb, x: int, y: int) -> tuple:
    """Lack: oben heller, ein weicher Glanzstreifen, kaum Korn. Seitenflächen nutzen die ganze Höhe."""
    factor = 1.1 - 0.24 * y / (TILE - 1) + noise(x, y, 4) * 0.03
    if y in (5, 6):
        factor += 0.12
    lift = 10 if y in (5, 6) else 4
    return shade(tuple(c + lift for c in rgb), factor)


def rim(rgb, x: int, y: int) -> tuple:
    """Felge mit fünf Speichen auf durchsichtigem Grund."""
    dx, dy = x - 15.5, y - 15.5
    dist = math.hypot(dx, dy)
    if dist > 15.6:
        return CLEAR
    if dist > 13.2:
        return shade(rgb, 1.12 if dy < 0 else 0.86)
    if dist < 4.5:
        return shade(rgb, 0.9)
    turn = (math.degrees(math.atan2(dy, dx)) + 90) % 72
    off = min(turn, 72 - turn)
    if off * dist < 150:
        return shade(rgb, 1.05 if turn < 36 else 0.9)
    return shade(FIXED_COLORS["black"], 0.7)


def plate(rgb, x: int, y: int) -> tuple:
    if x < 4:
        return (0x1E, 0x46, 0xA8, 255)
    column, row = x - 7, (y - 6) // 4
    if 0 <= column < 24 and 0 <= row < 5 and y >= 6:
        letter = LETTERS["ENTE"[column // 6]]
        pixel = (column % 6) // 2
        if (column % 6) < 5 and pixel < 3 and letter[row][pixel] == "#":
            return shade(FIXED_COLORS["black"], 1)
    return shade(rgb, 1)


def light(rgb, x: int, y: int) -> tuple:
    """Lichter: heller Kern, feine Rillen im Glas, dunkler Rand."""
    dx, dy = abs(x - 15.5) / 15.5, abs(y - 15.5) / 15.5
    if x in (0, 31) or y in (0, 31):
        return shade(rgb, 0.7)
    return shade(rgb, 1.15 - 0.35 * max(dx, dy) - (0.06 if x % 4 == 0 else 0))


def pixel(material: str, rgb, x: int, y: int) -> tuple:
    grain = noise(x, y, len(material))
    edge = x in (0, TILE - 1) or y in (0, TILE - 1)
    if material == "body":
        return body(rgb, x, y)
    if material == "rim":
        return rim(rgb, x, y)
    if material == "plate":
        return plate(rgb, x, y)
    if material in ("headlight", "taillight", "indicator"):
        return light(rgb, x, y)
    if material == "glass":
        if edge:
            return shade(rgb, 0.6, GLASS_FRAME_ALPHA)
        # Zwei schräge Spiegelungen
        shine = 18 <= x + y <= 25 or 29 <= x + y <= 31
        return shade(rgb, 1.15, GLASS_ALPHA + 20) if shine else shade(rgb, 1.0, GLASS_ALPHA)
    if material == "tire":
        return shade(rgb, (0.85 + grain * 0.3) * (0.55 if (y + (x // 8 % 2) * 2) % 4 == 0 else 1))
    if material == "grille":
        return shade(rgb, 0.45 if x % 4 < 2 and y % 6 < 4 else 1.5)
    if material == "seat":
        return shade(rgb, (0.92 + grain * 0.12) * (0.75 if x % 8 == 0 or edge else 1))
    if material == "solar":
        return (0x8A, 0x96, 0xB4, 255) if x % 8 == 0 or y % 8 == 0 else shade(rgb, 0.9 + (x % 8 + y % 8) * 0.03)
    if material == "warning":
        return shade(FIXED_COLORS["black"], 1) if (x + y) % 16 < 8 else shade(rgb, 0.95 + grain * 0.08)
    if material == "trim":
        # Gebürstetes Metall
        return shade(rgb, 1.1 - 0.2 * y / (TILE - 1) + noise(0, y, 7) * 0.08)
    return shade(rgb, 0.94 + grain * 0.12)


def tile(material: str, rgb=None) -> list:
    """Zeilen von (r, g, b, a) für ein Material; ``rgb`` nur für den Lack."""
    color = rgb if material == "body" else FIXED_COLORS[material]
    return [[pixel(material, color, x, y) for x in range(TILE)] for y in range(TILE)]
