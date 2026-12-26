"""Relief: a big creature as a height field, then as pixels (0.76.0, the Salamancer's redesign).

Limbs drawn one by one, each with its own outline, look like balloons tied together. Here every round part (a tube along a line, a plate with a rounded
rim) is a height above the paper; where parts of one skin meet, their surfaces melt into each other, so a shoulder grows out of a chest and a thigh out of
a hip; an outline is drawn only where there is air behind, or a real step down. Then:
  - one light from the top left, in flat bands of a ramp with a checker only where two bands meet;
  - a rim of light just inside the lit edge, a faint light thrown back from below on the far one;
  - whatever the skin says is there (`skin(s, w, t, v)`: s px along the part, w px across it, t 0..1 along, v -1..1 across), so scales, sores and scars
    stay on the part as it moves (D4 rule 17);
  - a dark contact line and a cast shadow on what lies behind.
Everything in art px (1x), y down.

    f = Relief()
    f.tube("neck", [(x, y, radius, height), ...])
    f.plate("skull", points, Turned((x, y), angle), z=4, high=8, soft=7)
    paint(plane, f, {"neck": skin, "skull": skin}, HIDE)
"""
import math

_L = (-0.50, -0.70, 0.52)
_n = math.sqrt(sum(c * c for c in _L))
LIGHT = tuple(c / _n for c in _L)
SIDES = ((-1, 0), (0, -1), (1, 0), (0, 1))
BAYER = ((0.0, 0.5), (0.75, 0.25))


class Plane:
    """Pixels of one plane, which of them glow, and which are flesh (what can be hit)."""

    def __init__(self, dark=0):
        self.px, self.glow, self.core, self.dark = {}, {}, set(), dark

    def put(self, x, y, c, glow=False):
        q = (int(math.floor(x)), int(math.floor(y)))
        self.px[q] = tuple(c[:3])
        if glow:
            self.glow[q] = tuple(c[:3])
        else:
            self.glow.pop(q, None)

    def lay(self, other):
        """Another plane's pixels over this one's."""
        for q, c in other.px.items():
            self.put(q[0], q[1], c, q in other.glow)
        self.core |= other.core


class Turned:
    """A part's own axes: its origin at `at`, turned `angle` (radians; a snout at -x goes up as it grows)."""

    def __init__(self, at, angle, scale=1.0):
        self.x, self.y, self.a, self.k = at[0], at[1], angle, scale
        self.c, self.s = math.cos(angle), math.sin(angle)

    def __call__(self, x, y):
        x, y = x * self.k, y * self.k
        return self.x + x * self.c - y * self.s, self.y + x * self.s + y * self.c

    def back(self, x, y):
        dx, dy = x - self.x, y - self.y
        return (dx * self.c + dy * self.s) / self.k, (-dx * self.s + dy * self.c) / self.k


def noise(x, y, s=0):
    h = (x * 374761393 + y * 668265263 + s * 144665) & 0xFFFFFFFF
    h = (h ^ (h >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def rolling(x, y, s=0):
    """Noise without corners."""
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = smooth(x - ix), smooth(y - iy)
    a = noise(ix, iy, s) * (1 - fx) + noise(ix + 1, iy, s) * fx
    b = noise(ix, iy + 1, s) * (1 - fx) + noise(ix + 1, iy + 1, s) * fx
    return a * (1 - fy) + b * fy


def spline(pts, n):
    """A smooth line through points of any number of numbers, n steps."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    out, seg = [], len(pts) - 1
    for i in range(n + 1):
        t = i / n * seg
        k = min(seg - 1, int(t))
        t -= k
        a, b, c, d = p[k], p[k + 1], p[k + 2], p[k + 3]
        out.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in range(len(b))))
    return out


def inside(poly, x, y):
    c = False
    n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def filled(poly, need=5):
    """The pixels a polygon covers at least `need` ninths of."""
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    out = set()
    for y in range(math.floor(min(ys)) - 1, math.ceil(max(ys)) + 2):
        for x in range(math.floor(min(xs)) - 1, math.ceil(max(xs)) + 2):
            if sum(inside(poly, x + (i + 0.5) / 3, y + (j + 0.5) / 3) for i in range(3) for j in range(3)) >= need:
                out.add((x, y))
    return out


def rounded(pts, n=4):
    """A closed outline through the points, with round corners."""
    m = len(pts)
    out = []
    for k in range(m):
        a, b, c, d = pts[k - 1], pts[k], pts[(k + 1) % m], pts[(k + 2) % m]
        for i in range(n):
            t = i / n
            out.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    return out


class Relief:
    """Heights. For every pixel: the surface nearest the viewer (whose it is, where on it), and the blended way it faces."""

    def __init__(self, soft=0.30):
        self.at, self.soft = {}, soft

    def _add(self, q, h, n, owner, s, w, t, v):
        g = math.exp(min(24.0, self.soft * h))
        a = self.at.get(q)
        if a is None:
            self.at[q] = [h, owner, s, w, t, v, n[0] * g, n[1] * g, n[2] * g, g]
            return
        a[6] += n[0] * g
        a[7] += n[1] * g
        a[8] += n[2] * g
        a[9] += g
        if h > a[0]:
            a[0:6] = [h, owner, s, w, t, v]

    def tube(self, name, pts, steps=None, high=1.0, caps=(True, True)):
        """A round part along (x, y, radius, height of its middle line); `high` squashes it towards the paper."""
        if len(pts) == 2:
            steps = steps or 10
            line = [tuple(a + (b - a) * i / steps for a, b in zip(*pts)) for i in range(steps + 1)]
        else:
            steps = steps or 8 * (len(pts) - 1)
            line = spline(pts, steps)
        along = [0.0]
        for a, b in zip(line, line[1:]):
            along.append(along[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        total = max(1e-6, along[-1])
        ends = []
        for on, (p0, p1) in ((caps[0], (line[0], line[1])), (caps[1], (line[-1], line[-2]))):
            if not on:
                ends.append((p0[0], p0[1], p1[0] - p0[0], p1[1] - p0[1]))
        best = {}
        for k, (a, b) in enumerate(zip(line, line[1:])):
            ex, ey = b[0] - a[0], b[1] - a[1]
            ln = math.hypot(ex, ey) or 1e-6
            ux, uy = ex / ln, ey / ln
            r = max(a[2], b[2])
            for y in range(math.floor(min(a[1], b[1]) - r) - 1, math.ceil(max(a[1], b[1]) + r) + 1):
                for x in range(math.floor(min(a[0], b[0]) - r) - 1, math.ceil(max(a[0], b[0]) + r) + 1):
                    px, py = x + 0.5 - a[0], y + 0.5 - a[1]
                    u = max(0.0, min(1.0, (px * ux + py * uy) / ln))
                    rad = max(0.4, a[2] + (b[2] - a[2]) * u)
                    dx, dy = px - ex * u, py - ey * u
                    d = math.hypot(dx, dy) / rad
                    if d > 1.0 or any((x + 0.5 - ox) * gx + (y + 0.5 - oy) * gy < 0 for ox, oy, gx, gy in ends):
                        continue
                    old = best.get((x, y))
                    if old is None or d < old[0]:
                        best[(x, y)] = (d, along[k] + ln * u, (-uy * dx + ux * dy), rad, a[3] + (b[3] - a[3]) * u, dx / rad, dy / rad)
        for q, (d, s, w, rad, z, nx, ny) in best.items():
            nz = math.sqrt(max(0.0, 1.0 - d * d))
            self._add(q, z + rad * nz * high, (nx, ny, max(0.05, nz)), name, s, w, s / total, w / rad)
        return best

    def plate(self, name, poly, xf, z=0.0, high=6.0, soft=6.0, tilt=(0.0, 0.0)):
        """A part from its outline (its own axes `xf`), its rim rounded over `soft` px, `high` px thick in the middle."""
        pts = [xf(*p) for p in poly]
        area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
        sg = 1.0 if area > 0 else -1.0
        got = filled(pts)
        for (x, y) in got:
            cx, cy, d, n = x + 0.5, y + 0.5, 1e9, (0.0, 0.0)
            for i in range(len(pts)):
                (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % len(pts)]
                ex, ey = x2 - x1, y2 - y1
                l2 = ex * ex + ey * ey or 1e-9
                u = max(0.0, min(1.0, ((cx - x1) * ex + (cy - y1) * ey) / l2))
                e = math.hypot(cx - x1 - ex * u, cy - y1 - ey * u)
                if e < d:
                    l1 = math.sqrt(l2)
                    d, n = e, (ey / l1 * sg, -ex / l1 * sg)
            m = 1.0 - min(1.0, d / soft)
            nz = math.sqrt(max(0.0, 1.0 - m * m))
            lx, ly = xf.back(cx, cy)
            self._add((x, y), z + high * nz, (n[0] * m + tilt[0], n[1] * m + tilt[1], max(0.05, nz)), name, lx, ly, 0.0, 0.0)
        return got


def paint(plane, field, skins, ink, under=None, below=None, gap=4.0, bounce=None, rim=2, thin=False, core=True, shadow=2, crease=True):
    """The field as pixels on a plane. skins[owner](s, w, t, v) -> (ramp, lo, hi, add, glow). `under`: a field it grows out of (it shows only where it is
    higher, and its surface melts into that one's); `below`: the plane that field was painted on (its colours, darkened, are the shadows it casts there)."""
    seen, dark = {}, plane.dark
    for q, a in field.at.items():
        g, nx, ny, nz = a[9], a[6], a[7], a[8]
        if under is not None and q in under.at:
            b = under.at[q]
            if b[0] >= a[0]:
                continue
            g, nx, ny, nz = g + b[9], nx + b[6], ny + b[7], nz + b[8]
        m = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        seen[q] = (a, nx / m, ny / m, nz / m)

    def height(q):
        if q in seen:
            return seen[q][0][0]
        return under.at[q][0] if under is not None and q in under.at else None

    tones = {}
    for (x, y), (a, nx, ny, nz) in seen.items():
        _, owner, s, w, t, v = a[:6]
        ramp, lo, hi, add, glow = skins[owner](s, w, t, v)
        lit = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]
        k = lo + (hi - lo) * max(0.0, min(1.0, 0.36 + 0.68 * lit))
        f = k - math.floor(k)
        k = math.floor(k) + (1 if f > 0.62 or f > 0.38 and BAYER[int(math.floor(w)) % 2][int(math.floor(s)) % 2] < 0.5 else 0) + add
        tones[(x, y)] = [ramp, k, glow, hi]
    for q, tone in tones.items():
        if tone[2]:
            continue
        x, y = q
        if rim and any(height((x + dx, y + dy)) is None for dx, dy in ((-1, 0), (0, -1))):        # the edge the light catches
            tone[1] = min(len(tone[0]) - 1, tone[1] + rim)
        elif bounce and seen[q][1] * 0.62 + seen[q][2] * 0.78 > 0.55 and any(height((x + dx, y + dy)) is None for dx, dy in ((1, 0), (0, 1))):
            tone[0], tone[1] = bounce, max(0, min(2, tone[1] - 1))                                # what the floor throws back
    for (x, y), (ramp, k, glow, _) in tones.items():
        plane.put(x, y, ramp[max(0 if glow else 1, min(len(ramp) - 1, k - (0 if glow else dark)))], glow)
    if core:
        plane.core |= set(tones)
    # what is behind it: a line round it where there is air or a real step, a shadow under it
    for (x, y) in tones:
        h = height((x, y))
        for dx, dy in SIDES:
            q = (x + dx, y + dy)
            if q in tones:
                if crease and h - height(q) > gap:
                    r, k, g, _ = tones[q]
                    plane.put(q[0], q[1], r[max(0, min(len(r) - 1, k - 3 - dark))], False)
                continue
            o = height(q)
            if o is None:
                plane.put(q[0], q[1], ink[1 if (dx < 0 or dy < 0) and not dark and not thin else 0])
            elif h - o > gap:
                plane.put(q[0], q[1], ink[0])
            elif crease and h - o > gap * 0.4 and below is not None and q in below.px and q not in below.glow:
                plane.put(q[0], q[1], darker(below.px[q], 2))
    if below is not None and shadow:
        for (x, y) in tones:
            if height((x, y)) - (height((x + 1, y + 1)) or 1e9) > gap:
                for n in range(1, shadow + 1):
                    q = (x + n + 1, y + n + 1)
                    if q not in tones and q in below.px and q not in plane.px and q not in below.glow:
                        plane.put(q[0], q[1], darker(below.px[q], 1))
    return tones


_ramps = []


def know(*ramps):
    """The ramps `darker` may walk down."""
    for r in ramps:
        r = [tuple(c[:3]) for c in r]
        if r not in _ramps:
            _ramps.append(r)


def darker(c, n):
    for r in _ramps:
        if c in r:
            return r[max(0, r.index(c) - n)]
    return c
