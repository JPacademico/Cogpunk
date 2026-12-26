"""Source for what the Salamancer throws, spits and breathes, and its small pictures (D4, 0.75.0). Run from the repo root:

    python -P art/disposalfacility/make_salamancer_shots_art.py [--preview FILE]

All in the Fellfire ramp over the hall's lead and concrete, 1x, exported 2x, frames under each other with a 1 px gutter:
    AtomicBreath.png          8 frames of a piece of the beam, 32 along x 22 across (they join end to end)
    AtomicBreath_Muzzle.png   4 of the fire at its mouth; AtomicBreath_Burst.png  5 of where it strikes (its middle is the point)
    SludgeGlob.png            4; SludgePuddle.png  4; Fallout.png  6 of a flame that stands on the floor; FissionOrb.png  6
    StompWave.png             5 of a wave of broken floor and light, going left; CeilingChunk.png  3 kinds
    LandingMark.png           4 of the ring on the floor where it will come down
    HatchShutter.png          the hall's hatch, one leaf of two
    Salamancer_Head_Boss.png  its map icon
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("../bosses/trashtr0m", "."):
    sys.path.insert(0, os.path.join(HERE, p))
from rig import RAMP  # noqa: E402
from make_facility_blocks_art import export, noise  # noqa: E402
from make_facility_props_art import Art  # noqa: E402

FELL, STEEL, GILT, JADE, IVORY, EMBER = (RAMP[k] for k in ("fellfire", "steel", "gilt", "jadestone", "ivory", "ember"))
OUT = "Content/DisposalFacility/Boss/Projectiles/"


def wave(x, period, k, seed):
    """A value that rolls along x and closes on itself after `period`."""
    t = x / period * math.tau
    return math.sin(t * k + seed) * 0.6 + math.sin(t * (k + 1) + seed * 2.3) * 0.4


def beam(f):
    a = Art(32, 22)
    run = f * 4
    for x in range(32):
        half = 7.4 + 0.9 * wave(x + run, 32, 2, 0.4) + 0.5 * wave(x - run * 2, 32, 3, 2.0)
        core = 3.4 + 0.7 * wave(x + run * 2, 32, 3, 1.1)
        lean = 0.8 * wave(x + run, 32, 1, 2.6)
        for y in range(22):
            d = abs(y + 0.5 - 11 - lean)
            if d < core * 0.62:
                c = IVORY[5]
            elif d < core:
                c = FELL[7]
            elif d < half * 0.72:
                c = FELL[6 if (x + run + y * 2) % 9 < 5 else 5]
            elif d < half:
                c = FELL[4 if (x + run - y) % 7 else 5]
            elif d < half + 1.6 and noise((x + run) % 32 // 2, y, 4) > 0.52:
                c = FELL[3]
            elif d < half + 3.0 and noise((x + run * 2) % 32 // 3, y, 9) > 0.86:
                c = FELL[5]
            else:
                continue
            a.set(x, y, c)
    return a


def blaze(w, h, cx, cy, rx, ry, f, spikes, seed, hot=0.35):
    """A burst: spikes of light round a white heart."""
    a = Art(w, h)
    for y in range(h):
        for x in range(w):
            dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            d, an = math.hypot(dx, dy), math.atan2(dy, dx)
            r = 0.62 + 0.26 * math.sin(an * spikes + seed + f * 1.7) + 0.14 * math.sin(an * (spikes * 2 + 1) - f * 2.3 + seed)
            if d > r:
                continue
            q = d / r
            a.set(x, y, IVORY[5] if q < hot * 0.7 else FELL[7] if q < hot else FELL[6] if q < 0.55 else FELL[5] if q < 0.75 else FELL[4] if q < 0.92 else FELL[3])
    return a


def glob(f):
    a = Art(16, 13)
    s = math.sin(f / 4 * math.tau)
    for y in range(13):
        for x in range(16):
            dx, dy = (x + 0.5 - 6.3) / (5.4 + 0.5 * s), (y + 0.5 - 6.5) / (5.0 - 0.5 * s)
            tail = x > 7 and abs(y + 0.5 - 6.5 - s * 0.6 * (x - 7) / 6) < 3.6 * (1 - (x - 7) / 8.6)
            if dx * dx + dy * dy <= 1 or tail:
                k = -0.6 * dx - 0.8 * dy
                a.set(x, y, FELL[7 if k > 0.72 else 6 if k > 0.45 else 5 if k > 0.0 else 4 if k > -0.6 else 3])
    a.outline(FELL[2])
    for x, y in ((4, 3), (3, 4), (5 + f % 2, 8), (9, 6 + f % 2)):
        a.set(x, y, FELL[7] if y < 5 else FELL[2])
    return a


def puddle(f):
    a = Art(34, 7)
    for x in range(34):
        u = (x + 0.5 - 17) / 17
        h = 3.2 * math.sqrt(max(0.0, 1 - u * u)) + 0.5 * math.sin(x * 0.7 + f * 1.57)
        for j in range(round(h)):
            a.set(x, 6 - j, FELL[6 if j == round(h) - 1 and x % 5 != 2 else 5 if j == round(h) - 1 else 4 if (x + j) % 6 else 3])
    bx, by = ((9, 2), (22, 2), (14, 2), (27, 3))[f]
    for i, j in ((0, 0), (1, 0), (0, -1), (1, -1)):
        a.set(bx + i, by + j, FELL[7 if (i, j) == (0, -1) else 5])
    return a


def flame(f):
    a = Art(16, 22)
    t = f / 6 * math.tau
    for y in range(22):
        v = (21 - y) / 21                                    # 0 at the floor, 1 at its tip
        sway = 2.2 * v * math.sin(t + v * 4.2)
        for x in range(16):
            half = 5.6 * (1 - v) ** 0.75 * (0.82 + 0.18 * math.sin(t * 2 + y * 0.9 + x))
            d = abs(x + 0.5 - 8 - sway)
            if d > half:
                continue
            q = d / max(0.4, half) + v * 0.55
            a.set(x, y, FELL[7] if q < 0.28 else FELL[6] if q < 0.55 else FELL[5] if q < 0.82 else FELL[4] if q < 1.12 else FELL[3])
    sx, sy = 8 + round(4 * math.sin(t * 1.0 + 1)), 2 + (f * 3) % 7
    a.set(sx, sy, FELL[5])
    return a


def orb(f):
    a = Art(18, 18)
    for y in range(18):
        for x in range(18):
            dx, dy = x + 0.5 - 9, y + 0.5 - 9
            d = math.hypot(dx, dy)
            if d < 5.2:
                k = -0.6 * dx / 5 - 0.8 * dy / 5
                a.set(x, y, IVORY[5] if d < 1.7 else FELL[7] if d < 2.8 or k > 0.62 else FELL[6] if d < 3.8 else FELL[5] if d < 4.6 else FELL[4])
    for k in range(3):                                       # electrons on their rounds
        tilt = math.radians(60 * k + 20)
        for s in range(60):
            u = s / 60 * math.tau
            x, y = 7.8 * math.cos(u), 2.6 * math.sin(u)
            px, py = math.floor(9 + x * math.cos(tilt) - y * math.sin(tilt)), math.floor(9 + x * math.sin(tilt) + y * math.cos(tilt))
            if math.sin(u) > 0 or (px, py) not in a.px:
                a.set(px, py, FELL[3])
        u = (f / 6 + k / 3) * math.tau
        x, y = 7.8 * math.cos(u), 2.6 * math.sin(u)
        a.set(math.floor(9 + x * math.cos(tilt) - y * math.sin(tilt)), math.floor(9 + x * math.sin(tilt) + y * math.cos(tilt)), FELL[7])
    return a


def stomp(f):
    """A crest of torn plating with the light under it, leaning the way it goes (left)."""
    a = Art(28, 24)
    for x in range(28):
        u = x / 27
        crest = (20 * math.exp(-((u - 0.30) / 0.20) ** 2) + 9 * math.exp(-((u - 0.68) / 0.18) ** 2)) * (0.82 + 0.18 * math.sin(f * 1.26 + x * 0.9)) + 1.5
        for y in range(24):
            h = 23 - y
            if h > crest:
                continue
            q = h / max(1.0, crest)
            slab = noise(x // 3 + f, h // 4, 6)
            if q > 0.80 and slab > 0.30:
                a.set(x, y, STEEL[5 if slab > 0.7 else 3])
            else:
                a.set(x, y, FELL[7 if q < 0.18 and 5 < x < 14 else 6 if q < 0.35 else 5 if q < 0.6 else 4 if q < 0.8 else 3])
    for k in range(5):                                       # bits of floor thrown up
        x, y = 4 + (k * 6 + f * 3) % 22, 2 + (k * 5 + f * 4) % 12
        a.set(x, y, STEEL[6])
        a.set(x + 1, y, STEEL[3])
        a.set(x, y + 1, STEEL[2])
    return a


def chunk(k):
    a = Art(18, 18)
    r = (7.6, 6.6, 7.0)[k]
    for y in range(18):
        for x in range(18):
            dx, dy = x + 0.5 - 9, y + 0.5 - 9
            an = math.atan2(dy, dx)
            edge = r * (0.86 + 0.16 * math.cos(an * (4 + k) + k * 1.7) + 0.05 * math.cos(an * 9 + k))
            if math.hypot(dx, dy) < edge:
                q = (-0.55 * dx - 0.83 * dy) / r
                a.set(x, y, JADE[4 if q > 0.5 else 3 if q > -0.05 else 2 if q > -0.55 else 1])
    a.outline(JADE[0])
    for i in range(7):                                       # a bar of its iron, a crack
        a.set(6 + i, 12 - i // 2 + k, JADE[1])
    for i in range(4):
        a.set(12 + i, 4 - i // 2 + k, STEEL[5 if i % 2 else 3])
    return a


def mark(f):
    a = Art(52, 9)
    t = f / 4
    for s in range(220):
        u = s / 220 * math.tau
        for r, c in ((1.0, 6), (0.88, 4), (0.62 - 0.12 * t, 5 if s % 22 < 12 else None)):
            if c is None:
                continue
            a.set(math.floor(26 + 25 * r * math.cos(u)), math.floor(4.5 + 4 * r * math.sin(u)), FELL[c])
    for k in range(4):                                       # arrows that close in
        x = 4 + k * 2 + f * 2
        a.set(x, 4, FELL[7])
        a.set(51 - x, 4, FELL[7])
    return a


def shutter():
    a = Art(48, 10)
    for y in range(10):
        for x in range(48):
            k = (x + y) % 12
            a.set(x, y, GILT[(7 if y < 5 else 5)] if k < 6 else STEEL[1 if y < 5 else 0])
    for x in range(48):
        a.set(x, 0, STEEL[7])
        a.set(x, 1, STEEL[4])
        a.set(x, 8, STEEL[3])
        a.set(x, 9, STEEL[0])
    for y in range(10):
        for x, c in ((47, 0), (46, 5), (45, 3), (0, 1)):
            a.set(x, y, STEEL[c])
    return a


def icon():
    """Its head for the map, from its own rig, cut close."""
    from make_salamancer_art import Plane, gills, head
    p = Plane()
    gills(p, (0, 0), 0.05, 0.1, False)
    head(p, (0, 0), 0.05, 0.35, 0.6)
    gills(p, (0, 0), 0.05, 0.0, True)
    xs, ys = [q[0] for q in p.px], [q[1] for q in p.px]
    im = Image.new("RGBA", (max(xs) - min(xs) + 1, max(ys) - min(ys) + 1))
    for (x, y), c in p.px.items():
        im.putpixel((x - min(xs), y - min(ys)), tuple(c) + (255,))
    out = Image.new("RGBA", (im.width // 2 + 2, im.height // 2 + 2))      # half as large, each pixel the commonest of the four it was, outlined again
    for y in range(im.height // 2):
        for x in range(im.width // 2):
            four = [im.getpixel((x * 2 + i, y * 2 + j)) for i in (0, 1) for j in (0, 1)]
            full = [c for c in four if c[3]]
            if len(full) >= 2:
                bright = [c for c in full if c[:3] in (tuple(FELL[7]), tuple(FELL[6]), tuple(IVORY[5]))]
                out.putpixel((x + 1, y + 1), bright[0] if bright else max(full, key=full.count))
    solid = {(x, y) for y in range(out.height) for x in range(out.width) if out.getpixel((x, y))[3]}
    for x, y in solid:
        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + i, y + j) not in solid and 0 <= x + i < out.width and 0 <= y + j < out.height:
                out.putpixel((x + i, y + j), tuple(STEEL[0]) + (255,))
    return out


def strip(arts):
    im = Image.new("RGBA", (arts[0].w, (arts[0].h + 1) * len(arts)))
    for k, a in enumerate(arts):
        im.paste(a.image(), (0, k * (a.h + 1)))
    return im


SHEETS = {
    "AtomicBreath": lambda: [beam(f) for f in range(8)], "AtomicBreath_Muzzle": lambda: [blaze(34, 34, 17, 17, 16.5, 16.5, f, 5, 1.0) for f in range(4)],
    "AtomicBreath_Burst": lambda: [blaze(48, 48, 24, 24, 23.5, 23.5, f, 7, 2.0, 0.28) for f in range(5)], "SludgeGlob": lambda: [glob(f) for f in range(4)],
    "SludgePuddle": lambda: [puddle(f) for f in range(4)], "Fallout": lambda: [flame(f) for f in range(6)], "FissionOrb": lambda: [orb(f) for f in range(6)], "StompWave": lambda: [stomp(f) for f in range(5)],
    "CeilingChunk": lambda: [chunk(k) for k in range(3)], "LandingMark": lambda: [mark(f) for f in range(4)]}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    if a.preview:
        im = Image.new("RGBA", (330, 200), (30, 34, 42, 255))
        x = 4
        for name, fn in SHEETS.items():
            arts = fn()
            for k, q in enumerate(arts[:4] if name != "AtomicBreath" else arts[:3]):
                im.alpha_composite(q.image(), (x, 4 + k * (q.h + 1)))
                if name == "AtomicBreath":
                    im.alpha_composite(q.image(), (x + 32, 4 + k * (q.h + 1)))
            x += arts[0].w + 4 + (32 if name == "AtomicBreath" else 0)
        im.alpha_composite(shutter().image(), (4, 150))
        im.alpha_composite(icon(), (70, 150))
        im.resize((im.width * 5, im.height * 5), Image.NEAREST).save(a.preview)
        sys.exit()
    for name, fn in SHEETS.items():
        export(strip(fn()), OUT + name + ".png")
    export(shutter().image(), "Content/DisposalFacility/Boss/HatchShutter.png")
    export(icon(), "Content/DisposalFacility/Boss/Salamancer_Head_Boss.png")
