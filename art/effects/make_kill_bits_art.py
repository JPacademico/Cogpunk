"""The bits a slow-motion kill throws (0.7.0, Core/Combat/KillSplatter): small generic gore pieces, drawn by hand at 1x
and exported 2x nearest-neighbour into Assets/Gores/ (tModLoader autoloads any Gores folder; the game finds them by name).

    python -P art/effects/make_kill_bits_art.py [--preview FILE]

Flesh and bone for living enemies, metal for machines (they never bleed): a nut, a bent plate with a rivet, a coil spring.
Lit from the top left, each in its own ramp with a ramp-dark outline (never black), a small highlight at the light.
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from pixkit import export  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Assets/Gores/"
FX_OUT = "Assets/Effects/"
CR, IV, ST, BR = RAMP["crimson"], RAMP["ivory"], RAMP["steel"], RAMP["brass"]

# 4x4 grid of 8x8 art-px (16x16 game-px) blood splatter decals in Cogpunk's CRIMSON ramp:
#   Row 0 (0..3): Floor-top splatters (thick crust at y=0..1 with organic drips hanging down into the block)
#   Row 1 (4..7): [4,5] Ceiling-bottom splatters (pooled at y=6..7), [6] Left-wall edge, [7] Right-wall edge
#   Row 2..3 (8..15): Background-wall radial bursts, diagonal arterial slashes, and splatter clusters
SPLATTERS = [
    # 0: Floor top - heavy center drip
    (
        "24433431",
        "13322320",
        ".122110.",
        "..121...",
        "..010...",
        "...0....",
        "........",
        "........",
    ),
    # 1: Floor top - twin drips left & right
    (
        "13443342",
        "02321231",
        ".120..12",
        ".01....1",
        "..0....0",
        "........",
        "........",
        "........",
    ),
    # 2: Floor top - wide pooled smear
    (
        "34434432",
        "23323321",
        "01211210",
        "...10...",
        "........",
        "........",
        "........",
        "........",
    ),
    # 3: Floor top - long arterial trickle
    (
        "13432341",
        ".1321220",
        "..21..0.",
        "..11....",
        "..10....",
        "..0.....",
        "........",
        "........",
    ),
    # 4: Ceiling bottom - stalactite bead
    (
        "........",
        "........",
        "........",
        "...1....",
        "..120...",
        ".12310..",
        "13332210",
        "24323321",
    ),
    # 5: Ceiling bottom - twin beads
    (
        "........",
        "........",
        "........",
        "........",
        ".1....1.",
        "120..120",
        "23211231",
        "34322342",
    ),
    # 6: Left wall face (hit from air on left -> x=0..3)
    (
        "21......",
        "431.....",
        "4320....",
        "321.....",
        "320.....",
        "21......",
        "10......",
        "0.......",
    ),
    # 7: Right wall face (hit from air on right -> x=4..7)
    (
        "......12",
        ".....133",
        "....0234",
        ".....123",
        ".....023",
        "......12",
        "......01",
        ".......0",
    ),
    # 8: Wall splash - central star burst
    (
        "..1..0..",
        ".132120.",
        ".244321.",
        "03433210",
        ".133220.",
        "..1221..",
        "..01.0..",
        "...0....",
    ),
    # 9: Wall splash - diagonal slash up-right
    (
        ".....132",
        "....1342",
        "...13420",
        "..13320.",
        ".13210..",
        "1220....",
        "10.0....",
        "0.......",
    ),
    # 10: Wall splash - diagonal slash down-right
    (
        "231.....",
        "2431....",
        "02431...",
        ".02331..",
        "..01231.",
        "....0221",
        "....0.01",
        ".......0",
    ),
    # 11: Wall splash - scattered droplet spray
    (
        ".230....",
        ".341..12",
        "..10..23",
        "......01",
        ".120....",
        "1331..1.",
        ".120..0.",
        "..0.....",
    ),
    # 12: Wall splash - heavy clot with long drip
    (
        "..1331..",
        ".134431.",
        ".233321.",
        "..12210.",
        "...120..",
        "...11...",
        "...01...",
        "....0...",
    ),
    # 13: Wall splash - double splatter
    (
        ".132....",
        "13430...",
        ".121..12",
        ".....134",
        ".....023",
        "..10..01",
        "..0.....",
        "........",
    ),
    # 14: Wall splash - mist & fine droplets
    (
        ".10...21",
        ".21..132",
        ".....01.",
        "..230...",
        "..341...",
        "..01..10",
        "......0.",
        ".0......",
    ),
    # 15: Wall splash - wide horizontal arterial streak
    (
        "........",
        ".12..10.",
        "13432321",
        "24433320",
        "0231120.",
        "..10.1..",
        "..0.....",
        "........",
    ),
]

# one character a pixel: "." empty; digits index the part's ramp
BITS = {
    # a torn chunk of flesh: dark core, wet highlight up-left, a pale fat edge
    "KillBitFlesh0": (CR, (
        ".1111.",
        "145531",
        "1543321",
        "1332221",
        ".12221.",
        "..111..",
    )),
    "KillBitFlesh1": (CR, (
        ".111.",
        "15431",
        "13321",
        ".1221",
        "..11.",
    )),
    # a splinter of bone: a long ivory shard with a knuckle at one end
    "KillBitBone": (IV, (
        ".22......",
        "2552222..",
        "254444322",
        ".2333332.",
        "..222.22.",
    )),
    # a hex nut with its hole
    "KillBitNut": (ST, (
        "..222..",
        ".27762.",
        "2761542",
        "2610143",
        "2552432",
        ".23332.",
        "..222..",
    )),
    # a bent scrap of plate with a rivet
    "KillBitPlate": (ST, (
        "22222....",
        "2766542..",
        "2687654222",
        ".2554443432",
        "..233332222",
        "...2222....",
    )),
    # a little coil spring
    "KillBitSpring": (BR, (
        ".1.1.1.",
        "1415141",
        "1324231",
        "1415141",
        ".1.1.1.",
    )),
}


def bit(name):
    ramp, rows = BITS[name]
    w = max(len(r) for r in rows)
    w += w % 2 == 1 and 0 or 0
    img = Image.new("RGBA", (w, len(rows)), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c != ".":
                k = min(int(c), len(ramp) - 1)
                img.putpixel((x, y), ramp[k] + (255,))
    return img


def build_splatter_sheet():
    # 4 columns x 4 rows of 8x8 art-px cells -> 32x32 art px -> 64x64 2x PNG
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    for idx, rows in enumerate(SPLATTERS):
        ox = (idx % 4) * 8
        oy = (idx // 4) * 8
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                if c != ".":
                    img.putpixel((ox + x, oy + y), CR[int(c)] + (255,))
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    bits = {name: bit(name) for name in BITS}
    for name, img in bits.items():
        export(img, OUT + name + ".png")
    export(build_splatter_sheet(), FX_OUT + "BloodSplatters.png")
    if a.preview:
        cell = 14
        sheet = Image.new("RGBA", (cell * len(bits), cell * 2), (0, 0, 0, 255))
        for i, img in enumerate(bits.values()):
            for row, bg in enumerate(((24, 30, 46, 255), (150, 180, 210, 255))):
                tile = Image.new("RGBA", (cell, cell), bg)
                tile.alpha_composite(img, ((cell - img.width) // 2, (cell - img.height) // 2))
                sheet.alpha_composite(tile, (i * cell, row * cell))
        sheet.resize((sheet.width * 8, sheet.height * 8), Image.NEAREST).save(a.preview)
        print("preview", a.preview)


if __name__ == "__main__":
    main()
