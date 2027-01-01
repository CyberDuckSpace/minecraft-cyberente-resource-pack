"""
The ducks of Quakenburg as boxes: shapes, colours, outfits and the frames of their animation. ``generate_ducks.py`` makes the files.

All figures are our own. Nobody wears a sailor suit, a top hat or spats, and no duck is plain white with a blue top.

Shapes are in pixels like in ``box_models.py``, the soles are at Y = 0. Every shape hangs on a bone, and a frame moves the bones. Body
and outfit are two items at the same place, so both follow the same frames.
"""

from typing import NamedTuple

from box_models import Atlas, Shape, cloth, down, feathers, knit, leather, metal, plain, quills, straw, stripes, wood
from invention_design import LITTLE_BODY, LITTLE_HEAD, LITTLE_NECK, LITTLE_TAIL, little_foot, little_tuft

# region Colours

# Which colour of the item paints a tile
FEATHER, BELLY = 0, 1

# Colour of the feathers and of the belly, for custom_model_data; the first one is the usual
PLUMAGE = {
    "slate_blue": ("#87B3E0", "#E8F4FF"),
    "rust": ("#DD7A49", "#FFDFBB"),
    "speckled_brown": ("#B38E6E", "#FFEACA"),
    "cream": ("#FFE2A7", "#FFF3D5"),
    "olive": ("#ABAE68", "#FFFBDD"),
    "lilac_grey": ("#BCAEDD", "#F6EFFF"),
}
FRIDOLIN = PLUMAGE["olive"]
ZAHNRAD = PLUMAGE["lilac_grey"]
KERCHIEF = "#FFCC33"
WOOL = "#E26249"
SHAWL = "#C95F6E"
# The same for the chicks
DOWN = {
    "lemon": ("#FFD94A", "#FFF1B0"),
    "cocoa": ("#B08A5E", "#F7E0A8"),
    "apricot": ("#FFBC70", "#FFE8C8"),
}

WHITE = "#D2D2D2"
ATLAS = Atlas(
    "duck/ducks",
    {
        "feather": (feathers, WHITE, FEATHER),
        "quill": (quills, WHITE, FEATHER),
        "lid": (plain, "#B4B4B4", FEATHER),
        "belly": (down, WHITE, BELLY),
        "beak": (plain, "#FFBE34"),
        "beak_dark": (plain, "#E8871E"),
        "mouth": (plain, "#8E2F2A"),
        "tongue": (plain, "#E8786E"),
        "eye": (plain, "#FFFFFF"),
        "pupil": (plain, "#1D1D2B"),
        "kerchief": (cloth, WHITE, 0),
        "wool": (knit, WHITE, 0),
        "straw": (straw, "#E9C86A"),
        "red": (cloth, "#C8453B"),
        "green": (cloth, "#4FA36B"),
        "dark_green": (cloth, "#3B8354"),
        "felt": (cloth, "#7A4A2C"),
        "amber": (cloth, "#E0A030"),
        "horn": (plain, "#4A3222"),
        "leather": (leather, "#9A6B3F"),
        "dark_leather": (leather, "#7E5030"),
        "strap": (leather, "#4A3A2A"),
        "pole": (wood, "#5B3A22"),
        "pennant": (cloth, "#F2C230"),
        "copper": (stripes, "#C8703A"),
        "brass": (metal, "#C98B3A"),
        "gold": (metal, "#E0B040"),
        "glass": (plain, "#8FE0EE"),
        "plum": (cloth, "#74325C"),
        "lily_pad": (cloth, "#5C9A4A"),
        "petal": (plain, "#F2A6C0"),
        "petal_light": (plain, "#FBE3EA"),
        "oilskin": (plain, "#E8C21C"),
        "oilskin_dark": (plain, "#C49A12"),
        "orange": (cloth, "#E0662A"),
        "canvas": (cloth, "#E8E2D0"),
        "waistcoat": (cloth, "#5A3038"),
        "visor": (plain, "#2F8F6A"),
        "pencil": (plain, "#D9574A"),
        "shawl": (knit, WHITE, 0),
        "fluff": (down, WHITE, FEATHER),
        "fluff_dark": (down, "#A8A8A8", FEATHER),
        "cheek": (plain, "#F2917E"),
    },
)

# endregion
# region The duck

SHOULDER = (5.5, 10.5, 0)


def both(bone: str, low: tuple, high: tuple, tile: str, **turn) -> list:
    """The right one (+X, the front is -Z) and the left one."""
    right = Shape(low, high, tile, f"{bone}_right", **turn)
    return [right, right.mirrored(f"{bone}_left")]


def on(bone: str, *shapes: tuple) -> list:
    return [Shape(*shape, bone) for shape in shapes]


def duck() -> list:
    return [
        # Legs and webbed feet
        *both("leg", (1.5, 1, 0), (2.5, 4, 1), "beak_dark"),
        *both("foot", (1, 0, -1.5), (3, 1, 1.5), "beak"),
        *both("foot", (0.4, 0, -4), (4.2, 0.8, -1.5), "beak"),
        *on(
            "body",
            # Wide and low, rounded by steps
            ((-4.5, 3, -3.5), (4.5, 11, 6), "feather"),
            ((-5.5, 4, -3), (5.5, 9.5, 5.5), "feather"),
            ((-3.8, 4, -4.5), (3.8, 10, 0), "belly"),
            ((-3.2, 11, -3), (3.2, 12, 3), "feather"),
        ),
        *on(
            "tail",
            ((-3.5, 7, 5), (3.5, 10.5, 7.5), "feather"),
            ((-2.5, 9, 7), (2.5, 11.5, 9), "feather"),
            ((-1.5, 11, 8), (1.5, 13, 9.5), "quill"),
        ),
        # The wings stand off a little further down, in three rows of feathers, and end in darker tips
        *both("wing", (5.62, 8.8, -2), (6.72, 10.5, 3), "feather", origin=SHOULDER, axis="z"),
        *both("wing", (5.86, 7.1, -2.05), (6.96, 8.8, 3.05), "feather", origin=SHOULDER, axis="z"),
        *both("wing", (6.1, 5.4, -2), (7.2, 7.1, 3), "feather", origin=SHOULDER, axis="z"),
        *both("wing", (5.85, 7.7, 3), (6.7, 9.45, 6), "quill", origin=SHOULDER, axis="z"),
        *both("wing", (6.1, 5.95, 3), (6.95, 7.7, 6), "quill", origin=SHOULDER, axis="z"),
        *on("neck", ((-2.2, 11.9, -3.05), (2.2, 15, 1.4), "feather")),
        *on(
            "head",
            ((-4, 14.5, -4.5), (4, 21, 2.5), "feather"),
            ((-4.6, 15.5, -3.7), (4.6, 20, 1.7), "feather"),
            ((-3, 21, -3.6), (3, 22, 1.6), "feather"),
        ),
        *both("eye", (0.7, 17.4, -4.9), (3.5, 20.6, -4.4), "eye"),
        *both("eye", (1.1, 17.8, -5.1), (2.5, 19.8, -4.8), "pupil"),
        *both("eye", (1.9, 19, -5.2), (2.48, 19.78, -5.0), "eye"),
        *both("lid", (0.6, 19.1, -5.25), (3.6, 20.7, -4.4), "lid"),
        # Broad flat bill with a raised root; what is inside shows when it opens
        *on(
            "bill",
            ((-3.4, 15.4, -9), (3.4, 16.6, -4.5), "beak"),
            ((-2.7, 15.6, -10), (2.7, 16.4, -9), "beak"),
            ((-1.8, 16.6, -7), (1.8, 17.4, -4.5), "beak"),
        ),
        *on("jaw", ((-2.7, 14.6, -8.2), (2.7, 15.4, -4.5), "beak_dark")),
        *on("mouth", ((-2.6, 14.56, -5.2), (2.6, 15.4, -4.4), "mouth")),
        *on("tongue", ((-1.5, 15.3, -7.4), (1.5, 15.6, -4.4), "tongue")),
    ]


def curl() -> list:
    """Low enough to fit below every hat."""
    return [
        Shape((-0.6, 21.5, -1), (0.6, 24.3, 0), "quill", "head", (0, 22, 0), "x", 22.5),
        Shape((-0.5, 21.5, 0), (0.5, 23.5, 1), "quill", "head", (0, 22, 0), "x", 45),
    ]


# endregion
# region Outfits


def straw_hat(ribbon: str) -> list:
    return on(
        "head",
        ((-6.5, 21, -6), (6.5, 21.8, 4.5), "straw"),
        ((-3.6, 21.8, -3.8), (3.6, 24.6, 2.4), "straw"),
        ((-3.8, 21.8, -4), (3.8, 22.8, 2.6), ribbon),
    )


def market() -> list:
    return straw_hat("red") + on(
        "body", ((-4.1, 3.6, -5), (4.1, 9, -4.3), "green"), ((-2, 4.6, -5.3), (2, 7, -4.8), "dark_green")
    )


def harbour() -> list:
    """A rain hat with a long brim at the back and an orange life vest."""
    return [
        *on(
            "head",
            ((-5.3, 20.8, -6.2), (5.3, 21.5, 3.4), "oilskin"),
            ((-4.7, 19.4, 2.7), (4.7, 21.1, 4.6), "oilskin"),
            ((-4.3, 21.5, -4.1), (4.3, 23.3, 2.5), "oilskin"),
            ((-3.2, 23.3, -3.1), (3.2, 24.7, 1.8), "oilskin"),
            ((-4.45, 21.5, -4.25), (4.45, 22.1, 2.65), "oilskin_dark"),
        ),
        *on(
            "body",
            ((-4.3, 4.2, -5.1), (-0.35, 10.6, -4.2), "orange"),
            ((0.35, 4.2, -5.1), (4.3, 10.6, -4.2), "orange"),
            ((-3.6, 11.4, -3.7), (3.6, 12.7, 3.3), "orange"),
            ((-4.4, 5.6, -5.2), (4.4, 6.5, -4.3), "canvas"),
            ((-4.4, 8.4, -5.2), (4.4, 9.3, -4.3), "canvas"),
            ((-0.8, 5.4, -5.4), (0.8, 6.7, -4.9), "strap"),
        ),
    ]


def mayor() -> list:
    """Mathilde: the chain of office with a water lily, a plum cape and a lily pad in bloom as a hat."""
    links = [
        Shape((side * x - 0.75, y, z), (side * x + 0.75, y + 1.2, z + 0.7), "gold" if step % 2 else "brass", "body")
        for side in (-1, 1)
        for step, (x, y, z) in enumerate(((3.4, 10.5, -5.3), (2.75, 9.5, -5.35), (1.95, 8.6, -5.4), (1.05, 7.8, -5.45)))
    ]
    medal = [
        radial_plate(turn, 1.75, -5.7 - number * 0.03, -4.6) for number, turn in enumerate((0, 45))
    ]
    pad = on(
        "head",
        ((-5.6, 21.1, -3.8), (5.6, 22.1, 2.0), "lily_pad"),
        ((-4.0, 21.05, -5.6), (4.0, 22.05, 3.8), "lily_pad"),
    )
    blossom = [
        *(
            Shape((-half, 22, -half), (half, top, half), tile, axis="y", angle=turn, bone="head")
            for half, top, tile, turn in (
                (2.6, 23, "petal", 0),
                (2.55, 23.05, "petal", 45),
                (1.9, 24.4, "petal_light", 22.5),
                (1.85, 24.45, "petal_light", -22.5),
            )
        ),
        Shape((-0.9, 23, -0.9), (0.9, 25.1, 0.9), "gold", "head"),
    ]
    return [
        *on(
            "body",
            ((-5.9, 9.7, -4.7), (5.9, 11.3, 4.6), "plum"),
            ((-4.4, 11.3, -3.7), (4.4, 12.3, 3.6), "plum"),
            ((-6.0, 9.4, -4.8), (6.0, 9.9, 4.7), "gold"),
        ),
        *links,
        *medal,
        *on("body", ((-0.7, 5.9, -6.0), (0.7, 7.3, -5.5), "petal")),
        *pad,
        *blossom,
    ]


def radial_plate(turn: float, half: float, front: float, back: float) -> Shape:
    middle = (0, 6.6, front)
    return Shape((-half, 6.6 - half, front), (half, 6.6 + half, back), "gold", "body", middle, "z", turn)


def banker() -> list:
    """A green eyeshade, a pencil behind the ear and a waistcoat with brass buttons."""
    buttons = [((-0.45, y, -5.3), (0.45, y + 0.9, -4.9), "gold") for y in (4.6, 6.4, 8.2)]
    return [
        *on(
            "head",
            ((-4.8, 20.7, -4.75), (4.8, 21.7, 2.75), "strap"),
            ((-4.2, 20.75, -7.8), (4.2, 21.3, -4.7), "visor"),
            ((-3.2, 20.8, -8.6), (3.2, 21.25, -7.8), "visor"),
            ((4.65, 18.9, -3.2), (5.35, 19.6, 2.6), "pencil"),
            ((4.7, 18.95, -4.1), (5.3, 19.55, -3.2), "canvas"),
        ),
        *on(
            "body",
            ((-4.2, 3.8, -5), (4.2, 9.2, -4.2), "waistcoat"),
            ((-4.2, 9.2, -5), (-1.5, 10.6, -4.2), "waistcoat"),
            ((1.5, 9.2, -5), (4.2, 10.6, -4.2), "waistcoat"),
            # Watch chain into the pocket
            ((0.45, 5.7, -5.25), (3.2, 6.2, -4.9), "gold"),
            ((2.3, 4.7, -5.3), (3.7, 5.9, -4.95), "brass"),
            *buttons,
        ),
        *on("neck", ((-2.7, 12, -3.6), (2.7, 13.2, 2), "canvas")),
        *on("neck", ((-1.7, 11.9, -4.3), (-0.3, 13.3, -3.5), "visor"), ((0.3, 11.9, -4.3), (1.7, 13.3, -3.5), "visor")),
        *on("neck", ((-0.4, 12.2, -4.4), (0.4, 13, -3.55), "strap")),
    ]


def kerchief(tile: str) -> list:
    return on("neck", ((-3, 12, -3.8), (3, 14, 2.2), tile))


def resident_kerchief() -> list:
    return kerchief("kerchief") + on("body", ((-1.2, 9.6, -5.1), (1.2, 12.6, -4.2), "kerchief"))


def knit_cap() -> list:
    return on(
        "head",
        ((-4.9, 20.2, -5.35), (4.9, 21.9, 2.9), "wool"),
        ((-4.3, 21.9, -4.6), (4.3, 23.4, 2.4), "wool"),
        ((-3.2, 23.4, -3.6), (3.2, 24.6, 1.6), "wool"),
        ((-1.2, 24.6, -2.2), (1.2, 26.6, 0.2), "canvas"),
    )


def shawl() -> list:
    """For the mothers: a knitted shawl with a knot in front, and a sprig with berries at the side of the head."""
    return [
        *on(
            "body",
            ((-5.95, 9.3, -4.75), (5.95, 11.25, 4.5), "shawl"),
            ((-4.5, 11.25, -3.7), (4.5, 12.4, 3.5), "shawl"),
            # Its fringe
            ((-6.05, 8.9, -4.85), (6.05, 9.4, 4.6), "canvas"),
            # The knot and its two ends
            ((-1.1, 8.7, -5.75), (1.1, 10.7, -4.6), "shawl"),
            ((-2.9, 5.6, -5.3), (-0.5, 9.2, -4.3), "shawl"),
            ((0.5, 6.4, -5.35), (2.7, 9.2, -4.3), "shawl"),
            ((-3.0, 5.1, -5.4), (-0.4, 5.7, -4.25), "canvas"),
            ((0.4, 5.9, -5.45), (2.8, 6.5, -4.25), "canvas"),
        ),
        *on(
            "head",
            ((3.2, 20.6, -3.4), (5.4, 21.4, -0.2), "lily_pad"),
            ((2.2, 21.4, -2.2), (4.4, 22.5, 1.2), "lily_pad"),
            ((4.3, 20.9, -3.9), (5.5, 22.1, -2.7), "red"),
            ((3.6, 21.9, -3.2), (4.8, 23.1, -2.0), "red"),
        ),
    ]


OUTFITS = {
    "market": market,
    "harbour": harbour,
    "mayor": mayor,
    "banker": banker,
    "straw_hat": lambda: straw_hat("dark_green"),
    "kerchief": resident_kerchief,
    "knit_cap": knit_cap,
    "shawl": shawl,
}
# What custom_model_data paints on an outfit, and the usual colour
OUTFIT_COLORS = {"kerchief": KERCHIEF, "knit_cap": WOOL, "shawl": SHAWL}

# endregion
# region Chicks

# The wind-up duckling is as big as in a hand, the chick of a duck is smaller
CHICK_SIZE = 0.62
CHICK_SHOULDER = (4.0, 5.9, 0)


def chick() -> list:
    """The little one of a duck, out of the same round parts as the wind-up duckling (``invention_design.py``)."""
    (leg, foot), (body, sides), (tail, tip) = little_foot(1.6), LITTLE_BODY, LITTLE_TAIL
    shapes = [
        *both("leg", *leg, "beak_dark"),
        *both("foot", *foot, "beak"),
        *on(
            "body",
            (*body, "fluff"),
            (*sides, "fluff"),
            ((-2.7, 2.3, -3.75), (2.7, 6.2, -2), "belly"),
        ),
        *on("tail", (*tail, "fluff"), (*tip, "fluff_dark")),
        # Stubs of wings
        *both("wing", (3.8, 3.1, -1.5), (4.8, 5.6, 2.6), "fluff_dark"),
        *both("wing", (3.85, 4.3, 2.5), (4.7, 5.5, 3.9), "fluff_dark"),
        *on("neck", (*LITTLE_NECK, "fluff")),
        *on("head", *((*box, "fluff") for box in LITTLE_HEAD)),
        *(shape._replace(bone="head") for shape in little_tuft("fluff_dark")),
        *both("eye", (0.95, 9.7, -4.85), (2.45, 11.7, -4.4), "pupil"),
        *both("eye", (1.7, 10.8, -4.98), (2.3, 11.5, -4.7), "eye"),
        *on("head", *(((x - 0.45, 8.3, -4.78), (x + 0.45, 9.1, -4.4), "cheek") for x in (2.35, -2.35))),
        # Asleep: only a slit is left of the eyes
        *both("lid", (0.85, 10.2, -5.12), (2.6, 11.85, -4.4), "lid"),
        *on("bill", ((-1.5, 8.4, -6.8), (1.5, 9.2, -4.5), "beak")),
        *on("jaw", ((-1.2, 7.7, -6.2), (1.2, 8.4, -4.5), "beak_dark")),
        *on("mouth", ((-1.15, 7.66, -5.0), (1.15, 8.4, -4.45), "mouth")),
        *on("tongue", ((-0.7, 8.3, -5.9), (0.7, 8.55, -4.4), "tongue")),
    ]
    return [scaled(shape, CHICK_SIZE) for shape in shapes]


def scaled(shape: Shape, size: float) -> Shape:
    low, high, origin = (tuple(value * size for value in point) for point in (shape.low, shape.high, shape.origin))
    return shape._replace(low=low, high=high, origin=origin)


# endregion
# region Fridolin and Professor Zahnrad


def glasses() -> list:
    """A round rim in front of each eye."""
    low_x, high_x, low_y, high_y, z, wide = 0.4, 3.9, 17.1, 20.9, -5.7, 0.45
    rims = [
        ((low_x + wide, low_y, z), (high_x - wide, low_y + wide, z + 0.4)),
        ((low_x + wide, high_y - wide, z), (high_x - wide, high_y, z + 0.4)),
        ((low_x, low_y, z), (low_x + wide, high_y, z + 0.4)),
        ((high_x - wide, low_y, z), (high_x, high_y, z + 0.4)),
    ]
    return [
        *(shape for low, high in rims for shape in both("head", low, high, "horn")),
        Shape((-0.4, 18.8, -5.65), (0.4, 19.3, -5.3), "horn", "head"),
    ]


def fridolin() -> list:
    return [
        *duck(),
        *glasses(),
        *on(
            "head",
            ((-5.5, 21.2, -5.8), (5.5, 22.05, 4.2), "felt"),
            ((-3.5, 22.05, -3.8), (3.5, 25, 2.2), "felt"),
            ((-3.7, 22.05, -4), (3.7, 23, 2.4), "amber"),
        ),
        *kerchief("red"),
        # Rucksack with a pennant
        *on(
            "body",
            ((-3.2, 11.05, 3), (3.2, 16, 6.5), "leather"),
            ((-3.3, 14, 2.95), (3.3, 16.1, 6.7), "dark_leather"),
            ((-0.6, 13.2, 6.4), (0.6, 14.6, 6.9), "gold"),
            ((2.4, 15, 4.5), (3, 28, 5.1), "pole"),
            ((2.5, 24.5, 5.1), (2.9, 28, 10), "pennant"),
        ),
    ]


def zahnrad() -> list:
    tuft = [
        Shape((x - 0.7, 21.5, -1), (x + 0.7, 25.5, 0.3), "copper", "head", (x, 21.5, -0.4), "z", angle)
        for x, angle in ((-2.2, 22.5), (0, 0), (2.2, -22.5))
    ]
    gear = [
        shape
        for number, angle in enumerate((0, 45))
        for shape in (
            Shape((-2.2, 6.5, -5.4 - number * 0.02), (2.2, 7.5, -4.9), "gold", "body", (0, 7, -5), "z", angle),
            Shape((-0.5, 4.8, -5.41 - number * 0.02), (0.5, 9.2, -4.9), "gold", "body", (0, 7, -5), "z", angle),
        )
    ]
    return [
        *duck(),
        *tuft,
        # Goggles pushed up on the forehead
        *on("head", ((-4.8, 20.4, -4.7), (4.8, 21.4, 2.8), "strap")),
        *both("head", (0.5, 20.7, -5.6), (3.52, 23.3, -4.2), "brass"),
        *both("head", (1.0, 21.2, -5.9), (3.0, 22.8, -5.5), "glass"),
        # Leather apron, brass gear with a hole
        *on("body", ((-4.1, 3.6, -5), (4.1, 10.2, -4.3), "dark_leather")),
        *gear,
        *on("body", ((-1.5, 5.5, -5.5), (1.5, 8.5, -5), "gold"), ((-0.6, 6.4, -5.7), (0.6, 7.6, -5.3), "strap")),
    ]


# endregion
# region Frames

# Bones that go along with another one
PARENTS = {
    "neck": "body",
    "tail": "body",
    "wing": "body",
    "head": "neck",
    "eye": "head",
    "lid": "head",
    "bill": "head",
    "jaw": "head",
    "mouth": "head",
    "tongue": "head",
}
JAW_HINGE, BILL_HINGE = (0, 15.4, -4.6), (0, 15.6, -4.5)


class Frame(NamedTuple):
    """How far each bone is from where it stands, which bones turn (hinge, axis, angle), and what else shows."""

    moves: dict
    turns: dict = {}
    shown: tuple = ()
    hidden: tuple = ()


def mirrored(frame: Frame) -> Frame:
    """The same step with the other foot."""
    swap = {"right": "left", "left": "right"}

    def other(bone: str) -> str:
        name, _, side = bone.rpartition("_")
        return f"{name}_{swap[side]}" if side in swap else bone

    return frame._replace(moves={other(bone): (-x, y, z) for bone, (x, y, z) in frame.moves.items()})


STRIDE = Frame(
    {
        "body": (0, -0.25, 0),
        "neck": (0, 0, -0.35),
        "head": (0, 0, -0.45),
        "tail": (0.45, 0, 0),
        "foot_right": (0, 0.5, -1.9),
        "leg_right": (0, 0.4, -0.7),
        "foot_left": (0, 0, 1.8),
        "leg_left": (0, 0, 1.4),
        "wing_right": (0, 0, 0.35),
        "wing_left": (0, 0, -0.35),
    }
)
PASS = Frame(
    {
        "body": (0.6, 0.35, 0),
        "head": (0, 0, 0.35),
        "tail": (-0.3, 0, 0),
        "foot_left": (0.2, 1.5, 0.3),
        "leg_left": (0.2, 1.4, 0.2),
        "wing_right": (0, 0.2, 0),
        "wing_left": (0, 0.2, 0),
    }
)
# Belly at Y = 0, the feet paddle below it
PADDLE = Frame(
    {
        "body": (0, -2.95, 0),
        "head": (0, -0.3, -0.2),
        "tail": (0.4, 0.3, 0),
        "foot_right": (0, -1.4, -0.6),
        "leg_right": (0, -1.4, -0.4),
        "foot_left": (0, -1.1, 4.4),
        "leg_left": (0, -1.1, 4.0),
    }
)


def flap(angle: float) -> dict:
    x, y, z = SHOULDER
    return {"wing_right": (SHOULDER, "z", angle), "wing_left": ((-x, y, z), "z", -angle)}


FRAMES = (
    # 0 idle
    Frame({}),
    # 1-4 waddle: right foot in front, left foot passes, and the same with the other one
    STRIDE,
    PASS,
    mirrored(STRIDE),
    mirrored(PASS),
    # 5-6 swim
    PADDLE,
    mirrored(PADDLE),
    # 7-8 quack: half open, then wide open with lifted wings
    Frame({"head": (0, 0.25, 0)}, {"jaw": (JAW_HINGE, "x", -22.5)}, ("mouth", "tongue")),
    Frame(
        {"head": (0, 0.7, -0.4), "neck": (0, 0.2, 0), "mouth": (0, -0.3, 0), "jaw": (0, -0.3, 0), "tongue": (0, -0.5, 0)},
        {"jaw": (JAW_HINGE, "x", -45), "tongue": (JAW_HINGE, "x", -22.5), "bill": (BILL_HINGE, "x", 22.5), **flap(22.5)},
        ("mouth", "tongue"),
    ),
    # 9 sit: on the ground, feet in front, eyes half shut
    Frame(
        {
            "body": (0, -2.95, 0),
            "neck": (0, -0.3, 0),
            "head": (0, -0.6, 0),
            "foot_right": (0.5, 0, -2.9),
            "foot_left": (-0.5, 0, -2.9),
        },
        shown=("lid",),
        hidden=("leg",),
    ),
)


def little(frame: Frame) -> Frame:
    """The same for a chick: it moves as far as its legs are long, and turns around its own hinges."""
    across, up = 0.34, 0.36
    hinges = {
        "jaw": (0, 8.4, -4.5),
        "tongue": (0, 8.4, -4.5),
        "bill": (0, 8.5, -4.5),
        "wing_right": CHICK_SHOULDER,
        "wing_left": (-CHICK_SHOULDER[0], *CHICK_SHOULDER[1:]),
    }
    return frame._replace(
        moves={bone: (x * across, y * up, z * across) for bone, (x, y, z) in frame.moves.items()},
        turns={
            bone: (tuple(value * CHICK_SIZE for value in hinges[bone]), axis, angle)
            for bone, (_, axis, angle) in frame.turns.items()
        },
    )


CHICK_FRAMES = tuple(little(frame) for frame in FRAMES)
# Only seen in some frames
SELDOM = ("lid", "mouth", "tongue")


def base(bone: str) -> str:
    """Without the side."""
    return bone.removesuffix("_right").removesuffix("_left")


def posed(shapes: list, frame: Frame) -> list:
    result = []
    for shape in shapes:
        name = base(shape.bone)
        if name in frame.hidden or (name in SELDOM and name not in frame.shown):
            continue
        if shape.bone in frame.turns:
            if shape.angle:
                raise ValueError(f"cannot turn twice: {shape}")
            origin, axis, angle = frame.turns[shape.bone]
            shape = shape._replace(origin=origin, axis=axis, angle=angle)
        bone = shape.bone
        while bone:
            shape = shape.moved(frame.moves.get(bone, (0, 0, 0)))
            bone = PARENTS.get(base(bone))
        result.append(shape)
    return result


# endregion
