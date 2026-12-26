"""Mushrooms as solids (0.82.0): a cap, its gills, its stalk, seen a little from below or above, lit from the top left, then pixelated: every art pixel gets the colour
most of its 16 samples have (never a mix), and a line round it in its own darkest shade. A cap really turns, opens and leans this way: its spots go round it, nothing on it
crawls (D4 rules 17 and 22). Pure Python (no numpy here): a picture of 24 x 24 takes about a tenth of a second.

    s = Solids(pitch=0.3, roll=0.1)                       # radians: seen from 0.3 below; leant 0.1 to the right
    s.cap(y=10, a=8, b=7, rim=1.5, skin=f, under=g)       # f(theta, lat, n) and g(theta, r) -> Paint(ramp, lo, hi[, add][, glow])
    s.stalk([(0, 1.6), (9, 1.3)], skin=h, bend=lambda y: 0.0)        # (height, radius) from its foot up; h(theta, y)
    px, glow = s.picture(24, 26, 12, 24)                  # width, height, where the foot's middle is

x right, y up, z to the viewer; art px. A skin's `lo` and `hi` are steps of its ramp in full shade and in full light.
"""
import math
from collections import Counter

LIGHT = (-0.52, 0.62, 0.59)
SIDES = ((-1, 0), (1, 0), (0, -1), (0, 1))


def Paint(ramp, lo, hi, add=0, glow=False, ink=None):
    """`ink`: the ramp its outline is from, where that isn't its own (a pale spot on a red cap); False: none (a flame)."""
    return ramp, lo, hi, add, glow, ramp if ink is None else ink


def direction(theta, lat):
    """A point on the round of a cap: `theta` turns from the viewer to the right, `lat` up from the rim (radians)."""
    return math.sin(theta) * math.cos(lat), math.sin(lat), math.cos(theta) * math.cos(lat)


class Solids:
    def __init__(self, pitch=0.25, roll=0.0, light=LIGHT):
        self.c, self.s = math.cos(pitch), math.sin(pitch)
        self.cr, self.sr = math.cos(roll), math.sin(roll)
        self.parts, self.light = [], light

    # ---- parts: each a function (X, Y) -> (depth, normal, paint) or None ---------------------------------------------------------------------------------

    def _ray(self, X, Y, t):
        return X, Y * self.c - t * self.s, Y * self.s + t * self.c

    def ball(self, at, r, skin, squash=1.0, clip=None):
        """An ellipsoid: `r` across, `r * squash` up; `clip(x, y, z)` says which of it is there."""
        ax, ay, az = at
        k = 1.0 / squash

        def hit(X, Y):
            ox, oy, oz = X - ax, (Y * self.c - ay) * k, Y * self.s - az
            dy, dz = -self.s * k, self.c
            qa = dy * dy + dz * dz
            qb = oy * dy + oz * dz
            qc = ox * ox + oy * oy + oz * oz - r * r
            d = qb * qb - qa * qc
            if d < 0:
                return None
            d = math.sqrt(d)
            for t in ((-qb + d) / qa, (-qb - d) / qa):
                x, y, z = self._ray(X, Y, t)
                if clip is None or clip(x, y, z):
                    n = ((x - ax) / r, (y - ay) / r * k * k, (z - az) / r)
                    m = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]) or 1.0
                    n = (n[0] / m, n[1] / m, n[2] / m)
                    return t, n, skin((x - ax) / r, (y - ay) / (r * squash), (z - az) / r)
            return None
        self.parts.append(hit)

    def egg(self, at, radii, skin, clip=None):
        """An ellipsoid with a radius each way (across, up, towards the viewer): a fin, a flame."""
        (ax, ay, az), (rx, ry, rz) = at, radii

        def hit(X, Y):
            ox, oy, oz = (X - ax) / rx, (Y * self.c - ay) / ry, (Y * self.s - az) / rz
            dy, dz = -self.s / ry, self.c / rz
            qa, qb, qc = dy * dy + dz * dz, oy * dy + oz * dz, ox * ox + oy * oy + oz * oz - 1.0
            d = qb * qb - qa * qc
            if d < 0:
                return None
            t = (-qb + math.sqrt(d)) / qa
            x, y, z = self._ray(X, Y, t)
            if clip is not None and not clip(x, y, z):
                return None
            u, v, w = (x - ax) / rx, (y - ay) / ry, (z - az) / rz
            m = math.sqrt((u / rx) ** 2 + (v / ry) ** 2 + (w / rz) ** 2) or 1.0
            return t, (u / rx / m, v / ry / m, w / rz / m), skin(u, v, w)
        self.parts.append(hit)

    def cap(self, y, a, b, rim, skin, under, x=0.0, z=0.0, hollow=0.35):
        """A dome `a` across and `b` high standing on `y`, its edge curled `rim` under; the gills are set `hollow` of the rim up inside it."""
        self.ball((x, y, z), a, lambda u, v, w: skin(math.atan2(u, w), math.asin(max(-1.0, min(1.0, v))), (u, v, w)), b / a, lambda X, Yy, Z: Yy >= y)
        self.ball((x, y, z), a, lambda u, v, w: skin(math.atan2(u, w), 0.0, (u, 0.0, w)), rim / a, lambda X, Yy, Z: y - rim * 0.62 <= Yy < y)
        flat = y - rim * hollow

        def gills(X, Y):
            if self.s < 0.02:
                return None
            t = (Y * self.c - flat) / self.s
            px, _, pz = self._ray(X, Y, t)
            r = math.hypot(px - x, pz - z) / a
            if r > 0.97:
                return None
            return t, (0.0, -1.0, 0.0), under(math.atan2(px - x, pz - z), r)
        self.parts.append(gills)

    def stalk(self, profile, skin, bend=None, x=0.0, z=0.0):
        """A round stem: (height, radius) from its foot up; `bend(y)`: how far aside it is there."""
        lo, hi = profile[0][0], profile[-1][0]
        bend = bend or (lambda y: 0.0)

        def radius(y):
            for (y0, r0), (y1, r1) in zip(profile, profile[1:]):
                if y <= y1:
                    u = max(0.0, (y - y0) / (y1 - y0))
                    u = u * u * (3 - 2 * u)
                    return r0 + (r1 - r0) * u
            return profile[-1][1]

        def hit(X, Y):
            y = Y / self.c
            w = 0.0
            for _ in range(5):
                r = radius(min(hi, max(lo, y)))
                u = X - x - bend(min(hi, max(lo, y)))
                if abs(u) > r:
                    return None
                w = math.sqrt(r * r - u * u)
                y = (Y - (w + z) * self.s) / self.c
            if not lo <= y <= hi:
                return None
            r = radius(y)
            slope = (radius(min(hi, y + 0.3)) - radius(max(lo, y - 0.3))) / 0.6
            m = math.hypot(1.0, slope)
            return (w + z) * self.c - y * self.s, (u / r / m, -slope / m, w / r / m), skin(math.atan2(u, w), y)
        self.parts.append(hit)

    # ---- the picture -------------------------------------------------------------------------------------------------------------------------------------

    def _shade(self, n, paint, grid):
        ramp, lo, hi, add, glow, ink = paint
        # the light in the solids' own space: undo the lean, then the pitch
        lx, ly, lz = self.light
        lx, ly = lx * self.cr - ly * self.sr, lx * self.sr + ly * self.cr
        ly, lz = ly * self.c - lz * self.s, ly * self.s + lz * self.c
        lit = n[0] * lx + n[1] * ly + n[2] * lz
        k = lo + (hi - lo) * max(0.0, min(1.0, 0.34 + 0.70 * lit))
        f = k - math.floor(k)
        k = math.floor(k) + (1 if f > 0.64 or f > 0.36 and grid else 0) + add
        return tuple(ramp[max(0, min(len(ramp) - 1, k))][:3]), glow, tuple(ink[0][:3]) if ink else None, tuple(ink[min(1, len(ink) - 1)][:3]) if ink else None

    def picture(self, w, h, ox, oy, n=4, line=True, need=0.5):
        """({(x, y): colour}, {(x, y): colour that glows}) on a canvas `w` x `h`, y down, the origin at (ox, oy)."""
        px, glow, dark = {}, {}, {}
        for j in range(h):
            for i in range(w):
                votes = Counter()
                for b in range(n):
                    for a in range(n):
                        X, Y = i + (a + 0.5) / n - ox, oy - j - (b + 0.5) / n
                        X, Y = X * self.cr - Y * self.sr, X * self.sr + Y * self.cr       # the lean undone
                        best = None
                        for part in self.parts:
                            got = part(X, Y)
                            if got and got[2] and (best is None or got[0] > best[0]):
                                best = got
                        if best:
                            votes[self._shade(best[1], best[2], (i + j) % 2 == 0)] += 1
                if votes and sum(votes.values()) >= n * n * need:
                    (c, g, d0, d1), _ = votes.most_common(1)[0]
                    px[(i, j)] = c
                    if d0:
                        dark[(i, j)] = (d0, d1)
                    if g:
                        glow[(i, j)] = c
        if line:
            edge = {}
            for (i, j), (d0, d1) in dark.items():
                for dx, dy in SIDES:
                    q = (i + dx, j + dy)
                    if q not in px:
                        lit = dx < 0 or dy < 0
                        edge.setdefault(q, []).append((not lit, d1 if lit else d0))
            for q, cs in edge.items():
                if 0 <= q[0] < w and 0 <= q[1] < h:
                    px[q] = sorted(cs, key=lambda c: c[0])[0][1] if all(not c[0] for c in cs) else [c for c in cs if c[0]][0][1]
        return px, glow
