"""Draw the Cogwhip's coiled inventory icon and its three whip parts at 1x."""

import math
from pathlib import Path
import struct
import zlib


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Content" / "Scrap" / "Weapons"
TRANSPARENT = (0, 0, 0, 0)


def load_palette():
    colors = {}
    for line in (ROOT / "art/palettes/cogpunk.gpl").read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) >= 6 and all(part.isdigit() for part in parts[:3]):
            colors[" ".join(parts[3:-1])] = (*map(int, parts[:3]), 255)
    return colors


PALETTE = load_palette()
PART_COLORS = {
    "d": "Brass 0", "b": "Brass 1", "m": "Brass 2", "g": "Brass 3", "h": "Brass 4", "s": "Brass 5",
    "i": "Iron 1", "c": "Iron 2", "l": "Iron 3",
    "r": "Copper 1", "t": "Copper 2",
}


GRIP = (
    "........",
    "..bggd..",
    ".bhsbgd.",
    "..mlid..",
    "..mbid..",
    "..mhgd..",
    "..mlid..",
    "..mcid..",
    "..mggd..",
    "...db...",
)
COLLAR = (
    "........",
    "........",
    "........",
    "...mb...",
    "..mhgd..",
    "..ggmd..",
    "...bd...",
    "........",
    "........",
    "........",
)
COG = (
    "........",
    "...hg...",
    "..gmgb..",
    ".hhgbmdd",
    ".gsirdbd",
    ".mmirbd.",
    "..gmbdd.",
    "..bbtd..",
    "...dd...",
    "........",
)


def canvas(width, height):
    return [[TRANSPARENT for _ in range(width)] for _ in range(height)]


def stamp(image, part, left, top):
    for y, row in enumerate(part, top):
        for x, shade in enumerate(row, left):
            if shade != ".":
                image[y][x] = PALETTE[PART_COLORS[shade]]


def tube(image, path, radius, ramp):
    """Rasterize a rounded cord with a lit edge and a shade band across its width."""
    for y, row in enumerate(image):
        for x in range(len(row)):
            cx, cy = min(path, key=lambda p: (x + 0.5 - p[0]) ** 2 + (y + 0.5 - p[1]) ** 2)
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            distance = math.hypot(dx, dy)
            if distance > radius:
                continue
            shade = 0
            if distance < radius - 0.65 or dx + dy < -radius * 0.4:
                shade = 2 if dx + dy < 0.25 else 1
                if dx + dy < -radius * 0.48:
                    shade = 3
            row[x] = PALETTE[ramp[shade]]


def segment(a, b):
    return [(a[0] + (b[0] - a[0]) * i / 20, a[1] + (b[1] - a[1]) * i / 20) for i in range(21)]


def icon():
    image = canvas(24, 21)
    rope = ("Hide 2", "Hide 4", "Hide 5", "Hide 6")
    # Two nested coils, with the free end tied to the cog above them.
    coil = [(12.2 + math.cos(math.radians(deg)) * (8.0 - index * 0.034),
             11.1 + math.sin(math.radians(deg)) * (5.5 - index * 0.020))
            for index, deg in enumerate(range(128, 765, 7))]
    tube(image, segment((4.9, 17.1), coil[0]), 1.55, rope)
    tube(image, coil, 1.45, rope)
    tube(image, segment(coil[-1], (19.1, 5.8)), 1.45, rope)
    tube(image, segment((2.5, 18.5), (6.0, 14.4)), 1.9, ("Brass 0", "Iron 1", "Iron 2", "Iron 3"))
    for (x, y), shade in { (2, 19): "g", (3, 18): "g", (5, 15): "h", (6, 15): "b",
                          (5, 14): "g", (9, 5): "m", (17, 13): "m", (13, 16): "g" }.items():
        image[y][x] = PALETTE[PART_COLORS[shade]]
    stamp(image, COG, 15, 0)
    return image


def export(path, image):
    def chunk(name, data):
        return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))

    width, height = len(image[0]), len(image)
    expanded = [b"\0" + bytes(channel for pixel in row for channel in pixel * 2) for row in image]
    scanlines = b"".join(row * 2 for row in expanded)
    header = struct.pack(">2I5B", width * 2, height * 2, 8, 6, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(scanlines, 9)) + chunk(b"IEND", b""))


def main():
    sheet = canvas(8, 30)
    for index, part in enumerate((GRIP, COLLAR, COG)):
        stamp(sheet, part, 0, index * 10)
    export(OUT / "Cogwhip.png", icon())
    # CogwhipProjectile.png: since 0.97.0 art/whips/make_lashes_art.py's; what this drew is kept in art/whips/previous, where its grip and tip come from


if __name__ == "__main__":
    main()
