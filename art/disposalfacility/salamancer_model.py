"""The Salamancer's body (0.76.0, user: "improve the design of salamancer she should be a bit bigger and more threatening (make her pink colars green instead
so it matches)"): what one pose of her looks like. `make_salamancer_art.py` moves her and writes her sheets.

A fire salamander that never stopped growing, up on two legs like the king of its kind. Hunched, all shoulders and thighs, her head low before her under a
heavy brow; long teeth that don't fit in her mouth; a mane of green gills; jagged plates down her back; black scales that have burst over the light inside
her; pale belly plates with that light between them; a keeper's collar she has outgrown, a shackle with the end of its chain, ports in her back.

A relief (art/templates/relief.py): her limbs grow out of her body. Three planes: far limbs, body, near limbs. Facing left, y down, the origin on the
ground under her hips. Everything at 1x (art px).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from partkit import bend  # noqa: E402
from relief import Plane, Relief, Turned, filled, know, noise, paint, rolling, rounded, smooth, spline  # noqa: E402
from rig import RAMP  # noqa: E402

HIDE = [tuple(c) for c in RAMP["emperor"]]                    # glossy black, a teal sheen
PALE = [tuple(c) for c in RAMP["belly"]]
FELL, STEEL, GILT, COPPER, IVORY = ([tuple(c) for c in RAMP[k]] for k in ("fellfire", "steel", "gilt", "copper", "ivory"))
know(HIDE, PALE, FELL, STEEL, GILT, COPPER, IVORY)
BOUNCE = [FELL[0], FELL[0], FELL[1]]                          # the hall's light on what is turned from the lamp


class Coat(Plane):
    """A plane that also remembers, for every pixel of her back plates, which plate it is and its colour when that plate burns (0.77.0: they light one at a
    time, in any pose), and which pixels are the front of her upper jaw (drawn again over whoever is between her teeth)."""

    def __init__(self, dark=0):
        super().__init__(dark)
        self.lit, self.jaw = {}, set()

    def put(self, x, y, c, glow=False):
        super().put(x, y, c, glow)
        q = (int(math.floor(x)), int(math.floor(y)))
        self.lit.pop(q, None)
        self.jaw.discard(q)

    def lay(self, other):
        super().lay(other)
        self.lit.update(getattr(other, "lit", {}))
        self.jaw |= getattr(other, "jaw", set())


# ---- skins: what is where on a part ----------------------------------------------------------------------------------------------------------------

def scales(u, w, seed, size):
    """Pebbled hide: -1 in the seam between two scales, +1 on the side of one that catches the light."""
    row = math.floor(w / size)
    near, far, px, py = 9.0, 9.0, 0.0, 0.0
    for j in (row - 1, row, row + 1):
        off = 0.5 * (j & 1)
        c = math.floor(u / size - off)
        for i in (c - 1, c, c + 1):
            x = (i + 0.5 + off + 0.55 * (noise(i, j, seed) - 0.5)) * size
            y = (j + 0.5 + 0.55 * (noise(i, j, seed + 1) - 0.5)) * size
            d = math.hypot(u - x, w - y)
            if d < near:
                near, far, px, py = d, near, u - x, w - y
            elif d < far:
                far = d
    if far - near < size * 0.24:
        return -1
    return 1 if px + py * 0.6 < -size * 0.20 else 0


def sore(u, w, spots, seed):
    """How near the middle of one of the places where the light inside her has burst her skin (0 its heart, 1 its rim, 9 nowhere near)."""
    best = 9.0
    for a, b, ra, rb in spots:
        du, dw = (u - a) / ra, (w - b) / rb
        if abs(du) < 1.9 and abs(dw) < 1.9:
            best = min(best, math.hypot(du, dw) + 0.85 * (rolling(u / 2.6, w / 2.6, seed) - 0.5))
    return best


_bursts = {}


def burst(u, w, reach, rays, seed):
    """Where her skin has split: jagged cracks out from (u, w), some of them forked; each piece (x1, y1, x2, y2, half its width, its light)."""
    key = (u, w, reach, rays, seed)
    if key not in _bursts:
        out = []
        for k in range(rays):
            a = (k + 0.7 * (noise(k, 1, seed) - 0.5)) / rays * math.tau + 0.4
            n = 4 + int(noise(k, 2, seed) * 2.4)
            long = reach * (0.6 + 0.7 * noise(k, 3, seed))
            x, y = u, w
            for i in range(n):
                b = a + (0.85 if (i + k) % 2 else -0.85) * (0.45 + 0.7 * noise(k, 10 + i, seed))
                x2, y2 = x + math.cos(b) * long / n * 1.2, y + math.sin(b) * long / n * 1.2
                f = i / n
                out.append((x, y, x2, y2, 0.74 - 0.18 * f, 1.0 - f))
                if i == 1 and noise(k, 5, seed) > 0.4:        # a fork
                    c = b + (1.1 if noise(k, 6, seed) > 0.5 else -1.1)
                    out.append((x2, y2, x2 + math.cos(c) * long * 0.32, y2 + math.sin(c) * long * 0.32, 0.55, 0.25))
                x, y = x2, y2
        _bursts[key] = out
    return _bursts[key]


def crack(u, w, lines):
    """How bright the crack here is (0-1), or -1: none."""
    best = -1.0
    for x1, y1, x2, y2, half, light in lines:
        ex, ey = x2 - x1, y2 - y1
        t = max(0.0, min(1.0, ((u - x1) * ex + (w - y1) * ey) / (ex * ex + ey * ey or 1e-9)))
        if math.hypot(u - x1 - ex * t, w - y1 - ey * t) < half:
            best = max(best, light)
    return best


def line(*pts, light=0.5, half=0.6):
    """A crack through given points."""
    return [(*a, *b, half, light) for a, b in zip(pts, pts[1:])]


def hide(seed, length, spots=(), lines=(), heat=0.0, lo=0.7, hi=7.2, size=4.0, folds=(), belly=None, side=-1, core=None, from_=-1.0, to=2.0):
    """Her skin on a part `length` px long at rest. `belly`: from this v on (on `side`) the pale plates; `core(t)`: how much light shows between them there."""

    def skin(s, w, t, v):
        u = t * length
        if belly is not None and v * side > belly + 0.05 * math.sin(u * 0.55) and from_ < t < to:
            step = 5.0
            k = u % step
            c = core(t) if core else 0.0
            if k < 1.0:
                return (FELL, 3 + 3.2 * c, 5 + 2.2 * c, 0, True) if c > 0.12 else (PALE, 0.0, 1.6, 0, False)
            if c > 0.55 and (k < 2.0 or k > step - 1.0):
                return FELL, 2 + 2.0 * c, 4 + 1.4 * c, 0, True
            return PALE, 0.4, 4.2, 1 if k < 2.0 else -1 if k > step - 1.0 else 0, False
        d = sore(u, w, spots, seed) if spots else 9.0
        if d < 1.0:
            k = (6.0 if d < 0.34 else 5.0 if d < 0.60 else 4.0 if d < 0.80 else 3.0) + (1.2 * heat if d < 0.8 else 0.6 * heat)
            return FELL, k, k + 0.4, 0, True
        c = crack(u, w, lines) if lines else -1.0
        if c >= 0.0:
            k = 3.0 + 2.6 * c + 1.4 * heat
            return FELL, k, k + 0.6, 0, True
        if d < 1.30 or lines and crack(u, w - 0.9, lines) > 0.4:
            return HIDE, 0.0, 2.6, 0, False                    # burnt round it
        edge = belly is not None and v * side > belly - 0.13 and from_ < t < to
        if edge:
            return HIDE, lo, hi - 2.0, -1, False
        if folds and any(abs(u - f) < 0.55 for f in folds):
            return HIDE, lo, hi, -2, False
        return HIDE, lo, hi, scales(u, w, seed, size), False
    return skin


def metal(ramp, lo, hi, every=0, rust=0.0, seed=3):
    def skin(s, w, t, v):
        if rust and rolling(s / 3.0, w / 2.0, seed) > 1.0 - rust:
            return COPPER, lo * 0.5, 3.4, 0, False
        return ramp, lo, hi, -2 if every and int(s) % every == 0 else 0, False
    return skin


# ---- the plates down her back ----------------------------------------------------------------------------------------------------------------------

LEAVES = (((-0.46, 0.0), (-0.60, 0.20), (-0.43, 0.32), (-0.62, 0.56), (-0.30, 0.60), (-0.20, 1.0), (0.02, 0.72), (0.26, 0.90), (0.24, 0.58), (0.56, 0.58), (0.38, 0.30), (0.58, 0.12), (0.46, 0.0)),
          ((-0.46, 0.0), (-0.56, 0.28), (-0.36, 0.40), (-0.42, 0.74), (-0.12, 0.70), (0.06, 1.0), (0.20, 0.66), (0.50, 0.70), (0.36, 0.38), (0.60, 0.24), (0.46, 0.0)),
          ((-0.46, 0.0), (-0.52, 0.18), (-0.34, 0.30), (-0.50, 0.50), (-0.24, 0.54), (-0.34, 0.86), (-0.06, 0.74), (0.10, 1.0), (0.22, 0.62), (0.48, 0.52), (0.32, 0.30), (0.54, 0.10), (0.46, 0.0)))


def leaf(pl, base, angle, high, wide, lit, kind=0, dim=0, tag=None):
    """One plate: a torn leaf of horn, its foot at `base`, pointing `angle`; `lit` 0 dark to 1 burning from the foot up. `tag`: which of her plates it is (its
    colours when it burns are kept beside its own)."""
    ca, sa = math.cos(angle), math.sin(angle)
    shape = LEAVES[kind % 3]
    tips = [(u, v) for k, (u, v) in enumerate(shape) if 0 < k < len(shape) - 1 and v > shape[k - 1][1] and v >= shape[k + 1][1]]
    poly = [(base[0] - u * wide * sa + v * high * ca, base[1] + u * wide * ca + v * high * sa) for u, v in shape]
    body = {}
    for (x, y) in filled(poly):
        dx, dy = x + 0.5 - base[0], y + 0.5 - base[1]
        body[(x, y)] = (dx * ca + dy * sa) / high, (-dx * sa + dy * ca) / wide

    def tone(x, y, on):
        v, u = body[(x, y)]
        rib = 9.0
        for tu, tv in tips:                                   # its veins, from its foot to every tip
            f = max(0.0, min(1.0, v / max(0.05, tv)))
            rib = min(rib, abs(u - tu * f ** 1.2) * wide)
        lee = (x - 1, y) in body and (x, y - 1) in body
        if on > 0.02 and v < 0.06 + on * 1.12:
            q = v / max(0.05, on)
            k = 7 if q < 0.20 or rib < 0.6 and q < 0.62 else 6 if q < 0.42 or rib < 0.6 else 5 if q < 0.70 else 4 if q < 0.92 else 3      # white hot at the root, its tips only green
            return FELL[max(2, k - (1 if u > 0.16 and rib > 0.6 else 0) - 2 * dim)], True
        if v < 0.16 and rib < 1.0:
            return FELL[4 if v < 0.08 else 3], True              # it never quite goes out at the root
        k = 2.8 - 1.6 * u + 3.6 * v
        if rib < 0.6:
            k -= 1.7
        elif rib < 1.7:
            k += 0.9
        if not lee:
            k = 7.2 + 1.8 * v
        return HIDE[max(1, min(9, int(k) - 2 * dim))], False

    def rim(v, on):
        return FELL[1] if on > 0.4 and v < 0.1 + on else HIDE[0]
    for (x, y) in body:
        pl.put(x, y, *tone(x, y, lit))
        if tag is not None:
            pl.lit[(x, y)] = (tag, tone(x, y, 1.0)[0])
    for (x, y), (v, u) in body.items():
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + a, y + b)
            if q not in body:
                pl.put(q[0], q[1], rim(v, lit))
                if tag is not None:
                    pl.lit[q] = (tag, rim(v, 1.0))


def spines(pl, line, sizes, lit, first=0.05, last=0.95, thick=None, lean=0.26, flip=False, seed=0):
    """Rows of plates along a line (her back from the tail's tip to the nape; the tail alone when it sweeps)."""
    lengths = [0.0]
    for a, b in zip(line, line[1:]):
        lengths.append(lengths[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    n, where = len(sizes), []
    for k, size in enumerate(sizes):
        goal = lengths[-1] * (first + (last - first) * k / (n - 1))
        i = max(1, next((j for j, v in enumerate(lengths) if v >= goal), len(line) - 1))
        a, b = line[max(0, i - 2)], line[min(len(line) - 1, i + 1)]
        f = (goal - lengths[i - 1]) / max(1e-6, lengths[i] - lengths[i - 1])
        x, y = (line[i - 1][c] + (line[i][c] - line[i - 1][c]) * f for c in (0, 1))
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        nx, ny = -math.sin(ang), math.cos(ang)                  # outwards: the same side of it from the tail to the nape
        if flip:
            nx, ny = -nx, -ny
        r = thick(k / (n - 1)) * 0.62
        turn = math.atan2(ny, nx) - (lean if flip else -lean) * (1 if not flip else 1)
        # on whole pixels and steps of a few degrees, so a plate that sways keeps its shape (D4 rule 17)
        where.append(((round(x + nx * r), round(y + ny * r)), round(turn / 0.16) * 0.16, size, max(0.0, min(1.0, lit * n - k)), k))
    for (x, y), ang, size, on, k in where:                    # the row behind, in the gaps
        if k % 2 == 0 or size > 14:
            leaf(pl, (x + 3, y - 1), ang + 0.30, size * 0.74, size * 0.62, on * 0.8, k + 1 + seed, dim=1, tag=k)
    for (x, y), ang, size, on, k in where:
        leaf(pl, (x, y), ang, size, size * 0.84, on, k + seed, tag=k)


# ---- horns, claws, teeth ------------------------------------------------------------------------------------------------------------------------------

def horn(pl, x, y, angle, long, wide, hook=0.0, ramp=IVORY, tones=(2, 3, 4, 5), dim=0, ink=None, blunt=1.25):
    """A curved point from its root: a claw, a spike. `tones`: at its root, in its shade, its body, its lit edge."""
    left, right, n, a = [], [], 6, angle
    for k in range(n + 1):
        t = k / n
        r = wide * 0.5 * (1.0 - t ** blunt)
        left.append((x - math.sin(a) * r, y + math.cos(a) * r))
        right.append((x + math.sin(a) * r, y - math.cos(a) * r))
        if k < n:
            x += math.cos(a) * long / n
            y += math.sin(a) * long / n
            a += hook / n
    root = ((left[0][0] + right[0][0]) / 2, (left[0][1] + right[0][1]) / 2)
    body = filled(left + right[::-1], 4)
    body.add((int(math.floor(x)), int(math.floor(y))))
    for (px, py) in body:
        d = math.hypot(px + 0.5 - root[0], py + 0.5 - root[1]) / long
        lit = (px, py - 1) not in body or (px - 1, py) not in body and math.cos(angle) > -0.5
        k = tones[0] if d < 0.24 else tones[3] if lit else tones[1] if (px, py + 1) not in body else tones[2]
        pl.put(px, py, ramp[max(0, k - dim)])
    for (px, py) in body:
        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (px + i, py + j) not in body:
                pl.put(px + i, py + j, HIDE[0] if ink is None else ink)
    return body


def tooth(pl, xf, x, y, long, wide, up):
    """One tooth, hooked back a little."""
    d = -1 if up else 1
    body = filled([xf(x - wide / 2, y - d * 0.8), xf(x + wide / 2, y - d * 0.8), xf(x + 1.0, y + d * long)], 4)
    for (a, b) in body:
        root = abs(xf.back(a + 0.5, b + 0.5)[1] - y) < 0.9
        pl.put(a, b, IVORY[3 if root else 5 if (a - 1, b) not in body else 4])
    for (a, b) in body:
        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (a + i, b + j)
            if q not in body and pl.px.get(q) not in (IVORY[3], IVORY[4], IVORY[5]) and (j == d or i > 0):
                pl.put(q[0], q[1], HIDE[0])


# ---- the head ----------------------------------------------------------------------------------------------------------------------------------------

SKULL = ((9, 1), (9, -7), (4, -12.5), (-4, -15.0), (-10, -14.0), (-13.4, -11.0), (-19, -9.8), (-26, -9.8), (-31.4, -8.0), (-34.6, -4.0), (-34.0, 0.6), (-30.4, 1.2), (-25, -0.9), (-20, 1.1), (-14, 0.0), (-8, 2.4), (-2, 5.6), (5, 6.0))
JAW = ((6, -1.0), (-3, 2.0), (-11, 1.6), (-19, 1.8), (-26, 0.6), (-31.0, 1.2), (-32.0, 4.6), (-28, 8.6), (-20, 10.4), (-10, 11.8), (-2, 11.6), (6, 8.0))
FANGS = ((-31.4, 0.8, 4.4, 2.6), (-27.8, 0.0, 7.4, 3.2), (-23.6, -0.4, 4.0, 2.4), (-19.8, 0.8, 6.2, 2.9), (-15.8, 0.2, 3.6, 2.4), (-12.2, 0.8, 4.6, 2.4), (-8.8, 1.8, 3.0, 2.0))
TUSKS = ((-29.4, 1.2, 5.6, 2.8), (-25.6, 1.0, 3.8, 2.4), (-21.8, 1.8, 5.4, 2.6), (-17.8, 2.0, 3.6, 2.2), (-14.0, 1.8, 4.2, 2.3), (-10.4, 1.9, 2.8, 2.0))
K = 1.14                                                      # her head against the rest of her


def head(pl, trunk, at, angle, jaw, heat, blink, throat):
    """Low and broad, a brow like a shelf, an eye that burns under it, teeth past her lips; `jaw` 0-1 open. Returns her mouth, the way it points, her eye."""
    q = Turned(at, angle, K)
    low = Turned(q(1.0, 2.0), angle - 0.72 * jaw, K)             # the lower jaw hangs from its corner
    low.x, low.y = low(-1.0, -2.0)
    if jaw > 0.04:                                          # what is inside: her throat, lit when there is breath in it
        gape = [q(3, 1), q(-9, 1.5), q(-20, 0.4), q(-32, 0), low(-29, 2.6), low(-19, 2.8), low(-8, 3.0), low(3, 3)]
        ox, oy = q(-1, 3)
        for (x, y) in filled(gape, 3):
            d = math.hypot(x + 0.5 - ox, y + 0.5 - oy) / K
            if throat > 0.5:
                k = 7 if d < 6 + 9 * throat else 6 if d < 12 + 12 * throat else 5 if d < 19 + 14 * throat else 4
            else:
                k = (4.6 if throat > 0.12 else 2.4) - d / 7.5
            pl.put(x, y, FELL[max(0, min(7, int(k)))], k >= 3.0)
        if throat <= 0.5 and jaw > 0.25:                     # her tongue
            for k in range(23):
                x, y = low(-3 - k, 1.4 - 3.0 * math.sin(k / 22 * math.pi) - (1.5 if k > 18 else 0))
                for j, c in ((-1, 4), (0, 3), (1, 2), (2, 0)):
                    pl.put(x, y + j, FELL[c])
    for s, w, long in ((-25.5, 8.6, 6.0), (-18.0, 10.4, 7.0), (-10.0, 11.4, 6.0)):       # spikes under her chin
        horn(pl, *low(s, w - 1.0), angle - 0.72 * jaw + 1.05, long, 3.6, -0.5, HIDE, (3, 4, 5, 8))
    chin = Relief()
    chin.plate("jaw", rounded(JAW, 3), low, z=3.0, high=8.0, soft=7.0)
    split = line((-2, 4.0), (-7, 5.6), (-10, 4.4), (-15, 5.8), (-18, 5.0), (-23, 5.6))

    def under(s, w, t, v):
        c = crack(s, w, split) if heat > 0.25 else -1.0
        if c >= 0:
            return FELL, 3 + 2 * heat, 4 + 2 * heat, 0, True
        if w > 7.6 + 0.10 * s and s < 2:
            return PALE, 0.0, 3.2, -1 if int(s + 100) % 5 == 0 else 0, False
        return HIDE, 0.8, 6.6, scales(s, w, 71, 3.4), False
    paint(pl, chin, {"jaw": under}, HIDE, under=trunk, below=pl, bounce=BOUNCE)
    for x, y, long, wide in TUSKS:
        tooth(pl, low, x, y, long * (0.55 + 0.45 * min(1.0, jaw * 3)), wide, True)
    # the skull
    top = Relief()
    top.plate("skull", rounded(SKULL, 3), q, z=6.5, high=10.0, soft=8.6)
    top.tube("cheek", [(*q(2, -1), 8.4, 8.0), (*q(-7, -1.0), 5.0, 9.0)], steps=6)
    cuts = line((-3, -6.5), (-5.5, -3.0), (-4.0, 0.5), light=0.8) + line((2, -8), (6, -10), light=0.6) + line((-19, -7.0), (-23, -4.6), (-26, -6.0), (-30, -4.4), light=0.5) + burst(-1.0, -7.6, 5.0, 4, 9)

    def crown(s, w, t, v):
        c = crack(s, w, cuts)
        if c >= 0:
            k = 3.2 + 2.4 * c + 1.4 * heat
            return FELL, k, k + 0.5, 0, True
        if s < -8 and w > -1.9 - 0.02 * s:                   # her lips, drawn back off the gums
            return PALE, 0.0, 3.0, 0, False
        return HIDE, 0.8, 7.8, scales(s, w, 77, 3.6), False

    def cheek(s, w, t, v):
        return HIDE, 0.8, 7.0, scales(s, w, 79, 3.6), False
    paint(pl, top, {"skull": crown, "cheek": cheek}, HIDE, under=trunk, below=pl)
    for x, y, long, wide in FANGS:
        tooth(pl, q, x, y, long, wide, False)
    snout = []
    for (x, y) in pl.px:                                      # what of her is before whoever she holds: her snout and the teeth in it
        s, w = q.back(x + 0.5, y + 0.5)
        if -36.5 < s < -13.5 and -12.0 < w < 8.4 and (w < 1.6 or pl.px[(x, y)] in IVORY[3:6] or (x, y - 1) in pl.px and pl.px[(x, y - 1)] in IVORY[3:6]):
            snout.append((x, y))
    # her eye, in the shade of the brow
    for (x, y) in filled([q(-17.0, -9.6), q(-12, -12.4), q(-4.4, -12.0), q(-3.8, -8.4), q(-8.6, -5.8), q(-14.6, -6.2)], 5):
        pl.put(x, y, HIDE[0])
    eye = filled([q(-15.6, -7.8), q(-11.4, -10.2), q(-5.8, -11.2), q(-6.2, -8.4), q(-9.6, -6.8), q(-13.2, -6.6)], 4)
    ex, ey = q(-10.6, -8.6)
    for (x, y) in eye:
        d = math.hypot(x + 0.5 - ex, (y + 0.5 - ey) * 1.5)
        pl.put(x, y, HIDE[1] if blink else FELL[7 if d < 2.4 else 6 if d < 4.2 else 5], not blink)
    if not blink:
        for w in (-9.9, -9.0, -8.1, -7.2):                    # a slit
            x, y = q(-11.0, w)
            if (int(math.floor(x)), int(math.floor(y))) in eye:
                pl.put(x, y, HIDE[0])
    horn(pl, *q(0.5, -14.0), angle - 0.42, 13.0 * K, 6.4 * K, 0.55, HIDE, (3, 4, 5, 8))        # a horn over it, swept back
    brow = Relief()
    brow.plate("brow", rounded(((-18.6, -8.6), (-17.0, -12.0), (-10.4, -15.4), (-3, -17.6), (4.4, -17.0), (3.0, -13.2), (-4.0, -12.0), (-11.0, -11.0)), 2), q, z=16.0, high=5.0, soft=3.0)
    paint(pl, brow, {"brow": lambda s, w, t, v: (HIDE, 2.4, 9.0, -2 if int(s + 60) % 5 == 0 else 0, False)}, HIDE, under=top, below=pl, shadow=1, core=False)
    for x, y in ((-31.0, -5.8), (-30.0, -5.8), (-30.2, -5.0)):   # a nostril
        pl.put(*q(x, y), HIDE[0])
    pl.put(*q(-31.0, -7.0), HIDE[9])
    pl.jaw = {p for p in snout if p in pl.px}
    a, b = q(-25, 0.0), low(-25, 2.0)                         # between her jaws, where they are widest
    c, d = q(-32, 0.0), low(-32, 2.0)                         # and at their end: what she has hold of
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), angle - 0.36 * jaw, (ex, ey), ((c[0] + d[0]) / 2, (c[1] + d[1]) / 2)


FRONDS = ((-1.10, 27, 6.8, 1.5, -9.0), (-0.62, 34, 7.8, 6.0, -5.5), (-0.16, 28, 6.6, 8.0, 0.5))
BARB = 4.6                                                    # px from one feather of a frond to the next


def frond(pl, rib, wide, near, heat):
    """One gill: a rib, and on both sides of it feathers combed towards its end; dark where they part, alight at their tips."""
    n = len(rib)

    def reach(t):
        return wide * math.sin(math.pi * (0.16 + 0.76 * t))

    def off(i, d, on=0.0):
        x, y, a, _ = rib[max(0, min(n - 1, int(i)))]
        return x - math.sin(a) * d + math.cos(a) * on, y + math.cos(a) * d + math.sin(a) * on
    sides = []
    for side in (1, -1):
        pts, i = [off(0, side * 1.3), off(3, side * 1.4)], 4.0
        while i < n - 2:
            t = i / n
            pts += [off(i + 0.2, side * max(1.2, reach(t) * 0.42)), off(i + 1.4, side * reach(t) * 0.92, 2.2), off(i + 2.4, side * reach(t), 3.4)]
            i += BARB
        sides.append(pts)
    x, y, a, _ = rib[-1]
    poly = sides[0] + [(x + math.cos(a) * 3.5, y + math.sin(a) * 3.5)] + sides[1][::-1]
    body = filled(poly, 4)
    for (px, py) in body:
        best = min(range(n), key=lambda k: (rib[k][0] - px - 0.5) ** 2 + (rib[k][1] - py - 0.5) ** 2)
        x, y, a, t = rib[best]
        d = -(px + 0.5 - x) * math.sin(a) + (py + 0.5 - y) * math.cos(a)
        u = abs(d) / max(1.0, reach(t))
        phase = (best - abs(d) * 0.95 - 4.0) % BARB
        k = 2.0 + 2.6 * u * u + 0.9 * t + (0.5 if d < 0 else 0.0) + (1.0 if heat > 0.5 else 0.0)
        if abs(d) < 0.9:
            k = 4.0                                           # the rib
        elif phase < 1.15 and u < 0.85:
            k = 1.0
        if not near:
            k -= 2.0
        lamp = near and k >= 5.0
        pl.put(px, py, FELL[max(1, min(7, int(k)))], lamp)
    for (px, py) in body:
        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (px + i, py + j) not in body:
                pl.put(px + i, py + j, FELL[0])


def gills(pl, at, angle, sway, flare, near, heat):
    """Three great fronds behind the jaw, swept back like a mane (they were pink until 0.76.0)."""
    q = Turned(at, angle, K)
    for k in (0, 2, 1) if near else (0, 1):
        a, n, wide, bx, by = FRONDS[k]
        if not near:
            n, wide, bx, by = n - 3, wide - 1.0, bx + 5.0, by - 3.5
        x, y = q(bx, by)
        a2 = angle + a + sway * (0.55 + 0.25 * k) - 0.36 * flare * (1.3 - 0.5 * k) - (0.0 if near else 0.12)
        rib = []
        for i in range(n):
            t = i / (n - 1)
            a3 = a2 + 0.85 * t - 0.46 * math.sin(t * math.pi)
            x += math.cos(a3)
            y += math.sin(a3)
            rib.append((x, y, a3, t))
        frond(pl, rib, wide, near, heat)


# ---- limbs -------------------------------------------------------------------------------------------------------------------------------------------

THIGH, SHIN, UPPER, FORE = 21.5, 19.0, 17.5, 17.0


def leg(pl, trunk, base, hip, foot, toe, seed, heat, near):
    """`foot`: where its ankle's ground is; `toe`: how far its toes hang."""
    ankle = (foot[0] + 4.5, foot[1] - 9.5)
    knee, ankle = bend(hip, ankle, THIGH, SHIN, 1)
    z = 6.0 if near else 0.0
    f = Relief()
    mid = ((hip[0] + knee[0]) / 2 - 1.0, (hip[1] + knee[1]) / 2 + 0.5)
    f.tube("thigh", [(*hip, 14.6, z), (*mid, 14.6, z + 1.5), (*knee, 10.0, z + 4.0)], steps=16)
    calf = ((knee[0] * 0.55 + ankle[0] * 0.45) + 2.6, knee[1] * 0.55 + ankle[1] * 0.45)
    f.tube("shin", [(*knee, 9.8, z + 4.0), (*calf, 9.0, z + 4.0), (*ankle, 6.4, z + 5.0)], steps=16)
    x, y = ankle[0] - 4.5, ankle[1] + 9.5
    f.tube("foot", [(x + 8, y - 4.6, 4.4, z + 5), (x + 1.5, y - 6.4, 6.2, z + 6), (x - 7, y - 4.6 + toe * 0.6, 4.6, z + 6), (x - 12, y - 3.6 + toe, 3.4, z + 6)], steps=15)
    skins = {
        "thigh": hide(seed, 31.0, (), burst(15.0, -2.0, 11.0, 5, seed) + burst(25.0, 4.0, 6.0, 3, seed + 1), heat, size=4.6),
        "shin": hide(seed + 5, 25.0, (), burst(12.0, 1.0, 7.5, 3, seed + 2), heat, size=4.0, folds=(21.0, 23.0)),
        "foot": hide(seed + 9, 24.0, (), (), heat, size=3.6, folds=(13.0,)),
    }
    tone = paint(pl, f, skins, HIDE, under=trunk, below=base, bounce=BOUNCE)
    for k, (tx, ty) in enumerate(((-12.0, -5.2), (-14.0, -3.0), (-9.0, -1.8))):       # three toes, the far one first
        t = Relief()
        t.tube("toe", [(x + tx + 6, y + ty - 1.8 + toe * 0.7, 3.2, z + 8), (x + tx, y + ty - 0.4 + toe, 2.6, z + 8)], steps=5)
        horn(pl, x + tx - 0.5, y + ty - 0.6 + toe, math.pi - 0.06, 9.0, 4.0, -0.42, dim=0 if near else 1)
        paint(pl, t, {"toe": hide(seed + 20 + k, 7.0, size=3.0, hi=7.8)}, HIDE, under=None, below=pl, shadow=0)
    if foot[1] >= 0 and toe == 0:                             # nothing of it below its sole, which is a pixel into the floor as vanilla's walkers' are
        for q in [q for q in pl.px if q[1] >= 1 and abs(q[0] - x) < 26]:
            pl.px.pop(q)
            pl.glow.pop(q, None)
            pl.core.discard(q)
    return knee, tone


def arm(pl, trunk, base, shoulder, hand, seed, heat, near, cuff=False, grip=0.3):
    elbow, hand = bend(shoulder, hand, UPPER, FORE, -1)
    z = 9.0 if near else 0.0
    f = Relief()
    f.tube("upper", [(shoulder[0] + 1, shoulder[1] - 1, 10.6, z - 1.5), ((shoulder[0] * 0.55 + elbow[0] * 0.45) - 0.6, shoulder[1] * 0.55 + elbow[1] * 0.45, 8.8, z), (*elbow, 6.2, z + 2)], steps=14)
    a = math.atan2(hand[1] - elbow[1], hand[0] - elbow[0])
    f.tube("fore", [(*elbow, 6.4, z + 2), (elbow[0] * 0.62 + hand[0] * 0.38, elbow[1] * 0.62 + hand[1] * 0.38 - 0.6, 7.4, z + 3), (*hand, 4.8, z + 4)], steps=14)
    ca, sa = math.cos(a), math.sin(a)
    f.tube("hand", [(*hand, 4.8, z + 4), (hand[0] + ca * 4.5, hand[1] + sa * 4.5, 5.0, z + 5)], steps=5)
    skins = {
        "upper": hide(seed, 20.0, (), burst(8.0, 1.0, 9.0, 4, seed), heat, size=4.2),
        "fore": hide(seed + 5, 18.0, (), burst(7.0, -1.0, 7.0, 3, seed + 3) if near else (), heat, size=3.8, folds=(14.5,)),
        "hand": hide(seed + 9, 6.0, (), (), heat, size=3.4),
    }
    horn(pl, elbow[0] + 2.0, elbow[1] + 1.0, a + math.pi + 0.35, 11.0, 5.4, -0.5, HIDE, (3, 4, 5, 8), dim=0 if near else 2)       # bone out of her elbow
    paint(pl, f, skins, HIDE, under=trunk, below=base, bounce=BOUNCE)
    for k in range(4):                                       # four fingers, as a salamander has, each a hook
        b = a - 0.66 + k * 0.44 + grip * (0.30 if k > 1 else -0.10)
        x, y = hand[0] + ca * 5.5 + math.cos(b) * 2.4, hand[1] + sa * 5.5 + math.sin(b) * 2.4
        t = Relief()
        t.tube("finger", [(x, y, 2.8, z + 7), (x + math.cos(b) * 4.0, y + math.sin(b) * 4.0, 2.2, z + 7)], steps=4)
        horn(pl, x + math.cos(b) * 5.0, y + math.sin(b) * 5.0, b, 9.0, 3.6, 0.55 + 0.5 * grip, dim=0 if near else 1)
        paint(pl, t, {"finger": hide(seed + 30 + k, 6.0, size=3.0, hi=7.6)}, HIDE, below=None, shadow=0, crease=False)
    if cuff:                                                # the shackle she broke, and what is left of its chain
        mx, my = elbow[0] + (hand[0] - elbow[0]) * 0.80, elbow[1] + (hand[1] - elbow[1]) * 0.80
        c = Relief()
        c.tube("cuff", [(mx - ca * 2.4, my - sa * 2.4, 7.4, z + 5), (mx + ca * 2.4, my + sa * 2.4, 6.8, z + 5)], steps=3, caps=(False, False))
        paint(pl, c, {"cuff": metal(STEEL, 0.6, 7.4, 0, 0.32)}, STEEL, core=False, shadow=0, crease=False)
        cx, cy = mx + 1.5, my + 8.5
        for k in range(5):
            if k % 2 == 0:
                for i, j, s in ((-1, -1, 6), (0, -1, 7), (1, -1, 5), (-1, 0, 6), (1, 0, 3), (-1, 1, 4), (0, 1, 3), (1, 1, 2)):
                    pl.put(cx + i, cy + j + k * 2.5, STEEL[s])
            else:
                for j, s in ((-1, 5), (0, 4), (1, 2)):
                    pl.put(cx, cy + j + k * 2.5, STEEL[s])
    return elbow, hand


# ---- the whole ---------------------------------------------------------------------------------------------------------------------------------------

REST = dict(hip=(7.0, -41.0), chest=(-9.0, -68.0), neck=(-25.0, -82.0), head=-0.12, jaw=0.10, near=(-8.0, 0.0), far=(15.0, 0.0), toe=(0.0, 0.0), hand=(-38.0, -46.0), hand2=(-34.0, -35.0), grip=0.45,
            tail=((30, -28), (53, -13), (77, -7), (100, -15)), lit=0.0, heat=0.0, sway=0.0, flare=0.0, core=0.0, sac=0.0, blink=False)

SIZES = (13, 10, 8, 10, 13, 17, 22, 28, 34, 38, 36, 29, 21, 14)       # her plates, from the tail's end to the nape
HOT = 0.0                                                     # how hot the cracks in her are, at least, whatever the pose says: what is laid over her as she charges


def backbone(p):
    hip, chest, neck = p["hip"], p["chest"], p["neck"]
    return [(hip[0] + 7, hip[1] - 1)] + list(p["tail"]), [(hip[0] + 1.0, hip[1] + 1.5), ((hip[0] * 0.52 + chest[0] * 0.48) - 2.5, (hip[1] * 0.52 + chest[1] * 0.48) + 0.5), chest,
                                                          ((chest[0] * 0.45 + neck[0] * 0.55) + 1.5, (chest[1] * 0.45 + neck[1] * 0.55) + 1.5), neck]


def sac(pl, trunk, at, angle, size, core):
    """Her throat blown up under her jaw, a bullfrog's: thin pale skin with the light inside showing through it."""
    q = Turned(at, angle, K)
    f = Relief()
    f.tube("sac", [(*q(-1.0, 8.0), 6.0 + 7.0 * size, 4.0), (*q(-9.0 - 5.0 * size, 9.0 + 5.0 * size), 5.0 + 9.5 * size, 7.0)], steps=8)

    def skin(s, w, t, v):
        vein = abs(math.sin(w * 0.62 + 0.5 * math.sin(s * 0.5))) < 0.16
        k = core * (1.15 - abs(v))
        if vein:
            return PALE, 0.0, 2.2, 0, False
        if k > 0.62:
            return FELL, 5.2, 6.6, 0, True
        if k > 0.34:
            return FELL, 3.6, 5.2, 0, True
        return PALE, 0.8, 5.0, 1 if int(s) % 5 == 0 else 0, False
    paint(pl, f, {"sac": skin}, HIDE, under=trunk, below=pl, bounce=BOUNCE)


def pose(**kw):
    """(far, body, near), {mouth, way, eye, grip, flesh: the relief of her trunk and tail}."""
    p = dict(REST)
    p.update(kw)
    far, body, near = Coat(2), Coat(), Coat()
    hip, chest, neck = p["hip"], p["chest"], p["neck"]
    heat = max(p["heat"], HOT)
    arm(far, None, None, (chest[0] - 9, chest[1] + 4), p["hand2"], 31, heat, False, grip=p["grip"])
    leg(far, None, None, (hip[0] + 3, hip[1] + 1), p["far"], p["toe"][1], 41, heat, False)
    tail, trunk = backbone(p)
    back = spline([tuple(q) for q in reversed(tail)] + [(hip[0] - 1, hip[1] - 13), (chest[0] + 9, chest[1] - 11), (neck[0] + 12, neck[1] - 11), (neck[0] + 2, neck[1] - 12)], 100)
    at = (neck[0] - 4.0, neck[1] - 0.5)
    gills(body, at, p["head"], p["sway"] * 0.7 + 0.10, p["flare"], False, heat)

    def thick(u):                                            # how far her skin is from that line: thin at the tail's end, thick at the hips
        return 2.0 + 10.0 * smooth(u / 0.52) if u < 0.52 else 12.0 - 10.0 * smooth((u - 0.52) / 0.40)
    spines(body, back, SIZES, p["lit"], 0.02, 0.97, thick)
    # the trunk and the tail, one skin
    f = Relief()
    f.tube("tail", [(*q, r, 0.0) for q, r in zip(tail, (13.6, 10.6, 7.4, 4.8, 1.8))], steps=36)
    f.tube("trunk", [(*trunk[0], 17.0, 0), (*trunk[1], 19.0, 0), (*trunk[2], 18.4, 1), (*trunk[3], 14.6, 2), (*trunk[4], 11.6, 3)], steps=40)
    f.tube("hump", [(chest[0] + 8.0, chest[1] - 4.0, 13.6, 1), (chest[0] - 3.0, chest[1] - 8.0, 12.0, 2)], steps=6)
    glow = p["core"]

    def lamp(t):                                              # the light climbs her front, from her belly to her throat
        return max(0.0, min(1.0, 1.35 * glow - 0.2)) if t < 0.25 + 0.85 * glow else 0.0
    dots = ((16, -2.5, 4.6, 3.0), (32, -2.0, 4.2, 2.4), (47, -1.5, 3.6, 2.0), (61, -1.2, 3.0, 1.6), (74, -0.8, 2.6, 1.3), (86, -0.5, 2.0, 0.9))
    skins = {
        "tail": hide(11, 104.0, dots, (), heat, belly=0.44, side=1, size=4.2, from_=0.10),
        "trunk": hide(21, 66.0, (), burst(17, 6.0, 13.0, 5, 21) + burst(33, 9.0, 9.0, 4, 22) + burst(57, 3.0, 8.0, 4, 23), heat, belly=0.24, side=-1, size=4.6, core=lamp, from_=0.16),
        "hump": hide(27, 24.0, (), burst(11, 0.0, 10.0, 5, 24), heat, size=4.6),
    }
    paint(body, f, skins, HIDE, bounce=BOUNCE, gap=5.0)
    # ports in her back, let into the bone
    for k, (dx, dy) in enumerate(((13.0, 5.0), (15.0, 14.0))):
        px, py = chest[0] + dx, chest[1] + dy
        for (i, j, c) in ((-1, -2, 7), (0, -2, 8), (1, -2, 6), (-2, -1, 7), (2, -1, 4), (-2, 0, 6), (2, 0, 3), (-2, 1, 4), (2, 1, 2), (-1, 2, 3), (0, 2, 2), (1, 2, 1)):
            body.put(px + i, py + j, STEEL[c])
        for i in range(-1, 2):
            for j in range(-1, 2):
                body.put(px + i, py + j, FELL[4 if (i, j) == (0, 0) else 2] if heat > 0.3 else STEEL[0], heat > 0.3 and (i, j) == (0, 0))
    # her collar: burst, its plate still on it
    ca = math.atan2(trunk[3][1] - trunk[4][1], trunk[3][0] - trunk[4][0])
    q = Turned((trunk[3][0] * 0.95 + trunk[4][0] * 0.05, trunk[3][1] * 0.95 + trunk[4][1] * 0.05), ca)
    ring = Relief()
    ring.tube("ring", [(*q(2.5, -14.0), 3.0, 14), (*q(-0.6, -6.0), 3.6, 15), (*q(-0.6, 6.0), 3.6, 15), (*q(2.6, 15.6), 3.0, 14)], steps=20)
    paint(body, ring, {"ring": metal(STEEL, 0.6, 7.4, 7, 0.30, 5)}, STEEL, below=body, core=False, crease=False)
    cx, cy = q(-0.8, 7.0)
    for i in range(-4, 5):                                    # the sign on it
        for j in range(-4, 5):
            d = abs(i) + abs(j)
            if d < 6:
                body.put(cx + i, cy + j, STEEL[1] if d == 5 else GILT[8 if i + j < -2 else 7 if i + j < 2 else 5])
    for i, j in ((0, 0), (-2, -1), (-3, 0), (-2, 0), (2, -1), (3, 0), (2, 0), (0, 2), (-1, 3), (1, 3), (0, 3)):
        body.put(cx + i, cy + j, STEEL[0])
    if p["sac"] > 0.05:
        sac(body, f, at, p["head"], p["sac"], p["core"])
    mouth, way, eye, hold = head(body, f, at, p["head"], p["jaw"], heat, p["blink"], p["core"] if p["jaw"] > 0.2 else 0.0)
    gills(body, at, p["head"], p["sway"], p["flare"], True, heat)
    leg(near, f, body, (hip[0] - 3, hip[1] + 2), p["near"], p["toe"][0], 57, heat, True)
    arm(near, f, body, (chest[0] - 6, chest[1] + 7), p["hand"], 61, heat, True, cuff=True, grip=p["grip"])
    return (far, body, near), dict(mouth=mouth, way=way, eye=eye, grip=hold, flesh=f)
