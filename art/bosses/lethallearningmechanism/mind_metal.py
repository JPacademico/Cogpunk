"""The machine in and on the Lethal Learning Mechanism's brain (0.87.0): the barrels behind its crown, the staples in its cleft, the gauge and the port at its temples, the hoses that
run over the folds, the collar its cables hang from, the light in its grooves. In art px, y down, the origin in the middle of the eye."""
import math

from mind_model import CORTEX, EMPEROR, GILT, STEEL, WOUND, band, noise, spline

LIGHT2 = (-0.45, -0.89)
RED, IVORY = (216, 30, 62), [(152, 132, 104), (228, 218, 192), (250, 246, 230)]


def tube(out, pts, r, ramp, rings=5.0, lo=1, hi=7, ringed=2, dark=0):
    """A hose along a line: round across, a ring every few px, a dark edge."""
    line = spline(pts, 0.5)
    run, acc = [0.0], 0.0
    for k in range(1, len(line)):
        acc += math.dist(line[k - 1], line[k])
        run.append(acc)
    xs, ys = [p[0] for p in line], [p[1] for p in line]
    for y in range(int(min(ys) - r) - 2, int(max(ys) + r) + 3):
        for x in range(int(min(xs) - r) - 2, int(max(xs) + r) + 3):
            best, at = 1e9, 0
            for k, q in enumerate(line):
                d = (q[0] - x - 0.5) ** 2 + (q[1] - y - 0.5) ** 2
                if d < best:
                    best, at = d, k
            d = math.sqrt(best)
            if d > r + 0.9:
                continue
            if d > r:
                out[(x, y)] = ramp[0]
                continue
            q = line[at]
            lit = ((x + 0.5 - q[0]) * LIGHT2[0] + (y + 0.5 - q[1]) * LIGHT2[1]) / r
            i = lo + (hi - lo) * (0.5 + 0.5 * lit)
            if rings and run[at] % rings < 1.0:
                i -= ringed
            out[(x, y)] = ramp[max(1, min(len(ramp) - 1, int(round(i)) - dark))]
    return out


def barrel(out, base, angle, length, r, dark=0):
    """A short thick barrel seen from outside, its mouth turned up and a little towards us."""
    ax, ay = math.cos(angle), math.sin(angle)
    bx, by = -ay, ax                                                   # across
    if bx * LIGHT2[0] + by * LIGHT2[1] < 0:
        bx, by = -bx, -by
    lip, flat = r + 1.6, 0.42
    glow = {}
    for y in range(int(base[1] - length - r) - 6, int(base[1] + r) + 6):
        for x in range(int(min(base[0], base[0] + ax * length) - r) - 6, int(max(base[0], base[0] + ax * length) + r) + 6):
            dx, dy = x + 0.5 - base[0], y + 0.5 - base[1]
            u, v = dx * ax + dy * ay, dx * bx + dy * by
            e = math.hypot(v / lip, (u - length) / (lip * flat))        # the mouth
            q = (x, y)
            if e <= 1.0:
                if e > 0.90:
                    out[q] = EMPEROR[0]
                elif e > 0.66:
                    out[q] = EMPEROR[max(1, (9 if v > lip * 0.35 else 7 if v > -lip * 0.3 else 5) - dark)]
                elif e > 0.55:
                    out[q] = EMPEROR[0]
                else:
                    out[q] = EMPEROR[1 if e > 0.3 or v < 0 else 3]
                    glow[q] = 3 if e < 0.25 else 2 if e < 0.42 else 1
                continue
            wide = lip if u > length - 4.0 else r
            bottom = length - lip * flat * math.sqrt(max(0.0, 1 - (v / lip) ** 2)) if abs(v) < lip else length
            if 0 <= u + 0.12 * abs(v) and u <= bottom + 1.0 and abs(v) <= wide:
                k = v / wide
                i = 4.4 + 3.4 * math.sin(min(1.0, max(-1.0, k)) * 1.45) if k < 0.72 else 5.0
                if abs(v) > wide - 1.0:
                    i = 0
                elif length - 5.0 < u <= length - 4.0 or 4.0 < u < 5.0:
                    i = 1
                elif 5.0 <= u < 6.0:
                    i += 1.5
                out[q] = EMPEROR[max(0, min(9, int(round(i)) - (dark if i > 0 else 0)))]
    return glow


GAUGE = (
    "...2222222...",
    "..268888642..",
    ".28wwwwwww62.",
    "26wkwwwwwkw42",
    "28wwwwwwwww42",
    "28wwwwwwwww42",
    "28kwwwwwwwr42",
    "26wwwwwwwrr42",
    "24wwwwwwwrw31",
    ".24wwwwwww31.",
    "..244444431..",
    "...1111111...",
)
PORT = (
    "...0000...",
    ".00678600.",
    ".07866640.",
    "0684113540",
    "0761001430",
    "0761001430",
    "0651113320",
    ".05443320.",
    ".00332200.",
    "...0000...",
)
STAPLE = (
    ".0000000.",
    "078888760",
    "050000040",
    "0a.....a0",
)


def stamp(out, rows, x0, y0, ramp, extra=None):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == ".":
                continue
            out[(x0 + i, y0 + j)] = extra[ch] if extra and ch in extra else ramp[int(ch)]


def needle(out, x0, y0, k, n=8):
    """The gauge's hand, k of n: from the green end on the left round to the red one."""
    a = math.radians(150 + 240 * k / (n - 1))
    for t in range(0, 9):
        out[(int(math.floor(x0 + 6.5 + math.cos(a) * t * 0.5)), int(math.floor(y0 + 6.0 + math.sin(a) * t * 0.5)))] = EMPEROR[1]
    out[(x0 + 6, y0 + 6)] = GILT[3]


GAUGE_AT, PORT_AT = (-51, -24), (38, -23)


def back():
    """Everything behind the brain: the barrels, and the light in their mouths."""
    out, glow = {}, {}
    for side in (-1, 1):
        for base, angle, length, r, dark in (((25, -40), -80, 15, 7.4, 1), ((43, -33), -52, 17, 8.4, 0)):
            a = math.radians(angle if side > 0 else 180 - angle)
            glow.update(barrel(out, (base[0] * side, base[1]), a, length, r, dark))
    return out, glow


def front(staples=True):
    """What is mounted on the folds: hoses, staples (gone with the skin), the port. (The gauge is a picture of its own: its hand moves.)"""
    out = {}
    tube(out, [(43, -18), (47, -9), (44, -2), (37, 1), (30, 0)], 1.9, EMPEROR, hi=8)
    tube(out, [(-30, 0), (-38, 3), (-45, 1), (-49, -6), (-46, -13)], 1.9, EMPEROR, hi=8)
    tube(out, [(-13, 18), (-17, 26), (-12, 33), (-6, 39)], 1.8, EMPEROR, hi=7)
    tube(out, [(14, 18), (12, 25), (16, 32), (8, 40)], 1.8, EMPEROR, hi=7)
    tube(out, [(-29, 6), (-38, 12), (-41, 22), (-33, 30), (-22, 34), (-9, 41)], 1.7, GILT, hi=6, rings=6)
    tube(out, [(29, 6), (40, 11), (42, 21), (35, 31), (22, 35), (9, 42)], 1.7, GILT, hi=6, rings=6)
    stamp(out, PORT, PORT_AT[0], PORT_AT[1], EMPEROR)
    for y in (-44, -36, -28) if staples else ():
        stamp(out, STAPLE, -4, y, STEEL, {"a": WOUND[1]})
    # the collar the cables hang from
    for y in range(35, 49):
        for x in range(-11, 11):
            half = 11 - max(0, y - 44) * 0.7 - (1 if y < 37 else 0)
            if abs(x + 0.5) > half:
                continue
            k = (x + 0.5) / half
            i = 5.6 - 3.8 * k - 1.2 * k * k
            if y in (35, 48) or abs(x + 0.5) > half - 1:
                i = 0
            elif y in (39, 44):
                i = 1
            elif y in (36, 40, 45):
                i += 2
            out[(x, y)] = EMPEROR[max(0, min(9, int(round(i))))]
    for x in (-8, -3, 2, 7):
        for (i, j), c in {(0, 0): GILT[8], (1, 0): GILT[6], (0, 1): GILT[4], (1, 1): GILT[2]}.items():
            out[(x + i, 41 + j)] = c
    return out


def gauge(k):
    out = {}
    stamp(out, GAUGE, GAUGE_AT[0], GAUGE_AT[1], GILT, {"w": IVORY[1], "k": EMPEROR[3], "r": RED})
    needle(out, GAUGE_AT[0], GAUGE_AT[1], k)
    return out


def core():
    """What stands between the halves once they open: a glass column with a light in it. (cells, light)"""
    out, glow = {}, {}
    for y in range(-46, 40):
        for x in range(-7, 7):
            u = abs(x + 0.5)
            if u > 6 - (1 if y < -44 or y > 37 else 0):
                continue
            i = 0 if u > 5 else 2 if x < 0 else 1
            if y % 11 in (0, 1, 2):
                out[(x, y)] = GILT[max(0, min(8, (6 if y % 11 == 1 else 3) - (2 if x > 1 else 0) if u < 5 else 0))]
                continue
            out[(x, y)] = EMPEROR[i]
            if u < 4:
                glow[(x, y)] = 1.0 if u < 1.6 else 0.62 if u < 2.6 else 0.30
    return out, glow


if __name__ == "__main__":
    import sys
    from PIL import Image
    from mind_eye import COLOURS, MOODS, face, parts
    from mind_model import Half, grooves, spill, torn
    kit = parts()
    w, h, z = 150, 124, 4
    looks = [(0, "Rest", "Red", 1, 0), (1, "Pain", "White", 3, 1), (2, "Wide", "Orange", 4, 2), (4, "Angry", "Red", 5, 3), (4, "Furious", "Cyan", 6, 3), (4, "Sly", "Green", 7, 3)]
    sheet = Image.new("RGB", (w * z * 3, h * z * 2), (30, 32, 44))
    halves = [Half(1), Half(-1)]
    behind, light = back()
    middle, shine = core()
    for n, (stage, mood, colour, g, open_) in enumerate(looks):
        cells, lit = dict(behind), {}
        tint = COLOURS[colour]
        for q, c in middle.items():
            cells[q] = c
        for q, k in shine.items():
            cells[q] = tuple(int(a + (b - a) * k) for a, b in zip(cells[q], tint[3]))
        for hf in halves:
            move = open_ * hf.side
            for (x, y), c in torn(hf, stage).items():
                cells[(x + move, y)] = c
            for (x, y), k in spill(hf).items():
                lit[(x + move, y)] = k * 0.55
            if stage == 4:
                for (x, y), k in grooves(hf, 3).items():
                    lit[(x + move, y)] = max(lit.get((x + move, y), 0.0), k)
        for q, k in lit.items():
            cells[q] = tuple(min(255, int(a + b * k)) for a, b in zip(cells[q], tint[2]))
        cells.update(front(stage < 1))
        cells.update(gauge(g))
        cells.update(face(colour, *MOODS[mood], kit))
        im = Image.new("RGB", (w, h), (30, 32, 44))
        for (x, y), c in cells.items():
            im.putpixel((x + w // 2, y + 66), c)
        sheet.paste(im.resize((w * z, h * z), Image.NEAREST), (n % 3 * w * z, n // 3 * h * z))
    sheet.save(sys.argv[1])
