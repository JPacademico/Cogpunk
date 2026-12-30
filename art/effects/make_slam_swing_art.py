"""The overhead slam's light (D4), 0.92.0. Run from the repo root:

    python -P art/effects/make_slam_swing_art.py [--preview FILE]

User, 2026-12-29: "Also improve slam attack animation for weapons that use it so it looks a bit cooler if possible." What Core/Combat/SlamSwing.cs draws round the five weapons that slam:

    Assets/Effects/SlamTrail_<Weapon>.png   the phantom crescent behind the head as it comes down: SPANS frames, frame k spans (k + 1) x STEP degrees behind the blade, which lies along +x from the pivot (the
                                            shoulder); as wide as that weapon is long. Drawn as light (added)
    Assets/Effects/SlamBurst.png            the blow on the ground: BURST_FRAMES columns; a row a colour, then the same rows larger. Its middle stands on the bottom edge
    Assets/Effects/SlamGlint.png            the glint on the head at the top of the wind-up: GLINT_FRAMES frames, white (tinted by the game)
    Core/Combat/SlamArtData.cs              the sizes
"""
import argparse
import math
import os
import random
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("../templates", "../bosses/trashtr0m"):
    sys.path.insert(0, os.path.join(HERE, d))
from pixkit import export  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Assets/Effects/"
CLEAR = (0, 0, 0, 0)
SPANS, STEP = 12, 15
STEELY, EMBER, JADE, GILT, AMBER, STEAM = (RAMP[k] for k in ("steel", "ember", "emerald", "gilt", "amber", "steam"))
SOUL = RAMP["ghost"]


def pick(ramp, n=6):
    """n steps of a ramp, from its darkest but one to its lightest."""
    return [tuple(ramp[int(round(1 + k * (len(ramp) - 2) / (n - 1)))]) for k in range(n)]


# weapon: (outer, inner radius from the shoulder in art px, ramp). SlamSwing.Corner: the hand is 10 px out; the blade from the grip on, at the size it is swung at
SCALE = 1.1
LOOKS = {
    "MetalWrench": ((10 + 78 * SCALE) / 2, (10 + 46 * SCALE) / 2, pick(STEELY)),
    "Macuahuitl": ((10 + (91 - 12) * SCALE) / 2, (10 + (26 - 12) * SCALE) / 2 + 9, pick(EMBER)),
    "JadeMacuahuitl": ((10 + (103 - 15) * SCALE) / 2, (10 + (37 - 15) * SCALE) / 2 + 9, pick(JADE)),
    "Cogwrench": ((10 + (80.3 + 32 - 20) * SCALE) / 2, (10 + (80.3 - 28 - 20) * SCALE) / 2, pick(SOUL)),
    "AmberHammer": ((10 + 143 - 32) / 2, (10 + 104 - 32) / 2, pick(AMBER)),
    "JadefiedHammer": ((10 + 143 - 32) / 2, (10 + 104 - 32) / 2, pick(RAMP["jadey_jade"])),
    "AmberReliquary": ((10 + 143 - 32) / 2, (10 + 104 - 32) / 2, [tuple(c) for c in (GILT[5], GILT[6], GILT[7], GILT[8], GILT[9], (255, 255, 255))]),
}


def crescent(outer, inner, span, ramp, seed):
    """The sweep behind the blade: its rim a clean arc, its inner side eaten away towards the tail, torn into streaks that run out at different places."""
    rng = random.Random(seed)
    w, h, px, py = 2 * int(outer + 3), int(outer) + 6, int(outer) + 3, int(outer) + 2
    im = Image.new("RGBA", (w, h), CLEAR)
    rings = int(outer) + 2
    ends = [0.36] * (rings + 1)
    k = 0
    while k <= rings:                                                       # streaks two or three px thick
        e = rng.uniform(0.52, 1.0)
        for j in range(rng.choice((1, 2, 2, 3))):
            if k + j <= rings:
                ends[k + j] = e
        k += 3
    for y in range(h):
        for x in range(w):
            dx, dy = x + 0.5 - px, y + 0.5 - py
            r, a = math.hypot(dx, dy), -math.atan2(dy, dx)                    # a: how far behind the blade (up is back)
            if a < -0.05 or r > outer:
                continue
            u = max(0.0, a) / span
            if u > 1:
                continue
            thick = (outer - inner) * (1 - u) ** 0.75 * (0.90 + 0.10 * math.sin(a * 9 + seed))
            in_ = outer - max(1.2, thick)
            if r < in_:
                continue
            v = (r - in_) / max(1.0, outer - in_)                              # 0 the inner side, 1 the rim
            end = max(ends[min(rings, int(r))], 0.97 if r > outer - 2.2 else 0)
            if u > end:
                continue
            lit = 0.10 + 0.62 * (1 - u / end) ** 1.1 + 0.42 * v ** 3 - 0.25 * (1 - v) ** 2
            if r > outer - 1.1:
                lit += 0.28 * (1 - u)
            if u < 0.05:
                lit += 0.10
            im.putpixel((x, y), ramp[max(0, min(len(ramp) - 1, int(lit * len(ramp))))] + (255,))
    return im, px, py


BURST_FRAMES = 8
BURSTS = (("steel", pick(STEELY)), ("ember", pick(EMBER)), ("jade", pick(JADE)), ("soul", pick(SOUL)), ("amber", pick(AMBER)),
          ("jadefied", pick(RAMP["jadey_jade"])), ("reliquary", LOOKS["AmberReliquary"][2]))
SMALL, LARGE = (68, 30), (110, 48)


def burst(frame, ramp, size, seed):
    """The blow: a flash that stands up off the ground in blades and runs out along it, then the dust it throws, rolling outwards both ways."""
    w, h = size
    big = w / 68
    im = Image.new("RGBA", (w, h), CLEAR)
    cx, base = w / 2, h - 0.5
    rng = random.Random(seed)
    dust = [tuple(STEAM[k]) for k in range(4)]

    def put(x, y, c):
        x, y = int(math.floor(x)), int(math.floor(y))
        if 0 <= x < w and 0 <= y < h:
            im.putpixel((x, y), tuple(c) + (255,))

    def blob(x, y, r, c):
        for j in range(int(y - r), int(y + r) + 2):
            for i in range(int(x - r), int(x + r) + 2):
                if (i + 0.5 - x) ** 2 + (j + 0.5 - y) ** 2 <= r * r:
                    put(i, j, c)

    t = frame / (BURST_FRAMES - 1)
    if frame >= 2:                                                             # the dust: puffs that run out and up, thinning; dark behind, light on top
        puffs = []
        for side in (-1, 1):
            for k in range(9):
                out_ = (9 + 27 * (1 - (1 - t) ** 2) * rng.uniform(0.55, 1.12)) * big * 0.92
                up = rng.uniform(0.0, 9.5) * t ** 0.7 * big * (1.15 - out_ / (40 * big))
                r = (rng.uniform(2.4, 4.8) * (1 - max(0, t - 0.35) * 1.25)) * big ** 0.7
                puffs.append((cx + side * out_, base - r * 0.55 - up, r))
        for shade, (ox, oy, less) in ((0, (0, 0.4, 0)), (1, (-0.2, -0.4, 0.8)), (2, (-0.6, -1.0, 1.9)), (3, (-0.8, -1.5, 3.0))):
            for x, y, r in puffs:
                if r - less > 0.55:
                    blob(x + ox, y + oy, r - less, dust[shade])
    if frame <= 4:                                                             # the flash: blades of light, the ones along the ground the longest
        reach = (0.55, 1.0, 1.12, 1.1, 1.0)[frame]
        width = (2.4, 2.6, 1.7, 1.0, 0.5)[frame] * big ** 0.7
        hollow = (0.0, 0.0, 0.28, 0.55, 0.78)[frame]                             # it leaves from its middle outwards
        blades = [(180, 31), (0, 31), (157, 19), (23, 19), (128, 16), (52, 16), (100, 21), (76, 14)]
        for tone, thin in ((2, 1.0), (4, 0.62), (5, 0.3)):
            for a, long in blades:
                a = math.radians(a)
                long = long * reach * big * (0.94 + 0.12 * rng.random())
                n = int(long * 3)
                for k in range(int(n * hollow), n + 1):
                    s = k / n
                    r = width * thin * (1 - s) ** 0.8 * (1 if s > hollow else 0)
                    if r <= 0.12:
                        continue
                    x, y = cx + math.cos(a) * long * s, base - math.sin(a) * long * s
                    if r < 0.6:
                        put(x, y, ramp[tone])
                    else:
                        blob(x, y, r, ramp[tone])
    if frame >= 1:                                                             # sparks on their way up and down
        for k in range(int(11 * big)):
            a = math.radians(rng.uniform(18, 162))
            v = rng.uniform(13, 30) * big
            q = frame / 5
            x, y = cx + math.cos(a) * v * q * 1.15, base - math.sin(a) * v * q * 1.25 + 9 * big * q * q
            if y < base and frame < 7:
                put(x, y, ramp[5 if frame < 3 else 4 if frame < 5 else 3])
                if frame < 4:
                    put(x + (1 if math.cos(a) < 0 else -1), y + 1, ramp[3])
    return im


GLINT_FRAMES, GLINT = 6, 25


def glint(frame):
    im = Image.new("RGBA", (GLINT, GLINT), CLEAR)
    c = GLINT // 2
    long = (3, 8, 12, 10, 6, 3)[frame]
    for k in range(-long, long + 1):
        far = abs(k)
        tone = (255, 255, 255) if far <= long * 0.55 else tuple(STEELY[7])
        im.putpixel((c + k, c), tone + (255,))
        im.putpixel((c, c + k), tone + (255,))
        if far <= long // 3 and frame < 5:
            im.putpixel((c + k, c + k), tuple(STEELY[7]) + (255,))
            im.putpixel((c + k, c - k), tuple(STEELY[7]) + (255,))
    if long > 7:
        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            im.putpixel((c + i, c + j), (255, 255, 255, 255))
    return im


DATA = """// <auto-generated> by art/effects/make_slam_swing_art.py: do not edit by hand.
namespace Cogpunk.Core.Combat
{
	/// <summary>The slam's sheets (game px): the crescents (<see cref="Spans"/> frames <see cref="Step"/> degrees apart, one under the other), the blow on the ground and the glint.</summary>
	internal static class SlamArtData
	{
		public const int Spans = %d, Step = %d, Gap = 2;
		public const int BurstFrames = %d, SmallWide = %d, SmallHigh = %d, LargeWide = %d, LargeHigh = %d, LargeTop = %d;
		public const int GlintFrames = %d, Glint = %d;
	}
}
"""


def page_of(cells, columns, cw, ch):
    im = Image.new("RGBA", (columns * (cw + 1), (len(cells) + columns - 1) // columns * (ch + 1)), CLEAR)
    for n, c in enumerate(cells):
        im.paste(c, (n % columns * (cw + 1), n // columns * (ch + 1)))
    return im


def make():
    trails = {}
    for n, (name, (outer, inner, ramp)) in enumerate(LOOKS.items()):
        cells = [crescent(outer, inner, math.radians((k + 1) * STEP), ramp, 7 + n)[0] for k in range(SPANS)]
        trails[name] = cells
    bursts = [[[burst(f, ramp, size, 40 + k) for f in range(BURST_FRAMES)] for k, (_, ramp) in enumerate(BURSTS)] for size in (SMALL, LARGE)]
    return trails, bursts, [glint(k) for k in range(GLINT_FRAMES)]


def write():
    trails, bursts, glints = make()
    for name, cells in trails.items():
        w, h = cells[0].size
        export(page_of(cells, 1, w, h), OUT + "SlamTrail_%s.png" % name)
    rows = len(BURSTS)
    top = rows * (SMALL[1] + 1)
    im = Image.new("RGBA", (BURST_FRAMES * (LARGE[0] + 1), top + rows * (LARGE[1] + 1)), CLEAR)
    for size, set_ in enumerate(bursts):
        w, h = (SMALL, LARGE)[size]
        for k, row in enumerate(set_):
            for f, cell in enumerate(row):
                im.paste(cell, (f * (w + 1), (0, top)[size] + k * (h + 1)))
    export(im, OUT + "SlamBurst.png")
    export(page_of(glints, 1, GLINT, GLINT), OUT + "SlamGlint.png")
    with open("Core/Combat/SlamArtData.cs", "w", encoding="utf-8", newline="\r\n") as f:
        f.write(DATA % (SPANS, STEP, BURST_FRAMES, SMALL[0] * 2, SMALL[1] * 2, LARGE[0] * 2, LARGE[1] * 2, top * 2, GLINT_FRAMES, GLINT * 2))


def preview(path):
    trails, bursts, glints = make()
    page = Image.new("RGBA", (1880, 1240), (44, 46, 66, 255))
    x = 0
    for n, (name, cells) in enumerate(trails.items()):
        for m, k in enumerate((3, 7, 11)):
            c = cells[k].resize((cells[k].width * 3, cells[k].height * 3), Image.NEAREST)
            page.alpha_composite(c, (x, m * 215))
        x += cells[0].width * 3 + 6
    for k in range(5):
        for f in range(8):
            c = bursts[0][k][f]
            page.alpha_composite(c.resize((c.width * 2, c.height * 2), Image.NEAREST), (f * 142, 660 + k * 64))
    for f in range(8):
        c = bursts[1][4][f]
        page.alpha_composite(c.resize((c.width * 2, c.height * 2), Image.NEAREST), (f * 226, 1000))
        c = bursts[0][0][f]
        page.paste((150, 190, 232, 255), (1140 + f % 4 * 144, 660 + f // 4 * 70, 1140 + f % 4 * 144 + 140, 660 + f // 4 * 70 + 64))
        page.alpha_composite(c.resize((c.width * 2, c.height * 2), Image.NEAREST), (1142 + f % 4 * 144, 662 + f // 4 * 70))
    for f, c in enumerate(glints):
        page.alpha_composite(c.resize((c.width * 4, c.height * 4), Image.NEAREST), (f * 110, 1120))
    page.convert("RGB").save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    q = ap.parse_args()
    preview(q.preview) if q.preview else write()
