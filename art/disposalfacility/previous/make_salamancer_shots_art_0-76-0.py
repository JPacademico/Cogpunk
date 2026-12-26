"""Source for what the Salamancer throws, spits and breathes, and its small pictures (D4, 0.75.0). Run from the repo root:

    python -P art/disposalfacility/make_salamancer_shots_art.py [--preview FILE]

All in the Fellfire ramp over the hall's lead and concrete, 1x, exported 2x, frames under each other with a 1 px gutter:
    AtomicBreath.png          8 frames of a piece of the beam, 32 along x 38 across (they join end to end); twice as thick since 0.76.0
    AtomicBreath_Muzzle.png   4 of the fire at its mouth; AtomicBreath_Burst.png  5 of where it strikes (its middle is the point)
    GroundPuff.png, GroundPuffSmall.png  8 frames of the dust her weight throws up: a landing, a footfall
    FloorCrack.png            5 of the floor split where she came down, cooling; RoarWave.png  5 of the air her roar pushes before it (going left)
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
    """A river of light: a white heart that swells and pinches, bands that run along it, two strands wound round it, tongues torn off its edges."""
    a = Art(32, 38)
    run = f * 4
    for x in range(32):
        swell = 1.1 * wave(x + run, 32, 2, 0.4) + 0.6 * wave(x - run * 2, 32, 3, 2.0)
        half, core = 11.4 + swell, 5.2 + 0.9 * wave(x + run * 2, 32, 3, 1.1)
        lean = 1.0 * wave(x + run, 32, 1, 2.6)
        coil = [12.2 * math.sin((x - run * 2) / 32 * math.tau + k * math.pi) for k in (0, 1)]
        front = [math.cos((x - run * 2) / 32 * math.tau + k * math.pi) > 0 for k in (0, 1)]
        for y in range(38):
            v = y + 0.5 - 19 - lean
            d = abs(v)
            c = None
            if d < core * 0.72:
                c = IVORY[5]
            elif d < core:
                c = FELL[7] if (x + run) % 7 else IVORY[5]
            elif d < half * 0.68:
                c = FELL[7 if (x + run + y * 2) % 11 < 3 else 6]
            elif d < half * 0.88:
                c = FELL[6 if (x + run * 2 + y) % 9 < 4 else 5]
            elif d < half:
                c = FELL[4 if (x + run - y) % 7 else 5]
            elif d < half + 2.2 and noise((x + run) % 32 // 3, y, 4) > 0.46:
                c = FELL[3]
            elif d < half + 5.0 and noise((x + run * 2) % 32 // 4, y // 2, 9) > 0.80:
                c = FELL[4 if d < half + 3.2 else 3]
            for k in (0, 1):                                  # the strands: over it on their way up, behind it on their way down
                near = abs(v - coil[k])
                if near < 1.3 and (front[k] or c is None):
                    c = FELL[7] if near < 0.6 else FELL[5]
            if c is not None:
                a.set(x, y, c)
    return a


def dust(f, w, h, seed):
    """What a great weight throws up along the floor: two low rolls of it tumbling out from the middle, thinning (its foot is the picture's)."""
    a = Art(w, h)
    t = (f + 0.6) / 8
    out = 1 - (1 - t) ** 2.4
    puffs = []
    for side in (-1, 1):
        for k in range(6):
            u = (k + 0.6 * noise(k, 1, seed)) / 6
            r = h * (0.15 + 0.17 * noise(k, 2, seed + side)) * (0.75 + 0.75 * t) * (1.15 - 0.45 * u)
            x = w / 2 + side * (w * 0.5 - r - 1) * out * (0.30 + 0.70 * (1 - u) if k % 2 else 0.45 + 0.55 * u)
            y = h - r * 0.75 - h * 0.34 * (0.3 + 0.7 * noise(k, 3, seed)) * math.sin(math.pi * min(1.0, t * 0.9))
            puffs.append((y, x, r, k))
    for y0, x0, r, k in sorted(puffs):                        # the low ones in front
        for y in range(max(0, int(y0 - r) - 1), h):
            for x in range(max(0, int(x0 - r) - 1), min(w, int(x0 + r) + 2)):
                dx, dy = (x + 0.5 - x0) / r, (y + 0.5 - y0) / r
                d = math.hypot(dx, dy) + 0.16 * math.sin(math.atan2(dy, dx) * 5 + k)
                gone = max(0.0, t - 0.42) / 0.58
                if d > 1 or noise(x // 2, y // 2, seed + k) < gone * 1.15 - 0.10 * (1 - d):
                    continue
                lit = -0.55 * dx - 0.83 * dy
                a.set(x, y, STEEL[6 if lit > 0.60 else 5 if lit > 0.12 else 4 if lit > -0.45 else 3])
    for k in range(12):                                       # grit thrown over it
        ang = math.pi * (0.10 + 0.80 * noise(k, 1, seed))
        reach = (0.35 + 0.65 * noise(k, 2, seed)) * out
        x, y = w / 2 + math.cos(ang) * w * 0.46 * reach, h - 2 - math.sin(ang) * h * 1.25 * reach + h * 0.95 * t * t
        if 0 <= y < h - 1 and 0 <= x < w - 1 and f < 7:
            a.set(int(x), int(y), JADE[4])
            a.set(int(x) + 1, int(y), JADE[2])
    return a


def split(f):
    """The floor where she came down: cracks out from under her, light in them, going out."""
    a = Art(96, 9)
    glow = (7, 6, 5, 4, 2)[f]
    for side in (-1, 1):
        for k in range(4):
            x, y = 48.0 + side * (3 + k * 5), 1.0 + k % 2
            n = 40 - k * 9
            for i in range(n):
                x += side * 1.0
                y += (0.55 if noise(i // 3, k + (side > 0) * 9, 8) > 0.5 else -0.45)
                y = min(7.5, max(0.5, y))
                t = i / n
                c = max(1, glow - int(3.4 * t))
                px, py = int(x), int(y)
                a.set(px, py, FELL[c])
                if t < 0.45:
                    a.set(px, py + 1, FELL[max(1, c - 2)])
                if (px, py - 1) not in a.px:
                    a.set(px, py - 1, JADE[0])
    for x in range(40, 57):                                   # crushed under her
        a.set(x, 0, FELL[max(1, glow - 1)] if noise(x, 1, 3) > 0.4 else JADE[0])
        a.set(x, 1, FELL[max(1, glow - 2)] if noise(x, 2, 3) > 0.5 else JADE[1])
    return a


def roar(f):
    """The air her roar pushes before it: broken arcs, wider and thinner as they go; her mouth is at the picture's right, in the middle."""
    a = Art(46, 78)
    for k in range(3):
        r = 13 + f * 5.6 + k * 6.4
        thick = 2.4 - 0.34 * f - 0.4 * k
        c = 6 - f // 2 - k
        if thick < 0.5 or c < 2:
            continue
        for s in range(720):
            an = math.pi + (s / 720 - 0.5) * 1.75
            w = noise(int(an * 9), k + f, 7)
            if w < 0.16 + 0.05 * f:
                continue
            for j in range(int(thick * 2) + 1):
                x, y = 46 + (r - j / 2) * math.cos(an) * 1.0, 39 + (r - j / 2) * math.sin(an) * 1.02
                if 0 <= x < 46 and 0 <= y < 78:
                    a.set(int(x), int(y), FELL[max(2, c - (1 if j else 0))])
    return a


def blaze(w, h, cx, cy, rx, ry, f, spikes, seed, hot=0.35):
    """A burst: rays of every length out of a white heart, thrown afresh each frame, and bits of light beyond them."""
    a = Art(w, h)
    rays = []
    for k in range(spikes):
        an = (k + 0.8 * (noise(k, f, int(seed * 10)) - 0.5)) / spikes * math.tau + f * 0.4
        rays.append((an, 0.52 + 0.48 * noise(k, f + 20, int(seed * 10)) ** 0.7, 0.10 + 0.09 * noise(k, f + 40, int(seed * 10))))
    for y in range(h):
        for x in range(w):
            dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            d, an = math.hypot(dx, dy), math.atan2(dy, dx)
            body = 0.40 + 0.05 * math.sin(an * 5 + f * 2.1 + seed)
            q = d / body
            for ra, long, wide in rays:                       # a ray: wide at the heart, a point at its end
                off = abs((an - ra + math.pi) % math.tau - math.pi) * d
                room = wide * (1 - d / long) * 0.9
                if d < long and off < room:
                    q = min(q, 0.35 + 0.75 * max(off / max(0.01, room), d / long))
            if q > 1:
                continue
            a.set(x, y, IVORY[5] if q < hot else FELL[7] if q < hot + 0.16 else FELL[6] if q < 0.68 else FELL[5] if q < 0.84 else FELL[4] if q < 0.95 else FELL[3])
    for k in range(spikes):
        ra, long, _ = rays[k]
        x, y = int(cx + math.cos(ra) * rx * min(0.98, long + 0.12)), int(cy + math.sin(ra) * ry * min(0.98, long + 0.12))
        if long < 0.86 and (x, y) not in a.px:
            a.set(x, y, FELL[5])
            a.set(x + 1, y, FELL[4])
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


ICON = (
    ".................00.......",
    "............00..0hi0......",
    "...........0hi00ghi0......",
    "...........0ghh0ghh0.000..",
    "......000000ghhgghg00hii0.",
    "...00054440.0ghgggh0ghhi0.",
    "..055444430040ggggg0gghh0.",
    ".05443334430040gggggghh0..",
    "05433330ee3440ggggggh00...",
    "0533330eee00340gggg000000.",
    "043333330003330gghhhhhhii0",
    "04m333333333330gggghhhhh0.",
    "0ptmptmpt333330.0gggggg0..",
    ".0t0.t00tm33330..000000...",
    ".0t0.0t0.0m3320...........",
    "0m0t0t0t0mm320............",
    "0nmtmtmtmm220.............",
    ".0nnnnnmm200..............",
    "..000000000...............")


def icon():
    """Her head for the map, typed by hand: at this size only what matters of it, brow, eye, fangs and mane."""
    from salamancer_model import HIDE, PALE
    key = {"0": HIDE[0], "2": HIDE[4], "3": HIDE[5], "4": HIDE[7], "5": HIDE[8], "m": PALE[2], "n": PALE[1], "p": PALE[3], "t": IVORY[5], "e": FELL[7], "g": FELL[2], "h": FELL[4], "i": FELL[6]}
    out = Image.new("RGBA", (max(len(q) for q in ICON), len(ICON)))
    for y, row in enumerate(ICON):
        for x, ch in enumerate(row):
            if ch in key:
                out.putpixel((x, y), tuple(key[ch]) + (255,))
    return out


def strip(arts):
    im = Image.new("RGBA", (arts[0].w, (arts[0].h + 1) * len(arts)))
    for k, a in enumerate(arts):
        im.paste(a.image(), (0, k * (a.h + 1)))
    return im


SHEETS = {
    "AtomicBreath": lambda: [beam(f) for f in range(8)], "AtomicBreath_Muzzle": lambda: [blaze(48, 48, 24, 24, 23.5, 23.5, f, 13, 1.0) for f in range(4)],
    "AtomicBreath_Burst": lambda: [blaze(64, 64, 32, 32, 31.5, 31.5, f, 17, 2.0, 0.34) for f in range(5)], "GroundPuff": lambda: [dust(f, 104, 30, 5) for f in range(8)],
    "GroundPuffSmall": lambda: [dust(f, 46, 14, 8) for f in range(8)], "FloorCrack": lambda: [split(f) for f in range(5)], "RoarWave": lambda: [roar(f) for f in range(5)], "SludgeGlob": lambda: [glob(f) for f in range(4)],
    "SludgePuddle": lambda: [puddle(f) for f in range(4)], "Fallout": lambda: [flame(f) for f in range(6)], "FissionOrb": lambda: [orb(f) for f in range(6)], "StompWave": lambda: [stomp(f) for f in range(5)],
    "CeilingChunk": lambda: [chunk(k) for k in range(3)], "LandingMark": lambda: [mark(f) for f in range(4)]}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    if a.preview:
        im = Image.new("RGBA", (620, 330), (30, 34, 42, 255))
        x = 4
        for name, fn in SHEETS.items():
            arts = fn()
            for k, q in enumerate(arts[:8] if "Puff" in name else arts[:4] if name != "AtomicBreath" else arts[:3]):
                im.alpha_composite(q.image(), (x, 4 + k * (q.h + 1)))
                if name == "AtomicBreath":
                    im.alpha_composite(q.image(), (x + 32, 4 + k * (q.h + 1)))
            x += arts[0].w + 4 + (32 if name == "AtomicBreath" else 0)
        im.alpha_composite(shutter().image(), (4, 300))
        im.alpha_composite(icon(), (70, 290))
        im.resize((im.width * 3, im.height * 3), Image.NEAREST).save(a.preview)
        sys.exit()
    for name, fn in SHEETS.items():
        export(strip(fn()), OUT + name + ".png")
    export(shutter().image(), "Content/DisposalFacility/Boss/HatchShutter.png")
    export(icon(), "Content/DisposalFacility/Boss/Salamancer_Head_Boss.png")
