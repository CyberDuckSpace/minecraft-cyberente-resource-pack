"""
Bauteile der Autos und Boote: macht aus den einfachen Quadern in ``car_models.json`` (die baut das Plugin aus
Block-Displays) die genaueren Modelle des Packs. Grundform, Sitzplätze und Größe bleiben gleich, dazu kommen runde
Räder, schräge Scheiben, Kotflügel, Türen, Spiegel, Sitze, Lenkrad, Kennzeichen und mehr.

Maße in Blöcken wie in ``car_models.json``: +Z ist vorne, +X links, Y = 0 der Boden unter der Mitte des Autos.
"""

import math
from dataclasses import dataclass, replace

# Mehr Winkel gibt es in Java-Modellen älterer Versionen nicht, für Räder und Scheiben reichen sie.
LEAN = 22.5
# Kotflügel und Räder stehen so weit über, dass keine zwei Flächen genau aufeinander liegen (Flimmern)
GAP = 0.004


@dataclass(frozen=True)
class Part:
    role: str
    center: tuple
    size: tuple
    # Drehung um die X-Achse durch die Mitte des Teils in Grad; positiv: Oberkante nach vorne
    angle: float = 0
    # Nur diese Seiten zeichnen ("left", "right", "top", "bottom", "front", "back"); None = alle
    faces: tuple = None
    # Teil des Mauls: "frame" (Rachen, fährt nur vor), "upper" oder "lower" (Kiefer, klappen auch auf); None = fest
    mouth: str = None
    # Teil des Panzerturms: "base" (dreht sich) oder "gun" (Kanone, geht auch hoch und runter); None = fest
    turret: str = None


def pair(role: str, center: tuple, size: tuple, angle: float = 0) -> list:
    """Dasselbe Teil links und rechts."""
    x, y, z = center
    return [Part(role, (x, y, z), size, angle), Part(role, (-x, y, z), size, angle)]


def wheel(part: Part) -> list:
    """Reifen als Achteck aus vier Quadern, außen die Felge."""
    x, y, z = part.center
    width, height, _ = part.size
    flat = height * math.tan(math.radians(22.5))
    side = 1 if x > 0 else -1
    parts = []
    for index, (size_y, size_z, angle) in enumerate(
        ((height, flat, 0), (flat, height, 0), (height, flat, 45), (height, flat, -45))
    ):
        parts.append(Part("tire", part.center, (width - index * GAP, size_y, size_z), angle))
    rim = height * 0.8
    outside = x + side * (width / 2 + GAP)
    parts.append(Part("rim", (outside, y, z), (0, rim, rim), faces=("left" if side > 0 else "right",)))
    hub = height * 0.16
    parts.append(Part("trim", (outside, y, z), (0.04, hub, hub)))
    return parts


def fender(part: Part, role: str = "body") -> list:
    """Kotflügel über einem Rad: oben gerade, vorne und hinten schräg nach unten."""
    x, y, z = part.center
    width, height, _ = part.size
    radius = height / 2 + 0.05
    size_x = width + 0.05
    flat = 2 * radius * math.tan(math.radians(22.5))
    parts = [Part(role, (x, y + radius, z), (size_x, 0.05, flat + 0.03))]
    diagonal = radius * math.sin(math.radians(45))
    for side in (1, -1):
        parts.append(
            Part(role, (x, y + diagonal, z + side * diagonal), (size_x - GAP, 0.05, flat + 0.03), side * 45)
        )
    return parts


def leaning(role: str, x: float, width: float, bottom: float, top: float, z: float, front: bool, depth: float) -> Part:
    """Schräges Teil wie eine Windschutzscheibe; ``z`` ist seine Oberkante."""
    height = top - bottom
    run = height * math.tan(math.radians(LEAN))
    direction = 1 if front else -1
    center = (x, (bottom + top) / 2, z + direction * run / 2)
    return Part(role, center, (width, height / math.cos(math.radians(LEAN)), depth), -direction * LEAN)


def cabin(glass: Part) -> list:
    """Kabine mit schrägen Scheiben vorne und hinten, Säulen, Seitenscheiben und Scheibenwischern."""
    width, height, length = glass.size
    _, cy, cz = glass.center
    bottom, top = cy - height / 2, cy + height / 2
    front, back = cz + length / 2, cz - length / 2
    side = width / 2 - 0.03
    parts = [
        leaning("glass", 0, width - 0.14, bottom, top, front - 0.03, True, 0.03),
        leaning("glass", 0, width - 0.14, bottom, top, back + 0.03, False, 0.03),
        Part("black", (0, bottom + 0.06, front + 0.02), (width - 0.16, 0.12, 0.3)),  # Armaturenbrett
    ]
    for x in (side, -side):
        parts.append(leaning("body", x, 0.07, bottom - 0.02, top, front - 0.03, True, 0.09))
        parts.append(leaning("body", x, 0.07, bottom - 0.02, top, back + 0.03, False, 0.09))
        parts.append(Part("body", (x, cy, cz - 0.03), (0.07, height, 0.09)))
        parts.append(Part("black", (x, bottom + 0.015, cz), (0.075, 0.03, length + 0.5)))
        parts.append(Part("glass", (x, cy, cz), (0.02, height, length - 0.1)))
        # Dreiecke zwischen Seitenscheibe und Säulen, die Stufen liegen hinter der Säule
        run = height * math.tan(math.radians(LEAN))
        steps = 5
        for step in range(steps):
            step_height = height * (steps - step - 0.5) / steps
            offset = (step + 0.5) * run / steps - 0.05
            for direction, edge in ((1, front), (-1, back)):
                parts.append(
                    Part("glass", (x, bottom + step_height / 2, edge + direction * offset), (0.02, step_height, run / steps))
                )
    for x in (0.3, -0.2):
        wiper = leaning("black", x, 0.42, bottom, top, front + 0.0, True, 0.02)
        low = wiper.center[1] - height * 0.42
        parts.append(replace(wiper, center=(x, low, wiper.center[2] + height * 0.42 * math.tan(math.radians(LEAN))), size=(0.42, 0.03, 0.02)))
    return parts


def seats(data: dict, floor: float, height: float = 0.55, role: str = "seat") -> list:
    """Ein Sitz hinter jedem Platz und das Lenkrad vor dem Fahrer."""
    parts = []
    for x, z in [data["driver"], *data["passengers"]]:
        parts.append(Part(role, (x, floor + height / 2, z - 0.32), (0.46, height, 0.1)))
        parts.append(Part(role, (x, floor + height + 0.09, z - 0.32), (0.24, 0.16, 0.08)))
    x, z = data["driver"]
    parts.append(Part("black", (x, floor + 0.3, z + 0.42), (0.34, 0.34, 0.03), -LEAN, None))
    parts.append(Part("trim", (x, floor + 0.3, z + 0.41), (0.1, 0.1, 0.05), -LEAN))
    return parts


def light_frames(parts: list) -> list:
    """Chromrahmen um die Lichter, Blinker daneben."""
    result = []
    for part in parts:
        if part.role not in ("headlight", "taillight"):
            continue
        x, y, z = part.center
        sx, sy, sz = part.size
        out = 1 if z > 0 else -1
        side = 1 if x > 0 else -1
        result.append(Part("trim", (x, y, z - out * 0.012), (sx + 0.05, sy + 0.05, sz)))
        result.append(Part("indicator", (x + side * (sx / 2 + 0.05), y, z - out * 0.005), (0.05, sy, sz)))
    return result


def plates(front: float, back: float, y_front: float, y_back: float) -> list:
    return [
        Part("black", (0, y_front, front), (0.44, 0.14, 0.02)),
        Part("plate", (0, y_front, front + 0.012), (0.4, 0.1, 0.02), faces=("front",)),
        Part("black", (0, y_back, back), (0.44, 0.14, 0.02)),
        Part("plate", (0, y_back, back - 0.012), (0.4, 0.1, 0.02), faces=("back",)),
    ]


def doors(x: float, bottom: float, top: float, front: float, back: float) -> list:
    """Fugen einer Tür auf jeder Seite und ihr Griff."""
    middle, height = (bottom + top) / 2, top - bottom
    line = 0.02
    parts = []
    for z in (front, back):
        parts += pair("black", (x, middle, z), (0.012, height, line))
    parts += pair("black", (x, bottom, (front + back) / 2), (0.012, line, front - back))
    parts += pair("trim", (x + 0.012, top - 0.1, back + 0.14), (0.03, 0.035, 0.16))
    return parts


def mirrors(x: float, y: float, z: float, role: str = "body") -> list:
    return [
        *pair("black", (x + 0.05, y - 0.03, z), (0.12, 0.03, 0.04)),
        *pair(role, (x + 0.15, y + 0.03, z), (0.14, 0.13, 0.09)),
        *pair("glass", (x + 0.15, y + 0.03, z - 0.05), (0.11, 0.1, 0.012)),
    ]


# Das Loch im Auspuffrohr, daran findet ``pipes`` es wieder
OUTLET = (0.065, 0.065, 0.005)


def exhaust(x: float, y: float, back: float, both: bool = False) -> list:
    parts = []
    for side in (1, -1) if both else (1,):
        parts.append(Part("trim", (x * side, y, back), (0.1, 0.1, 0.22)))
        parts.append(Part("black", (x * side, y, back - 0.112), OUTLET))
    return parts


def pipes(parts: list) -> list:
    """Wo aus dem fertigen Modell Rauch kommt; leer bei Booten und elektrischen Autos."""
    return [part.center for part in parts if part.size == OUTLET]


def sills(x: float, front: float, back: float) -> list:
    """Schwarze Schweller zwischen den Rädern."""
    return pair("black", (x, 0.23, (front + back) / 2), (0.07, 0.09, front - back))


# ------------------------------------------------------------- pro Modell


def classic(data: dict) -> list:
    return [
        *seats(data, 0.82),
        *mirrors(0.72, 1.0, 0.5),
        *doors(0.752, 0.32, 0.88, 0.48, -0.55),
        *sills(0.75, 0.7, -0.7),
        *plates(1.61, -1.61, 0.3, 0.3),
        *exhaust(0.45, 0.2, -1.55),
        *pair("trim", (0.755, 0.72, 0), (0.015, 0.03, 2.9)),
        Part("trim", (0, 0.905, 1.12), (0.03, 0.02, 0.72)),
        Part("trim", (0, 0.94, 1.44), (0.05, 0.08, 0.07)),  # Kühlerfigur
        *pair("trim", (0.35, 0.3, 1.62), (0.07, 0.2, 0.05)),
        *pair("trim", (0.35, 0.3, -1.62), (0.07, 0.2, 0.05)),
    ]


def sports(data: dict) -> list:
    return [
        *seats(data, 0.67, 0.5),
        *mirrors(0.74, 0.98, 0.4),
        *doors(0.803, 0.3, 0.9, 0.42, -0.7),
        *sills(0.81, 0.75, -0.75),
        *plates(1.735, -1.72, 0.3, 0.32),
        *exhaust(0.4, 0.24, -1.7, both=True),
        Part("black", (0, 0.2, -1.7), (1.3, 0.1, 0.08)),
        *pair("black", (0.18, 0.775, 1.05), (0.14, 0.012, 1.3)),  # Rallyestreifen
        *pair("black", (0.18, 0.835, -1.2), (0.14, 0.012, 1.0)),
        *pair("black", (0.18, 1.085, -1.6), (0.14, 0.012, 0.3)),
        *pair("grille", (0.5, 0.775, 0.85), (0.24, 0.015, 0.35)),  # Lüftung in der Haube
        *pair("grille", (0.805, 0.62, -0.78), (0.02, 0.18, 0.12)),
        *pair("body", (0.8, 1.02, -1.6), (0.04, 0.2, 0.36)),  # Enden des Heckflügels
        *pair("black", (0.4, 0.86, -1.0), (0.3, 0.05, 0.4)),
        Part("black", (0, 0.72, 0.4), (1.26, 0.16, 0.28)),  # Armaturenbrett
        *pair("trim", (0.7, 1.0, 0.45), (0.05, 0.47, 0.08)),
        Part("trim", (0, 1.23, 0.45), (1.42, 0.03, 0.08)),
    ]


def sedan(data: dict) -> list:
    return [
        *seats(data, 0.82),
        *mirrors(0.77, 1.0, 0.6),
        *doors(0.803, 0.32, 0.88, 0.62, -0.26),
        *doors(0.803, 0.32, 0.88, -0.3, -0.9),
        *sills(0.8, 0.95, -0.95),
        *plates(2.01, -2.01, 0.3, 0.3),
        *exhaust(0.5, 0.2, -1.95, both=True),
        Part("trim", (0, 0.72, 1.925), (0.78, 0.04, 0.05)),
        Part("trim", (0, 0.49, 1.925), (0.78, 0.04, 0.05)),
        Part("trim", (0, 0.6, 1.945), (0.05, 0.2, 0.02)),
        Part("trim", (0, 0.76, -1.92), (0.7, 0.04, 0.03)),
        Part("body", (0, 0.92, -1.86), (1.4, 0.05, 0.12)),
        *pair("trim", (0.7, 1.915, -0.25), (0.04, 0.04, 1.3)),  # Dachreling
        Part("black", (0, 1.96, -0.75), (0.05, 0.12, 0.14)),  # Antenne
    ]


def compact(data: dict) -> list:
    return [
        *seats(data, 0.82),
        *mirrors(0.67, 1.0, 0.6),
        *doors(0.703, 0.32, 0.88, 0.45, -0.46),
        *sills(0.7, 0.55, -0.55),
        *plates(1.41, -1.41, 0.3, 0.3),
        *exhaust(0.4, 0.2, -1.32),
        Part("trim", (0, 0.905, 1.1), (0.03, 0.02, 0.38)),
        Part("trim", (0, 0.76, 1.305), (0.14, 0.14, 0.02)),  # Emblem
        Part("grille", (0, 0.5, 1.305), (0.6, 0.12, 0.02)),
        Part("black", (0, 0.62, -1.305), (0.3, 0.05, 0.02)),
        Part("white", (0, 1.965, -0.2), (0.3, 0.012, 0.9)),
    ]


def van(data: dict) -> list:
    window = 1.4
    return [
        *seats(data, 1.0, 0.45),
        *mirrors(0.78, 1.15, 1.6),
        *doors(0.803, 0.3, 0.98, 1.5, 0.62),
        *doors(0.803, 0.3, 0.98, 0.56, -0.56),
        *sills(0.8, 0.85, -0.85),
        *plates(1.81, -1.81, 0.3, 0.3),
        *exhaust(0.5, 0.2, -1.72),
        *pair("white", (0.803, 0.84, 0), (0.01, 0.2, 3.38)),  # zweifarbig
        Part("white", (0, 0.84, 1.703), (1.6, 0.16, 0.01)),
        Part("white", (0, 0.84, -1.703), (1.6, 0.16, 0.01)),
        Part("body", (0, window, 1.69), (0.07, 0.8, 0.06)),
        Part("trim", (0, 0.8, 1.72), (0.24, 0.24, 0.03)),
        *pair("black", (0.36, 1.06, 1.7), (0.5, 0.03, 0.03)),
        *pair("trim", (0.62, 2.06, 0), (0.04, 0.04, 2.8)),  # Dachgepäckträger
        *[part for z in (1.2, 0.4, -0.4, -1.2) for part in roof_bar(z)],
        Part("seat", (0.2, 2.17, -0.5), (0.6, 0.18, 0.7)),  # Koffer
        Part("black", (0.2, 2.17, -0.5), (0.62, 0.19, 0.06)),
        Part("trim", (-0.32, 2.13, -0.2), (0.3, 0.06, 1.9)),  # Surfbrett
        Part("body", (-0.32, 2.135, -0.2), (0.08, 0.062, 1.92)),
    ]


def roof_bar(z: float) -> list:
    return [Part("trim", (0, 2.07, z), (1.24, 0.03, 0.05)), *pair("trim", (0.62, 2.02, z), (0.04, 0.06, 0.05))]


def rover(data: dict) -> list:
    return [
        *seats(data, 0.66, 0.5),
        *plates(1.115, -1.09, 0.56, 0.6),
        *pair("black", (0.7, 0.45, 0.85), (0.5, 0.06, 0.06)),  # Achsen
        *pair("black", (0.7, 0.45, -0.85), (0.5, 0.06, 0.06)),
        *pair("trim", (0.48, 0.42, 0.85), (0.06, 0.34, 0.12)),
        *pair("trim", (0.48, 0.42, -0.85), (0.06, 0.34, 0.12)),
        *pair("trim", (0.63, 1.05, 0), (0.05, 0.05, 1.0)),
        *pair("trim", (0.63, 0.62, 0), (0.05, 0.05, 1.0)),
        Part("trim", (0, 1.88, 0.55), (1.3, 0.06, 0.06)),
        Part("black", (0, 1.8, 0.6), (0.9, 0.12, 0.08)),  # Lampen am Dach
        *pair("headlight", (0.32, 1.8, 0.645), (0.18, 0.09, 0.02)),
        *pair("headlight", (0.1, 1.8, 0.645), (0.18, 0.09, 0.02)),
        Part("black", (0, 0.86, 0.72), (0.7, 0.14, 0.2)),
        Part("solar", (0, 0.97, 0.7), (0.4, 0.2, 0.02), -LEAN),  # Bildschirm
        *pair("trim", (0.3, 1.0, -0.85), (0.2, 0.16, 0.3)),  # Kisten
        *pair("white", (0.2, 0.75, -1.08), (0.12, 0.26, 0.02)),
        Part("indicator", (-0.4, 2.6, -0.95), (0.06, 0.14, 0.06)),
        Part("trim", (0, 0.4, 1.12), (0.9, 0.08, 0.06)),
    ]


def battle(data: dict) -> list:
    return [
        *seats(data, 0.55, 0.05, "black"),
        *mirrors(0.72, 1.18, 0.5, "black"),
        *doors(0.753, 0.5, 1.1, 0.5, -0.86),
        *sills(0.78, 0.6, -0.7),
        *plates(-1.73, -1.73, 0.42, 0.42)[2:],
        *exhaust(0.35, 0.28, -1.7, both=True),
        *pair("trim", (0.82, 0.62, 0.2), (0.07, 0.07, 1.1)),  # Auspuff an den Seiten
        *pair("black", (0.82, 0.62, 0.78), (0.09, 0.09, 0.12)),
        *pair("grille", (0.5, 1.012, 0.95), (0.3, 0.02, 0.5)),
        Part("trim", (0, 1.1, 0.95), (0.42, 0.18, 0.5)),  # Kompressor
        Part("black", (0, 1.21, 0.95), (0.34, 0.06, 0.4)),
        Part("grille", (0, 1.1, 1.205), (0.36, 0.14, 0.02)),
        *pair("trim", (0.63, 1.34, -0.19), (0.07, 0.07, 1.26)),
        Part("trim", (0, 1.34, -0.82), (1.26, 0.07, 0.07)),
        Part("black", (0, 2.24, 0.52), (1.1, 0.14, 0.1)),  # Lampen am Dach
        *[part for x in (0.42, 0.14) for part in pair("headlight", (x, 2.24, 0.575), (0.2, 0.1, 0.02))],
        Part("trim", (0, 1.0, 1.505), (1.5, 0.05, 0.03)),
        *[part for z in (0.62, 1.38) for part in pair("trim", (0.7, 1.01, z), (0.06, 0.04, 0.06))],
        Part("black", (0, 1.18, -1.3), (0.62, 0.36, 0.36)),  # Ersatzrad
        Part("trim", (0, 1.18, -1.49), (0.2, 0.2, 0.03)),
        Part("body", (0, 1.35, -1.62), (1.5, 0.06, 0.26), LEAN),  # Heckflügel
        *pair("black", (0.6, 1.17, -1.55), (0.05, 0.36, 0.08)),
        *mouth(),
    ]


def armored(data: dict) -> list:
    return [
        *seats(data, 0.82, 0.05, "black"),
        *plates(1.935, -1.81, 0.5, 0.95),
        # Panzerplatten mit Kanten: vorne, an den Seiten und am Heck
        Part("body", (0, 1.02, 1.74), (1.62, 0.34, 0.1), LEAN),
        *pair("trim", (0.935, 1.05, -0.05), (0.03, 0.06, 1.5)),
        *pair("body", (0.935, 1.17, -0.05), (0.03, 0.16, 1.36)),
        *pair("body", (0.935, 0.92, -0.05), (0.03, 0.16, 1.36)),
        *[part for z in (-0.6, -0.05, 0.5) for part in pair("trim", (0.952, 1.17, z), (0.02, 0.05, 0.05))],
        *[part for z in (-0.6, -0.05, 0.5) for part in pair("trim", (0.952, 0.92, z), (0.02, 0.05, 0.05))],
        *pair("black", (0.93, 0.42, 0), (0.06, 0.12, 1.4)),  # Trittbretter
        # Schlitze vor der Scheibe und Gitter an den Seiten
        *[Part("black", (0, y, 0.72), (1.54, 0.05, 0.05)) for y in (1.14, 1.86)],
        Part("black", (0, 1.5, 0.71), (0.05, 0.72, 0.04)),
        *[part for z in (-0.35, 0.25) for part in pair("black", (0.89, 1.6, z), (0.03, 0.6, 0.04))],
        # Rammschutz mit Warnstreifen und Haken
        *pair("black", (0.72, 0.5, 1.94), (0.12, 0.44, 0.06)),
        *pair("warning", (0.45, 0.5, 1.94), (0.16, 0.1, 0.03)),
        *pair("grille", (0.42, 1.112, 1.15), (0.46, 0.02, 0.6)),
        *[Part("trim", (0, 1.115, z), (0.18, 0.03, 0.08)) for z in (0.9, 1.15, 1.4)],
        # Heck: Kisten, Kanister und Auspuff
        *pair("black", (0.5, 1.56, -1.3), (0.5, 0.12, 0.7)),
        Part("trim", (0, 1.58, -1.3), (0.34, 0.16, 0.5)),
        *pair("grille", (0.35, 1.2, -1.81), (0.3, 0.3, 0.02)),
        *exhaust(0.55, 0.4, -1.84, both=True),
        *mirrors(0.93, 1.42, 0.72, "black"),
        *turret(),
    ]


def turret() -> list:
    """Feinheiten am Turm: Kragen und Mündung der Laserkanone, dazu Luke, Raketenwerfer und Antenne."""
    gun = [
        Part("trim", (0, 2.27, 0.3), (0.3, 0.2, 0.12)),
        Part("trim", (0, 2.27, 0.62), (0.18, 0.18, 0.08)),
        Part("trim", (0, 2.27, 0.86), (0.18, 0.18, 0.08)),
        Part("mouth", (0, 2.27, 1.155), (0.08, 0.08, 0.02)),
    ]
    base = [
        Part("trim", (0.12, 2.415, -0.25), (0.32, 0.04, 0.32)),
        Part("black", (0.12, 2.44, -0.25), (0.12, 0.03, 0.2)),
        *pair("black", (0.6, 2.24, 0.306), (0.26, 0.24, 0.02)),
        *pair("trim", (0.42, 2.24, -0.1), (0.1, 0.12, 0.3)),
        Part("black", (-0.28, 2.6, -0.45), (0.03, 0.44, 0.03)),
        Part("indicator", (-0.28, 2.83, -0.45), (0.05, 0.05, 0.05)),
    ]
    return [replace(part, turret="gun") for part in gun] + [replace(part, turret="base") for part in base]


def mouth() -> list:
    """Feinheiten am Maul: Gaumen, Zunge, Zahnspitzen, Backenzähne, Nüstern und Scharniere."""
    frame = [
        *pair("black", (0.79, 0.61, 1.65), (0.17, 0.1, 0.1)),
        *pair("black", (0.79, 0.3, 1.65), (0.17, 0.1, 0.1)),
        Part("trim", (0, 0.695, 1.625), (1.44, 0.07, 0.1)),
    ]
    upper = [
        Part("mouth", (0, 0.592, 1.96), (1.5, 0.02, 0.54)),
        Part("warning", (0, 0.665, 2.283), (1.6, 0.09, 0.012), faces=("front",)),
        Part("black", (0, 0.733, 1.98), (0.5, 0.012, 0.58)),
        *pair("trim", (0.42, 0.76, 2.14), (0.2, 0.07, 0.16)),
        *pair("black", (0.42, 0.76, 2.222), (0.12, 0.04, 0.01)),
        *[tip for x in (0, 0.34, -0.34, 0.68, -0.68) for tip in tooth(x, 0.44, 2.19, -1)],
        *[part for z in (1.99, 1.81) for part in pair("white", (0.72, 0.54, z), (0.1, 0.12, 0.1))],
    ]
    lower = [
        Part("mouth", (0, 0.345, 1.88), (0.7, 0.05, 0.4)),
        Part("black", (0, 0.28, 2.263), (1.3, 0.05, 0.012)),
        *[tip for x in (0.17, -0.17, 0.51, -0.51) for tip in tooth(x, 0.5, 2.17, 1)],
        *pair("white", (0.7, 0.4, 1.9), (0.1, 0.12, 0.1)),
    ]
    return [
        replace(part, mouth=place)
        for place, parts in (("frame", frame), ("upper", upper), ("lower", lower))
        for part in parts
    ]


def tooth(x: float, y: float, z: float, up: int) -> list:
    """Spitze auf einem Zahn, der bei ``y`` endet; ``up`` = 1 zeigt nach oben, -1 nach unten."""
    return [
        Part("white", (x, y + up * 0.025, z), (0.1, 0.05, 0.1)),
        Part("white", (x, y + up * 0.065, z), (0.05, 0.03, 0.05)),
    ]


# ------------------------------------------------------------- Boote


def windscreen(width: float, bottom: float, top: float, z: float) -> list:
    """Schräge Scheibe mit Rahmen; ``z`` ist ihre Oberkante."""
    return [
        leaning("glass", 0, width - 0.1, bottom, top, z, True, 0.03),
        *[leaning("trim", x, 0.05, bottom, top, z, True, 0.06) for x in (width / 2 - 0.03, 0.03 - width / 2)],
    ]


def outboard(top: float, z: float) -> list:
    """Kleinteile am Außenborder: heller Streifen, Schaft und Schraube."""
    return [
        Part("white", (0, top - 0.14, z), (0.45, 0.05, 0.31)),
        Part("trim", (0, 0.12, z - 0.1), (0.1, 0.1, 0.22)),
        Part("black", (0, 0.12, z - 0.22), (0.3, 0.06, 0.03)),
        Part("black", (0, 0.12, z - 0.225), (0.06, 0.3, 0.03)),
    ]


def railing(x: float, y: float, front: float, back: float, posts: int) -> list:
    """Reling auf jeder Seite."""
    parts = pair("trim", (x, y + 0.16, (front + back) / 2), (0.035, 0.035, front - back))
    for index in range(posts):
        z = back + (front - back) * (index + 0.5) / posts
        parts += pair("trim", (x, y + 0.08, z), (0.03, 0.16, 0.03))
    return parts


def buoy(x: float, y: float, z: float) -> list:
    """Rettungsring an der Bordwand, links und rechts."""
    size = 0.32
    ring = 0.09
    edge = (size - ring) / 2
    return [
        *pair("white", (x, y + edge, z), (0.06, ring, size)),
        *pair("white", (x, y - edge, z), (0.06, ring, size)),
        *pair("taillight", (x, y, z + edge), (0.058, size - 2 * ring, ring)),
        *pair("taillight", (x, y, z - edge), (0.058, size - 2 * ring, ring)),
    ]


def speedboat(data: dict) -> list:
    return [
        *seats(data, 0.58, 0.5),
        *windscreen(1.34, 0.76, 1.12, 0.6),
        *outboard(0.95, -1.9),
        *pair("black", (0.2, 0.776, 0.98), (0.14, 0.012, 0.54)),  # Rallyestreifen
        *pair("black", (0.2, 0.876, -1.45), (0.14, 0.012, 0.48)),
        Part("black", (0, 0.74, 0.5), (1.2, 0.14, 0.3)),  # Armaturenbrett
        *pair("white", (0.752, 0.32, -0.25), (0.012, 0.1, 2.9)),
        *pair("trim", (0.45, 0.8, 1.15), (0.05, 0.05, 0.16)),  # Klampen
        *pair("grille", (0.4, 0.876, -1.4), (0.2, 0.015, 0.3)),
        Part("trim", (0, 0.62, 1.84), (0.06, 0.05, 0.2)),
    ]


def motorboat(data: dict) -> list:
    return [
        *seats(data, 0.63, 0.5),
        *outboard(0.95, -2.0),
        *railing(0.72, 0.82, 1.45, 1.05, 2),
        *buoy(0.835, 0.72, -0.55),
        *pair("black", (0.812, 0.5, 0.75), (0.012, 0.16, 0.3)),  # Bullaugen
        *pair("glass", (0.82, 0.5, 0.75), (0.012, 0.1, 0.24)),
        Part("black", (0, 0.86, 0.78), (1.3, 0.14, 0.3)),  # Armaturenbrett
        Part("black", (0, 1.35, 0.99), (0.04, 0.94, 0.05)),
        *pair("trim", (0.6, 1.98, -0.05), (0.04, 0.05, 1.8)),
        Part("solar", (0, 1.96, -0.2), (0.8, 0.03, 0.9)),
        Part("trim", (0, 2.08, 0.75), (0.05, 0.26, 0.05)),
        Part("white", (0, 2.24, 0.75), (0.1, 0.08, 0.1)),  # Topplicht
        *pair("trim", (0.4, 0.86, 1.3), (0.05, 0.07, 0.16)),
        Part("trim", (0, 0.68, 2.02), (0.06, 0.06, 0.2)),
        Part("seat", (0, 0.9, -1.55), (1.2, 0.05, 0.44)),
    ]


def fishingboat(data: dict) -> list:
    return [
        *seats(data, 0.65, 0.48),
        *buoy(0.875, 0.8, -0.6),
        *buoy(0.875, 0.8, -1.3),
        *pair("white", (0.853, 0.56, -0.3), (0.012, 0.1, 3.4)),
        Part("black", (0, 0.92, 1.12), (1.3, 0.14, 0.34)),  # Armaturenbrett
        Part("white", (0, 1.4, 1.35), (0.06, 0.94, 0.06)),
        Part("white", (0, 0.92, 1.33), (1.44, 0.1, 0.09)),
        *pair("white", (0.7, 0.94, 0.84), (0.07, 0.1, 0.9)),
        Part("body", (0, 2.04, 0.82), (1.64, 0.03, 1.34)),
        Part("headlight", (0, 2.12, 1.4), (0.24, 0.12, 0.1)),  # Suchscheinwerfer
        Part("black", (0, 2.1, 1.34), (0.3, 0.16, 0.06)),
        Part("indicator", (0, 2.72, 0.5), (0.1, 0.1, 0.1)),
        Part("body", (0.2, 2.56, 0.5), (0.34, 0.18, 0.02)),  # Flagge
        *railing(0.72, 0.87, 1.72, 1.4, 2),
        # Netz am Galgen, Kiste mit Fang
        *[Part("trim", (x, 1.5, -1.72), (0.02, 0.72, 0.02)) for x in (-0.45, -0.3, -0.15, 0, 0.15, 0.3, 0.45)],
        *[Part("trim", (0, y, -1.72), (1.2, 0.02, 0.02)) for y in (1.2, 1.35, 1.5, 1.65, 1.8)],
        Part("white", (0, 0.955, -1.78), (1.2, 0.02, 0.2)),
        *pair("solar", (0.35, 0.98, -1.76), (0.3, 0.06, 0.1)),
        Part("trim", (0, 0.76, 2.2), (0.08, 0.08, 0.22)),
        *pair("black", (0.5, 0.92, 1.6), (0.16, 0.1, 0.16)),
    ]


def duckboat(data: dict) -> list:
    """Entenboot: Federn, Flügel, Augen mit Glanz und ein offener Sitz."""
    parts = [
        *pair("white", (0.303, 1.2, 1.25), (0.012, 0.04, 0.04)),  # Glanz im Auge
        Part("black", (0, 1.02, 1.645), (0.34, 0.012, 0.012)),  # Schnabelspalt
        *pair("black", (0.06, 1.115, 1.47), (0.03, 0.01, 0.05)),  # Nasenlöcher
        Part("body", (0, 1.34, 1.06), (0.22, 0.06, 0.3)),  # Schopf
        Part("body", (0, 1.38, 0.94), (0.12, 0.05, 0.16)),
        Part("seat", (0, 0.705, -0.1), (0.64, 0.05, 0.46)),
        Part("seat", (0, 0.9, -0.36), (0.6, 0.34, 0.04)),
        Part("black", (0, 0.72, 0.62), (0.5, 0.16, 0.06)),  # Lenker
        *pair("trim", (0.2, 0.84, 0.5), (0.05, 0.05, 0.2)),
        *pair("white", (0.712, 0.2, -0.05), (0.012, 0.06, 1.88)),  # Wasserlinie
    ]
    # Federn auf den Flügeln, nach hinten kürzer
    for index, z in enumerate((0.18, -0.12, -0.42, -0.72)):
        parts += pair("body", (0.8, 0.56 - 0.03 * index, z), (0.03, 0.2, 0.24))
    parts += pair("body", (0.16, 0.86, -1.56), (0.1, 0.1, 0.18))
    return parts


DETAILS = {
    "classic": classic,
    "sports": sports,
    "sedan": sedan,
    "compact": compact,
    "van": van,
    "rover": rover,
    "battle": battle,
    "armored": armored,
    "speedboat": speedboat,
    "motorboat": motorboat,
    "fishingboat": fishingboat,
    "duckboat": duckboat,
}
# Diese Modelle haben schon Kotflügel oder keine
NO_FENDERS = ("compact", "rover")


def design(model: str, data: dict) -> list:
    """Alle Bauteile eines Modells."""
    parts = []
    lights = []
    for source in data["parts"]:
        note = source.get("note", "")
        part = Part(
            source["role"],
            tuple(source["center"]),
            tuple(source["size"]),
            mouth=source.get("mouth"),
            turret=source.get("turret"),
        )
        if part.role == "wheel":
            parts += wheel(part)
            if model not in NO_FENDERS:
                parts += fender(part, "black" if model == "battle" else "body")
        elif note == "Kabine":
            parts += cabin(part)
        elif note in ("Kühlergrill", "Lufteinlass"):
            parts.append(replace(part, role="grille"))
        elif model == "speedboat" and note == "Windschutzscheibe":
            continue  # im Pack schräg, siehe speedboat()
        elif note == "Solarzellen":
            parts.append(replace(part, role="solar"))
        elif part.role == "beak":
            # Dieselbe Farbe, und im Atlas für Bedrock ist kein Feld mehr frei
            parts.append(replace(part, role="indicator"))
        else:
            parts.append(part)
            lights.append(part)
    return parts + light_frames(lights) + DETAILS[model](data)
