"""What Bezorro's sword leaves in the air, his wings and his end (D4), 0.70.0: the light along a cut (worked out from the blade's own path, so it
always lies on it), the hind wings under the lifted wing cases, the cracks of light that run over him as he dies and how he comes apart.
"""
import math
import random

import bezorro_model as M
from bezorro_model import AETHER, CHITIN, CX, CY, GOLD, INK, KIT, LILAC, PEWTER, Bent, Frame, Part, Plates, Poly, Rig, Tube, lerp
from bezorro_moves import pose, tween

LIT = (AETHER[1], AETHER[2], AETHER[3], AETHER[5])               # from the tail of a cut's light to the blade


# ---- the light of a cut ---------------------------------------------------------------------------------------------------------------------------------

def blade_at(p, share):
    r = Rig(p)
    return lerp(r.guard[0], r.tip[0], share), lerp(r.guard[1], r.tip[1], share)


STREAKS = (1.0, 0.72, 0.90, 0.55, 0.80, 0.62, 0.95, 0.50)      # how far back each line of the light reaches, from the inside of the arc out


def cut_light(run, k, back=1.7, fade=0.0, steps=34):
    """The light behind the blade in frame `k` of `run` (poses): a crescent along the way it came in the last `back` frames, sharp at both ends,
    its outer edge the path of the tip, its tail fraying into lines; `fade`: how much of it has died already (from the tail and the inside)."""
    cv = KIT.canvas()
    first = max(0.0, k - back)
    line = []
    for i in range(steps + 1):
        u = lerp(first, k, i / steps)
        a = min(len(run) - 2, int(u))
        p = tween("t", run[a], run[a + 1], u - a)
        age = 1 - i / steps                                    # 0 at the blade
        inner = 1.0 - lerp(0.24, 0.60, min(1.0, back / 1.9)) * math.sin(math.pi * min(1.0, 0.10 + 0.90 * age ** 0.8)) ** 0.85
        line.append((age, blade_at(p, inner), blade_at(p, 1.05)))
    best = {}
    for (g0, a0, b0), (g1, a1, b1) in zip(line, line[1:]):
        n = int(max(math.hypot(a1[0] - a0[0], a1[1] - a0[1]), math.hypot(b1[0] - b0[0], b1[1] - b0[1])) * 2) + 2
        for i in range(n + 1):
            t = i / n
            p, q, g = (lerp(a0[0], a1[0], t), lerp(a0[1], a1[1], t)), (lerp(b0[0], b1[0], t), lerp(b0[1], b1[1], t)), lerp(g0, g1, t)
            m = int(math.hypot(q[0] - p[0], q[1] - p[1]) * 2) + 1
            for j in range(m + 1):
                s = j / m
                if g > STREAKS[min(7, int(s * 8))] * (1 - fade * 0.6):
                    continue
                c = (int(math.floor(lerp(p[0], q[0], s))), int(math.floor(lerp(p[1], q[1], s))))
                v = (1 - g) ** 0.7 * (0.22 + 0.62 * s * s) + (0.30 * (1 - g) ** 0.5 if s > 0.82 else 0.0)
                if best.get(c, -1) < v:
                    best[c] = v
    for q, v in best.items():
        v -= fade * 0.95
        if v > 0.05:
            cv.put(q[0], q[1], LIT[3] if v > 0.80 else LIT[2] if v > 0.52 else LIT[1] if v > 0.27 else LIT[0])
    return cv


def thrust_light(p, k):
    """The thrust: thin lines of light along the blade and past its tip, a cone parting before it."""
    cv = KIT.canvas()
    r = Rig(p)
    ux, uy = r.blade_dir
    ex, ey = uy, -ux
    for off, a, b, c in ((0.0, 2, 14 if k == 1 else 9, 3), (-2.6, -26, 5, 2), (2.6, -22, 6, 2), (-5.2, -48, -12, 1), (5.2, -44, -10, 1), (-8.4, -64, -34, 0), (8.0, -60, -30, 0)):
        for s in range(int(a), int(b) + 1):
            bend = 0.012 * (b - s) ** 1.45 * (1 if off > 0 else -1 if off < 0 else 0) * 0.25
            x, y = r.tip[0] + ux * s + ex * (off + bend), r.tip[1] + uy * s + ey * (off + bend)
            cv.put(math.floor(x), math.floor(y), LIT[c if s > lerp(a, b, 0.35) else max(0, c - 1)])
    return cv


# ---- the wings ---------------------------------------------------------------------------------------------------------------------------------------------

TILTS = (0.0, 14.0, 28.0, 44.0)                                 # his back's leans the wings are drawn for
BEATS = (40.0, 14.0, -18.0, 10.0)                               # the near hind wing's angle over level, a beat of four frames
BACK = (7.0, -13.5)                                             # where they join, on his chest's frame


def wing(P, F, angle, length, wide, z, far):
    """One hind wing: long and narrow like a rhinoceros beetle's, stiff along its front edge, veined, see-through in game."""
    G = Frame(F.x, F.y, F.a - math.radians(angle))
    top = [(0, -0.8), (length * 0.3, -wide * 0.40), (length * 0.62, -wide * 0.46), (length * 0.88, -wide * 0.30), (length, 0.0)]
    low = [(length * 0.94, wide * 0.30), (length * 0.70, wide * 0.52), (length * 0.40, wide * 0.44), (length * 0.14, wide * 0.18)]
    P.add(Part("wing" + z[0], Bent(top + low, (-0.2, -0.45), 0.5), LILAC if not far else [INK, (40, 32, 62), (89, 71, 136), (150, 114, 180), (150, 114, 180), (192, 156, 215)], z[1], G, lo=3, hi=5,
               gain=1.1, dither=0.0, lines=[[(2, 0.2), (length * 0.5, wide * 0.04), (length * 0.92, 0.6)], [(length * 0.34, wide * 0.04), (length * 0.66, wide * 0.42)],
                                             [(length * 0.56, 0.4), (length * 0.84, wide * 0.32)], [(length * 0.20, 0.4), (length * 0.42, wide * 0.36)]]),
          [([(0.5, -0.4), (length * 0.3, -wide * 0.30), (length * 0.62, -wide * 0.34), (length * 0.9, -wide * 0.18)], AETHER[3])])


def wings(tilt, beat, spread=1.0):
    """The two hind wings about their joint (the canvas' origin)."""
    cv = KIT.canvas()
    F = Frame(0, 0, math.radians(-tilt * 0.8))
    a = BEATS[beat]
    P = Plates()
    wing(P, Frame(F.x - 3.0, F.y - 1.0, F.a), a + 27, 42 * spread, 11.0, ("f", 1.0), True)
    M.model(cv, P)
    P = Plates()
    wing(P, F, a, 50 * spread, 12.5, ("n", 2.0), False)
    M.model(cv, P)
    return cv


def cases(tilt, half=False):
    """The wing cases lifted off his back: the near one swung up and out, the far one past his head; `half`: on their way there or back."""
    cv = KIT.canvas()
    F = Frame(0, 0, math.radians(-tilt * 0.8))
    P = Plates()
    for name, at, a, z, dark in (("far", (-5.0, -1.0), -96.0 if half else -156.0, 0.0, True), ("near", (0.0, 0.0), -58.0 if half else -122.0, 1.0, False)):
        G = Frame(F.x + at[0], F.y + at[1], F.a + math.radians(a))
        out = [(-2.0, -2.0), (3.6, -3.4), (8.0, 1.0), (10.6, 10.0), (11.2, 21.0), (9.6, 32.0), (6.4, 41.0), (4.0, 43.0), (2.0, 34.0), (0.4, 22.0), (-1.4, 10.0)]
        P.add(Part("case" + name, Bent(out, (0.15, -0.30), 1.0), CHITIN, z, G, lo=1 if dark else 2, hi=4 if dark else 5, gain=0.95, ambient=0.05, dither=0.0,
                   lines=[[(5.6, 0.6), (8.0, 11.0), (8.4, 22.0), (6.6, 34.0)]]))
        P.add(Part("rim" + name, Tube([(-0.6, 0.6), (0.4, 11.0), (2.0, 22.0), (3.4, 33.0), (4.4, 41.0)], [1.0, 1.3, 1.5, 1.6, 1.3]), PEWTER, z + 0.1, G, lo=2 if dark else 4, hi=4 if dark else 6,
                   dither=0.0, outline="outer"))
    M.model(cv, P)
    return cv


def tilt_of(p):
    """Which of the drawn leans fits a pose's back."""
    lean = p.lean + p.bow
    return min(range(len(TILTS)), key=lambda i: abs(TILTS[i] - lean))


# ---- his end -------------------------------------------------------------------------------------------------------------------------------------------------

CRACKS = (                                                     # (which bone, the line, from which stage)
    ("chest", ((-2.0, -13.0), (0.6, -9.6), (-2.6, -6.6), (0.4, -3.0), (-1.4, 0.0)), 1),
    ("chest", ((0.6, -9.6), (4.4, -8.2), (6.2, -5.0)), 2),
    ("back", ((6.0, 4.0), (9.4, 10.0), (8.0, 16.0), (11.8, 22.0), (10.2, 29.0)), 1),
    ("back", ((9.4, 10.0), (13.0, 9.0)), 2),
    ("back", ((10.2, 29.0), (12.0, 35.0), (10.0, 41.0)), 3),
    ("head", ((8.0, -3.0), (6.4, -7.0), (9.0, -10.4), (7.0, -14.0)), 2),
    ("head", ((-3.0, -2.6), (-6.4, 0.4), (-9.4, -2.0), (-12.0, 0.2)), 3),
    ("shoulder", ((2.0, -3.0), (4.6, 0.6), (2.4, 3.0), (6.0, 7.0)), 2),
    ("shoulder", ((6.0, 7.0), (8.0, 12.0), (5.4, 15.0)), 3),
    ("waist", ((-4.0, -5.0), (-1.0, -3.0), (-3.4, 1.0)), 2),
    ("pelvis", ((6.0, 0.0), (8.4, 4.0), (6.4, 8.0)), 3),
    ("pelvis", ((-8.0, 1.0), (-9.6, 5.0), (-7.6, 8.0)), 3),
)


def cracks(cv, glow, r, stage):
    """Light breaking through him along the cracks, more of them each stage, its edges burning into the plates."""
    bones = {"chest": r.chest, "head": r.head, "waist": r.waist, "pelvis": r.pelvis, "back": Frame(*r.chest.to_world(8.0, -14.0), r.chest.a * 0.72),
             "shoulder": Frame(*r.near_shoulder, r.chest.a * 0.45)}
    for bone, line, since in CRACKS:
        if stage < since:
            continue
        F = bones[bone]
        old = stage - since
        for i, (a, b) in enumerate(zip(line, line[1:])):
            if old == 0 and i >= max(1, len(line) // 2):
                break
            for (x, y) in M.segment(F.to_world(*a), F.to_world(*b)):
                if (x, y) not in cv.px:
                    continue
                if old:
                    for q in ((x + 1, y), (x - 1, y)):
                        if q in cv.px and q not in glow.px:
                            cv.put(q[0], q[1], AETHER[2])
                c = AETHER[5] if old else AETHER[3]
                cv.put(x, y, c)
                glow.put(x, y, c)


def grain(x, y):
    """A pixel's own place in the order they go, 0 to 1: the same every frame."""
    h = (x * 374761393 + y * 668265263) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffff) / 65536.0


KNEEL = dict(hip=(7, -13), lean=24, bow=10, nod=-4, far=(-13, 0, 0), near=(24, 0, -38), knees=(1, -1), hand=(-17, -32), blade=-90, both=True, plates=-6, cloth=4, scab=-12)
TOTTER = [pose("end0", hip=(6, -25), lean=-18, bow=-12, nod=-24, far=(-10, 3, -24), near=(17, 0, 0), hand=("arm", 46, 18), blade=124, off=(23, -46), plates=26, cloth=-34, eye=2),
          pose("end1", hip=(9, -24), lean=-4, bow=0, nod=0, far=(-9, 0, 0), near=(22, 0, 0), hand=("arm", -20, 17), blade=-34, off=(22, -38), plates=-14, cloth=14, eye=1),
          pose("end2", hip=(9, -22), lean=18, bow=12, nod=12, far=(-8, 0, 0), near=(23, 0, 0), hand=("arm", -62, 18), blade=-62, off=(16, -28), plates=-10, cloth=8, eye=1, steel=0.8),
          pose("end3", hip=(5, -24), lean=10, bow=6, nod=4, far=(-12, 0, 0), near=(18, 0, 0), hand=("arm", -30, 17), blade=-8, off=(18, -34), plates=4, cloth=-4, eye=1),
          pose("end4", hip=(4, -25), lean=0, bow=2, nod=-6, far=(-13, 0, 0), near=(16, 0, 0), hand=("arm", -36, 14), blade=58, both=True, plates=0, cloth=0, eye=2),       # one last guard
          pose("end5", hip=(4, -24), lean=6, bow=6, nod=4, far=(-13, 0, 0), near=(16, 0, 0), hand=("arm", -30, 15), blade=24, both=True, plates=2, cloth=2, eye=1),        # and the arms give
          pose("end6", hip=(4, -21), lean=22, bow=12, nod=8, far=(-13, 0, 0), near=(17, 0, 0), hand=(-18, -40), blade=-88, both=True, plates=-8, cloth=8, eye=1),
          pose("end7", hip=(6, -16), lean=24, bow=10, nod=-2, far=(-13, 0, 0), near=(22, 0, -24), knees=(1, -1), hand=(-17, -34), blade=-90, both=True, plates=8, cloth=10, scab=-10, eye=1),
          pose("end8", **KNEEL), pose("end9", **dict(KNEEL, nod=8, bow=12, plates=-2)), pose("end10", **dict(KNEEL, nod=20, bow=15, plates=0, cloth=2)),
          pose("end11", **dict(KNEEL, nod=28, bow=17, plates=0, cloth=0, eye=1)), pose("end12", **dict(KNEEL, nod=30, bow=17, plates=0, cloth=0, eye=0))]
BOWED = TOTTER[-1]
STAGES = [(BOWED, 1), (BOWED, 2), (BOWED, 3)]                  # the light gets out

# the pieces he comes apart into, back to front: (name, the parts of him in it, when it goes, which way it drifts)
PIECES = (("shell", ("shell",), 0, 2.4), ("legf", ("0",), 4, -1.0), ("legn", ("1",), 3, 1.4), ("tassets", ("tasset",), 2, 0.8), ("torso", ("ring", "chest", "gorget"), 5, 0.3),
          ("rope", ("rope", "knot", "tassel"), 3, 0.2), ("armn", ("uppern", "vambracen", "elbown"), 4, 1.2), ("jaw", ("jaw",), 6, 0.4), ("head", ("face", "collar", "skull", "bighorn", "notch", "horn", "crest"), 99, 0.0),
          ("scabbard", ("scabbard",), 3, 2.0), ("armf", ("upperf", "vambracef", "elbowf"), 6, -1.0), ("sodef", ("sodef",), 5, -1.6), ("katana", ("katana",), 8, 0.0), ("fists", ("fist",), 6, -0.6),
          ("soden3", ("soden3",), 1, 1.9), ("soden2", ("soden2",), 1, 1.6), ("soden1", ("soden1",), 2, 1.3), ("soden0", ("soden0",), 3, 0.9))
BREAK = 14                                                     # frames from the first plate that lifts to the bare helmet
LIFE = 6.0                                                     # frames a piece takes to burn up


def piece_of(name):
    if name[-1:] in "01" and name[:-1] in ("thigh", "greave", "knee", "spur") or name.startswith("claw"):
        return "legf" if "0" in name else "legn"
    for piece, starts, _, _ in PIECES:
        if any(name.startswith(q) for q in starts if q not in ("0", "1")):
            return piece
    return "torso"


def pieces(p):
    """A pose taken apart: each piece whole on a canvas of its own (what others hide included), and the rig."""
    r = Rig(p)
    P = Plates()
    M.shell(P, r, p)
    M.legs(P, r, 0, True)
    M.legs(P, r, 1, False)
    M.skirt(P, r, p)
    M.body(P, r, p)
    M.rope(P, r, p)
    M.arm(P, r.near_shoulder, r.off_elbow, r.off_hand, 8.0, True)
    M.collar(P, r)
    M.head(P, r, p)
    M.arm(P, r.far_shoulder, r.elbow, r.hand, 5.5, False)
    M.sode(P, r, p, False)
    M.fist(P, r.hand, r.grip_dir, 9.5, "f")
    M.fist(P, r.off_hand, r.grip_dir, 9.4, "n")
    M.sode(P, r, p, True)
    out = {}
    for piece, _, _, _ in PIECES:
        cv = KIT.canvas()
        if piece == "katana":
            M.katana(cv, r.guard, r.blade_dir, r.steel)
        elif piece == "scabbard":
            M.scabbard(cv, r, True)
        else:
            Q = Plates()
            Q.parts = [q for q in P.parts if piece_of(q.name) == piece]
            names = {q.name for q in Q.parts}
            Q.trims, Q.dots, Q.borders = ([t for t in x if t[0] in names] for x in (P.trims, P.dots, P.borders))
            M.model(cv, Q)
        out[piece] = cv
    return out, r


def burn(x, y):
    """The order a piece's pixels burn in: in clumps, with ragged edges."""
    return 0.62 * grain((x + 400) // 3, (y + 400) // 3 + 77) + 0.38 * grain(x, y)


def parting(step):
    """Frame `step` of his coming apart: each piece in its turn lifts off whole, drifts up and burns into light from its edges; the helmet stays."""
    parts, r = pieces(BOWED)
    whole = KIT.canvas()
    top = {}
    for piece, _, _, _ in PIECES:
        whole.over(parts[piece])
        for q in parts[piece].px:
            top[q] = piece
    lit = KIT.canvas()
    cracks(whole, lit, r, 3)
    for q in lit.px:                                           # each crack on the piece it runs over
        parts[top[q]].px[q] = lit.px[q]
    out, shine = KIT.canvas(), KIT.canvas()
    for piece, _, start, side in PIECES:
        age = step - start
        for (x, y), c in parts[piece].px.items():
            hot = lit.px.get((x, y)) == c and top.get((x, y)) == piece
            if piece == "head":
                if hot and step > 9:
                    c, hot = CHITIN[4], False                  # its cracks close as the light leaves
                q = (x, y)
            elif age < 0:
                q = (x, y)
            else:
                t = max(0.0, (age - 1.0) / (LIFE - 1.0)) * 1.05
                b = burn(x, y)
                if b < t:
                    continue
                q = (x + int(round(side * age * 0.8)), y - int(round(1.2 * age + 0.55 * age * age)))
                if b < t + 0.17 and age >= 1:
                    c, hot = AETHER[5] if b < t + 0.06 else AETHER[3] if b < t + 0.11 else AETHER[2], True
            out.put(q[0], q[1], c)
            if hot:
                shine.put(q[0], q[1], c)
            else:
                shine.erase(q[0], q[1])
    return out, shine


FALL = ((0, 0, 30, 0), (0, 1, 30, 0), (0, 7, 24, 0), (0, 19, 14, 0), (0, 0, 0, 1), (0, 0, 0, 2), (0, 0, 0, 3), (0, 0, 0, 4))
REST_TILT = -14.0


def helmet(k):
    """The helmet alone: it hangs a moment where his head was, falls, strikes the ground, tips over its horn and lies still."""
    cv = KIT.canvas()
    r = Rig(BOWED)
    _, drop, _, landed = FALL[k]
    if not landed:
        turn = math.degrees(r.head.a) - (0, 0, 4, 12)[k]
        F = Frame(r.head.x, r.head.y + drop, math.radians(turn))
    else:
        turn, lift, dx = ((-20.0, 0, 0), (-2.0, 3, -1), (-18.0, 0, -1), (REST_TILT, 0, -1))[landed - 1]
        F = Frame(r.head.x + dx, 0, math.radians(turn))
    P = Plates()
    fake = type("R", (), {})()
    fake.head = F
    M.collar(P, fake)                                          # its neck guard, and the dark where his face was
    M.head(P, fake, BOWED)
    P.parts = [q for q in P.parts if q.name != "jaw"]
    if landed:                                                 # on the ground: its lowest pixel there
        test = KIT.canvas()
        M.model(test, P)
        low = max(y for _, y in test.px)
        for q in P.parts:
            q.frame = Frame(q.frame.x, q.frame.y - low - lift, q.frame.a)
        P.trims = [(n, Frame(f.x, f.y - low - lift, f.a), l, c) for n, f, l, c in P.trims]
        P.dots = [(n, Frame(f.x, f.y - low - lift, f.a), x, y, c) for n, f, x, y, c in P.dots]
    M.model(cv, P)
    return cv
