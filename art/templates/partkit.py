"""Part kit: characters built from pixel maps placed by hand and shaped limbs (D4), 0.67.0.

The method of the Mechactus Core's mech (art/bosses/mechactus/make_mechactus_form.py, the sprite the user called "perfect"), made
into a kit the Beat-Boxer, the Rat Fever's rats and the Rat King share:
  - what must read (heads, hats, chests, hands, guns) is a pixel map typed out by hand: rows of letters, each letter one colour;
  - limbs, tails and plates are shaped in code: straight bars and tubes shaded across their own axis, plates in flat facets;
  - a map that has to turn (a glove, a gun) is brought to pixels again at each angle by majority and outlined again, so nothing is
    ever a rotated sprite;
  - a pose moves whole maps by whole pixels, so a part's colours stay on the part (D4 rule 17).
Everything is in art pixels, facing left, y down, the origin on the ground between the feet; `export_planes` writes the 2x sheets.

    kit = Kit({"0": STEEL[0], ...}, [STEEL, CRIMSON])
    cv = kit.canvas()
    cv.rows(-9, -30, HEAD)
    cv.limb((3, -18), (1, -12), 5, (STEEL[7], STEEL[5], STEEL[3]))
"""
import math
import os

from PIL import Image

LIGHT = (-0.62, -0.78)
SIDES = ((1, 0), (-1, 0), (0, 1), (0, -1))


class Kit:
    """The letters of the maps ({letter: colour}), the ramps (darkest first) and the letters drawn full-bright in game."""

    def __init__(self, key, ramps, glow=""):
        self.key = {k: tuple(c[:3]) for k, c in key.items()}
        self.ramps = [[tuple(c[:3]) for c in r] for r in ramps]
        self.glow = glow
        self.where = {}
        for r in self.ramps:
            for i, c in enumerate(r):
                self.where.setdefault(c, (r, i))

    def shade(self, col, d):
        """A colour `d` steps up or down its own ramp."""
        if d == 0 or col not in self.where:
            return col
        ramp, i = self.where[col]
        return ramp[max(0, min(len(ramp) - 1, i + d))]

    def canvas(self, dark=0):
        return Canvas(self, dark)


def check(rows, name=""):
    """Every row of a map as wide as the first (typed by hand: a slip shows here, not as a sheared sprite)."""
    widths = [len(r) for r in rows]
    if len(set(widths)) != 1:
        raise ValueError("map %s: rows %s" % (name, widths))
    return rows


def mirror(rows):
    return tuple(r[::-1] for r in rows)


class Canvas:
    """Pixels by position and which of them glow. `dark`: every colour put on it goes that many steps down its ramp (a far plane)."""

    def __init__(self, kit, dark=0):
        self.kit, self.dark = kit, dark
        self.px, self.lamp = {}, set()

    def put(self, x, y, col, lamp=False, dark=None):
        q = (int(x), int(y))
        d = self.dark if dark is None else dark
        self.px[q] = tuple(col) if lamp or d == 0 else self.kit.shade(tuple(col), -d)
        if lamp:
            self.lamp.add(q)
        else:
            self.lamp.discard(q)

    def dot(self, x, y, ch):
        self.put(x, y, self.kit.key[ch], ch in self.kit.glow)

    def erase(self, x, y):
        self.px.pop((x, y), None)
        self.lamp.discard((x, y))

    def rows(self, x0, y0, rows, dark=None, only=None):
        """A map with its top-left at (x0, y0); letters not in the key are skipped; `only`: a test (x, y) -> bool for clipping."""
        x0, y0 = int(math.floor(x0 + 0.5)), int(math.floor(y0 + 0.5))
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch in self.kit.key and (only is None or only(x0 + dx, y0 + dy)):
                    self.put(x0 + dx, y0 + dy, self.kit.key[ch], ch in self.kit.glow, dark)

    def over(self, other, dx=0, dy=0):
        for (x, y), c in other.px.items():
            q = (x + dx, y + dy)
            self.px[q] = c
            if (x, y) in other.lamp:
                self.lamp.add(q)
            else:
                self.lamp.discard(q)

    # shaped parts ----------------------------------------------------------------------------------------------------

    def _outline(self, body, col, lit=None):
        for (x, y) in body:
            for dx, dy in SIDES:
                q = (x + dx, y + dy)
                if q not in body:
                    self.put(q[0], q[1], lit if lit is not None and (dx, dy) in ((-1, 0), (0, -1)) else col)

    def tube(self, pts, widths, cols, outline, lit=None, rings=None):
        """A round bar or tail along a polyline: `widths` at each point, `cols` across it from its lit side to its far one;
        `rings` (every, steps): a segment line that many steps darker each `every` px of length (a rat's tail, a coil)."""
        body = {}
        total = 0.0
        for k in range(len(pts) - 1):
            (ax, ay), (bx, by) = pts[k], pts[k + 1]
            ex, ey = bx - ax, by - ay
            length = math.hypot(ex, ey) or 1e-6
            ux, uy = ex / length, ey / length
            nx, ny = uy, -ux
            if nx * LIGHT[0] + ny * LIGHT[1] < 0:
                nx, ny = -nx, -ny
            ra, rb = widths[k] / 2.0, widths[k + 1] / 2.0
            r = max(ra, rb)
            for y in range(math.floor(min(ay, by) - r) - 1, math.ceil(max(ay, by) + r) + 2):
                for x in range(math.floor(min(ax, bx) - r) - 1, math.ceil(max(ax, bx) + r) + 2):
                    px, py = x + 0.5 - ax, y + 0.5 - ay
                    t = max(0.0, min(length, px * ux + py * uy))
                    dx, dy = px - ux * t, py - uy * t
                    rad = ra + (rb - ra) * t / length
                    d = math.hypot(dx, dy)
                    if d > rad:
                        continue
                    s = dx * nx + dy * ny
                    i = min(len(cols) - 1, max(0, int((rad - s) / (2 * rad) * len(cols))))
                    col = cols[i]
                    if rings and int((total + t) / rings[0]) != int((total + t + 0.999) / rings[0]):
                        col = self.kit.shade(tuple(col), -rings[1])
                    if (x, y) not in body or d / rad < body[(x, y)][1]:
                        body[(x, y)] = (col, d / rad)
            total += length
        for (x, y), (col, _) in body.items():
            self.put(x, y, col)
        self._outline(body, outline, lit)
        return set(body)

    def limb(self, a, b, w, cols, outline, lit=None):
        return self.tube([a, b], [w, w], cols, outline, lit)

    def plate(self, poly, ramp, lo, hi, bevel=2.0, outline=0, lit_outline=1, facet=None):
        """An armour plate: flat tones from its lit corner to its far one, a bright edge where it faces the light, a dark one where
        it turns away, an outline of its own ramp; `facet(x, y)` -> steps added (a seam, a fold)."""
        ramp = [tuple(c[:3]) for c in ramp]
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        body = {(x, y) for y in range(math.floor(min(ys)) - 1, math.ceil(max(ys)) + 1)
                for x in range(math.floor(min(xs)) - 1, math.ceil(max(xs)) + 1) if cover(poly, x, y) >= 0.5}
        if not body:
            return body
        along = {p: -(p[0] * LIGHT[0] + p[1] * LIGHT[1]) for p in body}
        a0, a1 = min(along.values()), max(along.values())
        for (x, y) in body:
            d, (nx, ny) = nearest_edge(poly, x + 0.5, y + 0.5)
            k = (along[(x, y)] - a0) / max(1.0, a1 - a0)
            t = 0.80 - 0.62 * k + max(0.0, 1.0 - d / bevel) * (nx * LIGHT[0] + ny * LIGHT[1]) * 0.42
            i = int(round(lo + (hi - lo) * t))
            if facet:
                i += facet(x, y)
            self.put(x, y, ramp[max(1, min(hi, i))])
        self._outline(body, ramp[outline], ramp[lit_outline])
        return body

    def turned(self, rows, grip, angle, at, outline, flip=False, dark=None):
        """A map (pointing left) turned `angle` degrees down from level round its `grip` (column, row), which lands on `at`: each art
        pixel takes the letter that covers most of it, and the outline is drawn again in the letter `outline`."""
        g = bare(rows)
        h, w = len(g), len(g[0])
        ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        r = int(math.hypot(h, w)) + 2
        px, n = {}, 6
        for y in range(int(at[1]) - r, int(at[1]) + r + 1):
            for x in range(int(at[0]) - r, int(at[0]) + r + 1):
                votes = {}
                for j in range(n):
                    for i in range(n):
                        dx, dy = x + (i + 0.5) / n - at[0], y + (j + 0.5) / n - at[1]
                        lx, ly = dx * ca - dy * sa, dx * sa + dy * ca
                        gx, gy = int(math.floor(lx + grip[0])), int(math.floor((-ly if flip else ly) + grip[1]))
                        ch = g[gy][gx] if 0 <= gx < w and 0 <= gy < h else "."
                        votes[ch] = votes.get(ch, 0) + 1
                if (n * n - votes.get(".", 0)) * 2 >= n * n:
                    votes.pop(".", None)
                    px[(x, y)] = max(votes, key=lambda c: (votes[c], c))
        for (x, y), ch in px.items():
            self.put(x, y, self.kit.key[ch], ch in self.kit.glow, dark)
        for (x, y) in px:
            for dx, dy in SIDES:
                if (x + dx, y + dy) not in px:
                    self.put(x + dx, y + dy, self.kit.key[outline], False, dark)
        return set(px)


def point(at, grip, angle, col, row, flip=False):
    """Where a point (column, row) of a map lands once `turned` like that."""
    ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    lx, ly = col - grip[0], row - grip[1]
    if flip:
        ly = -ly
    return at[0] + lx * ca + ly * sa, at[1] - lx * sa + ly * ca


def bare(rows):
    """The map without its outer outline (it is drawn again after turning)."""
    h, w = len(rows), len(rows[0])

    def empty(x, y):
        return not (0 <= x < w and 0 <= y < h) or rows[y][x] == "."

    return ["".join("." if rows[y][x] != "." and any(empty(x + dx, y + dy) for dx, dy in SIDES) else rows[y][x] for x in range(w))
            for y in range(h)]


def inside(poly, x, y):
    c = False
    n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def cover(poly, x, y, n=4):
    return sum(inside(poly, x + (i + 0.5) / n, y + (j + 0.5) / n) for i in range(n) for j in range(n)) / (n * n)


def nearest_edge(poly, x, y):
    """(distance, outward normal) of the polygon's nearest edge."""
    best = (1e9, (0.0, 0.0))
    n = len(poly)
    area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    s = 1.0 if area > 0 else -1.0
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        ex, ey = x2 - x1, y2 - y1
        length = math.hypot(ex, ey) or 1.0
        t = max(0.0, min(1.0, ((x - x1) * ex + (y - y1) * ey) / (length * length)))
        d = math.hypot(x - x1 - ex * t, y - y1 - ey * t)
        if d < best[0]:
            best = (d, (ey / length * s, -ex / length * s))
    return best


def bend(a, b, upper, lower, side):
    """Two bones from a to b: where the joint goes; `side` +1 or -1 picks which way it bends. Returns (joint, the reached end)."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy)
    reach = upper + lower - 0.05
    if d > reach:
        b = (a[0] + dx / d * reach, a[1] + dy / d * reach)
        d = reach
    d = max(abs(upper - lower) + 0.05, d)
    k = math.acos(max(-1.0, min(1.0, (upper * upper + d * d - lower * lower) / (2 * upper * d))))
    base = math.atan2(dy, dx)
    return (a[0] + upper * math.cos(base + side * k), a[1] + upper * math.sin(base + side * k)), b


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


# Images, sheets, previews ------------------------------------------------------------------------------------------------

def image(cv, w, h, ox, oy, lamps_only=False):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    for (x, y), c in cv.px.items():
        if lamps_only and (x, y) not in cv.lamp:
            continue
        if 0 <= x + ox < w and 0 <= y + oy < h:
            px[x + ox, y + oy] = tuple(c) + (255,)
    return im


def bounds(cvs):
    xs = [x for cv in cvs for x, _ in cv.px]
    ys = [y for cv in cvs for _, y in cv.px]
    return min(xs), min(ys), max(xs), max(ys)


class Cells:
    """Equal cells round every canvas given (all planes of all frames), the rig's origin at (ox, oy) in each."""

    def __init__(self, cvs, columns=1):
        x0, y0, x1, y1 = bounds([cv for cv in cvs if cv.px])
        self.ox, self.oy, self.w, self.h, self.columns = -x0, -y0, x1 - x0 + 1, y1 - y0 + 1, columns

    def grid(self, cvs, lamps_only=False):
        rows = -(-len(cvs) // self.columns)
        out = Image.new("RGBA", (self.columns * (self.w + 1), rows * (self.h + 1)), (0, 0, 0, 0))
        for i, cv in enumerate(cvs):
            out.paste(image(cv, self.w, self.h, self.ox, self.oy, lamps_only), ((i % self.columns) * (self.w + 1), (i // self.columns) * (self.h + 1)))
        if out.width * 2 > 2048 or out.height * 2 > 2048:
            raise ValueError("sheet %dx%d is past the 2048 px a texture may have" % (out.width * 2, out.height * 2))
        return out


def glow_of(planes):
    """What glows on the stacked planes, unless a nearer plane covers it."""
    out = Canvas(planes[0].kit)
    for cv in planes:
        for q in cv.px:
            out.px.pop(q, None)
            out.lamp.discard(q)
        for q in cv.lamp:
            out.px[q] = cv.px[q]
            out.lamp.add(q)
    return out


def flat(planes):
    out = Canvas(planes[0].kit)
    for cv in planes:
        out.over(cv)
    return out


def tidy(cv, keep=()):
    """Lone pixels (no 4-neighbour of their own ramp or colour, all four filled) take their commonest neighbour; hand-placed ones
    in `keep` and lamps stay."""
    where = cv.kit.where
    changes = {}
    for (x, y), c in cv.px.items():
        if (x, y) in cv.lamp or (x, y) in keep:
            continue
        near = [cv.px.get((x + dx, y + dy)) for dx, dy in SIDES]
        if None in near or c in near:
            continue
        ramp = where.get(c, (None,))[0]
        if any(where.get(n, (0,))[0] is ramp for n in near):
            continue
        changes[(x, y)] = max(set(near), key=near.count)
    cv.px.update(changes)


def sheet_preview(cvs, path, scale=8, cols=6, bgs=((36, 38, 48), (150, 178, 208)), pad=2):
    """Frames over dark and light backgrounds (D4: readable on both), numbered left to right."""
    x0, y0, x1, y1 = bounds([cv for cv in cvs if cv.px])
    w, h = x1 - x0 + 1 + pad * 2, y1 - y0 + 1 + pad * 2
    rows = -(-len(cvs) // cols)
    out = Image.new("RGB", (w * cols * scale, h * rows * scale * len(bgs)))
    for b, bg in enumerate(bgs):
        for i, cv in enumerate(cvs):
            cell = Image.new("RGBA", (w, h), bg + (255,))
            cell.alpha_composite(image(cv, w, h, -x0 + pad, -y0 + pad))
            out.paste(cell.resize((w * scale, h * scale), Image.NEAREST).convert("RGB"), ((i % cols) * w * scale, (b * rows + i // cols) * h * scale))
    out.save(path)
    print("preview", path, out.size)


def export(img, rel):
    """The 2x sheet (D4 rule 1)."""
    path = os.path.join(os.getcwd(), rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    big = img.resize((img.width * 2, img.height * 2), Image.NEAREST)
    big.save(path)
    print("wrote %s (%dx%d)" % (rel, big.width, big.height))


def cropped(cv):
    x0, y0, x1, y1 = bounds([cv])
    return image(cv, x1 - x0 + 1, y1 - y0 + 1, -x0, -y0)
