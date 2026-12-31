"""Source for the vault's door in the Hellish Data Center (D4), 0.102.0, 2026-12-31. Run from the repo root:

    python -P art/helldatacenter/make_vault_door_art.py [--preview FILE]

User, 2026-12-31: "the room with the chest only opens when the player makes so all coils on the facility kill at least one enemy". A blast door between the lift's shaft and the room with the highest locker, two tiles wide and five
high: two jaws of the building's iron, brass where they meet, a lock like an eye with a bolt of lightning in it, and six lamps, one for each of the building's Tesla coils: dark until that one has fed, then green.
Outputs (2x): Content/HellDataCenter/Vault/VaultDoorTile.png (2 x 5 tiles), VaultDoor.png (the same in one piece, for its opening), VaultLamps.png (a lamp dark, a lamp lit, 1 px between them at 1x), CurrentAffairsIcon.png (the quest's)
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from centerkit import Art, tiled, export, NAGA, STEEL, GILT, FELL, EMBER, K, disc, plate  # noqa: E402

W, H, SEAM = 16, 40, 20
LAMPS = ((3, 6), (8, 4), (13, 6), (3, 33), (8, 35), (13, 33))          # the middle of each, in the art's pixels: CoilVault.Lamps has them twice as large
OUT = "Content/HellDataCenter/Vault/"


def door():
    a = Art(W, H)
    for half in (0, 1):
        y0, y1 = (0, SEAM - 1) if half == 0 else (SEAM, H - 1)
        plate(a, 0, y0, W - 1, y1, NAGA, 3)
        for y in range(y0 + 1, y1):                                          # the ribs down its sides
            a.set(1, y, NAGA[5]), a.set(2, y, NAGA[1])
            a.set(W - 2, y, NAGA[1]), a.set(W - 3, y, NAGA[4])
        for y in ((10, 11) if half == 0 else (28, 29)):                      # a band across each jaw
            for x in range(W):
                a.set(x, y, STEEL[5 if y in (10, 28) else 2] if x < 11 else STEEL[3 if y in (10, 28) else 1])
        for x, y in ((3, y0 + 2), (W - 4, y0 + 2), (3, y1 - 2), (W - 4, y1 - 2)):
            if abs(y - SEAM) > 4:
                a.set(x, y, GILT[8]), a.set(x, y + 1, GILT[2])
    for x in range(W):                                                       # the teeth where the jaws meet, brass on both
        tooth = (x // 2) % 2 == 0
        edge = SEAM - (2 if tooth else 0)
        for y in range(SEAM - 4, SEAM + 4):
            up = y < edge
            near = abs(y - edge + (0.5 if up else -0.5))
            if near < 1:
                a.set(x, y, K if not up else GILT[3])
            elif near < 2.6:
                a.set(x, y, GILT[(7 if x < 10 else 5) if up else (5 if x < 10 else 3)])
    disc(a, 8.0, 19.5, 4.6, GILT, 2, 8)                                      # the lock
    disc(a, 8.0, 19.5, 3.2, STEEL, 0, 2)
    for x, y, i in ((9, 17, 8), (8, 18, 9), (7, 19, 9), (8, 19, 9), (9, 19, 8), (8, 20, 8), (7, 21, 7), (7, 18, 6), (9, 20, 6)):
        a.set(x, y, GILT[i])
    for x, y in LAMPS:                                                       # their beds
        disc(a, x + 0.0, y + 0.5, 2.6, GILT, 1, 6)
        disc(a, x + 0.0, y + 0.5, 1.6, STEEL, 0, 1)
    for x in range(W):                                                       # shadow under the head, light on the sill
        a.set(x, 0, K), a.set(x, H - 1, K)
    for y in range(H):
        a.set(0, y, K), a.set(W - 1, y, K)
    return a


def lamps():
    out = Image.new("RGBA", (9, 4), (0, 0, 0, 0))
    dark = ("1221", "2331", "2321", "1111")
    lit = ("4664", "6775", "6764", "4544")
    for k, rows in enumerate((dark, lit)):
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                c = STEEL[int(ch)] if k == 0 else FELL[int(ch)]
                if (x, y) not in ((0, 0), (3, 0), (0, 3), (3, 3)):
                    out.putpixel((k * 5 + x, y), tuple(c[:3]) + (255,))
    return out


def icon():
    """The quest's: a bolt of lightning in a ring with six lamps, half of them green."""
    a = Art(16, 16)
    for y in range(16):
        for x in range(16):
            d = math.hypot(x - 7.5, y - 7.5)
            if d <= 7.4:
                a.set(x, y, GILT[max(1, min(8, round(4.6 - (x + y - 15) * 0.26)))] if d > 5.0 else STEEL[0 if (x + y) % 5 else 1])
            if 7.0 < d <= 7.9:
                a.set(x, y, K)
    bolt = ((9, 3), (8, 4), (9, 4), (7, 5), (8, 5), (6, 6), (7, 6), (6, 7), (7, 7), (8, 7), (9, 7), (8, 8), (9, 8), (7, 9), (8, 9), (7, 10), (6, 11), (7, 11), (6, 12))
    for n, (x, y) in enumerate(bolt):
        a.set(x, y, (156, 230, 232) if n < 8 else (67, 221, 248) if n < 14 else (74, 136, 244))
    for k in range(6):
        t = math.radians(-90 + 60 * k)
        x, y = round(7.5 + 6.2 * math.cos(t) - 0.5), round(7.5 + 6.2 * math.sin(t) - 0.5)
        for i, j in ((0, 0), (1, 0), (0, 1), (1, 1)):
            a.set(x + i, y + j, FELL[(7, 6, 5, 4)[i + 2 * j]] if k < 3 else (STEEL[3] if i + j == 0 else STEEL[1]))
    return a


def preview(path):
    base, bulbs = door().image(), lamps()
    page = Image.new("RGB", (460, 420), (52, 26, 30))
    for n, lit in enumerate((0, 3, 6)):
        im = base.copy()
        for k, (x, y) in enumerate(LAMPS):
            im.alpha_composite(bulbs.crop((5 if k < lit else 0, 0, 9 if k < lit else 4, 4)), (x - 2, y - 2))
        big = im.resize((W * 8, H * 8), Image.NEAREST)
        page.paste(big, (20 + n * 145, 20), big)
    page.save(path)
    print("preview", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    q = ap.parse_args()
    if q.preview:
        preview(q.preview)
        sys.exit()
    export(tiled([[door()]], 2, 5), OUT + "VaultDoorTile.png")
    export(door().image(), OUT + "VaultDoor.png")
    export(lamps(), OUT + "VaultLamps.png")
    export(icon().image(), OUT + "CurrentAffairsIcon.png")
