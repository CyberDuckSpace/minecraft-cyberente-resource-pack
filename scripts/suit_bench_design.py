"""
Draws the suit benches of the main stations and of Quakenburg: the same bench as on the moon, made of what each place is built of.

The bench of the moon, the normal one, is in ``generate_suit_modules.py``; an older pack knows only that one. Used by that script,
not run on its own.
"""

SIZE = 16
WHOLE = range(SIZE)

EDGE = 0x1B202B
WHITE = 0xF4F8FF

# Behind the glass; "." is the glass, "v" the visor and "c" the light on the chest
SUIT = """
..........
...wwww...
..wvvvvw..
..wvvVVw..
...wwww...
.wwwccwww.
.w.wwww.w.
...wwww...
..........
"""
SUIT_AT = (3, 5)

# In the workshop of Quakenburg instead of the suit: a brass gear ("v") that turns one of copper ("w")
GEARS = """
....v.....
.v.vVv.v..
..vVVVv...
.vV...Vv..
vVV.c.VVv.
.vV...Vv.w
..vVVVv.ww
.v.vVv.w.w
....v...ww
"""

# On the mat; "m" is the mat, the rest is the same for all
MAT = """
mmmmmmmmmmmm
mkkkkkkmmmwm
mkhggdkmmsmm
mkgccdkmmsmm
mkgccdkmmoom
mkdddtkmmoom
mkkkkkkmmmmm
mmmmmmmmmmmm
mmLLmmmmsssm
mLllLmmmsmmm
mmLLmmmmsssm
mmmmmmmmmmmm
"""
MAT_AT = (2, 2)
TOOLS = {
    "k": EDGE,
    "h": 0x8E99AB,
    "g": 0x596374,
    "d": 0x394150,
    "c": 0x3FE6F5,
    "t": 0xE8B83C,
    "w": WHITE,
    "s": 0xA9B3C2,
    "o": 0xF27A1E,
}


def shade(color: int, by: float) -> int:
    channels = [color >> shift & 0xFF for shift in (16, 8, 0)]
    return sum(max(0, min(255, round(channel * by))) << shift for channel, shift in zip(channels, (16, 8, 0), strict=True))


def grain(x: int, y: int) -> int:
    """The same noise each time, 0 to 6."""
    return (x * 7 + y * 13 + x * y * 5 + (x ^ y) * 3) % 7


# ---------------------------------------------------------------- Materials, each a colour for a place


def bricks(light: int, mortar: int, width: int = 6, height: int = 3):
    def at(x: int, y: int) -> int:
        row = y // height
        if y % height == height - 1 or (x + row % 2 * (width // 2)) % width == width - 1:
            return mortar
        top = y % height == 0
        return shade(light, (1.1 if top else 0.96) + (grain(x // 2, y) - 3) * 0.02)

    return at


def planks(color: int, height: int = 4):
    def at(x: int, y: int) -> int:
        if y % height == height - 1:
            return shade(color, 0.68)
        streak = grain(x // 3, y) in (1, 4)
        return shade(color, 0.88 if streak else 1.06 if y % height == 0 else 1)

    return at


def log(color: int):
    """Standing: its grain runs up and down."""

    def at(x: int, y: int) -> int:
        return shade(color, 0.84 if grain(x, y // 4) in (0, 3) else 1.08 if x % 2 == 0 else 0.98)

    return at


def layers(colors: tuple):
    """Rock in layers that are not quite straight."""

    def at(x: int, y: int) -> int:
        wave = (x // 5 + 1) % 2
        return shade(colors[(y + wave) // 2 % len(colors)], 1 + (grain(x, y) - 3) * 0.015)

    return at


def smooth(color: int):
    def at(x: int, y: int) -> int:
        return shade(color, 1 + (grain(x, y) - 3) * 0.012)

    return at


# ---------------------------------------------------------------- Ornaments: (x, y) to colour, over everything else


def meadow() -> dict:
    grass = {(x, 15 - up): 0x5E9E3A if up else 0x4A8230 for x in WHOLE for up in range(1 + (grain(x, 3) > 3))}
    flower = {(1, 12): 0xFFD84A, (0, 13): 0xFFD84A, (2, 13): 0xFFD84A, (1, 13): 0xF27A1E, (1, 14): 0x3C7A28}
    other = {(14, 13): WHITE, (13, 14): WHITE, (15, 14): WHITE, (14, 14): 0xFFD84A}
    return grass | flower | other


def embers() -> dict:
    glow = {(x, 15): 0xFFC23A if x % 3 else 0xFF8A1E for x in WHOLE}
    glow |= {(x, 14): 0xF2641E for x in WHOLE if grain(x, 5) > 2}
    glow |= {(x, 13): 0xB8301A for x in WHOLE if grain(x, 5) > 4}
    cracks = {(1, 11): 0xF2641E, (2, 10): 0xB8301A, (14, 9): 0xF2641E, (14, 10): 0xF2641E, (13, 11): 0xB8301A, (1, 6): 0xB8301A}
    return glow | cracks


def crystals() -> dict:
    """Blossoms of the End in both corners."""
    left = {(0, 14): 0x8A5AA8, (1, 13): 0xB57BD6, (0, 12): 0xE6C6F5, (1, 12): 0xF6E8FF, (2, 12): 0xE6C6F5, (1, 11): 0xE6C6F5}
    right = {(15, 14): 0x8A5AA8, (15, 13): 0x8A5AA8, (14, 12): 0xB57BD6, (14, 11): 0xF6E8FF, (15, 11): 0xE6C6F5, (13, 11): 0xE6C6F5}
    right |= {(14, 10): 0xE6C6F5}
    return left | right


def moss() -> dict:
    """It hangs from the plate; small mushrooms glow at the feet."""
    long = (2, 1, 3, 5, 2, 1, 1, 2, 1, 1, 2, 1, 4, 2, 1, 3)
    hanging = {(x, 2 + down): 0x6E9A32 if (x + down) % 3 else 0x557A24 for x in WHOLE for down in range(long[x])}
    mushrooms = {(0, 13): 0xFFB04A, (1, 13): 0xFFD98A, (2, 13): 0xFFB04A, (1, 14): 0xE8E0D0, (1, 15): 0xE8E0D0}
    mushrooms |= {(14, 12): 0xFFD98A, (13, 13): 0xFFB04A, (14, 13): 0xFFB04A, (15, 13): 0xFFB04A, (14, 14): 0xE8E0D0, (14, 15): 0xE8E0D0}
    return hanging | mushrooms


def dust() -> dict:
    """What the wind has left there, and rivets."""
    heap = {(x, 15 - up): 0xC4683A if up == 0 else 0xD98250 for x in WHOLE for up in range(1 + (x < 5) + (x < 3) + (x > 12))}
    return heap | {(x, y): 0xF0D0B0 for x in (1, 14) for y in (5, 11)}


def rivets() -> dict:
    """Brass at the corners of the copper, and the print of a webbed foot between them."""
    heads = {(x, y): 0xF6CB45 for x in (1, 14) for y in (5, 9, 13)}
    webbed = {(x, y): 0xFF9A2E for x, y in ((7, 1), (5, 1), (9, 1), (6, 1), (8, 1), (7, 2), (6, 2), (8, 2), (7, 3), (5, 0), (7, 0), (9, 0))}
    return heads | webbed


# ---------------------------------------------------------------- The benches

LOOKS = {
    "earth": {
        "plate": smooth(0xA9ADB2),
        "frame": planks(0x7A5A34),
        "posts": log(0xB8945F),
        "stripe": (0x7CC72E, 0x8FDD3A),
        "glass": 0x16242A,
        "visor": (0xFFD84A, 0xFFF0A8),
        "light": 0x7CC72E,
        "mat": 0x4F7F2B,
        "lamp": (0xFFD84A, 0xFFF6C8),
        "ornament": meadow,
    },
    "mars": {
        "plate": smooth(0x5A4A48),
        "frame": layers((0xB8562E, 0xC96A3A, 0xA84A28, 0xD07C48)),
        "posts": smooth(0x7E3A24),
        "stripe": (0xF4F0E8, 0xF27A1E),
        "glass": 0x24140F,
        "visor": (0xF29A3A, 0xFFD08A),
        "light": 0x3FE6F5,
        "mat": 0x8C3A1E,
        "lamp": (0xF27A1E, 0xFFD08A),
        "ornament": dust,
    },
    "nether": {
        "plate": smooth(0x35303A),
        "frame": bricks(0x7A2226, 0x36100F),
        "posts": bricks(0x3A2024, 0x1C0C10, 4, 4),
        "stripe": (0xFF8A1E, 0xFFC23A),
        "glass": 0x1C080A,
        "visor": (0xFF8A1E, 0xFFD86A),
        "light": 0xFF4A2A,
        "mat": 0x7A1418,
        "lamp": (0xFF8A1E, 0xFFE28A),
        "ornament": embers,
    },
    "end": {
        "plate": smooth(0xA878A8),
        "frame": bricks(0xE2E4A8, 0xB4B67C),
        "posts": bricks(0xA97BA9, 0x7C567E, 8, 4),
        "stripe": (0x8A3FC8, 0xC78AF2),
        "glass": 0x140C22,
        "visor": (0xC78AF2, 0xF0DCFF),
        "light": 0x8A3FC8,
        "mat": 0x4B2A6E,
        "lamp": (0xE6C6F5, 0xFFFFFF),
        "ornament": crystals,
    },
    "verdania": {
        "plate": planks(0x2F8478, 3),
        "frame": smooth(0xE6E0D6),
        "posts": log(0x3AA396),
        "stripe": (0xFFB04A, 0xFFD98A),
        "glass": 0x0C2422,
        "visor": (0x4AE0C8, 0xC8FFF4),
        "light": 0xFFB04A,
        "mat": 0x1E5E56,
        "lamp": (0xFFB04A, 0xFFEFC0),
        "ornament": moss,
    },
    # Not in a main station, but in the workshop of Professor Zahnrad
    "town": {
        "plate": smooth(0x5FA08C),
        "frame": planks(0xA8703E),
        "posts": log(0xC8703A),
        "stripe": (0xD9A441, 0xF6CB45),
        "glass": 0x2A1A12,
        "picture": GEARS,
        "white": 0xD97B42,
        "visor": (0xE0A83E, 0xFFE39A),
        "light": 0xF6CB45,
        "mat": 0xB83A32,
        "lamp": (0xFF8A3C, 0xFFF3A8),
        "ornament": rivets,
    },
}


def side(look: dict) -> list:
    pixels = [[look["posts" if x < 2 or x > 13 else "frame"](x, y) for x in WHOLE] for y in WHOLE]
    for x in WHOLE:
        pixels[0][x] = shade(look["plate"](x, 0), 1.18)
        pixels[1][x] = look["plate"](x, 1)
        pixels[2][x] = shade(look["plate"](x, 2), 0.7)
        pixels[3][x] = look["stripe"][x // 2 % 2]
    colors = {
        ".": look["glass"],
        "w": look.get("white", 0xE4E8EE),
        "v": look["visor"][0],
        "V": look["visor"][1],
        "c": look["light"],
    }
    paint(pixels, look.get("picture", SUIT), SUIT_AT, colors)
    # The frame throws a shadow on the glass
    for x in range(SUIT_AT[0], SUIT_AT[0] + 10):
        pixels[SUIT_AT[1]][x] = shade(look["glass"], 0.5)
    for (x, y), color in look["ornament"]().items():
        pixels[y][x] = color
    # The corners hold it together
    for y in range(3, SIZE):
        for x in (0, SIZE - 1):
            pixels[y][x] = shade(pixels[y][x], 0.72)
    return finished(pixels)


def top(look: dict) -> list:
    pixels = [[look["plate"](x, y) for x in WHOLE] for y in WHOLE]
    for i in WHOLE:
        for x, y, by in ((i, 0, 0.62), (0, i, 0.62), (i, 15, 0.5), (15, i, 0.5)):
            pixels[y][x] = shade(look["plate"](x, y), by)
    mat = {"m": look["mat"], "l": look["lamp"][1], "L": look["lamp"][0]}
    paint(pixels, MAT, MAT_AT, TOOLS | mat)
    return finished(pixels)


def bottom(look: dict) -> list:
    edge = (0, SIZE - 1)
    return finished([[shade(look["frame"](x, y), 0.5 if x in edge or y in edge else 0.75) for x in WHOLE] for y in WHOLE])


def paint(pixels: list, picture: str, at: tuple, colors: dict) -> None:
    for y, row in enumerate(picture.split()):
        for x, letter in enumerate(row):
            pixels[at[1] + y][at[0] + x] = colors[letter]


def finished(pixels: list) -> list:
    return [[(color >> 16 & 0xFF, color >> 8 & 0xFF, color & 0xFF, 255) for color in row] for row in pixels]


def textures(name: str) -> dict:
    look = LOOKS[name]
    return {"side": side(look), "top": top(look), "bottom": bottom(look)}
