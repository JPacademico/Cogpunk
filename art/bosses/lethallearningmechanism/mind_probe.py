"""The Lethal Learning Mechanism's probes (0.89.0, user: "make so he summons 2 probes every 10% health lost and he also start the fight with 2 probes"): the Destroyer's Probe as he would build it. A
ball of his dark steel with his eye in it, two swept spikes, three thin wires hanging from its collar.

The eye is a lens that rolls over the ball: every look is the same lens turned another way (a disc on a sphere), so it bulges towards where it looks. Drawn for LOOKS directions round and one
straight ahead, in every colour his own eye has, wide open and narrowed to aim. The wires are pictures of their own (LEANS ways they trail, SWAYS moments of their swing).
In art px, y down, the origin in the middle of the ball.

    lens(look, colour, aim)  ->  the glass alone, which shines
    ball(look, colour, aim)  ->  {(x, y): colour}      look 0..LOOKS-1 round from the right, LOOKS straight ahead
    wires(lean, sway)        ->  the same              lean 0..LEANS-1, from trailing to the right to trailing to the left
"""
import math

from mind_eye import COLOURS, INK
from mind_model import EMPEROR, GILT, LIGHT

R = 8.0                                                      # the ball's radius; it is 17 across
LOOKS, LEANS, SWAYS = 16, 5, 4
CELL_W, CELL_H = 23, 24                                      # a ball's cell, its middle at 11, 13
MIDDLE = (11, 13)
WIRE_W, WIRE_H, WIRE_AT = 23, 14, (11, 1)
TURN = math.radians(43)                                      # how far the lens has rolled when it looks aside


HORN = {(x - 11, y - 11): int(c) for y, row in enumerate((       # the left one of its two spikes, by hand: from the point down to where it goes into the ball
    ".00.....",
    ".0800...",
    ".07600..",
    "..07640.",
    "..007640",
    "....0764",
)) for x, c in enumerate(row) if c != "."}

# what it can be seen doing: its eye open; narrowed as it takes aim; glowing as it fires; out (before he has woken it, and once it is broken)
STATES = (("Red", False), ("Red", True), ("White", True), ("Off", False))


def norm(v):
    d = math.sqrt(sum(c * c for c in v)) or 1.0
    return tuple(c / d for c in v)


def dot(a, b):
    return sum(p * q for p, q in zip(a, b))


def facing(look):
    """The way the lens points: x right, y down, z at us."""
    if look >= LOOKS:
        return norm((0.0, 0.10, 1.0))
    a = look * math.tau / LOOKS
    return norm((math.cos(a) * math.sin(TURN), math.sin(a) * math.sin(TURN), math.cos(TURN)))


def ball(look, colour, aim=False):
    out, ramp, g = {}, COLOURS[colour], facing(look)
    light = norm(LIGHT)
    # the lens's own right and up, for its lids: up is away from the ground as far as it can be
    up = norm(tuple(u - dot((0.0, -1.0, 0.0), g) * c for u, c in zip((0.0, -1.0, 0.0), g)))
    side = (up[1] * g[2] - up[2] * g[1], up[2] * g[0] - up[0] * g[2], up[0] * g[1] - up[1] * g[0])
    for (x, y), i in HORN.items():                                   # the spikes, behind the ball
        for s in (-1, 1):
            out[(-x * s, y)] = EMPEROR[max(0, i - (0 if s > 0 or i == 0 else 2))]
    for y in range(-9, 10):
        for x in range(-9, 10):
            d = math.hypot(x, y)
            if d > R + 0.45:
                continue
            z = math.sqrt(max(0.0, 1.0 - min(1.0, d / (R + 0.35)) ** 2))
            n = (x / (R + 0.35), y / (R + 0.35), z)
            lit = dot(n, light)
            k = math.acos(max(-1.0, min(1.0, dot(n, g))))            # how far round the ball from where it looks
            if d > R - 0.55:
                c = EMPEROR[0] if lit < 0.42 else EMPEROR[2]
            elif k < 0.80:                                           # the lens
                u, v = dot(n, side) / 0.72, dot(n, up) / 0.72
                brow, low = (0.30, -0.42) if aim else (0.72 - 0.26 * (1.0 - min(1.0, abs(u) * 1.4)), -0.95)
                if v > brow or v < low:                              # its lids: a brow bent down in the middle, as his
                    c = EMPEROR[8 if v < brow + 0.24 and v > 0 else 6 if v > 0 else 4]
                elif (u / 0.24) ** 2 + (v / (0.24 if aim else 0.44)) ** 2 < 1.0:                       # a slit, as his; a point when it aims
                    c = INK
                elif k < (0.40 if aim else 0.47):
                    c = ramp[4 if aim else 3]
                elif k < 0.64:
                    c = ramp[3 if aim else 2]
                else:
                    c = ramp[2 if aim else 1]
            elif k < 1.02:                                           # its gold rim
                c = GILT[max(1, min(9, int(round(4.4 + 4.6 * lit))))]
            elif k < 1.16:
                c = EMPEROR[1]
            else:                                                    # the casing: two halves, a seam round the middle, bolts beside it
                i = 2.2 + 6.4 * max(0.0, lit)
                if y == 1:
                    i = 1
                elif y == 2:
                    i += 1.4
                c = EMPEROR[max(1, min(9, int(round(i))))]
                if (x, y) in ((-6, -2), (6, -2), (-6, 4), (6, 4), (0, -7)):
                    c = GILT[7 if lit > 0.35 else 4]
            out[(x, y)] = c
    # a glint on the glass, always from the same lamp
    for q in ((-2, -3), (-3, -2)):
        n = (q[0] / R, q[1] / R, math.sqrt(1.0 - (q[0] ** 2 + q[1] ** 2) / R ** 2))
        if math.acos(max(-1.0, min(1.0, dot(n, g)))) < 0.66 and out.get(q) not in (EMPEROR[8], EMPEROR[6]):
            out[q] = (255, 255, 255)
    # the collar its wires come out of
    for y in range(7, 10):
        for x in range(-3, 4):
            if abs(x) <= 3 - (y == 9):
                out[(x, y)] = GILT[7 if x == -2 else 5 if x < 2 else 3] if y == 8 and abs(x) < 3 else EMPEROR[0 if abs(x) == 3 - (y == 9) or y == 9 else 5]
    return out


def outlined(cells):
    """A dark edge round what has none yet."""
    out = dict(cells)
    for (x, y) in cells:
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if q not in cells:
                out[q] = EMPEROR[0]
    return out


def lens(look, colour, aim=False):
    """Only what of it shines by itself: the glass."""
    shine = set(COLOURS[colour]) | {(255, 255, 255)}
    return {q: c for q, c in ball(look, colour, aim).items() if c in shine} if colour != "Off" else {}


def shards():
    """What is left of one: the crown of the ball with its spikes, its bowl, the ring of the lens."""
    whole = ball(LOOKS, "Off")
    crown = {(x, y): c for (x, y), c in whole.items() if y < -3 - (x * 7919 % 3 == 0)}
    bowl = {(x, y): c for (x, y), c in whole.items() if y > 3 + (x * 104729 % 3 == 0)}
    ring = {(x, y): c for (x, y), c in whole.items() if c in GILT and abs(y) < 7 and math.hypot(x, y) < 7.2}
    return {"ProbeCrown": outlined(crown), "ProbeBowl": outlined(bowl), "ProbeRing": outlined(ring)}


def wires(lean, sway):
    """Three thin cables with a plug at the end, the middle one longer: they trail behind and swing."""
    out = {}
    trail = (lean - (LEANS - 1) / 2) / ((LEANS - 1) / 2) * -5.2
    for n, (x0, long_, ramp, first) in enumerate(((-2, 7.5, GILT, 5), (2, 7.0, EMPEROR, 7), (0, 10.0, EMPEROR, 5))):
        last = None
        for k in range(33):
            t = k / 32
            x = x0 + x0 * 0.8 * t + trail * t * t + math.sin(math.tau * (sway / SWAYS + n * 0.31) + t * 3.0) * 1.25 * t
            y = long_ * t * (1.0 - 0.035 * abs(trail) * t)
            q = (int(round(x)), int(round(y)))
            if q != last:
                out[q] = ramp[first - (1 if (q[1] + n) % 3 == 0 else 0)]
                last = q
        for i, j, c in ((0, 0, GILT[8]), (0, 1, GILT[5]), (1, 0, GILT[5]), (1, 1, GILT[3])):              # the plug
            out[(last[0] + i, last[1] + j)] = c
    return out


if __name__ == "__main__":
    import sys
    from PIL import Image
    z, w, h = 7, 190, 100
    im = Image.new("RGB", (w, h), (58, 60, 78))

    def put(cells, x0, y0):
        for (x, y), c in cells.items():
            if 0 <= x + x0 < w and 0 <= y + y0 < h:
                im.putpixel((x + x0, y + y0), c)
    for k, (look, colour, aim) in enumerate(((LOOKS, "Red", False), (0, "Red", False), (2, "Red", False), (4, "Red", False), (6, "Red", False), (8, "Red", False), (12, "Red", False),
                                             (LOOKS, "Red", True), (0, "Red", True), (3, "Red", True), (5, "White", True), (LOOKS, "Cyan", False), (1, "Amber", False), (7, "Orange", False))):
        x0, y0 = 14 + (k % 7) * 27, 14 + (k // 7) * 44
        put(outlined(wires((k * 2) % LEANS, k % SWAYS)), x0, y0 + 10)
        put(outlined(ball(look, colour, aim)) if False else ball(look, colour, aim), x0, y0)
    im.resize((w * z, h * z), Image.NEAREST).save(sys.argv[1])
