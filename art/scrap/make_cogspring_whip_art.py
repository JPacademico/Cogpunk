"""Draw the Cogspring Whip's steel coil, brass spring fittings and cog tip at 1x."""

import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_cogwhip_art import OUT, canvas, export, segment, stamp, tube  # noqa: E402


GRIP = (
    "..bggd..",
    ".bhssbd.",
    ".mhgmbd.",
    "..lcld..",
    "..msbd..",
    "..lcld..",
    "..msbd..",
    "..lcld..",
    ".bhgmbd.",
    "..mmbd..",
)
SPRING = (
    "........",
    "...gd...",
    "..hgbd..",
    "..lcld..",
    "..hgbd..",
    "..lcld..",
    "..hgbd..",
    "...bd...",
    "........",
    "........",
)
COG = (
    "..hg.hg.",
    "..hgmgd.",
    ".hgssmbd",
    "hgscigbd",
    ".gscimbd",
    ".gmcilbd",
    "hgmlmbdd",
    ".bgmbdd.",
    "..mb.dd.",
    "........",
)


def icon():
    image = canvas(24, 21)
    steel = ("Iron 0", "Iron 1", "Iron 2", "Iron 3")
    brass = ("Brass 0", "Brass 2", "Brass 3", "Brass 5")
    coil = [(12.0 + math.cos(math.radians(deg)) * (8.9 - index * 0.045),
             11.9 + math.sin(math.radians(deg)) * (5.9 - index * 0.025))
            for index, deg in enumerate(range(124, 726, 6))]
    tube(image, coil, 1.25, steel)
    tube(image, segment(coil[-1], (19.5, 5.0)), 1.25, steel)
    tube(image, segment((3.0, 18.0), coil[0]), 1.45, steel)
    tube(image, segment((2.5, 19.0), (6.0, 15.1)), 2.15, brass)
    for index in (8, 29, 47, 67, 85):
        x, y = map(int, coil[index])
        stamp(image, ("hg", "md"), x, y)
    stamp(image, ("sg", "gd"), 2, 17)
    stamp(image, COG, 16, 0)
    return image


def main():
    sheet = canvas(8, 30)
    for index, part in enumerate((GRIP, SPRING, COG)):
        stamp(sheet, part, 0, index * 10)
    export(OUT / "CogspringWhip.png", icon())
    # CogspringWhipProjectile.png: since 0.97.0 art/whips/make_lashes_art.py's; what this drew is kept in art/whips/previous, where its grip and tip come from


if __name__ == "__main__":
    main()
