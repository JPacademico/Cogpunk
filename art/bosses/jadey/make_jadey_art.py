"""Source for Jadey, a Molda-Jade, Coghaven's boss (D4), and her small sprites. Run from the repo root:

    python -P art/bosses/jadey/make_jadey_art.py [--preview FILE] [--frames Idle0,Whip5,...]

Redesign (2026-12-07, user-authored pixel-art base sprite & modular arms in jadey_redesign.py):
  - Exact 1:1 1x art pixels from the user's redesign (53 x 96 body, exported 2x nearest-neighbour -> 106 x 192 game px):
    panda jademancer with a high jade-beaded hair bun, golden headband with bezel-set brow jade gem, large expressive
    jade eyes with eyelashes and rosy blush, charcoal-black qipao with diagonal carmine frog buttons, gold sparkles and
    a mint-jade & gold dragon brocade panel, diagonal red/dark-jade/gold woven obi sash and lap tab, long charcoal
    sleeves with gravity-draped woven brocade cuffs, slender ivory-white panda forearms and articulated hands, lotus-
    crossed legs with white toe-bean feet, seated on a floating carmine-and-gold silk cushion with golden corner tassels.
  - Multiplane grid sheets (Jadey.png armless body, Jadey_Far.png secondary/far-side arm + independent Coin Flick
    frames, Jadey_Near.png primary/near-side arm, Jadey_Glow.png additive jade magic & float glow).
  - Full animation set with smooth in-betweens, anticipation and follow-through:
      Idle x6 (seamless breathing loop bridging user's 96-px base and 94-px squash frames + tassel sway & blink),
      Whip x10 (unclasp, hip sweep, spin rise, 2-frame overhead dart spin, full outstretched throw, cord hold, yank & fold),
      Zone x8 (unclasp, hip sweep, wide wingspan, diagonal rise, 2-frame high ritual charge, ground slam & recover),
      Channel x6 (unclasp, hip sweep, half-spread, 2-frame wide meditative drain with glowing eyes, inward absorb),
      Laser x6 (unclasp, chest rise, two-finger brow mudra focus, recoil shot flash, chest lower & fold),
      Intro x5 (closed-eye meditation, slow inhale, half-open, wide-open jade eyes, confident smirk),
      Death x8 (unified jade petrification wave climbing from cushion to bun over 5 frames, carved statue, 2 crack stages),
      Flick x6 (far-arm coin toss: lift, coin-cock, mid-whip, upward-outward snap release, relax & sweep home).
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "oldbrasstown"))
sys.path.insert(0, os.path.join(HERE, "..", "trashtr0m"))
from westbots import (RAMP, Xf, Poly, Ellipse, Union, Canvas, flat, dome, face, P, finish)  # noqa: E402
from rig import COLOR_INDEX  # noqa: E402
from make_trashtr0m_art import export, to_image  # noqa: E402
sys.path.insert(0, HERE)
import jadey_redesign  # noqa: E402

ROOT = os.getcwd()
OUT = "Content/Bosses/Jadey/"
ST, IV, GH, VD, G, K, AE = (RAMP[k] for k in ("steel", "ivory", "ghost", "verd", "gilt", "crimson", "aether"))

GROUND_CLIP = 1                                   # ry <= 0 (tassel tips at ry=-1, lowest float glow at ry=0)
HEAD_C = (0.0, -66.5)                             # between her eyes in rig space (by=29.5, ORIGIN_BODY_Y=96)
GEM = (0.0, -77.5)                                # brow gem centre in rig space (by=18.5, ORIGIN_BODY_Y=96)


class Pose:
    def __init__(self, near="dip", far="dip", head_dy=0, arm_dy=0, sway=0, eyes=1, gaze=0, mouth=0, gem=0,
                 rope_hint=False, jade=0.0, cracks=0, hand_glow=0, far_glow=0):
        self.near_pose = near
        self.far_pose = far
        self.head_dy = head_dy                    # 0..2: whole-pixel head breath offset onto collar
        self.arm_dy = arm_dy                      # -1..1: whole-pixel shoulder shrug / slam offset
        self.sway = sway                          # -1/0/1: golden corner tassels & float light sway
        self.eyes = eyes                          # 0 shut, 1 open, 2 glowing jade, 3 half-open
        self.gaze = gaze                          # 0 centred, -1 looking toward target
        self.mouth = mouth                        # 0 calm, 1 smirk, 2 battle shout / gasp
        self.gem = gem                            # 0..2: brow gem & hair-bun jade bead flare
        self.rope_hint = rope_hint                # crimson silk cord & dart glimpse during whip windup
        self.jade = jade                          # 0..1: height of petrification wave from cushion to bun
        self.cracks = cracks                      # 0..2: glowing fractures across the jade statue
        self.hand_glow = hand_glow                # 0..2: jade casting aura over near paw
        self.far_glow = far_glow                  # 0..2: jade casting aura over far paw


def jade_over(cv, level, cracks, y_top=-96, y_bot=-1, seed=0):
    """Unified petrification wave across all planes: colours below `line` turn to carved jade by lightness."""
    if level <= 0 and cracks <= 0:
        return
    if not cv.px:
        return
    line = y_bot - (y_bot - y_top + 1) * level
    for (x, y), col in list(cv.px.items()):
        if (x, y) in cv.glow or y < line or col not in COLOR_INDEX:
            continue
        ramp, idx = COLOR_INDEX[col]
        n = len(RAMP[ramp])
        f = idx / max(1, n - 1)
        k = 0 if idx == 0 else max(1, min(5, int(round(1 + f * 4))))
        cv.put(x, y, GH[k] if (x * 5 + y * 3 + seed) % 7 else VD[max(0, min(3, k - 1))])
    if cracks:
        paths = (
            ((-3, -80), (1, -70), (-2, -59), (2, -47), (-1, -34), (2, -21)),
            ((7, -50), (10, -39), (7, -27), (12, -14)),
            ((-11, -46), (-7, -35), (-12, -23), (-8, -11)),
        )[:cracks + 1]
        for path in paths:
            for (a, b) in zip(path, path[1:]):
                steps = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
                for s in range(steps + 1):
                    x = int(round(a[0] + (b[0] - a[0]) * s / max(1, steps)))
                    y = int(round(a[1] + (b[1] - a[1]) * s / max(1, steps)))
                    if (x, y) in cv.px and (x, y) not in cv.glow:
                        cv.put(x, y, GH[0])
                        if (x + 1, y) in cv.px and (x + 1, y) not in cv.glow:
                            cv.put(x + 1, y, GH[4])


def frame(p, flick=None):
    """Returns (far, mid, near, glow, points). `flick`: render only the far arm in that flick pose."""
    far, mid, near, glow = Canvas(), Canvas(), Canvas(), Canvas()
    near_paw, far_paw = jadey_redesign.draw(far, mid, near, glow, p, flick_pose=flick)
    if flick is not None:
        return far, Canvas(), Canvas(), glow, {"far": far_paw}
    if p.jade > 0 or p.cracks:
        for cv in (far, mid, near):
            jade_over(cv, p.jade, p.cracks if cv is mid else 0)
    gem_pt = (GEM[0], GEM[1] + p.head_dy)
    eyes_pt = (HEAD_C[0], HEAD_C[1] + p.head_dy)
    pts = {"near": near_paw, "far": far_paw, "gem": gem_pt, "eyes": eyes_pt}
    return far, mid, near, glow, pts


FLICK_POSES = ("lap", "flick_cock", "half_out", "diag_low", "half_out", "turn_front")

FRAMES = (
    # Idle (6 frames): seamless breath wave between user's 96-px base and 94-px squash frames
    [
        ("Idle0", Pose(head_dy=0, arm_dy=0, sway=0, eyes=1)),
        ("Idle1", Pose(head_dy=1, arm_dy=0, sway=1, eyes=1)),
        ("Idle2", Pose(head_dy=2, arm_dy=-1, sway=1, eyes=1)),
        ("Idle3", Pose(head_dy=2, arm_dy=-1, sway=0, eyes=1)),
        ("Idle4", Pose(head_dy=1, arm_dy=0, sway=-1, eyes=3)),
        ("Idle5", Pose(head_dy=0, arm_dy=0, sway=-1, eyes=1)),
    ]
    # Whip (10 frames): unclasp -> hip sweep -> spin rise -> 2-frame overhead spin -> throw (Whip5) -> hold -> yank -> fold
    + [
        ("Whip0", Pose(near="lap", head_dy=1, gaze=-1, rope_hint=True)),
        ("Whip1", Pose(near="turn_front", head_dy=0, gaze=-1, rope_hint=True)),
        ("Whip2", Pose(near="diag_high", sway=1, gaze=-1, mouth=1)),
        ("Whip3", Pose(near="high_a", sway=1, gaze=-1, mouth=1, gem=1)),
        ("Whip4", Pose(near="high_b", sway=0, gaze=-1, mouth=1, gem=1)),
        ("Whip5", Pose(near="ext", head_dy=1, sway=-1, gaze=-1, mouth=2, gem=2, hand_glow=1)),
        ("Whip6", Pose(near="ext_hold", head_dy=1, sway=-1, gaze=-1, mouth=1)),
        ("Whip7", Pose(near="half_out", head_dy=0, sway=0, gaze=-1)),
        ("Whip8", Pose(near="turn_front", head_dy=0, sway=0)),
        ("Whip9", Pose(near="lap", head_dy=0, sway=0)),
    ]
    # Zone (8 frames): unclasp -> hip sweep -> wide wingspan -> diagonal rise -> 2-frame high ritual -> ground slam -> recover
    + [
        ("Zone0", Pose(near="lap", far="lap", hand_glow=1, far_glow=1, gem=1)),
        ("Zone1", Pose(near="turn_front", far="turn_front", hand_glow=1, far_glow=1, gem=1)),
        ("Zone2", Pose(near="ext", far="ext", hand_glow=1, far_glow=1, gem=1, sway=1)),
        ("Zone3", Pose(near="diag_high", far="diag_high", hand_glow=2, far_glow=2, gem=2, sway=1, eyes=2)),
        ("Zone4", Pose(near="high_a", far="high_a", hand_glow=2, far_glow=2, gem=2, sway=1, eyes=2, mouth=1)),
        ("Zone5", Pose(near="high_b", far="high_b", hand_glow=2, far_glow=2, gem=2, sway=0, eyes=2, mouth=1)),
        ("Zone6", Pose(near="slam", far="slam", head_dy=2, arm_dy=1, hand_glow=2, far_glow=2, gem=2, sway=-1, mouth=2, eyes=2)),
        ("Zone7", Pose(near="turn_front", far="turn_front", head_dy=1, gem=1)),
    ]
    # Channel (6 frames): unclasp -> hip sweep -> half-spread -> 2-frame wide meditative drain -> inward absorb
    + [
        ("Channel0", Pose(near="lap", far="lap", eyes=3, gem=1)),
        ("Channel1", Pose(near="turn_front", far="turn_front", eyes=3, gem=1, hand_glow=1, far_glow=1)),
        ("Channel2", Pose(near="half_out", far="half_out", eyes=2, gem=2, hand_glow=1, far_glow=1, sway=1)),
        ("Channel3", Pose(near="ext", far="ext", head_dy=0, eyes=2, gem=2, hand_glow=2, far_glow=2, sway=1)),
        ("Channel4", Pose(near="ext", far="ext", head_dy=1, eyes=2, gem=2, hand_glow=2, far_glow=2, sway=0)),
        ("Channel5", Pose(near="half_out", far="half_out", head_dy=1, eyes=1, mouth=1, gem=1)),
    ]
    # Laser (6 frames): unclasp -> chest rise -> two-finger brow mudra -> shot recoil flash -> chest lower -> fold
    + [
        ("Laser0", Pose(near="lap", gem=1, gaze=-1)),
        ("Laser1", Pose(near="chest_focus", gem=1, eyes=3, gaze=-1)),
        ("Laser2", Pose(near="brow_focus", gem=2, eyes=3, hand_glow=1)),
        ("Laser3", Pose(near="brow_fire", head_dy=1, gem=2, eyes=2, mouth=1, hand_glow=2)),
        ("Laser4", Pose(near="chest_focus", gem=1, eyes=1)),
        ("Laser5", Pose(near="lap", gem=0, eyes=1)),
    ]
    # Intro (5 frames): serene closed-eye meditation -> inhale -> half-open -> wide jade eyes -> confident smirk
    + [
        ("Intro0", Pose(eyes=0, head_dy=1)),
        ("Intro1", Pose(eyes=0, head_dy=0, gem=1)),
        ("Intro2", Pose(eyes=3, head_dy=0, gem=1)),
        ("Intro3", Pose(eyes=1, head_dy=0, gem=1)),
        ("Intro4", Pose(eyes=1, mouth=1, head_dy=1, sway=1, gem=1)),
    ]
    # Death & Statue (8 frames): 5-step jade petrification wave -> carved statue (Death5) -> 2 fracture stages
    + [
        ("Death%d" % k, Pose(eyes=0 if k >= 2 else 3, mouth=2 if k < 2 else 0, head_dy=1 if k < 2 else 0,
                             jade=min(1.0, (k + 1) / 5.0), cracks=max(0, k - 5)))
        for k in range(8)
    ]
)

INDEX = {n: k for k, (n, _) in enumerate(FRAMES)}
SEQUENCES = ("Idle", "Whip", "Zone", "Channel", "Laser", "Intro", "Death")
FLICK_OK = ("Idle", "Whip", "Laser", "Intro")
COLUMNS = 8
WHIP_THROW_OFFSET = 5


# --- small sprites ------------------------------------------------------------------------------------------------------------
DART_HEADINGS = 16
DART_CELL = 13


def dart(k):
    """The rope dart's jade blade pointing along heading k (k * 22.5 degrees, 0 = right, clockwise on screen)."""
    cv = Canvas()
    a = k * 22.5
    xf = Xf.pose(a, (0.0, 0.0), (DART_CELL / 2.0, DART_CELL / 2.0))
    blade = Poly([(5.6, 0.0), (1.6, -2.0), (-1.2, -1.6), (-1.2, 1.6), (1.6, 2.0)])
    cv.part(xf, blade, "ghost", face((-0.5, -0.6, 0.6), lo=2, hi=5, ramp_len=6, snap=22.5), rust=0.0)
    cv.part(xf, Ellipse(-2.6, 0.0, 1.5, 1.4), "gilt", dome(-3.0, -0.4, 1.8, lo=3, hi=8, snap=22.5), rust=0.0)
    return cv


def cord_link():
    cv = Canvas()
    for (x, y, col) in ((0, 0, K[4]), (1, 0, K[3]), (0, 1, K[2]), (1, 1, K[1])):
        cv.put(x, y, col)
    return cv


COIN_FRAMES, COIN_CELL = 6, 9


def coin(k):
    """A jade coin with a square gilt-rimmed hole, spinning: its width narrows to an edge and back."""
    cv, glow = Canvas(), Canvas()
    widths = (4.0, 3.2, 1.8, 0.7, 1.8, 3.2)
    w = widths[k]
    c = COIN_CELL / 2.0
    for y in range(COIN_CELL):
        for x in range(COIN_CELL):
            dx, dy = (x + 0.5 - c) / max(0.35, w), (y + 0.5 - c) / 4.0
            r = math.hypot(dx, dy)
            if r > 1.0:
                continue
            edge = r > 0.78
            if w < 1.0:
                col = G[5] if y < c else G[3]
            elif edge:
                col = G[6] if (x < c and y < c) else G[3]
            elif abs(x + 0.5 - c) < 0.9 * w / 4.0 + 0.4 and abs(y + 0.5 - c) < 1.0:
                col = ST[0]
            else:
                col = GH[4] if (x + y) < COIN_CELL - 1 else GH[3]
                glow.put_glow(x, y, GH[3])
            cv.put(x, y, col)
    return cv, glow


GROUND_FRAMES = 4


def cursed_ground(k):
    """The curse on three tiles (48x6 px over their tops): jade cracks in the surface glowing, motes rising, flickering."""
    cv, glow = Canvas(), Canvas()
    for x in range(24):
        y = 2
        col = GH[3] if (x + k) % 5 else GH[4]
        cv.put_glow(x, y, col)
        glow.put_glow(x, y, col)
        if (x * 3 + k) % 7 == 0:
            cv.put_glow(x, 1, GH[2])
            glow.put_glow(x, 1, GH[2])
        if (x * 5 + k * 3) % 11 == 0:
            for dy in range(1, 3):
                cv.put_glow(x, 1 - dy, GH[4] if dy == 1 else GH[5])
                glow.put_glow(x, 1 - dy, GH[4] if dy == 1 else GH[5])
    return cv, glow


ZONE_FRAMES = 4


def zone_piece(k):
    """One tile-wide piece (8 art px) of the petrify zone's glyph line on the ground."""
    cv, glow = Canvas(), Canvas()
    glyphs = ((1, 0), (2, 1), (3, 0), (5, 1), (6, 0))
    for x in range(8):
        col = GH[3] if (x + k) % 4 else GH[4]
        cv.put_glow(x, 3, col)
        glow.put_glow(x, 3, col)
    for (x, y) in glyphs:
        col = GH[5] if (x + k) % 3 == 0 else GH[4]
        cv.put_glow(x, y + 1, col)
        glow.put_glow(x, y + 1, col)
    return cv, glow


BAT_W, BAT_H, BAT_FRAMES = 20, 14, 4


def bat(k):
    """A jade bat, one of Jadey's coin minions."""
    cv, glow = Canvas(), Canvas()
    cx, cy = BAT_W / 2.0 - 1.0, BAT_H / 2.0 + 0.5
    lift = (-4.0, -1.0, 2.6, -1.0)[k]
    for side in (-1, 1):
        tip = (cx + side * 9.0, cy + lift - (1.0 if side < 0 else 0.0))
        elbow = (cx + side * 5.0, cy + lift * 0.6 - 2.0)
        shape = Poly([(cx + side * 1.6, cy - 1.6), elbow, tip, (cx + side * 8.0, cy + lift * 0.5 + 1.6),
                      (cx + side * 6.6, cy + lift * 0.45 + 1.2), (cx + side * 5.6, cy + lift * 0.3 + 2.4),
                      (cx + side * 4.2, cy + lift * 0.2 + 1.4), (cx + side * 3.0, cy + 2.4)])
        wing = cv.part(Xf(), shape, "verd", flat(1 if side > 0 else 2, bevel=False), rust=0.0)
        for t in range(1, 4):
            q = P(Xf(), (cx + side * (1.6 + (tip[0] - cx) * side * t / 4.0 * side), cy - 1.0 + (lift - 0.6) * t / 4.0))
            if q in wing:
                cv.put(q[0], q[1], GH[3] if side < 0 else GH[2])
    body = cv.part(Xf(), Union(Ellipse(cx, cy, 3.4, 3.2), Ellipse(cx, cy + 1.6, 2.4, 2.4)), "ghost",
                   dome(cx - 1.2, cy - 1.4, 4.2, lo=1, hi=5, gain=1.4, fixed=True), rust=0.0)
    for (dx, dy) in ((-2, -3), (-1, -4), (1, -3), (2, -4)):
        cv.put(int(cx) + dx, int(cy) + dy, GH[0] if dy == -4 else GH[3])
    for dx in (-2, -1, 0, 1, 2):
        q = (int(cx) + dx, int(cy) + 1)
        if q in body:
            cv.put(q[0], q[1], G[7] if dx < 0 else G[5])
    for (dx, dy) in ((-2, -1), (0, -1)):
        cv.put_glow(int(cx) + dx, int(cy) + dy, GH[5])
        glow.put_glow(int(cx) + dx, int(cy) + dy, GH[5])
    finish(cv)
    return cv, glow


# --- outputs ------------------------------------------------------------------------------------------------------------------
def fit_cell(canvas_sets):
    """Symmetric odd-width 1x cell centred on rig x=0 so CellWidth = 2*w is even and OriginX = w = CellWidth/2
    keeps Jadey's symmetry axis locked to the exact pixel when she turns left/right."""
    xs = [x for cvs in canvas_sets for cv in cvs for (x, y) in list(cv.px) + list(cv.glow) if y < GROUND_CLIP]
    ys = [y for cvs in canvas_sets for cv in cvs for (x, y) in list(cv.px) + list(cv.glow) if y < GROUND_CLIP]
    half = max(-min(xs), max(xs))
    y0 = min(ys)
    return (2 * half + 1, GROUND_CLIP - y0, half, -y0)


def grid(canvases, cell, glow=False):
    w, h, ox, oy = cell
    rows = (len(canvases) + COLUMNS - 1) // COLUMNS
    out = Image.new("RGBA", ((w + 1) * COLUMNS, (h + 1) * rows), (0, 0, 0, 0))
    pix = out.load()
    for k, cv in enumerate(canvases):
        src = cv.glow if glow else cv.px
        bx, by = (k % COLUMNS) * (w + 1), (k // COLUMNS) * (h + 1)
        for (x, y), col in src.items():
            if y >= GROUND_CLIP:
                continue
            cx, cy = x + ox, y + oy
            if not (0 <= cx < w and 0 <= cy < h):
                raise SystemExit("pixel (%d, %d) of frame %d is outside its %dx%d cell" % (x, y, k, w, h))
            pix[bx + cx, by + cy] = col + (255,)
    return out


def vertical(canvases, size_w, size_h, glow=False, trailing=False):
    im = Image.new("RGBA", (size_w, (size_h + 1) * len(canvases) - (0 if trailing else 1)), (0, 0, 0, 0))
    for k, cv in enumerate(canvases):
        src = cv.glow if glow else cv.px
        for (x, y), col in src.items():
            if 0 <= x < size_w and 0 <= y < size_h:
                im.putpixel((x, y + k * (size_h + 1)), col + (255,))
    return im


def body_box():
    """Hitbox (1x, from origin): cushion, legs, torso and head (excluding outstretched arms and top bun)."""
    return -21, 21, -86, 0


def head_icon():
    px, w, h = jadey_redesign.head_icon_px()
    return to_image(px, 0, 0, w, h)


def gores(frames):
    """Slices the full petrified statue (Death5, compositing body + both arms) into head, body and cushion shards."""
    fr = frames[INDEX["Death5"]]
    merged = {}
    for cv in (fr[1], fr[0], fr[2]):
        merged.update(cv.px)
    parts = {
        "Jadey_GoreHead": {q: c for q, c in merged.items() if q[1] <= -52},
        "Jadey_GoreBody": {q: c for q, c in merged.items() if -52 < q[1] <= -13},
        "Jadey_GoreCushion": {q: c for q, c in merged.items() if q[1] > -13},
    }
    out = {}
    for name, px in parts.items():
        xs = [x for x, _ in px]
        ys = [y for _, y in px]
        out[name] = to_image(px, min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1)
    return out


def write_rig(path, cell, frames, flicks):
    w, h, ox, oy = cell
    left, right, top, bottom = body_box()
    seq = []
    for name in SEQUENCES:
        n = sum(1 for (fn, _) in FRAMES if fn.startswith(name) and fn[len(name):].isdigit())
        seq.append("%s = %d, %sFrames = %d" % (name, INDEX[name + "0"], name, n))

    def arr(name, vals, typ="short"):
        return "\t\tpublic static readonly %s[] %s = { %s };" % (typ, name, ", ".join(str(v) for v in vals))

    near = [fr[4]["near"] for fr in frames]
    farp = [fr[4]["far"] for fr in frames] + [f[4]["far"] for f in flicks]
    ok = [1 if any(n.startswith(s) for s in FLICK_OK) else 0 for (n, _) in FRAMES]
    # Note: OriginX = w (= 2*ox + 1 = CellWidth / 2) places the symmetry axis at the exact centre of column `ox`!
    L = [
        "// <auto-generated> by art/bosses/jadey/make_jadey_art.py - do not edit by hand. </auto-generated>",
        "namespace Cogpunk.Content.Bosses.Jadey",
        "{",
        "\t/// <summary>Jadey's grid sheets (game px, facing left): middle (armless body), far (secondary arm + coin flick)",
        "\t/// and near (primary arm), plus glow, equal cells in <see cref=\"Columns\"/> columns with 2 px right of and under",
        "\t/// each; the origin is under the middle of her cushion tassels. The far sheet holds the body frames' own",
        "\t/// secondary arms, then <see cref=\"Flick\"/> (drawn instead of a frame's secondary arm where <see cref=\"FlickOk\"/>).",
        "\t/// Body*: her hitbox from the origin. Per frame, from the origin, facing left: NearX/NearY the near paw (the",
        "\t/// rope dart's cord leaves it), FarX/FarY the far paw (coins leave it; past the body frames: the flick frames').",
        "\t/// Gem: the brow gem (her lasers leave it); Eyes: between her eyes.</summary>",
        "\tpublic static class JadeyRigData",
        "\t{",
        "\t\tpublic const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Frames = %d, Columns = %d;"
        % (w * 2, h * 2, w, oy * 2, len(FRAMES), COLUMNS),
        "\t\tpublic const int %s;" % ", ".join(seq[:4]),
        "\t\tpublic const int %s;" % ", ".join(seq[4:]),
        "\t\tpublic const int WhipThrowOffset = %d;" % WHIP_THROW_OFFSET,
        "\t\tpublic const int Flick = %d, FlickFrames = %d, FarFrames = %d;" % (len(FRAMES), len(flicks), len(FRAMES) + len(flicks)),
        "\t\tpublic const int BodyLeft = %d, BodyRight = %d, BodyTop = %d, BodyBottom = %d;" % (left * 2, right * 2, top * 2, bottom * 2),
        "\t\tpublic const int GemX = %d, GemY = %d, EyesX = %d, EyesY = %d;"
        % (round(GEM[0] * 2), round(GEM[1] * 2), round(HEAD_C[0] * 2), round(HEAD_C[1] * 2)),
        "\t\tpublic const int DartCell = %d, DartHeadings = %d, CoinCell = %d, CoinFrames = %d, GroundFrames = %d, PetrifyFrames = %d;"
        % (DART_CELL * 2, DART_HEADINGS, COIN_CELL * 2, COIN_FRAMES, GROUND_FRAMES, ZONE_FRAMES),
        "\t\tpublic const int BatWidth = %d, BatHeight = %d, BatFrames = %d;" % (BAT_W * 2, BAT_H * 2, BAT_FRAMES),
        arr("NearX", [round(q[0] * 2) for q in near]),
        arr("NearY", [round(q[1] * 2) for q in near]),
        arr("FarX", [round(q[0] * 2) for q in farp]),
        arr("FarY", [round(q[1] * 2) for q in farp]),
        arr("FlickOk", ["true" if v else "false" for v in ok], "bool"),
        "\t}",
        "}",
    ]
    with open(os.path.join(ROOT, path), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", path)


def render_all():
    frames = [frame(p) for _, p in FRAMES]
    flicks = [frame(FRAMES[0][1], flick=pose_name) for pose_name in FLICK_POSES]
    return frames, flicks


def export_all():
    frames, flicks = render_all()
    cell = fit_cell([fr[:4] for fr in frames] + [fl[:1] for fl in flicks])
    export(grid([fr[0] for fr in frames] + [fl[0] for fl in flicks], cell), OUT + "Jadey_Far.png")
    export(grid([fr[1] for fr in frames], cell), OUT + "Jadey.png")
    export(grid([fr[2] for fr in frames], cell), OUT + "Jadey_Near.png")
    export(grid([fr[3] for fr in frames], cell, glow=True), OUT + "Jadey_Glow.png")
    write_rig(OUT + "JadeyRigData.cs", cell, frames, flicks)
    export(head_icon(), OUT + "Jadey_Head_Boss.png")
    export(vertical([dart(k) for k in range(DART_HEADINGS)], DART_CELL, DART_CELL), OUT + "Projectiles/JadeyRopeDart.png")
    export(vertical([cord_link()], 2, 2), OUT + "Projectiles/JadeyRopeDart_Cord.png")
    coins = [coin(k) for k in range(COIN_FRAMES)]
    export(vertical([c[0] for c in coins], COIN_CELL, COIN_CELL), OUT + "Projectiles/JadeCoin.png")
    export(vertical([c[1] for c in coins], COIN_CELL, COIN_CELL, glow=True), OUT + "Projectiles/JadeCoin_Glow.png")
    grounds = [cursed_ground(k) for k in range(GROUND_FRAMES)]
    export(vertical([g[0] for g in grounds], 24, 4), OUT + "Projectiles/JadeCursedGround.png")
    zones = [zone_piece(k) for k in range(ZONE_FRAMES)]
    export(vertical([z[0] for z in zones], 8, 4), OUT + "Projectiles/JadePetrifyZone.png")
    export(_shared_bag("Jadey"), OUT + "Items/JadeyBag.png")
    bats = [bat(k) for k in range(BAT_FRAMES)]
    export(vertical([bb[0] for bb in bats], BAT_W, BAT_H, trailing=True), OUT + "NPCs/JadeBat.png")
    export(vertical([bb[1] for bb in bats], BAT_W, BAT_H, glow=True, trailing=True), OUT + "NPCs/JadeBat_Glow.png")
    for name, im in gores(frames).items():
        export(im, OUT + "Gores/" + name + ".png")


def preview(path, scale=3, names=None, bg=(36, 32, 44)):
    names = names or [n for n, _ in FRAMES]
    lookup = dict(FRAMES)
    cw, ch = 104, 102
    cols = min(8, len(names))
    rws = (len(names) + cols - 1) // cols
    sheet = Image.new("RGBA", (cw * cols, ch * rws), bg + (255,))
    for k, n in enumerate(names):
        far, mid, near, glow, _ = frame(lookup[n])
        t = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        # Draw order matching Jadey.Visuals.cs: body (mid) -> secondary arm (far) -> primary arm (near)
        for cvs in (mid, far, near):
            t.alpha_composite(to_image(cvs.px, -cw // 2, -ch + 4, cw, ch))
        sheet.alpha_composite(t, ((k % cols) * cw, (k // cols) * ch))
    sheet.resize((sheet.width * scale, sheet.height * scale), Image.NEAREST).save(path)
    print("preview", path)


def _shared_bag(name):
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "make_boss_bags.py")
    spec = importlib.util.spec_from_file_location("make_boss_bags", path)
    bags = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bags)
    return bags.bag(name)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--frames")
    a = ap.parse_args()
    if a.preview:
        preview(a.preview, names=a.frames.split(",") if a.frames else None)
    else:
        export_all()
