"""
The shapes of the planes: sport, travel, cargo and combat plane.

Everything is as in ``ship_design.py``: blocks, +Z is the front, +X the left side, the pilot sits at x = z = 0. A plane stands
on wheels and has wings on both sides; it fits on the landing pads like the ships, so no corner is more than 3.8 blocks away
from its middle.
"""

from ship_design import Engine, both, box, console, container, nozzle, seat, shell, tube

PLANE_ENGINES = {
    "plane_sport": Engine(0, 1.02, -3.2, 0.42, "cyan", 1.8),
    "plane_travel": Engine(1.75, 0.62, -1.75, 0.34, "cyan", 1.17),
    "plane_cargo": Engine(2.0, 1.95, -1.55, 0.36, "orange", 0.9),
    "plane_combat": Engine(0.42, 0.95, -3.3, 0.36, "orange", 1.44),
}


def wheel(x, z, height=0.5) -> list:
    """A leg with a tire below, from the ground up to this height."""
    return (
        box("trim", x, (height + 0.3) / 2, z, 0.08, height - 0.3, 0.1)
        + tube_across("dark", x, 0.17, z, 0.17, 0.16)
        + box("trim", x, 0.17, z, 0.19, 0.12, 0.12)
    )


def tube_across(role, x, y, z, radius, width) -> list:
    """A tire: an octagon that stands across the plane."""
    flat = 2 * radius * 0.4142
    parts = []
    for index, (height, depth, angle) in enumerate(
        ((2 * radius, flat, 0), (flat, 2 * radius, 0), (2 * radius, flat, 45), (flat, 2 * radius, 45))
    ):
        parts += box(role, x, y, z, width - 0.012 * index, height, depth, "x", angle)
    return parts


def lamps(x, y, z) -> list:
    """Red on the left wing, green on the right, like real planes."""
    return box("red", x, y, z, 0.1, 0.12, 0.2) + box("green", -x, y, z, 0.1, 0.12, 0.2)


# ---------------------------------------------------------------- Sport: a needle with small swept wings and one engine

SPORT = (
    box("dark", 0, 0.54, -0.3, 0.7, 0.14, 4.4)
    + box("paint", 0, 0.8, -0.4, 1.12, 0.42, 4.0)
    + box("white", 0, 0.83, -0.4, 1.16, 0.1, 4.04)
    + box("paint", 0, 0.8, 1.95, 0.94, 0.36, 0.72)
    + box("paint", 0, 0.78, 2.56, 0.7, 0.28, 0.54)
    + box("white", 0, 0.77, 2.9, 0.5, 0.22, 0.2)
    + box("paint", 0, 0.76, 3.14, 0.34, 0.17, 0.32)
    + box("trim", 0, 0.76, 3.5, 0.07, 0.07, 0.44)
    # Collar and canopy
    + box("dark", 0, 1.03, 0.02, 1.08, 0.07, 2.1)
    + shell([(0.52, -0.86, 1.12, 1.06, 1.5), (0.46, -0.8, 0.78, 1.5, 1.88), (0.3, -0.62, 0.42, 1.88, 2.05)])
    + box("trim", 0, 2.06, -0.1, 0.07, 0.05, 1.0)
    + seat(0, -0.12)
    + console(0, 0.76, 0.6)
    # The back
    + box("paint", 0, 1.36, -1.1, 0.8, 0.66, 0.5)
    + box("paint", 0, 1.26, -1.75, 0.62, 0.5, 0.84)
    + nozzle(PLANE_ENGINES["plane_sport"], 1.1)
    + both(
        # Air intakes, wings in three steps to the back
        box("trim", 0.68, 0.94, -0.7, 0.3, 0.36, 1.3)
        + box("vent", 0.68, 0.94, -0.03, 0.22, 0.28, 0.03)
        + box("paint", 0.98, 0.72, -0.6, 0.9, 0.12, 1.7)
        + box("paint", 1.72, 0.725, -0.95, 0.72, 0.1, 1.2)
        + box("paint", 2.4, 0.73, -1.25, 0.76, 0.08, 0.84)
        + box("white", 0.98, 0.722, 0.29, 0.88, 0.09, 0.1)
        + box("white", 1.72, 0.727, -0.31, 0.7, 0.075, 0.1)
        + box("white", 2.4, 0.732, -0.79, 0.74, 0.06, 0.1)
        + box("trim", 1.55, 0.72, -1.72, 1.1, 0.05, 0.2)
        + box("paint", 2.8, 0.96, -1.4, 0.07, 0.54, 0.6)
        + box("white", 2.8, 1.25, -1.4, 0.08, 0.08, 0.62)
        # Tailplane high on the fin
        + box("paint", 0.52, 2.18, -3.02, 0.96, 0.07, 0.5)
        + box("white", 0.98, 2.185, -3.02, 0.1, 0.09, 0.52)
        + wheel(0.6, -0.9)
    )
    + box("paint", 0, 1.72, -2.72, 0.1, 0.92, 0.84)
    + box("white", 0, 1.95, -2.72, 0.12, 0.14, 0.86)
    + lamps(2.8, 0.73, -1.02)
    + wheel(0, 1.8)
)

# ---------------------------------------------------------------- Travel: a small airliner for seven

# The rows of seats behind the pilot
ROWS = (-0.86, -1.56, -2.26)

TRAVEL = (
    box("dark", 0, 0.5, -0.5, 1.5, 0.16, 5.0)
    + box("white", 0, 0.78, -0.55, 2.1, 0.46, 5.1)
    + box("paint", 0, 0.94, -0.55, 2.14, 0.12, 5.14)
    + box("white", 0, 1.08, 1.78, 1.6, 0.16, 0.5)
    + box("white", 0, 0.78, 2.26, 1.76, 0.42, 0.54)
    + box("paint", 0, 0.945, 2.24, 1.8, 0.11, 0.56)
    + box("white", 0, 0.76, 2.72, 1.36, 0.36, 0.42)
    + box("white", 0, 0.74, 3.08, 0.94, 0.28, 0.34)
    + box("paint", 0, 0.73, 3.34, 0.54, 0.19, 0.22)
    + both(box("yellow", 0.56, 0.78, 2.94, 0.18, 0.12, 0.04))
    # Cabin with a long roof
    + shell([(1.02, -2.52, 1.5, 1.02, 1.62), (0.94, -2.52, 1.12, 1.62, 2.06)])
    + both(
        [
            part
            for z in ROWS[:2]
            for part in box("white", 1.01, 1.32, z - 0.36, 0.07, 0.59, 0.16) + box("white", 0.93, 1.84, z - 0.36, 0.07, 0.43, 0.16)
        ]
        + box("white", 1.0, 1.32, 1.46, 0.08, 0.59, 0.1)
        + box("white", 0.92, 1.84, 1.08, 0.08, 0.43, 0.1)
        + box("white", 1.01, 1.54, -2.5, 0.08, 1.04, 0.2)
    )
    + box("white", 0, 2.12, -0.72, 1.94, 0.14, 3.66)
    + box("paint", 0, 2.2, -0.9, 0.9, 0.06, 3.2)
    + box("blue", 0, 2.26, 0.4, 0.2, 0.1, 0.2)
    + seat(0, -0.12)
    + both([part for z in ROWS for part in seat(0.5, z)])
    + console(0, 1.0, 1.5)
    # The tail gets smaller
    + box("white", 0, 1.56, -2.74, 1.7, 1.0, 0.44)
    + box("white", 0, 1.5, -3.06, 1.1, 0.72, 0.5)
    + box("paint", 0, 1.48, -3.36, 0.56, 0.4, 0.3)
    + box("paint", 0, 2.44, -3.0, 0.12, 0.96, 0.84)
    + box("white", 0, 2.66, -3.0, 0.14, 0.16, 0.86)
    + both(
        box("paint", 0.92, 1.62, -3.06, 1.0, 0.08, 0.56)
        + box("white", 1.4, 1.625, -3.06, 0.1, 0.1, 0.58)
        # Wide wings with an engine below each
        + box("white", 1.6, 0.84, -0.7, 1.3, 0.14, 1.7)
        + box("white", 2.6, 0.85, -0.9, 0.9, 0.11, 1.2)
        + box("white", 3.24, 0.86, -1.0, 0.52, 0.08, 0.8)
        + box("trim", 1.9, 0.83, -1.62, 1.6, 0.05, 0.22)
        + box("paint", 3.48, 1.08, -1.04, 0.08, 0.5, 0.66)
        + tube("paint", 1.75, 0.62, -0.5, 0.36, 1.5)
        + tube("trim", 1.75, 0.62, 0.27, 0.38, 0.1)
        + tube("vent", 1.75, 0.62, 0.32, 0.28, 0.03)
        + nozzle(PLANE_ENGINES["plane_travel"], 0.5)
        + wheel(0.8, -1.2)
    )
    + lamps(3.48, 0.87, -0.64)
    + wheel(0, 1.7)
)

# ---------------------------------------------------------------- Cargo: a thick body below the wings, a ramp at the back

CARGO = (
    box("dark", 0, 0.42, -0.35, 2.1, 0.2, 5.5)
    + box("paint", 0, 0.76, -0.3, 2.5, 0.5, 5.2)
    + both(box("stripes", 1.27, 0.62, -0.9, 0.06, 0.2, 3.6))
    + box("paint", 0, 0.74, 2.52, 2.1, 0.44, 0.5)
    + box("trim", 0, 0.7, 2.88, 1.6, 0.34, 0.3)
    + both(box("yellow", 0.6, 0.72, 3.04, 0.3, 0.14, 0.04))
    # Cab
    + shell([(1.16, -0.7, 1.7, 1.02, 1.62), (1.08, -0.7, 1.34, 1.62, 2.1)])
    + both(
        box("paint", 1.15, 1.32, -0.6, 0.1, 0.62, 0.24)
        + box("paint", 1.07, 1.86, -0.6, 0.1, 0.47, 0.24)
        + box("paint", 1.14, 1.32, 1.66, 0.1, 0.59, 0.1)
        + box("paint", 1.06, 1.86, 1.3, 0.1, 0.47, 0.1)
    )
    + box("paint", 0, 2.17, 0.3, 2.24, 0.15, 2.14)
    + seat(0, -0.12)
    + both(seat(0.7, -0.12))
    + console(0, 1.1, 1.8)
    # Hold: ribs, and the load shows through the open sides
    + box("paint", 0, 2.17, -1.85, 2.4, 0.15, 2.1)
    + [
        part
        for z in (-0.88, -1.86, -2.84)
        for part in both(box("paint", 1.18, 1.55, z, 0.12, 1.1, 0.16)) + box("paint", 0, 2.27, z, 2.44, 0.08, 0.18)
    ]
    + container("container_paint", 0.54, 1.5, -1.4, 0.98, 0.94, 0.84)
    + container("container", -0.54, 1.5, -1.4, 0.98, 0.94, 0.84)
    + container("crate", 0.5, 1.36, -2.35, 0.8, 0.66, 0.76)
    + container("container", -0.5, 1.4, -2.35, 0.86, 0.74, 0.76)
    # The ramp at the back
    + box("dark", 0, 0.62, -3.08, 2.1, 0.1, 0.56, "x", -22.5)
    # Tail above it
    + box("paint", 0, 2.36, -2.95, 1.0, 0.3, 1.0)
    + box("paint", 0, 2.88, -3.05, 0.14, 0.78, 0.9)
    + box("white", 0, 3.06, -3.05, 0.16, 0.16, 0.92)
    + both(
        box("paint", 0.9, 3.28, -3.05, 1.66, 0.09, 0.66)
        + box("white", 1.68, 3.285, -3.05, 0.12, 0.11, 0.68)
        # High wings
        + box("paint", 1.5, 2.38, -0.6, 3.0, 0.15, 1.5)
        + box("paint", 3.24, 2.39, -0.7, 0.5, 0.11, 1.1)
        + box("white", 3.4, 2.4, -0.7, 0.12, 0.14, 1.12)
        + box("trim", 1.9, 2.37, -1.44, 2.6, 0.06, 0.22)
        # Engines below them
        + tube("dark", 2.0, 1.95, -0.3, 0.38, 1.6)
        + box("paint", 2.0, 2.24, -0.4, 0.4, 0.2, 1.6)
        + tube("trim", 2.0, 1.95, 0.52, 0.4, 0.1)
        + tube("vent", 2.0, 1.95, 0.57, 0.3, 0.03)
        + nozzle(PLANE_ENGINES["plane_cargo"], 0.5)
        # Wheels in boxes at the sides
        + box("trim", 1.34, 0.5, -1.1, 0.3, 0.3, 1.5)
        + wheel(1.34, -0.75, 0.4)
        + wheel(1.34, -1.45, 0.4)
    )
    + box("orange", 0, 2.52, 0.0, 0.22, 0.12, 0.22)
    + lamps(3.52, 2.39, -0.5)
    + wheel(0.2, 2.1, 0.4)
    + wheel(-0.2, 2.1, 0.4)
)

# ---------------------------------------------------------------- Combat: two tails, small wings in front, rockets below

COMBAT = (
    box("dark", 0, 0.53, -0.4, 0.9, 0.12, 4.14)
    + box("hull", 0, 0.8, -0.5, 1.16, 0.44, 4.4)
    + box("paint", 0, 0.82, 1.96, 0.98, 0.37, 0.6)
    + box("paint", 0, 0.8, 2.46, 0.76, 0.3, 0.5)
    + box("hull", 0, 0.78, 2.84, 0.54, 0.24, 0.36)
    + box("dark", 0, 0.77, 3.18, 0.32, 0.16, 0.42)
    + box("trim", 0, 0.77, 3.52, 0.07, 0.07, 0.34)
    + box("paint", 0, 1.01, 1.5, 0.72, 0.1, 1.2)
    # Two seats, one behind the other
    + box("dark", 0, 1.04, -0.3, 1.12, 0.07, 2.6)
    + shell([(0.52, -1.52, 1.0, 1.07, 1.5), (0.46, -1.46, 0.7, 1.5, 1.88), (0.3, -1.3, 0.36, 1.88, 2.05)])
    + box("trim", 0, 2.06, -0.47, 0.07, 0.05, 1.7)
    + both(box("trim", 0.5, 1.46, -0.47, 0.06, 0.8, 0.08))
    + seat(0, -0.12)
    + seat(0, -0.98)
    + console(0, 0.72, 0.6)
    + box("paint", 0, 1.34, -1.84, 0.84, 0.58, 0.66)
    + box("paint", 0, 1.22, -2.5, 0.56, 0.36, 0.7)
    + both(
        # Air intakes along the body
        box("hull", 0.8, 0.86, -0.85, 0.48, 0.52, 2.3)
        + box("vent", 0.8, 0.86, 0.31, 0.38, 0.4, 0.03)
        + box("paint", 0.8, 1.13, -0.85, 0.5, 0.06, 2.32)
        # Small wings in front
        + box("paint", 0.86, 0.9, 1.2, 0.9, 0.07, 0.5)
        + box("white", 1.27, 0.905, 1.2, 0.1, 0.09, 0.52)
        # Wings in three steps
        + box("paint", 1.34, 0.78, -1.25, 0.8, 0.14, 1.9)
        + box("paint", 1.98, 0.785, -1.5, 0.6, 0.12, 1.4)
        + box("paint", 2.58, 0.79, -1.7, 0.7, 0.1, 1.0)
        + box("yellow_paint", 1.98, 0.787, -0.76, 0.58, 0.1, 0.1)
        + box("yellow_paint", 2.58, 0.792, -1.16, 0.68, 0.08, 0.1)
        + box("dark", 1.9, 0.775, -2.24, 1.6, 0.05, 0.16)
        # Cannons at the tips
        + tube("dark", 2.95, 0.8, -1.35, 0.13, 1.5)
        + tube("trim", 2.95, 0.8, -0.9, 0.16, 0.16)
        + tube("trim", 2.95, 0.8, -0.35, 0.07, 0.6)
        + tube("red", 2.95, 0.8, -0.04, 0.05, 0.05)
        # A rocket below each wing
        + box("trim", 1.7, 0.66, -1.1, 0.08, 0.14, 0.6)
        + tube("white", 1.7, 0.52, -1.0, 0.1, 1.3)
        + tube("red", 1.7, 0.52, -0.28, 0.07, 0.16)
        + box("dark", 1.7, 0.52, -1.6, 0.34, 0.03, 0.2)
        # Two tails and the wings between them
        + box("paint", 0.95, 1.56, -2.7, 0.1, 1.0, 0.9, "z", -22.5)
        + box("yellow_paint", 1.1, 1.92, -2.7, 0.11, 0.16, 0.91, "z", -22.5)
        + box("paint", 1.2, 0.95, -2.93, 0.9, 0.08, 0.7)
        + nozzle(PLANE_ENGINES["plane_combat"], 1.0)
        + wheel(0.62, -1.2)
    )
    + wheel(0, 1.7)
)

# The color a plane has when it is new, as in the plugin (ShipKind)
PLANES = {
    "plane_sport": (SPORT, "yellow"),
    "plane_travel": (TRAVEL, "light_blue"),
    "plane_cargo": (CARGO, "green"),
    "plane_combat": (COMBAT, "gray"),
}
