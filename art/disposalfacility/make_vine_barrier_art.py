"""Source for the vines that close the Ancient Disposal Facility until Plantera is dead (D4, 0.75.0, user: "lock it with some protective vines barrier
(cool effect anbd knockback like our other barrier for the fundamental ruins) that is liberated once plantera is defeated"). Run from the repo root:

    python -P art/disposalfacility/make_vine_barrier_art.py [--preview FILE]

Plantera's own growth: seven vines as thick as an arm plaited from the lintel to the sill, thorned, in leaf, her pink flowers on them and one great bud
at the heart of it that never opens. 1x, exported 2x, all of one light from the top left.
    VineBarrier.png       FRAMES columns of 56 x 100: the breath (BREATH frames, a loop), then the death (WITHER frames: the green goes out of it from the
                          edges in, the flowers drop, and it falls to pieces)
    VineBarrier_Glow.png  the same: the flowers' hearts, the bud's seams and the sap that runs up the vines
    VineLash.png          LASH frames of 64 x 26, one under the other: a tendril that whips out to the right and draws back
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
sys.path.insert(0, HERE)
from rig import RAMP  # noqa: E402
from make_facility_blocks_art import export, noise  # noqa: E402

OUT = "Content/DisposalFacility/Vines/"
CACTUS, BLOOM, OAK, SAGE, FELL = (RAMP[k] for k in ("cactus", "bloom", "oak", "sage", "fellfire"))
W, H = 56, 100
TOP, SILL = 6, 94                                        # the opening's lintel and sill in the picture (88 px: 11 tiles)
BREATH, WITHER, LASH = 8, 9, 7
DEAD = {tuple(c): tuple(OAK[min(5, k)]) for k, c in enumerate(CACTUS)}
DEAD.update({tuple(c): tuple(OAK[max(0, min(5, k - 1))]) for k, c in enumerate(BLOOM)})
DEAD.update({tuple(c): tuple(OAK[max(0, min(5, k))]) for k, c in enumerate(SAGE)})

#        x0  x1  sway  turns phase thick
VINES = ((9, 13, 4.5, 1.6, 0.2, 5.5), (17, 14, 6.0, 1.9, 2.4, 6.5), (25, 22, 6.5, 1.7, 4.0, 7.0), (30, 34, 6.5, 1.8, 1.0, 7.0), (39, 36, 6.0, 1.6, 3.2, 6.5), (47, 44, 4.5, 1.9, 5.0, 5.5),
         (22, 40, 9.0, 1.2, 5.6, 5.0))
#          vine  s     size
FLOWERS = ((1, 0.16, 4), (4, 0.27, 5), (0, 0.44, 4), (5, 0.62, 5), (2, 0.80, 5), (3, 0.93, 4), (6, 0.08, 4))


class Pic:
    def __init__(self, w, h):
        self.w, self.h, self.px, self.glow = w, h, {}, {}

    def set(self, x, y, c, glow=False):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[(x, y)] = tuple(c)
            if glow:
                self.glow[(x, y)] = tuple(c)
            else:
                self.glow.pop((x, y), None)

    def image(self, glow=False):
        im = Image.new("RGBA", (self.w, self.h))
        for q, c in (self.glow if glow else self.px).items():
            im.putpixel(q, c + (255,))
        return im


def at(v, s, f):
    """A vine's middle at `s` of its length in frame `f` of the breath, and how near it is there (the plait's depth)."""
    x0, x1, sway, turns, phase, thick = v
    t = f / BREATH * math.tau
    a = turns * math.tau * s + phase
    hold = math.sin(math.pi * s) ** 0.5                      # held fast at both ends
    x = x0 + (x1 - x0) * s + sway * hold * math.sin(a) + 1.1 * hold * math.sin(t + phase * 1.3 + s * 3)
    return x, TOP - 5 + (SILL - TOP + 10) * s, math.cos(a), thick * (1.06 - 0.22 * math.sin(math.pi * s) + 0.05 * math.sin(t + phase + s * 5))


def stem(p, x, y, r, tone, sap):
    for i in range(math.floor(x - r) - 1, math.ceil(x + r) + 2):
        u = (i + 0.5 - x) / r
        if abs(u) > 1 + 0.5 / r:
            continue
        edge = abs(u) > 1 - 0.9 / r
        k = 0 if edge else 3 if u < -0.35 else 2 if u < 0.25 else 1
        k = max(0, k - tone) if not edge else 0
        if sap and not edge and abs(u) < 0.45:
            p.set(i, y, CACTUS[4 if abs(u) < 0.25 else 3], True)
        else:
            p.set(i, y, CACTUS[k])


def flower(p, x, y, r, beat):
    """One of her flowers: five petals round a heart of light."""
    x, y = round(x), round(y)
    for j in range(-r - 1, r + 2):
        for i in range(-r - 1, r + 2):
            d = math.hypot(i, j)
            a = math.atan2(j, i)
            petal = r * (0.80 + 0.26 * math.cos(5 * a + 1.2))
            if d <= petal + 0.4:
                k = 5 if d < petal * 0.5 and i + j < 1 else 4 if i + j < 1 else 3
                p.set(x + i, y + j, BLOOM[k if d < petal - 0.7 else 2 if i + j > 0 else 3])
    for i, j in ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -1)):
        p.set(x + i, y + j, BLOOM[6 if (i, j) == (0, 0) or beat > 0.4 and i + j < 1 else 5], True)


def leaf(p, x, y, side, size):
    for k in range(size):
        wide = round(1.7 * math.sin(math.pi * (k + 0.6) / size))
        for w in range(-wide, wide + 1):
            c = SAGE[2] if w == 0 and k % 2 else CACTUS[3 if w < 0 else 2]
            p.set(x + side * k, y + w - k // 3, CACTUS[1] if abs(w) == wide and w > 0 else c)


def bud(p, cx, cy, beat):
    """The great bud at its heart: closed, its seams lit."""
    rx, ry = 9.0 + 0.5 * beat, 12.5 + 0.5 * beat
    for y in range(math.floor(cy - ry), math.ceil(cy + ry) + 1):
        for x in range(math.floor(cx - rx), math.ceil(cx + rx) + 1):
            v = (y + 0.5 - cy) / ry
            half = rx * math.sqrt(max(0.0, 1 - v * v)) * (1.0 if v > -0.2 else 1.0 - 0.45 * (-v - 0.2) ** 1.2)
            u = (x + 0.5 - cx) / max(0.5, half)
            if abs(u) > 1 or half < 0.6:
                continue
            fold = u * 1.5 + 0.35 * math.sin(v * 2.4)              # petals wrapped round each other
            s = (fold * 1.7 + 0.2) % 1.0
            k = 4 if u < -0.35 else 3 if u < 0.35 else 2
            if abs(u) > 0.84 or v > 0.93:
                p.set(x, y, BLOOM[1])
            elif s < 0.13:
                p.set(x, y, BLOOM[6 if beat > 0.3 else 5], True)
            elif s < 0.28:
                p.set(x, y, BLOOM[max(1, k - 1)])
            else:
                p.set(x, y, BLOOM[k + (1 if s > 0.78 and u < 0.2 else 0)])
    for side in (-1, 1):                                      # the sepals that hold it
        for k in range(11):
            x = cx + side * (2 + k * 0.72)
            y = cy + ry - 1 - k * 1.05
            for w in range(3):
                p.set(round(x) + side * (w - 1), round(y), CACTUS[[3, 2, 0][w] if side < 0 else [2, 1, 0][w]])


def barrier(f):
    p = Pic(W, H)
    beat = 0.5 + 0.5 * math.sin(f / BREATH * math.tau)
    n = 200
    pieces = []
    for k, v in enumerate(VINES):
        for i in range(n):
            s = i / (n - 1)
            x, y, z, r = at(v, s, f)
            pieces.append((round(z * 3) / 3 - (0.8 if k == 6 else 0), k, i, x, y, r / 2))
    pieces.sort(key=lambda q: (q[0], q[1], q[2]))
    for z, k, i, x, y, r in pieces:                          # the far ones first, a step darker
        s = i / (n - 1)
        sap = (s * 3.0 + f / BREATH + k * 0.37) % 1.0 < 0.055
        stem(p, x, round(y), r, 1 if z < -0.35 else 0, sap)
    for k, v in enumerate(VINES[:6]):                         # thorns, then leaves out of its flanks
        for i in range(9):
            s = 0.07 + i * 0.108 + 0.012 * k
            x, y, z, r = at(v, min(0.99, s), f)
            if z < -0.2:
                continue
            side = 1 if (i + k) % 2 else -1
            for t in range(4):
                p.set(round(x + side * (r / 2 + t - 0.5)), round(y) - t // 2, SAGE[[3, 4, 5, 5][t]] if t < 3 or i % 2 else CACTUS[1])
            p.set(round(x + side * (r / 2 - 0.5)), round(y) + 1, CACTUS[0])
    for k, i in ((0, 1), (0, 4), (0, 7), (0, 9), (5, 2), (5, 5), (5, 8), (1, 6), (4, 3)):
        s = 0.05 + i * 0.1
        x, y, z, r = at(VINES[k], s, f)
        side = -1 if k in (0, 1) else 1
        leaf(p, round(x + side * r / 2), round(y), side, 7 if k in (0, 5) else 5)
    for k, s, size in FLOWERS:
        x, y, z, r = at(VINES[k], s, f)
        flower(p, x, y, size, beat)
    x, y, _, _ = at(VINES[2], 0.53, f)
    bud(p, 28 + 0.4 * math.sin(f / BREATH * math.tau), 50, beat)
    return p


def wither(k):
    """Frame `k` of its death: brown from its edges in, then to pieces that fall."""
    t = (k + 1) / WITHER
    src, p = barrier(0), Pic(W, H)
    for (x, y), c in sorted(src.px.items(), key=lambda q: -q[0][1]):
        inner = 1 - math.hypot((x - 28) / 30, (y - 50) / 52)
        patch = noise(x // 3, y // 3, 7)
        brown = t > 0.05 + 0.42 * inner + 0.14 * patch
        gone = 0.52 + 0.24 * noise(x // 5, y // 5, 13) + 0.18 * inner
        if t > gone:
            fall = (t - gone) / (1.02 - gone)
            if fall > 0.62 or noise(x // 2, y // 2, 21) < fall * 1.1:
                continue
            y += round(26 * fall * fall)
            x += round((noise(x // 5, y // 5, 17) - 0.5) * 8 * fall)
        c = DEAD.get(c, c) if brown else c
        p.set(x, min(H - 1, y), c, not brown and (x, y) in src.glow)
    return p


def lash(f):
    """A tendril out of the wall at the left: it uncoils, cracks at full length, and goes slack."""
    p = Pic(64, 26)
    reach = (0.28, 0.72, 1.0, 0.96, 0.74, 0.46, 0.2)[f]
    curl = (2.6, 1.0, 0.12, -0.25, -0.7, -1.5, -2.4)[f]
    n = 150
    x, y, a = 0.0, 13.0, -0.10
    length = 58 * reach
    for i in range(int(n * max(0.35, reach))):
        s = i / (n * max(0.35, reach))
        a = curl * s * s * 2.2 + 0.22 * math.sin(s * 7 + f)
        x += math.cos(a) * length / (n * max(0.35, reach))
        y += math.sin(a) * length / (n * max(0.35, reach))
        r = 2.6 * (1 - s) ** 0.7 + 0.7
        for j in range(math.floor(y - r) - 1, math.ceil(y + r) + 2):
            u = (j + 0.5 - y) / r
            if abs(u) <= 1.15:
                for w in (0, 1):
                    p.set(x + w, j, CACTUS[0 if abs(u) > 0.8 else 3 if u < -0.15 else 2], False)
        if i % 13 == 6 and s < 0.9:
            side = 1 if (i // 13) % 2 else -1
            for k in range(3):
                p.set(x - k // 2, y + side * (r + k), SAGE[[3, 4, 5][k]])
        if s > 0.93:
            p.set(x, y, BLOOM[5], True)
            p.set(x + 1, y, BLOOM[6], True)
    return p


def sheet(pics, glow=False, across=True):
    w, h = pics[0].w + 1, pics[0].h + 1
    im = Image.new("RGBA", (w * len(pics), h) if across else (w, h * len(pics)))
    for k, q in enumerate(pics):
        im.paste(q.image(glow), (k * w, 0) if across else (0, k * h))
    return im


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    pics = [barrier(f) for f in range(BREATH)] + [wither(k) for k in range(WITHER)]
    whips = [lash(f) for f in range(LASH)]
    if a.preview:
        show = [pics[k] for k in (0, 3, 6, 9, 11, 13, 15)]
        im = Image.new("RGBA", (57 * len(show), 101 + 27 * 2), (28, 34, 40, 255))
        for k, q in enumerate(show):
            im.alpha_composite(q.image(), (k * 57, 0))
        for k, q in enumerate(whips):
            im.alpha_composite(q.image(), ((k % 6) * 65, 101 + k // 6 * 27))
        im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(a.preview)
        sys.exit()
    export(sheet(pics), OUT + "VineBarrier.png")
    export(sheet(pics, True), OUT + "VineBarrier_Glow.png")
    export(sheet(whips, across=False), OUT + "VineLash.png")
