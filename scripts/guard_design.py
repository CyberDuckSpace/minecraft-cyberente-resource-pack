"""
The guards as shapes: who protects the stations, and who has to be defeated in missions on Mars. Used by ``generate_guards.py``.

Shapes are in pixels like in ``box_models.py``: 16 are one block, the soles are at Y = 0 and the front is at -Z, so +X is its right. Every shape hangs on a
part that the plugin turns around its hinge (``HINGES``, in CyberEnte-Space ``guards/GuardModel``).
"""

from box_models import Atlas, Shape, metal, plain, stripes

# What the parts turn around
HINGES = {"body": (0, 12, 0), "head": (0, 24.5, 0), "leg": (3, 12.5, 0), "arms": (0, 21.5, 0)}

# Tiles of both; those that glow need no light
GLOWS = ("visor", "core")
COLORS = {
    # White and cyan like the stations
    "station": {
        "hull": "#DDE3EA", "panel": "#AEB8C6", "joint": "#3A4250", "stripe": "#1FA8C8", "visor": "#5FF0FF", "core": "#5BFF3C", "gun": "#555E73",
    },
    # Dark and red like the raiders
    "mars": {
        "hull": "#6B4A42", "panel": "#4B3833", "joint": "#23252D", "stripe": "#D9A441", "visor": "#FF4A3C", "core": "#FF8A3C", "gun": "#3A4152",
    },
}


def atlas(skin: str) -> Atlas:
    patterns = {"hull": metal, "panel": metal, "joint": plain, "stripe": stripes, "visor": plain, "core": plain, "gun": metal}
    return Atlas(f"guard/{skin}", {tile: (pattern, COLORS[skin][tile]) for tile, pattern in patterns.items()})


def box(part: str, low: tuple, high: tuple, tile: str) -> Shape:
    return Shape(low, high, tile, part)


def both(part: str, low: tuple, high: tuple, tile: str) -> list:
    shape = box(part, low, high, tile)
    return [shape, shape.mirrored(part)]


def leg() -> list:
    """The right one; the left one is its mirror image."""
    return [
        box("leg", (1.2, 6, -2), (4.8, 13.2, 2), "joint"),
        box("leg", (0.8, 8, -2.5), (5.2, 11.5, 2.4), "panel"),
        box("leg", (0.9, 5, -3), (5.1, 7.6, -1), "stripe"),
        box("leg", (0.6, 1.4, -2.4), (5.4, 6.6, 2.5), "hull"),
        box("leg", (0.4, 0, -4.4), (5.6, 2, 2.8), "joint"),
    ]


def body() -> list:
    return [
        box("body", (-4.6, 11.6, -2.4), (4.6, 14.4, 2.4), "joint"),
        box("body", (-1.6, 11, -2.9), (1.6, 14, 2.9), "panel"),
        box("body", (-3.4, 14, -2), (3.4, 17, 2), "joint"),
        box("body", (-5.6, 16.4, -3.2), (5.6, 24, 3.2), "hull"),
        box("body", (-4.6, 18, -4), (4.6, 23.4, -3), "panel"),
        box("body", (-5.7, 16.9, -3.3), (5.7, 17.7, 3.3), "stripe"),
        box("body", (-1.3, 19.4, -4.3), (1.3, 22, -3.8), "core"),
        box("body", (-3.8, 17, 3), (3.8, 23.6, 5.4), "panel"),
        *both("body", (1.2, 16.4, 5), (3.2, 22.6, 6.2), "joint"),
        # Over the shoulders
        *both("body", (5.3, 20.4, -3.3), (9.8, 25, 3.3), "hull"),
        *both("body", (5.6, 20, -3.4), (9.9, 21, 3.4), "stripe"),
    ]


def head() -> list:
    return [
        box("head", (-1.8, 23.4, -1.8), (1.8, 25.4, 1.8), "joint"),
        box("head", (-4.1, 25, -4.1), (4.1, 33, 4.1), "hull"),
        box("head", (-3.5, 27.8, -4.5), (3.5, 30.4, -4), "visor"),
        box("head", (-4.3, 30.2, -4.6), (4.3, 31.2, -3), "panel"),
        box("head", (-2.8, 25, -4.7), (2.8, 27.2, -4), "joint"),
        *both("head", (4, 27, -1.6), (5, 30.6, 1.6), "panel"),
        box("head", (-0.8, 32.6, -3.4), (0.8, 34.2, 3.6), "stripe"),
        box("head", (4.3, 30, 0.2), (4.8, 36, 0.7), "joint"),
    ]


def arm(turn: float, length: float) -> list:
    """The right one: it hangs a little and its lower half points forward. Turned to the middle by ``turn`` degrees."""
    return [
        box("arms", (5.7, 16.6, -2), (9.3, 22.6, 2), "joint"),
        Shape((5.8, 15.2, -length), (9.2, 18.6, 1.8), "panel", "arms", (7.5, 17, 0), "y", turn),
        Shape((5.6, 15, -length + 2.6), (9.4, 18.8, -length + 7), "hull", "arms", (7.5, 17, 0), "y", turn),
        Shape((6, 15.5, -length - 2), (9, 18.4, -length), "joint", "arms", (7.5, 17, 0), "y", turn),
    ]


def rifle() -> list:
    """Held with both hands."""
    return [
        *arm(22.5, 8),
        *(shape.mirrored("arms") for shape in arm(45, 12.4)),
        box("arms", (2.1, 16.6, -17), (4.9, 20, -4), "gun"),
        box("arms", (2.7, 19.8, -15), (4.3, 20.8, -6), "joint"),
        box("arms", (2.8, 17.6, -22.4), (4.2, 19, -17), "joint"),
        box("arms", (2.6, 17.4, -23.4), (4.4, 19.2, -22.2), "core"),
        box("arms", (1.9, 17.8, -14), (5.1, 18.8, -7), "core"),
        box("arms", (2.8, 17, -4), (4.2, 19.4, -1), "joint"),
    ]


def baton() -> list:
    """A glowing baton in the right hand, a shield at the left arm."""
    return [
        *arm(0, 8.4),
        *(shape.mirrored("arms") for shape in arm(0, 6)),
        box("arms", (6.8, 14, -10.2), (8.2, 20, -8.8), "gun"),
        box("arms", (6.6, 19.6, -10.4), (8.4, 20.8, -8.6), "stripe"),
        box("arms", (6.9, 20.8, -10.1), (8.1, 32.5, -8.9), "core"),
        box("arms", (-11.4, 9.4, -9.4), (-1.4, 24.4, -8), "hull"),
        box("arms", (-10.4, 10.6, -9.8), (-2.4, 23.2, -9.2), "panel"),
        box("arms", (-9.4, 19.4, -10), (-3.4, 21, -9.4), "visor"),
        box("arms", (-10.2, 13.6, -10), (-2.6, 14.8, -9.4), "stripe"),
    ]


# Name below cyberente:guard/ → skin, hinge, shapes
PARTS = {
    f"{skin}_{name}": (skin, hinge, shapes)
    for skin in COLORS
    for name, hinge, shapes in (
        ("body", "body", body()),
        ("head", "head", head()),
        ("leg", "leg", leg()),
        ("rifle", "arms", rifle()),
        ("baton", "arms", baton()),
    )
    # Nobody at the stations has one
    if (skin, name) != ("station", "baton")
}
