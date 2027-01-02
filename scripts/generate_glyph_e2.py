#!/usr/bin/env python3
"""
Generate bedrock/font/glyph_E2.png from the Java font definitions in
java/assets/minecraft/font/default.json.

The Bedrock glyph page is a 2560x2560 RGBA atlas divided into a 16x16 grid.
Each 160x160 cell corresponds to Unicode character \\uE2XX where
  col = XX & 0x0F  (lower nibble)
  row = XX >> 4    (upper nibble)

A capital letter of Bedrock fills only about 60 % of the height of such a cell. A symbol that is at
most 8x8 pixels in the Java font becomes as high as the letters beside it; anything bigger, such as a
tag, is fitted in and at most doubled.

Only transparent margins are trimmed, so glyphs with an opaque background such as tags keep their
padding. Needs nothing but the standard library.

Run from the repo root: ``pnpm run generate:glyphs`` (check with ``pnpm run test:glyphs``).
"""

import json
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from generate_logo import Pixels, read_png  # noqa: E402

FONT_JSON = ROOT / "java/assets/minecraft/font/default.json"
OUTPUT = ROOT / "bedrock/font/glyph_E2.png"
JAVA_ASSETS = ROOT / "java/assets"

CELL = 160
GRID = 16
SIZE = CELL * GRID
PAGE_START = 0xE200
PAGE_END = 0xE2FF

LINE = 8  # pixels of a line in the Java font
FONT_PIXEL = 14  # one of them in a cell: 7, as high as a capital letter, are 98 of 160
MAX_UPSCALE = 2.0
MIN_SCALABLE_DIMENSION = 2


def texture(file_ref: str) -> Path:
    namespace, path = file_ref.split(":", 1)
    return JAVA_ASSETS / namespace / "textures" / path


def trimmed(pixels: Pixels) -> Pixels:
    rows = [y for y, row in enumerate(pixels) if any(px[3] for px in row)]
    columns = [x for x in range(len(pixels[0])) if any(row[x][3] for row in pixels)]
    if not rows:
        return []
    return [row[columns[0] : columns[-1] + 1] for row in pixels[rows[0] : rows[-1] + 1]]


def glyphs() -> dict[int, tuple[Pixels, float]]:
    """The picture of each character on this page, and how many pixels of the font one of its pixels is."""
    found = {}
    for provider in json.loads(FONT_JSON.read_text(encoding="utf-8"))["providers"]:
        if provider["type"] != "bitmap":
            continue
        pixels = read_png(texture(provider["file"]))
        rows = provider["chars"]
        height, width = len(pixels) // len(rows), len(pixels[0]) // len(rows[0])
        for y, row in enumerate(rows):
            for x, char in enumerate(row):
                if PAGE_START <= ord(char) <= PAGE_END:
                    cell = [line[x * width : (x + 1) * width] for line in pixels[y * height : (y + 1) * height]]
                    found[ord(char) - PAGE_START] = (trimmed(cell), provider.get("height", LINE) / height)
    return found


def target_size(width: int, height: int, font_scale: float) -> tuple[int, int]:
    if max(width, height) * font_scale <= LINE:
        scale = font_scale * FONT_PIXEL
    elif max(width, height) <= MIN_SCALABLE_DIMENSION:
        scale = 1
    else:
        scale = min(CELL / width, CELL / height, MAX_UPSCALE)
    return max(1, round(width * scale)), max(1, round(height * scale))


def draw(page: list[bytearray], index: int, pixels: Pixels, font_scale: float) -> None:
    """Centered in its cell, with hard edges."""
    height, width = len(pixels), len(pixels[0])
    target_width, target_height = target_size(width, height, font_scale)
    left = (index & 0x0F) * CELL + (CELL - target_width) // 2
    top = (index >> 4) * CELL + (CELL - target_height) // 2
    for y in range(target_height):
        row = pixels[int((y + 0.5) * height / target_height)]
        line = b"".join(bytes(row[int((x + 0.5) * width / target_width)]) for x in range(target_width))
        page[top + y][left * 4 : (left + target_width) * 4] = line


def write_page(page: list[bytearray]) -> None:
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 6, 0, 0, 0)
    data = zlib.compress(b"".join(b"\x00" + row for row in page), 9)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", data) + chunk(b"IEND", b""))


def main() -> None:
    page = [bytearray(SIZE * 4) for _ in range(SIZE)]
    for index, (pixels, font_scale) in sorted(glyphs().items()):
        if pixels:
            draw(page, index, pixels, font_scale)
            print(f"\\uE2{index:02X}")
    write_page(page)
    print(OUTPUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
