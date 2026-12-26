"""The Blob's body (0.79.0, user: "add a new rare mini boss enemy that can spawn on this area called "Blob" a caustic slime creature that traps the player inside him
on contact"): what one pose of it looks like. `make_blob_art.py` moves it and writes its sheets.

What the repository's sludge became once it had eaten the people who looked after it. A heap of caustic gel, dark at its edges like deep water and lit from inside by
its core, a coal that burns in the ribs of the last keeper: a skull, a cage of ribs, an arm that still reaches, a drum it could not digest, all hanging in it. No
face of its own: what looks at you is what it ate.

The gel is one smooth surface (a union of lobes that melt into each other), so whatever it does it stays one liquid thing. Four layers, back to front, because the
game puts a player inside it:
    gel    its body, drawn half transparent over whoever is in it (all of its pixels are opaque here: the code makes them thin)
    inner  what hangs in it
    skin   its edge, its wet highlights, its drops
    glow   what burns, at full brightness whatever the light

Facing left, y down, the origin on the ground under its middle. Everything at 1x (art px).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from relief import noise, rolling, smooth  # noqa: E402
from rig import RAMP  # noqa: E402

GHOST, FELL, AMBER, BELLY, FROG, OLIVE, IVORY, EMBER, GILT, STEEL, COPPER = ([tuple(c[:3]) for c in RAMP[k]] for k in ("ghost", "fellfire", "amber", "belly", "frog", "olive", "ivory", "ember", "gilt", "steel", "copper"))
GEL = [GHOST[0], FELL[0], GHOST[1], FELL[1], FELL[2], FELL[3], FELL[4], FELL[5], FELL[6], FELL[7]]      # deep water, then acid, then light
LIGHT = (-0.50, -0.70, 0.52)
_n = math.sqrt(sum(c * c for c in LIGHT))
LIGHT = tuple(c / _n for c in LIGHT)
SIDES = ((-1, 0), (0, -1), (1, 0), (0, 1))
DITHER = ((0.0, 0.5), (0.75, 0.25))

# ---- what it ate, as letters ---------------------------------------------------------------------------------------------------------------------

BONE = {"o": FELL[0], "0": BELLY[0], "1": BELLY[1], "2": BELLY[2], "3": BELLY[3], "4": BELLY[4], "5": BELLY[5], "k": GHOST[0], "e": AMBER[3], "E": AMBER[5], "r": AMBER[1]}

SKULL = (
    "....oooooo....",
    "..oo344433oo..",
    ".o34555443320o",
    "o345554443321o",
    "o445544433321o",
    "o444443333221o",
    "o3222332223210",
    "okkkk23kkk3210",
    "okEekk2kEek210",
    "okeekk2keek21o",
    "o3kkk33kkk321o",
    ".o33k1k333310.",
    ".o23k0k23310o.",
    "..o2323232o...",
)
TEETH = (
    ".04k4k4k31o..",
    "..k.k.k.k....",
)
JAW = (
    ".k4k4k4k33o..",
    "o34343433321o",
    ".o3333332210.",
    "..ooo2221oo..",
    ".....ooo.....",
)
DRUM_KEY = {"o": GHOST[0], "1": OLIVE[1], "2": FROG[3], "3": FROG[4], "4": FROG[5], "5": FROG[6], "6": FROG[7], "7": IVORY[4], "k": GHOST[0], "r": COPPER[3], "R": COPPER[2]}
DRUM = (
    "...oooooooo...",
    "..o677766543o.",
    ".o66677665432o",
    ".oo5566665431o",
    "o6oooooooooo2o",
    "okkkkkkkkkkkko",
    "o677766665532o",
    "o6777kk665532o",
    "o6777kk665432o",
    "o677kkkk65432o",
    "o677kkkk55321o",
    "o67kkkkkk532ro",
    "o67kkkkkk43r1o",
    "o67776665r432o",
    "okkkkkkkkkkkko",
    ".o677665rR43o.",
    ".o56666554R1o.",
    "..oooooooooo..",
)
COG_KEY = {"o": GHOST[0], "1": OLIVE[1], "2": FROG[3], "3": FROG[4], "4": FROG[5], "5": FROG[6], "6": FROG[7]}
COG = (
    "..o6o5o..",
    "o6o55o4o.",
    "o5655445o",
    ".o5ooo4o.",
    "655o.o433",
    ".o4ooo3o.",
    "o5444332o",
    "o4o33o2o.",
    "..o3o2o..",
)
HAND = (
    "4.4..3..",
    "34.4.3..",
    ".343o32.",
    "4o343321",
    ".4433321",
    "...o321o",
)


def check():
    for name, m in (("SKULL", SKULL), ("TEETH", TEETH), ("JAW", JAW), ("DRUM", DRUM), ("COG", COG), ("HAND", HAND)):
        if len({len(r) for r in m}) != 1:
            raise SystemExit("%s: rows of %s" % (name, [len(r) for r in m]))


check()


class Coat:
    """Pixels of one layer."""

    def __init__(self):
        self.px = {}

    def put(self, x, y, c):
        self.px[(int(math.floor(x)), int(math.floor(y)))] = tuple(c[:3])


def stamp(coat, rows, key, at, angle=0.0, only=None, flip=False, sink=0):
    """A map of letters with its middle at `at`, turned by `angle`: every pixel takes the commonest letter of what falls in it. `only`: where it may show. `sink`: steps
    further down in the dark."""
    w, h = len(rows[0]), len(rows)
    angle = round(angle / 0.11) * 0.11                       # and by few, big steps
    if flip:
        rows = tuple(r[::-1] for r in rows)
    c, s = math.cos(angle), math.sin(angle)
    r = math.hypot(w, h) / 2 + 1
    ss = 1 if abs(angle) < 1e-6 else 4
    cx, cy = math.floor(at[0]) + (w % 2) * 0.5, math.floor(at[1]) + (h % 2) * 0.5        # by whole pixels, or it would crawl
    for y in range(math.floor(cy - r), math.ceil(cy + r)):
        for x in range(math.floor(cx - r), math.ceil(cx + r)):
            if only is not None and not only(x, y):
                continue
            seen = {}
            for j in range(ss):
                for i in range(ss):
                    dx, dy = x + (i + 0.5) / ss - cx, y + (j + 0.5) / ss - cy
                    u, v = math.floor(dx * c + dy * s + w / 2), math.floor(-dx * s + dy * c + h / 2)
                    ch = rows[v][u] if 0 <= u < w and 0 <= v < h else "."
                    seen[ch] = seen.get(ch, 0) + 1
            ch = max(seen, key=lambda q: (seen[q], q))
            if ch in key:
                coat.put(x, y, deeper(key[ch], sink) if sink else key[ch])


def deeper(c, n):
    for ramp in (BELLY, FROG, OLIVE, AMBER):
        if c in ramp:
            return ramp[max(0, ramp.index(c) - n)]
    return c


def bone(coat, a, b, thick=1.3, only=None, sink=0):
    """A long bone: a shaft, lit from above, with a knob at each end."""
    a, b = tuple(round(v * 2) / 2 for v in a), tuple(round(v * 2) / 2 for v in b)
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(dx, dy) or 1e-6
    ux, uy = dx / ln, dy / ln
    body = {}
    for y in range(math.floor(min(a[1], b[1]) - 4), math.ceil(max(a[1], b[1]) + 4)):
        for x in range(math.floor(min(a[0], b[0]) - 4), math.ceil(max(a[0], b[0]) + 4)):
            px, py = x + 0.5 - a[0], y + 0.5 - a[1]
            t = max(0.0, min(ln, px * ux + py * uy))
            d = math.hypot(px - ux * t, py - uy * t)
            r = thick + 0.9 * max(0.0, 1.0 - min(t, ln - t) / 2.2)
            if d <= r:
                body[(x, y)] = (-(px * uy - py * ux) if ux < 0 else px * uy - py * ux) / r
    for (x, y), v in body.items():
        if only is None or only(x, y):
            k = 4 if v > 0.35 else 3 if v > -0.35 else 2
            coat.put(x, y, BELLY[max(0, k - sink)])
    for (x, y) in body:
        for ox, oy in SIDES:
            q = (x + ox, y + oy)
            if q not in body and (only is None or only(*q)):
                coat.put(q[0], q[1], FELL[0])


def ribs(at, angle, fire, sink=0, size=1.0):
    """The cage of a chest round the core: (what is behind the fire, what is before it), each {(x, y): colour}. Every rib goes round: its far half dark behind the fire, its
    near half pale before it, with a dark edge under it; a spine at the back, a breastbone at the front."""
    back, front = Coat(), Coat()
    at, angle = (math.floor(at[0]) + 0.5, math.floor(at[1]) + 0.5), round(angle / 0.11) * 0.11
    c, s = math.cos(angle), math.sin(angle)

    def on(u, v):
        return at[0] + (u * c - v * s) * size, at[1] + (u * s + v * c) * size
    for k in range(15):                                       # the spine, over and under the cage
        x, y = on(3.2 + 0.5 * math.sin(k * 0.5), -10.5 + k * 1.5)
        for i, tone in ((0, 3), (1, 1)):
            back.put(x + i, y, BELLY[max(0, (tone if k % 2 else tone - 1) - sink)])
    for n, (v, wide) in enumerate(((-7.0, 6.2), (-3.6, 8.0), (-0.2, 8.6), (3.2, 8.2), (6.6, 6.6))):
        for i in range(56):
            a = i / 56 * math.tau
            u, w = math.cos(a) * wide, v + math.sin(a) * 2.0 + 0.10 * abs(math.cos(a)) * wide - 0.6
            x, y = on(u, w)
            if math.sin(a) < -0.12:
                back.put(x, y, BELLY[max(0, 1 - sink)])
            else:
                q = (int(math.floor(x)), int(math.floor(y)))
                front.put(x, y + 1, front.px.get((q[0], q[1] + 1), FELL[0]))
                front.put(x, y, BELLY[max(1, (4 if u < -wide * 0.35 else 3 if u < wide * 0.45 else 2) - sink)])
    for k in range(13):
        x, y = on(-3.4, -7.4 + k)
        front.put(x, y, BELLY[max(1, (4 if k % 3 else 3) - sink)])
    return back.px, front.px


# ---- the gel -------------------------------------------------------------------------------------------------------------------------------------

def smin(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * 0.25


def surface(lobes, x, y, k=7.0, floor=0.0, rough=0.0, phase=0.0):
    """How far (x, y) is from its skin (negative: inside). `lobes`: ellipses (x, y, rx, ry) that melt into each other over `k` px; nothing of it goes under `floor`
    (None: it is in the air)."""
    d = 1e9
    for cx, cy, rx, ry in lobes:
        u, v = (x - cx) / rx, (y - cy) / ry
        e = (math.hypot(u, v) - 1.0) * min(rx, ry)
        d = e if d > 1e8 else smin(d, e, k)
    if rough:
        a = math.atan2(y + 20.0, x)
        d += rough * (math.sin(a * 5 + phase) * 0.6 + math.sin(a * 9 - phase * 2 + 1.7) * 0.4)
    if floor is not None:
        g = y - floor
        h = max(4.0 - abs(d - g), 0.0) / 4.0
        d = max(d, g) + h * h * 1.0                         # its foot is round where it meets the ground
    return d


def cells(x, y, size, seed, phase):
    """The web of light on the bottom of a pool: how near (x, y) is to an edge between two cells (0: on it). Every cell's middle goes round once in a loop."""
    u, v = x / size, y / size
    i0, j0 = math.floor(u), math.floor(v)
    one = two = 9.0
    for j in range(j0 - 1, j0 + 2):
        for i in range(i0 - 1, i0 + 2):
            a = noise(i, j, seed) * math.tau + phase * (1 if noise(i, j, seed + 5) > 0.5 else -1)
            px, py = i + 0.5 + 0.20 * math.cos(a) + 0.40 * (noise(i, j, seed + 1) - 0.5), j + 0.5 + 0.20 * math.sin(a) + 0.40 * (noise(i, j, seed + 2) - 0.5)
            d = math.hypot(u - px, v - py)
            if d < one:
                one, two = d, one
            elif d < two:
                two = d
    return two - one


def draw(pose):
    """The four layers of a pose: gel, inner, skin, glow (each {(x, y): colour}), and where its core and its skull are.

    pose: lobes, k, floor, rough, phase (0 to tau over a loop); core (x, y, radius, heat); look: how far it glows; skull (x, y, angle, jaw, sink) or None; ribs, drum, cog
    (x, y, angle, sink) or None; bones: [(a, b, thick, sink)]; hand (x, y, angle) or None; bubbles: [(x, y, r)]; drops: [(x, y, r)] of its gel outside it; spec: how wet."""
    lobes, k0, floor, rough, phase = pose["lobes"], pose.get("k", 7.0), pose.get("floor", 0.0), pose.get("rough", 0.0), pose.get("phase", 0.0)
    drops = pose.get("drops", ())
    xs = [cx - rx for cx, _, rx, _ in lobes] + [x - r for x, _, r in drops]
    xe = [cx + rx for cx, _, rx, _ in lobes] + [x + r for x, _, r in drops]
    ys = [cy - ry for _, cy, _, ry in lobes] + [y - r for _, y, r in drops]
    ye = [cy + ry for _, cy, _, ry in lobes] + [y + r for _, y, r in drops]
    x0, x1, y0, y1 = math.floor(min(xs)) - 6, math.ceil(max(xe)) + 6, math.floor(min(ys)) - 6, math.ceil(max(ye)) + 6
    if floor is not None:
        y1 = min(y1, math.ceil(floor) + 1)
    d = {}
    for y in range(y0 - 1, y1 + 2):
        for x in range(x0 - 1, x1 + 2):
            e = surface(lobes, x + 0.5, y + 0.5, k0, floor, rough, phase) if lobes else 9.0
            for px, py, r in drops:
                e = smin(e, math.hypot(x + 0.5 - px, y + 0.5 - py) - r, 4.0)
            d[(x, y)] = e
    body = {q for q, e in d.items() if e < 0.0}
    for q in [q for q in body if sum((q[0] + a, q[1] + b) in body for a, b in SIDES) < 2]:       # no hairs, no lone pixels
        body.discard(q)
    deep = 13.0

    def height(q):
        e = -d.get(q, 1.0)
        if e <= 0:
            return 0.0
        m = 1.0 - min(1.0, e / deep)
        return deep * 0.92 * math.sqrt(max(0.0, 1.0 - m * m))
    way = {}
    for (x, y) in body:
        gx = (height((x + 1, y)) - height((x - 1, y))) * 0.5
        gy = (height((x, y + 1)) - height((x, y - 1))) * 0.5
        m = math.sqrt(gx * gx + gy * gy + 1.0)
        way[(x, y)] = (-gx / m, -gy / m, 1.0 / m)

    def inside(x, y, by=0.8):
        return (x, y) in body and d[(x, y)] < -by
    gel, inner, skin, glow = Coat(), Coat(), Coat(), Coat()
    cx, cy, cr, heat = pose["core"]
    reach = pose.get("look", 13.0)
    sx, sy = pose.get("drift", (0.0, 0.0))                      # its own space, for what is drawn on it: it goes with its middle

    for (x, y) in body:
        nx, ny, nz = way[(x, y)]
        e = -d[(x, y)]
        lit = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]
        far = math.hypot(x + 0.5 - cx, (y + 0.5 - cy) * 1.05)
        t = 1.5 + 0.8 * lit + heat * 7.4 * math.exp(-((far / reach) ** 1.2))
        t += 4.2 * max(0.0, nx * 0.60 + ny * 0.70) * max(0.0, 1.0 - e / 12.0)      # what went in at the top left gathers at the far side
        u, v = x - sx, y - sy
        web = cells(u, v * 1.25, 8.5, 3, phase)
        if e > 3.0 and web < 0.085:
            t += 1.4
        elif e > 2.0 and rolling(u / 7.0 + 0.40 * math.cos(phase), v / 5.0 + 0.40 * math.sin(phase), 11) > 0.66:
            t -= 1.0                                         # thicker, murkier
        g = nx * LIGHT[0] + ny * LIGHT[1]
        if e < 3.4 and g > 0.25:
            t += 1.6
        elif 4.5 < e < 10.0 and g > 0.22:
            t -= 0.9                                          # under the shine it is at its darkest
        f = t - math.floor(t)
        k = math.floor(t) + (1 if f > 0.58 or f > 0.42 and DITHER[y % 2][x % 2] < 0.5 else 0)
        gel.put(x, y, GEL[max(0, min(9, k))])

    # what hangs in it, from the back
    core_px = {}
    for y in range(math.floor(cy - cr - 2), math.ceil(cy + cr + 2)):
        for x in range(math.floor(cx - cr - 2), math.ceil(cx + cr + 2)):
            r = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if r > cr or not inside(x, y, 0.5):
                continue
            q = r / cr + 0.15 * (rolling((x - cx) / 2.0 + 1.2 * math.cos(phase), (y - cy) / 2.0 + 1.2 * math.sin(phase), 21) - 0.5)
            k = 5 if q < 0.42 else 4 if q < 0.62 else 3 if q < 0.78 else 2 if q < 0.92 else 1
            core_px[(x, y)] = AMBER[max(0, k - (0 if heat > 0.7 else 1 if heat > 0.4 else 2))]
    if pose.get("cog"):
        x, y, a, sink = pose["cog"]
        stamp(inner, COG, COG_KEY, (x, y), a, lambda p, q: inside(p, q, 1.2), sink=sink)
    if pose.get("drum"):
        x, y, a, sink = pose["drum"]
        stamp(inner, DRUM, DRUM_KEY, (x, y), a, lambda p, q: inside(p, q, 1.2), sink=sink)
    cage = ribs(pose["ribs"][:2], pose["ribs"][2], heat, pose["ribs"][3]) if pose.get("ribs") else ({}, {})
    for q, c in cage[0].items():
        if inside(q[0], q[1], 1.2):
            inner.put(q[0], q[1], c)
    loose = pose.get("loose", False)                          # its arm is out of the gel
    for a, b, thick, sink in pose.get("bones", ()):
        bone(inner, a, b, thick, None if loose else lambda p, q: inside(p, q, 1.2), sink)
    for q, c in core_px.items():
        inner.put(q[0], q[1], c)
        glow.put(q[0], q[1], c)
    for q, c in cage[1].items():
        if not inside(q[0], q[1], 1.2):
            continue
        inner.put(q[0], q[1], EMBER[0] if c == FELL[0] and q in core_px else c)
        glow.px.pop(q, None)
    if pose.get("hand"):
        x, y, a = pose["hand"]
        stamp(inner, HAND, BONE, (x, y), a, None if loose else lambda p, q: inside(p, q, 0.6))
    if pose.get("skull"):
        x, y, a, jaw, sink = pose["skull"]
        x, y, c, s = math.floor(x) + 0.5, math.floor(y) + 0.5, math.cos(a), math.sin(a)      # by whole pixels, its jaw and teeth with it

        def at(u, v):
            return x + u * c - v * s, y + u * s + v * c
        held = lambda p, q: inside(p, q, 0.6)  # noqa: E731
        stamp(inner, JAW, BONE, at(-0.8 + 0.5 * jaw, 7.6 + jaw * 4.6), a - jaw * 0.40, held, sink=sink)
        stamp(inner, TEETH, BONE, at(-0.5, 7.5), a, held, sink=sink)
        stamp(inner, SKULL, BONE, (x, y), a, held, sink=sink)
        for (p, q), col in list(inner.px.items()):
            if col in (AMBER[3], AMBER[5]) and math.hypot(p + 0.5 - x, q + 0.5 - y) < 9 and (p, q) not in core_px:
                glow.put(p, q, col)
    # bubbles on their way up
    for bx, by, br in pose.get("bubbles", ()):
        if not inside(math.floor(bx), math.floor(by), br + 0.8):
            continue
        for y in range(math.floor(by - br - 1), math.ceil(by + br + 1)):
            for x in range(math.floor(bx - br - 1), math.ceil(bx + br + 1)):
                r = math.hypot(x + 0.5 - bx, y + 0.5 - by)
                if br < 1.0:
                    if r < 0.75:
                        skin.put(x, y, FELL[6])
                elif br - 0.95 < r <= br + 0.1:
                    top = (x + 0.5 - bx) + (y + 0.5 - by) < 0
                    skin.put(x, y, FELL[7] if top and r > br - 0.8 else FELL[5] if top else FELL[3])
    # its skin: a dark line, a bright rim inside it, and what is wet
    out = {}
    for (x, y) in body:
        nx, ny, nz = way[(x, y)]
        edge = [s for s in SIDES if (x + s[0], y + s[1]) not in body]
        if edge:
            lit = any(s in ((-1, 0), (0, -1)) for s in edge)
            low = floor is not None and y >= floor - 1.5
            out[(x, y)] = FELL[0] if low or not lit else FELL[2]
            continue
        second = any((x + a, y + b) in body and any((x + a + s[0], y + b + s[1]) not in body for s in SIDES) for a, b in SIDES)
        if floor is not None and floor - 2.6 <= y < floor - 1.4 and (x, y - 3) in body:
            out[(x, y)] = FELL[4] if noise(x // 4, 1, 17) > 0.45 else FELL[3]      # its light on the floor it eats into
            continue
        if not second or floor is not None and y >= floor - 2.5:
            continue
        g = nx * LIGHT[0] + ny * LIGHT[1]
        if g > 0.42:
            out[(x, y)] = FELL[7] if g > 0.66 and noise(x // 3, y // 3, 7) > 0.30 else FELL[6]
        elif g > 0.08:
            out[(x, y)] = FELL[5]
        elif g < -0.40:
            out[(x, y)] = FELL[4] if noise(x // 2, y // 2, 9) > 0.25 else FELL[3]
        else:
            out[(x, y)] = FELL[3]
    for q, c in out.items():
        skin.put(q[0], q[1], c)
    wet = pose.get("spec", 1.0)
    for (x, y) in body:
        nx, ny, nz = way[(x, y)]
        e = -d[(x, y)]
        if e < 2.6 or (x, y) in out:
            continue
        side = nx * LIGHT[0] + ny * LIGHT[1]
        if 3.3 < e < 4.7 and side > 0.52 and noise(x // 7, y // 7, 13) > 0.38:
            skin.put(x, y, FELL[7] if side > 0.60 else FELL[6])      # a second line along the first, broken: how thick its skin is
        g = nx * -0.54 + ny * -0.62 + nz * 0.57               # the lamp in its skin: a long shine on every shoulder that faces it
        if g > 1.0 - 0.040 * wet and e < 10.0:
            skin.put(x, y, IVORY[5] if g > 1.0 - 0.016 * wet else FELL[7] if g > 1.0 - 0.028 * wet else FELL[6])
    glow_from = set(FELL[5:]) | {IVORY[5]}
    for q, c in skin.px.items():
        if c in glow_from:
            glow.put(q[0], q[1], c)
    return (gel.px, inner.px, skin.px, glow.px), {"core": (cx, cy), "skull": pose["skull"][:2] if pose.get("skull") else (cx, cy), "body": body}
