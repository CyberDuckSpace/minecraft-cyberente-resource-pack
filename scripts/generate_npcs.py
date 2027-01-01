#!/usr/bin/env python3
"""
Generates the skins of the NPCs in the stations: Luna (moon), Ares (Mars), Gaia (earth), Silva (Verdania),
Orion (pilot in the main station), Nova (shop), Vega (buys things), Iris (sells flags),
Felix (leads to the Lucky Block islands), Tilda (to the random recipes), Turbo (to the car races) and a prisoner. All of them are drawn here, letter by letter.

The plugin shows a mannequin with the skin ``cyberente:entity/npc/<id>``, but only to Java players with this pack.
Everybody else, also Bedrock players, sees a figure of the game in colored clothes.

Writes java/assets/cyberente/textures/entity/npc/<id>.png: player skins of 64x64 for the wide model.

Run from the repo root: ``python3 -I scripts/generate_npcs.py``. ``--preview <file>`` only draws all of them from the
front and the back. No dependencies besides the standard library.
"""

import math
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / "java/assets/cyberente/textures/entity/npc"

SIZE = 64
CLEAR = (0, 0, 0, 0)

HEAD, BODY, LIMB = (8, 8, 8), (8, 12, 4), (4, 12, 4)

# Part: size, corner of the inner and of the outer layer in the texture
PARTS = {
    "head": (HEAD, (0, 0), (32, 0)),
    "body": (BODY, (16, 16), (16, 32)),
    "right_arm": (LIMB, (40, 16), (40, 32)),
    "left_arm": (LIMB, (32, 48), (48, 48)),
    "right_leg": (LIMB, (0, 16), (0, 32)),
    "left_leg": (LIMB, (16, 48), (0, 48)),
}

# How much light a face gets
LIGHT = {"up": 1.07, "down": 0.74, "right": 0.93, "left": 0.93, "front": 1.0, "back": 0.95}


# ---------------------------------------------------------------- Characters
#
# A face is a list of rows, one letter per pixel; "." stays empty (only in the outer layer). A picture shows a face as
# somebody sees it who stands in front of it. "side" ends at the front edge; the other side is its mirror image. The
# same goes for the limbs: they show the right one, "outer" ends at the front edge, "inner" starts there.

SKIN_FACE = {"up": ["hhhhhhhh"] * 8, "down": ["SSSSSSSS"] * 8}


def rows(*parts) -> list:
    """Rows from single rows and (row, how often)."""
    result = []
    for part in parts:
        result += [part] if isinstance(part, str) else [part[0]] * part[1]
    return result


LUNA = {
    "colors": {
        "s": 0xF6D7C3, "S": 0xE0B49E, "p": 0xF0B4A8, "m": 0xDB8F86, "W": 0xFFFFFF, "i": 0x2E8BD8, "e": 0x7F8FB0,
        "h": 0xB9CDEB, "H": 0xDCE8FA, "k": 0x8CA3CC,
        "w": 0xF2F5F9, "g": 0xC2CAD6, "G": 0x8D98AA, "d": 0x47536A,
        "b": 0x63C5F2, "B": 0x2D8FD0, "c": 0xA8F0FF, "y": 0xFFF3B8,
    },
    "head": {
        "front": ["hHHhhhkh", "hHhhhhhk", "hhsshhhk", "hesssSek", "kWissiWk", "kpsSSspk", "hssmmssh", "kSssssSk"],
        "side": ["hhhhHHhh", "khhhHhhh", "khhhhhhh", "kkhhhhsh", "kkhhSssh", "kkhhSsss", "kkhhhSss", "kkkhhSSs"],
        "back": ["hhhHHhhh", "hhhHHhhh", "khhhhhhk", "khhhhhhk", "khkhhkhk", "khkhhkhk", "kkkhhkkk", "kkkkkkkk"],
        "up": ["hhhhhhhh", "hhHHhhhh", "hHHhhhkh", "hHhhhkhh", "hHhhhkhh", "hHHhhkhh", "hhHHhkhh", "hHHhhhkh"],
        "down": ["SSSSSSSS"] * 8,
    },
    "hat": {
        "front": ["bbbbbbbb", "hHh..hhk", "Hh....hk", "h......k", "h......k", "h......k", "h......k", "........"],
        "side": ["bbbbbbbb", "hhhhhhhh", "khhwwwhh", "khhwBwhh", "khhwwwhh", "khhhwhhh", "kkhhhwh.", ".kkk...."],
        "back": ["bbbbbbbb", "hhhHHhhh", "hhhHHhhh", "khhhhhhk", "khhhhhhk", "khkhhkhk", "kkkhhkkk", ".kkkkkk."],
        "up": ["........", "........", "........", "bbbbbbbb", "bbbbbbbb", "........", "........", "........"],
    },
    "body": {
        "front": rows("GwwggwwG", "wwwggwww", "wwwwwwww", "wwwwwwww", "wwwwwwww", "bwwwwwwb", "wwwwwwww", "wgwwwwgw",
                      "gwwwwwwg", "GGGGGGGG", "wwwwwwww", "gwwwwwwg"),
        "side": rows("gwwg", ("wwww", 2), "wggw", "wwww", "bbbb", "wwww", ("wggw", 2), "GGGG", "wwww", "gwwg"),
        "back": rows("GwwwwwwG", ("wwwwwwww", 4), "bbbbbbbb", ("wwwwwwww", 3), "GGGGGGGG", "wwwwwwww", "gwwwwwwg"),
        "up": ["GGGGGGGG"] * 4,
        "down": ["gggggggg"] * 4,
    },
    "jacket": {
        "front": ["ggg..ggg", "G..BBB.G", "..BBB...", "..BB....", "..BB....", "..BBB.B.", "...BBB..", "........",
                  ".dddddd.", ".dcycBd.", "........", "........"],
        "side": rows("gggg", ("....", 8), "GggG", ("....", 2)),
        "back": ["gggggggg", ".GGGGGG.", ".GwwwwG.", ".GwbbwG.", ".GwbbwG.", ".GwwwwG.", ".GdGGdG.", ".GdGGdG.",
                 ".GGGGGG.", "GgggggGG", "........", "........"],
    },
    "arm": {
        "front": rows(("wwww", 2), "bbbb", ("wwww", 2), "gGGg", ("wwww", 2), "wwww", "BBBB", ("dddd", 2)),
        "outer": rows(("wwww", 2), "bbbb", ("wwww", 2), "gGGg", ("wwww", 3), "BBBB", ("dddd", 2)),
        "up": ["wwww", "wggw", "wggw", "wwww"],
        "down": ["dddd"] * 4,
    },
    "sleeve": {
        "front": rows("gggg", "g..g", ("....", 7), "bbbb", ("....", 2)),
        "outer": rows("gggg", "gBBg", "....", ("....", 3), ".dd.", ".dcd", ".dd.", "bbbb", ("....", 2)),
        "inner": rows("gggg", ("....", 8), "bbbb", ("....", 2)),
        "back": rows("gggg", "g..g", ("....", 7), "bbbb", ("....", 2)),
        "up": ["gggg", "gwwg", "gwwg", "gggg"],
    },
    "leg": {
        "front": rows(("wwww", 3), "gwwg", "gGGg", "gGGg", ("wwww", 2), "bbbb", "wwww", "gwwg", "dddd"),
        "outer": rows(("wbbw", 5), "wbbw", ("wwww", 2), "bbbb", "wwww", "gwwg", "dddd"),
        "inner": rows(("wwww", 8), "bbbb", "wwww", "gwwg", "dddd"),
        "back": rows(("wwww", 4), ("gggg", 2), ("wwww", 2), "bbbb", "wwww", "gwwg", "dddd"),
        "up": ["wwww"] * 4,
        "down": ["dddd"] * 4,
    },
    "trousers": {
        "front": rows(("....", 8), "bbbb", ("....", 2), "GGGG"),
        "outer": rows(("....", 8), "bbbb", ("....", 2), "GGGG"),
        "down": ["dddd"] * 4,
    },
}

ARES = {
    "colors": {
        "s": 0xC98A5E, "S": 0xA76C45, "m": 0x8A4A38, "W": 0xF4EDE2, "i": 0x5A2A12, "e": 0x2A1A14, "x": 0xE0AE8A,
        "h": 0x3A251C, "H": 0x51352A, "k": 0x2A1A14,
        "r": 0xA8402A, "R": 0xC95B38, "q": 0x7A2A1D, "d": 0x3B2A27, "D": 0x57403A,
        "o": 0xD9A441, "O": 0xF3CF76, "n": 0x97692A, "g": 0x8B7F7B, "f": 0xFF6A2B,
    },
    "head": {
        "front": ["hhhhhhhh", "hhhhhhhh", "hssssssh", "seesseSs", "sWissiWs", "ssxSSsss", "hhhmmhhh", "khhhhhhk"],
        "side": ["hhhhhhhh", "hhhhhhhh", "hhhhhhhs", "hhhhhsss", "hhhSssss", "khhSssss", "khhhhhhh", "kkkkhhhh"],
        "back": ["hhhhhhhh", "hhhhhhhh", "hhhhhhhh", "hhhhhhhh", "hhhhhhhh", "khhhhhhk", "kkhhhhkk", "SSSSSSSS"],
        "up": ["hhhhhhhh"] * 8,
        "down": ["SSSSSSSS"] * 8,
    },
    "hat": {
        "front": ["rrROORrr", "rROffORr", "oonOOnoo", "r......r", "r......r", "R......R", "q......q", "........"],
        "side": ["rrrRRrrr", "rrrRRrrr", "nooooooo", "qrrrrrr.", "qrrorrr.", "qrrrrR..", ".qqrrq..", "........"],
        "back": ["rrRffRrr", "rrRffRrr", "nonffnon", "qrrRRrrq", "qrrRRrrq", "qrrrrrrq", ".qqqqqq.", "........"],
        "up": ["rrRffRrr", "rRRffRRr", "rRRffRRr", "rRRffRRr", "rRRffRRr", "rRRffRRr", "rRRffRRr", "rrRffRrr"],
    },
    "body": {
        "front": rows("qrqqqqrq", "rRrrrrRr", "rRqqqqqr", "rqqqqqqr", "rqqqqqqr", "qqqqqqqq", "dqqqqqqd", "dqqqqqqd",
                      "dqqqqqqd", "DDDDDDDD", "qrqrqrqr", "qrqrqrqr"),
        "side": rows(("qrrq", 5), ("dDDd", 3), "dddd", "DDDD", ("rqrq", 2)),
        "back": rows("qrrrrrrq", "rRRrrRRr", "rRRrrRRr", ("rRrqqrRr", 2), ("qrrqqrrq", 3), "dqqqqqqd", "DDDDDDDD",
                     ("rqrqrqrq", 2)),
        "up": ["rrrrrrrr"] * 4,
        "down": ["dddddddd"] * 4,
    },
    "jacket": {
        "front": ["oo....oo", "........", "....OOO.", "......O.", "..OOO.O.", ".O..O...", ".O..O...", "..OO....",
                  "........", "nnnOOnnn", "r.r..r.r", "r.r..r.r"],
        "side": rows("oooo", "r..r", ("....", 7), "nnnn", ("r.r.", 2)),
        "back": ["oooooooo", "roooooor", "........", "...oo...", "...oo...", "...oo...", "...oo...", "........",
                 "........", "nnnnnnnn", "r.r..r.r", "r.r..r.r"],
        "up": ["oooooooo", "o......o", "o......o", "oooooooo"],
    },
    "arm": {
        "front": rows(("rrrr", 4), ("dDDd", 2), "nnnn", ("rRRr", 3), ("dddd", 2)),
        "outer": rows(("rrrr", 4), ("dDDd", 2), "nnnn", ("rRRr", 3), ("dddd", 2)),
        "up": ["rrrr"] * 4,
        "down": ["dddd"] * 4,
    },
    "sleeve": {
        "front": rows("oooo", "rRRr", "rRRr", "oooo", ("....", 2), "nnnn", ("rRRr", 2), "nnnn", ("....", 2)),
        "outer": rows("oooo", "RROR", "RORR", "oooo", ("....", 2), "nnnn", "rRRr", "rOOr", "nnnn", ("....", 2)),
        "inner": rows("oooo", ("....", 5), "nnnn", ("qrrq", 2), "nnnn", ("....", 2)),
        "up": ["oooo", "oRRo", "oRRo", "oooo"],
    },
    "leg": {
        "front": rows(("dDDd", 4), "nOOn", "nOOn", ("rRRr", 3), "qrrq", ("dddd", 2)),
        "outer": rows(("dDDd", 4), ("nnnn", 2), ("qrrr", 3), "qrrq", ("dddd", 2)),
        "inner": rows(("dddd", 4), ("nnnn", 2), ("rrrq", 3), "qrrq", ("dddd", 2)),
        "up": ["dddd"] * 4,
        "down": ["kkkk"] * 4,
    },
    "trousers": {
        "front": rows(("rRRr", 2), "oooo", "....", ("nOOn", 2), ("....", 4), ("gggg", 2)),
        "outer": rows(("rRRr", 3), "oooo", ("....", 6), ("gggg", 2)),
        "back": rows(("rRRr", 2), "oooo", ("....", 7), ("gggg", 2)),
        "inner": rows(("....", 10), ("gggg", 2)),
        "down": ["gggg"] * 4,
    },
}

ORION = {
    "colors": {
        "s": 0x9C6542, "S": 0x7D4C31, "m": 0x6A3428, "W": 0xF7F3EA, "i": 0x2B1B12, "e": 0x1C1414, "p": 0xA06A48,
        "h": 0x1E1B22, "H": 0x38323F, "k": 0x121016,
        "n": 0x1D2B5C, "N": 0x2B3E7E, "u": 0x131C40, "t": 0x0D132C,
        "*": 0xFFFFFF, "+": 0xA9C4FF, "v": 0x5B4AA8,
        "o": 0xE2B23C, "O": 0xFFE08A, "q": 0xA67A1E, "w": 0xE9EDF5, "g": 0xB4BCCB, "l": 0x5A3A26, "L": 0x3E2719,
        "a": 0x6FE3FF, "A": 0x2AA3D9,
    },
    "head": {
        "front": ["hhhhhhhh", "hhhhhhhh", "hssssssh", "seesseSs", "sWissiWs", "sspSSpss", "sSsmmsSs", "SsSSSSsS"],
        "side": ["hhhhhhhh", "hhhhhhhh", "hhhhhhhs", "hhhhhsss", "hhhSssss", "khhSssss", "kkhhssss", "kkkSSSss"],
        "back": ["hhhhhhhh", "hhhhhhhh", "hhhhhhhh", "hhHhhhhh", "hhhhhHhh", "khhhhhhk", "kkhhhhkk", "SkkkkkkS"],
        "up": ["hhhhhhhh"] * 8,
        "down": ["SSSSSSSS"] * 8,
    },
    "hat": {
        "front": ["nnnNNnnn", "LooLLooL", "oAaooAao", ".oo..oo.", "........", "........", "........", "........"],
        "side": ["nnnNNnnn", "nnNNnnnn", "lllllllL", "un.uun..", ".unnu...", ".unnu...", "..uu....", "........"],
        "back": ["nnnNNnnn", "nn*NNnnn", "llllllll", "unnnn+nu", "u*nnnnnu", "unnn*nnu", ".uuuuuu.", "........"],
        "up": ["nnnNNnnn", "nnnNN*nn", "n+nNNnnn", "nnnNNnnn", "nnnNNn+n", "n*nNNnnn", "nnnNNnnn", "nnnNNnnn"],
    },
    "body": {
        "front": rows("nwwwwwwn", "nnwwwwnn", "NnnwwnnN", "NnnuunnN", "nnnuunnn", "n*nuun+n", "nnnuunnn", "nnnuu*nn",
                      "nnnuunnn", "llllllll", "nn+uunnn", "nnnuun*n"),
        "side": rows("nnnn", "n*nn", ("nnnn", 2), "nn+n", ("nnnn", 2), "*nnn", "nnnn", "llll", "nn*n", "nnnn"),
        "back": rows("nnnnnnnn", "n*nnnn+n", "nnnnnnnn", "nnnnnnnn", "nnnn*nnn", "nnn*nnnn", "nn*nnnnn", "nnnnnnnn",
                     "nn+nnn*n", "llllllll", "nnnnnnnn", "nnn+nnnn"),
        "up": ["nnnnnnnn"] * 4,
        "down": ["uuuuuuuu"] * 4,
    },
    "jacket": {
        "front": ["ow....wo", "oo....oo", ".oo..oo.", "..oooo..", "..o..o..", "..o..o..", "..o..o..", "..o..o..",
                  "..o..o..", "lllOOlll", "NNo..oNN", "NNo..oNN"],
        "side": rows("oooo", ("....", 8), "llll", ("NNNN", 2)),
        "back": ["owwwwwwo", ".owwwwo.", "..oooo..", "........", "........", "........", "........", "........",
                 "........", "llllllll", "NNNuuNNN", "NNNuuNNN"],
        "up": ["wwwwwwww", "w......w", "w......w", "ww....ww"],
    },
    "arm": {
        "front": rows(("nnnn", 2), "n*nn", ("nnnn", 2), "nn+n", ("nnnn", 2), "oooo", "llll", ("LllL", 2)),
        "outer": rows(("nnnn", 2), "nn+n", "nnnn", "*nnn", ("nnnn", 2), "nn*n", "oooo", "llll", ("LllL", 2)),
        "up": ["nnnn"] * 4,
        "down": ["LLLL"] * 4,
    },
    "sleeve": {
        "front": rows("oooo", "OqOq", ("....", 6), "oOOo", ("....", 3)),
        "outer": rows("oooo", "qOqO", "....", ".vv.", "v**v", ".vv.", ("....", 2), "oOOo", ("....", 3)),
        "inner": rows("oooo", ("....", 7), "oooo", ("....", 3)),
        "back": rows("oooo", "OqOq", ("....", 6), "oOOo", ("....", 3)),
        "up": ["oooo", "oOOo", "oOOo", "oooo"],
    },
    "leg": {
        "front": rows(("uttu", 6), ("tttt", 1), "llll", ("LllL", 3), "LLLL"),
        "outer": rows(("uoot", 7), "llll", ("LllL", 3), "LLLL"),
        "inner": rows(("tttt", 7), "llll", ("LllL", 3), "LLLL"),
        "back": rows(("tttt", 7), "llll", ("LllL", 3), "LLLL"),
        "up": ["uuuu"] * 4,
        "down": ["kkkk"] * 4,
    },
    "trousers": {
        "front": rows(("nn..", 3), "oo..", ("....", 3), "oooo", ("....", 4)),
        "outer": rows(("nnnn", 3), "oooo", ("....", 3), "oooo", ("....", 4)),
        "back": rows(("nnnn", 3), "oooo", ("....", 3), "oooo", ("....", 4)),
        "inner": rows(("....", 7), "oooo", ("....", 4)),
    },
}

NOVA = {
    "colors": {
        "s": 0xF2C6A0, "S": 0xD9A17A, "p": 0xF0AE8D, "f": 0xE0A882, "m": 0xC2594D, "W": 0xFFFFFF, "i": 0x2F9E4F,
        "e": 0x9C4A1E,
        "h": 0xC9531E, "H": 0xE87A34, "k": 0x98390F,
        "g": 0x3FA648, "G": 0x5CC95E, "u": 0x2A7A37, "U": 0x1E5A29,
        "o": 0xF48A1F, "O": 0xFFAC4A, "q": 0xC96A10, "y": 0xFFE36B, "Y": 0xFFF6BF,
        "l": 0x6B4226, "L": 0x4A2C18, "d": 0x37414F, "D": 0x4D5A6C, "w": 0xF4F4EE, "c": 0x7CE7FF,
    },
    "head": {
        "front": ["hhHHhhhh", "hHHhhhhh", "hHsssshh", "hessssek", "hWissiWh", "spfSSfps", "sssmmsss", "SsssssSS"],
        "side": ["hhhhHHhh", "hhhhHhhh", "khhhhhhh", "khhhhhsh", "kkhhSssh", "kkhhSsss", "SkkhSsss", "SSSSSSss"],
        "back": ["hhhHHhhh", "hhhHHhhh", "hhhhhhhh", "khhhhhhk", "khhkkhhk", "kkhkkhkk", "SkkkkkkS", "SSSSSSSS"],
        "up": ["hhhhhhhh"] * 8,
        "down": ["SSSSSSSS"] * 8,
    },
    "hat": {
        "front": ["gGyYYyGg", "ggGyyGgg", "UUUUUUUU", "h......h", "h......h", "h......h", ".......h", "........"],
        "side": ["ggggGGgg", "gggGGggg", "uuuuuUUU", "...khhh.", "..kkhh..", "...khh..", "....h...", "........"],
        "back": ["gggGGggg", "gggGGggg", "uuuHHuuu", "...HH...", "..hHHh..", "..hhhh..", "..khhk..", "...kk..."],
        "up": ["gggGGggg", "ggGGGGgg", "gGGGGGGg", "gGGuuGGg", "gGGuuGGg", "gGGGGGGg", "ggGGGGgg", "gggGGggg"],
    },
    "body": {
        "front": rows("gGssssGg", "ggGssGgg", "ggqggqgg", "gooooOog", "gooooOog", "gooooOog", "gooooOog", "goooooog",
                      "goooooog", "llllllll", "dooooood", "doooooqd"),
        "side": rows(("gggg", 2), "uggg", ("uggo", 6), "llll", ("dddo", 2)),
        "back": rows("ggGGGGgg", "gggGGggg", "gqggggqg", "ggqggqgg", "gggqqggg", "ggqggqgg", "gqggggqg", "uggggggu",
                     "uggggggu", "llllllll", ("dddddddd", 2)),
        "up": ["gggggggg"] * 4,
        "down": ["dddddddd"] * 4,
    },
    "jacket": {
        "front": ["GG....GG", ".q....q.", ".q....q.", "..yy....", ".yYYy...", "..yy....", "........", ".qqqqqq.",
                  ".qOOOOq.", "LllyyllL", ".qooooq.", ".qooooq."],
        "side": rows(("....", 9), "Llll", ".lLl", ".LLL"),
        "back": rows(("........", 9), "LlloolLL", "...oo...", "..o..o.."),
    },
    "arm": {
        "front": rows(("gGgg", 3), "gggg", "uuuu", ("ssss", 3), "sssS", ("ssss", 1), "ssss", "SssS"),
        "outer": rows(("ggGg", 3), "gggg", "uuuu", ("ssss", 4), "SsSs", ("ssss", 1), "SSSS"),
        "up": ["gGGg"] * 4,
        "down": ["SSSS"] * 4,
    },
    "sleeve": {
        "front": rows("GGGG", ("....", 2), "GGGG", "gggg", ("....", 3), "dddd", ("....", 3)),
        "outer": rows("GGGG", ".oo.", ".oo.", "GGGG", "gggg", ("....", 2), ".dd.", "dccd", ".dd.", ("....", 2)),
        "inner": rows("GGGG", ("....", 2), "GGGG", "gggg", ("....", 3), "dddd", ("....", 3)),
        "back": rows("GGGG", ("....", 2), "GGGG", "gggg", ("....", 3), "dddd", ("....", 3)),
    },
    "leg": {
        "front": rows("dDDd", "dDDd", "dDDd", ("dDDd", 5), ("lllL", 3), "LLLL"),
        "outer": rows(("dDDd", 8), ("Llll", 3), "LLLL"),
        "inner": rows(("dddd", 8), ("lllL", 3), "LLLL"),
        "back": rows(("dddd", 8), ("LllL", 3), "LLLL"),
        "up": ["dddd"] * 4,
        "down": ["LLLL"] * 4,
    },
    "trousers": {
        "front": rows("qooo", "qooo", "qqqq", ("....", 5), "OOOO", ("....", 3)),
        "outer": rows("lLLl", "lyLl", "LLLL", ("....", 5), "oooo", ("....", 3)),
        "inner": rows(("....", 8), "oooo", ("....", 3)),
        "back": rows(("....", 8), "oooo", ("....", 3)),
    },
}

VEGA = {
    "colors": {
        "s": 0xB97C56, "S": 0x96603F, "f": 0xA56C49, "m": 0x8A4038, "W": 0xFFFFFF, "i": 0x8A4FD0, "e": 0x2A2030,
        "h": 0x2E2A3A, "H": 0x4B4560, "k": 0x1D1A26,
        "v": 0x8A4FD0, "V": 0xA873E8, "u": 0x6535A3, "U": 0x47237A,
        "b": 0x333A48, "B": 0x475062, "D": 0x232833, "n": 0xE4E1EC, "N": 0xC2BDD0,
        "g": 0xE2B13C, "G": 0xF6D264, "q": 0xB07F1F, "y": 0xFFE36B, "Y": 0xFFF6BF, "c": 0x7CE7FF,
        "l": 0x3A2A24, "L": 0x271B17,
    },
    "head": {
        "front": ["hhhhHhhh", "hhhHHhhh", "hsssssHh", "seessees", "sWissiWs", "sssSSsss", "sssmmsss", "SsssssSS"],
        "side": ["hhhHHhhh", "hhhHhhhh", "khhhhhhs", "khhhhsss", "kkhhSsss", "SkkhSsss", "SSSSssss", "SSSSSSss"],
        "back": ["hhhHHhhh", "hhHHHHhh", "hhhhhhhh", "khhhhhhk", "kkhhhhkk", "SkkkkkkS", "SSSSSSSS", "SSSSSSSS"],
        "up": ["hhhHHhhh"] * 8,
        "down": ["SSSSSSSS"] * 8,
    },
    "hat": {
        "front": ["hhHHhhhh", "vvvvvvvv", "h......h", "........", "........", "........", "........", "........"],
        "side": ["hhHHhhhh", "vvvvvvvv", "hhhh....", "..ggg...", "..gcg...", "..ggg...", "....g...", ".....ggc"],
        "back": ["hhHHHHhh", "vvvggvvv", "..hHHh..", ".hhHHhh.", ".hhHHhh.", ".hhhhhh.", "..khhk..", "...kk..."],
        "up": ["hhhHHhhh", "hhHHHHhh", "hhHHHHhh", "hhhHHhhh", "hhhHHhhh", "hhHHHHhh", "hHHhhHHh", "hhhHHhhh"],
    },
    "body": {
        "front": rows("vVnssnVv", "vVnnnnVv", "vVunnuVv", "vvunnuvv", "vvunnuvv", "vvunnuvv", "vvunnuvv", "vvunnuvv",
                      "vvunnuvv", "llllllll", "vvubbuvv", "vvubbuvv"),
        "side": rows(("vvvv", 8), "uvvv", "llll", ("uvvv", 2)),
        "back": rows("vvVVVVvv", "vvvVVvvv", ("vvvvvvvv", 6), "uvvvvvvu", "llllllll", ("uvvuuvvu", 2)),
        "up": ["vvvvvvvv"] * 4,
        "down": ["bbbbbbbb"] * 4,
    },
    "jacket": {
        "front": ["VV....VV", "Vg....gV", ".g....g.", ".g....g.", ".g....g.", "gg....gg", "........", "........",
                  "........", "LLLyyLLL", "vg....gv", "vg....gv"],
        "side": rows("VVVV", ("....", 8), "LLLL", ("vvvv", 2)),
        "back": rows("VVVVVVVV", "........", "..gggg..", ".gGyyGg.", ".gyYYyg.", ".gyYYyg.", ".gGyyGg.", "..gggg..",
                     "........", "LLLLLLLL", ("vvv..vvv", 2)),
    },
    "arm": {
        "front": rows(("vVvv", 2), ("vvvv", 5), "uuuu", "nnnn", ("ssss", 2), "SssS"),
        "outer": rows(("vvVv", 2), ("vvvv", 5), "uuuu", "nNnn", ("ssss", 2), "SSSS"),
        "up": ["vVVv"] * 4,
        "down": ["SSSS"] * 4,
    },
    "sleeve": {
        "front": rows("gggg", ("....", 5), "gggg", "vvvv", ("....", 4)),
        "outer": rows("gGGg", "....", ".gg.", "gyYg", ".gg.", "....", "gggg", "vvvv", ("....", 4)),
        "inner": rows("gggg", ("....", 5), "gggg", "vvvv", ("....", 4)),
        "back": rows("gggg", ("....", 5), "gggg", "vvvv", ("....", 4)),
    },
    "leg": {
        "front": rows(("bBBb", 8), ("lllL", 3), "LLLL"),
        "outer": rows(("bbBb", 8), ("Llll", 3), "LLLL"),
        "inner": rows(("bbbb", 8), ("lllL", 3), "LLLL"),
        "back": rows(("bbbb", 8), ("LllL", 3), "LLLL"),
        "up": ["bbbb"] * 4,
        "down": ["LLLL"] * 4,
    },
    "trousers": {
        "front": rows("v...", "v...", "v...", "g...", ("....", 4), "gggg", ("....", 3)),
        "outer": rows(("vvvv", 3), "gggg", ("....", 4), "gggg", ("....", 3)),
        "inner": rows(("....", 8), "gggg", ("....", 3)),
        "back": rows(("vvvv", 3), "gggg", ("....", 4), "gggg", ("....", 3)),
    },
}

GAIA = {
    "colors": {
        "s": 0xF3CBAA, "S": 0xD9A584, "f": 0xE09A78, "m": 0xB9605A, "W": 0xFFFFFF, "i": 0x3E9A5A, "e": 0x8A4A24,
        "h": 0xB5562A, "H": 0xD9783C, "k": 0x8A3D1E,
        "y": 0xD9A93A, "Y": 0xF0C85A, "o": 0xB0832A, "O": 0x86621F,
        "w": 0xF1EEE2, "n": 0x4E7F8F, "N": 0x3A6472, "D": 0x2B4A55, "r": 0x2F7A6A, "R": 0x215A4E, "g": 0xBFC6CC, "c": 0x7CE7FF,
        "l": 0x5BBF5A,
    },
    "head": {
        "front": ["hhHHhhhh", "hHhhhhhh", "hhssSshh", "hesssseh", "sWissiWs", "sfsSSsfs", "ssSmmSss", "SssssssS"],
        "side": ["hhHHhhhh", "hhhHhhhh", "hhhhhhhh", "khhhhhss", "khhhSsss", "khhhSsss", "kkhhhsss", "kkhhhSSs"],
        "back": ["hhhHHhhh", "hhHhhHhh", "hhhhhhhh", "khhhhhhk", "khhkkhhk", "khhkkhhk", "kkhhhhkk", "kkkhhkkk"],
        "up": ["hhhHhhhh", "hhHhhhhh", "hHhhhkhh", "hHhhhkhh", "hHhhhkhh", "hhHhhkhh", "hhHhhhhh", "hhhHhhhh"],
        "down": ["SSSSSSSS"] * 8,
    },
    "hat": {
        "front": ["yyYYyyyy", "yYYYYyyy", "ooooooOo", "h......h", "h......h", "........", "........", "........"],
        "side": ["yyyYYyyy", "yyyYYyyy", "oooooooo", "hhhh....", "khhh....", "khhh....", ".hhh....", "..hl...."],
        "back": ["yyyYYyyy", "yyyYYyyy", "oooooooo", "hhhhhhhh", "khhkkhhk", ".hhkkhh.", ".hh..hh.", ".ll..ll."],
        "up": ["yyyYYyyy", "yyyYYyyy", "yyyYYyyy", "YYYYYYYY", "yyyYYyyy", "yyyYYyyy", "yyyYYyyy", "yyyYYyyy"],
    },
    "body": {
        "front": rows("yywsswyy", "yyowwoyy", ("yyyooyyy", 7), "yyyooyyy", "oyyooyyo", "ooyooyoo"),
        "side": rows("oyyo", ("yyyy", 9), "oyyo", "oooo"),
        "back": rows("oyyyyyyo", ("yyyyyyyy", 9), "oyyyyyyo", "oooooooo"),
        "up": ["yyyyyyyy"] * 4,
        "down": ["nnnnnnnn"] * 4,
    },
    "jacket": {
        "front": ["YY....YY", "oY....Yo", "...gg...", "........", "...gg...", ".lll....", ".l.lgg..", "........",
                  "YYY..YYY", "yYy..yYy", "yyy..yyy", "OOO..OOO"],
        "side": rows("YYYY", ("....", 7), "YYYY", ("yyyy", 2), "OOOO"),
        "back": ["YYYYYYYY", "YoooooOY", "YooOOooY", ".YooooY.", "..YYYY..", "........", "........", "........",
                 "YYYYYYYY", "yyyyyyyy", "yyyyyyyy", "OOOOOOOO"],
        "up": ["YYYYYYYY", "Y......Y", "Y......Y", "YY....YY"],
    },
    "arm": {
        "front": rows(("yYyy", 3), ("yyyy", 5), "oyyo", "OOOO", "ssss", "SssS"),
        "outer": rows(("yyYy", 3), ("yyyy", 5), "oyyo", "OOOO", "ssss", "SSSS"),
        "up": ["yYYy"] * 4,
        "down": ["SSSS"] * 4,
    },
    "sleeve": {
        "front": rows("YYYY", ("....", 5), "gggg", ("....", 1), "YYYY", ("....", 3)),
        "outer": rows("YYYY", "....", ".ll.", "l..l", ".ll.", "....", "gggg", "....", "YYYY", ("....", 3)),
    },
    "leg": {
        "front": rows(("nNnn", 6), "NNNN", ("rrRr", 4), "RRRR"),
        "outer": rows(("nnNn", 6), "NNNN", ("rRrr", 4), "RRRR"),
        "inner": rows(("nnnn", 6), "NNNN", ("rrrr", 4), "RRRR"),
        "up": ["nnnn"] * 4,
        "down": ["DDDD"] * 4,
    },
    "trousers": {
        "front": rows(("....", 6), "wwww", ("....", 4), "RRRR"),
        "outer": rows(("....", 6), "wwww", ("....", 4), "RRRR"),
        "down": ["DDDD"] * 4,
    },
}

SILVA = {
    "colors": {
        "s": 0x8E5B3C, "S": 0x6F442B, "f": 0xA06A48, "m": 0x6A2F33, "W": 0xF4FFF6, "i": 0x35D39A, "e": 0x1D1512,
        "h": 0x23202B, "H": 0x3B3648, "k": 0x15131B,
        "v": 0x1F6E5A, "V": 0x2F9176, "u": 0x15503F, "U": 0x0E382C,
        "b": 0x6B4A2F, "B": 0x8A6442, "D": 0x452D1B, "t": 0xC8B68A, "T": 0xA4926A,
        "c": 0x5DFFB0, "a": 0xB9FFE0, "A": 0x9C7BFF, "g": 0xB7C2BC,
    },
    "head": {
        "front": ["hhhhhhhh", "hhhhhHhh", "hsssssSh", "seessees", "sWissiWs", "sfsSSsfs", "sssmmsss", "SsssssSS"],
        "side": ["hhhhhhhh", "hhhHhhhh", "hhhhhhhs", "khhhhsss", "khhhSsss", "kkhhSsss", "kkhhssss", "kkkhSSSs"],
        "back": ["hhhhhhhh", "hhHhhHhh", "hhhhhhhh", "khhhhhhk", "khhhhhhk", "kkhhhhkk", "kkkhhkkk", "SSkhhkSS"],
        "up": ["hhhhhhhh"] * 8,
        "down": ["SSSSSSSS"] * 8,
    },
    "hat": {
        "front": ["bbBBbbbb", "DDDDDDDD", "BbbbbbbB", "h......h", "h......h", "........", "........", "........"],
        "side": ["bbbBBbbb", "DDcaDDDD", "BbacbbbB", "hhAh....", ".hhh....", ".hhh....", "..h.....", "..h....."],
        "back": ["bbbBBbbb", "DDDDDDDD", "BbbbbbbB", "..hHHh..", "..hHHh..", "...HH...", "...hh...", "...cc..."],
        "up": ["BbbbbbbB", "bbBBBBbb", "bBbbbbBb", "bBbDDbBb", "bBbDDbBb", "bBbbbbBb", "bbBBBBbb", "BbbbbbbB"],
    },
    "body": {
        "front": rows("vvtsstvv", "vVttttVv", "vVvttvVv", "vvvuuvvv", "vvvuuvvv", "vvvuuvvv", "vvvuuvvv", "uvvuuvvu",
                      "bbbbbbbb", "vvvuuvvv", "vvvuuvvv", "uvvuuvvu"),
        "side": rows("uvvu", ("vvvv", 6), "uvvu", "bbbb", ("vvvv", 2), "uvvu"),
        "back": rows("uvvvvvvu", ("vvvVVvvv", 6), "uvvvvvvu", "bbbbbbbb", ("vvvvvvvv", 2), "uvvvvvvu"),
        "up": ["vvvvvvvv"] * 4,
        "down": ["DDDDDDDD"] * 4,
    },
    "jacket": {
        "front": ["VV....VV", "bV....VV", "bb......", ".bb..ac.", "..bb.cA.", "...bb...", "....bb..", ".....bb.",
                  "DDDggDDD", "BB.....b", "Bb....BB", "......Bb"],
        "side": rows("VVVV", ("....", 7), "DDDD", ("....", 3)),
        "back": ["VVVVVVVV", "uVVVVVVb", "uu.VV.bb", ".u...bb.", "....bb..", "...bb...", "..bb....", ".bb.....",
                 "DDDDDDDD", "vvv..vvv", "vvv..vvv", "UUU..UUU"],
        "up": ["VVVVVVVV", "V......V", "V......V", "VV....VV"],
    },
    "arm": {
        "front": rows(("vVvv", 3), ("vvvv", 2), "uvvu", ("tTtt", 3), "bbbb", ("ssss", 1), "SssS"),
        "outer": rows(("vvVv", 3), ("vvvv", 2), "uvvu", ("ttTt", 3), "bbbb", ("ssss", 1), "SSSS"),
        "up": ["vVVv"] * 4,
        "down": ["SSSS"] * 4,
    },
    "sleeve": {
        "front": rows("VVVV", ("....", 4), "UUUU", ("....", 3), "DBBD", ("....", 2)),
        "outer": rows("VVVV", "....", ".cc.", "caac", ".cc.", "UUUU", ("....", 3), "DBBD", ("....", 2)),
        "inner": rows("VVVV", ("....", 4), "UUUU", ("....", 3), "DBBD", ("....", 2)),
        "back": rows("VVVV", ("....", 4), "UUUU", ("....", 3), "DBBD", ("....", 2)),
    },
    "leg": {
        "front": rows(("tTtt", 6), "TTTT", ("bbBb", 4), "DDDD"),
        "outer": rows(("ttTt", 6), "TTTT", ("bBbb", 4), "DDDD"),
        "inner": rows(("tttt", 6), "TTTT", ("bbbb", 4), "DDDD"),
        "up": ["tttt"] * 4,
        "down": ["DDDD"] * 4,
    },
    "trousers": {
        "front": rows(("....", 3), ".uu.", ".uu.", ("....", 1), "DDDD", ("....", 3), "DDDD", "...."),
        "outer": rows(("....", 1), "bbbb", "bgBb", "bBBb", "bbbb", ("....", 1), "DDDD", ("....", 3), "DDDD", "...."),
        "inner": rows(("....", 6), "DDDD", ("....", 3), "DDDD", "...."),
    },
}

IRIS = {
    "colors": {
        "s": 0xF2D0B5, "S": 0xD8AE92, "f": 0xE8A28C, "m": 0xB9605A, "W": 0xFFFFFF, "i": 0x2E6FB0, "e": 0x6B3A20,
        "h": 0xC0622A, "H": 0xDB7F45, "k": 0x8E4420,
        "b": 0x3F9BD8, "B": 0x6CB8EA, "d": 0x2B78B5, "D": 0x1F5A8A,
        "w": 0xF4F4F0, "r": 0xD8393A, "y": 0xF2C23A,
        "n": 0x24476E, "N": 0x1B3654, "t": 0xE8E8E2, "T": 0xBFC3C6,
    },
    "head": {
        "front": ["hhHhhHhh", "hHhhhhhh", "hhssSshh", "hesssseh", "sWissiWs", "sfsSSsfs", "ssSmmSss", "SssssssS"],
        "side": ["hhHHhhhh", "hhhHhhhh", "hhhhhhhh", "khhhhhss", "khhhSsss", "khhhSsss", "kkhhhsss", "kkhhhSSs"],
        "back": ["hhhHHhhh", "hhHhhHhh", "hhhhhhhh", "khhhhhhk", "khhHHhhk", "khhHHhhk", "kkhHHhkk", "kkkhhkkk"],
        "up": ["hhhHhhhh", "hhHhhhhh", "hHhhhkhh", "hHhhhkhh", "hHhhhkhh", "hhHhhkhh", "hhHhhhhh", "hhhHhhhh"],
        "down": ["SSSSSSSS"] * 8,
    },
    "hat": {
        "front": ["........", "bbbbbbbb", "........", "h......h", "h......h", "........", "........", "........"],
        "side": ["........", "bbbbbbbb", "........", "hhhh....", "khhh....", "khhh....", ".hhh....", "........"],
        "back": ["........", "bbbrybbb", "........", "...hh...", "...HH...", "...hh...", "...HH...", "...kk..."],
    },
    "body": {
        "front": rows("bbwsswbb", "bbdwwdbb", "bbbwwbbb", "bbbwwbrb", "bbbwwbyb", ("bbbwwbbb", 2), "DDDyyDDD",
                      ("bbbwwbbb", 2), "dbbwwbbd", "ddbwwbdd"),
        "side": rows("dbbd", ("bbbb", 6), "DDDD", ("bbbb", 2), "dbbd", "dddd"),
        "back": rows("dbbbbbbd", "bbbbbbbb", "bbwwwwbb", "bbrrrrbb", "bbyyyybb", "bbwwwwbb", "bbbbbbbb", "DDDDDDDD",
                     ("bbbbbbbb", 2), "dbbbbbbd", "dddddddd"),
        "up": ["bbbbbbbb"] * 4,
        "down": ["nnnnnnnn"] * 4,
    },
    "jacket": {
        "front": rows("BB....BB", "dB....Bd", ("........", 8), "BBBBBBBB", "dddddddd"),
        "side": rows("BBBB", ("....", 9), "BBBB", "dddd"),
        "back": rows("BBBBBBBB", ("........", 9), "BBBBBBBB", "dddddddd"),
        "up": ["BBBBBBBB", "B......B", "B......B", "BB....BB"],
    },
    "arm": {
        "front": rows(("bBbb", 3), ("bbbb", 5), "dbbd", "wwww", "ssss", "SssS"),
        "outer": rows(("bbBb", 3), ("bbbb", 5), "dbbd", "wwww", "ssss", "SSSS"),
        "up": ["bBBb"] * 4,
        "down": ["SSSS"] * 4,
    },
    "sleeve": {
        "front": rows("BBBB", ("....", 7), "wwww", ("....", 3)),
        "outer": rows("BBBB", "....", ".r..", ".y..", ("....", 4), "wwww", ("....", 3)),
    },
    "leg": {
        "front": rows(("nNnn", 6), "NNNN", ("ttTt", 4), "TTTT"),
        "outer": rows(("nnNn", 6), "NNNN", ("tTtt", 4), "TTTT"),
        "inner": rows(("nnnn", 6), "NNNN", ("tttt", 4), "TTTT"),
        "up": ["nnnn"] * 4,
        "down": ["TTTT"] * 4,
    },
    "trousers": {
        "front": rows(("....", 7), "tttt", ("....", 3), "TTTT"),
        "outer": rows(("....", 7), "tttt", ("....", 3), "TTTT"),
    },
}

FELIX = {
    "colors": {
        "s": 0xF3CBA4, "S": 0xD9A67D, "p": 0xF3A58C, "m": 0xC0676A, "W": 0xFFFFFF, "i": 0x2F8F56, "e": 0x5A3019,
        "h": 0x8A4B26, "H": 0xAD6535, "k": 0x63331A,
        "j": 0xF2C230, "J": 0xFFDD66, "q": 0xC58F1C,
        "v": 0x6A3FD0, "V": 0x9670F0, "u": 0x40248F, "U": 0x2E1A6B,
        "w": 0xF7F4EC, "g": 0xD3CDC2, "r": 0xEA4444, "R": 0xB32C34,
        "c": 0x5CE67E, "l": 0x2AA85C, "d": 0x2A2135, "*": 0xFFFFFF,
    },
    "head": {
        "front": ["hhhhhhhh", "hhhhhhhh", "hhssssHh", "heesseeh", "sWissiWs", "sppSSpps", "smWWWWms", "SssmmssS"],
        "side": ["hhhhhhhh", "hhhhhhhh", "hhhhHhhs", "khhhhhss", "khhhSsss", "kkhhSsss", "kkhhhsss", "kkkSSSss"],
        "back": ["hhhhhhhh", "hhhhhhhh", "hhhhhhhh", "hhHhhhhh", "hhhhhHhh", "khhhhhhk", "khkhhkhk", "SkkkkkkS"],
        "up": ["hhhhhhhh"] * 8,
        "down": ["SSSSSSSS"] * 8,
    },
    "hat": {
        "front": ["JJjjcjcj", "vvvvvlvv", "qqqqcqcq", "h......h", "h.......", "........", "........", "........"],
        "side": ["jjjwwjjJ", "vvvwrvvv", "qqqqqqqq", "khhhhh.h", "khhHh...", ".khh....", "..kh....", "........"],
        "back": ["jjjjjjjj", "vvvvvvvv", "qqqqqqqq", "hhhHHhhh", "khhHhhhk", "khkhhkhk", ".k.kk.k.", "........"],
        "up": ["jjjjjjjj", "jJJJJJJj", "jJqqqqJj", "jJqjjqJj", "jJqjjqJj", "jJqqqqJj", "jJJJJJJj", "jjjjjjjj"],
    },
    "body": {
        "front": ["jwwsswwj", "jjwwwwjj", "jjjwwjjj", "jvjjqjvj", "vVvjqvVv", "jvjjqjvj", "jjjjqjjj", "jvjjqjvj",
                  "vVvjqvVv", "jvjjqjvj", "dddddddd", "uuuUUuuu"],
        "side": ["jwwj", "jjjj", "jjjj", "jjvj", "jvVv", "jjvj", "jjjj", "jjvj", "jvVv", "jjvj", "dddd", "uuuu"],
        "back": ["jjwwwwjj", "jjjjjjjj", "jjjjjjjj", "jjjjjjjj", "jjjjjjjj", "jjjjjjjj", "jjjjjjjj", "jjjjjjjj",
                 "jjjjjjjj", "qjjjjjjq", "dddddddd", "uuuUUuuu"],
        "up": ["wwwwwwww"] * 4,
        "down": ["uuuuuuuu"] * 4,
    },
    "jacket": {
        "front": ["ww....ww", ".rrRRrr.", ".rr..rr.", "........", "...W....", "........", "...W....", "........",
                  "...W....", "........", "...JJ...", "........"],
        "side": rows(("....", 12)),
        "back": ["........", "..vvvv..", ".vVVVVv.", ".vv..Vv.", ".....Vv.", "....Vv..", "...Vv...", "...vv...",
                 "........", "...Vv...", "........", "........"],
    },
    "arm": {
        "front": rows(("wwww", 3), "rjlv", ("wwww", 3), "gwwg", "gggg", ("ssss", 2), "SssS"),
        "outer": rows(("wwww", 3), "rjlv", ("wwww", 4), "gggg", ("ssss", 2), "SSSS"),
        "inner": rows(("wwww", 2), "gwwg", "rjlv", ("gwwg", 4), "gggg", ("ssss", 2), "SSSS"),
        "up": ["wwww"] * 4,
        "down": ["SSSS"] * 4,
    },
    "sleeve": {
        "front": rows("jjjj", ("....", 2), "rjlv", ("....", 4), "wwww", ("....", 3)),
        # A die that shows a four
        "outer": rows("jjjj", ("....", 2), "rjlv", "*rr*", "rrrr", "rrrr", "*RR*", "wJJw", ("....", 3)),
        "inner": rows("jjjj", ("....", 2), "rjlv", ("....", 4), "wwww", ("....", 3)),
        "back": rows("jjjj", ("....", 2), "rjlv", ("....", 4), "wwww", ("....", 3)),
        "up": ["jjjj", "jJJj", "jJJj", "jjjj"],
    },
    "leg": {
        "front": rows(("uvvu", 8), "wwww", "wggw", ("dddd", 2)),
        "outer": rows(("ujju", 8), "wwww", "gwwg", ("dddd", 2)),
        "inner": rows(("uuuu", 8), "wwww", "gwwg", ("dddd", 2)),
        "back": rows(("uuuu", 8), "wwww", "gwwg", ("dddd", 2)),
        "up": ["uuuu"] * 4,
        "down": ["dddd"] * 4,
    },
    "trousers": {
        "front": rows(("....", 7), "jjjj", ("....", 3), "dddd"),
        "outer": rows(("....", 7), "jjjj", ("....", 3), "dddd"),
        "inner": rows(("....", 7), "jjjj", ("....", 3), "dddd"),
        "back": rows(("....", 7), "jjjj", ("....", 3), "dddd"),
    },
}

TILDA = {
    "colors": {
        "s": 0xF5D2B3, "S": 0xDDAF8B, "f": 0xEE9F8C, "m": 0xB8585C, "W": 0xFFFFFF, "i": 0x3A8F8A, "e": 0x9A6A2C,
        "h": 0xE9BE5B, "H": 0xF9DB8A, "k": 0xBE8C34,
        "j": 0x4F7FB8, "J": 0x739FD2, "q": 0x365C8C, "Q": 0x26426A,
        "w": 0xF6F2E8, "g": 0xD6CFC1,
        "b": 0x8A5A30, "B": 0xA97443, "d": 0x5A3719, "n": 0xE8C04A, "t": 0xC3CAD1, "T": 0x8A939C, "x": 0xD8403A,
        "o": 0xFF8A2B, "y": 0xFFD93B, "P": 0xF0579E, "G": 0x58C95A, "l": 0x7FE3F0, "L": 0xC9F7FB,
        "z": 0x3D2A1C,
    },
    "head": {
        "front": ["hhHhhhHh", "hHhhhhhh", "hhssshhh", "heesseeh", "sWissiWs", "ffsSSsff", "sPmWWmss", "SssssssS"],
        "side": ["hhHhhhhh", "hhhhHhhh", "hhhhhhhs", "khhhhsss", "khhSssss", "khhhssso", "kkhhhsss", "SkkhSSss"],
        "back": ["hhHhhhhh", "hhhhhHhh", "hHhhhhhh", "hhhhHhhk", "khhhhhhk", "khHhhhkk", "kkhkkhkk", "SkkSSkkS"],
        "up": ["hhhHhhhh", "hHhhhhhh", "hhhkkhHh", "hhkHHkhh", "hhkHHkhh", "hhhkkhhh", "hHhhhhhh", "hhhhHhhh"],
        "down": ["SSSSSSSS"] * 8,
    },
    "hat": {
        # Goggles on the forehead, and hair that goes wherever it likes
        "front": ["h.Hh..hh", "bttbbttb", "tLlttLlt", ".tt..tt.", "h......h", "h.......", "k......h", "........"],
        "side": ["hH.hh.hh", "bbbbbbbb", "hh.h..ht", "hhHhh...", ".hhh.h..", "khh.h...", "h.hh....", ".h..h..."],
        "back": ["h.hH.hhh", "bbbbbbbb", "hh.hHh.h", "hhHhh.hh", "h.hhhHh.", "khh.hhhk", "h.hk.h.h", ".h..h..k"],
        "up": ["h..hh.h.", ".hkkkkh.", "hkHhhHkh", ".khHHhkh", "hkhHHhk.", ".kHhhHkh", "h.kkkk.h", ".h.h..h."],
    },
    "body": {
        "front": rows("wjwSSwjw", "wjwwwwjw", "wnjjjjnw", "wjjJJjjw", "wjqqqqjw", "gjqJJqjg", "jjqJJqjj", "jjqqqqjj",
                      "jjjjjjjj", "bbbnnbbb", "jjjqqjjj", "jjjqqjjj"),
        "side": rows(("wwww", 4), "wwwj", "gwjj", ("jjjj", 2), "jqjj", "bbbb", ("jjqj", 2)),
        "back": rows("wjwwwwjw", "wjjwwjjw", "wwjjjjww", "wwwjjwww", "wwjjjjww", "gjjjjjjg", ("jjjjjjjj", 2),
                     "jJjjjjJj", "bbbbbbbb", ("jqqjjqqj", 2)),
        "up": ["wjwwwwjw"] * 4,
        "down": ["qqqqqqqq"] * 4,
    },
    "jacket": {
        "front": ["........", "........", "......o.", ".y...oo.", ".yy.....", "...G....", "......P.", "..o.....",
                  "....y...", "bBbnnbBb", "TbbG.bxb", "T.d..dxd"],
        "side": ["....", "....", ".P..", "....", "....", "..o.", "....", ".y..", "....", "bBbb", "bbxb", "ddxd"],
        "back": ["........", "...P....", "........", "........", "..oo....", "...o..y.", "........", ".....G..",
                 "........", "bBbbbbBb", "tbbxxbbo", "tdd..ddo"],
    },
    "arm": {
        "front": rows(("wwww", 3), "gwwg", ("ssss", 5), "bbbb", "BbbB", "bbbb"),
        "outer": rows(("wwww", 3), "gwwg", ("ssss", 5), "bbbb", "bBBb", "bbbb"),
        "up": ["wwww"] * 4,
        "down": ["dddd"] * 4,
    },
    "sleeve": {
        # Sleeves rolled up, paint everywhere, and gloves for the work
        "front": rows("....", "o...", "....", "wwww", "....", "..G.", ("....", 2), "bBBb", ("....", 2), "..P."),
        "outer": rows("....", "..y.", ".yy.", "wwww", "....", "P...", ".PP.", "....", "bBBb", "....", ".o..", "...."),
        "inner": rows(("....", 3), "wwww", ("....", 4), "bBBb", ("....", 3)),
        "back": rows("....", "..P.", "....", "wwww", ("....", 2), "..o.", "....", "bBBb", ("....", 3)),
    },
    "leg": {
        "front": rows("jJjj", ("jjJj", 2), "qjjq", "JqqJ", "JqqJ", "qjjq", "jjjj", "QQQQ", "bBbb", "bbbb", "dddd"),
        "outer": rows(("jqJj", 7), "jjjj", "QQQQ", "bbBb", "bbbb", "dddd"),
        "back": rows(("jjjj", 2), "jJjj", ("jjjj", 2), "qjjj", ("jjjj", 2), "QQQQ", ("bbbb", 2), "dddd"),
        "up": ["jjjj"] * 4,
        "down": ["dddd"] * 4,
    },
    "trousers": {
        "front": rows("....", ".o..", "....", "....", "....", "....", "..y.", "JJJJ", ("....", 2), ".t..", "dddd"),
        "outer": rows("bbbb", "bttb", "btTb", "bttb", "....", "P...", "....", "JJJJ", "....", "..G.", "....", "dddd"),
        "inner": rows(("....", 7), "JJJJ", ("....", 3), "dddd"),
        "back": rows(("....", 7), "JJJJ", ("....", 3), "dddd"),
    },
}

TURBO = {
    "colors": {
        "s": 0xD9A272, "S": 0xB87F54, "f": 0xCF8A66, "m": 0x8E4B3A, "W": 0xFFFFFF, "i": 0x4A2E1A, "e": 0x1E1713,
        "h": 0x2A201B, "H": 0x43342B, "k": 0x17110E,
        "r": 0xC8302B, "R": 0xE4534A, "q": 0x96211F, "Q": 0x6E1617,
        "w": 0xF5F5F2, "g": 0xCFD1D1, "d": 0x1F2126, "D": 0x383B43,
        "n": 0xF2C230, "b": 0x2B6CC4, "l": 0x35404E, "L": 0x8FB6D8,
    },
    "head": {
        "front": ["hhhhhhhh", "hhHhhhHh", "hhssssSh", "heesseeh", "sWissiWs", "ssfSSfss", "shhhhhhs", "SssmmssS"],
        "side": ["hhhhhhhh", "hhhhHhhh", "hhhhhhhh", "khhhhhss", "khhhSsss", "kkhhSsss", "kkkhssss", "SkkSSSss"],
        "back": ["hhhhhhhh", "hhhHhhhh", "hhhhhhhh", "hhhhhHhh", "khhhhhhk", "kkhhhhkk", "SkkkkkkS", "SSSSSSSS"],
        "up": ["hhhhhhhh"] * 8,
        "down": ["SSSSSSSS"] * 8,
    },
    "hat": {
        # A cap with its peak in the back, sunglasses on it
        "front": ["rrrwwrrr", "dddddddd", "lLlddlLl", "........", "........", "........", "........", "........"],
        "side": ["rRrrrrrr", "rrrrrddd", "qqqqqqqq", "h.h.....", "........", "........", "........", "........"],
        "back": ["rrrwwrrr", "rrwwwwrr", "QQQQQQQQ", "RRRRRRRR", "........", "........", "........", "........"],
        "up": ["rrrwwrrr", "rRrwwrRr", "rRrwwrRr", "rrrnnrrr", "rrrnnrrr", "rRrwwrRr", "rRrwwrRr", "rrrwwrrr"],
    },
    "body": {
        "front": rows("rrddddrr", "rrrggrrr", "rrrgdrrr", "rrrgdrrr", "wdwdwdwd", "dwdwdwdw", "rrrgdrrr", "rrrgdrrr",
                      "qrrgdrrq", "dddnnddd", "rrrgdrrr", "rrrggrrr"),
        "side": rows(("rwwr", 4), "wdwd", "dwdw", ("rwwr", 3), "dddd", ("rwwr", 2)),
        "back": rows("rrrddrrr", ("rrrrrrrr", 7), "qrrrrrrq", "dddddddd",
                     ("rrrrrrrr", 2)),
        "up": ["rrddddrr"] * 4,
        "down": ["qqqqqqqq"] * 4,
    },
    "jacket": {
        "front": ["ww....ww", "ww....ww", ".......n", ".bb...nn", "........", "........", "........", "........",
                  "........", "DDD..DDD", "........", "........"],
        "side": rows("wwww", ("....", 8), "DDDD", ("....", 2)),
        # A large seven
        "back": ["ww....ww", "........", ".wwwwww.", ".wwwwww.", ".....ww.", "....ww..", "...ww...", "..ww....",
                 "..ww....", "DDDDDDDD", "........", "........"],
    },
    "arm": {
        "front": rows(("rrrr", 4), "wdwd", "dwdw", ("rrrr", 2), "qrrq", ("dDDd", 2), "dddd"),
        "outer": rows(("rwwr", 4), "wdwd", "dwdw", ("rwwr", 3), ("dDDd", 2), "dddd"),
        "inner": rows(("rrrr", 4), "wdwd", "dwdw", ("rrrr", 2), "qrrq", ("dddd", 3)),
        "up": ["rwwr"] * 4,
        "down": ["dddd"] * 4,
    },
    "sleeve": {
        "front": rows("wwww", ("....", 7), "DDDD", ("....", 3)),
        "outer": rows("wwww", "....", ".nn.", ".nn.", ("....", 4), "DDDD", "....", "rrrr", "...."),
        "inner": rows(("....", 8), "DDDD", ("....", 3)),
        "back": rows("wwww", ("....", 7), "DDDD", ("....", 3)),
    },
    "leg": {
        "front": rows(("rRrr", 4), "rqqr", "qRRq", "rqqr", ("rrrr", 2), "dDDd", "dddd", "wwww"),
        "outer": rows(("rwwr", 9), "dDDd", "dddd", "wwww"),
        "inner": rows(("rrrr", 9), ("dddd", 2), "wwww"),
        "back": rows(("rrrr", 9), "dDDd", "dddd", "wwww"),
        "up": ["rrrr"] * 4,
        "down": ["gggg"] * 4,
    },
    "trousers": {
        "front": rows(("....", 8), "DDDD", "....", "rrrr", "...."),
        "outer": rows(("....", 8), "DDDD", "....", "rrrr", "...."),
        "inner": rows(("....", 8), "DDDD", ("....", 3)),
        "back": rows(("....", 8), "DDDD", "....", "rrrr", "...."),
    },
}

PRISONER = {
    "colors": {
        "s": 0xE9C7AE, "S": 0xC79C83, "z": 0xB08A7C, "m": 0x9C6157, "W": 0xF1EFEA, "i": 0x5B6B4A, "e": 0x4A3527,
        "j": 0xC3A590,
        "h": 0x5B4130, "H": 0x775740, "k": 0x3F2C20,
        "o": 0xEB7B1B, "O": 0xFF9A3C, "q": 0xB95A10, "Q": 0x8A420C, "b": 0x7B4A25,
        "w": 0xEDE6D6, "t": 0x2B2622, "g": 0x9AA1AB, "G": 0x5E656F, "u": 0xC6CCD4,
    },
    "head": {
        "front": ["hhhhHhhh", "hHhhhhkh", "hshssSsh", "seessees", "sWissiWs", "zzsSSszz", "jjjmmjjj", "SjjjjjjS"],
        "side": ["hhHhhhhh", "hhhhhHhh", "khhhhhsh", "khhhhsss", "khhSssss", "kkhSssss", "kkhhjjjj", "SSSSSjjj"],
        "back": ["hhHhhhhh", "hhhhhHhh", "hHhhhhhh", "khhhhHhk", "khhhhhhk", "kkhkhhkk", "SkhkkhkS", "SSkSSkSS"],
        "up": ["hhhHhhhh", "hHhhhhhh", "hhhhkhHh", "hhkhhhhh", "hHhhhhkh", "hhhhHhhh", "hkhhhhhh", "hhhhHhhh"],
        "down": ["SSSSSSSS"] * 8,
    },
    "hat": {
        "front": ["h.hHh.hh", "h.h..h.k", "h......h", "........", "........", "........", "........", "........"],
        "side": ["hh.hHh.h", "h.hh.h.h", "hhh.h...", "k.h.....", "kh......", "k.......", ".k......", "........"],
        "back": ["h.hhH.hh", "hhh.hhHh", "h.hhhh.h", "khh.hhhk", "k.hh.h.k", "k.k.h..k", ".k...k..", "........"],
        "up": ["h.hh.hh.", ".hHh.h.h", "hh..hhh.", ".hh.hHh.", "hh.hh..h", ".h.hhhh.", "hHh.h.hh", "h.hHh.hh"],
    },
    "body": {
        "front": rows("ooSssSoo", "oOoSSooo", "oOoooooo", "owwwwwoo", "owtwttoo", "owwwwwoq", "oooooooq", "qooobooo",
                      "ooobbooQ", "tttttttt", "oooooqoo", "qoooooqo"),
        "side": rows("oooo", "oOoo", "oOoo", "oooo", "qoso", "qsSo", "oooq", ("ooob", 2), "tttt", ("qooo", 2)),
        "back": rows("oooooooo", "ooOOOOoo", "owwwwwwo", "owttwtwo", "owtwttwo", "owwwwwwo", "oooooooo", "oqssoooo",
                     "ooqSooqo", "tttttttt", "ooqooooo", "oooooqoo"),
        "up": ["oooooooo"] * 4,
        "down": ["qqqqqqqq"] * 4,
    },
    "jacket": {
        "front": ["OO....OO", "OO....OO", "........", "........", "........", "........", "........", "....q...",
                  "oo.qq.oo", "tttuuttt", "oo.oo.oo", ".o..o.o."],
        "side": rows("OOOO", ("....", 7), "o.oo", "tttt", "oo.o", ".o.."),
        "back": rows("OOOOOOOO", ("........", 7), "ooo..ooo", "tttttttt", "o.ooo.oo", "..o.o..o"),
    },
    "arm": {
        "front": rows("oOoo", "oOoo", "oooo", "oqoq", "qSoS", ("ssss", 3), "ssSs", "sSss", "ssss", "SssS"),
        "outer": rows("ooOo", "ooOo", "oooo", "ooqo", "SqSq", ("ssss", 2), "szss", ("ssss", 2), "ssss", "SSSS"),
        "up": ["oooo"] * 4,
        "down": ["SSSS"] * 4,
    },
    "sleeve": {
        "front": rows("OOOO", ("....", 2), "oo.o", "o..o", ("....", 3), "uggu", "gGGg", ("....", 2)),
        "outer": rows("OOOO", ("....", 2), "o.oo", "..o.", ("....", 3), "ugug", "gGgG", "..G.", "..g."),
        "inner": rows("OOOO", ("....", 2), "oooo", ".o..", ("....", 3), "uggu", "gGGg", ("....", 2)),
        "back": rows("OOOO", ("....", 2), "o.oo", "o...", ("....", 3), "uggu", "gGGg", ("....", 2)),
    },
    "leg": {
        "front": rows("oOoo", "oOoo", "ooqo", "oqqo", "qSSq", "qssS", "oqSq", "oooo", "qoqo", "SqSS", "ssss", "Ssss"),
        "outer": rows(("ooOo", 3), "oooo", "ooqo", "obbo", "obbo", "ooqo", "oqoo", "qSSq", "ssss", "SSss"),
        "back": rows(("oooo", 4), "oqoo", "oooo", "obbo", "ooqo", "qooo", "SqqS", "ssss", "SssS"),
        "up": ["oooo"] * 4,
        "down": ["zzzz"] * 4,
    },
    "trousers": {
        "front": rows(("....", 7), "o.oo", "o..o", "....", ("....", 2)),
        "outer": rows(("....", 7), "oo.o", ".o..", ("....", 3)),
        "back": rows(("....", 7), "oo.o", "..o.", ("....", 3)),
    },
}

NPCS = {
    "luna": LUNA,
    "ares": ARES,
    "gaia": GAIA,
    "silva": SILVA,
    "orion": ORION,
    "nova": NOVA,
    "vega": VEGA,
    "iris": IRIS,
    "felix": FELIX,
    "tilda": TILDA,
    "turbo": TURBO,
    "prisoner": PRISONER,
}

# What a character calls a part, for both layers
NAMES = {
    "head": ("head", "hat"),
    "body": ("body", "jacket"),
    "right_arm": ("arm", "sleeve"),
    "left_arm": ("arm", "sleeve"),
    "right_leg": ("leg", "trousers"),
    "left_leg": ("leg", "trousers"),
}

# ---------------------------------------------------------------- Drawing


def noise(x: int, y: int) -> float:
    """Fixed pseudo random number in 0..1, so every run writes the same texture."""
    return ((x * 73 + y * 151 + 11) * 2654435761 % 2**32) / 2**32


def faces_of(part: str, drawn: dict) -> dict:
    """The six faces as somebody sees them who stands in front of each, missing ones left out."""
    mirrored = {name: [row[::-1] for row in picture] for name, picture in drawn.items()}
    if part in ("head", "body"):
        faces = drawn | {"right": drawn.get("side"), "left": mirrored.get("side")}
    else:
        full = drawn | {"back": drawn.get("back", drawn["front"])}
        # An inner side without a picture of its own looks like the outer one
        inner = drawn.get("inner", mirrored["outer"])
        if part.startswith("right"):
            faces = full | {"right": drawn["outer"], "left": inner}
        else:
            faces = {name: [row[::-1] for row in picture] for name, picture in full.items()}
            faces |= {"right": [row[::-1] for row in inner], "left": mirrored["outer"]}
    return {name: faces.get(name) for name in LIGHT if faces.get(name)}


def corners(part_size: tuple, corner: tuple) -> dict:
    """Where the faces of a box lie in a skin: corner, width and height."""
    width, height, depth = part_size
    u, v = corner
    return {
        "up": (u + depth, v, width, depth),
        "down": (u + depth + width, v, width, depth),
        "right": (u, v + depth, depth, height),
        "front": (u + depth, v + depth, width, height),
        "left": (u + depth + width, v + depth, depth, height),
        "back": (u + 2 * depth + width, v + depth, width, height),
    }


def shade(value: int, light: float) -> tuple:
    """Shadows turn a little blue, lights a little yellow."""
    red, green, blue = value >> 16, value >> 8 & 255, value & 255
    warmth = (light - 1) * 0.25
    return tuple(
        max(0, min(255, round(channel * factor)))
        for channel, factor in ((red, light + warmth), (green, light), (blue, light - warmth))
    ) + (255,)


# Eyes, lights and stars keep their color
GLOWING = set("Wi*+cayYaA")


def paint(image: list, face: str, picture: list, place: tuple, colors: dict, outer: bool) -> None:
    u, v, width, height = place
    if len(picture) != height or any(len(row) != width for row in picture):
        raise ValueError(f"{face} needs {width}x{height}: {picture}")
    for y, row in enumerate(picture):
        for x, letter in enumerate(row):
            if letter == ".":
                if not outer:
                    raise ValueError(f"A hole in the inner layer: {picture}")
                continue
            light = LIGHT[face]
            if letter not in GLOWING:
                light *= 0.965 + 0.07 * noise(u + x, v + y)
                if face not in ("up", "down"):
                    # Round: darker at the edges and towards the bottom
                    light *= 1.03 - 0.1 * y / height
                    if x in (0, width - 1):
                        light *= 0.95
            if outer:
                light *= 1.03
            image[v + y][u + x] = shade(colors[letter], light)


def skin(character: dict) -> list:
    image = [[CLEAR] * SIZE for _ in range(SIZE)]
    for part, (size, *layers) in PARTS.items():
        for outer, (name, corner) in enumerate(zip(NAMES[part], layers)):
            places = corners(size, corner)
            for face, picture in faces_of(part, character[name]).items():
                paint(image, face, picture, places[face], character["colors"], bool(outer))
    return image


def write_png(path: Path, pixels: list) -> None:
    """pixels: list of rows, each a list of (r, g, b, a)."""
    raw = b"".join(b"\x00" + bytes(c for px in row for c in px) for row in pixels)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", len(pixels[0]), len(pixels), 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


# ---------------------------------------------------------------- Preview

BACKGROUND = (0x4A, 0x55, 0x66, 255)

# Part: its corner in the figure, seen from the front: x to the right of the viewer, y up, z towards the viewer
FIGURE = {
    "head": (-4, 24, -4),
    "body": (-4, 12, -2),
    "right_arm": (-8, 12, -2),
    "left_arm": (4, 12, -2),
    "right_leg": (-4, 0, -2),
    "left_leg": (0, 0, -2),
}


def face_axes(face: str, low: tuple, high: tuple) -> tuple:
    """Corner at the start of the texture, then the ways along its rows and down its columns."""
    (x0, y0, z0), (x1, y1, z1) = low, high
    width, height, depth = x1 - x0, y1 - y0, z1 - z0
    return {
        "front": ((x0, y1, z1), (width, 0, 0), (0, -height, 0)),
        "back": ((x1, y1, z0), (-width, 0, 0), (0, -height, 0)),
        "right": ((x0, y1, z0), (0, 0, depth), (0, -height, 0)),
        "left": ((x1, y1, z1), (0, 0, -depth), (0, -height, 0)),
        "up": ((x0, y1, z0), (width, 0, 0), (0, 0, depth)),
        "down": ((x0, y0, z0), (width, 0, 0), (0, 0, depth)),
    }[face]


def render(image: list, canvas: list, middle: tuple, scale: float, yaw: float, pitch: float) -> None:
    """Draws a figure like the inventory of the game does; ``yaw`` 180 shows its back."""
    cos_yaw, sin_yaw = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cos_pitch, sin_pitch = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    depths = {}

    def turn(point: tuple) -> tuple:
        x, y, z = point
        x, z = x * cos_yaw + z * sin_yaw, z * cos_yaw - x * sin_yaw
        y, z = y * cos_pitch - z * sin_pitch, z * cos_pitch + y * sin_pitch
        return x * scale, -y * scale, z

    for part, (size, *layers) in PARTS.items():
        for outer, corner in enumerate(layers):
            grow = (0.5 if part == "head" else 0.25) * outer
            low = tuple(c - grow for c in FIGURE[part])
            high = tuple(c + s + grow for c, s in zip(FIGURE[part], size))
            for face, (u, v, width, height) in corners(size, corner).items():
                start, along, down = (turn(vector) for vector in face_axes(face, low, high))
                area = along[0] * down[1] - along[1] * down[0]
                # The back of the inner layer is never seen, that of the outer one through its holes
                if abs(area) < 1e-6 or (area < 0 and not outer):
                    continue
                ends = [(start[0] + a * along[0] + b * down[0], start[1] + a * along[1] + b * down[1])
                        for a in (0, 1) for b in (0, 1)]
                for py in range(math.floor(min(y for _, y in ends)), math.ceil(max(y for _, y in ends)) + 1):
                    for px in range(math.floor(min(x for x, _ in ends)), math.ceil(max(x for x, _ in ends)) + 1):
                        dx, dy = px + 0.5 - start[0], py + 0.5 - start[1]
                        a = (dx * down[1] - dy * down[0]) / area
                        b = (along[0] * dy - along[1] * dx) / area
                        if not (0 <= a < 1 and 0 <= b < 1):
                            continue
                        color = image[v + int(b * height)][u + int(a * width)]
                        place = (middle[0] + px, middle[1] + py)
                        depth = start[2] + a * along[2] + b * down[2]
                        if color[3] and depth > depths.get(place, -1e9):
                            depths[place] = depth
                            canvas[place[1]][place[0]] = color


def preview(path: Path) -> None:
    """All characters from the front, below from the back."""
    column, row, scale = 190, 330, 9
    canvas = [[BACKGROUND] * (column * len(NPCS)) for _ in range(2 * row)]
    for index, character in enumerate(NPCS.values()):
        image = skin(character)
        for line, yaw in enumerate((-28, 152)):
            render(image, canvas, (column * index + column // 2, row * line + row - 22), scale, yaw, 8)
    write_png(path, canvas)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--preview"]:
        preview(Path(sys.argv[2]))
    else:
        for npc_id, npc in NPCS.items():
            write_png(FOLDER / f"{npc_id}.png", skin(npc))
        print("NPC skins generated.")
