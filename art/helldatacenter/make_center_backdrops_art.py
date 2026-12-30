"""Source for what is drawn on the Hellish Data Center's walls, larger than any thing of tiles (D4, 0.98.0). Run from the repo root:

    python -P art/helldatacenter/make_center_backdrops_art.py [--preview FILE]

Pictures cut along the tiles they lie on (CenterBackdrops draws a piece for each wall, by that wall's light); _Glow: what of them shines.
    CoreRing      26 x 26 tiles, 12 frames in 4 x 3: two cogged rings round the stone, the outer one a tooth on in a loop, the inner one a tooth back
    CoreDraw      16 x 16 tiles, 12 frames in 4 x 3, only light: what the ring draws out of the stone: from the stone's own shield it comes off blue, as the stone is, and has turned green when the teeth take it
    CoreCradle    48 x 59 tiles: what holds the ring and feeds from it: the crown over it, a trunk of pipes to the ceiling, two clamps, the cables
    FrontSigil    12 x 12 tiles: the cult's sigil on the front: a cog, a flame in it, an eye in the flame
    GateJaw       7 x 1.5 tiles: a row of nozzles, over the gate and (turned over) under it
"""
import argparse
import math
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centerkit import AETHER, Art, COPPER, CRIM, EMBER, FELL, GILT, IVORY, K, NAGA, STEEL, beam, disc, edge, export, gear, noise, paper, plate, post, rope, sag  # noqa: E402

OUT = "Content/HellDataCenter/Core/"
RING, FRAMES = 26 * 8, 12
DRAW, ARMS = 16 * 8, 14
SHIELD_UP = -10                                                                # the stone stands on row 104, its shield reaches from 40 px over it to its foot; the ring turns about row 101


def band(a, c, r0, r1, teeth, tooth, turn, ramp, lo, hi, out=True):
    """A ring from r0 to r1 with teeth on its outer (or inner) side, lit from the top left, bevelled."""
    reach = math.ceil(r1 + tooth) + 1
    for y in range(-reach, reach):
        for x in range(-reach, reach):
            dx, dy = x + 0.5, y + 0.5
            d = math.hypot(dx, dy)
            if not r0 - tooth - 1 <= d <= r1 + tooth + 1:
                continue
            on = 0.24 < (((math.degrees(math.atan2(dy, dx)) - turn) % 360) * teeth / 360) % 1 < 0.76
            a0, a1 = (r0, r1 + (tooth if on else 0)) if out else (r0 - (tooth if on else 0), r1)
            if not a0 <= d <= a1:
                continue
            side = -(dx + dy) / (d * 1.414)                                   # 1: it faces the light
            u = (d - a0) / (a1 - a0)
            bevel = side if u > 0.80 else -side if u < 0.20 else side * 0.25
            a.set(c + x, c + y, ramp[max(lo, min(hi, round((lo + hi) / 2 + bevel * (hi - lo) * 0.5)))])


def ring(frame):
    a = Art(RING, RING)
    c, t = RING // 2, frame / FRAMES
    turn, back = 15 * t, -20 * t
    band(a, c, 79, 92, 24, 6, turn, NAGA, 1, 6)
    band(a, c, 83, 88, 1, 0, 0, NAGA, 0, 3)
    band(a, c, 60, 68, 18, 5, back, GILT, 1, 7, out=False)
    for n in range(24):                                                        # a slot of light and a bolt to each tooth
        q = math.radians(n * 15 + turn)
        for k in range(-5, 6):
            s = q + math.radians(k * 0.62)
            for r, i in ((84.6, 4), (85.6, 6 if abs(k) < 4 else 4), (86.6, 5 if abs(k) < 4 else 3)):
                a.set(math.floor(c + r * math.cos(s)), math.floor(c + r * math.sin(s)), FELL[i], True)
        q = math.radians(n * 15 + 7.5 + turn)
        disc(a, c + 85.5 * math.cos(q), c + 85.5 * math.sin(q), 1.9, GILT, 3, 8)
    for n in range(18):
        q = math.radians(n * 20 + 10 + back)
        x, y = c + 64 * math.cos(q), c + 64 * math.sin(q)
        for i, j, k in ((0, 0, 6), (1, 0, 5), (0, 1, 5), (1, 1, 3)):
            a.set(math.floor(x) + i, math.floor(y) + j, FELL[k], True)
        q = math.radians(n * 20 + back)
        disc(a, c + 64 * math.cos(q), c + 64 * math.sin(q), 1.6, NAGA, 1, 5)
    edge(a)
    return a


def draws(frame):
    """Threads of the stone's light on their way to the inner ring, each with a bright head and a tail that thins out behind it; the ring's turning bends them. Twelve frames close: every head has gone one length on."""
    a = Art(DRAW, DRAW)
    c, t = DRAW // 2, frame / FRAMES
    sx, sy = c, c + SHIELD_UP                                                  # the middle of the stone's shield (FundamentalStoneTile.ShieldStoneX, Y), from the ring's
    best = {}
    for n in range(ARMS):
        q, own = math.tau * (n + 0.5) / ARMS, (n * 0.382) % 1
        sway, long = 0.07 * math.sin(math.tau * t + n * 2.4), 1 + 0.16 * math.sin(n * 1.9)
        for k in range(241):
            u = k / 240
            v = (1.15 * u * long - t - own) % 1                                # 1: its head, 0: the end of the tail before it
            if v < 0.26:
                continue
            bend = q - 0.85 * u ** 1.3 + sway * u
            x0, y0 = sx + 34 * math.cos(q + 0.10), sy + 35 * math.sin(q + 0.10)
            x1, y1 = c + 60 * math.cos(bend), c + 60 * math.sin(bend)
            r0 = u + 0.10 * math.sin(math.pi * u)
            fx, fy = x0 + (x1 - x0) * r0, y0 + (y1 - y0) * r0
            thick = 0.35 + 1.25 * ((v - 0.26) / 0.74) ** 1.6                   # a thread at its tail, a drop at its head
            for y in range(math.floor(fy - 2), math.ceil(fy + 3)):
                for x in range(math.floor(fx - 2), math.ceil(fx + 3)):
                    d = math.hypot(x + 0.5 - fx, y + 0.5 - fy)
                    if d > max(0.71, thick):
                        continue
                    i = 3 if v > 0.86 and d < 1.0 else 2 if v > 0.58 and d < 1.25 else 1
                    blue = u + 0.12 * ((x + y) % 2) < 0.50
                    if i > best.get((x, y), (0,))[0]:
                        best[x, y] = (i, blue)
    for (x, y), (i, blue) in best.items():
        a.set(x, y, AETHER[i] if blue else FELL[(0, 3, 5, 7)[i]], True)
    return a


def cradle():
    """Its cell: 48 x 59 tiles; the ring's middle at (24 tiles, 52 tiles) in it."""
    W, H = 48 * 8, 59 * 8
    a = Art(W, H)
    cx, cy = W // 2, 52 * 8
    # cables first: from the trunk's sides and the ceiling down to the clamps, sagging, in two colours
    for s in (-1, 1):
        for k in range(7):
            x0, y0 = cx + s * (34 + k * 5), 60 + k * 26
            x1, y1 = cx + s * (118 + k * 9), cy - 60 + k * 8
            ramp, i = ((NAGA, 2), (FELL, 0), (CRIM, 1), (NAGA, 1), (STEEL, 2), (CRIM, 0), (FELL, 1))[k]
            rope(a, sag(x0, y0, x1, y1, 26 + k * 5, 26), ramp, i, 4, max(0, i - 1))
        for k in range(4):                                                      # up to the ceiling's corners
            rope(a, sag(cx + s * (40 + k * 4), 150 - k * 20, cx + s * (170 + k * 4), 6 + k * 16, 34, 22), NAGA, 3 if k % 2 else 2, 3, 0)
    # the trunk: three great pipes and four small ones, banded
    for x0, wide, ramp, lo, hi, top in ((cx - 44, 9, COPPER, 0, 3, 0), (cx + 35, 9, COPPER, 0, 3, 0), (cx - 32, 15, NAGA, 0, 5, 0), (cx + 17, 15, NAGA, 0, 5, 0), (cx - 14, 27, GILT, 0, 5, 0)):
        post(a, x0, top, x0 + wide, 300, ramp, lo, hi)
        for y in range(18, 300, 46):
            for j, (r, l, h) in enumerate(((GILT, 2, 7), (GILT, 1, 5), (NAGA, 0, 2))):
                for x in range(x0 - 1, x0 + wide + 2):
                    u = (x - x0 + 1) / (wide + 2)
                    a.set(x, y + j, r[max(l, min(h, round(l + (h - l) * (1 - abs(u - 0.32) * 1.5))))])
    for y in range(30, 296, 23):                                                 # sight glasses up the middle one, their light goes on to the ceiling
        for j in range(12):
            for i in range(4):
                a.set(cx - 2 + i, y + j, FELL[(5, 6, 5, 3)[i]] if 0 < j < 11 else FELL[2], True)
        for j in range(-1, 13):
            a.set(cx - 3, y + j, GILT[7]), a.set(cx + 2, y + j, GILT[1])
    # the crown: a stepped bell over the ring, windows of light in it
    for k, (half, y0, y1) in enumerate(((58, 292, 300), (74, 300, 312), (66, 312, 316), (88, 316, 332))):
        for y in range(y0, y1 + 1):
            for x in range(cx - half, cx + half):
                u = (x - cx) / half
                v = (y - y0) / (y1 - y0)
                i = 4.4 - 2.8 * u * 0.7 - (1.8 if v > 0.86 else 0) + (1.4 if v < 0.16 else 0)
                a.set(x, y, (GILT if k == 2 else NAGA)[max(0, min(6, round(i)))])
    for n in range(-5, 6):
        x = cx + n * 14 - 2
        for y in range(303, 310):
            for i in range(5):
                a.set(x + i, y, FELL[(6, 6, 5, 4, 3)[i]] if y not in (303, 309) else FELL[3], True)
        for i in range(-1, 6):
            a.set(x + i, 302, NAGA[0]), a.set(x + i, 310, NAGA[6 if i < 2 else 5])
        disc(a, cx + n * 15.6, 324, 2.6, GILT, 2, 8)
    for s in (-1, 1):                                                            # its fangs: down over the ring's rim
        for n in range(3):
            x = cx + s * (22 + n * 22)
            tall = 26 - n * 3 + n * n * 3
            for y in range(332, 332 + tall):
                w = 5 * (1 - (y - 332) / tall) + 1
                for i in range(math.floor(x - w), math.ceil(x + w)):
                    a.set(i, y, NAGA[5 if i < x - w * 0.3 else 3 if i < x + w * 0.4 else 1])
            a.set(x - 1, 332 + tall, FELL[7], True), a.set(x, 332 + tall, FELL[6], True), a.set(x, 333 + tall, FELL[4], True)
    # the clamps: to the left and the right of the ring, their pistons out to the hall's posts
    for s in (-1, 1):
        for n, (y, r) in enumerate(((cy - 22, GILT), (cy + 14, GILT))):
            x0, x1 = sorted((cx + s * 112, cx + s * 176))
            beam(a, x0, y, x1, y + 7, STEEL, 1, 7)
            x0, x1 = sorted((cx + s * 134, cx + s * 160))
            beam(a, x0, y - 2, x1, y + 9, r, 1, 7)
        x0, x1 = sorted((cx + s * 96, cx + s * 122))
        plate(a, x0, cy - 34, x1, cy + 34, NAGA, 3, bolts=True)
        plate(a, x0 + 4, cy - 26, x1 - 4, cy + 26, NAGA, 2)
        for y in range(cy - 20, cy + 21, 10):
            for i in range(x0 + 8, x1 - 7):
                a.set(i, y, FELL[5 if i < (x0 + x1) / 2 else 4], True), a.set(i, y + 1, FELL[3], True)
                a.set(i, y - 1, NAGA[0]), a.set(i, y + 2, NAGA[5])
        x0, x1 = sorted((cx + s * 172, cx + s * 188))
        plate(a, x0, cy - 44, x1, H - 1, NAGA, 2)                                 # the posts they push against
        for y in range(cy - 36, H - 4, 14):
            disc(a, (x0 + x1) / 2 + 0.5, y, 2.2, GILT, 2, 7)
        disc(a, (x0 + x1) / 2 + 0.5, cy - 50, 7, GILT, 1, 8)
    edge(a, NAGA[0])
    for (x, y), c in list(a.px.items()):                                          # the ring's own room stays open: it is drawn over this
        if math.hypot(x + 0.5 - cx, y + 0.5 - cy) < 78:
            a.set(x, y, None)
    return a


def sigil():
    a = Art(96, 96)
    gear(a, 48, 48, 40, 12, NAGA, 1, 6, hole=0.70, tooth=6)
    for n in range(12):
        q = math.radians(n * 30 + 15)
        disc(a, 48 + 34 * math.cos(q), 48 + 34 * math.sin(q), 2.2, GILT, 2, 8)
    for y in range(96):                                                            # a ring of brass inside it, a line of light in that
        for x in range(96):
            d = math.hypot(x + 0.5 - 48, y + 0.5 - 48)
            if 25.5 <= d < 29:
                k = -(x + y - 96) / 80
                a.set(x, y, GILT[max(1, min(8, round(4.5 + 4 * k)))])
            elif 29 <= d < 30.2:
                a.set(x, y, FELL[5 if x + y < 96 else 4], True)
    for y in range(20, 74):                                                        # the flame
        v = (73 - y) / 53
        half = 17 * math.sin(math.pi * min(1, v * 0.86 + 0.13)) ** 0.85 * (1 - 0.28 * v)
        lean = 2.6 * math.sin(v * 4.4)
        for x in range(math.floor(48 + lean - half), math.ceil(48 + lean + half)):
            d = abs(x + 0.5 - 48 - lean) / max(0.5, half)
            if d <= 1:
                k = d + 0.10 * math.sin(y * 0.7 + x * 0.4)
                a.set(x, y, EMBER[1] if k > 0.90 else EMBER[2] if k > 0.62 else FELL[4] if k > 0.40 else FELL[5], True)
    for x0, top, foot in ((30, 40, 66), (64, 36, 66)):                             # two tongues beside it
        for y in range(top, foot):
            v = (foot - y) / (foot - top)
            w = 4.2 * math.sin(math.pi * min(1, v * 0.9 + 0.12)) * (1 - 0.3 * v)
            for x in range(math.floor(x0 - w), math.ceil(x0 + w)):
                a.set(x, y, EMBER[2] if abs(x + 0.5 - x0) < w * 0.55 else EMBER[1], True)
    for y in range(38, 63):                                                        # the eye in it: amber, slit
        for x in range(32, 65):
            u, v = (x + 0.5 - 48) / 15.5, (y + 0.5 - 50.5) / 7.2
            lid = abs(v) - (1 - abs(u) ** 1.7)
            if lid < 0:
                d = math.hypot(u * 15.5, v * 7.2)
                slit = abs(x + 0.5 - 48) < 1.9 * (1 - (abs(v) / 0.98) ** 2) + 0.2
                c = K if lid > -0.26 or slit else GILT[9] if d < 3.6 else EMBER[3] if d < 6.4 else EMBER[2] if d < 10 else EMBER[1]
                a.set(x, y, c, c != K)
    edge(a)
    return a


def jaw():
    """Seven nozzles in a brass bed; its flat side up."""
    a = Art(56, 12)
    for x in range(56):
        for y, i in ((0, 6), (1, 5), (2, 3), (3, 1)):
            a.set(x, y, GILT[max(0, i - (1 if x > 36 else 0))])
    for n in range(7):
        x0 = 1 + n * 8
        for y in range(4, 11):
            w = 3 - (y - 4) * 0.3
            for x in range(math.floor(x0 + 3 - w), math.ceil(x0 + 3 + w)):
                a.set(x, y, NAGA[5 if x < x0 + 2 else 3 if x < x0 + 4 else 1])
        for x, i in ((x0 + 2, 7), (x0 + 3, 5)):
            a.set(x, 10, FELL[i], True)
        a.set(x0 + 2, 9, FELL[4], True), a.set(x0 + 3, 9, FELL[3], True)
    edge(a, NAGA[0])
    return a


def icon():
    """The biome's picture in the bestiary, 15 x 15: the front's sigil, small."""
    a = Art(15, 15)
    a.rows(0, 0, ("......kkk......", ".kkk.k65k.kkk..", ".k65kk54kk54k..", ".k5555kkk5444k.", "..k5kkkfkkk4k..", ".kk4kkfgkkk4kk.", "k54kkfgGgfkk43k", "k54kfaeKeafk43k", "k43kkfgGgfkk33k", ".kk3kkgGgkkk3kk", "..k33kkgkkk33k.",
                     ".k4333kkk3332k.", ".k32kk33kk32k..", ".kkk.k32k.kkk..", "......kkk......"),
           {**{str(n): NAGA[n] for n in range(7)}, "k": K, "K": K, "f": EMBER[2], "g": FELL[4], "G": FELL[6], "a": EMBER[2], "e": EMBER[3]})
    return a


def pages(frames, across):
    """Frames side by side, `across` to a row."""
    w, h = frames[0].size
    sheet = Image.new("RGBA", (w * across, h * ((len(frames) + across - 1) // across)))
    for k, im in enumerate(frames):
        sheet.paste(im, (k % across * w, k // across * h))
    return sheet


MASKS = """namespace Cogpunk.Content.HellDataCenter.Core
{
	/// <summary>Which tiles of the pictures on the walls have anything on them (written by art/helldatacenter/make_center_backdrops_art.py): <c>a</c> art, <c>g</c> art and light, <c>.</c> nothing. The ring's: in any of
	/// its frames.</summary>
	internal static class BackdropMasks
	{
%s	}
}
"""


def mask(arts):
    """A letter a tile over all the frames."""
    w, h = arts[0].w // 8, arts[0].h // 8
    art, lit = set(), set()
    for a in arts:
        art |= {(x // 8, y // 8) for x, y in a.px}
        lit |= {(x // 8, y // 8) for x, y in a.lit}
    return ["".join("g" if (x, y) in lit else "a" if (x, y) in art else "." for x in range(w)) for y in range(h)]


def write_masks(**pictures):
    body = "\n".join("\t\tpublic static readonly string[] %s = {\n%s\n\t\t};\n" % (name, "\n".join('\t\t\t"%s",' % r for r in mask(arts))) for name, arts in pictures.items())
    path = OUT + "BackdropMasks.cs"
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(MASKS % body)
    print("wrote", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    args = ap.parse_args()
    rings = [ring(f) for f in (range(FRAMES) if not args.preview else (0, 5))]
    threads = [draws(f) for f in range(FRAMES)]
    hold, front, fangs = cradle(), sigil(), jaw()
    if args.preview:
        page = hold.image()
        page.alpha_composite(rings[0].image(), (24 * 8 - RING // 2, 52 * 8 - RING // 2))
        view = Image.new("RGB", (page.width * 2 + 420, page.height * 2), (44, 30, 40))
        big = page.resize((page.width * 2, page.height * 2), Image.NEAREST)
        view.paste(big, (0, 0), big)
        for im, x, y, s in ((front.image(), page.width * 2 + 10, 10, 4), (fangs.image(), page.width * 2 + 10, 430, 4)):
            big = im.resize((im.width * s, im.height * s), Image.NEAREST)
            view.paste(big, (x, y), big)
        view.save(args.preview)
        raise SystemExit
    export(pages([r.image() for r in rings], 4), OUT + "CoreRing.png")
    export(pages([r.image(True) for r in rings], 4), OUT + "CoreRing_Glow.png")
    export(pages([d.image(True) for d in threads], 4), OUT + "CoreDraw_Glow.png")
    for a, name in ((hold, "CoreCradle"), (front, "FrontSigil"), (fangs, "GateJaw")):
        export(a.image(), OUT + name + ".png")
        export(a.image(True), OUT + name + "_Glow.png")
    write_masks(Ring=rings, Draw=threads, Cradle=[hold], Sigil=[front])
    export(icon().image(), "Content/HellDataCenter/HellCenterBiome_Icon.png")
