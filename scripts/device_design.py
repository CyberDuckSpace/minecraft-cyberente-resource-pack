"""
The shapes of the devices players hold (Java only): gravity laser, laser gun, laser rifle, mining drill and mining laser.

Like the spaceships: +Z is the front, +X the left side, Y goes up. The hand is around (0, 0, 0). They are drawn twice as
large as they are held, so their textures have finer pixels: one block here is half a block in the hand.
"""

from ship_design import both, box, tube


def grip(role="dark", angle=22.5, length=0.5, y=-0.02) -> list:
    """Leans back below the body."""
    return box(role, 0, y, 0, 0.17, length, 0.24, "x", angle) + box("trim", 0, y - length / 2, -0.1, 0.19, 0.06, 0.26, "x", angle)


def trigger(z=0.22, y=0.1) -> list:
    return (
        box("trim", 0, y - 0.14, z + 0.02, 0.06, 0.03, 0.26)
        + box("trim", 0, y - 0.04, z + 0.14, 0.06, 0.2, 0.03)
        + box("signal", 0, y, z - 0.02, 0.05, 0.14, 0.04, "x", -22.5)
    )


# A pistol: a green cell in the body, cooling rings and a glowing muzzle
LASER_GUN = (
    grip()
    + trigger()
    + box("hull", 0, 0.34, 0.16, 0.24, 0.24, 0.8)
    + box("white", 0, 0.47, 0.08, 0.17, 0.05, 0.6)
    + box("dark", 0, 0.24, 0.3, 0.2, 0.08, 0.5)
    + box("dark", 0, 0.34, -0.27, 0.2, 0.19, 0.08)
    + both(box("green", 0.122, 0.35, 0.14, 0.02, 0.1, 0.32) + box("trim", 0.125, 0.35, -0.12, 0.025, 0.15, 0.05) + box("trim", 0.125, 0.35, 0.4, 0.025, 0.15, 0.05))
    # Barrel with rings
    + tube("dark", 0, 0.35, 0.74, 0.075, 0.4)
    + tube("trim", 0, 0.35, 0.64, 0.115, 0.05)
    + tube("trim", 0, 0.35, 0.76, 0.115, 0.05)
    + tube("hull", 0, 0.35, 0.92, 0.12, 0.1)
    + tube("green", 0, 0.35, 0.965, 0.07, 0.05)
    # Sights
    + box("dark", 0, 0.52, -0.16, 0.12, 0.07, 0.06)
    + box("green", 0, 0.52, 0.34, 0.03, 0.06, 0.05)
)

# The big brother of the pistol: stock, scope, a green cell below and a long barrel
LASER_RIFLE = (
    grip()
    + trigger()
    + box("hull", 0, 0.34, 0.26, 0.26, 0.28, 1.1)
    + box("white", 0, 0.49, 0.2, 0.18, 0.05, 0.9)
    + box("dark", 0, 0.2, 0.42, 0.22, 0.08, 0.66)
    # Stock
    + box("dark", 0, 0.34, -0.42, 0.16, 0.16, 0.36)
    + box("hull", 0, 0.29, -0.74, 0.18, 0.28, 0.36)
    + box("white", 0, 0.445, -0.72, 0.13, 0.05, 0.3)
    + box("dark", 0, 0.27, -0.94, 0.2, 0.36, 0.06)
    # The cell, seen through its frame
    + box("green", 0, 0.02, 0.56, 0.15, 0.32, 0.2, "x", -22.5)
    + box("trim", 0, -0.14, 0.62, 0.19, 0.06, 0.25, "x", -22.5)
    + box("trim", 0, 0.12, 0.52, 0.19, 0.06, 0.25, "x", -22.5)
    + both(
        box("green", 0.132, 0.37, 0.2, 0.02, 0.07, 0.6)
        + box("vent", 0.132, 0.27, 0.56, 0.02, 0.1, 0.36)
        + box("trim", 0.135, 0.34, -0.2, 0.03, 0.2, 0.06)
    )
    # Barrel in its sleeve
    + tube("dark", 0, 0.36, 1.2, 0.07, 0.9)
    + tube("hull", 0, 0.36, 0.98, 0.125, 0.34)
    + tube("trim", 0, 0.36, 1.18, 0.14, 0.05)
    + tube("trim", 0, 0.36, 1.3, 0.11, 0.04)
    + tube("trim", 0, 0.36, 1.4, 0.11, 0.04)
    + tube("hull", 0, 0.36, 1.62, 0.125, 0.16)
    + both(box("green", 0.115, 0.36, 1.62, 0.03, 0.05, 0.1))
    + tube("green", 0, 0.36, 1.7, 0.075, 0.04)
    # Scope
    + box("dark", 0, 0.54, 0.02, 0.08, 0.1, 0.08)
    + box("dark", 0, 0.54, 0.38, 0.08, 0.1, 0.08)
    + tube("dark", 0, 0.65, 0.2, 0.075, 0.6)
    + tube("trim", 0, 0.65, 0.5, 0.1, 0.12)
    + tube("trim", 0, 0.65, -0.1, 0.09, 0.08)
    + tube("green", 0, 0.65, 0.56, 0.07, 0.02)
)

# Two prongs hold the light, behind it a yellow ring
GRAVITY_LASER = (
    grip()
    + trigger()
    + box("hull", 0, 0.36, 0.1, 0.3, 0.3, 0.74)
    + box("white", 0, 0.52, 0.02, 0.2, 0.05, 0.54)
    + box("dark", 0, 0.36, -0.3, 0.24, 0.24, 0.1)
    + tube("cyan", 0, 0.36, -0.35, 0.07, 0.03)
    + both(box("cyan", 0.152, 0.38, 0.06, 0.02, 0.08, 0.4) + box("vent", 0.152, 0.27, 0.06, 0.02, 0.07, 0.4))
    + tube("yellow_paint", 0, 0.36, 0.5, 0.2, 0.1)
    + tube("dark", 0, 0.36, 0.58, 0.15, 0.1)
    # The prongs bend around the light
    + both(
        box("hull", 0.2, 0.36, 0.7, 0.09, 0.17, 0.3, "y", 22.5)
        + box("hull", 0.24, 0.36, 0.95, 0.09, 0.15, 0.3)
        + box("trim", 0.205, 0.36, 1.13, 0.08, 0.13, 0.18, "y", -22.5)
        + box("yellow_paint", 0.29, 0.36, 0.95, 0.02, 0.07, 0.2)
        + box("cyan", 0.19, 0.36, 0.95, 0.02, 0.06, 0.18)
    )
    + box("cyan", 0, 0.36, 0.93, 0.17, 0.17, 0.17, "z", 45)
    + box("cyan", 0, 0.36, 0.93, 0.15, 0.15, 0.24)
)


def bit() -> list:
    """The ridges get thinner to the tip, each one turned a bit further."""
    parts = []
    rings = 8
    for index in range(rings):
        size = 0.36 - 0.037 * index
        parts += box("trim" if index % 2 else "hull", 0, 0.34, 0.72 + 0.1 * index, size, size, 0.1, "z", (0, 22.5, 45, -22.5)[index % 4])
    return parts + box("white", 0, 0.34, 1.53, 0.05, 0.05, 0.12)


# A bit with ridges in a dark chuck, the yellow body with its grip
MINING_DRILL = (
    grip()
    + trigger(0.2, 0.08)
    + box("yellow_paint", 0, 0.34, 0.04, 0.34, 0.36, 0.76)
    + box("dark", 0, 0.54, 0.02, 0.22, 0.06, 0.56)
    + box("dark", 0, 0.34, -0.37, 0.28, 0.3, 0.08)
    + box("vent", 0, 0.34, -0.415, 0.2, 0.2, 0.02)
    + both(
        box("stripes", 0.172, 0.24, 0.06, 0.02, 0.1, 0.62)
        + box("vent", 0.172, 0.4, -0.12, 0.02, 0.12, 0.26)
        + box("orange", 0.172, 0.41, 0.24, 0.02, 0.06, 0.12)
    )
    + tube("dark", 0, 0.34, 0.5, 0.2, 0.18)
    + tube("trim", 0, 0.34, 0.61, 0.23, 0.08)
    + bit()
    # The second handle on top, for the other hand
    + box("dark", 0, 0.66, -0.18, 0.08, 0.2, 0.08)
    + box("dark", 0, 0.66, 0.24, 0.08, 0.2, 0.08)
    + box("trim", 0, 0.77, 0.03, 0.1, 0.07, 0.54)
)

# Heavier than the laser gun: claws around the orange light, a window in the white body
MINING_LASER = (
    grip()
    + trigger()
    + box("white", 0, 0.36, 0.1, 0.34, 0.34, 0.86)
    + box("dark", 0, 0.55, 0.04, 0.22, 0.06, 0.66)
    + box("dark", 0, 0.16, 0.3, 0.26, 0.08, 0.5)
    + box("dark", 0, 0.36, -0.37, 0.26, 0.26, 0.1)
    + both(
        box("orange", 0.172, 0.38, 0.08, 0.02, 0.14, 0.4)
        + box("trim", 0.177, 0.38, -0.15, 0.03, 0.2, 0.05)
        + box("trim", 0.177, 0.38, 0.31, 0.03, 0.2, 0.05)
        + box("yellow_paint", 0.172, 0.25, 0.08, 0.02, 0.05, 0.7)
    )
    + tube("dark", 0, 0.36, 0.62, 0.16, 0.2)
    + tube("trim", 0, 0.36, 0.58, 0.19, 0.06)
    + tube("trim", 0, 0.36, 0.7, 0.19, 0.06)
    # Claws: beside, above and below
    + both(box("hull", 0.19, 0.36, 0.88, 0.07, 0.14, 0.36) + box("dark", 0.165, 0.36, 1.1, 0.06, 0.1, 0.16, "y", -22.5))
    + box("hull", 0, 0.55, 0.88, 0.14, 0.07, 0.36)
    + box("dark", 0, 0.525, 1.1, 0.1, 0.06, 0.16, "x", 22.5)
    + box("hull", 0, 0.17, 0.88, 0.14, 0.07, 0.36)
    + box("dark", 0, 0.195, 1.1, 0.1, 0.06, 0.16, "x", -22.5)
    + tube("orange", 0, 0.36, 0.86, 0.1, 0.3)
    + box("orange", 0, 0.36, 1.04, 0.09, 0.09, 0.09, "z", 45)
)

DEVICES = {
    "gravity_laser": GRAVITY_LASER,
    "laser_gun": LASER_GUN,
    "laser_rifle": LASER_RIFLE,
    "mining_drill": MINING_DRILL,
    "mining_laser": MINING_LASER,
}
