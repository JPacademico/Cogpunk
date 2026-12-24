"""The Mechromancer's hand-placed pieces and shaped parts (make_mechromancer_art.py poses them). Art pixels, facing left, y down."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from partkit import Canvas, Kit, bend, check, cover, nearest_edge  # noqa: E402
from rig import RAMP  # noqa: E402

RO, GI, IV, GH, CR, ST = (RAMP[k] for k in ("rogue", "gilt", "ivory", "ghost", "crimson", "steel"))
# letters: robe a-f; gilt 0-9; ivory i-n; ghost p-u (s t u glow); crimson A-F; steel G-O
KEY = {}
KEY.update(zip("abcdef", RO))
KEY.update(zip("0123456789", GI))
KEY.update(zip("ijklmn", IV))
KEY.update(zip("pqrstu", GH))
KEY.update(zip("ABCDEF", CR))
KEY.update(zip("GHIJKLMNO", ST))
SAGE = RAMP["sage"]                                            # dead flesh
KEY.update(zip("PQRSTU", SAGE))
KIT = Kit(KEY, [RO, GI, IV, GH, CR, ST, SAGE], glow="stu")

# the cowl, open to the left: its outline and its opening, from its top-left corner
COWL = [(1.6, 11.0), (2.4, 6.4), (5.0, 2.4), (9.0, -0.2), (13.0, -2.6), (17.4, -4.6), (22.0, -4.4), (24.4, -2.2), (21.6, -1.2), (21.4, 2.0), (22.6, 6.0), (23.0, 11.0),
        (22.0, 16.4), (20.0, 20.8), (16.0, 23.4), (9.4, 22.8), (5.0, 19.0), (2.2, 15.0)]
MOUTH_OF = [(3.6, 11.2), (4.6, 7.2), (7.4, 4.6), (10.8, 4.0), (13.8, 5.8), (15.6, 9.4), (15.8, 13.6), (14.4, 17.6), (11.6, 20.2), (8.2, 19.8), (5.4, 17.0), (4.0, 14.2)]
# all that shows of its face: two eyes and a grin of soul fire (the near eye, the far one narrower; the grin shut, then as it chants)
EYES = ((check(("...t", ".tuu", "suut", ".ss.")), check(("t..", "uut", "tus", ".s."))),
        (check(("...ts", "..tut", "tuuu.", "suuut", ".tts.")), check(("st..", "tut.", ".uut", "tuus", ".st."))))      # ... flaring
GRINS = (check(("t.......t", "ut.t.t.tu", ".utututu.", "..t.t.t..")),
         check(("t.......t", "utututut.", "uuuuuuuut", ".utututu.", "..t.t.t..")),
         check(("t.......t", "ut.u.u.ut", "uuuuuuuuu", "tuuuuuuut", ".u.u.u.u.", "..t.t.t..")),
         check(("t.......t", "ut.u.u.ut", "uuuuuuuuu", "uuuuuuuuu", "tuuuuuuut", ".ut.u.tu.", "..t...t..")))


def cowl(cv, dx=0, dy=0, jaw=0, blaze=0, flick=0, empty=False):
    """Its head: a deep hood with a gilt hem, and in the dark of it the light of two eyes and a jagged grin. `jaw`: how wide the grin opens;
    `blaze`: its eyes flare; `flick`: a wisp off them on some frames; `empty`: the cloth alone (what is left of it)."""
    body, hole = set(), set()
    for y in range(-8, 26):
        for x in range(-1, 26):
            if cover(COWL, x, y) >= 0.5:
                body.add((x, y))
            if cover(MOUTH_OF, x, y) >= 0.5:
                hole.add((x, y))
    cells = {}
    for (x, y) in body | hole:
        if (x, y) in hole:
            under = (x, y - 1) not in hole or (x + 1, y) not in hole        # the far lip's inside, just seen
            cells[(x, y)] = "b" if under and x > 6 else "a"
            continue
        gap = nearest_edge(MOUTH_OF, x, y)[0]                  # px of cloth from the opening: the folds run round it, wider to the back
        if any((x + a, y + b) in hole for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):      # the gilt hem
            lit = -((x - 9.7) * 0.62 + (y - 12.0) * 0.78) / 9.0
            cells[(x, y)] = "9" if lit > 0.92 else "8" if lit > 0.45 else "7" if lit > -0.1 else "5" if lit > -0.6 else "3"
            continue
        back = max(0.0, min(1.0, (x - 3) / 19.0))
        v = 0.80 - 0.42 * back - 0.10 * max(0.0, (y - 4) / 18.0)
        for at in (3.4, 6.6, 10.2):                            # three folds: a dark crease, the light on the next one's shoulder
            if at - 0.5 <= gap < at + 0.5:
                v -= 0.24
            elif at + 0.5 <= gap < at + 1.5:
                v += 0.16
        cells[(x, y)] = "bcdef"[max(0, min(4, int(v * 5)))]
    ink(cv, {(x + dx, y + dy): c for (x, y), c in cells.items()}, "a")
    if empty:
        return
    lamp = {}
    near, far = EYES[1 if blaze else 0]
    for rows, x0, y0 in ((near, 10, 8 if blaze else 9), (far, 5, 8 if blaze else 9), (GRINS[min(3, jaw)], 5, 14)):
        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                q = (x0 + c, y0 + r)
                if ch != "." and all((q[0] + a, q[1] + b) in hole for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))):      # a rim of dark all round
                    lamp[q] = ch
    if flick % 4 == 2 and not blaze:
        lamp[(14, 8)] = "s"
        lamp[(4, 8)] = "s"
    for (x, y) in hole:                                        # the light it throws on the dark: no more than its own edge
        if (x, y) not in lamp:
            near_by = [lamp.get((x + a, y + b)) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
            if "u" in near_by or blaze and any(near_by):
                cv.dot(x + dx, y + dy, "p")
    for (x, y), c in lamp.items():
        cv.dot(x + dx, y + dy, c)


FLAMES = tuple(check(f) for f in ((                              # the soul fire in its hand, three flickers; then the same flaring
    "...t...", "..st...", "..stt..", ".sttus.", ".stuut.", ".suuut.", "..suus.", "...ss.."), (
    "....t..", "...tt..", "..stt..", "..tuts.", ".stuut.", ".suuut.", ".ssuus.", "...ss.."), (
    "..t....", "..tts..", ".stt.t.", ".stutt.", ".stuut.", ".suuus.", "..suus.", "...ss..")))
FLARES = tuple(check(f) for f in ((
    ".....t.....", "....tt..t..", "..t.stt....", "...sttts...", "..stuuts.t.", ".sttuuuts..", ".stuuuuts..", ".stuuuuuts.", "..tuuuuts..", "..stuuuts..", "...stuts...", "....sss...."), (
    "....t......", "..t.tt.....", "....stt.t..", "..tstuts...", "..sttuuts..", ".t.tuuutts.", ".stuuuuuts.", ".stuuuuuts.", ".stuuuuut..", "..stuuuts..", "...stuts...", "....sss....")))


def pixels(a, b):
    """A one-pixel line."""
    n = max(1, int(round(max(abs(b[0] - a[0]), abs(b[1] - a[1])))))
    return [(int(round(a[0] + (b[0] - a[0]) * k / n)), int(round(a[1] + (b[1] - a[1]) * k / n))) for k in range(n + 1)]


def ink(cv, cells, dark):
    """A shape and its outline."""
    for (x, y) in cells:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in cells:
                cv.dot(x + dx, y + dy, dark)
    for (x, y), c in cells.items():
        cv.dot(x, y, c)


def cloth(cv, edges, folds, sway=None, tones="bcdef", dark="a", cut=None, trim=None, drift=0.0, lit=0.30):
    """Hanging cloth. `edges`: [(y, left, right)] from its top down, straight between them; `folds`: how many fall across it; `sway(y)`: px it
    swings sideways there; `cut(u)`: the lowest y at that share of its width (tatters); `trim(u, up)`: a letter for the pixel `up` px over
    its end, or None. Its shade is its roundness and its folds, both told by the share of its width, so they swing with it."""
    y0, y1 = edges[0][0], edges[-1][0]
    cells = {}
    for y in range(y0, y1 + 1):
        for (ya, la, ra), (yb, lb, rb) in zip(edges, edges[1:]):
            if ya <= y <= yb:
                t = (y - ya) / float(max(1, yb - ya))
                left, right = la + (lb - la) * t, ra + (rb - ra) * t
                break
        s = sway(y) if sway else 0
        for x in range(int(round(left)), int(round(right))):
            u = (x + 0.5 - left) / max(1.0, right - left)
            end = cut(u) if cut else y1
            if y > end:
                continue
            fold = (u * folds + 0.012 * (y - y0) * (u - 0.5) + drift) % 1.0
            v = 0.86 - 1.05 * max(0.0, u - lit) - 0.9 * max(0.0, lit - u) * 0.8 - 0.22 * (y - y0) / max(1.0, y1 - y0)
            v += 0.20 if fold < 0.24 else -0.24 if fold > 0.74 else 0.0
            c = tones[max(0, min(len(tones) - 1, int(v * len(tones))))]
            if trim:
                c = trim(u, end - y) or c
            cells[(int(round(x + s)), y)] = c
    for (x, y), c in list(cells.items()):                      # a rim of light along its lit edge
        if (x - 1, y) not in cells and c in tones:
            cells[(x, y)] = tones[min(len(tones) - 1, tones.index(c) + 1)]
    ink(cv, cells, dark)
    return cells


def panel(cv, poly, folds, tones="cdeff", dark="a", edge=(), slant=0.0):
    """A flat fall of cloth cut to a polygon, lit from its top-left, `folds` across it; `edge`: the sides (indices) that carry a gilt border."""
    body = fill(cv, poly, None, dark)
    if not body:
        return
    xs, ys = [q[0] for q in body], [q[1] for q in body]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    for (x, y) in body:
        a, b = (x - x0) / max(1.0, x1 - x0), (y - y0) / max(1.0, y1 - y0)
        fold = (a * folds + slant * b) % 1.0
        v = 0.94 - 0.48 * a - 0.34 * b + (-0.20 if fold < 0.20 else 0.10 if fold < 0.45 else 0.0)
        cv.dot(x, y, tones[max(0, min(len(tones) - 1, int(v * len(tones))))])
    for k in edge:
        a, b = poly[k], poly[(k + 1) % len(poly)]
        line = [q for q in pixels(a, b)]
        for n, q in enumerate(line):
            near = min(body, key=lambda c: (c[0] - q[0]) ** 2 + (c[1] - q[1]) ** 2)
            share = (near[0] - x0) / max(1.0, x1 - x0) * 0.6 + (near[1] - y0) / max(1.0, y1 - y0) * 0.4
            cv.dot(near[0], near[1], "9" if share < 0.2 else "8" if share < 0.4 else "6" if share < 0.7 else "4")


def common(f, x, y, n=5):
    """The commonest letter of a pixel's n x n samples (None: nothing there): clean round edges without a blended colour."""
    seen = {}
    for j in range(n):
        for i in range(n):
            c = f(x + (i + 0.5) / n, y + (j + 0.5) / n)
            seen[c] = seen.get(c, 0) + 1
    return max(seen, key=seen.get)


HALO_TEETH, HALO_FRAMES, HALO_STEP = 12, 12, 7.5              # every third tooth is gone: a quarter turn makes the loop
HALO_IN, HALO_ROOT, HALO_TIP = 16.6, 20.6, 24.2


def halo(cv, turn, hot=False, cx=0.0, cy=0.0, dead=False):
    """The gear that turns behind it: a broken ring of old brass, soul fire burning where a third of its teeth are gone. `turn`: degrees;
    `hot`: about to be thrown, its fire long and its seam white; `dead`: the brass alone."""
    def at(x, y):
        dx, dy = x - cx, y - cy
        r, a = math.hypot(dx, dy), (math.degrees(math.atan2(dy, dx)) - turn) % 360
        k, off = int(a // 30), abs((a % 30) - 15.0)
        lit = -(dx * 0.62 + dy * 0.78) / max(1.0, r)
        if HALO_IN <= r < HALO_ROOT:
            if r < HALO_IN + 1.0:
                return "5" if lit < -0.35 else "3" if lit < 0.35 else "2"
            if r < HALO_IN + 2.0:
                return ("u" if hot else "s") if k % 3 != 0 and off > 9 and not dead else "2" if lit > 0 else "1"
            return "7" if lit > 0.55 else "6" if lit > 0.1 else "4" if lit > -0.5 else "3"
        if HALO_ROOT <= r < HALO_TIP and k % 3 != 2:
            half = 2.6 - 0.28 * (r - HALO_ROOT)
            if abs(math.sin(math.radians((a % 30) - 15.0))) * r < half:
                return "8" if lit > 0.55 else "6" if lit > 0.1 else "4" if lit > -0.5 else "3"
        return None
    cells = {}
    for y in range(int(cy) - 27, int(cy) + 27):
        for x in range(int(cx) - 27, int(cx) + 27):
            c = common(at, x, y)
            if c:
                cells[(x, y)] = c
    ink(cv, cells, "0")
    if dead:
        return
    long = 8.6 if hot else 6.2
    for k in range(2, HALO_TEETH, 3):                          # a tongue of soul fire for a missing tooth, blown back by the turn
        mid = k * 30 + 15 + turn

        def fire(x, y):
            dx, dy = x - cx, y - cy
            r = math.hypot(dx, dy) - HALO_ROOT + 0.8
            if not 0 <= r < long:
                return None
            back = ((math.degrees(math.atan2(dy, dx)) - mid + 180) % 360 - 180) + 0.42 * r * r      # the farther out, the farther behind
            side, wide = abs(math.radians(back)) * (r + HALO_ROOT), 3.0 * (1 - r / long) ** 0.8
            if side > wide:
                return None
            heat = (1 - side / max(0.1, wide)) * (1 - 0.55 * r / long)
            return "u" if heat > 0.50 else "t" if heat > 0.22 else "s"
        flames_ = {}
        for y in range(int(cy) - 32, int(cy) + 32):
            for x in range(int(cx) - 32, int(cx) + 32):
                c = common(fire, x, y)
                if c:
                    flames_[(x, y)] = c
        for (x, y), c in flames_.items():
            cv.dot(x, y, c)


def claw(cv, wrist, angle, spread=22.0, curl=30.0, size=1.0, tones="368"):
    """A hand of brass bones: a palm, a thumb and three long fingers that end in claws. `angle`: where it points, degrees clockwise from the
    right; `curl`: how much each finger bends at its middle (towards the thumb)."""
    cells = {}

    def bone(a, b, c):
        for q in pixels(a, b):
            cells[q] = c
    ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    palm = (wrist[0] + ca * 2.4 * size, wrist[1] + sa * 2.4 * size)
    for off in (-1, 0, 1):
        bone((wrist[0] - sa * off, wrist[1] + ca * off), (palm[0] - sa * off * 1.3, palm[1] + ca * off * 1.3), tones[1])
    for k, (off, bow, long) in enumerate(((-1.5, -1.0, 1.0), (0.0, -0.8, 1.15), (1.5, -0.6, 1.0), (2.4, 1.6, 0.7))):
        a0 = angle + (off * spread if k < 3 else 70)
        base = (palm[0] - sa * off * 0.8, palm[1] + ca * off * 0.8) if k < 3 else (wrist[0] - sa * 1.6, wrist[1] + ca * 1.6)
        mid = (base[0] + math.cos(math.radians(a0)) * 3.2 * size * long, base[1] + math.sin(math.radians(a0)) * 3.2 * size * long)
        a1 = a0 + bow * curl
        tip = (mid[0] + math.cos(math.radians(a1)) * 3.4 * size * long, mid[1] + math.sin(math.radians(a1)) * 3.4 * size * long)
        sx, sy = -math.sin(math.radians(a0)), math.cos(math.radians(a0))
        s = 0.9 if sy > 0 or (sy == 0 and sx > 0) else -0.9        # two pixels thick to the knuckle, the lower one in shade
        bone((base[0] + sx * s, base[1] + sy * s), (mid[0] + sx * s * 0.6, mid[1] + sy * s * 0.6), tones[0])
        bone(base, mid, tones[1] if k != 0 else tones[2])
        bone(mid, tip, tones[2])
        cells[(int(round(mid[0])), int(round(mid[1])))] = tones[0]              # the knuckle
    ink(cv, cells, "0")
    return palm


def fill(cv, poly, c, dark):
    """A polygon's pixels with their outline, all of one letter (None: the outline alone); the pixels it covers."""
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    body = {(x, y) for y in range(math.floor(min(ys)) - 1, math.ceil(max(ys)) + 1) for x in range(math.floor(min(xs)) - 1, math.ceil(max(xs)) + 1)
            if cover(poly, x, y) >= 0.5}
    for (x, y) in body:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in body:
                cv.dot(x + dx, y + dy, dark)
    if c:
        for (x, y) in body:
            cv.dot(x, y, c)
    return body


def arm(cv, shoulder, wrist, side, hand, drape=6.0, swing=0.0, lit=True):
    """A bell sleeve over a brass forearm. `side` bends the elbow; `hand`: (angle, spread, curl). The sleeve's mouth hangs open, crimson inside."""
    elbow, wrist = bend(shoulder, wrist, 8.0, 10.0, side)
    fx, fy = wrist[0] - elbow[0], wrist[1] - elbow[1]
    n = math.hypot(fx, fy) or 1.0
    fx, fy = fx / n, fy / n
    cuff = (elbow[0] + fx * 5.4, elbow[1] + fy * 5.4)
    cv.tube([cuff, wrist], [3.2, 2.6], [KEY[c] for c in ("97531" if lit else "75321")], KEY["0"], rings=(3, 2))      # the forearm
    claw(cv, wrist, *hand, tones="368" if lit else "247")
    px, py = -fy, fx                                           # across the forearm, pointing down
    if py < 0 or (abs(py) < 0.05 and px * side < 0):
        px, py = -px, -py
    up = (cuff[0] - px * 3.0, cuff[1] - py * 3.0)
    low = (cuff[0] + px * 3.4 - fx * 1.0 + swing, cuff[1] + py * 3.4 + drape)
    under = (elbow[0] + px * 3.0 - fx * 2.0, elbow[1] + py * 3.0 + drape * 0.35)
    fill(cv, [up, (cuff[0] + fx * 1.6, cuff[1] + fy * 1.6 + 1.0), low], "B" if lit else "A", "A")      # the lining
    tones = "bcdef" if lit else "abcde"
    cv.tube([shoulder, elbow], [6.4, 6.8], [KEY[c] for c in tones[::-1][1:]], KEY["a"])
    body = fill(cv, [(shoulder[0] - 0.5, shoulder[1] - 2.0), (elbow[0] - px * 3.2, elbow[1] - py * 3.2), up, low, under], None, "a")
    if body:
        xs, ys = [q[0] for q in body], [q[1] for q in body]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        for (x, y) in body:
            v = 0.92 - 0.55 * (y - y0) / max(1.0, y1 - y0) - 0.22 * (x - x0) / max(1.0, x1 - x0)
            fold = ((x - cuff[0]) * fx + (y - cuff[1]) * fy + 40.0) / 4.6 % 1.0      # folds fall round the arm, four or five px apart
            v += -0.21 if fold < 0.21 else 0.11 if fold < 0.42 else 0.0
            cv.dot(x, y, tones[max(0, min(4, int(v * 5)))])
        for k, q in enumerate(pixels(up, low)):                # the gilt edge of its mouth
            cv.dot(q[0], q[1], ("8" if k < 3 else "6" if k < 7 else "4") if lit else ("7" if k < 3 else "5" if k < 7 else "3"))
    return elbow, wrist


RIBS = check((                                                 # the open chest: brass ribs like the bars of a grate over a furnace of soul fire
    ".000000000.",
    "09878776540",
    "8pqrsrqppp4",
    "7qstutsrqp4",
    "08787766540",
    "7rstuutsrp3",
    "7qstuuttsq3",
    "08776665430",
    "6prsttsrqp3",
    ".0766555430",
    "..0qrsrqp0.",
    "...055430..",
    "....0000...",
))
BUCKLE = check((".0880.", "089970", "88ut65", "87ts54", "076540", ".0540."))


EYE_CELL = 11


def eye(cv, look):
    """A floating eye: a ball of old ivory held in a brass ring, a wide iris of soul fire. `look`: (dx, dy) the way it looks, a unit at most."""
    c = EYE_CELL / 2.0
    n = math.hypot(*look) or 1.0
    ix, iy = c - 0.25 + look[0] / n * 1.35, c - 0.25 + look[1] / n * 1.35

    def at(x, y):
        dx, dy = x - c, y - c
        r = math.hypot(dx, dy)
        lit = -(dx * 0.62 + dy * 0.78) / max(0.6, r)
        if r >= 5.2:
            return None
        if r >= 4.3:
            return "0"
        if r >= 3.35:
            return "9" if lit > 0.75 else "7" if lit > 0.25 else "5" if lit > -0.4 else "3"
        i = math.hypot(x - ix, y - iy)
        if i < 0.72:
            return "0"
        if i < 1.55:
            return "u" if (x - ix) + (y - iy) < -0.6 else "t"
        if i < 2.25:
            return "r"
        return "n" if lit * r > 1.4 else "m" if lit * r > -0.8 else "k"
    for y in range(EYE_CELL):
        for x in range(EYE_CELL):
            p = common(at, x, y)
            if p:
                cv.dot(x, y, p)


COG_FRAMES = 6


def fire_cog(cv, k):
    """The cog it throws: a brass cog with a burning heart, in a pinwheel of soul fire torn back off its teeth. An eighth of a turn makes the
    loop (eight teeth, four tongues over two of them each: a quarter for the fire, which runs at twice the cog's pace)."""
    c, turn = 11.0, k * 45.0 / COG_FRAMES

    def fire(x, y):
        dx, dy = x - c, y - c
        r, a = math.hypot(dx, dy), math.degrees(math.atan2(dy, dx)) - turn * 2
        a = (a + 9.0 * max(0.0, r - 5.0)) % 90 / 90.0          # each tongue leans back the farther out it is
        reach = 6.6 + 4.4 * (1 - abs(a - 0.42) / 0.58) ** 1.5 if abs(a - 0.42) < 0.58 else 6.6
        if r > reach or r < 4.0:
            return None
        heat = (reach - r) / max(0.1, reach - 4.6)
        return "u" if heat > 0.55 else "t" if heat > 0.24 else "s" if heat > 0.05 else "r"

    def brass(x, y):
        dx, dy = x - c, y - c
        r, a = math.hypot(dx, dy), math.degrees(math.atan2(dy, dx)) - turn
        lit = -(dx * 0.62 + dy * 0.78) / max(1.0, r)
        if r < 1.7:
            return "u"
        if r < 2.6:
            return "1"
        if r < 4.9:
            return "8" if lit > 0.5 else "6" if lit > -0.1 else "4" if lit > -0.6 else "3"
        if r < 7.0 and abs(math.sin(math.radians((a % 45) - 22.5))) * r < 1.35:
            return "9" if lit > 0.5 else "7" if lit > -0.1 else "4"
        return None
    cells, burning = {}, {}
    for y in range(22):
        for x in range(22):
            f, b = common(fire, x, y), common(brass, x, y)
            if b:
                cells[(x, y)] = b
            if f:
                burning[(x, y)] = f
    ink(cv, cells, "0")
    for q, f in burning.items():                               # the fire licks over its outline, never over the brass
        if q not in cells:
            cv.dot(q[0], q[1], f)


GRAVE_W, GRAVE_H, GRAVES = 28, 17, 10


def grave(cv, k):
    """Where a dead man will climb out: a gear burns itself into the ground (0-3), soul fire stands up on it (4 on), a hand comes through (6 on)."""
    cx, cy, rx, ry = 14.0, 13.2, 12.0, 3.0
    done = min(1.0, (k + 1) / 4.0)
    for y in range(8, GRAVE_H):
        for x in range(GRAVE_W):
            dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            r, a = math.hypot(dx, dy), (math.degrees(math.atan2(dy, dx)) + 270) % 360
            tooth = abs((a % 30) / 30.0 - 0.5) < 0.25
            if a / 360.0 > done:
                continue
            if 0.80 <= r < 1.0 or tooth and 1.0 <= r < 1.16:
                cv.dot(x, y, "t" if r < 0.92 and (x + k) % 3 == 0 else "s" if r < 1.0 else "r")
            elif r < 0.80 and k >= 3:
                cv.dot(x, y, "0" if r < 0.55 else "p" if r < 0.7 else "q")
    if k >= 4:                                                 # the fire round it, in tongues that lean and lick
        for n, (x0, tall, wide) in enumerate(((3.5, 6.5, 2.0), (7.5, 9.5, 2.3), (20.5, 9.0, 2.3), (24.5, 6.0, 1.9))):
            tall += 1.6 * math.sin(k * 1.9 + n * 2.3)
            foot = 14.2 - (0.8 if n in (1, 2) else 0.0)

            def tongue(x, y):
                up = (foot - y) / tall
                if not 0 <= up < 1:
                    return None
                mid = x0 + 1.3 * up * math.sin(up * 3.2 + k * 1.3 + n * 1.7)
                half = wide * (1 - up) ** 0.75 * (0.75 + 0.5 * math.sin(min(1.0, up * 2.2) * math.pi / 2))
                side = abs(x - mid)
                if side > half:
                    return None
                heat = (1 - side / max(0.1, half)) * (1 - 0.6 * up)
                return "u" if heat > 0.46 else "t" if heat > 0.20 else "s"
            for y in range(1, GRAVE_H):
                for x in range(GRAVE_W):
                    c = common(tongue, x, y)
                    if c:
                        cv.dot(x, y, c)
    if k >= 6:                                                 # the hand
        up = (3, 6, 8, 9)[k - 6]
        hand = (".S.R.S.", "RT.TSRS", "STRTSTR", ".STTTSR", ".RTTSQ.", "..STR..", "..STR..", "..RSQ..", "..RSQ..", "..RSQ..", "..RSQ..")
        cells = {}
        for j, row in enumerate(hand[:up + 1]):
            for i, ch in enumerate(row):
                if ch != ".":
                    cells[(11 + i, 13 - up + j)] = ch
        ink(cv, cells, "P")


def hood_gore(cv):
    cowl(cv, empty=True)


def shard_gore(cv):
    """A piece of the broken halo: two of its teeth, the ends snapped."""
    whole = Canvas(KIT)
    halo(whole, -135.0, dead=True)
    keep = {q for q in whole.px if -142 < math.degrees(math.atan2(q[1] + 0.5, q[0] + 0.5)) < -66}
    for q in keep:
        inside = all((q[0] + a, q[1] + b) in keep or (q[0] + a, q[1] + b) not in whole.px for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        cv.put(q[0], q[1], whole.px[q] if inside else KEY["0"])


def robe_gore(cv):
    """A rag of its robe, gilt along one edge."""
    cloth(cv, [(0, 0, 11), (5, -1, 13), (12, 2, 12)], 3, cut=lambda u: 12 - 7 * abs(math.sin(u * 7.0)) * u, trim=lambda u, over: "7" if 0 <= over < 1 and u < 0.6 else None)
