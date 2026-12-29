"""
The shapes of the spaceships: scout, rescue ship, freighter and fighter.

All coordinates are in blocks like in the plugin (``ship-models.json`` in CyberEnte-Space, whose simple boxes players
without the pack see): +Z is the front, +X the left side, Y goes up from the ground; the pilot sits at x = z = 0. Shape,
seats and size are the same there, here are more and finer parts.

Rotations are multiples of 22.5 degrees, right-handed around an axis of the ship.
"""

import math
from dataclasses import astuple, dataclass, replace

# Faces that would lie exactly on each other flicker: such parts differ by this much
GAP = 0.006


@dataclass(frozen=True)
class Part:
    role: str
    center: tuple
    size: tuple
    # Rotation around "x", "y" or "z" through the pivot (None = the center)
    axis: str = "x"
    angle: float = 0
    pivot: tuple = None
    # Only these faces ("+x", "-x", "+y", "-y", "+z", "-z"); None = all six
    faces: tuple = None


def box(role, x, y, z, width, height, depth, axis="x", angle=0, pivot=None, faces=None) -> list:
    return [Part(role, (x, y, z), (width, height, depth), axis, angle, pivot, faces)]


def both(parts: list) -> list:
    """The parts on the left side, and their mirror image on the right."""
    swap = {"+x": "-x", "-x": "+x"}
    mirrored = []
    for part in parts:
        x, y, z = part.center
        pivot = part.pivot and (-part.pivot[0], *part.pivot[1:])
        faces = part.faces and tuple(swap.get(face, face) for face in part.faces)
        angle = part.angle if part.axis == "x" else -part.angle
        mirrored.append(replace(part, center=(-x, y, z), pivot=pivot, faces=faces, angle=angle))
    return parts + mirrored


def tube(role, x, y, z, radius, length) -> list:
    """An octagonal tube along the ship, of boxes that cross each other."""
    flat = 2 * radius * math.tan(math.radians(22.5))
    parts = []
    for index, (width, height, angle) in enumerate(
        ((2 * radius, flat, 0), (flat, 2 * radius, 0), (2 * radius, flat, 45), (flat, 2 * radius, 45))
    ):
        parts += box(role, x, y, z, width, height, length - 2 * index * GAP, "z", angle)
    return parts


@dataclass(frozen=True)
class Engine:
    """The nozzles of a ship end at z. The one at x is there on both sides, unless it is in the middle."""

    x: float
    y: float
    z: float
    radius: float
    glow: str
    # Of the ship in blocks per tick, 0.9 times the pace in the plugin (ShipKind)
    top_speed: float

    def nozzles(self) -> list:
        """The middle of each opening, a little outside of the glow in it."""
        return [(x, self.y, self.z - 0.05) for x in sorted({self.x, -self.x})]

    def width(self) -> float:
        """Of the glow."""
        return 2 * self.radius * NOZZLE


NOZZLE = 0.72
ENGINES = {
    "ship_scout": Engine(0, 0.98, -2.42, 0.5, "cyan", 1.62),
    "ship_rescue": Engine(0.72, 1.3, -3.2, 0.36, "cyan", 0.81),
    "ship_freighter": Engine(0.8, 0.5, -3.4, 0.27, "orange", 0.54),
    "ship_fighter": Engine(0.5, 0.92, -3.1, 0.42, "orange", 1.17),
}


def engine(ship: str, length: float) -> list:
    return nozzle(ENGINES[ship], length)


def nozzle(of: Engine, length: float) -> list:
    """The end of an engine: a tube with a ring around it and a glow inside."""
    x, y, z, radius, glow, _ = astuple(of)
    middle = z + length / 2
    return (
        tube("dark", x, y, middle, radius, length)
        + tube("trim", x, y, z + length - 0.1, radius + 0.05, 0.12)
        + tube("trim", x, y, z + 0.09, radius + 0.04, 0.1)
        + tube(glow, x, y, z - 0.01, radius * NOZZLE, 0.03)
    )


def shell(tiers: list, role: str = "glass") -> list:
    """
    A canopy as hollow shell of panes that are seen from outside only: riders have a free view.

    A tier is (half width, back, front, bottom, top).
    """
    parts = []
    for index, (half, back, front, bottom, top) in enumerate(tiers):
        middle, height, depth = (back + front) / 2, top - bottom, front - back
        y = (bottom + top) / 2
        parts += box(role, half, y, middle, 0, height, depth, faces=("+x",))
        parts += box(role, -half, y, middle, 0, height, depth, faces=("-x",))
        parts += box(role, 0, y, front, 2 * half, height, 0, faces=("+z",))
        parts += box(role, 0, y, back, 2 * half, height, 0, faces=("-z",))
        if index + 1 == len(tiers):
            parts += box(role, 0, top, middle, 2 * half, 0, depth, faces=("+y",))
            continue
        # The roof around the next tier
        half2, back2, front2 = tiers[index + 1][:3]
        for low, high in ((back, back2), (front2, front)):
            if high - low > 1e-6:
                parts += box(role, 0, top, (low + high) / 2, 2 * half, 0, high - low, faces=("+y",))
        side = half - half2
        if side > 1e-6:
            parts += both(box(role, half2 + side / 2, top, (back2 + front2) / 2, side, 0, front2 - back2, faces=("+y",)))
    return parts


def seat(x, z) -> list:
    return box("seat", x, 0.98, z - 0.02, 0.56, 0.12, 0.5) + box("seat", x, 1.28, z - 0.3, 0.56, 0.6, 0.1)


def console(x, z, width) -> list:
    """The board in front of the pilot with its screen."""
    return box("dark", x, 1.12, z, width, 0.18, 0.24) + box("screen", x, 1.24, z - 0.02, width * 0.8, 0.02, 0.18)


# ---------------------------------------------------------------- Scout: a small dart with one big engine

SCOUT = (
    box("dark", 0, 0.5, -0.3, 1.1, 0.16, 2.8)
    + box("paint", 0, 0.73, -0.35, 1.6, 0.34, 2.7)
    + box("paint", 0, 0.95, -0.5, 1.36, 0.14, 2.2)
    + box("paint", 0, 0.74, 1.3, 1.24, 0.3, 0.62)
    + box("white", 0, 0.73, 1.72, 1.0, 0.25, 0.3)
    + box("paint", 0, 0.72, 2.05, 0.74, 0.22, 0.42)
    + box("dark", 0, 0.7, 2.38, 0.42, 0.14, 0.3)
    + both(box("cyan", 0.42, 0.76, 1.875, 0.14, 0.08, 0.04))
    # Collar and canopy
    + box("dark", 0, 1.03, 0.06, 1.3, 0.06, 1.9)
    + shell([(0.58, -0.82, 0.98, 1.06, 1.52), (0.52, -0.78, 0.74, 1.52, 1.9), (0.36, -0.62, 0.44, 1.9, 2.08)])
    + box("trim", 0, 2.09, -0.09, 0.07, 0.05, 1.08)
    + seat(0, -0.12)
    + console(0, 0.72, 0.66)
    # The back slopes down behind the head
    + box("paint", 0, 1.36, -1.02, 0.96, 0.7, 0.4)
    + box("dark", 0, 1.3, -1.36, 0.7, 0.5, 0.36)
    # Swept wings with winglets
    + both(
        box("paint", 1.34, 0.74, -0.86, 1.6, 0.11, 0.95, "y", 22.5)
        + box("white", 1.5, 0.745, -0.55, 1.3, 0.13, 0.12, "y", 22.5)
        + box("trim", 1.22, 0.735, -1.36, 1.3, 0.07, 0.16, "y", 22.5)
        + box("paint", 2.1, 1.0, -1.3, 0.09, 0.74, 0.66, "z", -22.5)
        + box("white", 2.22, 1.28, -1.3, 0.1, 0.14, 0.67, "z", -22.5)
        # Air intake
        + box("trim", 0.92, 0.88, -0.1, 0.34, 0.34, 0.9)
        + box("vent", 0.92, 0.88, 0.36, 0.26, 0.26, 0.03)
    )
    + box("red", 2.02, 0.7, -0.93, 0.1, 0.1, 0.12)
    + box("green", -2.02, 0.7, -0.93, 0.1, 0.1, 0.12)
    + box("paint", 0, 1.74, -1.72, 0.1, 0.74, 0.62, "x", -22.5)
    + box("white", 0, 2.0, -1.83, 0.11, 0.14, 0.63, "x", -22.5)
    + engine("ship_scout", 1.0)
    + both(box("trim", 0.58, 0.05, -0.2, 0.12, 0.1, 2.2) + box("dark", 0.58, 0.27, 0.45, 0.09, 0.36, 0.12) + box("dark", 0.58, 0.27, -0.95, 0.09, 0.36, 0.12))
)

# ---------------------------------------------------------------- Rescue ship: a flying ambulance with four boxes


def rescue_box(z) -> list:
    """One of the four boxes for animals, with a light above the glass."""
    return (
        box("dark", 1.8, 0.42, z, 0.72, 0.14, 1.16)
        + box("paint", 1.8, 1.13, z, 0.74, 0.1, 1.18)
        + box("green", 1.8, 1.2, z, 0.5, 0.04, 0.12)
        + box("trim", 1.56, 0.78, z, 0.18, 0.6, 1.1)
        + box("glass_green", 1.9, 0.78, z, 0.48, 0.58, 1.06, faces=("+x", "+z", "-z"))
        + box("trim", 2.12, 0.78, z + 0.54, 0.06, 0.6, 0.06)
        + box("trim", 2.12, 0.78, z - 0.54, 0.06, 0.6, 0.06)
        + box("cushion", 1.88, 0.51, z, 0.46, 0.05, 1.0)
    )


RESCUE = (
    box("dark", 0, 0.42, -0.3, 2.3, 0.18, 4.8)
    + box("paint", 0, 0.7, -0.3, 2.94, 0.42, 5.0)
    + box("signal", 0, 0.97, -0.3, 2.98, 0.13, 5.04)
    + box("paint", 0, 0.72, 2.4, 2.4, 0.4, 0.5)
    + box("signal", 0, 0.93, 2.34, 2.42, 0.06, 0.52)
    + box("paint", 0, 0.68, 2.8, 1.8, 0.3, 0.42)
    + box("trim", 0, 0.52, 3.0, 1.9, 0.12, 0.14)
    + both(box("yellow", 0.62, 0.7, 3.02, 0.36, 0.13, 0.04))
    # Cabin with six seats
    + shell([(1.36, -1.72, 1.24, 1.03, 1.62), (1.3, -1.72, 0.94, 1.62, 2.08)])
    + both(
        box("paint", 1.35, 1.56, -1.72, 0.12, 1.06, 0.14)
        + box("paint", 1.35, 1.56, -0.42, 0.08, 1.06, 0.12)
        + box("paint", 1.33, 1.32, 1.2, 0.1, 0.58, 0.1)
        + box("paint", 1.27, 1.84, 0.92, 0.1, 0.5, 0.1)
    )
    + box("paint", 0, 2.14, -0.42, 2.72, 0.12, 2.8)
    + box("heart", 0, 2.215, -0.6, 1.4, 0.03, 1.4)
    + both(box("trim", 0.86, 2.23, 0.62, 0.62, 0.06, 0.32) + box("blue", 0.86, 2.32, 0.62, 0.52, 0.14, 0.22))
    + seat(0, -0.12)
    + both(seat(0.88, -0.12) + seat(0.88, -1.22))
    + seat(0, -1.22)
    + console(0, 0.98, 2.2)
    # Machine room
    + box("paint", 0, 1.5, -2.24, 2.62, 1.0, 1.02)
    + box("signal", 0, 1.72, -2.24, 2.66, 0.12, 1.05)
    + box("vent", 0, 2.02, -2.24, 1.6, 0.05, 0.6)
    + both(box("heart", 1.325, 1.36, -2.24, 0.03, 0.56, 0.56))
    + both(engine("ship_rescue", 0.55))
    + box("heart", 0, 1.32, -2.765, 0.52, 0.52, 0.03)
    + both(rescue_box(1.14) + rescue_box(-1.28))
    + both(box("trim", 0.95, 0.05, -0.2, 0.16, 0.1, 3.8) + box("dark", 0.95, 0.24, 1.0, 0.12, 0.34, 0.16) + box("dark", 0.95, 0.24, -1.5, 0.12, 0.34, 0.16))
)

# ---------------------------------------------------------------- Freighter: a wide deck full of containers


def container(role, x, y, z, width, height, depth) -> list:
    """A box of corrugated metal with a frame."""
    parts = box(role, x, y, z, width - 0.06, height - 0.06, depth - 0.06)
    for sx in (1, -1):
        for sz in (1, -1):
            parts += box("trim", x + sx * (width / 2 - 0.05), y, z + sz * (depth / 2 - 0.05), 0.1, height, 0.1)
        for sy in (1, -1):
            parts += box("trim", x + sx * (width / 2 - 0.045), y + sy * (height / 2 - 0.045), z, 0.08, 0.08, depth - 0.2)
    for sz in (1, -1):
        for sy in (1, -1):
            parts += box("trim", x, y + sy * (height / 2 - 0.045), z + sz * (depth / 2 - 0.045), width - 0.2, 0.08, 0.08)
    return parts


FREIGHTER = (
    box("dark", 0, 0.48, 0, 2.6, 0.28, 6.0)
    + box("trim", 0, 0.68, 0, 2.96, 0.12, 6.3)
    + both(box("stripes", 1.44, 0.5, 0, 0.1, 0.24, 3.3))
    + box("stripes", 0, 0.5, 3.1, 2.4, 0.24, 0.1)
    # Cab
    + box("paint", 0, 1.0, 0.1, 2.24, 0.52, 2.7)
    + box("paint", 0, 0.94, 1.56, 1.9, 0.38, 0.24)
    + both(box("yellow", 0.66, 0.98, 1.69, 0.34, 0.16, 0.04))
    + box("vent", 0, 0.94, 1.69, 0.6, 0.2, 0.03)
    + shell([(1.06, -1.2, 1.4, 1.26, 1.76), (1.0, -1.2, 1.12, 1.76, 2.08)])
    + both(
        box("paint", 1.05, 1.67, -1.18, 0.1, 0.84, 0.14)
        + box("paint", 1.05, 1.67, -0.42, 0.06, 0.84, 0.12)
        + box("paint", 1.03, 1.5, 1.36, 0.08, 0.5, 0.1)
        + box("paint", 0.97, 1.92, 1.1, 0.08, 0.34, 0.1)
    )
    + box("paint", 0, 2.14, -0.08, 2.2, 0.13, 2.42)
    + box("dark", 0, 2.23, 0.72, 1.3, 0.06, 0.22)
    + box("orange", 0.44, 2.3, 0.72, 0.24, 0.1, 0.16)
    + box("orange", -0.44, 2.3, 0.72, 0.24, 0.1, 0.16)
    + box("orange", 0, 2.3, 0.72, 0.24, 0.1, 0.16)
    + box("trim", -0.86, 2.5, -1.0, 0.05, 0.6, 0.05)
    + box("red", -0.86, 2.82, -1.0, 0.09, 0.08, 0.09)
    + seat(0, -0.12)
    + seat(0, -0.92)
    + console(0, 1.02, 1.8)
    # Load
    + container("container_paint", 0.76, 1.56, -2.3, 1.46, 1.64, 1.86)
    + container("container", -0.76, 1.3, -2.3, 1.46, 1.12, 1.86)
    + container("crate", -0.86, 2.13, -2.0, 0.86, 0.5, 0.86)
    + container("container", 0.76, 1.07, 2.42, 1.34, 0.66, 1.16)
    + container("container_paint", -0.76, 1.07, 2.42, 1.34, 0.66, 1.16)
    # Four lifting engines and two at the back
    + both(
        [
            part
            for z in (2.3, -2.3)
            for part in (
                box("paint", 1.62, 0.62, z, 0.46, 0.34, 1.1)
                + box("dark", 1.62, 0.4, z, 0.52, 0.14, 1.2)
                + box("green", 1.62, 0.32, z, 0.36, 0.05, 0.9)
                + box("trim", 1.62, 0.82, z, 0.34, 0.06, 0.8)
            )
        ]
    )
    + both(engine("ship_freighter", 0.42))
    + both(box("dark", 0.95, 0.16, 1.7, 0.24, 0.36, 0.3) + box("trim", 0.95, 0.04, 1.7, 0.46, 0.08, 0.56) + box("dark", 0.95, 0.16, -1.7, 0.24, 0.36, 0.3) + box("trim", 0.95, 0.04, -1.7, 0.46, 0.08, 0.56))
)

# ---------------------------------------------------------------- Fighter: a long nose, delta wings, two cannons

FIGHTER = (
    box("dark", 0, 0.52, -0.3, 0.9, 0.14, 3.8)
    + box("hull", 0, 0.78, -0.4, 1.14, 0.44, 4.2)
    + box("paint", 0, 0.8, 1.86, 0.96, 0.36, 0.62)
    + box("paint", 0, 0.78, 2.38, 0.74, 0.29, 0.56)
    + box("white", 0, 0.77, 2.72, 0.58, 0.24, 0.2)
    + box("paint", 0, 0.76, 2.96, 0.44, 0.2, 0.36)
    + box("dark", 0, 0.75, 3.28, 0.22, 0.12, 0.36)
    + box("paint", 0, 0.99, 1.4, 0.7, 0.1, 1.2)
    # Two seats, one behind the other
    + box("dark", 0, 1.03, -0.3, 1.12, 0.07, 2.6)
    + shell([(0.52, -1.52, 1.0, 1.06, 1.5), (0.46, -1.46, 0.7, 1.5, 1.88), (0.3, -1.3, 0.36, 1.88, 2.05)])
    + box("trim", 0, 2.06, -0.47, 0.07, 0.05, 1.7)
    + both(box("trim", 0.5, 1.46, -0.47, 0.06, 0.8, 0.08))
    + box("trim", 0, 1.88, -0.47, 0.9, 0.06, 0.08)
    + seat(0, -0.12)
    + seat(0, -0.98)
    + console(0, 0.72, 0.6)
    + box("paint", 0, 1.36, -1.76, 0.8, 0.62, 0.5)
    + box("dark", 0, 1.26, -2.2, 0.5, 0.42, 0.5)
    + both(
        # Air intakes along the body
        box("hull", 0.78, 0.84, -0.7, 0.46, 0.5, 2.0)
        + box("vent", 0.78, 0.84, 0.31, 0.36, 0.38, 0.03)
        + box("paint", 0.78, 1.1, -0.7, 0.48, 0.06, 2.02)
        # Delta wing in two steps
        + box("paint", 1.5, 0.76, -1.05, 1.5, 0.13, 1.5, "y", 22.5)
        + box("paint", 2.1, 0.76, -1.55, 1.5, 0.1, 0.8, "y", 22.5)
        + box("white", 1.82, 0.775, -0.58, 1.5, 0.12, 0.12, "y", 22.5)
        + box("dark", 1.5, 0.75, -1.93, 1.5, 0.07, 0.2, "y", 22.5)
        # Cannons
        + tube("dark", 2.5, 0.8, -0.95, 0.15, 1.7)
        + tube("trim", 2.5, 0.8, -0.35, 0.18, 0.16)
        + tube("trim", 2.5, 0.8, -1.3, 0.18, 0.2)
        + tube("trim", 2.5, 0.8, 0.2, 0.09, 0.7)
        + tube("red", 2.5, 0.8, 0.56, 0.06, 0.06)
        # Tail
        + box("paint", 0.98, 1.62, -2.3, 0.1, 1.0, 0.86, "z", -22.5)
        + box("yellow_paint", 1.13, 1.98, -2.3, 0.11, 0.16, 0.87, "z", -22.5)
        + engine("ship_fighter", 1.2)
        + box("dark", 0.42, 0.24, -1.3, 0.1, 0.44, 0.12)
        + box("trim", 0.42, 0.05, -1.3, 0.18, 0.1, 0.5)
    )
    + box("dark", 0, 0.24, 1.5, 0.1, 0.44, 0.12)
    + box("trim", 0, 0.05, 1.5, 0.18, 0.1, 0.5)
)

# The color a ship has when it is new, as in the plugin (ShipKind)
SHIPS = {
    "ship_scout": (SCOUT, "cyan"),
    "ship_rescue": (RESCUE, "white"),
    "ship_freighter": (FREIGHTER, "orange"),
    "ship_fighter": (FIGHTER, "red"),
}
