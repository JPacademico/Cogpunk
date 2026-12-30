"""The Lethal Learning Mechanism's brain as a relief (0.87.0). From the user's reference pictures: a pink brain of thick folds with a dark steel visor of an eye in its brow,
barrels behind its crown and hoses hanging from the gap between its two lower lobes. Under the skin it is a machine (his second half): the same folds in steel plate.

A fold is a line (its spine); every pixel belongs to the nearest spine, and where two spines are equally near lies a groove: so the folds fill the whole brain and the grooves
between them are one width, however they wind. A fold is round across (a tube), and the brain is round as a whole (a dome). One light from the top left, in flat bands.
Everything in art px (1x), y down, the origin in the middle of the eye.

    half(+1 or -1)  ->  Half: what every pixel of that half is (which fold, how far along and across it, how light, how near a groove)
    skin(half, torn), steel(half), glow(half, k)  ->  {(x, y): colour}
"""
import math

LIGHT = (-0.36, -0.70, 0.62)
CORTEX = [(30, 15, 32), (60, 32, 54), (94, 52, 80), (134, 80, 110), (176, 113, 142), (212, 147, 172), (242, 178, 200), (255, 214, 226)]
STEEL = [(21, 22, 28), (46, 50, 59), (61, 66, 78), (79, 85, 98), (102, 109, 123), (127, 135, 148), (155, 163, 175), (183, 191, 202), (224, 230, 236)]
GILT = [(43, 26, 14), (90, 58, 23), (114, 74, 27), (138, 93, 34), (162, 116, 42), (184, 138, 51), (205, 163, 63), (223, 185, 78), (246, 231, 161), (255, 250, 222)]
EMPEROR = [(14, 12, 24), (20, 20, 34), (26, 30, 46), (32, 40, 56), (38, 52, 66), (46, 64, 76), (58, 82, 90), (78, 108, 112), (118, 150, 150), (178, 206, 200)]
WOUND = [(44, 12, 18), (84, 20, 28), (126, 30, 36), (168, 44, 42)]

# the right half's outline and the spines of its folds (the left is its mirror image)
OUTLINE = [(0, -42), (5, -46), (13, -49), (25, -50), (36, -47), (46, -40), (54, -29), (58.5, -15), (60, 0), (58, 12), (53, 22), (46, 29), (39, 34), (38, 41), (33, 47), (23, 51), (12, 50),
           (5, 45), (2, 39), (0, 37)]
# each winds: out along the brain, round, and back again
FOLDS = [
    [(5, -41), (13, -44), (24, -45), (35, -42), (43, -35), (43, -28), (36, -28), (30, -33), (21, -36), (13, -35), (8, -33)],
    [(4, -26), (8, -27), (16, -28), (23, -27), (29, -23), (35, -20), (42, -20), (48, -23), (53, -20), (54, -13), (49, -11), (42, -13), (35, -13), (30, -14)],
    [(28, -6), (34, -5), (40, -7), (46, -4), (52, -5), (56, 0), (53, 5), (46, 4), (40, 1), (33, 3), (29, 6)],
    [(28, 13), (33, 11), (39, 9), (45, 12), (52, 13), (52, 19), (45, 21), (39, 17), (33, 18), (27, 20), (20, 22), (11, 21), (4, 21)],
    [(4, 30), (10, 29), (17, 30), (24, 29), (31, 26), (38, 27), (43, 28)],
    [(5, 37), (12, 36), (20, 37), (28, 35), (35, 36)],
    [(6, 42), (14, 42), (23, 42), (30, 40), (36, 40)],
    [(9, 47), (17, 48), (26, 46), (32, 45)],
]
THIN = {5, 6, 7}                                                                # the lower lobes' fine leaves
# short cuts into a fold from its side: from, to, half width
CUTS = [((18, -39.5), (21, -43), 0.7), ((30, -37), (33, -40.5), 0.7), ((39, -31.5), (42, -32), 0.7), ((12, -30.5), (13, -27.5), 0.6), ((36, -16.5), (38, -19.5), 0.7), ((49, -17), (52, -18), 0.7),
        ((37, -9.5), (36, -6.5), 0.6), ((49, 0.5), (52, 1), 0.7), ((44, 16.5), (47, 13.5), 0.7), ((33, 14.5), (35, 12), 0.6), ((15, 25.5), (17, 22.5), 0.7), ((30, 22.5), (28, 20.5), 0.6)]


def spline(pts, step=0.8):
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for k in range(1, len(p) - 2):
        a, b, c, d = p[k - 1], p[k], p[k + 1], p[k + 2]
        n = max(2, int(math.dist(b, c) / step))
        for i in range(n):
            t = i / n
            out.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    out.append(tuple(pts[-1]))
    return out


def inside(poly, x, y):
    c = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % len(poly)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ((dx * dx + dy * dy) or 1e-6)))
    return math.hypot(p[0] - a[0] - dx * t, p[1] - a[1] - dy * t)


class Half:
    """Every pixel of one half: fold number, px along it, -1..1 across it, 0..1 how near a groove, and its light."""

    def __init__(self, side):
        self.side = side
        shape = spline(OUTLINE, 1.5)
        self.cells = {}
        spines = [spline(f) for f in FOLDS]
        lengths = []
        for s in spines:
            run, acc = [0.0], 0.0
            for k in range(1, len(s)):
                acc += math.dist(s[k - 1], s[k])
                run.append(acc)
            lengths.append(run)
        height, info = {}, {}
        for y in range(-52, 54):
            for x in range(0, 62):
                px, py = x + 0.5, y + 0.5
                if not inside(shape, px, py):
                    continue
                best, f, at = 1e9, 0, 0
                for i, s in enumerate(spines):
                    for k, q in enumerate(s):
                        d = (q[0] - px) ** 2 + (q[1] - py) ** 2
                        if d < best:
                            best, f, at = d, i, k
                d1, d2 = math.sqrt(best), 1e9
                mine = lengths[f][at]
                for i, s in enumerate(spines):                              # the nearest other fold, or the same one after a bend
                    for k, q in enumerate(s):
                        if i == f and abs(lengths[i][k] - mine) < 13.0 + d1:
                            continue
                        d2 = min(d2, (q[0] - px) ** 2 + (q[1] - py) ** 2)
                d2 = math.sqrt(d2)
                edge = 1e9
                for k in range(len(shape) - 1):
                    if shape[k][0] > 0.6 or shape[k + 1][0] > 0.6:
                        edge = min(edge, seg((px, py), shape[k], shape[k + 1]))
                half_gap = (d2 - d1) * 0.5                                  # px to the groove between the two folds
                gap = min(half_gap, edge + 1.2, px + 0.6)                   # ... to the outside, and to the cleft in the middle
                for a, b, w in CUTS:
                    gap = min(gap, max(0.0, seg((px, py), a, b) - w))
                r = min(5.2, d1 + gap)
                t = max(0.0, min(1.0, 1.0 - gap / max(0.5, r)))             # 0 on the crest, 1 in the groove
                height[(x, y)] = 5.4 * math.sqrt(max(0.0, 1.0 - t * t))
                q = spines[f][at]
                n = spines[f][min(len(spines[f]) - 1, at + 1)]
                o = spines[f][max(0, at - 1)]
                tx, ty = n[0] - o[0], n[1] - o[1]
                ln = math.hypot(tx, ty) or 1.0
                if edge < 1.9 and half_gap < 1.5 and y < 44 or edge < 1.0 and half_gap < 2.4 and y < 44:
                    height.pop((x, y))                                      # lumpy: every groove bites into the outline
                    continue
                info[(x, y)] = (f, lengths[f][at], ((px - q[0]) * -ty + (py - q[1]) * tx) / ln, gap, edge)
        for (x, y), h in height.items():
            def at(i, j):
                return height.get((x + i, y + j), 0.0)
            gx, gy = (at(1, 0) - at(-1, 0)) * 0.5, (at(0, 1) - at(0, -1)) * 0.5
            dx, dy = (x + 0.5) / 60.0, (y + 0.5 - 1) / 52.0                 # the whole brain's dome
            nx, ny, nz = -gx * 1.0 + dx * 0.55, -gy * 1.0 + dy * 0.95, 1.0
            nx *= side
            ln = math.sqrt(nx * nx + ny * ny + nz * nz)
            light = max(0.0, (nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]) / ln)
            f, s, v, gap, edge = info[(x, y)]
            self.cells[(x if side > 0 else -1 - x, y)] = (f, s, v, gap, edge, light)


def bayer(x, y):
    return ((0.0, 0.5), (0.75, 0.25))[y & 1][x & 1]


def band(v, n, x, y, dither=0.16):
    """A level 0..1 as one of n bands, a checker only where two meet."""
    f = max(0.0, min(0.9999, v)) * n
    i = int(f)
    k = f - i
    if k > 1.0 - dither and i + 1 < n and bayer(x, y) > 0.4:
        i += 1
    return i


def noise(x, y, s=0):
    h = (x * 374761393 + y * 668265263 + s * 144665) & 0xFFFFFFFF
    h = (h ^ (h >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def rolling(x, y, s=0):
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = noise(ix, iy, s) * (1 - fx) + noise(ix + 1, iy, s) * fx
    b = noise(ix, iy + 1, s) * (1 - fx) + noise(ix + 1, iy + 1, s) * fx
    return a * (1 - fy) + b * fy


def skin(half):
    out = {}
    for (x, y), (f, s, v, gap, edge, light) in half.cells.items():
        n = len(CORTEX)
        if gap < 0.75:
            i = 1 if light > 0.35 else 0
        else:
            i = 1 + band((light - 0.16) / 0.80, n - 1, x, y)
            if gap < 1.6:
                i = max(1, i - 1)
            if gap > 2.6 and abs(math.sin(s * 0.55 + f * 1.7) * 2.2 - v) < 0.5 and noise(int(s / 3), f, 3) > 0.45:
                i = max(1, i - 1)                                        # a fine vein along the fold
        out[(x, y)] = CORTEX[max(0, min(n - 1, i))]
    return out


RING, RING_WIDE = 15.0, 2.6                                   # a brass coupling every so many px of a conduit


def steel(half):
    """The same folds as conduits of dark plate, coupled in brass; the lower lobes are cooling fins."""
    out = {}
    for (x, y), (f, s, v, gap, edge, light) in half.cells.items():
        n = len(STEEL)
        k = (light - 0.14) / 0.84
        if gap < 0.75:
            out[(x, y)] = STEEL[0]
            continue
        i = 1 + band(k * 0.80, n - 1, x, y, 0.10)
        if gap > 3.0 and k > 0.80:
            i = 8                                                       # the light runs along the crest
        ramp, at = STEEL, (s + f * 4.0) % RING
        if f in THIN:
            i = max(1, i - 1)
        elif at < RING_WIDE:
            ramp, i = GILT, max(1, min(9, 1 + band(k * 0.86, 8, x, y, 0.0)))
        elif at < RING_WIDE + 0.9 or at > RING - 0.9:
            i = max(1, i - 3)
        elif abs(at - (RING + RING_WIDE) * 0.5) < 0.5:
            i = max(1, i - 2)                                           # the seam half way
        out[(x, y)] = ramp[max(0, min(len(ramp) - 1, i))]
    return out


# where the skin gives first: middle, how eager
WOUNDS = [((30, -43), 1.0), ((-36, 16), 0.9), ((-15, -31), 0.62), ((46, 3), 0.6), ((14, 26), 0.5), ((-47, -8), 0.55), ((-26, -45), 0.4), ((48, -28), 0.42), ((-22, 44), 0.42), ((27, 40), 0.36)]


def give(x, y):
    """How soon the skin here tears, 0..1 (1 first)."""
    best = 0.0
    for (wx, wy), eager in WOUNDS:
        d = math.hypot((x - wx) * 0.85, (y - wy) * 1.1)
        best = max(best, eager - d * 0.030)
    return best + (rolling(x / 5.0, y / 4.0, 5) - 0.5) * 0.24


TEARS = [0.86, 0.56, 0.24, -0.10]                              # his skin whole (but for a hole or two), and three pictures of it tearing


def torn(half, stage):
    """The skin with what of the machine shows through it at a stage (0..3); 4: all of it."""
    metal = steel(half)
    if stage >= len(TEARS):
        return metal
    out, limit = skin(half), TEARS[stage]
    bare = {q for q in out if give(*q) > limit}
    for q in bare:
        out[q] = metal[q]
    for (x, y) in list(out):
        if (x, y) in bare:
            if (x, y - 1) in out and (x, y - 1) not in bare or (x - 1, y) in out and (x - 1, y) not in bare:
                out[(x, y)] = STEEL[0]                                  # the skin's shadow on the metal
            continue
        by = [(i, j) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + i, y + j) in bare]
        if by:
            out[(x, y)] = CORTEX[7] if (0, 1) in by or (1, 0) in by else WOUND[2]
    return out


def spill(half):
    """What of the eye's light falls on the folds round it: 0..1 a pixel, by how much each faces it."""
    out = {}
    for (x, y), (f, s, v, gap, edge, light) in half.cells.items():
        dx, dy = (x + 0.5) / 30.0, (y + 0.5) / 23.0
        d = math.hypot(dx, dy)
        if d < 0.75 or d > 2.1 or gap < 0.75:
            continue
        def h(i, j):
            c = half.cells.get((x + i, y + j))
            if not c:
                return 0.0
            t = max(0.0, 1.0 - c[3] / 4.6)
            return 5.0 * math.sqrt(max(0.0, 1.0 - t * t))
        gx, gy = (h(1, 0) - h(-1, 0)) * 0.5, (h(0, 1) - h(0, -1)) * 0.5
        ln = math.hypot(x, y) or 1.0
        faces = (gx * x + gy * y) / ln                                  # the slope that looks towards the eye
        k = max(0.0, min(1.0, faces * 0.9 + 0.12)) * max(0.0, 1.0 - (d - 0.75) / 1.35)
        if k > 0.10:
            out[(x, y)] = k
    return out


def grooves(half, frame, frames=8):
    """The light in the grooves of the steel brain: pulses that run outwards from the eye. 0..1 a pixel."""
    out = {}
    for (x, y), (f, s, v, gap, edge, light) in half.cells.items():
        if gap >= 0.75 or edge < 1.2 or abs(x + 0.5) < 1.5:
            continue
        d = math.hypot(x / 60.0, y / 50.0)
        wave = (d * 2.0 - frame / frames + 0.12 * math.sin(math.atan2(y, x) * 3)) % 1.0
        out[(x, y)] = 0.42 + 0.58 * max(0.0, 1.0 - min(wave, 1.0 - wave) * 5.0)
    return out


if __name__ == "__main__":
    import sys
    from PIL import Image
    out = sys.argv[1]
    w, h = 124, 108
    big = Image.new("RGB", (w * 2 * 6 + 20, h * 6), (58, 60, 78))
    halves = [Half(1), Half(-1)]
    for k, paint in enumerate((skin, steel)):
        im = Image.new("RGB", (w, h), (58, 60, 78))
        for hf in halves:
            for (x, y), c in paint(hf).items():
                im.putpixel((x + w // 2, y + 54), c)
        big.paste(im.resize((w * 6, h * 6), Image.NEAREST), (k * (w * 6 + 20), 0))
    big.save(out)
