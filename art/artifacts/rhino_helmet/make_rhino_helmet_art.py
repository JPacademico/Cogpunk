"""The Rhino Helmet (D4). Run from the repo root:

    python -P art/artifacts/rhino_helmet/make_rhino_helmet_art.py [--preview FILE] [--no-export]

Redrawn in 0.71.0 (user, with a picture: "redesign rhino helmet, it should look a bit more cooler"), after the picture's ideas, none of its pixels: a
sleek dark side view. Two horns like blades, sharp to a needle: the long one leaves the brow, dips forward and sweeps straight up, its outer edge
catching the light; the short one stands behind it and leans over it, a barb on its back. A pale polished plate between them, a brow that
cuts down over a slanted slit of gold light, and under it plates that fan down round the neck, faceted, each edged in silver. The colours stay
Bezorro's (violet shell, teal plates, silver, gold), the darker half of them. 0.70.0's is in previous/.

Outputs (Content/Bosses/Bezorro/Items/): RhinoHelmet.png the item (facing right), RhinoHelmet_Head.png the helm worn (20 frames of 20 x 28 art px,
a pixel higher on a step as vanilla's: frames 7-9 and 14-16), RhinoHelmet_Horns.png the horns alone in a cell with 8 art px of room at the sides and 17
above that frame (RhinoHornsLayer: they stand taller than it).
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("../../templates", "../../bosses/bezorro", "../../bosses/trashtr0m"):
    sys.path.insert(0, os.path.join(HERE, d))
from bezorro_model import CHITIN, GOLD, INK, PEWTER, TEAL  # noqa: E402
from partkit import export  # noqa: E402

OUT = "Content/Bosses/Bezorro/Items/RhinoHelmet"
FRAME_X, FRAME_Y, CELL_W, CELL_H = 8, 17, 36, 45
# 0.72.0 (user: "the rhino healm looks cooler but it is too big, decrease its size a bit"): 0.70 and 0.78 before, the horns whole
WORN, ITEM, HORNS = 0.60, 0.62, 0.78
N = 5                                                          # samples a pixel, each way


def spline(pts, steps=14):
    """A smooth line through the points, each with its width: [(x, y, w)]."""
    out, n = [], len(pts)
    for i in range(n - 1):
        p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(n - 1, i + 2)]
        for k in range(steps):
            t = k / steps
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3) for a, b, c, e in zip(p0, p1, p2, p3)))
    return out + [pts[-1]]


def blade(px, pts, tones, scale=1.0, at=(0.0, 0.0)):
    """A horn: a curve that tapers to a needle. `tones`: colours from its left edge (as it runs) to its right one, the first and the last of
    them its edges."""
    line = [(x * scale + at[0], y * scale + at[1], w * scale) for x, y, w in spline(pts)]
    votes = {}
    x0, x1 = min(p[0] - p[2] for p in line), max(p[0] + p[2] for p in line)
    y0, y1 = min(p[1] - p[2] for p in line), max(p[1] + p[2] for p in line)
    for y in range(int(math.floor(y0)) - 1, int(math.ceil(y1)) + 2):
        for x in range(int(math.floor(x0)) - 1, int(math.ceil(x1)) + 2):
            for j in range(N):
                for i in range(N):
                    qx, qy = x + (i + 0.5) / N, y + (j + 0.5) / N
                    best = None
                    for (ax, ay, aw), (bx, by, bw) in zip(line, line[1:]):
                        ex, ey = bx - ax, by - ay
                        m = ex * ex + ey * ey or 1e-9
                        t = max(0.0, min(1.0, ((qx - ax) * ex + (qy - ay) * ey) / m))
                        dx, dy, w = qx - ax - ex * t, qy - ay - ey * t, aw + (bw - aw) * t
                        d = math.hypot(dx, dy)
                        if d <= w / 2 and (best is None or d < best[0]):
                            best = d, (ex * dy - ey * dx) / math.sqrt(m) / max(0.3, w / 2)
                    if best:
                        votes.setdefault((x, y), []).append(best[1])
    cells = {}
    for q, v in votes.items():
        if len(v) * 2 >= N * N:
            s = max(0.0, min(0.999, (sum(v) / len(v) + 1) / 2))
            cells[q] = tones[int(s * len(tones))]
    trim(cells)
    outline(cells)
    px.update(cells)


def trim(cells):
    """Takes off the pixels that stick out of a shape's side alone (never its point)."""
    for x, y in list(cells):
        beside = ((x + 1, y) in cells) + ((x - 1, y) in cells)
        if beside == 1 and (x, y - 1) not in cells and (x, y + 1) not in cells and (x, y) != min(cells, key=lambda q: (q[1], q[0])):
            del cells[(x, y)]


def outline(cells, ink=INK):
    for (x, y) in list(cells):
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            cells.setdefault(q, ink)


C, P, T, G = CHITIN, PEWTER, TEAL, GOLD

# the helm as facets, in units of about a pixel, facing right: each part is its own ink outline round flat planes of colour, back to front
PLATES = (                                                     # the neck: plates that fan down and back, each with a lit plane and a silver edge
    (((3.6, 13.0), (8.0, 14.6), (5.6, 24.0), (0.6, 20.4)), ((3.6, 15.0), (6.4, 16.0), (4.6, 21.0), (2.2, 19.2))),
    (((7.4, 14.6), (11.8, 15.4), (10.8, 26.6), (5.0, 24.2)), ((8.2, 17.0), (10.6, 17.4), (10.0, 23.4), (7.0, 22.4))),
    (((11.4, 15.4), (15.6, 15.8), (15.8, 27.2), (10.4, 26.8)), ((12.4, 17.4), (14.6, 17.6), (14.6, 24.0), (12.0, 23.8))),
    (((15.2, 15.6), (19.6, 15.2), (21.4, 24.4), (15.6, 27.2)), ((16.2, 17.2), (18.2, 17.0), (19.0, 22.6), (16.6, 23.8))),
)
SKULL = (((3.0, 11.4), (4.6, 7.6), (9.4, 5.2), (14.4, 6.4), (20.6, 9.2), (22.4, 13.2), (17.6, 14.4), (12.0, 12.0), (8.6, 15.6), (4.4, 15.0)),
         (((4.6, 7.6), (9.4, 5.2), (14.4, 6.4), (9.6, 10.2), (3.6, 10.4)), C[4]),
         (((9.6, 10.2), (14.4, 6.4), (20.6, 9.2), (22.0, 12.4), (17.4, 12.2), (12.0, 10.2)), C[3]),
         (((14.4, 6.4), (20.6, 9.2), (21.4, 10.8), (15.0, 8.8)), C[4]))
CREST = (((8.0, 7.4), (9.0, 1.4), (12.6, 0.2), (16.4, 3.2), (19.6, 9.0), (13.0, 8.4)),            # the pale plate between the horns
         (((8.0, 7.4), (9.0, 1.4), (12.6, 0.2), (12.2, 5.0)), P[9]), (((12.2, 5.0), (12.6, 0.2), (16.4, 3.2), (15.4, 6.2)), P[8]),
         (((12.2, 5.0), (15.4, 6.2), (16.4, 3.2), (19.6, 9.0), (13.0, 8.4)), P[6]), (((8.0, 7.4), (12.2, 5.0), (13.0, 8.4)), P[5]))
FACE = ((11.0, 12.0), (17.6, 14.2), (22.2, 13.4), (21.0, 16.6), (15.4, 17.2), (10.4, 15.4))          # the dark under the brow
FRONT = ((16.6, 9.8, 6.8), (22.0, 8.4, 6.0), (26.6, 4.4, 5.0), (28.8, -1.6, 3.9), (28.8, -7.8, 2.7), (27.2, -14.6, 0.9))
BACK = ((7.6, 8.4, 6.2), (5.4, 3.0, 5.6), (5.8, -2.2, 4.4), (8.6, -7.0, 3.2), (13.8, -10.8, 1.1))
BACK_TONES = (C[7], C[5], C[3], C[2], C[1])                    # the short horn's back edge in the light, its front in shadow
FRONT_TONES = (C[1], C[2], C[2], C[4], C[7])                   # the long horn dark, its outer edge a line of light


def inside(poly, x, y):
    hit, n = False, len(poly)
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            hit = not hit
    return hit


def cover(poly, scale, at):
    """The pixels a shape covers at least half of."""
    q = [(x * scale + at[0], y * scale + at[1]) for x, y in poly]
    x0, x1, y0, y1 = min(x for x, _ in q), max(x for x, _ in q), min(y for _, y in q), max(y for _, y in q)
    out = set()
    for y in range(int(math.floor(y0)), int(math.ceil(y1)) + 1):
        for x in range(int(math.floor(x0)), int(math.ceil(x1)) + 1):
            if sum(inside(q, x + (i + 0.5) / N, y + (j + 0.5) / N) for j in range(N) for i in range(N)) * 2 >= N * N:
                out.add((x, y))
    return out


def helm(scale, at, neck=1.0):
    """The helm's pixels: the neck plates from the back one on (`neck`: how long they hang), the dark of the face with its slit, the crest plate, the
    skull with its brow."""
    px = {}
    for shape, lit in PLATES:
        shape, lit = ([(x, y if y < 15.4 else 15.4 + (y - 15.4) * neck) for x, y in q] for q in (shape, lit))
        body = cover(shape, scale, at)
        cells = {q: T[2] for q in body}
        for q in cover(lit, scale, at) & body:
            cells[q] = T[4]
        for x in {x for x, _ in body}:                         # a silver edge along the bottom, a lit front edge
            low = max(y for xx, y in body if xx == x)
            cells[(x, low)] = P[8]
        for y in {y for _, y in body}:
            if cells[(max(x for x, yy in body if yy == y), y)] != P[8]:
                cells[(max(x for x, yy in body if yy == y), y)] = T[1]
        outline(cells)
        px.update(cells)
    face = {q: C[1] for q in cover(FACE, scale, at)}
    outline(face)
    px.update(face)
    for part in (CREST, SKULL):
        body = cover(part[0], scale, at)
        cells = {q: C[2] if part is SKULL else P[6] for q in body}
        for shape, tone in part[1:]:
            for q in cover(shape, scale, at) & body:
                cells[q] = tone
        if part is SKULL:
            brow = int(math.floor(12.6 * scale + at[0]))
            for x in {x for x, _ in body}:                     # light along its ridge, and along the brow that cuts down over the eye
                ys = [y for xx, y in body if xx == x]
                cells[(x, min(ys))] = C[6]
                if x >= brow and max(ys) > min(ys):
                    cells[(x, max(ys))] = C[7]
        outline(cells)
        px.update(cells)
    return px


def slit(px, x, y, n):
    """The eyes: a line of gold light that cuts down towards the front under the brow, brightest at its end, a silver line under it."""
    for k in range(n):
        q = (x + k, y + (k + 1) // 3)
        px[q] = G[2] if k == 0 else G[4] if k < n - 1 else G[5]
        px[(q[0], q[1] - 1)] = INK
        px[(q[0], q[1] + 1)] = INK
    px[(x + n, y + n // 3)] = INK


def horn(points, tall):
    """A horn's line with its part over the brow `tall` times as long, no thinner than two pixels at its root."""
    return [(x, y if y > 6 else 6 + (y - 6) * tall, w * (1.08 if w > 2 else 1.4)) for x, y, w in points]


def item():
    px, s, at = {}, ITEM, (0.0, 0.0)
    blade(px, horn(BACK, HORNS), BACK_TONES, s, at)
    blade(px, horn(FRONT, HORNS), FRONT_TONES, s, at)
    px.update(helm(s, at, 0.80))
    slit(px, 8, 9, 4)
    return picture(px)


def worn():
    """(the helm in its frame, the horns in their cell)."""
    s, at = WORN, (2.8, -0.6)
    up = {}
    blade(up, horn(BACK, HORNS), BACK_TONES, s, at)
    blade(up, horn(FRONT, HORNS), FRONT_TONES, s, at)
    low = helm(s, at, 0.62)                                    # they stop at the shoulders: the breastplate shows
    slit(low, 11, 7, 3)
    for q in list(up):                                         # their roots go into the helm
        if q in low:
            del up[q]
    for q in [q for q in low if q[1] < 1]:                     # what stands over the head's frame (a step lifts it a pixel) goes with the horns
        up[q] = low.pop(q)
    return low, up


def picture(px, w=None, h=None, ox=None, oy=None):
    if w is None:
        xs, ys = [x for x, _ in px], [y for _, y in px]
        w, h, ox, oy = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1, -min(xs), -min(ys)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for (x, y), c in px.items():
        if 0 <= x + ox < w and 0 <= y + oy < h:
            im.putpixel((x + ox, y + oy), tuple(c) + (255,))
    return im


def sheets():
    low, up = worn()
    head = Image.new("RGBA", (20, 28 * 20), (0, 0, 0, 0))
    for k in range(20):
        head.alpha_composite(picture(low, 20, 28, 0, -1 if k in (7, 8, 9, 14, 15, 16) else 0), (0, k * 28))
    return head, picture(up, CELL_W, CELL_H, FRAME_X, FRAME_Y)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--no-export", action="store_true")
    a = ap.parse_args()
    icon, (head, up) = item(), sheets()
    if a.preview:
        z = 14
        out = Image.new("RGB", ((34 + 36 + 36) * z, 46 * z), (70, 74, 92))
        for k, bg in enumerate(((70, 74, 92), (150, 178, 208))):
            t = Image.new("RGBA", (36, 46), bg + (255,))
            t.alpha_composite(head.crop((0, 0, 20, 28)), (FRAME_X, FRAME_Y))
            t.alpha_composite(up, (0, 0))
            out.paste(t.resize((36 * z, 46 * z), Image.NEAREST).convert("RGB"), ((34 + 36 * k) * z, 0))
        t = Image.new("RGBA", (34, 46), (70, 74, 92, 255))
        t.alpha_composite(icon, (2, 4))
        out.paste(t.resize((34 * z, 46 * z), Image.NEAREST).convert("RGB"), (0, 0))
        out.save(a.preview)
        print("preview", a.preview, out.size, "icon", icon.size)
    if not a.no_export:
        export(icon, OUT + ".png")
        export(head, OUT + "_Head.png")
        export(up, OUT + "_Horns.png")


if __name__ == "__main__":
    main()
