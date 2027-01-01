"""
The four inventions of Professor Zahnrad: shapes and icons. ``generate_inventions.py`` makes the files. Everything is our own design.

Shapes are in pixels like in ``box_models.py``: 16 are one block, the ground is at Y = 0 and the front at -Z.
"""

from box_models import Atlas, Shape, cloth, leather, metal, plain, radial, ring, straw, stripes, wood

ATLAS = Atlas(
    "invention/inventions",
    {
        "down": (cloth, "#FFD94A"),
        "down_dark": (cloth, "#E9B52E"),
        "beak": (plain, "#FF9A2E"),
        "beak_dark": (plain, "#DD741A"),
        "eye": (plain, "#1D1D2B"),
        "shine": (plain, "#FFFFFF"),
        "cheek": (plain, "#FF8E6B"),
        "brass": (metal, "#D9A441"),
        "dark_brass": (metal, "#9C6F2A"),
        "copper": (metal, "#C8703A"),
        "winding": (stripes, "#C8703A"),
        "dark_iron": (metal, "#4B515B"),
        "wood": (wood, "#8A5A34"),
        "dark_wood": (wood, "#5B3A22"),
        "white": (cloth, "#F4F0E2"),
        "sky": (cloth, "#58B4DC"),
        "sky_dark": (cloth, "#3A8DB8"),
        "rubber": (leather, "#3F9E62"),
        "rubber_dark": (leather, "#2B7346"),
        "straw": (straw, "#E9C86A"),
        "red": (plain, "#D8453B"),
        "hole": (plain, "#3A1E16"),
        "glass": (plain, "#8FE0EE"),
    },
)

# region Shapes


def panels(near: float, far: float, low: float, high: float, tiles: tuple) -> list:
    """A ring around the stick in eight panels of two colours; far enough apart in height that nothing flickers."""
    return [
        radial("y", (0, 0, 0), step, near, far, far * 0.2, low + step % 8 * 0.012, high - step % 8 * 0.012, tiles[(step + 1) // 2 % 2])
        for step in range(16)
    ]


def umbrella() -> list:
    """Open, with feathers around its rim. Its handle is the head of a duck."""
    colors = ("sky", "white")
    feathers = []
    for step in range(16):
        tile = "white" if (step + 1) // 2 % 2 == 0 else "sky"
        feathers.append(radial("y", (0, 0, 0), step, 13.4, 14.5, 1.0, 22.6 + step % 8 * 0.012, 24.2, tile))
    return [
        # Handle: head, bill and eyes
        Shape((-1.7, 0, -1.7), (1.7, 3.6, 1.7), "down"),
        Shape((-1.3, 3.6, -1.3), (1.3, 4.2, 1.3), "down"),
        Shape((-1.3, 0.7, -3.8), (1.3, 1.5, -1.7), "beak"),
        *(Shape((side - 0.35, 1.9, -1.85), (side + 0.35, 2.8, -1.6), "eye") for side in (-0.9, 0.9)),
        Shape((-1.0, 4.2, -1.0), (1.0, 5.2, 1.0), "brass"),
        # Stick with a spring that keeps it open
        Shape((-0.5, 5.2, -0.5), (0.5, 31, 0.5), "dark_wood"),
        *(shape for y in range(17, 22, 2) for shape in ring("y", (0, 0, 0), 0, 1.1, y, y + 1.1, "winding")),
        # The roof goes up in steps
        *panels(9.5, 14, 24, 25.2, colors),
        *panels(6.5, 11.6, 25.2, 26.6, colors),
        *panels(3.5, 8.6, 26.6, 28, colors),
        *panels(0, 5.2, 28, 29.2, colors),
        *feathers,
        *ring("y", (0, 0, 0), 0, 1.6, 29.2, 30.2, "brass"),
        Shape((-0.8, 31, -0.8), (0.8, 32, 0.8), "brass"),
    ]


def boot(x: float) -> list:
    """A rubber boot with a webbed foot: three toes and the skin between them."""
    return [
        shape.moved((x, 0, 0))
        for shape in (
            Shape((-2.2, 2, -0.6), (2.2, 9.6, 4), "rubber"),
            Shape((-2.5, 9.2, -0.9), (2.5, 10.8, 4.3), "rubber_dark"),
            Shape((-2.3, 1, -3.4), (2.3, 3.6, 4.1), "rubber"),
            Shape((-2.35, 0, -1), (2.35, 1.2, 4.2), "beak_dark"),
            # A small gear on the outside drives it
            Shape((-1.1, 5.4, -1.0), (1.1, 7.6, -0.5), "brass"),
            Shape((-0.4, 6.1, -1.2), (0.4, 6.9, -0.9), "dark_iron"),
            # Toes
            Shape((-0.9, 0, -8.4), (0.9, 1.5, -1), "beak"),
            Shape((-0.9, 0, -8), (0.9, 1.45, -1), "beak", axis="y", angle=22.5, origin=(0, 0, 0)),
            Shape((-0.9, 0, -8), (0.9, 1.4, -1), "beak", axis="y", angle=-22.5, origin=(0, 0, 0)),
            Shape((-2.5, 0.1, -6.2), (2.5, 0.8, -1), "beak_dark"),
        )
    ]


def boots() -> list:
    return boot(-4) + boot(4)


def key(turn: int) -> list:
    """The big brass key in the back of the duckling, ``turn`` in sixteenths. It turns around Z."""
    middle = (0, 7.4, 4)
    result = [Shape((-0.6, 6.8, 3), (0.6, 8, 8.2), "dark_brass")]
    for side in (turn, turn + 8):
        result += [
            radial("z", middle, side, 0, 1.6, 0.55, 2.2, 3.2, "brass"),
            radial("z", middle, side, 1.4, 2.4, 1.75, 2.15, 3.25, "brass"),
            radial("z", middle, side, 4.0, 5.0, 1.75, 2.15, 3.25, "brass"),
        ]
        # The sides of the ring
        for across in (-1, 1):
            shape = radial("z", middle, side, 2.0, 4.4, 0.45, 2.2, 3.2, "brass")
            index = 0 if shape.high[0] - shape.low[0] < shape.high[1] - shape.low[1] else 1
            offset = tuple(across * 1.35 if i == index else 0 for i in range(3))
            result.append(shape._replace(low=add(shape.low, offset), high=add(shape.high, offset)))
    return result


def add(point: tuple, offset: tuple) -> tuple:
    return tuple(a + b for a, b in zip(point, offset))


# How far forward and up the right and the left foot are, by step of the walk
STEPS = ((-1.4, 0.7), (0, 0), (1.3, 0), (0, 0))
# Standing, and eight steps while the key turns half around
DUCKLING_FRAMES = 9


# The round parts of a little one. The chicks of the town are made of the same ones (``duck_design.py``)
LITTLE_BODY = (((-3.4, 1.8, -3.4), (3.4, 6.4, 4.6)), ((-4.1, 2.6, -2.6), (4.1, 5.8, 3.8)))
LITTLE_TAIL = (((-1.8, 5.8, 3.8), (1.8, 7.4, 6.2)), ((-1.2, 6.8, 5), (1.2, 8.4, 6.8)))
LITTLE_NECK = ((-2, 6.2, -3.2), (2, 7.4, 0.6))
LITTLE_HEAD = (((-2.9, 7.2, -4.6), (2.9, 12.8, 1.2)), ((-3.5, 7.9, -4.0), (3.5, 12.1, 0.6)), ((-2.2, 12.8, -3.9), (2.2, 13.4, 0.5)))


def little_foot(x: float, y: float = 0, z: float = 0) -> tuple:
    """Leg and foot."""
    return ((x - 0.4, 0.6 + y, z - 0.2), (x + 0.4, 2.4, z + 0.6)), ((x - 1.2, y, z - 2.2), (x + 1.2, 0.7 + y, z + 0.9))


def little_tuft(tile: str) -> list:
    return [
        Shape((-0.4, 13.2, -2), (0.4, 14.9, -1.2), tile, origin=(0, 13.2, -1.6), axis="x", angle=22.5),
        Shape((-0.35, 13.2, -1.2), (0.35, 14.5, -0.4), tile, origin=(0, 13.2, -1), axis="x", angle=45),
    ]


def duckling(frame: int = 0) -> list:
    """A little tin duck. In frame 0 it stands, in the others it walks and its key turns."""
    feet = []
    for side, x in enumerate((1.6, -1.6)):
        z, y = (0, 0) if frame == 0 else STEPS[(frame - 1 + 2 * side) % 4]
        leg, foot = little_foot(x, y, z)
        feet += [Shape(*leg, "beak_dark"), Shape(*foot, "beak")]
    return [
        *feet,
        *(Shape(*box, "down") for box in LITTLE_BODY),
        # The seam of its two halves of tin
        Shape((-4.25, 4, -2.7), (4.25, 4.5, 3.9), "dark_brass"),
        Shape((-3.5, 4, -3.55), (3.5, 4.5, 4.7), "dark_brass"),
        Shape(*LITTLE_TAIL[0], "down"),
        Shape(*LITTLE_TAIL[1], "down_dark"),
        *(Shape((x - 0.5, 2.9, -1.4), (x + 0.5, 5.4, 2.8), "down_dark") for x in (-4.3, 4.3)),
        *(Shape((x - 0.45, 4.6, 2.4), (x + 0.45, 6.2, 4.2), "down_dark") for x in (-4.3, 4.3)),
        Shape(*LITTLE_NECK, "down"),
        # A big round head, as little ones have
        *(Shape(*box, "down") for box in LITTLE_HEAD),
        *little_tuft("down_dark"),
        *(Shape((x - 0.75, 9.7, -4.85), (x + 0.75, 11.7, -4.4), "eye") for x in (-1.7, 1.7)),
        *(Shape((x + 0.05, 10.8, -4.95), (x + 0.6, 11.5, -4.7), "shine") for x in (-1.7, 1.7)),
        *(Shape((x - 0.45, 8.3, -4.75), (x + 0.45, 9.1, -4.4), "cheek") for x in (-2.35, 2.35)),
        Shape((-1.5, 8.4, -6.8), (1.5, 9.2, -4.5), "beak"),
        Shape((-1.2, 7.7, -6.2), (1.2, 8.4, -4.5), "beak_dark"),
        *key(0 if frame == 0 else frame - 1),
    ]


def quackophone() -> list:
    """A brass horn on a wooden box with buttons. Out of the horn comes the bill of a duck."""
    axis = (0, 9, 0)
    return [
        # Box, handle and crank
        Shape((-3.4, 3.6, 1), (3.4, 12.2, 9), "wood"),
        Shape((-3.7, 3.2, 0.7), (3.7, 4.4, 9.3), "dark_wood"),
        Shape((-3.7, 11.4, 0.7), (3.7, 12.6, 9.3), "dark_wood"),
        Shape((-1.2, -3.2, 3.4), (1.2, 3.4, 6), "dark_wood"),
        *ring("x", (3.8, 8, 5), 0, 1.4, -0.3, 0.6, "dark_brass"),
        Shape((4.3, 7.6, 4.6), (5.2, 11.2, 5.4), "brass"),
        Shape((4.6, 10.4, 4.5), (7.2, 11.4, 5.5), "red"),
        # Buttons on top
        *(Shape((x - 0.8, 12.6, z - 0.8), (x + 0.8, 13.5, z + 0.8), tile) for x, z, tile in ((-1.8, 3, "red"), (1.8, 3, "sky"), (-1.8, 6.6, "down"), (1.8, 6.6, "rubber"))),
        # Horn: a tube that opens in steps
        *ring("z", axis, 0, 1.8, -2.4, 1, "dark_brass"),
        *ring("z", axis, 0, 2.6, -4.2, -2.4, "brass"),
        *ring("z", axis, 0, 3.7, -5.8, -4.2, "brass"),
        *ring("z", axis, 0, 5.1, -7.2, -5.8, "brass"),
        *ring("z", axis, 5.0, 6.8, -8.4, -7.0, "brass"),
        *ring("z", axis, 6.2, 7.3, -8.8, -8.0, "dark_brass"),
        *ring("z", axis, 0, 5.4, -7.5, -7.1, "hole"),
        # Two eyes on the rim and the open bill
        *(Shape((x - 1.7, 14.4, -9), (x + 1.7, 18, -6.4), "shine") for x in (-2.3, 2.3)),
        *(Shape((x - 0.8, 15, -9.3), (x + 0.8, 16.9, -8.8), "eye") for x in (-1.8, 1.8)),
        Shape((-4.0, 9.8, -13), (4.0, 11.2, -7.2), "beak"),
        Shape((-3.2, 9.9, -14.4), (3.2, 11.1, -13), "beak"),
        Shape((-1.9, 11.2, -10), (1.9, 12, -7.2), "beak"),
        Shape((-3.4, 6.2, -12), (3.4, 7.4, -7.2), "beak_dark", origin=(0, 7, -7.4), axis="x", angle=-22.5),
        Shape((-1.8, 7.3, -11), (1.8, 7.7, -7.2), "red", origin=(0, 7, -7.4), axis="x", angle=-22.5),
    ]


# endregion
# region Icons

ICON_COLORS = {
    "k": "#33261F",
    "y": "#FFD94A",
    "Y": "#D9A02A",
    "l": "#FFF0A0",
    "o": "#FF9A2E",
    "O": "#D26A16",
    "w": "#FBF7EC",
    "W": "#CFD6DA",
    "b": "#58B4DC",
    "B": "#3A86B0",
    "g": "#4FB374",
    "G": "#2F7D4B",
    "h": "#8FDCA8",
    "m": "#E0A83E",
    "M": "#9C6F2A",
    "n": "#FFE39A",
    "x": "#7A4E2C",
    "X": "#5B3A22",
    "r": "#D8453B",
    "c": "#FF8E6B",
    "e": "#1D1D2B",
}
ICONS = {
    "feather_umbrella": """
        .......km.......
        .....kkkkkk.....
        ...kkbbwwbbkk...
        ..kbbbwwwwbbbk..
        .kwbbbwwwwbbbwk.
        .kwbbwwwwwwbbwk.
        kwwbbwwwwwwbbwwk
        kwWBBWWWWWWBBWwk
        kwk.kk.xX.kk.kwk
        .k.....xX.....k.
        .......xX.......
        .......xX.......
        .......xX.kkk...
        .......xXkyyyk..
        .......kyyyeyok.
        ........kkkkkk..
    """,
    "pond_boots": """
        ................
        ..kkkkk..kkkkk..
        ..kGGGk..kGGGk..
        ..khggk..khggk..
        ..khggk..khggk..
        ..khmgk..khmgk..
        ..kmMmk..kmMmk..
        ..khmgk..khmgk..
        ..khggk..khggk..
        .kkggGkkkkggGkk.
        .kogggokkogggok.
        kooooookkooooook
        koOoOookkooOoOok
        koOoOookkooOoOok
        .kokok....kokok.
        ..k.k......k.k..
    """,
    "wind_up_duckling": """
        ................
        ....kkkk........
        ...klyyyk.......
        ..klyyyyyk......
        ..kyeyyyyk..kkk.
        kkkyeycyyk.kmnmk
        kooyyycyyk.kmkmk
        .kkkyyyyk...kmk.
        ...kyyyykkkkkmk.
        ..kyyyyyyyyykMkk
        ..kyyyYYYyyykMmk
        ..kyyyyYYyyYkkkk
        ..kkyyyyyyYk....
        ....kkkkkkk.....
        ....kook.kook...
        ....kkkk.kkkk...
    """,
    "quackophone": """
        .kkk.kkk........
        kwwwkwwwk.......
        kweek.eek.......
        kweewkweekk.....
        .kkkmmmkkmmk....
        kkkmnmmmmmmmkkk.
        koookkmmmmmkrbyk
        kooooookmmkkkkkk
        kkkkkkkkmmxxxxxk
        .kOOOOkkmmxxxxxk
        kOOOOkmmmmkkkkkk
        kkkkkmmmmmMkxXk.
        ...kmmMMMMk.kXk.
        ....kkkkkk..kXk.
        ............kXk.
        .............k..
    """,
}
# endregion
