"""The Lethal Learning Mechanism's wire tentacles (0.87.0): a cable as short pieces in 32 directions, laid one after another along any curve, and the claw at its end in 32 directions.
Nothing is turned by the game: each direction is a drawing of its own, lit from the top left. What is where is asked of the part's own space, SUB x SUB times a pixel; the commonest
answer takes the pixel. In art px."""
import math
from collections import Counter

from mind_model import EMPEROR, GILT, STEEL

SUB = 4
L2 = (-0.52, -0.854)
WIRES = [(216, 30, 62), (250, 187, 45)]                       # the thin wires wound round a cable: red, amber
HOT, WARM = (255, 233, 126), (243, 175, 47)

# --- the cable ------------------------------------------------------------------------------------
TURNS, PHASES, STEP, CELL = 32, 4, 3, 12                      # directions over half a turn; pictures along its pattern; art px between two pieces; the cell
RADIUS = 2.6
PERIOD = STEP * PHASES


def cable_at(u, v):
    """The cable at u px along its pattern, v across: (ramp, level, normal across) or None."""
    r = abs(v)
    if r > RADIUS + 0.95:
        return None
    if r > RADIUS:
        return ("edge", 0, 0)
    k = v / RADIUS
    for w, turn in ((0, 0.0), (1, 0.5)):                              # each thin wire goes round it once a period: in sight half the time
        a = math.tau * (u / PERIOD + turn)
        if math.cos(a) > -0.15 and abs(v - math.sin(a) * RADIUS * 0.80) < 0.62:
            return ("wire%d" % w, 0, k)
    if u % (PERIOD / 2) < 0.9:
        return ("body", 1.6, k)
    return ("body", 4.4, k)


def shade(what, level, normal):
    lit = normal[0] * L2[0] + normal[1] * L2[1]
    if what == "edge":
        return EMPEROR[0]
    if what == "body":
        return EMPEROR[max(1, min(8, int(round(level + 3.2 * lit))))]
    if what.startswith("wire"):
        c = WIRES[int(what[4])]
        k = 0.62 if lit < -0.35 else 0.82 if lit < 0.35 else 1.0
        return tuple(int(q * k) for q in c)
    ramp = {"steel": STEEL, "dark": EMPEROR, "brass": GILT}[what]
    return ramp[max(1, min(len(ramp) - 1, int(round(level + 2.8 * lit))))]


def snap_wire(c):
    """The wires' shades, from the palette."""
    table = {WIRES[0]: [(151, 14, 21), (188, 24, 23), (216, 30, 62)], WIRES[1]: [(158, 93, 10), (208, 134, 13), (250, 187, 45)]}
    for w, shades in table.items():
        for i, k in enumerate((0.62, 0.82, 1.0)):
            if c == tuple(int(q * k) for q in w):
                return shades[i]
    return c


def cable(turn, phase):
    """One piece: the cell's middle is its middle."""
    a = math.pi * turn / TURNS
    ca, sa = math.cos(a), math.sin(a)
    half, out = CELL / 2, {}
    for y in range(CELL):
        for x in range(CELL):
            votes = Counter()
            for j in range(SUB):
                for i in range(SUB):
                    px, py = x + (i + 0.5) / SUB - half, y + (j + 0.5) / SUB - half
                    u, v = px * ca + py * sa, -px * sa + py * ca
                    if abs(u) > STEP / 2 + 0.9:
                        votes[None] += 1
                        continue
                    q = cable_at(u + phase * STEP, v)
                    votes[None if q is None else snap_wire(shade(q[0], q[1], (-sa * q[2], ca * q[2])))] += 1
            best, n = votes.most_common(1)[0]
            if best is None and votes[None] <= SUB * SUB * 0.5:
                best = max(((k, c) for k, c in votes.items() if k is not None), key=lambda q: q[1])[0]
            if best is not None:
                out[(x - CELL // 2, y - CELL // 2)] = best
    return out


# --- the claw -------------------------------------------------------------------------------------
AIMS, GRIPS, CLAW_CELL = 32, 3, 36                            # directions over a whole turn; shut, half open, open


def bezier(p, t):
    a, b, c = p
    return tuple(a[k] * (1 - t) ** 2 + 2 * b[k] * t * (1 - t) + c[k] * t * t for k in (0, 1))


def claw_parts(grip):
    g = grip / (GRIPS - 1)
    talons = []
    for side in (-1, 1):
        p = ((4.0, 2.4 * side), (9.0, (6.2 + 2.6 * g) * side), (16.5 - 1.5 * g, (0.9 + 6.2 * g) * side))
        talons.append([(bezier(p, k / 16), 2.0 - 1.35 * k / 16) for k in range(17)])
    return talons


def claw_at(u, v, talons):
    for line in talons:
        best, w, n = 1e9, 0, (0, 0)
        for (x, y), r in line:
            d = math.hypot(u - x, v - y)
            if d - r < best:
                best, w, n = d - r, r, ((u - x) / (r or 1), (v - y) / (r or 1))
        if best <= 0:
            return ("steel", 5.0, n)
        if best <= 0.95:
            edge = True
            break
    else:
        edge = False
    if -3.0 <= u <= 6.5:
        wide = 3.9 if u < 2.6 else 3.9 - (u - 2.6) * 0.45
        if abs(v) <= wide:
            k = v / wide
            if u < 2.6:
                return ("brass", 5.4 if int(u + 3) % 3 else 2.4, (0, k))
            return ("dark", 5.0, (0, k))
        if abs(v) <= wide + 0.95:
            edge = True
    if 6.0 <= u <= 13.5 and abs(v) <= 1.25 - max(0, u - 11.5) * 0.45:
        return ("hot", 0, (0, 0)) if abs(v) < 0.6 else ("warm", 0, (0, 0))
    return ("edge", 0, (0, 0)) if edge else None


def claw(aim, grip):
    a = math.tau * aim / AIMS
    ca, sa = math.cos(a), math.sin(a)
    talons = claw_parts(grip)
    half, out = CLAW_CELL / 2, {}
    for y in range(CLAW_CELL):
        for x in range(CLAW_CELL):
            if math.hypot(x - half, y - half) > 19:
                continue
            votes = Counter()
            for j in range(3):
                for i in range(3):
                    px, py = x + (i + 0.5) / 3 - half, y + (j + 0.5) / 3 - half
                    q = claw_at(px * ca + py * sa, -px * sa + py * ca, talons)
                    if q is None:
                        votes[None] += 1
                    elif q[0] in ("hot", "warm"):
                        votes[HOT if q[0] == "hot" else WARM] += 1
                    else:
                        n = q[2]
                        votes[shade(q[0], q[1], (n[0] * ca - n[1] * sa, n[0] * sa + n[1] * ca))] += 1
            best, n = votes.most_common(1)[0]
            if best is None and votes[None] <= 4:
                best = max(((k, c) for k, c in votes.items() if k is not None), key=lambda q: q[1])[0]
            if best is not None:
                out[(x - CLAW_CELL // 2, y - CLAW_CELL // 2)] = best
    return out


def lay(line, put, pieces, start=0):
    """Pieces along a line of points (art px), as the game lays them: every STEP px, by the way it runs there, on whole px."""
    acc, k, want = 0.0, 1, 0.0
    n = start
    while k < len(line):
        a, b = line[k - 1], line[k]
        d = math.dist(a, b)
        while want <= acc + d and d > 0:
            t = (want - acc) / d
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            ang = math.atan2(b[1] - a[1], b[0] - a[0])
            turn = int(round(ang / math.pi * TURNS))
            back = (turn // TURNS) % 2 != 0
            phase = n % PHASES if not back else (PHASES - n) % PHASES
            for (i, j), c in pieces[turn % TURNS][phase].items():
                put(int(math.floor(x + 0.5)) + i, int(math.floor(y + 0.5)) + j, c)
            want += STEP
            n += 1
        acc += d
        k += 1


if __name__ == "__main__":
    import sys
    from PIL import Image
    pieces = [[cable(t, p) for p in range(PHASES)] for t in range(TURNS)]
    claws = [[claw(a, g) for g in range(GRIPS)] for a in range(AIMS)]
    w, h, z = 300, 170, 5
    im = Image.new("RGB", (w, h), (58, 60, 78))
    def put(x, y, c):
        if 0 <= x < w and 0 <= y < h:
            im.putpixel((x, y), c)
    def curve(f, n=160):
        return [f(k / n) for k in range(n + 1)]
    ropes = [curve(lambda t: (20 + 10 * math.sin(t * 7), 6 + 110 * t)), curve(lambda t: (60 + 16 * math.sin(t * 5 + 1), 6 + 100 * t)), curve(lambda t: (100 + 60 * t * t, 6 + 90 * math.sin(t * 1.4))),
             curve(lambda t: (170 + 110 * t, 20 + 40 * t)), curve(lambda t: (170 + 110 * t, 90 + 5 * t)), curve(lambda t: (175 + 40 * math.sin(t * 6.0), 130 + 24 * math.cos(t * 6.0)))]
    for r, rope in enumerate(ropes):
        lay(rope, put, pieces)
        (x0, y0), (x1, y1) = rope[-3], rope[-1]
        aim = int(round(math.atan2(y1 - y0, x1 - x0) / math.tau * AIMS)) % AIMS
        for (i, j), c in claws[aim][r % 3].items():
            put(int(round(x1)) + i, int(round(y1)) + j, c)
    im.resize((w * z, h * z), Image.NEAREST).save(sys.argv[1])
