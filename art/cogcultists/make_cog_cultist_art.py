"""Source for the Hardmode Cog Cultist enemy (D4), 0.49.1.
Run from the repo root:

    python -P art/cogcultists/make_cog_cultist_art.py [--preview FILE]

Cogpunk-themed counterpart to Terraria's Moon Cultists (Lunatic Devotee & Blue Cultist Archer), drawn at 1x art px
(~20x26 art px = 40x52 game px, 20x42 hitbox) and exported at 2x nearest-neighbor across multiplane sheets:
  - Deep indigo oilcloth Moon-Cultist cowl (Denim 0..5) sweeping back to a sharp ritual peak, edged along the front
    opening with tarnished-gilt trim and a brow cog-crest.
  - Sculpted tarnished-brass clockwork cultist mask facing left inside the hood opening, with glowing ember ocular
    lenses and dark steel respirator vents.
  - Distinct 8-tooth tarnished-brass & steel ritual cogwheel mounted on the upper back behind the mantle.
  - Full-length pleated indigo ritual robes with a glowing ember-core brass cogwheel chest medallion, riveted hide waist
    cinch, crimson-and-gilt gear-embroidered front stole, gold-trimmed hem, wide gilt-cuffed bell sleeves (_Near/_Far),
    and heavy steel-toed leather boots.
  - Pre-rendered 16-frame spinning Ritual Cog sheet (CogCultist_RitualCog.png, 38x38 game px per cell across 90 degrees
    for 4-spoke + 8-tooth symmetry) drawn translucently in the air while worshipping.

Base animations (modeled on vanilla Moon Cultist base animations; no attacks yet):
  - Idle (4 frames): alert standing poise with subtle quadrature breathing & sleeve settle.
  - Worship (8 frames): rhythmic Moon-Cultist ritual bow and arm-raising chant cycle.
  - Walk (8 frames): unhurried, smooth robed stride (1-art-px per-frame boot progression, sinusoidal bell-sleeve
    counter-swing, steady gliding cowl, WalkStep = 5 game px -> ~2 strides/s).
  - Air (2 frames): rising tuck and falling billow.

Outputs:
    Content/CogCultists/NPCs/CogCultist.png, _Far.png, _Near.png, _Glow.png
    Content/CogCultists/NPCs/CogCultist_RitualCog.png
    Content/CogCultists/NPCs/CogCultistRigData.cs
    Content/CogCultists/Gores/CogCultist_GoreHead.png, _GoreArm.png, _GoreCog.png
"""
import argparse
import math
import os
import sys
from collections import Counter

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
sys.path.insert(0, os.path.join(HERE, "..", "oldbrasstown"))
sys.path.insert(0, os.path.join(HERE, "..", "mecharmy"))
from westbots import (RAMP, Xf, Ellipse, Canvas, flat, dome, finish, limb, ik,  # noqa: E402
                      ST, G, H, K, D, E)
from make_trashtr0m_art import export, to_image, vertical  # noqa: E402
from make_mecharmy_art import fit_cell, grid_layer  # noqa: E402

ROOT = os.getcwd()
OUT = "Content/CogCultists/"

# Proportions in 1x art px (1 art px = 2x2 game px; origin (0, 0) on ground under hips, 3/4 view facing left)
UPPER, FORE = 3.1, 3.0
SHOULDER_NEAR = (0.6, -13.4)
SHOULDER_FAR = (-2.2, -13.6)

# Strict palette subset (<= 27 total colours across all sheets, all from art/palettes/cogpunk.gpl)
PAL_MAP = {
    # Denim indigo cultist cloth (6 shades: D[0..5])
    "n": D[0], "d": D[1], "u": D[2], "U": D[3], "V": D[4], "W": D[5],
    # Gilt / tarnished brass trim, mask & cogs (6 shades)
    "g": G[1], "b": G[3], "B": G[5], "Y": G[7], "Z": G[8], "L": G[9],
    # Crimson ritual stole / tabard (5 shades: K[0..4])
    "k": K[0], "r": K[1], "R": K[2], "M": K[3], "P": K[4],
    # Steel / iron dark mask recess, rivets & boot caps (4 shades)
    "s": ST[1], "m": ST[2], "S": ST[4], "I": ST[6],
    # Hide belt & boots (5 shades)
    "h": H[0], "1": H[1], "2": H[2], "3": H[3], "4": H[5],
    # Ember glowing lenses & chest cog core (2 shades)
    "o": E[2], "O": E[3],
}

# Upright 3/4 left-facing Moon-Cultist cowl + brass clockwork mask (14 wide x 10 tall, x0 = -6, y0 = -24)
HEAD_UPRIGHT = [
    ".........dVWWd",  # y=-24: sharp swept-back Moon-Cultist hood peak
    ".....dVVWVUUud",  # y=-23: lit upper indigo hood ridge
    "...bYWVVUUUUdn",  # y=-22: gilt brow crest (bY) + deep indigo cowl folds
    "..bZYBVUUUUudn",  # y=-21: golden front hood trim curving over brow
    ".bYbsmBBUUUdn.",  # y=-20: overhanging gilt hood rim + shadowed brow recess
    ".gBZOsYBUUudn.",  # y=-19: brass mask nose-prow (BZ) + glowing ember lens (O) + cowl cheek
    ".gZYBmBUUUdn..",  # y=-18: sculpted tarnished-brass mask cheek & dark steel vent (m)
    "..gbBSbUUudn..",  # y=-17: brass-and-steel respirator chin piece
    "..gBZYBBUdn...",  # y=-16: ornate gilt crescent-cog collar / gorget
    "...gbbbuun....",  # y=-15: collar seating into shoulder mantle
]

# Slightly raised devotional head for the crest of the Worship chant (14 wide x 10 tall, x0 = -6, y0 = -24)
HEAD_RAISED = [
    "..........dVWd",  # y=-24: cowl tip tilted back as face gazes upward
    "....bYWVVVUUud",  # y=-23: lifted gilt brow crest catching top-left light
    "..bZYBVVUUUUdn",  # y=-22: raised golden hood opening
    ".gBZbsmBBUUUdn",  # y=-21: lifted brass mask brow & eye socket
    ".gZYOsYBUUUdn.",  # y=-20: upward-gazing glowing ember lens & lit brass prow
    ".gbBBmBUUUudn.",  # y=-19: sculpted brass mask cheek & respirator grille
    "..gbBSbUUUdn..",  # y=-18: steel-grilled chin guard
    "..gBZYBBUdn...",  # y=-17: lifted gilt gorget rim
    "...gBBBbddn...",  # y=-16: exposed brass throat-plate under raised chin
    "...duuuuun....",  # y=-15: mantle seam
]

# Bowed cultist head for deep Moon-Cultist worship prostration (14 wide x 10 tall, x0 = -7, y0 = -23)
HEAD_BOWED = [
    "........dVWWud",  # y=-23: pointed Moon-Cultist hood tail still jutting up-and-back
    "....dWVVVUUUdn",  # y=-22: arched upper cowl catching top light
    "..dVVVUUUUUudn",  # y=-21: pleated indigo hood curving forward into the bow
    ".bYWVVUUUUudn.",  # y=-20: brow crest dipped low on the left
    "bZYBVUUUUudn..",  # y=-19: golden hood rim angled downward
    "gBZbsmBUUdn...",  # y=-18: shadowed brow tucked low
    "gZYOsYBUdn....",  # y=-17: downward-gazing ember lens & brass mask prow
    ".gbBmBUdn.....",  # y=-16: tucked respirator chin
    "..gBYBdn......",  # y=-15: gilt collar edge under bowed cowl
    "...dddn.......",  # y=-14: neck shadow
]


class Pose:
    def __init__(self, bob=0, lean=0, head_mode="upright", head_dy=0,
                 near_foot=(0.8, 0.0), far_foot=(-1.6, 0.0),
                 near_hand=(-3.2, -9.0), far_hand=(-4.2, -9.4),
                 hem_shift=0.0, stole_shift=0.0, cog_phase=0, chant_glow=False, billow=0):
        self.bob = bob
        self.lean = lean
        self.head_mode = head_mode
        self.head_dy = head_dy
        self.near_foot = near_foot
        self.far_foot = far_foot
        self.near_hand = near_hand
        self.far_hand = far_hand
        self.hem_shift = hem_shift
        self.stole_shift = stole_shift
        self.cog_phase = cog_phase
        self.chant_glow = chant_glow
        self.billow = billow


def stamp(cv, rows, x0, y0, glow=None):
    placed = set()
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch != ".":
                x, y = x0 + dx, y0 + dy
                col = PAL_MAP[ch]
                if ch in ("O", "o"):
                    cv.put_glow(x, y, col)
                    if glow is not None:
                        glow.put_glow(x, y, col)
                else:
                    cv.put(x, y, col)
                placed.add((x, y))
    return placed


def draw_back_cog(cv, cx, cy, phase):
    """Crisp 8-tooth tarnished-brass & steel ritual cogwheel mounted behind the cultist's upper back."""
    cx, cy = int(round(cx)), int(round(cy))
    disc = [
        (-1, -3, G[5]), (0, -3, G[7]), (1, -3, G[5]),
        (-2, -2, G[5]), (-1, -2, G[7]), (0, -2, G[5]), (1, -2, G[5]), (2, -2, G[3]),
        (-3, -1, G[3]), (-2, -1, ST[6]), (-1, -1, ST[4]), (0, -1, ST[2]), (1, -1, G[5]), (2, -1, G[3]),
        (-3, 0, G[3]), (-2, 0, ST[4]), (-1, 0, G[7]), (0, 0, ST[4]), (1, 0, G[5]), (2, 0, G[3]),
        (-3, 1, G[1]), (-2, 1, G[3]), (-1, 1, ST[2]), (0, 1, ST[2]), (1, 1, G[3]), (2, 1, G[1]),
        (-2, 2, G[1]), (-1, 2, G[3]), (0, 2, G[3]), (1, 2, G[3]), (2, 2, G[1]),
        (-1, 3, G[1]), (0, 3, G[3]), (1, 3, G[1]),
    ]
    for dx, dy, col in disc:
        cv.put(cx + dx, cy + dy, col)

    # Chunky 2-px-wide brass gear teeth around the visible back/top/bottom rim
    if phase % 2 == 0:
        teeth = [
            (-1, -4, G[8]), (0, -4, G[7]),
            (2, -3, G[7]), (3, -2, G[5]), (2, -2, G[7]),
            (3, -1, G[5]), (3, 0, G[5]),
            (2, 2, G[3]), (3, 2, G[3]), (2, 3, G[1]),
            (-1, 4, G[3]), (0, 4, G[1]),
        ]
    else:
        teeth = [
            (0, -4, G[8]), (1, -4, G[7]),
            (2, -3, G[7]), (3, -3, G[5]), (3, -2, G[5]),
            (3, 0, G[5]), (3, 1, G[3]),
            (1, 3, G[3]), (2, 3, G[1]), (2, 2, G[3]),
        ]
    for dx, dy, col in teeth:
        cv.put(cx + dx, cy + dy, col)


def draw_boot(cv, foot_x, lift, depth):
    """Heavy steel-toed leather cultist boot peeking beneath the gold-trimmed robe hem."""
    fx = int(round(foot_x))
    fy = int(round(-lift))
    if depth > 0:
        for dx, dy, col in (
            (-2, -2, H[1]), (-1, -2, H[2]), (0, -2, H[1]), (1, -2, H[0]),
            (-3, -1, ST[2]), (-2, -1, ST[2]), (-1, -1, H[1]), (0, -1, H[1]), (1, -1, H[0]),
            (-3, 0, H[0]), (-2, 0, H[0]), (-1, 0, H[0]), (0, 0, H[0]), (1, 0, H[0]),
        ):
            cv.put(fx + dx, fy + dy, col)
        return
    for dx, dy, col in (
        (-1, -3, H[0]), (0, -3, H[3]), (1, -3, H[1]),
        (-2, -2, H[0]), (-1, -2, H[5]), (0, -2, H[3]), (1, -2, H[1]),
        (-3, -1, ST[6]), (-2, -1, ST[4]), (-1, -1, H[3]), (0, -1, H[2]), (1, -1, G[5]),
        (-3, 0, ST[1]), (-2, 0, H[1]), (-1, 0, H[1]), (0, 0, H[0]), (1, 0, H[0]),
    ):
        cv.put(fx + dx, fy + dy, col)


def draw_robe_and_torso(mid, glow, p):
    """Pleated Moon-Cultist indigo robe skirt, crimson-gilt front stole, hide belt, mantle, and cog medallion."""
    lean = p.lean
    bob = p.bob
    hem_y = -2 - p.billow
    top_y = -15 + bob
    belt_y = -8 + bob

    # 1. Full-length flared cultist robe skirt (y = belt_y + 1 .. hem_y)
    skirt_h = max(1, hem_y - belt_y)
    for y in range(belt_y + 1, hem_y + 1):
        t = (y - belt_y) / float(skirt_h)  # 0 at waist -> 1 at hem
        # Use quadratic t^2 weighting on hem_shift so upper skirt stays calm while lower hem sways smoothly
        cx = -lean * (0.95 - 0.72 * t) + p.hem_shift * (t * t)
        half_w = 3.7 + 1.5 * t + (0.6 if p.billow and y >= hem_y - 1 else 0.0)
        x_left = int(round(cx - half_w))
        x_right = int(round(cx + half_w))
        is_hem = (y == hem_y)
        is_trim_above = (y == hem_y - 1)
        for x in range(x_left, x_right + 1):
            rel = x - cx
            if x == x_left:
                col = G[3] if is_hem else D[1]
            elif x == x_right:
                col = G[1] if is_hem else D[0]
            elif is_hem:
                col = G[8] if rel < -1.0 else (G[7] if rel < 1.4 else G[5])
            elif is_trim_above:
                tooth = ((x - x_left) % 2 == 0)
                if tooth:
                    col = G[7] if rel < 0.2 else G[5]
                else:
                    col = D[4] if rel < -0.5 else D[2]
            else:
                if rel < -2.0:
                    col = D[5] if y < belt_y + 3 else D[4]
                elif rel < -0.3:
                    col = D[4] if int(round(rel * 2)) % 2 == 0 else D[3]
                elif rel < 1.5:
                    col = D[3] if (x + y) % 3 == 0 else D[2]
                else:
                    col = D[1]
            mid.put(x, y, col)

        # Front crimson-and-gilt ritual stole hanging down the front-left of the skirt
        if not is_hem:
            sx = int(round(cx - 1.8 + p.stole_shift * (t * t)))
            mid.put(sx - 1, y, G[5])
            if (y - belt_y) % 2 == 1:
                mid.put(sx, y, G[8])
                mid.put(sx + 1, y, K[3])
            else:
                mid.put(sx, y, K[4])
                mid.put(sx + 1, y, K[2])

    # 2. Riveted hide waist belt & gilt cog buckle (y = belt_y - 1 .. belt_y)
    bx_c = int(round(-lean * 0.85))
    for dy, row_shades in ((-1, (H[1], H[5], G[8], G[9], G[7], H[3], H[2], H[1], H[0])),
                           (0,  (H[0], H[3], G[5], G[7], G[3], H[2], H[1], H[1], H[0]))):
        y = belt_y + dy
        for i, col in enumerate(row_shades):
            mid.put(bx_c - 4 + i, y, col)

    # 3. Upper torso & gilt-trimmed cultist shoulder mantle (y = top_y .. belt_y - 2)
    torso_rows = max(1, (belt_y - 1) - top_y)
    for y in range(top_y, belt_y - 1):
        u = (y - top_y) / float(torso_rows)
        tx = int(round(-lean * (1.05 - 0.2 * u)))
        mantle = (y <= top_y + 3)
        x0 = tx - (5 if mantle else 4)
        x1 = tx + (4 if mantle else 3)
        for x in range(x0, x1 + 1):
            dx = x - tx
            if x == x0:
                col = G[5] if mantle else D[1]
            elif x == x1:
                col = D[0]
            elif mantle and y == top_y + 3:
                col = G[8] if dx < -1 else (G[7] if dx < 2 else G[5])
            else:
                if dx <= -3:
                    col = D[5] if y <= top_y + 1 else D[4]
                elif dx <= -1:
                    col = D[4]
                elif dx <= 1:
                    col = D[3]
                elif dx <= 2:
                    col = D[2]
                else:
                    col = D[1]
            mid.put(x, y, col)

    # 4. Glowing brass-and-ember Cogwheel Medallion on the front-left chest
    mx = int(round(-lean)) - 3
    my = top_y + 2
    for dx, dy, col in (
        (0, -1, G[8]), (-1, 0, G[8]), (1, 0, G[5]), (0, 1, G[5]), (1, -1, G[7]),
    ):
        mid.put(mx + dx, my + dy, col)
    core_col = E[3] if p.chant_glow else E[2]
    mid.put_glow(mx, my, core_col)
    glow.put_glow(mx, my, core_col)


def bell_sleeve_arm(cv, glow, shoulder, hand, depth, chant_glow=False):
    """Wide draped Moon-Cultist bell sleeve from shoulder sweeping forward-left to hand,
    with ornate gilt cuff & articulated brass clockwork hand."""
    elbow, wrist = ik(shoulder, hand, UPPER, FORE, -1)
    if depth > 0:
        limb(cv, shoulder, elbow, 1.45, "denim", depth, lo=1, hi=3)
        limb(cv, elbow, wrist, 1.65, "denim", depth, lo=1, hi=3)
        cv.part(Xf(), Ellipse(wrist[0], wrist[1] + 0.4, 1.8, 2.0), "denim", flat(2, bevel=False), rust=0.0)
    else:
        limb(cv, shoulder, elbow, 1.5, "denim", 0, lo=2, hi=5, outline=True)
        limb(cv, elbow, wrist, 1.7, "denim", 0, lo=2, hi=5, outline=True)
        cv.part(Xf(), Ellipse(wrist[0], wrist[1] + 0.5, 2.0, 2.2), "denim",
                dome(wrist[0] - 0.8, wrist[1] - 0.6, 2.8, lo=2, hi=5, fixed=True), rust=0.0)

    dx, dy = wrist[0] - elbow[0], wrist[1] - elbow[1]
    ln = math.hypot(dx, dy) or 1.0
    ux, uy = dx / ln, dy / ln
    px, py = -uy, ux

    # Ornate gilt cuff band across the flared bell sleeve mouth
    wx, wy = wrist[0] + ux * 0.45, wrist[1] + uy * 0.45
    for s in (-1.2, -0.4, 0.4, 1.2):
        qx, qy = int(round(wx + px * s)), int(round(wy + py * s + 0.2))
        if depth > 0:
            cv.put(qx, qy, G[3] if s > 0 else G[5])
        else:
            cv.put(qx, qy, G[8] if s < -0.2 else (G[7] if s < 0.6 else G[5]))

    # Articulated brass clockwork gauntlet emerging from the gold cuff
    hx, hy = int(round(wrist[0] + ux * 1.55)), int(round(wrist[1] + uy * 1.55))
    if depth > 0:
        for ox, oy, col in ((0, 0, G[5]), (-1, 0, G[5]), (0, 1, G[3])):
            cv.put(hx + ox, hy + oy, col)
    else:
        for ox, oy, col in ((0, 0, G[7]), (-1, 0, G[8]), (-1, 1, G[5]), (0, 1, ST[4])):
            cv.put(hx + ox, hy + oy, col)
        if chant_glow and glow is not None:
            cv.put_glow(hx - 1, hy - 1, E[3])
            glow.put_glow(hx - 1, hy - 1, E[3])


def render_frame(p):
    far, mid, near, glow = Canvas(), Canvas(), Canvas(), Canvas()

    # Far plane: far boot + far bell-sleeve arm
    draw_boot(far, p.far_foot[0], p.far_foot[1], depth=1)
    sh_far = (SHOULDER_FAR[0] - p.lean, SHOULDER_FAR[1] + p.bob)
    bell_sleeve_arm(far, glow, sh_far, p.far_hand, depth=1, chant_glow=False)
    finish(far)

    # Middle plane: upper-back brass ritual cogwheel, near boot, pleated robe & stole, hooded brass-masked head
    draw_back_cog(mid, 4.2 - p.lean * 0.55, -12.8 + p.bob * 0.5, p.cog_phase)
    draw_boot(mid, p.near_foot[0], p.near_foot[1], depth=0)
    draw_robe_and_torso(mid, glow, p)

    hx0 = -6 - p.lean
    hy0 = -24 + p.bob + p.head_dy
    if p.head_mode == "raised":
        stamp(mid, HEAD_RAISED, hx0, hy0, glow=glow)
    elif p.head_mode == "bowed":
        stamp(mid, HEAD_BOWED, hx0 - 1, hy0 + 1, glow=glow)
    else:
        stamp(mid, HEAD_UPRIGHT, hx0, hy0, glow=glow)
    finish(mid)

    # Near plane: near wide bell-sleeve arm & brass gauntlet; soften overly dark D[0] border where it overlaps chest
    sh_near = (SHOULDER_NEAR[0] - p.lean, SHOULDER_NEAR[1] + p.bob)
    bell_sleeve_arm(near, glow, sh_near, p.near_hand, depth=0, chant_glow=p.chant_glow)
    finish(near)
    for q, col in list(near.px.items()):
        if col == D[0] and q in mid.px:
            near.px[q] = D[1]

    # Remap any orphan intermediate shades created by selout/soften_orphans back onto our compact <=27-colour palette
    allowed = set(PAL_MAP.values())
    remap = {
        G[0]: D[0], G[2]: G[1], G[4]: G[3], G[6]: G[5],
        ST[0]: D[0], ST[3]: ST[2], ST[5]: ST[4], ST[7]: ST[6], ST[8]: ST[6],
        H[4]: H[3], H[6]: H[5],
        K[5]: K[4], E[0]: K[1], E[1]: E[2],
    }
    for cv in (far, mid, near):
        for q, col in list(cv.px.items()):
            if col not in allowed and col in remap:
                cv.px[q] = remap[col]

    return far, mid, near, glow


# --- Animation Sequences (modeled on vanilla Moon Cultist base animations) ---

# 1. Idle (4 frames, quadrature 2+2 hold -> 0.00% loop flicker; Frame 0 = Bestiary & Banner icon)
IDLE_POSES = [
    Pose(bob=0, lean=0, near_hand=(-2.8, -9.2), far_hand=(-4.2, -9.6), cog_phase=0),
    Pose(bob=0, lean=0, near_hand=(-2.8, -9.2), far_hand=(-4.2, -9.6), cog_phase=0),
    Pose(bob=1, lean=0, near_hand=(-3.0, -8.6), far_hand=(-4.4, -9.0), cog_phase=1),
    Pose(bob=1, lean=0, near_hand=(-3.0, -8.6), far_hand=(-4.4, -9.0), cog_phase=1),
]

# 2. Worship (8 frames, modeled on NPC 438 CultistDevote's rhythmic bowing & arm-raising ritual chant)
WORSHIP_POSES = [
    # 0, 1: Devotional crest — cowl tilted up, both bell sleeves raised forward in prayer clear of the mask
    Pose(bob=0, lean=0, head_mode="raised", head_dy=0,
         near_hand=(-5.4, -15.2), far_hand=(-6.8, -15.8), stole_shift=0, cog_phase=0, chant_glow=True),
    Pose(bob=0, lean=0, head_mode="raised", head_dy=0,
         near_hand=(-5.4, -15.2), far_hand=(-6.8, -15.8), stole_shift=0, cog_phase=0, chant_glow=True),
    # 2: Sweeping arms forward as the bow begins
    Pose(bob=0, lean=1, head_mode="upright", head_dy=0,
         near_hand=(-5.8, -12.8), far_hand=(-7.2, -13.4), stole_shift=-1, cog_phase=1, chant_glow=False),
    # 3: Mid ritual bow
    Pose(bob=1, lean=2, head_mode="upright", head_dy=1,
         near_hand=(-5.8, -9.8), far_hand=(-7.2, -10.4), stole_shift=-1, cog_phase=1, chant_glow=False),
    # 4, 5: Deepest Moon-Cultist prostration bow (held 2 frames)
    Pose(bob=2, lean=3, head_mode="bowed", head_dy=1,
         near_hand=(-5.4, -7.2), far_hand=(-6.8, -7.8), stole_shift=-2, cog_phase=0, chant_glow=False),
    Pose(bob=2, lean=3, head_mode="bowed", head_dy=1,
         near_hand=(-5.4, -7.2), far_hand=(-6.8, -7.8), stole_shift=-2, cog_phase=0, chant_glow=False),
    # 6: Rising from the bow, arms drawing inward
    Pose(bob=1, lean=2, head_mode="upright", head_dy=1,
         near_hand=(-4.8, -10.2), far_hand=(-6.2, -10.8), stole_shift=-1, cog_phase=1, chant_glow=False),
    # 7: Rising back toward devotional crest, hands lifting before chest
    Pose(bob=0, lean=1, head_mode="upright", head_dy=0,
         near_hand=(-5.0, -13.0), far_hand=(-6.4, -13.6), stole_shift=0, cog_phase=1, chant_glow=False),
]

# 3. Walk (8 smooth frames, unhurried Moon-Cultist glide-stride:
#    - WalkStep = 5 game px per frame -> 40 game px per full 8-frame stride (~2.0 strides/sec at 1.35 px/tick)
#    - Exact 1-art-px per-frame boot progression with zero 2-px jumps or single-frame torso bob pops
#    - Smooth sinusoidal bell-sleeve counter-swing & gentle lower-hem ripple)
WALK = 8
WALK_STEP_GAME_PX = 5

# 8-step 1-art-px boot loop: 5 grounded steps front -> back, 3 lifted return steps back -> front
BOOT_TRACK_NEAR = [
    (-2.0, 0.0),  # 0: front contact
    (-1.0, 0.0),  # 1: front plant
    ( 0.0, 0.0),  # 2: mid stance
    ( 1.0, 0.0),  # 3: back stance
    ( 2.0, 0.0),  # 4: push-off
    ( 1.0, 1.0),  # 5: rear lift
    ( 0.0, 1.0),  # 6: passing
    (-1.0, 1.0),  # 7: forward reach
]
BOOT_TRACK_FAR = [
    ( 1.0, 0.0),  # 0: push-off (half-cycle offset from near, shifted -1 px for 3/4 depth)
    ( 0.0, 1.0),  # 1: rear lift
    (-1.0, 1.0),  # 2: passing
    (-2.0, 1.0),  # 3: forward reach
    (-3.0, 0.0),  # 4: front contact
    (-2.0, 0.0),  # 5: front plant
    (-1.0, 0.0),  # 6: mid stance
    ( 0.0, 0.0),  # 7: back stance
]


def walk_pose(k):
    nf = BOOT_TRACK_NEAR[k % WALK]
    ff = BOOT_TRACK_FAR[k % WALK]
    # Smooth cosine arm counter-swing: opposite to same-side leg, cushioned at both peaks
    ang = 2.0 * math.pi * (k / float(WALK))
    swing = -math.cos(ang)            # -1 at k=0 (near foot fwd -> near arm back), +1 at k=4 (near arm fwd)
    lift_arc = 0.35 * abs(swing)      # slight pendulum rise at front/back extremes
    hem_wave = -0.85 * math.cos(ang)  # gentle lower-hem follow-through over leading foot
    return Pose(
        bob=0,
        lean=1,
        near_foot=nf,
        far_foot=ff,
        near_hand=(-3.0 - swing * 1.25, -9.2 - lift_arc),
        far_hand=(-4.4 + swing * 1.25, -9.6 - lift_arc),
        hem_shift=hem_wave,
        stole_shift=min(0.0, hem_wave * 0.8),
        cog_phase=(k // 4) % 2,       # steady 4+4 tick of the back cogwheel, zero fast chatter
    )


# 4. Air (2 frames, modeled on CultistArcherBlue's airborne frame: 0 = jump rise, 1 = robe-billowing fall)
AIR_POSES = [
    Pose(bob=0, lean=1, near_foot=(0.4, 1.0), far_foot=(-1.8, 1.4),
         near_hand=(-3.8, -11.0), far_hand=(-5.4, -11.4), hem_shift=-1, cog_phase=0, billow=0),
    Pose(bob=0, lean=0, near_foot=(0.8, 0.8), far_foot=(-1.4, 1.2),
         near_hand=(-4.2, -13.2), far_hand=(-5.8, -13.6), hem_shift=0, cog_phase=1, billow=1),
]

FRAMES = (
    [("Idle%d" % k, p) for k, p in enumerate(IDLE_POSES)]
    + [("Worship%d" % k, p) for k, p in enumerate(WORSHIP_POSES)]
    + [("Walk%d" % k, walk_pose(k)) for k in range(WALK)]
    + [("Air%d" % k, p) for k, p in enumerate(AIR_POSES)]
)
INDEX = {name: idx for idx, (name, _) in enumerate(FRAMES)}


# --- Pre-rendered Spinning Ritual Cog Sheet (for translucent floating worship visual) ---
RITUAL_COG_CELL = 19          # 19x19 art px = 38x38 game px
RITUAL_COG_FRAMES = 16        # 16 frames across 90 degrees (5.625 deg/step; 4-spoke + 8-tooth exact symmetry)


def ritual_cog_frame(angle_deg, cell=RITUAL_COG_CELL):
    """Crisp 1x pixel-art ornate 8-tooth, 4-spoke ritual cogwheel rotated by `angle_deg`, lit from top-left."""
    c = (cell - 1) * 0.5
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    px = {}
    for y in range(cell):
        for x in range(cell):
            dx = x - c
            dy = y - c
            r = math.hypot(dx, dy)
            if r > 9.1:
                continue
            # Rotate into cog-local space
            lx = dx * ca + dy * sa
            ly = -dx * sa + dy * ca
            theta = math.atan2(ly, lx)

            hit = False
            zone = "rim"
            if r <= 2.3:
                hit = True
                zone = "hub"
            elif 4.4 <= r <= 6.5:
                hit = True
                zone = "ring"
            elif 6.5 < r <= 8.9:
                # 8 chunky trapezoidal gear teeth around the outer rim
                tooth_cos = math.cos(8.0 * theta)
                t_thresh = 0.15 + 0.30 * ((r - 6.5) / 2.4)
                if tooth_cos >= t_thresh:
                    hit = True
                    zone = "tooth"
            elif 2.3 < r < 4.4:
                # 4 cardinal clockwork spokes so interior rotation is clearly readable
                if min(abs(lx), abs(ly)) <= 0.92:
                    hit = True
                    zone = "spoke"

            if not hit:
                continue

            # Ethereal golden-amber hologram shading (bright core & top-left rim, warm gilt body; <= 10 colours)
            light = (-0.55 * dx - 0.65 * dy) / max(1.5, r)
            if zone == "hub":
                if r <= 0.9:
                    col = G[9]
                elif r <= 1.7:
                    col = E[3]
                else:
                    col = G[7]
            elif zone == "spoke":
                col = G[8] if light > 0.1 else G[7]
            elif zone == "tooth":
                if light > 0.35:
                    col = G[9]
                elif light > -0.1:
                    col = G[8]
                else:
                    col = G[7]
            else:
                # Ring body with subtle inner/outer bevel
                if r >= 6.0 or r <= 4.8:
                    col = G[9] if light > 0.25 else (G[8] if light > -0.2 else G[5])
                else:
                    col = E[3] if light > 0.2 else (G[7] if light > -0.25 else G[5])
            px[(x, y)] = col

    # Soft warm brass outline (G[3], never dark/black) on outer silhouette so translucent cog glows cleanly on dark & light
    outlined = dict(px)
    for (x, y) in list(px):
        for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + ox, y + oy
            if 0 <= nx < cell and 0 <= ny < cell and (nx, ny) not in px:
                # Keep interior spoke windows crisp without clogging them; outline outer boundary & window rims softly
                nr = math.hypot(nx - c, ny - c)
                if nr > 6.4:
                    outlined[(nx, ny)] = G[5] if (nx - c + ny - c) < 0 else G[3]
    return to_image(outlined, 0, 0, cell, cell)


def crop(px):
    xs = [x for (x, _) in px]
    ys = [y for (_, y) in px]
    x0, y0 = min(xs), min(ys)
    return to_image(px, x0, y0, max(xs) - x0 + 1, max(ys) - y0 + 1)


def trim_gore_colors(px, max_cols=15):
    """Ensure each gore stays strictly <= 16 colours for check_sprite.py --max-colors 16."""
    counts = Counter(px.values())
    if len(counts) <= max_cols:
        return px
    keep = [c for c, _ in counts.most_common(max_cols)]
    out = {}
    for q, c in px.items():
        if c in keep:
            out[q] = c
        else:
            best = min(keep, key=lambda k: (c[0] - k[0]) ** 2 + (c[1] - k[1]) ** 2 + (c[2] - k[2]) ** 2)
            out[q] = best
    return out


def gores():
    _, mid0, near0, _ = render_frame(IDLE_POSES[0])
    _, _, near_w, _ = render_frame(WORSHIP_POSES[0])
    cog_cv = Canvas()
    draw_back_cog(cog_cv, 0, 0, 0)
    finish(cog_cv)
    head_px = trim_gore_colors({q: c for q, c in mid0.px.items() if q[1] <= -15 and q[0] <= 7})
    arm_px = trim_gore_colors(dict(near_w.px) if near_w.px else dict(near0.px))
    cog_px = trim_gore_colors(dict(cog_cv.px))
    return {
        "CogCultist_GoreHead": crop(head_px),
        "CogCultist_GoreArm": crop(arm_px),
        "CogCultist_GoreCog": crop(cog_px),
    }


def write_rig(path, cell):
    w, h, ox, oy = cell
    lines = [
        "// <auto-generated> by art/cogcultists/make_cog_cultist_art.py - do not edit by hand. </auto-generated>",
        "namespace Cogpunk.Content.CogCultists.NPCs",
        "{",
        "\t/// <summary>The Cog Cultist's multiplane grid sheets (game px, left-facing): far, middle, near planes and glow,",
        "\t/// equal cells with 2 px padding; origin on the ground under the hips. Base Moon-Cultist animations only.</summary>",
        "\tpublic static class CogCultistRigData",
        "\t{",
        "\t\tpublic const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Frames = %d;"
        % (w * 2, h * 2, ox * 2, oy * 2, len(FRAMES)),
        "\t\tpublic const int Idle = %d, IdleFrames = %d;" % (INDEX["Idle0"], len(IDLE_POSES)),
        "\t\tpublic const int Worship = %d, WorshipFrames = %d;" % (INDEX["Worship0"], len(WORSHIP_POSES)),
        "\t\tpublic const int Walk = %d, WalkFrames = %d;" % (INDEX["Walk0"], WALK),
        "\t\tpublic const int Air = %d, AirFrames = %d;" % (INDEX["Air0"], len(AIR_POSES)),
        "\t\t/// <summary>Game px traveled per walk animation frame (40 px per 8-frame stride).</summary>",
        "\t\tpublic const int WalkStep = %d;" % WALK_STEP_GAME_PX,
        "\t\t/// <summary>Pre-rendered 2x cells of CogCultist_RitualCog.png (vertical strip across 90 degrees, 2 px padding).</summary>",
        "\t\tpublic const int RitualCogSize = %d, RitualCogPadding = 2, RitualCogFrames = %d;" % (RITUAL_COG_CELL * 2, RITUAL_COG_FRAMES),
        "\t}",
        "}",
    ]
    full_path = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", path)


def export_all():
    os.makedirs(os.path.join(ROOT, OUT, "NPCs"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, OUT, "Gores"), exist_ok=True)
    rendered = [render_frame(p) for _, p in FRAMES]
    cell = fit_cell([fr[:3] for fr in rendered])
    for suffix, idx in (("_Far", 0), ("", 1), ("_Near", 2)):
        export(grid_layer([fr[idx] for fr in rendered], cell), OUT + "NPCs/CogCultist%s.png" % suffix)
    export(grid_layer([fr[3] for fr in rendered], cell, glow=True), OUT + "NPCs/CogCultist_Glow.png")
    cog_strip = vertical([ritual_cog_frame(k * 90.0 / RITUAL_COG_FRAMES) for k in range(RITUAL_COG_FRAMES)])
    export(cog_strip, OUT + "NPCs/CogCultist_RitualCog.png")
    write_rig(OUT + "NPCs/CogCultistRigData.cs", cell)
    for name, im in gores().items():
        export(im, OUT + "Gores/" + name + ".png")


def preview(path):
    cw, ch = 34, 32
    cols = 6
    rows = (len(FRAMES) + cols - 1) // cols
    sheet = Image.new("RGBA", (cw * cols, ch * rows * 2), (0, 0, 0, 0))
    for half, bg in ((0, (30, 34, 44, 255)), (1, (162, 186, 212, 255))):
        tile = Image.new("RGBA", (cw * cols, ch * rows), bg)
        for k, (_, p) in enumerate(FRAMES):
            far, mid, near, glow = render_frame(p)
            t = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            for cv in (far, mid, near, glow):
                t.alpha_composite(to_image(cv.px, -cw // 2 - 2, -ch + 4, cw, ch))
            tile.alpha_composite(t, ((k % cols) * cw, (k // cols) * ch))
        sheet.paste(tile, (0, half * ch * rows))
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(path)
    print("preview", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    if a.preview:
        preview(a.preview)
    else:
        export_all()
