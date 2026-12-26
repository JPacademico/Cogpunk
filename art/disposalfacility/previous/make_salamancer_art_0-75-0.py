"""Source for the Salamancer, the Failed Experiment (D4, 0.75.0, user: "the boss on the main arena called "Salamancer, the failed experiment" a godzilla
inspired irradiated salamander"). Run from the repo root:

    python -P art/disposalfacility/make_salamancer_art.py [--preview FILE [--frames a,b,c]]

A fire salamander that never stopped growing: black hide with patches that burn green, up on two legs like the king of its kind, jagged plates down its
back that light one after another when it draws breath, pink gills, a keeper's collar it has outgrown and torn hoses in its back. Every part is a round
one with its own light, bands and patches (its marks keep their place on it: D4 rule 17), posed by bones; three planes (far limbs, body, near limbs).
Facing left, y down, the origin on the ground under its hips. Everything at 1x, exported 2x.

    Salamancer_Far/_Body/_Near/_Glow.png   grid sheets of one cell size, the poses in SEQUENCES' order
    SalamancerRigData.cs                   the cell, the origin, each sequence's first frame and length, the mouth's place and angle in every frame
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
sys.path.insert(0, HERE)
from partkit import bend, smooth  # noqa: E402
from rig import RAMP  # noqa: E402
from make_facility_blocks_art import noise  # noqa: E402

HIDE = RAMP["emperor"]                                       # glossy black, a teal sheen
PALE = RAMP["belly"]
FELL, BLOOM, STEEL, GILT, COPPER, IVORY = (RAMP[k] for k in ("fellfire", "bloom", "steel", "gilt", "copper", "ivory"))
LIGHT = (-0.50, -0.72, 0.48)
OUT = "Content/DisposalFacility/Boss/"


class Plane:
    """Pixels of one plane, and which of them glow."""

    def __init__(self, dark=0):
        self.px, self.glow, self.dark = {}, {}, dark
        self.core = set()                                    # its flesh, plates and gills left out: what can be hit

    def put(self, x, y, c, glow=False):
        q = (int(x), int(y))
        self.px[q] = tuple(c)
        if glow:
            self.glow[q] = tuple(c)
        else:
            self.glow.pop(q, None)


def tone(ramp, k, dark=0):
    return ramp[max(0, min(len(ramp) - 1, int(k) - dark))]


def spline(pts, n):
    """A smooth line through the points, n steps; each point (x, y, r)."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    seg = len(pts) - 1
    for i in range(n + 1):
        t = i / n * seg
        k = min(seg - 1, int(t))
        t -= k
        a, b, c, d = p[k], p[k + 1], p[k + 2], p[k + 3]
        out.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in range(len(b))))
    return out


BAYER = ((0.0, 0.5), (0.75, 0.25))


def flesh(pl, pts, skin, steps=26, outline=0, dither=True, caps=(True, True), rest=None):
    """A round part along a line: skin(s px along it, v across it -1..1, t 0..1) -> (ramp, lo, hi, add, glow) says what it is made of there; the light falls
    on its roundness, its dither moves with it (never over it), and a limb that swings has none: colours stay on the part (D4 rule 17)."""
    line = spline(pts, steps) if len(pts) > 2 else [tuple(a + (b - a) * i / steps for a, b in zip(pts[0], pts[1])) for i in range(steps + 1)]
    along, total = [0.0], 0.0
    for a, b in zip(line, line[1:]):
        total += math.hypot(b[0] - a[0], b[1] - a[1])
        along.append(total)
    best = {}
    ends = []                                                # past these planes nothing, where it has no round end
    for on, (p0, p1) in ((caps[0], (line[0], line[1])), (caps[1], (line[-1], line[-2]))):
        if not on:
            ends.append((p0[0], p0[1], p1[0] - p0[0], p1[1] - p0[1]))
    for k, (a, b) in enumerate(zip(line, line[1:])):
        ex, ey = b[0] - a[0], b[1] - a[1]
        length = math.hypot(ex, ey) or 1e-6
        ux, uy = ex / length, ey / length
        r = max(a[2], b[2])
        for y in range(math.floor(min(a[1], b[1]) - r) - 1, math.ceil(max(a[1], b[1]) + r) + 2):
            for x in range(math.floor(min(a[0], b[0]) - r) - 1, math.ceil(max(a[0], b[0]) + r) + 2):
                px, py = x + 0.5 - a[0], y + 0.5 - a[1]
                t = (px * ux + py * uy) / length
                if t < 0 and k > 0 or t > 1 and k < steps - 1:
                    t = max(0.0, min(1.0, t))
                elif t < 0 or t > 1:
                    if not caps[0 if t < 0 else 1]:
                        continue
                    t = max(0.0, min(1.0, t))
                rad = a[2] + (b[2] - a[2]) * t
                dx, dy = px - ex * t, py - ey * t
                d = math.hypot(dx, dy) / max(0.3, rad)
                if d > 1.0 or any((x + 0.5 - ox) * gx + (y + 0.5 - oy) * gy < 0 for ox, oy, gx, gy in ends):
                    continue
                if (x, y) not in best or d < best[(x, y)][0]:
                    v = (-uy * dx + ux * dy) / max(0.3, rad)     # across: + on its right side going along it
                    best[(x, y)] = (d, along[k] + length * t, v, (along[k] + length * t) / max(1e-6, total), dx / rad, dy / rad)
    ox, oy = round(pts[0][0]), round(pts[0][1])
    # a limb keeps the light it has at rest (`rest`: the way it points then), however it swings
    turn = 0.0 if rest is None else rest - math.atan2(pts[-1][1] - pts[0][1], pts[-1][0] - pts[0][0])
    tc, ts = math.cos(turn), math.sin(turn)
    for (x, y), (d, s, v, t, nx, ny) in best.items():
        ramp, lo, hi, add, glow = skin(s, v, t)
        nz = math.sqrt(max(0.0, 1.0 - min(1.0, d) ** 2))
        lit = (nx * tc - ny * ts) * LIGHT[0] + (nx * ts + ny * tc) * LIGHT[1] + nz * LIGHT[2]
        k = lo + (hi - lo) * max(0.0, min(1.0, 0.42 + 0.62 * lit))
        f = k - math.floor(k)
        k = math.floor(k) + (1 if f > (0.62 if dither else 0.5) or dither and f > 0.38 and BAYER[(y - oy) % 2][(x - ox) % 2] < 0.5 else 0) + add
        pl.put(x, y, tone(ramp, max(0 if glow else 1, k), 0 if glow else pl.dark), glow)
    pl.core.update(best)
    if outline is not None:
        for (x, y) in best:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (x + dx, y + dy)
                if q not in best:
                    pl.put(q[0], q[1], HIDE[1 if (dx < 0 or dy < 0) and not pl.dark else 0])
    return best


def patches(seed, size=6.0, share=0.40):
    """The fire salamander's marks: blobs in a part's own space (s along it, v across)."""
    def at(s, v, r):
        w = v * r
        n = 0.0
        for k, (a, b) in enumerate(((1.0, 1.0), (2.1, 0.5))):
            gx, gy = s * a / size + seed * 3.7, w * a / size + seed * 1.3 + k * 11
            ix, iy = math.floor(gx), math.floor(gy)
            fx, fy = smooth(gx - ix), smooth(gy - iy)
            q = [noise(ix + i, iy + j, seed + k) for j in (0, 1) for i in (0, 1)]
            n += b * ((q[0] * (1 - fx) + q[1] * fx) * (1 - fy) + (q[2] * (1 - fx) + q[3] * fx) * fy)
        return n / 1.5 - (1 - share)
    return at


def hide(seed, radius, heat=0.0, pale=None, share=0.45, size=6.0, rings=0, side=1):
    """Its skin: glossy black, marks that burn, folds across it; `pale`: past this v its belly shows."""
    marks = patches(seed, size, share)

    def skin(s, v, t):
        r = radius(t) if callable(radius) else radius
        if pale is not None and v * side > pale:
            fold = int(s) % 6 == 0
            return PALE, 0.6, 4.2, -1 if fold else 0, False
        m = marks(s, v, r)
        edge = pale is not None and v * side > pale - 0.16
        if m > 0.0 and not edge:
            deep = m > 0.07
            if deep and heat > 0.05:
                return FELL, 3.2 + 1.6 * heat, 6.0 + 1.2 * heat, 0, True
            return FELL, 1.2 if not deep else 2.2, 3.6 if not deep else 5.4, 0, deep
        add = 0
        if rings and int(s) % rings == 0:
            add = -1
        elif noise(int(s) // 2, int((v + 1) * r) // 2, seed) > 0.86:
            add = 1                                          # a wart that catches the light
        return HIDE, 0.8, 6.7, add, False
    return skin


def plate(pl, base, angle, height, wide, lit):
    """One of the plates on its back: a jagged leaf of horn, its foot at `base`, leaning `angle`; `lit` 0 dark to 1 burning from the foot up."""
    ca, sa = math.cos(angle), math.sin(angle)
    shape = ((-0.52, 0.0), (-0.60, 0.26), (-0.40, 0.36), (-0.50, 0.60), (-0.22, 0.62), (-0.10, 1.0), (0.10, 0.70), (0.32, 0.72), (0.26, 0.44), (0.54, 0.40), (0.44, 0.12), (0.50, 0.0))
    poly = [(base[0] + (u * wide * -sa) + v * height * ca, base[1] + (u * wide * ca) + v * height * sa) for u, v in shape]
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    body = {}
    for y in range(math.floor(min(ys)) - 1, math.ceil(max(ys)) + 2):
        for x in range(math.floor(min(xs)) - 1, math.ceil(max(xs)) + 2):
            inside = 0
            for i in range(3):
                for j in range(3):
                    qx, qy, c = x + (i + 0.5) / 3, y + (j + 0.5) / 3, False
                    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
                        if (y1 > qy) != (y2 > qy) and qx < (x2 - x1) * (qy - y1) / (y2 - y1) + x1:
                            c = not c
                    inside += c
            if inside >= 5:
                dx, dy = x + 0.5 - base[0], y + 0.5 - base[1]
                body[(x, y)] = (dx * ca + dy * sa) / height, (-dx * sa + dy * ca) / wide
    for (x, y), (v, u) in body.items():
        vein = abs(u - 0.10 * math.sin(v * 9)) < 0.09 or abs(abs(u) - v * 0.5 + 0.1) < 0.05
        edge = any((x + a, y + b) not in body for a, b in ((-1, 0), (0, -1)))
        if lit <= 0.02 and v < 0.20 and vein:
            pl.put(x, y, FELL[4 if v < 0.1 else 3], True)
        elif lit > 0.02 and v < 0.10 + lit * 1.1:
            k = 7 if vein and lit > 0.5 else 6 if vein or v < lit * 0.45 else 5 if v < lit * 0.8 else 4
            pl.put(x, y, FELL[k - (1 if u > 0.25 else 0)], True)
        else:
            k = (6 if edge else 4 if u < 0.0 else 3) - (1 if vein else 0) + (1 if v > 0.7 else 0)
            pl.put(x, y, tone(HIDE, k + 1, pl.dark))
    for (x, y) in body:
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + a, y + b) not in body:
                pl.put(x + a, y + b, HIDE[0] if not (lit > 0.6 and body[(x, y)][0] > 0.3) else FELL[1])


def poly_part(pl, pts, fn, outline=HIDE[0]):
    """A flat-sided part from a polygon: fn(x, y) -> (colour, glow)."""
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    body = set()
    for y in range(math.floor(min(ys)) - 1, math.ceil(max(ys)) + 2):
        for x in range(math.floor(min(xs)) - 1, math.ceil(max(xs)) + 2):
            n = 0
            for i in range(3):
                for j in range(3):
                    qx, qy, c = x + (i + 0.5) / 3, y + (j + 0.5) / 3, False
                    for (x1, y1), (x2, y2) in zip(pts, list(pts[1:]) + [pts[0]]):
                        if (y1 > qy) != (y2 > qy) and qx < (x2 - x1) * (qy - y1) / (y2 - y1) + x1:
                            c = not c
                    n += c
            if n >= 5:
                body.add((x, y))
    for (x, y) in body:
        c, g = fn(x + 0.5, y + 0.5)
        pl.put(x, y, c, g)
    for (x, y) in body:
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + a, y + b) not in body:
                pl.put(x + a, y + b, outline)
    return body


# ---- the head: drawn along its own axis (snout at -x), turned by `angle` ----------------------------------------------------------------

class Turned:
    def __init__(self, at, angle):
        self.x, self.y, self.c, self.s = at[0], at[1], math.cos(angle), math.sin(angle)

    def __call__(self, x, y):
        return self.x + x * self.c - y * self.s, self.y + x * self.s + y * self.c


def head(pl, at, angle, jaw, heat, blink=False):
    """Broad and flat, a wide mouth full of small teeth, an eye that burns; `jaw` 0-1 open. Returns where its breath comes out and which way."""
    q = Turned(at, angle)
    low = Turned(q(3.0, 3.0), angle - 0.62 * jaw)               # the lower jaw hangs from its corner
    if jaw > 0.05:                                          # what is inside: its throat, lit when it has breath in it
        gape = [q(4, 1), q(-17, 1.5), low(-19, 0), low(0, 3)]
        poly_part(pl, gape, lambda x, y: ((FELL[6 if math.hypot(x - q(2, 3)[0], y - q(2, 3)[1]) < 9 + 8 * heat else 5], True) if heat > 0.25 else (BLOOM[1] if (int(x) + int(y)) % 3 else BLOOM[0], False)))
    # the lower jaw: pale beneath
    marks = patches(5, 5.0, 0.30)

    def under(s, v, t):
        if v < -0.20:
            return PALE, 0.8, 4.4, 0, False
        return HIDE, 1.0, 6.0, 0, False

    flesh(pl, [(*low(2, 2.0), 4.4), (*low(-9, 2.6), 3.6), (*low(-18.5, 1.2), 2.4)], under, steps=16)
    if jaw > 0.05:
        for k in range(6):                                   # its teeth
            x, y = low(-16.5 + k * 2.8, -0.9 - (0.5 if k % 2 else 0))
            pl.put(x, y, IVORY[4])
            if k % 2 == 0:
                pl.put(*low(-16.5 + k * 2.8, -1.9), IVORY[5])
    # the skull: flat on top, blunt at the snout
    skin = hide(6, 7.0, heat, share=0.34, size=5.0)
    flesh(pl, [(*q(9, -2.0), 8.0), (*q(1, -4.2), 7.4), (*q(-9, -2.4), 5.4), (*q(-18.5, -1.0), 3.4)], skin, steps=22)
    for k in range(18):                                      # the lip: a pale line from the corner to the snout, teeth under it
        a = k / 17
        x, y = q(4.0 - 24.4 * a, 3.4 - 1.6 * a * a)
        pl.put(x, y, PALE[3 if k % 5 else 2])
        if k % 3 == 1 and jaw > 0.05:
            pl.put(*q(4.0 - 24.4 * a, 4.6 - 1.6 * a * a), IVORY[5])
    x, y = q(-19.0, -2.6)
    pl.put(x, y, HIDE[0])                                    # a nostril
    ex, ey = q(-4.5, -6.2)                                    # the eye under its ridge
    for i, j, c in ((-3, 0, 0), (-2, -1, 0), (-1, -1, 0), (0, -1, 0), (1, -1, 0), (2, -1, 0), (3, 0, 0), (-2, 1, 0), (-1, 1, 0), (0, 1, 0), (1, 1, 0), (2, 1, 0)):
        pl.put(ex + i, ey + j, HIDE[c])
    for i, k in ((-2, 6), (-1, 7), (0, 0), (1, 6), (2, 5)):
        if blink:
            pl.put(ex + i, ey, HIDE[1])
        else:
            pl.put(ex + i, ey, FELL[k], k > 0)
    for i, j in ((-4, -1), (-3, -2), (-2, -3), (-1, -3), (0, -3), (1, -3), (2, -3), (3, -2), (4, -1)):
        px, py = q(-4.5 + i, -6.2 + j + 0.6)
        pl.put(px, py, HIDE[7 if i < 0 else 5])
    return q(-19, 2.2 + 3.0 * jaw), angle - 0.31 * jaw


def gills(pl, at, angle, sway, near):
    """Three feathered stalks behind the jaw."""
    q = Turned(at, angle)
    for k, (a, n) in enumerate(((-1.95, 13), (-1.45, 15), (-0.85, 13))):
        x, y = q(6 + k * 2.2, -4 + k * 2.6)
        a2 = angle + a + sway * (0.6 + 0.2 * k)
        for i in range(n):
            t = i / n
            a3 = a2 + 0.5 * t
            x += math.cos(a3) * 1.0
            y += math.sin(a3) * 1.0
            c = BLOOM[(3 if near else 2) + (1 if t > 0.5 else 0)]
            pl.put(x, y, c)
            pl.put(x + 1, y, BLOOM[2 if near else 1])
            if i > 3 and i % 2 == 0:                          # its feathers
                for side in (-1, 1):
                    fx, fy = x + math.cos(a3 + side * 1.2) * 2, y + math.sin(a3 + side * 1.2) * 2
                    pl.put(fx, fy, BLOOM[5 if side < 0 and near else 3 if near else 2])
                    pl.put(x + math.cos(a3 + side * 1.2), y + math.sin(a3 + side * 1.2), BLOOM[4 if near else 2])


# ---- limbs ---------------------------------------------------------------------------------------------------------------------------------------

def leg(pl, hip, foot, flat, seed, heat):
    knee, foot = bend(hip, (foot[0] + 2.5, foot[1] - 4.5), 17.0, 16.5, 1)
    skin = hide(seed, 7.0, heat, share=0.47, size=7.0)
    flesh(pl, [(*hip, 9.0), ((hip[0] + knee[0]) / 2 - 1.0, (hip[1] + knee[1]) / 2, 8.4), (*knee, 6.0)], skin, steps=16, dither=False, rest=2.05)
    flesh(pl, [(*knee, 6.4), ((knee[0] + foot[0]) / 2 + 1.0, (knee[1] + foot[1]) / 2, 5.6), (foot[0], foot[1] + 0.5, 4.8)], hide(seed + 1, 5.0, heat, share=0.40, rings=7), steps=14, dither=False, rest=1.35)
    x, y = foot
    flesh(pl, [(x + 2.5, y + 1.6, 3.2), (x - 5, y + 1.8, 3.2), (x - 9, y + 2.4 + flat, 2.4)], hide(seed + 2, 3.0, 0, share=0.2), steps=12)
    for k, tx in enumerate((-11.5, -7.5, -3.0)):                 # its toes
        pl.put(x + tx, y + 3 + flat, PALE[3])
        pl.put(x + tx - 1, y + 3 + flat, PALE[4])
        pl.put(x + tx - 1, y + 4 + flat, HIDE[0])
        pl.put(x + tx, y + 2 + flat, HIDE[4])
    return knee


def arm(pl, shoulder, hand, seed, heat, cuff=False, grip=0.0):
    elbow, hand = bend(shoulder, hand, 11.0, 11.0, -1)
    flesh(pl, [(*shoulder, 5.8), (*elbow, 4.2)], hide(seed, 5.0, heat, share=0.36), steps=12, dither=False, rest=1.9)
    flesh(pl, [(*elbow, 4.2), (*hand, 3.2)], hide(seed + 1, 3.6, heat, share=0.30, rings=6), steps=12, dither=False, rest=3.0)
    a = math.atan2(hand[1] - elbow[1], hand[0] - elbow[0])
    if cuff:                                                # the shackle it broke, and what is left of its chain
        mx, my = elbow[0] + (hand[0] - elbow[0]) * 0.62, elbow[1] + (hand[1] - elbow[1]) * 0.62
        flesh(pl, [(mx - math.cos(a) * 2.0, my - math.sin(a) * 2.0, 4.9), (mx + math.cos(a) * 2.0, my + math.sin(a) * 2.0, 4.6)], lambda s, v, t: (COPPER if noise(int(s), int(v * 4 + 9), 3) > 0.72 else STEEL, 0.4, 4.2, 0, False), steps=2, caps=(False, False))
        cx, cy = mx + 1, my + 5.5
        for k in range(4):
            for i, j, c in ((-1, 0, 6), (1, 0, 4), (0, -1, 7), (0, 1, 3)):
                pl.put(cx + i, cy + k * 3 + j, STEEL[c])
    for k in range(4):                                       # four long fingers, as a salamander has
        b = a - 0.75 + k * 0.45 + grip * (0.3 if k > 1 else -0.2)
        x, y = hand
        for i in range(8):
            b2 = b + grip * i * 0.12
            x += math.cos(b2)
            y += math.sin(b2)
            if i < 6:
                pl.put(x, y + 1, HIDE[1])
            pl.put(x, y, tone(HIDE, 7 if k < 2 else 5, pl.dark))
        pl.put(x, y, PALE[4])
        pl.put(x + math.cos(b), y + math.sin(b), PALE[2])


def collar(pl, at, angle):
    """The keeper's collar, too small for it now: cracked, its plate still on it."""
    q = Turned(at, angle)
    flesh(pl, [(*q(-1.0, -12.0), 2.8), (*q(1.2, 0), 3.8), (*q(-1.0, 12.0), 2.8)], lambda s, v, t: (COPPER if noise(int(s) // 2, int(v * 3 + 9), 5) > 0.76 else STEEL, 0.4, 5.2, -1 if int(s) % 7 == 0 else 0, False), steps=16, caps=(False, False))
    for i in range(-3, 4):
        for j in range(-3, 4):
            x, y = q(-1.2 + i * 0.7, 1 + j)
            pl.put(x, y, GILT[7 if i + j < 2 else 5] if abs(i) + abs(j) < 5 else STEEL[1])
    for i, j in ((-1, -1), (1, -1), (0, 1), (0, 0)):
        pl.put(*q(-1.2 + i * 0.9, 1 + j * 1.3), STEEL[0])
    for k in range(5):                                        # a torn cable from it
        pl.put(*q(2.5 + k, -11.5 - k * 1.2), COPPER[3 if k % 2 else 2])


# ---- the whole ----------------------------------------------------------------------------------------------------------------------------------

REST = dict(hip=(4.0, -32.0), chest=(-10.0, -53.0), neck=(-20.0, -64.0), head=0.06, jaw=0.0, near=(-6.0, 0.0), far=(9.0, 0.0), flat=(0, 0), hand=(-30.0, -42.0), hand2=(-27.0, -45.0), grip=0.4,
            tail=((22, -22), (40, -9), (60, -6), (78, -12)), lit=0.0, heat=0.0, sway=0.0, blink=False)


EMBER = 0.0                                                   # how far up every plate burns whatever the pose says: the meltdown's picture (render)


def pose(**kw):
    p = dict(REST)
    p.update(kw)
    far, body, near = Plane(2), Plane(), Plane()
    hip, chest, neck = p["hip"], p["chest"], p["neck"]
    heat = p["heat"]
    arm(far, (chest[0] - 5, chest[1] + 3), p["hand2"], 31, heat, grip=p["grip"])
    leg(far, (hip[0] + 3, hip[1] + 2), p["far"], p["flat"][1], 41, heat)
    # the back, from the tail's tip to the nape: where its plates stand
    tail = [(hip[0] + 5, hip[1] - 1)] + list(p["tail"])
    line = spline([(*q, 0.0) for q in reversed(tail)] + [(chest[0] + 7, chest[1] - 6, 0), (neck[0] + 9, neck[1] - 4, 0)], 60)
    where = []
    total = 0.0
    lengths = [0.0]
    for a, b in zip(line, line[1:]):
        total += math.hypot(b[0] - a[0], b[1] - a[1])
        lengths.append(total)
    sizes = (4, 6, 8, 10.5, 13.5, 17, 20, 21, 18, 13, 9)
    n = len(sizes)
    for k, size in enumerate(sizes):
        goal = total * (0.10 + 0.84 * k / (n - 1)) if k else total * 0.10
        i = max(1, next((j for j, v in enumerate(lengths) if v >= goal), len(line) - 1))
        a, b = line[max(0, i - 2)], line[min(len(line) - 1, i + 1)]
        f = (goal - lengths[i - 1]) / max(1e-6, lengths[i] - lengths[i - 1])
        here = (line[i - 1][0] + (line[i][0] - line[i - 1][0]) * f, line[i - 1][1] + (line[i][1] - line[i - 1][1]) * f)
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        u = k / (n - 1)                                      # the tail's end is thin, the back is thick
        thick = 1.5 + 9.5 * smooth(min(1.0, u * 1.7)) if u < 0.62 else 11.0 - 5.0 * (u - 0.62) / 0.38
        nx, ny = -math.sin(ang), math.cos(ang)                  # outwards: always the same side of it, from the tail to the nape
        # on whole pixels and eighths of a turn's eighth, so that a plate that sways keeps its shape
        where.append(((round(here[0] + nx * thick * 0.66), round(here[1] + ny * thick * 0.66)), round(math.atan2(ny, nx) / 0.2) * 0.2, size, p["lit"] * n - k))
    for spot, ang, size, order in where[::2]:                  # a second row, further off
        plate(body, (spot[0] - 2, spot[1] - 1), ang + 0.2, size * 0.82, size * 0.66, max(EMBER, min(1.0, order)) * 0.8)
    for spot, ang, size, order in where:
        plate(body, spot, ang, size, size * 0.86, max(EMBER, min(1.0, order)))
    r = [10.0, 8.0, 5.6, 3.4, 1.2]
    flesh(body, [(*q, rr) for q, rr in zip(tail, r)], hide(11, 6.0, heat, pale=0.42, share=0.40, rings=9), steps=34, dither=False)
    belly = hide(21, 12.0, heat, pale=None, share=0.42, size=7.5)
    low = (hip[0] - 1.0, hip[1] - 2)
    mid = ((hip[0] + chest[0]) / 2 - 2.5, (hip[1] + chest[1]) / 2)
    torso = [(*low, 13.0), (*mid, 14.0), (*chest, 11.6), (neck[0] + 3, neck[1] + 3, 8.4)]

    def trunk(s, v, t):
        front = v < -0.30 - 0.10 * math.sin(s * 0.3)           # going up it, its front is on the left
        if front:
            return PALE, 0.8, 4.8, -1 if int(s) % 6 == 0 else 0, False
        return belly(s, v, t)

    flesh(body, torso, trunk, steps=34)
    x, y = (hip[0] * 0.35 + chest[0] * 0.65) + 1, (hip[1] * 0.35 + chest[1] * 0.65)      # a scar with its stitches
    for k in range(10):
        body.put(x + k - 4, y + 3 + k * 0.5, HIDE[0])
        if k % 3 == 1:
            body.put(x + k - 4, y + 2 + k * 0.5, STEEL[6])
            body.put(x + k - 4, y + 4 + k * 0.5, STEEL[4])
    for k in range(3):                                       # ports in its back, a hose still in one
        px, py = chest[0] + 6 + k * 3.4, chest[1] + 3 + k * 5.0
        for i, j, c in ((0, 0, 0), (-1, 0, 6), (1, 0, 3), (0, -1, 7), (0, 1, 2)):
            body.put(px + i, py + j, STEEL[c])
    at = (neck[0] - 5, neck[1] - 2)
    gills(body, at, p["head"], p["sway"] * 0.7 + 0.12, False)
    collar(body, (neck[0] + 5, neck[1] + 5), math.atan2(chest[1] - neck[1], chest[0] - neck[0]))
    mouth, way = head(body, at, p["head"], p["jaw"], heat, p["blink"])
    gills(body, at, p["head"], p["sway"], True)
    leg(near, (hip[0] - 2, hip[1] + 2), p["near"], p["flat"][0], 57, heat)
    arm(near, (chest[0] - 3, chest[1] + 5), p["hand"], 61, heat, cuff=True, grip=p["grip"])
    return (far, body, near), mouth, way


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b)) if isinstance(a, tuple) else a + (b - a) * t


def mixed(p, q, t):
    """Between two poses."""
    out = {}
    for k in REST:
        a, b = p.get(k, REST[k]), q.get(k, REST[k])
        if k == "tail":
            out[k] = tuple(lerp(u, v, t) for u, v in zip(a, b))
        elif isinstance(a, bool):
            out[k] = b if t > 0.5 else a
        else:
            out[k] = lerp(a, b, t)
    return out


def moved(p, dx=0.0, dy=0.0):
    """The body moved, the feet where they are."""
    q = dict(REST)
    q.update(p)
    for k in ("hip", "chest", "neck", "hand", "hand2"):
        q[k] = (q[k][0] + dx, q[k][1] + dy)
    return q


# ---- the poses -------------------------------------------------------------------------------------------------------------------------------------

def idle(f):
    s, c = math.sin(f / 6 * math.tau), math.cos(f / 6 * math.tau)
    b = (0, 0, 1, 1, 1, 0)[f]
    return pose(chest=(-10, -53 + b), neck=(-20, -64 + b), hand=(-30, -42 + b), hand2=(-27, -45 + b), sway=0.10 * c, tail=((22, -22), (40, -9), (60, -6), (78, -12 - 2 * s)))


def walk(f):
    """A heavy stride: the weight goes over the planted foot, the tail swings against it."""
    t = f / 8 * math.tau
    feet, flat = [], []
    for ph in (0.0, math.pi):
        a = t + ph
        x = 9.5 * math.cos(a)
        up = max(0.0, math.sin(a)) * 7.0
        feet.append((x + 1.0, -up))
        flat.append(-1.5 if up > 2 else 0)
    b = 1 if abs(math.sin(t)) > 0.5 else 0
    s = math.sin(t)
    return pose(hip=(4, -32 + b), chest=(-12, -52 + b), neck=(-23, -61 + b), head=0.04 + 0.03 * s, near=feet[0], far=feet[1], flat=tuple(flat), hand=(-31 + 3 * s, -40 + b), hand2=(-29 - 3 * s, -43 + b),
                sway=0.12 * s, tail=((22, -22 + b), (40, -10 - 2 * s), (59, -8 + 2 * s), (77, -13 + 4 * s)))


BACK = dict(chest=(-5, -54), neck=(-13, -67), head=0.22, hand=(-24, -38), hand2=(-20, -41), tail=((23, -20), (41, -8), (60, -4), (79, -8)))
OUT_ = dict(hip=(2, -32), chest=(-15, -51), neck=(-28, -60), head=0.10, jaw=1.0, hand=(-34, -37), hand2=(-30, -36), grip=-0.6, tail=((23, -24), (41, -14), (60, -14), (77, -24)))


def roar(f):
    if f < 2:
        return pose(**mixed({}, BACK, (0.6, 1.0)[f]))
    p = dict(OUT_)
    p["head"] = (0.16, 0.10, 0.18, 0.12)[f - 2]
    p["heat"], p["sway"] = 0.5, (0.3, -0.2, 0.3, -0.2)[f - 2]
    return pose(**moved(p, (0, 1, 0, 1)[f - 2], 0))


def charge(f):
    """It draws breath: down and back, and its plates light one after another from the tail up."""
    t = f / 5
    p = mixed({}, dict(hip=(5, -29), chest=(-6, -50), neck=(-15, -61), head=-0.16, jaw=0.28, hand=(-26, -34), hand2=(-23, -37), tail=((24, -19), (42, -8), (61, -5), (80, -9))), smooth(0.35 + 0.65 * t))
    p["lit"], p["heat"], p["sway"] = 0.10 + 0.92 * t, 0.25 + 0.75 * t, -0.15 * t
    if f == 5:
        p["jaw"] = 0.5
    return pose(**p)


AIMS = (-0.22, 0.05, 0.34, 0.64, 0.95)                        # the breath's angles, up from level


def breath(f):
    k, shake = f // 2, f % 2
    a = AIMS[k]
    up = k / 4
    return pose(hip=(4, -31), chest=(-14 + 7 * up, -51 - 2 * up), neck=(-26 + 12 * up, -59 - 8 * up), head=a, jaw=1.0 if shake else 0.92, lit=1.0, heat=1.0, hand=(-33 + 6 * up, -36), hand2=(-29 + 6 * up, -38),
                grip=-0.5, near=(-9, 0), far=(11, 0), sway=0.25 if shake else 0.32, tail=((23, -22), (42, -10 - 2 * up), (61, -7), (79, -13 - 3 * shake)))


def spit(f):
    if f == 0:
        return pose(**mixed({}, dict(chest=(-5, -52), neck=(-12, -64), head=0.36, jaw=0.15, heat=0.6, hand=(-25, -39)), 1.0))
    if f == 1:
        return pose(hip=(3, -32), chest=(-14, -51), neck=(-27, -60), head=0.16, jaw=0.95, heat=0.8, hand=(-33, -39), hand2=(-29, -40), sway=0.35)
    return pose(chest=(-12, -52), neck=(-23, -62), head=0.10, jaw=0.35, heat=0.3)


# the tail goes round in front of it: up, over the ground towards us, out ahead, and home
SWEEPS = (dict(chest=(-8, -52), neck=(-18, -62), tail=((25, -26), (42, -22), (58, -30), (68, -46))),
          dict(hip=(5, -30), chest=(-6, -50), neck=(-15, -60), head=0.0, tail=((25, -27), (44, -30), (57, -44), (58, -62))),
          dict(hip=(5, -29), chest=(-5, -49), neck=(-13, -59), head=-0.06, lit=0.3, tail=((25, -27), (45, -32), (57, -48), (56, -68))))
FRONT = (((16, -16), (18, -5), (6, 0), (-6, -1)), ((10, -15), (-8, -5), (-34, -4), (-56, -9)), ((9, -15), (-16, -7), (-46, -7), (-74, -15)), ((12, -15), (2, -4), (-18, -1), (-34, -2)), ((18, -17), (24, -6), (18, 0), (6, 1)))


def sweep(f):
    if f < 3:
        return pose(**SWEEPS[f])
    if f == 8:
        return pose(tail=((23, -20), (39, -8), (54, -3), (66, -2)))
    front = FRONT[f - 3]
    lean = (0, 3, 4, 2, 0)[f - 3]
    planes, mouth, way = pose(hip=(4, -30), chest=(-8 + lean, -50), neck=(-17 + lean, -61), head=0.05, jaw=0.3, lit=0.3, tail=((14, -18), (12, -14), (9, -12), (6, -10)), near=(-4, 0), far=(10, 0))
    far, body, near = planes
    line = [(6.0, -31.0)] + list(front)
    whip = Plane()
    pts = spline([(*q, 0.0) for q in line], 40)
    for k, size in enumerate((11, 13, 12, 10, 8, 5)):            # its plates, up off it as it lies over the ground
        i = 8 + k * 6
        (ax, ay, _), (bx, by, _) = pts[i - 1], pts[min(40, i + 1)]
        ang = math.atan2(by - ay, bx - ax)
        nx, ny = math.sin(ang), -math.cos(ang)
        if ny > 0:
            nx, ny = -nx, -ny
        r = 7.0 - k * 1.1
        plate(whip, (pts[i][0] + nx * r * 0.6, pts[i][1] + ny * r * 0.6), math.atan2(ny, nx), size, size * 0.86, 0.5)
    flesh(whip, [(*q, r) for q, r in zip(line, (9.5, 8.4, 6.2, 4.0, 1.4))], hide(11, 6.0, 0.4, pale=0.45, share=0.40, rings=9, side=-1), steps=34)
    near.px.update(whip.px)
    for q in whip.px:
        near.glow.pop(q, None)
    near.glow.update(whip.glow)
    near.core.update(whip.core)
    return planes, mouth, way


def crouch(f):
    d = (4, 8, 10)[f]
    return pose(hip=(5, -32 + d), chest=(-9, -52 + d * 1.2), neck=(-20, -62 + d * 1.25), head=0.10, hand=(-28, -34 + d), hand2=(-24, -36 + d), near=(-8, 0), far=(11, 0), lit=0.2, tail=((24, -20 + d * 0.6), (42, -9), (60, -5), (78, -8 - f * 3)))


def leap(f):
    """Off the ground: rising, at the top, coming down feet first. Its origin stays under its hips, where its feet were."""
    if f == 0:
        return pose(chest=(-12, -56), neck=(-23, -67), head=0.30, near=(4, 2), far=(16, 0), hand=(-32, -46), hand2=(-28, -48), jaw=0.3, tail=((21, -18), (33, -4), (44, 8), (52, 18)))
    if f == 1:
        return pose(chest=(-13, -53), neck=(-25, -62), head=0.05, near=(-8, -8), far=(8, -10), hand=(-34, -44), hand2=(-30, -46), jaw=0.5, tail=((23, -24), (41, -20), (58, -20), (74, -28)))
    return pose(chest=(-10, -55), neck=(-21, -65), head=-0.12, near=(-9, 0), far=(9, 2), hand=(-31, -52), hand2=(-26, -54), jaw=0.8, tail=((22, -32), (36, -42), (48, -56), (56, -72)))


def land(f):
    d = (11, 7, 3)[f]
    return pose(hip=(4, -32 + d), chest=(-13, -51 + d * 1.2), neck=(-26, -58 + d * 1.2), head=(-0.10, 0.0, 0.05)[f], jaw=(0.7, 0.4, 0.1)[f], near=(-11, 0), far=(13, 0), hand=(-33, -28 + d * 0.4), hand2=(-28, -31 + d * 0.4),
                tail=((24, -20 + d), (42, -12 + (0, 4, 4)[f]), (60, -16 + 5 * f), (76, -30 + 9 * f)))


def swim(f):
    """What shows of it as it goes through the sludge: the plates, the crown of the head, the tail's tip. The surface is the ground line."""
    s = math.sin(f / 4 * math.tau)
    return pose(hip=(14, 6 + s), chest=(-14, 4 - s), neck=(-30, 2 - s), head=0.0, near=(8, 34), far=(20, 34), hand=(-26, 24), hand2=(-22, 24), lit=0.35, heat=0.4, tail=((32, 8), (48, 5 - 2 * s), (62, 3 + 2 * s), (76, -5 + 3 * s)))


def stagger(f):
    return pose(**mixed({}, dict(hip=(7, -30), chest=(-1, -51), neck=(-8, -64), head=0.42, jaw=0.6, hand=(-22, -50), hand2=(-16, -52), grip=-0.6, near=(-5, 0), far=(12, 0), tail=((25, -18), (42, -7), (60, -5), (76, -14))), (0.6, 1.0, 0.5)[f]))


KNEEL = dict(hip=(6, -20), chest=(-12, -38), neck=(-24, -44), head=-0.20, near=(-8, 0), far=(14, 0), hand=(-32, -4), hand2=(-27, -6), jaw=0.2, tail=((26, -12), (44, -7), (62, -4), (80, -4)))
CRY = dict(hip=(6, -21), chest=(-4, -42), neck=(-10, -54), head=1.05, jaw=1.0, near=(-8, 0), far=(14, 0), hand=(-26, -24), hand2=(-18, -26), grip=-0.8, tail=((26, -12), (44, -7), (62, -4), (80, -4)))


def dying(f):
    """It totters, its plates flare and go out; down on its knees; one last cry at the ceiling with everything it has; then it runs away to sludge."""
    if f < 3:
        p = mixed({}, dict(hip=(7, -30), chest=(0, -51), neck=(-7, -63), head=0.35, jaw=0.7, hand=(-22, -40), hand2=(-16, -42)), (0.5, 1.0, 0.7)[f])
        p["lit"], p["heat"] = (1.0, 0.0, 0.7)[f], (1.0, 0.2, 0.8)[f]
        return pose(**p)
    if f < 5:
        p = mixed({}, KNEEL, (0.6, 1.0)[f - 3])
        p["lit"], p["heat"] = (0.0, 0.5)[f - 3], (0.3, 0.7)[f - 3]
        return pose(**p)
    if f < 9:
        p = mixed(KNEEL, CRY, (0.5, 1.0, 1.0, 1.0)[f - 5])
        p["lit"], p["heat"], p["sway"] = 1.0, 1.0, (0, 0.3, -0.2, 0.3)[f - 5]
        return pose(**p)
    return melt(pose(**{**CRY, "lit": 1.0, "heat": 1.0}), (f - 8) / 8)


def melt(posed, t):
    planes, mouth, way = posed
    flat = {}
    lit = {}
    for p in planes:
        flat.update(p.px)
        for q in p.px:
            lit.pop(q, None)
        lit.update(p.glow)
    out = Plane()
    fall = smooth(t)

    def slow(v, s):                                          # noise that rolls instead of jumping
        i = math.floor(v)
        f = smooth(v - i)
        return noise(i, s, 5) * (1 - f) + noise(i + 1, s, 5) * f

    for (x, y), c in sorted(flat.items(), key=lambda q: q[0][1]):
        run = 0.45 + 1.2 * slow((x + 200) / 10.0, 3)
        h = -y * (1 - fall) ** run
        spread = 1 + 0.55 * fall * (1 - min(1.0, -y / 90.0))
        x2, y2 = x * spread, -h
        green = 0.65 * slow((x + 200) / 5.0, int(y + 200) // 7) + 0.35 * noise(int(x + 200) // 2, int(y + 200) // 5, 8) < fall * 1.25
        k = 5 if slow((x + 200) / 3.0, 77) > 0.62 else 4 if slow((x + 200) / 3.0, 77) > 0.30 else 3       # it runs down in streaks
        for i in range(2 if spread > 1.1 else 1):
            out.put(round(x2) + i, round(y2), FELL[k] if green else c, green or (x, y) in lit)
    for x in range(round(-34 - 20 * fall), round(40 + 26 * fall)):          # the pool of it
        d = abs((x - 3) / (36 + 24 * fall))
        for j in range(max(0, round(5 * fall * math.sqrt(max(0.0, 1 - d * d))))):
            out.put(x, -j, FELL[6 if j >= round(5 * fall * math.sqrt(max(0.0, 1 - d * d))) - 1 else 4 if (x + j) % 5 else 5], True)
    return (Plane(2), out, Plane()), mouth, way


SEQUENCES = (("Idle", idle, 6), ("Walk", walk, 8), ("Roar", roar, 6), ("Charge", charge, 6), ("Breath", breath, 10), ("Spit", spit, 3), ("Sweep", sweep, 9), ("Crouch", crouch, 3), ("Leap", leap, 3),
             ("Land", land, 3), ("Swim", swim, 4), ("Stagger", stagger, 3), ("Dying", dying, 17))
PAGE = 1024


# ---- the sheets --------------------------------------------------------------------------------------------------------------------------------------

def crop(px):
    if not px:
        return None
    xs, ys = [q[0] for q in px], [q[1] for q in px]
    x0, y0 = min(xs), min(ys)
    im = Image.new("RGBA", (max(xs) - x0 + 1, max(ys) - y0 + 1))
    for (x, y), c in px.items():
        im.putpixel((x - x0, y - y0), tuple(c) + (255,))
    return im, -x0, -y0


def pack(cells):
    """Cropped frames on shelves over as many pages as it takes, the same picture once; the table (page, x, y, w, h, origin x, origin y; game px)."""
    seen = {}
    order = sorted((k for k, c in enumerate(cells) if c), key=lambda k: (-cells[k][0].height, -cells[k][0].width, k))
    pages, spots = [], {}
    page, x, y, shelf = -1, PAGE, PAGE, 0
    for k in order:
        key = (cells[k][0].size, cells[k][0].tobytes())
        if key in seen:
            spots[k] = spots[seen[key]]
            continue
        seen[key] = k
        w, h = cells[k][0].size
        if x + w > PAGE:
            x, y, shelf = 0, y + shelf + 1, 0
        if y + h > PAGE:
            page, x, y, shelf = page + 1, 0, 0, 0
            pages.append(Image.new("RGBA", (PAGE, PAGE)))
        pages[page].paste(cells[k][0], (x, y))
        spots[k] = (page, x, y)
        x += w + 1
        shelf = max(shelf, h)
    pages = [p.crop((0, 0, p.getbbox()[2], p.getbbox()[3])) for p in pages]
    table = []
    for k, c in enumerate(cells):
        table += [spots[k][0], spots[k][1] * 2, spots[k][2] * 2, c[0].width * 2, c[0].height * 2, c[1] * 2, c[2] * 2] if c else [0] * 7
    return pages, table


def rows(values, per=21):
    return ",\n".join("\t\t\t" + ", ".join(str(v) for v in values[i:i + per]) for i in range(0, len(values), per))


def together(planes):
    out = {}
    for p in planes:
        out.update(p.px)
    return out


def render():
    """Every frame; and what of it is another colour when its plates burn (past the meltdown they never go out), to be laid over it."""
    global EMBER
    out = []
    for name, fn, n in SEQUENCES:
        for f in range(n):
            planes, mouth, way = fn(f)
            hot = {}
            if name not in ("Breath", "Dying"):
                EMBER = 0.66
                cold = together(planes)
                hot = {q: c for q, c in together(fn(f)[0]).items() if cold.get(q) != c}
                EMBER = 0.0
            out.append((name, planes, mouth, way, hot))
    return out


BANDS, BAND = 12, 7                                           # its hurt boxes: bands of 7 art px from the ground up


def bands(planes):
    """In each band, how far its flesh reaches to the left and to the right of the origin (game px; 0, 0: none there)."""
    out = []
    core = set().union(*(p.core for p in planes))
    for k in range(BANDS):
        xs = sorted(x for x, y in core if -(k + 1) * BAND <= y < -k * BAND)
        out += [xs[0] * 2 + 2, xs[-1] * 2] if len(xs) > 12 else [0, 0]
    return out


def write(jobs):
    from make_facility_blocks_art import export
    layers = {"Far": [], "Body": [], "Near": [], "Glow": [], "Hot": []}
    for name, (far, body, near), mouth, way, hot in jobs:
        layers["Hot"].append(crop(hot))
        layers["Far"].append(crop(far.px))
        layers["Body"].append(crop(body.px))
        layers["Near"].append(crop(near.px))
        glow = dict(far.glow)
        for p in (body, near):
            for q in p.px:
                glow.pop(q, None)
            glow.update(p.glow)
        layers["Glow"].append(crop(glow))
    text = []
    counts = {}
    for layer, cells in layers.items():
        pages, table = pack(cells)
        counts[layer] = len(pages)
        for k, im in enumerate(pages):
            export(im, OUT + "Salamancer" + ("" if layer == "Body" else "_" + layer) + ("" if k == 0 else "_Page%d" % k) + ".png")
        text.append("\t\tpublic static readonly short[] %sFrames = {\n%s\n\t\t};" % (layer, rows(table)))
    at, names = 0, []
    for name, fn, n in SEQUENCES:
        names.append("\t\tpublic const int %s = %d, %sFrames = %d;" % (name, at, name, n))
        at += n
    hurt = sum((bands(j[1]) for j in jobs), [])
    # what the glow of the plates' light is worth, the mouth in every frame (game px from the origin) and the way it points (degrees up from level, facing left)
    mx = [round(j[2][0] * 2) for j in jobs]
    my = [round(j[2][1] * 2) for j in jobs]
    ma = [round(math.degrees(j[3])) for j in jobs]
    src = """// <auto-generated> by art/disposalfacility/make_salamancer_art.py - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.DisposalFacility.Boss
{
	/// <summary>The Salamancer's packed sheets (game px, facing left; <c>DepthLayers.DrawFrame</c>): its far limbs, its body, its near limbs (and its tail as
	/// it sweeps in front of it), what glows of them all, and its plates burning (the meltdown's, laid over the rest). The origin is the ground under its hips.</summary>
	public static class SalamancerRigData
	{
		public const int Frames = %d;
%s
		/// <summary>Pages of each layer.</summary>
		public const int FarPages = %d, BodyPages = %d, NearPages = %d, GlowPages = %d, HotPages = %d;
		/// <summary>The breath's angles (two frames each), degrees up from level.</summary>
		public static readonly short[] Aims = { %s };
		/// <summary>In each frame, from the origin: where its breath comes out, and the way it points (degrees up from level).</summary>
		public static readonly short[] MouthX = { %s };
		public static readonly short[] MouthY = { %s };
		public static readonly short[] MouthAngle = { %s };
		/// <summary>What can be hit of it: in each frame <see cref="HitBands"/> bands of <see cref="HitBandHeight"/> px from the ground up, each how far
		/// its flesh reaches to the left and to the right of the origin (0, 0: none there).</summary>
		public const int HitBands = %d, HitBandHeight = %d;
		public static readonly short[] Hit = {
%s
		};
		/// <summary>Page, x, y, width, height, origin x, origin y of each frame.</summary>
%s
	}
}
""" % (len(jobs), "\n".join(names), counts["Far"], counts["Body"], counts["Near"], counts["Glow"], counts["Hot"], ", ".join(str(round(math.degrees(a))) for a in AIMS), ", ".join(map(str, mx)), ", ".join(map(str, my)),
       ", ".join(map(str, ma)), BANDS, BAND * 2, rows(hurt, 24), "\n".join(text))
    with open(OUT + "SalamancerRigData.cs", "w", encoding="utf-8", newline="\n") as f:
        f.write(src)


def sheet(jobs, path, cols=6, scale=2):
    cells = []
    for name, planes, mouth, way in jobs:
        im = Image.new("RGBA", (178, 100), (34, 38, 46, 255))
        for x in range(178):
            im.putpixel((x, 94), (70, 76, 90, 255))
        for p in planes:
            for (x, y), c in p.px.items():
                if 0 <= x + 90 < 178 and 0 <= y + 93 < 100:
                    im.putpixel((x + 90, y + 93), tuple(c) + (255,))
        cells.append(im)
    r = -(-len(cells) // cols)
    out = Image.new("RGBA", (178 * cols, 100 * r))
    for k, c in enumerate(cells):
        out.paste(c, (k % cols * 178, k // cols * 100))
    out.resize((out.width * scale, out.height * scale), Image.NEAREST).convert("RGB").save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--frames", default="")
    ap.add_argument("--scale", type=int, default=2)
    ap.add_argument("--cols", type=int, default=6)
    a = ap.parse_args()
    if a.preview:
        want = [int(v) for v in a.frames.split(",")] if a.frames else None
        todo = [(name, fn, f) for name, fn, n in SEQUENCES for f in range(n)]
        todo = [todo[k] for k in want] if want else todo
        sheet([(name, *fn(f)) for name, fn, f in todo], a.preview, a.cols, a.scale)
        sys.exit()
    write(render())
