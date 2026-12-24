"""Does an armor's walk hold together the way Terraria's does? (0.71.0, user: "update our mod armors walking animations so they match base terraria
armor walk animations quality (robes should be compared with robes) and dont feel disruptive"). Run from the repo root:

    python -P tools/check_armor_walk.py [--vanilla DIR] [sheet ...]

Reads leg and robe sheets (40 x 1120, 20 frames) and body sheets (360 x 224, their walking arm cells) and measures the 14 walk frames as a loop:
  jump   the share of the sprite whose colours come or go from one step to the next, whatever moved where (a knee cap that vanishes for a frame,
         a leg that turns into a post): 0 would be the same paint every frame
  crawl  the share of the pixels inside the sprite in both frames that change to a colour not found within a pixel of them the frame before
         (paint that swims over a part instead of moving with it)
  pump   how much the width in the middle of the sprite changes from one step to the next, art px (a robe that swells and shrinks)
The limits (jump, crawl, pump) are where the steadiest three quarters of Terraria's own sheets stay (--vanilla DIR prints them again from exported
Armor_Legs_N.png / Armor_Body_N.png: median jump 8.1 for legs, 5.8 for robes, 0.9 for arms). Until 0.71.0 our arms jumped 3.2 to 8.2, our legs up to
12.5. Fails with exit 1 when a sheet of the mod is over; art/templates/walkkit.py is how a new armor stays under.
"""
import argparse
import glob
import os
import sys

from PIL import Image

FW, FH = 20, 28
WALK = list(range(6, 20))
ARM_OF = {6: 3, 7: 4, 8: 4, 9: 4, 10: 4, 11: 3, 12: 3, 13: 3, 14: 5, 15: 6, 16: 6, 17: 5, 18: 3, 19: 3}      # decompiled CreateCompositeData: the column of row 1
LIMITS = {"legs": (10.0, 7.0, 1.2), "robe": (7.0, 4.5, 0.7), "arms": (2.0, 1.0, 0.2)}      # the upper quarter of Terraria's own (33 legs, 21 robes, 28 bodies)
ROBES = {88, 89, 90, 91, 92, 93, 94, 95, 96, 99, 100, 102, 115, 116, 118, 121, 131, 165, 166, 168, 169, 187, 189, 196, 199, 204, 214}


def art(im, x, y):
    c = im.crop((x * 2, y * 2, x * 2 + FW * 2, y * 2 + FH * 2)).resize((FW, FH), Image.NEAREST).load()
    return {(i, j): c[i, j][:3] for j in range(FH) for i in range(FW) if c[i, j][3] > 127}


def frames_of(path):
    im = Image.open(path).convert("RGBA")
    if im.size == (40, 1120):
        return [art(im, 0, f * FH) for f in WALK]
    if im.size == (360, 224):
        return [art(im, ARM_OF[f] * FW, FH) for f in WALK]
    return None


def measure(frames):
    jump, crawl, pump = [], [], []
    n = len(frames)
    for i in range(n):
        a, b = frames[i], frames[(i + 1) % n]
        if not a or not b:
            continue
        ca, cb = {}, {}
        for c in a.values():
            ca[c] = ca.get(c, 0) + 1
        for c in b.values():
            cb[c] = cb.get(c, 0) + 1
        # colours compared as shares, so that a frame a row taller is not a jump
        jump.append(50.0 * sum(abs(ca.get(c, 0) / len(a) - cb.get(c, 0) / len(b)) for c in set(ca) | set(cb)))
        both = [p for p in b if p in a]
        moved = sum(1 for (x, y) in both if b[(x, y)] not in {a.get((x + dx, y + dy)) for dx in (-1, 0, 1) for dy in (-1, 0, 1)})
        crawl.append(100.0 * moved / max(1, len(both)))

        def width(f):
            ys = sorted({y for _, y in f})
            mid = ys[len(ys) // 2 - 1:len(ys) // 2 + 1] or ys
            return sum(max(x for x, yy in f if yy == y) - min(x for x, yy in f if yy == y) + 1 for y in mid) / len(mid)
        pump.append(abs(width(a) - width(b)))
    if not jump:
        return None
    return sum(jump) / len(jump), max(jump), sum(crawl) / len(crawl), max(crawl), sum(pump) / len(pump)


def kind(path, im_size):
    if im_size == (360, 224):
        return "arms"
    base = os.path.basename(path)
    if base.startswith("Armor_Legs_"):
        return "robe" if int(base[11:-4]) in ROBES else "legs"
    return "robe" if "Robe" in base else "legs"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sheets", nargs="*")
    ap.add_argument("--vanilla")
    a = ap.parse_args()
    if a.vanilla:
        got = {}
        for p in sorted(glob.glob(os.path.join(a.vanilla, "Armor_Legs_*.png")) + glob.glob(os.path.join(a.vanilla, "Armor_Body_*.png"))):
            f = frames_of(p)
            m = measure(f) if f else None
            if m:
                got.setdefault(kind(p, Image.open(p).size), []).append((m, os.path.basename(p)[6:-4]))
        for k, v in got.items():
            for i, name in enumerate(("jump mean", "jump worst", "crawl mean", "crawl worst", "pump")):
                s = sorted((m[i], n) for m, n in v)
                print("vanilla %-5s %-11s median %5.1f  upper quarter %5.1f  most %5.1f (%s)  of %d" % (k, name, s[len(s) // 2][0], s[len(s) * 3 // 4][0], s[-1][0], s[-1][1], len(s)))
    sheets = a.sheets or [p for p in sorted(glob.glob("Content/**/*_Legs*.png", recursive=True) + glob.glob("Content/**/*_Body*.png", recursive=True))]
    failed = 0
    for p in sheets:
        f = frames_of(p)
        m = measure(f) if f else None
        if not m:
            continue
        k = kind(p, Image.open(p).size)
        limit = LIMITS[k]
        bad = m[0] > limit[0] or m[2] > limit[1] or m[4] > limit[2]
        failed += bad
        print("%-4s %-28s %-5s jump %5.1f (worst %5.1f)  crawl %5.1f (worst %5.1f)  pump %4.2f" % ("FAIL" if bad else "ok", os.path.basename(p)[:-4], k, *m))
    print("failed:", failed)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
