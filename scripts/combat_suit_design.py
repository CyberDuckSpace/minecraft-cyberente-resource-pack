"""
Draws the combat suit: the worn textures of every material and the icons, without writing files.

Textures have twice the resolution of vanilla armor (128x64) and its layout. Every suit has two sheets per layer: the base,
and a gray one that takes the color of the player (accents and the glass of the visor).
"""

S = 2  # pixels per model unit
CLEAR = (0, 0, 0, 0)


def ramp(*colors):
    """outline, dark, base, light, highlight"""
    return [((c >> 16) & 255, (c >> 8) & 255, c & 255, 255) for c in colors]


CLOTH = {
    "leather": ramp(0x24211F, 0x36322E, 0x47423C, 0x57514A, 0x6A635A),
    "chain": ramp(0x121417, 0x24282E, 0x3C424B, 0x5A626D, 0x7E8894),
    "copper": ramp(0x1C1A1E, 0x2A2A31, 0x393A44, 0x494B57, 0x5C5F6D),
    "iron": ramp(0x15191F, 0x222831, 0x2E3641, 0x3B4552, 0x4C5867),
    "diamond": ramp(0x0E1920, 0x182832, 0x223844, 0x2F4A58, 0x3F5F6F),
    "netherite": ramp(0x0D0D10, 0x17171B, 0x212126, 0x2D2D33, 0x3C3C44),
}
PLATE = {
    "leather": ramp(0x3B2415, 0x5F3B22, 0x855532, 0xA06B42, 0xBF8A5C),
    "chain": ramp(0x23272E, 0x3E4550, 0x5B6573, 0x788393, 0x9FAAB8),
    "copper": ramp(0x56261A, 0x8A402B, 0xB9603F, 0xDA825B, 0xF7B08A),
    "iron": ramp(0x4A505A, 0x7D8590, 0xAAB1BA, 0xCBD1D7, 0xEEF1F4),
    "diamond": ramp(0x0F4A50, 0x1F7F84, 0x37ADAE, 0x6BD0CC, 0xBDF3EC),
    "netherite": ramp(0x1D1B20, 0x38353C, 0x524E57, 0x6E6974, 0x9A94A1),
}
STEEL = ramp(0x23272D, 0x454B54, 0x69717C, 0x8D96A1, 0xBAC2CB)
RUBBER = ramp(0x0C0D0F, 0x191B1F, 0x282B31, 0x3A3E46, 0x555B65)
# Gray: these take the color of the player
ACCENT = ramp(0x5A5A5A, 0xA4A4A4, 0xD8D8D8, 0xF0F0F0, 0xFFFFFF)
GLASS = ramp(0x3C3C3C, 0x8C8C8C, 0xCDCDCD, 0xF4F4F4, 0xFFFFFF)
SHINE = (0xFF, 0xFF, 0xFF, 255)
LAMP = (0x5C, 0xF2, 0xFF, 255)
RED = (0xF2, 0x46, 0x3C, 255)

# How massive the plates are; better armor has more of them
LEVELS = {"leather": 0, "chain": 1, "copper": 1, "iron": 1, "diamond": 2, "netherite": 3}


class Face:
    """One face of a box. x runs from the front (sides) or from the outside (arms, legs) if it is flipped so."""

    def __init__(self, sheet, x, y, w, h, flip=False):
        self.sheet, self.x, self.y, self.w, self.h, self.flip = sheet, x * S, y * S, w * S, h * S, flip

    def dot(self, x, y, color, accent=False):
        if 0 <= x < self.w and 0 <= y < self.h:
            column = self.x + (self.w - 1 - x if self.flip else x)
            row = self.y + y
            self.sheet.accent[row][column] = color if accent else CLEAR
            if not accent:
                self.sheet.base[row][column] = color

    def rect(self, x0, y0, x1, y1, color, accent=False):
        """Half open."""
        for y in range(y0, y1):
            for x in range(x0, x1):
                self.dot(x, y, color, accent)

    def cloth(self, y0, y1, r):
        """Quilted fabric with folds, or rings of chain mail."""
        if r is CLOTH["chain"]:
            for y in range(y0, y1):
                for x in range(self.w):
                    self.dot(x, y, r[0] if (x + y) % 2 else r[4] if (x + y // 2) % 4 == 0 else r[2])
            return
        for y in range(y0, y1):
            for x in range(self.w):
                fold = (y + (x // 4) % 2) % 4
                self.dot(x, y, r[1] if fold == 3 else r[3] if fold == 0 and x % 4 in (1, 2) else r[2])

    def plate(self, x0, y0, x1, y1, r, cut=0, accent=False, shadow=True):
        """A bevelled plate: light above, dark below, corners cut off and a shadow on what is under it."""
        for y in range(y0, y1):
            for x in range(x0, x1):
                corner = min(x - x0, x1 - 1 - x) + min(y - y0, y1 - 1 - y)
                if corner < cut:
                    continue
                if y == y1 - 1 or (corner == cut and cut and y > (y0 + y1) // 2):
                    c = r[0]
                elif y == y0:
                    c = r[4]
                elif corner == cut and cut:
                    c = r[3]
                elif x in (x0, x1 - 1):
                    c = r[1]
                elif y == y0 + 1:
                    c = r[3]
                elif y == y1 - 2 and y1 - y0 > 5:
                    c = r[1]
                else:
                    c = r[2]
                self.dot(x, y, c, accent)
        if shadow:
            for x in range(x0 + cut, x1 - cut):
                if 0 <= x < self.w and y1 < self.h:
                    self.dot(x, y1, RUBBER[0])

    def band(self, y0, y1, r, accent=False):
        """Runs around the box, so it has no side edges."""
        for y in range(y0, y1):
            self.rect(0, y, self.w, y + 1, r[3] if y == y0 else r[0] if y == y1 - 1 and y1 - y0 > 2 else r[2], accent)

    def bolts(self, r, *points):
        for x, y in points:
            self.dot(x, y, r[4])
            self.dot(x, y + 1, r[0])

    def wear(self, r, *points):
        """Scratches of two pixels: old, used plates."""
        for x, y in points:
            self.dot(x, y, r[4])
            self.dot(x + 1, y + 1, r[1])

    def hose(self, points, r=STEEL):
        """A ribbed hose, two pixels wide, through points on a line."""
        n = 0
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            steps = max(abs(bx - ax), abs(by - ay))
            for i in range(steps + 1):
                x, y = ax + round((bx - ax) * i / steps), ay + round((by - ay) * i / steps)
                down = abs(by - ay) >= abs(bx - ax)
                light, dark = (r[3], r[1]) if n % 2 == 0 else (r[1], r[0])
                self.dot(x, y, light)
                self.dot(x + (1 if down else 0), y + (0 if down else 1), dark)
                n += 1


class Sheet:
    def __init__(self):
        self.base = [[CLEAR] * (64 * S) for _ in range(32 * S)]
        self.accent = [[CLEAR] * (64 * S) for _ in range(32 * S)]

    def box(self, u, v, w, h, d, limb=False):
        return {
            "top": Face(self, u + d, v, w, d),
            "bottom": Face(self, u + d + w, v, w, d),
            "right": Face(self, u, v + d, d, h, True),
            "front": Face(self, u + d, v + d, w, h),
            "left": Face(self, u + d + w, v + d, d, h),
            "back": Face(self, u + d + w + d, v + d, w, h, limb),
        }


# ---------------------------------------------------------------- Worn


def visor(f, x0, y0, x1, y1, cut=1):
    """Colored trim, dark seal, colored glass with a reflection."""
    f.plate(x0 - 2, y0 - 2, x1 + 2, y1 + 2, ACCENT, cut, accent=True, shadow=False)
    f.plate(x0 - 1, y0 - 1, x1 + 1, y1 + 1, [RUBBER[0]] * 5, max(cut - 1, 0), shadow=False)
    for y in range(y0, y1):
        for x in range(x0, x1):
            part = (y - y0) / max(1, y1 - 1 - y0)
            f.dot(x, y, GLASS[3] if part < 0.2 else GLASS[2] if part < 0.65 else GLASS[1], True)
    f.rect(x0 + 1, y0 + 1, x0 + 4, y0 + 2, SHINE)
    f.dot(x0 + 1, y0 + 2, SHINE)


def helmet(s, material):
    c, p, level = CLOTH[material], PLATE[material], LEVELS[material]
    h = s.box(0, 0, 8, 8, 8)
    front, back, top = h["front"], h["back"], h["top"]
    sides = (h["right"], h["left"])
    h["bottom"].rect(0, 0, 16, 16, RUBBER[1])
    if level == 0:  # fabric hood, sewn straps, a plate around the glass
        for f in (front, back, *sides, top):
            f.cloth(0, 16, c)
        for f in (top, back):
            f.rect(7, 0, 9, 16, p[2])
            for y in range(1, 16, 3):
                f.rect(7, y, 9, y + 1, p[0])
        for f in sides:
            f.plate(5, 5, 11, 11, p, 1)
            f.rect(7, 7, 9, 9, STEEL[3])
            f.band(2, 4, p)
        back.band(2, 4, p)
        front.band(1, 3, p)
        front.plate(1, 3, 15, 13, p, 2, shadow=False)
        visor(front, 4, 6, 12, 10, 2)
    else:
        for f in (front, back, *sides, top):
            f.plate(0, 0, 16, 16, p, shadow=False)
        # Ridge from the forehead to the neck
        top.plate(5, 0, 11, 16, p, shadow=False)
        top.rect(7, 0, 9, 16, ACCENT[2], True)
        back.plate(5, 0, 11, 9, p)
        back.rect(7, 1, 9, 8, ACCENT[2], True)
        top.bolts(p, (2, 3), (13, 3), (2, 11), (13, 11))
        back.plate(2, 9, 14, 14, STEEL if level > 1 else p, 1)
        for x in (4, 7, 10):
            back.rect(x, 11, x + 2, 12, RUBBER[0])
        for f in sides:  # cheek plate, ear cap, filter
            f.plate(0, 8, 7, 15, p, 1)
            f.plate(5, 3, 13, 11, STEEL if level != 2 else p, 2)
            f.plate(7, 5, 11, 9, ACCENT, 1, accent=True, shadow=False)
            f.dot(8, 6, LAMP)
            if level == 3:  # second shell
                f.plate(3, 0, 16, 3, p)
        visor(front, 2, 6, 14, 10)
        front.plate(0, 0, 16, 4, p)  # heavy brow
        front.plate(6, 0, 10, 5 if level == 3 else 4, p, shadow=False)
        front.bolts(p, (2, 1), (13, 1))
        if level > 1:  # jaw on both sides
            front.plate(0, 11, 6, 16, p, 1)
            front.plate(10, 11, 16, 16, p, 1)
        front.plate(4, 11, 12, 16, STEEL, 1)
        for x in (6, 9):
            front.rect(x, 13, x + 1, 15, RUBBER[0])
        front.rect(7, 13, 9, 14, RUBBER[0])
    # The seal to the suit, on every helmet
    for f in (back, *sides):
        f.band(14, 16, STEEL)


def chest(s, material):
    c, p, level = CLOTH[material], PLATE[material], LEVELS[material]
    b = s.box(16, 16, 8, 12, 4)
    front, back, top = b["front"], b["back"], b["top"]
    sides = (b["right"], b["left"])
    around = (front, back, *sides)
    for f in around:
        f.cloth(0, 24, c)
    top.rect(0, 0, 16, 8, c[1])
    top.plate(3, 0, 13, 8, STEEL, shadow=False)
    if level == 0:
        harness(front, back, sides, p)
    else:
        plates(front, sides, p, level)
    # Ring that seals the suit to the helmet, belt
    for f in around:
        f.band(0, 3, STEEL)
        f.band(20, 23, RUBBER if level else p)
        f.rect(0, 23, f.w, 24, c[1])
    for x in (3, 7, 8, 12):
        front.dot(x, 1, STEEL[4])
    front.plate(6, 20, 10, 23, STEEL, shadow=False)
    if level:
        for f in sides:
            f.plate(2, 19, 6, 23, STEEL if level == 3 else c, shadow=False)
    life_support(back, p, level)


def harness(front, back, sides, p):
    """Leather: straps with one small chest plate."""
    for f in (front, back):
        for x in (2, 12):
            f.rect(x, 0, x + 2, 21, p[2])
            f.rect(x, 0, x + 1, 21, p[3])
            for y in (4, 12, 18):
                f.rect(x, y, x + 2, y + 1, STEEL[4])
    front.plate(4, 6, 12, 13, p, 1)
    front.plate(5, 8, 11, 10, ACCENT, accent=True, shadow=False)
    front.plate(5, 14, 11, 19, STEEL, 1)
    front.rect(6, 15, 10, 17, RUBBER[0])
    front.dot(7, 16, LAMP)
    front.dot(9, 16, RED)
    front.hose([(10, 2), (10, 14)])
    for f in sides:
        f.band(12, 14, p)
        f.hose([(0, 17), (3, 15), (7, 12)])


def plates(front, sides, p, level):
    """Two chest plates with the colored panel between them, plates over the belly below."""
    if level > 1:
        for y in (16, 12):
            front.plate(3, y, 13, y + 4, p, 1, shadow=False)
    else:
        front.plate(4, 12, 12, 18, p, 1)
    front.plate(0, 3, 8, 13, p, 1)
    front.plate(8, 3, 16, 13, p, 1)
    front.plate(5, 4, 11, 12, ACCENT, 1, accent=True)
    front.plate(6, 6, 10, 10, STEEL, shadow=False)
    front.rect(7, 7, 9, 8, LAMP)
    front.dot(7, 8, RED)
    front.bolts(p, (2, 5), (13, 5), (2, 10), (13, 10))
    if level == 3:  # second layer below the collar
        for x in (1, 11):
            front.rect(x, 7, x + 4, 11, p[3])
            front.rect(x, 11, x + 4, 12, p[1])
        front.plate(0, 2, 5, 6, p)
        front.plate(11, 2, 16, 6, p)
    for f in sides:
        f.plate(0, 4, 8, 11 if level < 3 else 13, p, 1)
        if level > 1:
            f.plate(0, 13, 8, 19, p, 1)
        f.hose([(0, 17), (3, 15), (7, 12)])
    # From the chest plates down and around to the back
    for x in (0, 14):
        front.hose([(x, 12), (x, 18)])


def life_support(back, p, level):
    if level == 0:  # one bottle
        back.plate(4, 4, 12, 19, p, 1)
        tank(back, 6, 5, 18, STEEL)
        back.rect(4, 8, 12, 9, p[4])
        back.rect(4, 15, 12, 16, p[4])
        return
    back.plate(0 if level > 1 else 1, 3, 16 if level > 1 else 15, 20, p, 1)
    for x in (2, 10):
        tank(back, x, 5, 18, p if level == 3 else STEEL)
    back.plate(6, 4, 10, 13, RUBBER)
    back.rect(7, 6, 9, 7, LAMP)
    back.rect(7, 8, 9, 9, RED)
    back.plate(6, 14, 10, 19, STEEL)
    back.rect(7, 16, 9, 17, RUBBER[0])
    if level == 3:
        back.plate(1, 3, 15, 6, p, 1)
        back.bolts(p, (3, 4), (12, 4))


def tank(f, x, y0, y1, r):
    """A bottle, four pixels wide, with a colored band."""
    for y in range(y0, y1):
        for i, shade in enumerate((1, 4, 2, 0)):
            if y in (y0, y1 - 1) and i in (0, 3):
                continue
            f.dot(x + i, y, r[shade])
    for y in (y0 + 4, y0 + 5):
        for i, shade in enumerate((1, 4, 2, 1)):
            f.dot(x + i, y, ACCENT[shade], True)


def arms(s, material):
    c, p, level = CLOTH[material], PLATE[material], LEVELS[material]
    a = s.box(40, 16, 4, 12, 4, True)
    ring = [a[n] for n in ("right", "front", "left", "back")]
    for f in ring:
        f.cloth(0, 24, c)
    a["bottom"].rect(0, 0, 8, 8, RUBBER[1])
    if level == 0:
        a["top"].cloth(0, 8, c)
        a["top"].plate(1, 1, 7, 7, p, 1, shadow=False)
        for f in ring:
            f.plate(0, 0, 8, 5, p)
            f.rect(0, 2, 8, 3, ACCENT[2], True)
            f.band(12, 14, p)
            f.band(18, 20, p)
    else:
        a["top"].plate(0, 0, 8, 8, p, shadow=False)
        a["top"].plate(2, 2, 6, 6, p, 1, shadow=False)
        depth = 7 if level != 2 else 8
        for f in ring:
            if level > 1:  # further plates below the first
                f.plate(0, depth, 8, depth + 3, p, shadow=level == 2)
            if level == 3:
                f.plate(0, depth + 3, 8, depth + 6, p)
            f.plate(0, 0, 8, depth, p, shadow=level == 1)
            f.rect(0, 3, 8, 4, ACCENT[3], True)
            f.rect(0, 4, 8, 5, ACCENT[2], True)
        for f in (a["right"], a["front"], a["back"]):
            f.plate(0 if level > 1 else 1, 14, 8 if level > 1 else 7, 20, p, 1)
            if level == 3:
                f.rect(3, 16, 5, 18, p[0])
        a["right"].wear(p, (5, 1))
    for f in ring:  # sealed gloves
        f.band(19, 21, STEEL)
        f.rect(0, 21, 8, 24, RUBBER[2])
        f.rect(0, 23, 8, 24, RUBBER[1])
    if level > 1:
        a["front"].plate(1, 21, 7, 23, p, shadow=False)


def legs(s, material):
    c, p, level = CLOTH[material], PLATE[material], LEVELS[material]
    hips = s.box(16, 16, 8, 12, 4)
    for name in ("right", "front", "left", "back"):
        hips[name].cloth(14, 24, c)
    leg = s.box(0, 16, 4, 12, 4, True)
    ring = [leg[n] for n in ("right", "front", "left", "back")]
    for f in ring:
        f.cloth(0, 24, c)
    leg["top"].rect(0, 0, 8, 8, c[1])
    front, side, back = leg["front"], leg["right"], leg["back"]
    if level == 0:
        for f in ring:
            f.band(4, 6, p)
        front.plate(1, 9, 7, 14, p, 1)
        side.rect(3, 0, 5, 14, ACCENT[2], True)
        return
    front.plate(0 if level > 1 else 1, 1, 8 if level > 1 else 7, 8, p, 1)
    side.plate(0, 1, 8, 8 if level < 3 else 9, p, 1)
    side.rect(3, 3, 5, 7, ACCENT[2], True)
    if level > 1:
        back.plate(0, 1, 8, 8, p, 1)
    if level == 3:
        front.plate(0, 1, 8, 5, p)
        side.plate(1, 9, 7, 14, p, 1)
    front.plate(0, 8, 8, 14, p if level > 1 else STEEL, 1)  # knee
    front.rect(3, 10, 5, 12, p[0] if level > 1 else STEEL[0])


def boots(s, material):
    p, level = PLATE[material], LEVELS[material]
    boot = s.box(0, 16, 4, 12, 4, True)
    ring = [boot[n] for n in ("right", "front", "left", "back")]
    boot["bottom"].rect(0, 0, 8, 8, RUBBER[1])
    for f in ring:
        f.rect(0, 14, 8, 24, RUBBER[2])
        f.band(14, 16, ACCENT, True)
        f.rect(0, 22, 8, 24, RUBBER[1])
        for x in (1, 4, 7):
            f.dot(x, 23, RUBBER[3])
    if level == 0:
        for f in ring:
            f.rect(0, 16, 8, 22, p[1])
            f.band(18, 20, p)
        return
    for f in ring:
        f.plate(0 if level > 1 else 1, 16, 8 if level > 1 else 7, 20, p, 1)
    boot["front"].plate(1, 19, 7, 23, STEEL if level < 3 else p, 1, shadow=False)
    if level == 3:
        for f in (boot["right"], boot["left"]):
            f.plate(0, 19, 8, 23, p, 1, shadow=False)


def outer_layer(material):
    """Helmet, chestplate and boots."""
    sheet = Sheet()
    for part in (helmet, chest, arms, boots):
        part(sheet, material)
    return sheet


def inner_layer(material):
    """Leggings."""
    sheet = Sheet()
    legs(sheet, material)
    return sheet


# ---------------------------------------------------------------- Icons
#
# 0 to 4 are the shades of the plates, a and b the colored accents, G and g the glass, the rest is the same on every suit.

LETTERS = {"k": RUBBER[0], "c": RUBBER[2], "t": STEEL[2], "T": STEEL[4], "L": LAMP, "r": RED, "w": SHINE}
COLORED = {"a": ACCENT[2], "b": ACCENT[1], "G": GLASS[3], "g": GLASS[1]}

ICONS = {
    "helmet": [
        "................",
        "................",
        "....00000000....",
        "...0433aa3340...",
        "..043322223340..",
        "..032222222230..",
        "..000000000000..",
        "..0akkkkkkkka0..",
        "..0akGwwGGGka0..",
        "..0bkggggggkb0..",
        "..01kkkkkkkk10..",
        "..0320tTTt0230..",
        "..0210tkkt0120..",
        "...00ttkktt00...",
        "....00000000....",
        "................",
    ],
    "chestplate": [
        "................",
        "..000.tTTt.000..",
        ".04330tttt03340.",
        ".03224333343220.",
        ".0aa02222220aa0.",
        ".0220432234022..",
        ".01102baab20110.",
        ".04302bLrb20430.",
        ".03202baab20320.",
        ".02100011000210.",
        ".0tt0043340.tt0.",
        ".0cc0022220.cc0.",
        "....00433400....",
        "....00222200....",
        "....kkkTTkkk....",
        "................",
    ],
    "leggings": [
        "................",
        "...kkkkTTkkkk...",
        "...0433003340...",
        "...0322002230...",
        "...0a220022a0...",
        "...0a210012a0...",
        "...0b10..01b0...",
        "...0cc0..0cc0...",
        "...0430..0340...",
        "...02k0..0k20...",
        "...0110..0110...",
        "...0cc0..0cc0...",
        "...0cc0..0cc0...",
        "...0000..0000...",
        "................",
        "................",
    ],
    "boots": [
        "................",
        "................",
        "................",
        "...aaaa..aaaa...",
        "...bbbb..bbbb...",
        "...0430..0340...",
        "...0320..0230...",
        "...0210..0120...",
        "..04330..03340..",
        ".043220..022340.",
        ".021110..011120.",
        ".tTTttt..tttTTt.",
        ".kkkkkk..kkkkkk.",
        "................",
        "................",
        "................",
    ],
}

# Behind the shoulders and over the chest
ICON_BACKPACK = [
    ".....mmmmmm.....",
    "...PPmmPPmmPP...",
    "................",
    *["....P......P...."] * 6,
    "....PPPPPPPP....",
    *["................"] * 6,
]
BAG = {"p": (0x6F, 0x7B, 0x45, 255), "P": (0x4C, 0x56, 0x2E, 255), "m": (0x9C, 0x86, 0x5A, 255)}


def icon(material, piece, has_backpack=False):
    """The base and the gray sheet."""
    colors = LETTERS | BAG | {str(shade): color for shade, color in enumerate(PLATE[material])}
    rows = ICONS[piece]
    if has_backpack:
        rows = ["".join(o if o != "." else r for o, r in zip(*pair)) for pair in zip(ICON_BACKPACK, rows)]
    base = [[colors.get(letter, CLEAR) for letter in row] for row in rows]
    return base, [[COLORED.get(letter, CLEAR) for letter in row] for row in rows]


def dyed(base, accent, dye):
    """What the game shows: the gray sheet, multiplied with the color, over the base."""
    return [
        [(*(a[i] * dye[i] // 255 for i in range(3)), 255) if a[3] else b for a, b in zip(*rows)]
        for rows in zip(accent, base)
    ]
