"""The Mechactus Core's mech (0.65.0, 2026-12-23), a sprite of its own. Run from the repo root:

    python -P art/bosses/mechactus/make_mechactus_form.py [--preview DIR] [--no-export]

The user on the last one, which was the boss's own model drawn at half scale (make_mechactus_art.py's `form_scale`, kept in
previous/): "improve its design as it is still below average quality". Halved, its shapes fell between pixels: the guns ate the
body, the face was a smudge, the legs were sticks. This one is drawn for its size, from the user's reference mech taken at 0.32
as the guide (the hat's notched crown and rolled brim, the saguaro on the visor, layered light plates over a dark frame, lime
seams, the rifle and the four-bored minigun, the cactus missile on the back):
  - the hat, the head, the shoulders, the chest and the waist are pixel maps placed by hand, a bigger head and hat than the
    reference's so the face reads at once;
  - the legs are posed (two bones, the knee forward) and their plates shaded from their own outline (`plate`): a lit edge, flat
    tones, a dark far edge; the feet are pixel maps;
  - the guns are drawn at four times the size in their own space, turned to each aim and brought to pixels by majority, then
    outlined again, so no aim is a rotated sprite.
Writes the sheets of Content/Bosses/Mechactus/Form/, the gores, the Core's icon and MechactusFormRigData.cs.
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "trashtr0m"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "templates"))
from rig import RAMP  # noqa: E402
from pixkit import export  # noqa: E402

ST = [tuple(c[:3]) for c in RAMP["steel"]]
CA = [tuple(c[:3]) for c in RAMP["cactus"]]
FR = [tuple(c[:3]) for c in RAMP["frog"]]
OL = [tuple(c[:3]) for c in RAMP["olive"]]
FE = [tuple(c[:3]) for c in RAMP["fel"]]
OK = [tuple(c[:3]) for c in RAMP["oak"]]
HI = [tuple(c[:3]) for c in RAMP["hide"]]
GI = [tuple(c[:3]) for c in RAMP["gilt"]]
EM = [tuple(c[:3]) for c in RAMP["ember"]]
WHITE = (255, 255, 255)

RAMPS = (ST, CA, FR, OL, FE, OK, HI, GI, EM)
WHERE = {}
for _r in RAMPS:
    for _i, _c in enumerate(_r):
        WHERE.setdefault(_c, (_r, _i))

# The pixel maps' letters: steel 0-8; cactus a-e (dark to light), f its brightest; fel k-r (k the visor's dark, q the lamps);
# oak A-F and hide G (the hat); gilt W-Z.
KEY = {str(i): ST[i] for i in range(9)}
KEY.update(zip("abcde", CA))
KEY["f"] = FR[7]
KEY.update(zip("klmnopqr", FE))
KEY.update(zip("ABCDEF", OK))
KEY["G"] = HI[6]
KEY.update(zip("WXYZ", (GI[1], GI[3], GI[7], GI[8])))
KEY.update(zip("stuvwx", OL))
LAMPS = "pqr"                                     # drawn full-bright in game too


class Cv:
    """Pixels by position, and which of them are lamps."""

    def __init__(self):
        self.px = {}
        self.lamp = set()

    def put(self, x, y, col, lamp=False):
        self.px[(x, y)] = col
        if lamp:
            self.lamp.add((x, y))
        else:
            self.lamp.discard((x, y))

    def rows(self, x0, y0, rows, dark=0, lamps=True):
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch in KEY:
                    lamp = lamps and ch in LAMPS
                    self.put(x0 + dx, y0 + dy, KEY[ch] if lamp else shade(KEY[ch], -dark), lamp)

    def over(self, other, dx=0, dy=0):
        for (x, y), c in other.px.items():
            self.put(x + dx, y + dy, c, (x, y) in other.lamp)


def shade(col, d):
    """A colour `d` steps up or down its own ramp."""
    if d == 0 or col not in WHERE:
        return col
    ramp, i = WHERE[col]
    return ramp[max(0, min(len(ramp) - 1, i + d))]


# ------------------------------------------------------------------------------------------------------------------
# Shaped parts
# ------------------------------------------------------------------------------------------------------------------
LIGHT = (-0.62, -0.78)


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
        L = math.hypot(ex, ey) or 1.0
        t = max(0.0, min(1.0, ((x - x1) * ex + (y - y1) * ey) / (L * L)))
        d = math.hypot(x - x1 - ex * t, y - y1 - ey * t)
        if d < best[0]:
            best = (d, (ey / L * s, -ex / L * s))
    return best


def plate(cv, poly, ramp=ST, lo=4, hi=8, outline=0, bevel=2.2, dark=0, lit_outline=1):
    """An armour plate: flat tones from its lit corner to its far one, a bright edge where it faces the light, a dark one where
    it turns away, and a one-pixel outline of its own ramp."""
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    box = [(x, y) for y in range(math.floor(min(ys)) - 1, math.ceil(max(ys)) + 1)
           for x in range(math.floor(min(xs)) - 1, math.ceil(max(xs)) + 1)]
    body = {p for p in box if cover(poly, *p) >= 0.5}
    if not body:
        return body
    along = {p: -(p[0] * LIGHT[0] + p[1] * LIGHT[1]) for p in body}
    a0, a1 = min(along.values()), max(along.values())
    for (x, y) in body:
        d, (nx, ny) = nearest_edge(poly, x + 0.5, y + 0.5)
        k = (along[(x, y)] - a0) / max(1.0, a1 - a0)                # 0 at the lit corner, 1 at the far one
        t = 0.80 - 0.62 * k + max(0.0, 1.0 - d / bevel) * (nx * LIGHT[0] + ny * LIGHT[1]) * 0.42
        i = max(lo, min(hi, int(round(lo + (hi - lo) * t))))
        cv.put(x, y, shade(ramp[i], -dark))
    for (x, y) in body:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if q not in body:
                cv.put(q[0], q[1], ramp[lit_outline if (dx, dy) in ((-1, 0), (0, -1)) else outline])
    return body


def limb(cv, a, b, w, cols, dark=0, rings=None):
    """A straight round bar from a to b, `cols` across it from its lit side, outlined; `rings`: (from, to, colours in turn) of
    its length given to a ribbed boot."""
    ex, ey = b[0] - a[0], b[1] - a[1]
    L = math.hypot(ex, ey) or 1.0
    ux, uy = ex / L, ey / L
    nx, ny = uy, -ux
    if nx * LIGHT[0] + ny * LIGHT[1] < 0:
        nx, ny = -nx, -ny
    body = {}
    r = w / 2.0
    for y in range(math.floor(min(a[1], b[1]) - r) - 1, math.ceil(max(a[1], b[1]) + r) + 2):
        for x in range(math.floor(min(a[0], b[0]) - r) - 1, math.ceil(max(a[0], b[0]) + r) + 2):
            px, py = x + 0.5 - a[0], y + 0.5 - a[1]
            t = px * ux + py * uy
            if -0.6 <= t <= L + 0.6:
                s = px * nx + py * ny
                if abs(s) <= r:
                    k = min(len(cols) - 1, int((r - s) / w * len(cols)))
                    col = cols[k]
                    if rings and rings[0] <= t / L <= rings[1]:
                        col = rings[2][int(t) % len(rings[2])]
                    body[(x, y)] = col
    for (x, y), col in body.items():
        cv.put(x, y, shade(col, -dark))
    for (x, y) in body:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in body:
                cv.put(x + dx, y + dy, ST[0])


# ------------------------------------------------------------------------------------------------------------------
# The body's pixel maps (facing left; x from the hips' middle, y from the ground, the upper body at rest)
# ------------------------------------------------------------------------------------------------------------------
HAT = (-9, -51, (
    ".....AA..AA......",
    "....AFEAAEDA.....",
    "....AFEDDDCA.....",
    "....AEEDDDCA..AA.",
    ".AA.AEDDDCCA.AEDA",
    "AFEAAEDDDCCAADDCA",
    "AEEDABYYBBBADDCCA",
    ".AEEDAAAAAADDCCA.",
    "..ADEEDDDDDDCCA..",
    "...AADDDDCCCAA...",
    ".....AAAAAAA.....",
))
HEAD = (-7, -41, (
    ".00000000000.",
    "043kkkkkkk330",
    "07kkkrqkkk430",
    "07kqkrqkqk4p0",
    "07kqkqqkqk3q0",
    "06kqqqqkqk430",
    "06kkkqqqqk330",
    ".05kkqqkk320.",
    "..000000000..",
))
HATCH = (-10, -43, (                               # the head once its pilot has gone out of the top of it, the hat with them:
    "................00000..",                      # its lid thrown right back on its hinge, the works bare and glowing
    ".......q.r.q..008877650",
    "....00qqrrrqq0877665430",
    "...0440qrrrq0Y655443000",
    "...043qqrrrq33000000...",
    "...07kkkrqkkk430.......",
    "...07kqkrqkqk4p0.......",
    "...07kqkqqkqk3q0.......",
    "...06kqqqqkqk430.......",
    "...06kkkqqqqk330.......",
    "....05kkqqkk320........",
    ".....000000000.........",
))
FAR_SHOULDER = (-14, -36, (
    "...00000",
    ".0087776",
    "08877766",
    "08777665",
    "07776655",
    "07666554",
    "06655443",
    ".0pppqp0",
    ".0111110",
    "..00000.",
))
CHEST = (-8, -34, (
    "..00111111100..",
    ".07702333210650",
    "087770111106650",
    "087766000066550",
    "08Y6666q566Y540",
    "0776665q4655440",
    "0766655q4000430",
    "0665554p3444330",
    "0554443p2000220",
    ".0ppqqp0pppmm0.",
    "..00000.00000..",
))
NEAR_SHOULDER = (3, -37, (
    "...0000000...",
    ".00887777600.",
    "0888777746650",
    "0877776747650",
    "0877766647550",
    "0776666646Y40",
    "0766665546540",
    "0665555545440",
    ".05444444430.",
    ".0ppqqqpppm0.",
    "..012221110..",
    "...0000000...",
))
BELLY = (-6, -24, (
    ".0111111110.",
    "066655443210",
    "055544332110",
    ".0111111110.",
    ".0565543210.",
    ".0111111110.",
))
BELT = (-7, -18, (
    ".00000000000000.",
    "02210YZY03322210",
    "01110XYX02221110",
    ".01100001111110.",
    "..00...000000 0.".replace(" ", "0"),
))
PACK = (12, -34, (
    ".0000.",
    "033210",
    "043210",
    "0432q0",
    "0432q0",
    "0432p0",
    "043210",
    "032110",
    ".0110.",
    "..00..",
))
FOOT = (-7, -4, (
    "...0000000...",
    ".00776665400.",
    "0777660654330",
    "0660650540320",
    "0000000000000",
))
FOOT_TOE = (-7, -5, (                              # pushing off: the heel up, the toes down
    ".......00000.",
    "....00665430.",
    ".0077666540..",
    "0777606540...",
    "066050540....",
    "0000000000...",
))
FOOT_HEEL = (-7, -5, (                             # coming down: the toes up
    "...000000....",
    ".00777665000.",
    "0777660654330",
    "0660650540320",
    ".000000543320",
    "......0000000",
))
ANKLE = (-3, -7, (
    "0123210",
    ".01110.",
    "0123210",
))

# The guns, pointing left; the grip each turns about is (column, row) from the map's corner.
MUZZLE_A = (
    "..aaaa..",
    ".affeea.",
    "afekkeda",
    "afekkdda",
    "akkeekka",
    "akkeekka",
    "aeekkdda",
    "aedkkdca",
    ".adddca.",
    "..aaaa..",
)
MUZZLE_B = (
    "..aaaa..",
    ".affeea.",
    "akkfekka",
    "akkeekka",
    "afeeedda",
    "aeeeddda",
    "akkddkka",
    "akkddkka",
    ".adddca.",
    "..aaaa..",
)
MUZZLE_AB = (                                      # halfway from A to B, and from B back to A: with only those two, 45 degrees
    "..aaaa..",                                    # apart, the drum flickered instead of turning (0.65.1)
    ".affeea.",
    "afefkkda",
    "akkekkda",
    "akkeedda",
    "aeeedkka",
    "aekkdkka",
    "aekkddca",
    ".adddca.",
    "..aaaa..",
)
MUZZLE_BA = (
    "..aaaa..",
    ".affeea.",
    "afkkeeda",
    "afkkekka",
    "afeeekka",
    "akkeddda",
    "akkdkkda",
    "aeddkkca",
    ".adddca.",
    "..aaaa..",
)
SPIN = (MUZZLE_A, MUZZLE_AB, MUZZLE_B, MUZZLE_BA)  # a quarter turn, 22.5 degrees a phase; the next quarter looks the same
MINIGUN = (
    ".......aaaaa...",
    "aaaaaaaeeeeda..",
    "ceeeeeeefeedda.",
    "cddddddddddddca",
    "baaaaasssapqqpa",
    "bstttttstsaaaaa",
    "bsssssssadddcca",
    "caeedassaeddcca",
    "a.aaaaaaadddca.",
    ".........aaaa..",
)
RIFLE = (
    "..aa............aaaaa......",
    ".aefa..........akmqka......",
    ".aeeaaaaaaaaaaaakkkkaaaaa..",
    "aeffffeeeeeeeeeaeeeeeddddca",
    "akkeeeeeeedddddaeeeddddccba",
    "aaaasssssssssssaddddcccbbba",
    ".aeeaasaaaaaaasapqqqppaaaa.",
    "..aaa.aeeeddda.aaaaaaa.....",
    ".......aaaaaa..............",
)
NEAR_GRIP, FAR_GRIP = (8.5, 5.0), (19.5, 5.0)


def check_maps():
    for name, value in list(globals().items()):
        if isinstance(value, tuple) and len(value) == 3 and isinstance(value[2], tuple):
            widths = {len(r) for r in value[2]}
            assert len(widths) == 1, (name, [len(r) for r in value[2]])


def stamp(cv, part, dx=0, dy=0, dark=0):
    x0, y0, rows = part
    cv.rows(x0 + dx, y0 + dy, rows, dark)


THIGH, SHIN = 5.6, 5.0


def knee_of(hip, ankle):
    """Two bones, the knee to the front (the left)."""
    dx, dy = ankle[0] - hip[0], ankle[1] - hip[1]
    d = max(0.1, min(THIGH + SHIN - 0.05, math.hypot(dx, dy)))
    a = math.acos(max(-1.0, min(1.0, (THIGH * THIGH + d * d - SHIN * SHIN) / (2 * THIGH * d))))
    base = math.atan2(dy, dx)
    return hip[0] + THIGH * math.cos(base + a), hip[1] + THIGH * math.sin(base + a)


GUARD = ((-0.8, 0.0), (-0.2, 3.0), (1.4, 4.3), (6.0, 4.3), (7.6, 3.0), (8.2, 0.4), (7.0, -2.0), (5.2, -3.0), (1.4, -3.0), (-0.2, -2.0))
KNEE = 4.2                                         # where the guard's knee lame laps over it, along the thigh


def leg(cv, hip, foot, dark=0, foot_map=FOOT):
    """One leg: a dark thigh joint, the shin, a ringed ankle, the foot, and the guard over the thigh and the knee: flat facets
    from its bright front to its dark back, a knee lame lapped over them and a bolt (the far one: facets only)."""
    fx, fy = int(round(foot[0])), int(round(foot[1]))
    ankle = (foot[0], foot[1] - 6.5)
    knee = knee_of(hip, ankle)
    limb(cv, hip, knee, 6, (ST[3], ST[2], ST[1], ST[1]), dark)
    limb(cv, knee, ankle, 6, (ST[6], ST[5], ST[4], ST[3]), dark)
    stamp(cv, ANKLE, fx, fy, dark)
    stamp(cv, foot_map, fx, fy, dark)
    # the guard, in the thigh's own space: u along it from the hip, v out to its front (up, when the thigh is raised level)
    ux, uy = (knee[0] - hip[0]) / THIGH, (knee[1] - hip[1]) / THIGH
    vx, vy = -uy, ux

    def at(u, v):
        return hip[0] + ux * u + vx * v, hip[1] + uy * u + vy * v

    armour = plate(cv, [at(u, v) for u, v in GUARD], ST, 5, 8, dark=dark)
    for x, y in armour:
        px, py = x + 0.5 - hip[0], y + 0.5 - hip[1]
        u, v = px * ux + py * uy, px * vx + py * vy
        if dark:
            c = 8 if v > 2.4 else 7 if v > 0.7 else 6 if v > -0.6 else 5 if v > -1.8 else 4
            c -= u > 5.0
        elif u < KNEE:
            c = 8 if v > 2.3 else 7 if v > 0.6 else 6 if v > -0.3 else 5 if v > -1.7 else 4
        elif u < KNEE + 1:
            c = 2
        else:
            c = (7 if v > 0.7 else 6 if v > -0.3 else 4) + (u < KNEE + 2)
        cv.put(x, y, shade(ST[c], -dark))
    if dark:
        return
    bolt = tuple(math.floor(k) for k in at(2.0, -1.6))
    if bolt in armour:
        cv.put(bolt[0], bolt[1], KEY["Y"])
    # its lime seam down the guard's back edge, in place of its outline there
    low = max(y for _, y in armour)
    for k, ch in enumerate("pqp"):
        y = low - 4 + k
        row = [x for x, yy in armour if yy == y]
        if row:
            cv.put(max(row) + 1, y, KEY[ch], True)


UP = 2                                             # the whole upper body sits this much lower than its maps say
FEET = {"flat": FOOT, "toe": FOOT_TOE, "heel": FOOT_HEEL}


class Pose:
    """One body frame: the hips' drop, the upper body's lean, and each foot (x, y, which map); `jets`: the boots' flame, or None."""

    def __init__(self, name, bob=0, lean=0, near=(8, 0, "flat"), far=(-7, 0, "flat"), jets=None, hips=(4.5, -3.5)):
        self.name, self.bob, self.lean, self.near, self.far, self.jets, self.hips = name, bob, lean, near, far, jets, hips


STRIDE = 7.0                                       # art px a planted foot travels either side of its middle
STEP_LIFT = 5.0


def walk_foot(phase, middle):
    """A foot's place at a phase of the walk (0: it lands in front; 0.5: it leaves the ground behind)."""
    phase %= 1.0
    if phase < 0.5:
        x = -STRIDE + 4.0 * STRIDE * phase
        return middle + x, 0, "heel" if phase < 0.06 else ("toe" if phase > 0.44 else "flat")
    k = (phase - 0.5) * 2.0
    e = k * k * (3.0 - 2.0 * k)
    return middle + STRIDE - 2.0 * STRIDE * e, -round(math.sin(math.pi * k) * STEP_LIFT), "toe" if k < 0.55 else "heel"


WALK_FRAMES = 8


def frames():
    out = [Pose("Idle", b) for b in (0, 0, 1, 1)]
    for f in range(WALK_FRAMES):
        ph = f / WALK_FRAMES
        out.append(Pose("Walk", (0, 1, 1, 0)[f % 4], -1, walk_foot(ph + 0.5, 1.5), walk_foot(ph, -0.5),
                        hips=(3.0, -2.0)))
    out.append(Pose("Jump", -1, -1, (8, -1, "toe"), (-5, -3, "toe")))
    out.append(Pose("Fall", 0, 0, (9, -2, "flat"), (-8, -1, "heel")))
    out.append(Pose("Land", 2, 0, (9, 0, "flat"), (-8, 0, "flat")))
    for k in range(3):
        out.append(Pose("Rocket", 0, -1, (8, -2, "toe"), (-4, -3, "toe"), k))
    return out


FLAMES = (                                         # the boots' jets, from the sole down
    (".rZr.", ".rZr.", "qrZrq", ".qrq.", ".pqp.", "..q..", "..p.."),
    (".rZr.", "qrZrq", "qrZrq", ".qrq.", ".pqp.", ".pqp.", "..p..", "..n.."),
    (".rZr.", ".rZr.", ".qrq.", ".qrq.", "..q..", ".pp.."),
)


def jet_at(foot):
    """Where a boot's jet leaves it: under the raised heel."""
    return int(round(foot[0])) - 1, int(round(foot[1])) + 1


def body(pose, hat=True):
    cv = Cv()
    b, dx = pose.bob + UP, pose.lean
    hips = -14.5 + pose.bob
    if pose.jets is not None:
        for f, foot in enumerate((pose.far, pose.near)):
            x, y = jet_at(foot)
            rows = FLAMES[(pose.jets + f) % len(FLAMES)]
            for k, row in enumerate(rows):
                for c, ch in enumerate(row):
                    if ch != ".":
                        cv.put(x - 2 + c, y + k, WHITE if ch == "Z" else KEY[ch], True)
    stamp(cv, PACK, dx, b)
    leg(cv, (pose.hips[1], hips), pose.far, 1, FEET[pose.far[2]])
    stamp(cv, FAR_SHOULDER, dx, b)
    stamp(cv, BELT, 0, b)
    leg(cv, (pose.hips[0], hips), pose.near, 0, FEET[pose.near[2]])
    stamp(cv, BELLY, dx, b)
    limb(cv, (9.5 + dx, -28 + b), (9.5 + dx, -22 + b), 5, (ST[3], ST[2], ST[1]), 0)
    stamp(cv, CHEST, dx, b)
    stamp(cv, NEAR_SHOULDER, dx, b)
    stamp(cv, HEAD if hat else HATCH, dx, b)
    if hat:
        stamp(cv, HAT, dx, b)
    return cv


# ------------------------------------------------------------------------------------------------------------------
# The guns, turned: each art pixel takes what covers most of it, and the outline is drawn again (never a rotated sprite)
# ------------------------------------------------------------------------------------------------------------------
def bare(rows):
    """The map without its outer outline (it is drawn again after turning)."""
    h, w = len(rows), len(rows[0])

    def empty(x, y):
        return not (0 <= x < w and 0 <= y < h) or rows[y][x] == "."

    return ["".join("." if rows[y][x] != "." and any(empty(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                    else rows[y][x] for x in range(w)) for y in range(h)]


def turned(cv, rows, grip, angle, at, dark=0, outline="a"):
    """Draws a gun map turned `angle` degrees down from level (it points left), its grip at `at`."""
    g = bare(rows)
    h, w = len(g), len(g[0])
    ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    r = int(math.hypot(len(rows), len(rows[0]))) + 2
    px = {}
    n = 6
    for y in range(int(at[1]) - r, int(at[1]) + r + 1):
        for x in range(int(at[0]) - r, int(at[0]) + r + 1):
            votes = {}
            for j in range(n):
                for i in range(n):
                    dx, dy = x + (i + 0.5) / n - at[0], y + (j + 0.5) / n - at[1]
                    lx, ly = dx * ca - dy * sa + grip[0], dx * sa + dy * ca + grip[1]
                    gx, gy = int(math.floor(lx)), int(math.floor(ly))
                    ch = g[gy][gx] if 0 <= gx < w and 0 <= gy < h else "."
                    votes[ch] = votes.get(ch, 0) + 1
            solid = n * n - votes.get(".", 0)
            if solid * 2 >= n * n:
                votes.pop(".", None)
                px[(x, y)] = max(votes, key=lambda c: (votes[c], c))
    for (x, y), ch in px.items():
        lamp = ch in LAMPS
        cv.put(x, y, KEY[ch] if lamp else shade(KEY[ch], -dark), lamp)
    for (x, y) in px:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in px:
                cv.put(x + dx, y + dy, KEY[outline])


def point(at, grip, angle, col, row):
    """Where a point of a gun map lands once turned."""
    ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    lx, ly = col - grip[0], row - grip[1]
    return at[0] + lx * ca + ly * sa, at[1] - lx * sa + ly * ca


def far_hand(angle):
    k = max(0.0, -angle / 90.0)
    d = max(0.0, angle / 60.0)
    return round(-7.0 - 5.0 * k + 2.0 * d) - 0.5, float(round(-20.0 - 6.0 * k + 2.0 * d))


def far_gun(angle):
    cv = Cv()
    hand = far_hand(angle)
    limb(cv, (-10.0, -27.0), (hand[0] + 0.5, hand[1]), 5, (ST[3], ST[2], ST[1]), 0)
    turned(cv, RIFLE, FAR_GRIP, angle, hand, dark=0)
    return cv


NEAR_HAND = (8.5, -20.0)                           # a whole number of pixels from the grip, so level guns are their maps
FOREARM = ((3.4, -1.2), (4.4, -3.0), (7.0, -4.2), (10.6, -4.0), (13.2, -2.4), (14.0, 0.2), (12.0, 1.4), (8.0, 0.6), (5.0, 0.8))


def near_gun(angle, spin):
    """The minigun's body turned, its bored muzzle always face-on (it is round: turned, its bores would smear), and the forearm's
    plate over its back."""
    cv = Cv()
    turned(cv, MINIGUN, NEAR_GRIP, angle, NEAR_HAND)
    mx, my = point(NEAR_HAND, NEAR_GRIP, angle, -2.0, 5.0)
    cv.rows(int(round(mx)) - 4, int(round(my)) - 5, SPIN[spin])
    bend = angle * 0.5                                               # the elbow stays by the body: the forearm turns half as far
    arm = [point(NEAR_HAND, NEAR_GRIP, bend, *q) for q in FOREARM]
    plate(cv, arm, ST, 4, 8, bevel=1.8)
    for col, row, ch in ((5.4, -1.0, "p"), (6.4, -2.0, "p"), (7.6, -2.4, "q"), (8.8, -2.4, "q"), (10.0, -2.0, "p"), (11.2, -1.2, "m")):
        x, y = point(NEAR_HAND, NEAR_GRIP, bend, col, row)
        cv.put(math.floor(x), math.floor(y), KEY[ch], True)
    return cv


# ------------------------------------------------------------------------------------------------------------------
# The missile on its back
# ------------------------------------------------------------------------------------------------------------------
MISSILE = (5, -60, (
    ".....a........",
    "....aea.......",
    "....aeda......",
    "...aeedca.....",
    "...afedca.....",
    "..aeeeddca....",
    "..aferddca....",
    "..aeeeedca....",
    ".aeeedddcba...",
    ".afereddcca...",
    ".aeeeedrcba...",
    ".abccccccba...",
    ".aaaaaaaaaa.a.",
    ".afecedcdcaaea",
    ".aeecedcdcaeda",
    ".aeecrdcdcafca",
    ".aeecedcrcaeca",
    ".afecedcdcaeba",
    ".aeecedcdaedba",
    ".aeercdcddddba",
    ".aeecedcdccba.",
    ".afecedcdaaa..",
    ".aeecedrdca...",
    ".aeecedcdca...",
    ".aeecedcdca...",
    ".afecrdcdca...",
    ".aeecedcdca...",
))


MISSILE_SEEN = -31                                 # rows under this are behind the body: the rack's sheet stops there
RISE = 4                                           # art px between two frames of the next missile coming up
RACK_FRAMES = 7


def rack(frame):
    """The missile on the rack (0) or the next one rising to it."""
    cv = Cv()
    x0, y0, rows = MISSILE
    for k, row in enumerate(rows):
        y = y0 + UP + k + frame * RISE
        if y <= MISSILE_SEEN:
            cv.rows(x0, y, (row,))
    return cv


def mech(pose=None, aim=10, spin=0, missile=0, hat=True):
    """The whole of it as the game draws it: the missile, the rifle, the body, the minigun."""
    pose = pose or Pose("Idle")
    cv = Cv()
    if missile is not None:
        cv.over(rack(missile), pose.lean, pose.bob)
    cv.over(far_gun(aim), pose.lean, pose.bob)
    cv.over(body(pose, hat))
    cv.over(near_gun(aim, spin), pose.lean, pose.bob)
    return cv


def image(cv, w, h, ox, oy, bg=None, lamps_only=False):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0) if bg is None else bg + (255,))
    for (x, y), c in cv.px.items():
        if lamps_only and (x, y) not in cv.lamp:
            continue
        if 0 <= x + ox < w and 0 <= y + oy < h:
            im.putpixel((x + ox, y + oy), tuple(c) + (255,))
    return im


# ------------------------------------------------------------------------------------------------------------------
# The rest: the missile in flight, the muzzle's flash, the empty mech, the parts, the icons
# ------------------------------------------------------------------------------------------------------------------
LEFT_ARM = (0, 15, (
    ".aa...",
    "aeda..",
    "afca..",
    "aeca..",
    "aeda..",
    "aeeddd",
    ".aeddd",
    "..aaaa",
))
TAIL = (
    "..aaeecedcdcaa...",
    ".aedaeecrdcaeca..",
    "aedcafecedcadcca.",
    "adcaaeecedcaacba.",
    "aa...abbbbba..aa.",
    "......01110......",
)
FLIGHT_FLAMES = (
    (".rZZr.", "qrZZrq", "qrZZrq", ".qrrq.", "..qp..", "..p..."),
    ("qrZZrq", "qrZZrq", ".qrrq.", ".pqqp.", "..qq..", "...n.."),
)
CORE = (
    "......0000......",
    "....00877600....",
    "...0887777650...",
    "..087kkkkkk650..",
    ".087kkkrqkkk550.",
    ".07kkqkrqkqkk50.",
    ".07kkqkqqkqkk40.",
    ".Y7kkqqqqkqkk4Y.",
    ".X6kkkkqqqqkk3X.",
    ".06kkkkqqkkkk30.",
    "ae06kkkqqkkk30ca",
    "aee06kkkkkk30dca",
    "aeeee055440dddca",
    ".aeeddeeddcdcca.",
    "..aaeeddcddcaa..",
    "....aaaaaaaa....",
)
FACE = (
    "....AAA.AAA.....",
    "....AFEAEDA.....",
    ".AA.AEDDDCA.AA..",
    "AFEAAEDDDCAADCA.",
    "AEEDABYYBBADDCA.",
    ".AEEDDDDDDDCCA..",
    "..AADDDDCCCAA...",
    "...00AAAAA00....",
    "..07kkkrqkkk40..",
    "..07kqkrqkqk40..",
    "..07kqkqqkqk40..",
    "..06kqqqqkqk30..",
    "..06kkkqqqqk30..",
    "...05kkqqkk30...",
    "....00000000....",
    "................",
)
FLASHES = (
    ".....r.....|.....r.....|..q..Z..q..|...qrZrq...|...rZZZr...|rrZZZZZZZrr|...rZZZr...|...qrZrq...|..q..Z..q..|.....r.....|.....r.....",
    "...........|.....q.....|.....r.....|...p.Z.p...|....rZr....|.qrZZZZZrq.|....rZr....|...p.Z.p...|.....r.....|.....q.....|...........",
    "...........|...........|...........|.....q.....|....qrq....|...qrZrq...|....qrq....|.....q.....|...........|...........|...........",
)
FLIGHT_W, FLIGHT_H = 17, 37


def flight_missile(frame):
    """The missile off its rack: the same body and its right arm, the left arm the mech hid, the fins, a boot of steel and the fire."""
    cv = Cv()
    rows = MISSILE[2]
    for k, row in enumerate(rows[:25]):
        cv.rows(2, k, (row,))
    cv.rows(LEFT_ARM[0], LEFT_ARM[1], LEFT_ARM[2])
    for k, row in enumerate(TAIL):
        cv.rows(0, 25 + k, (row,))
    for k, row in enumerate(FLIGHT_FLAMES[frame]):
        for c, ch in enumerate(row):
            if ch != ".":
                cv.put(5 + c, 31 + k, WHITE if ch == "Z" else KEY[ch], True)
    return cv


def flash(frame):
    cv = Cv()
    for y, row in enumerate(FLASHES[frame].split("|")):
        for x, ch in enumerate(row):
            if ch != ".":
                cv.put(x, y, WHITE if ch == "Z" else KEY[ch], True)
    return cv


HUSK_AIM = 30
HUSK_FRAMES = 3


def husk(heat):
    """The mech left standing, its hatch open and its guns let down; then overheating: a step lighter with gold lamps, then gold
    and white all over."""
    src = mech(None, HUSK_AIM, 0, None, False)
    if heat == 0:
        return src
    cv = Cv()
    for p, c in src.px.items():
        lamp = p in src.lamp
        ramp, i = WHERE.get(c, (ST, 4))
        k = i / (len(ramp) - 1)
        if heat == 1:
            col = GI[8] if lamp else shade(c, 1)
        else:
            col = WHITE if lamp or k > 0.9 else GI[min(9, 1 + int(round(k * 9)))]
        cv.put(p[0], p[1], col, lamp)
    return cv


def gores():
    out = {}
    for name, part in (("Hat", HAT), ("Head", HEAD), ("Shoulder", NEAR_SHOULDER)):
        cv = Cv()
        stamp(cv, part)
        out[name] = cv
    cv = Cv()
    stamp(cv, BELLY)
    stamp(cv, CHEST)
    out["Chest"] = cv
    cv = Cv()
    turned(cv, MINIGUN, NEAR_GRIP, 0, NEAR_HAND)
    mx, my = point(NEAR_HAND, NEAR_GRIP, 0, -2.0, 5.0)
    cv.rows(int(round(mx)) - 4, int(round(my)) - 5, MUZZLE_A)
    out["Gun"] = cv
    cv = Cv()
    turned(cv, RIFLE, FAR_GRIP, 0, far_hand(0))
    out["Rifle"] = cv
    cv = Cv()
    leg(cv, (4.5, -14.5), (8, 0))
    out["Leg"] = cv
    return out


def rows_image(rows):
    cv = Cv()
    cv.rows(0, 0, rows)
    return image(cv, len(rows[0]), len(rows), 0, 0)


def dimmed(im):
    """The recharging icon: its lamps out, everything two steps down."""
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    for y in range(im.height):
        for x in range(im.width):
            p = im.getpixel((x, y))
            if p[3] < 128:
                continue
            c = p[:3]
            if c in FE:
                c = ST[max(1, min(3, FE.index(c) - 2))]
            out.putpixel((x, y), shade(c, -2 if c not in ST[:4] else -1) + (255,))
    return out


# ------------------------------------------------------------------------------------------------------------------
# Sheets and rig data
# ------------------------------------------------------------------------------------------------------------------
class Sheet:
    """Equal cells cropped to what all of them use, one art pixel apart, with where the rig's origin falls in a cell."""

    def __init__(self, cvs, cols):
        xs = [x for cv in cvs for x, _ in cv.px]
        ys = [y for cv in cvs for _, y in cv.px]
        self.ox, self.oy = -min(xs), -min(ys)
        self.w, self.h = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
        self.cols, self.cvs = cols, cvs

    def image(self, lamps_only=False):
        rows = -(-len(self.cvs) // self.cols)
        out = Image.new("RGBA", (self.cols * (self.w + 1) - 1, rows * (self.h + 1) - 1), (0, 0, 0, 0))
        for i, cv in enumerate(self.cvs):
            out.paste(image(cv, self.w, self.h, self.ox, self.oy, None, lamps_only), ((i % self.cols) * (self.w + 1), (i // self.cols) * (self.h + 1)))
        return out

    def consts(self, name):
        return "%sCellW = %d, %sCellH = %d, %sOriginX = %d, %sOriginY = %d, %sColumns = %d" % (
            name, self.w * 2, name, self.h * 2, name, self.ox * 2, name, self.oy * 2, name, self.cols)


AIMS = list(range(-90, 61, 10))
OUT = "Content/Bosses/Mechactus/"
RIGDATA = OUT + "Form/MechactusFormRigData.cs"


def table(name, values, kind="short"):
    return "\t\tpublic static readonly %s[] %s = {\n\t\t\t%s,\n\t\t};" % (kind, name, ", ".join(str(int(round(v))) for v in values))


def write_rigdata(fr, sheets):
    names = [p.name for p in fr]
    far_m = [point(far_hand(a), FAR_GRIP, a, -0.5, 3.5) for a in AIMS]
    near_m = [point(NEAR_HAND, NEAR_GRIP, a, -6.5, 5.0) for a in AIMS]
    jet = next(p for p in fr if p.jets is not None)
    jets = [jet_at(jet.far), jet_at(jet.near)]
    mx, my, _ = MISSILE
    text = """// <auto-generated> by art/bosses/mechactus/make_mechactus_form.py - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.Bosses.Mechactus.Form
{
	/// <summary>The Mechactus Core's mech (game px, facing left; every sheet's origin is the ground between its feet).</summary>
	public static class MechactusFormRigData
	{
		public const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Frames = %d, Columns = %d;
		public const int Idle = %d, IdleFrames = %d, IdleTicks = 11, Walk = %d, WalkFrames = %d, Jump = %d, Fall = %d, Land = %d, Rocket = %d, RocketFrames = %d;
		/// <summary>Px walked in one turn of the walk: its planted feet don't slide.</summary>
		public const float WalkCycle = %gf;
		public const int AimMin = %d, AimMax = %d, AimStep = %d, Aims = %d, Spins = %d;
		public const int %s;
		public const int %s;
		/// <summary>The missile's rack: loaded, then the next one rising, lowest last; and its middle as it stands loaded.</summary>
		public const int RackFrames = %d, RackX = %d, RackY = %d;
		public const int %s;
		public const int HuskFrames = %d, %s;
		/// <summary>How far each body frame carries the guns and the missile with it.</summary>
%s
%s
%s
%s
%s
%s
%s
%s
	}
}
""" % (sheets["body"].w * 2, sheets["body"].h * 2, sheets["body"].ox * 2, sheets["body"].oy * 2, len(fr), sheets["body"].cols,
       names.index("Idle"), names.count("Idle"), names.index("Walk"), names.count("Walk"), names.index("Jump"), names.index("Fall"),
       names.index("Land"), names.index("Rocket"), names.count("Rocket"), STRIDE * 8.0,
       AIMS[0], AIMS[-1], AIMS[1] - AIMS[0], len(AIMS), len(SPIN), sheets["far"].consts("Far"), sheets["near"].consts("Near"),
       RACK_FRAMES, (mx + 6.5) * 2, (my + UP + FLIGHT_H / 2.0) * 2, sheets["rack"].consts("Rack").rsplit(",", 1)[0],
       HUSK_FRAMES, sheets["husk"].consts("Husk").rsplit(",", 1)[0],
       table("RideX", [p.lean * 2 for p in fr], "sbyte"), table("RideY", [p.bob * 2 for p in fr], "sbyte"),
       table("FarMuzzleX", [m[0] * 2 for m in far_m]), table("FarMuzzleY", [m[1] * 2 for m in far_m]),
       table("NearMuzzleX", [m[0] * 2 for m in near_m]), table("NearMuzzleY", [m[1] * 2 for m in near_m]),
       table("JetX", [j[0] * 2 + 1 for j in jets]), table("JetY", [j[1] * 2 + 10 for j in jets]))
    with open(os.path.join(os.getcwd(), RIGDATA), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def build():
    fr = frames()
    return fr, {
        "body": Sheet([body(p) for p in fr], 6),
        "far": Sheet([far_gun(a) for a in AIMS], 8),
        "near": Sheet([near_gun(a, s) for a in AIMS for s in range(len(SPIN))], 8),
        "rack": Sheet([rack(k) for k in range(RACK_FRAMES)], RACK_FRAMES),
        "husk": Sheet([husk(k) for k in range(HUSK_FRAMES)], HUSK_FRAMES),
    }


def export_all():
    fr, sheets = build()
    form = OUT + "Form/"
    export(sheets["body"].image(), form + "MechactusForm.png")
    export(sheets["body"].image(True), form + "MechactusForm_Glow.png")
    export(sheets["far"].image(), form + "MechactusForm_Far.png")
    export(sheets["far"].image(True), form + "MechactusForm_FarGlow.png")
    export(sheets["near"].image(), form + "MechactusForm_Near.png")
    export(sheets["near"].image(True), form + "MechactusForm_NearGlow.png")
    export(sheets["rack"].image(), form + "MechactusForm_Rack.png")
    export(sheets["husk"].image(), form + "MechactusForm_Husk.png")
    for name, cvs, w, h in (("MechactusCoreNuke", [flight_missile(k) for k in range(2)], FLIGHT_W, FLIGHT_H),
                            ("MechactusForm_Flash", [flash(k) for k in range(3)], 11, 11)):
        strip = Image.new("RGBA", (w, len(cvs) * (h + 1) - (0 if name == "MechactusCoreNuke" else 1)), (0, 0, 0, 0))
        for k, cv in enumerate(cvs):
            strip.paste(image(cv, w, h, 0, 0), (0, k * (h + 1)))
        export(strip, form + name + ".png")
    for name, cv in gores().items():
        s = Sheet([cv], 1)
        export(s.image(), OUT + "Gores/MechForm_Gore" + name + ".png")
    core = rows_image(CORE)
    export(core, OUT + "Items/MechactusCore.png")
    export(dimmed(core), form + "MechactusCooldownBuff.png")
    export(rows_image(FACE), form + "MechactusFormBuff.png")
    write_rigdata(fr, sheets)
    for k, s in sheets.items():
        print(k, s.w * 2, s.h * 2, len(s.cvs))


def sheet(cvs, path, scale=10, w=60, h=64, ox=34, oy=60, bgs=((120, 130, 150), (28, 30, 38)), cols=4):
    rows = -(-len(cvs) // cols)
    out = Image.new("RGB", (w * scale * cols, h * scale * rows * len(bgs)))
    for b, bg in enumerate(bgs):
        for i, cv in enumerate(cvs):
            im = image(cv, w, h, ox, oy, bg).resize((w * scale, h * scale), 0).convert("RGB")
            out.paste(im, ((i % cols) * w * scale, (b * rows + i // cols) * h * scale))
    out.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", default=None)
    ap.add_argument("--no-export", action="store_true")
    args = ap.parse_args()
    check_maps()
    if not args.no_export:
        export_all()
    if args.preview:
        os.makedirs(args.preview, exist_ok=True)
        fr = frames()
        sheet([mech(p, 10, i % len(SPIN)) for i, p in enumerate(fr)], os.path.join(args.preview, "frames.png"), 5, w=58, h=76, ox=32, oy=62, cols=6)
        sheet([mech(None, a, i % len(SPIN)) for i, a in enumerate(AIMS)], os.path.join(args.preview, "aims.png"), 5, w=58, h=66, ox=32, oy=62, cols=8,
              bgs=((120, 130, 150),))
        sheet([mech(None, 10, 0, k) for k in range(RACK_FRAMES)] + [husk(k) for k in range(HUSK_FRAMES)], os.path.join(args.preview, "rack_husk.png"),
              6, w=58, h=66, ox=32, oy=62, cols=5, bgs=((120, 130, 150),))


if __name__ == "__main__":
    main()
