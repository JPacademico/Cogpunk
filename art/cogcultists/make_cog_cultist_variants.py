"""Source for the Cog Cultist variants (D4), 0.50.0. Run from the repo root:

    python -P art/cogcultists/make_cog_cultist_variants.py [--preview FILE]

The cultists' body is drawn by art/cogcultists/make_cog_cultist_art.py. This file imports it (its poses, render_frame
and export helpers) and never changes it, so a redraw of the body there reaches the variants by running this file again
after that one. What it adds:
  - Archer (CogCultistArcher*.png): a hide-brown recurve bow with gilt nocks and a gilt grip band, held in the near hand
    through every base frame, and its attack: Raise (the bow comes up with an arrow nocked), Draw (full draw aimed level,
    30 degrees up and 30 degrees down, the arrow's ember tip lit: the telegraph) and Release (the string snapped home,
    the draw hand flung back past the chest).
  - Assassin (CogCultistAssassin*.png): a small brass-hilted steel dagger in the near hand through every base frame, and
    its lunge: Crouch (2: it sinks and coils, the blade drawn back and lit), Lunge (2: the thrust, then the dash with the
    robe streaming back) and Recover (1).
  - The Mage has no sheet of its own: it is the plain cultist (CogCultist.png), and casts through its worship poses.
    Its Spirit Cog (SpiritCog.png: 8 frames across 90 degrees, the ritual cog's shape at 13 art px, in ember) is drawn here.
  - CultistArrow.png (the archer's arrow, pointing up), EnchantingResidue.png and EnchantedCog.png (the drop and what it
    makes with ten Rusted Cogs: the Rusted Cog's own gear, clean brass with ember runes).

Every weapon is drawn after the body's finishing pass, in its own space (colours by position along the bow, the string,
the arrow or the blade), and the gauntlet is stamped back over the grip so the hand closes on it.

Outputs:
    Content/CogCultists/NPCs/CogCultistArcher.png, _Far.png, _Near.png, _Glow.png, CogCultistArcherRigData.cs
    Content/CogCultists/NPCs/CogCultistAssassin.png, _Far.png, _Near.png, _Glow.png, CogCultistAssassinRigData.cs
    Content/CogCultists/Projectiles/SpiritCog.png, CultistArrow.png
    Content/CogCultists/Items/EnchantingResidue.png, EnchantedCog.png
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_cog_cultist_art as cc  # noqa: E402  the body (read-only): poses, render_frame, export helpers
from make_cog_cultist_art import Pose, render_frame, UPPER, FORE, SHOULDER_NEAR, SHOULDER_FAR  # noqa: E402
from westbots import ST, G, H, K, D, E, ik, seg_pixels  # noqa: E402
from make_trashtr0m_art import export, to_image  # noqa: E402
from make_mecharmy_art import fit_cell, grid_layer  # noqa: E402

OUT = "Content/CogCultists/"
S0 = (138, 144, 150)                       # steam ramp's darkest: the arrow's fletching shadow and the string's far end

# ------------------------------------------------------------------------------------------------------------------
# Hands: the body's own arithmetic (bell_sleeve_arm: the gauntlet sits 1.55 px past the wrist along the forearm)
# ------------------------------------------------------------------------------------------------------------------


def _hand(shoulder, target):
    elbow, wrist = ik(shoulder, target, UPPER, FORE, -1)
    dx, dy = wrist[0] - elbow[0], wrist[1] - elbow[1]
    ln = math.hypot(dx, dy) or 1.0
    ux, uy = dx / ln, dy / ln
    return (int(round(wrist[0] + ux * 1.55)), int(round(wrist[1] + uy * 1.55))), (ux, uy)


def near_hand(p):
    return _hand((SHOULDER_NEAR[0] - p.lean, SHOULDER_NEAR[1] + p.bob), p.near_hand)


def far_hand(p):
    return _hand((SHOULDER_FAR[0] - p.lean, SHOULDER_FAR[1] + p.bob), p.far_hand)


GAUNTLET = ((0, 0, G[7]), (-1, 0, G[8]), (-1, 1, G[5]), (0, 1, ST[4]))


def stamp_gauntlet(cv, hand):
    """The near gauntlet again, over whatever the hand holds (the fingers close in front of the grip)."""
    hx, hy = hand
    for ox, oy, col in GAUNTLET:
        cv.put(hx + ox, hy + oy, col)


# ------------------------------------------------------------------------------------------------------------------
# Pixel-perfect lines
# ------------------------------------------------------------------------------------------------------------------


def polyline(points):
    """The pixels of a polyline in order, one per step, with the L corners taken out (pixel-perfect)."""
    out = []
    for a, b in zip(points, points[1:]):
        for q in seg_pixels(a, b):
            if not out or out[-1] != q:
                out.append(q)
    k = 1
    while k < len(out) - 1:
        (x0, y0), (x1, y1), (x2, y2) = out[k - 1], out[k], out[k + 1]
        if abs(x2 - x0) == 1 and abs(y2 - y0) == 1 and (x1 == x0 or y1 == y0):
            del out[k]
        else:
            k += 1
    return out


# ------------------------------------------------------------------------------------------------------------------
# The bow (Archer)
# ------------------------------------------------------------------------------------------------------------------
BOW_HALF = 7.0            # half its length: a 15 px recurve, a little over half the cultist's height
BOW_BRACE = 2.0           # how far the tips sit behind the grip, strung
BOW_BENT = 3.0            # ... at full draw
DRAW_LENGTH = 6.5         # the nock's distance behind the grip at full draw
ARROW_LENGTH = 11         # px, the shaft from the nock to the head's point


def bow_frame(a_deg):
    a = math.radians(a_deg)
    fwd = (-math.cos(a), -math.sin(a))                 # the aim: forward (left), up for a positive angle
    up = (-fwd[1], fwd[0])                             # along the bow, towards the upper nock
    return fwd, up


def draw_bow(cv, glow, grip, a_deg, drawn, arrow, ember):
    """The recurve round `grip` aimed `a_deg` from level (+ up); `drawn` (0 strung .. 1 full draw): how far the string
    is pulled back; `arrow`: an arrow on the string (its ember tip lit in the glow when `ember`). Returns the arrow's
    head point. A slack string is a shade darker, so the bow at rest reads by its wood."""
    fwd, up = bow_frame(a_deg)
    gx, gy = grip
    curve = BOW_BRACE + (BOW_BENT - BOW_BRACE) * drawn
    pts = []
    for i in range(-14, 15):
        t = i / 14.0
        back = curve * t * t - 0.9 * max(0.0, abs(t) - 0.8) / 0.2     # the recurve: the tips flick forward again
        pts.append((gx + up[0] * BOW_HALF * t - fwd[0] * back, gy + up[1] * BOW_HALF * t - fwd[1] * back))
    wood = polyline(pts)
    top, bottom = pts[-1], pts[0]
    pull = BOW_BRACE + (DRAW_LENGTH - BOW_BRACE) * drawn
    nock = (gx - fwd[0] * pull, gy - fwd[1] * pull) if drawn > 0 else None

    # String first (the wood and the hand sit over it): two legs to the nock when drawn, else tip to tip.
    string = polyline([top, nock, bottom]) if nock else polyline([top, bottom])
    for q in string:
        cv.put(q[0], q[1], ST[6] if nock else ST[4])

    # Wood: the lit upper limb a shade over the lower, gilt nocks at the tips, a gilt band at the grip. The limbs are
    # two pixels thick near the grip (the riser), a lit face towards the target (the light's side) over a shaded back,
    # and taper to one at the tips.
    n = len(wood)
    face = (int(round(fwd[0])), int(round(fwd[1])))
    for k, (x, y) in enumerate(wood):
        u = k / max(1, n - 1)                          # 0 at the lower tip, 1 at the upper
        if u < 0.07 or u > 0.93:
            col = G[5] if u < 0.5 else G[8]
        elif 0.44 <= u <= 0.56:
            col = G[7] if u >= 0.5 else G[5]
        else:
            col = H[3] if u > 0.5 else H[2]
        cv.put(x, y, col)
        if 0.2 <= u <= 0.8 and face != (0, 0):
            cv.put(x + face[0], y + face[1], G[8] if 0.44 <= u <= 0.56 else (H[5] if u > 0.5 else H[3]))

    head = None
    if arrow:
        tail = nock if nock else (gx - fwd[0] * BOW_BRACE, gy - fwd[1] * BOW_BRACE)
        tip = (tail[0] + fwd[0] * ARROW_LENGTH, tail[1] + fwd[1] * ARROW_LENGTH)
        shaft = polyline([tail, tip])
        m = len(shaft)
        side = (int(round(-fwd[1])), int(round(fwd[0])))                  # across the shaft
        for k, (x, y) in enumerate(shaft):
            if k < 2:
                col = K[3] if k == 0 else K[2]                          # the crimson fletching at the nock
                if k == 1:
                    cv.put(x + side[0], y + side[1], K[3])              # its vanes stand out either side
                    cv.put(x - side[0], y - side[1], K[1])
            elif k >= m - 2:
                col = ST[6] if k == m - 2 else G[9]                      # the head and its point
                if k == m - 2:
                    cv.put(x + side[0], y + side[1], ST[4])              # a broadhead: its barb on the lit side's far edge
            else:
                col = H[5]
            cv.put(x, y, col)
        head = shaft[-1]
        if ember:
            cv.put_glow(head[0], head[1], E[3])
            glow.put_glow(head[0], head[1], E[3])
    return head


# ------------------------------------------------------------------------------------------------------------------
# The dagger (Assassin)
# ------------------------------------------------------------------------------------------------------------------
BLADE = 4                 # px of steel past the hand: a small dagger


def draw_dagger(cv, glow, hand, along, lit):
    """A short brass-hilted steel dagger in `hand`, its blade along the forearm (`along`); `lit`: the point burns."""
    hx, hy = hand
    ux, uy = along
    base = (hx + ux * 1.0, hy + uy * 1.0)
    tip = (hx + ux * (1.0 + BLADE), hy + uy * (1.0 + BLADE))
    blade = polyline([base, tip])
    n = len(blade)
    for k, (x, y) in enumerate(blade):
        cv.put(x, y, ST[4] if k == 0 else ST[6])                   # the root in the guard's shadow, then bright steel
    # Crossguard: one gilt pixel either side of the blade's root, perpendicular to it.
    px, py = -uy, ux
    for s, col in ((1, G[7]), (-1, G[5])):
        cv.put(int(round(base[0] + px * s)), int(round(base[1] + py * s)), col)
    pommel = (int(round(hx - ux * 1.6)), int(round(hy - uy * 1.6)))
    cv.put(pommel[0], pommel[1], G[5])
    if lit:
        cv.put_glow(blade[-1][0], blade[-1][1], E[3])
        glow.put_glow(blade[-1][0], blade[-1][1], E[3])
    return blade[-1]


# ------------------------------------------------------------------------------------------------------------------
# Frames
# ------------------------------------------------------------------------------------------------------------------
AIM_DEG = 30                     # the up and down draw frames' angle from level
REST_DEG = -15                   # the bow at rest leans its upper limb forward, held loose
AIMS = (("Level", 0), ("Up", AIM_DEG), ("Down", -AIM_DEG))


def archer_rest(p):
    """Base frames: the strung bow upright in the near hand, a hand's breadth ahead of it."""
    def add(far, mid, near, glow):
        hand, _ = near_hand(p)
        draw_bow(near, glow, (hand[0] - 1, hand[1]), REST_DEG, drawn=0.0, arrow=False, ember=False)
        stamp_gauntlet(near, hand)
    return add


def archer_aim_pose(a_deg, stage):
    """The near (bow) arm reaches along the aim at shoulder height; the far (draw) hand sits at the nock."""
    fwd, _ = bow_frame(a_deg)
    lean = -1                                                   # a little back on the heels, as an archer stands
    sh = (SHOULDER_NEAR[0] - lean, SHOULDER_NEAR[1])
    reach = UPPER + FORE - (1.6 if stage == "raise" else 0.25)
    bow_hand = (sh[0] + fwd[0] * reach, sh[1] + fwd[1] * reach + (1.0 if stage == "raise" else 0.0))
    draw_back = DRAW_LENGTH if stage == "draw" else (DRAW_LENGTH + 1.5 if stage == "release" else BOW_BRACE)
    head = "raised" if a_deg > 0 else "upright"
    return Pose(bob=0, lean=lean, head_mode=head, head_dy=1 if a_deg < 0 else 0,
                near_foot=(-1.2, 0.0), far_foot=(1.4, 0.0),
                near_hand=bow_hand,
                far_hand=(bow_hand[0] - fwd[0] * (draw_back + 1.5), bow_hand[1] - fwd[1] * (draw_back + 1.5) - 0.5),
                cog_phase=0)


def archer_attack(a_deg, stage):
    p = archer_aim_pose(a_deg, stage)

    def add(far, mid, near, glow):
        hand, _ = near_hand(p)
        grip = (hand[0] - 1, hand[1])
        drawn = {"raise": 0.5, "draw": 1.0}.get(stage, 0.0)
        head = draw_bow(near, glow, grip, a_deg, drawn=drawn, arrow=stage != "release", ember=stage == "draw")
        stamp_gauntlet(near, hand)
        return head
    return p, add


def assassin_rest(p, lit=False, blade=None):
    """The dagger in the near hand along the forearm, or along `blade` (the lunge holds it level at the target)."""
    def add(far, mid, near, glow):
        hand, along = near_hand(p)
        if blade is not None:
            ln = math.hypot(blade[0], blade[1])
            along = (blade[0] / ln, blade[1] / ln)
        tip = draw_dagger(near, glow, hand, along, lit)
        stamp_gauntlet(near, hand)
        return tip
    return add


# The lunge, in the body's own pose terms: coiled low and back with the blade drawn to the hip, then thrown forward.
CROUCH_POSES = [
    Pose(bob=1, lean=0, near_foot=(-1.6, 0.0), far_foot=(1.6, 0.0),
         near_hand=(-0.6, -8.6), far_hand=(-5.2, -11.0), hem_shift=0.5, cog_phase=0),
    Pose(bob=2, lean=-1, near_foot=(-2.2, 0.0), far_foot=(2.0, 0.0),
         near_hand=(1.4, -8.0), far_hand=(-5.8, -11.6), hem_shift=1.0, cog_phase=0),
]
LUNGE_POSES = [
    Pose(bob=1, lean=2, near_foot=(-3.0, 0.0), far_foot=(2.6, 0.0),
         near_hand=(-7.2, -11.2), far_hand=(0.4, -9.6), hem_shift=1.4, stole_shift=1, cog_phase=1),
    Pose(bob=1, lean=3, near_foot=(-3.4, 0.0), far_foot=(3.0, 0.0),
         near_hand=(-7.6, -11.0), far_hand=(0.8, -9.2), hem_shift=2.0, stole_shift=1, cog_phase=1, billow=1),
]
RECOVER_POSES = [
    Pose(bob=1, lean=1, near_foot=(-1.8, 0.0), far_foot=(1.2, 0.0),
         near_hand=(-4.6, -9.8), far_hand=(-3.6, -10.0), hem_shift=0.8, cog_phase=0),
]


def archer_frames():
    frames = [(name, p, archer_rest(p)) for name, p in cc.FRAMES]
    p, add = archer_attack(0, "raise")
    frames.append(("Raise0", p, add))
    for stage in ("draw", "release"):
        for label, deg in AIMS:
            p, add = archer_attack(deg, stage)
            frames.append(("%s%s" % (stage.capitalize(), label), p, add))
    return frames


def assassin_frames():
    frames = [(name, p, assassin_rest(p)) for name, p in cc.FRAMES]
    for k, p in enumerate(CROUCH_POSES):
        frames.append(("Crouch%d" % k, p, assassin_rest(p, lit=k == 1)))
    for k, p in enumerate(LUNGE_POSES):
        frames.append(("Lunge%d" % k, p, assassin_rest(p, lit=True, blade=(-1.0, 0.18))))
    for k, p in enumerate(RECOVER_POSES):
        frames.append(("Recover%d" % k, p, assassin_rest(p)))
    return frames


def render(frames):
    """[(name, (far, mid, near, glow), point)] with the weapon added after the body's finishing pass."""
    out = []
    for name, p, add in frames:
        far, mid, near, glow = render_frame(p)
        point = add(far, mid, near, glow)
        out.append((name, (far, mid, near, glow), point))
    return out


# ------------------------------------------------------------------------------------------------------------------
# Spirit Cog (the Mage's projectile), arrow, items
# ------------------------------------------------------------------------------------------------------------------
SPIRIT_CELL = 13
SPIRIT_FRAMES = 8                 # across 90 degrees (the four spokes repeat every 90): about a pixel at the teeth a frame
SPIRIT_TURN = 90.0


def spirit_cog_frame(angle_deg):
    """The ritual cog's shape (make_cog_cultist_art.ritual_cog_frame) at 13 art px in the hostile Ember ramp (D3: enemy
    effects are ember or steam, brass is the players'): a white-hot hub, four bright spokes on a dark inner disc (the
    turn reads by them, and every frame keeps its dark windows), a ring and eight teeth in mid tones with one small
    highlight, outlined in the ramp's dark end. Lit from the top-left in screen space (the light stays put while it
    turns)."""
    c = (SPIRIT_CELL - 1) * 0.5
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    px = {}
    for y in range(SPIRIT_CELL):
        for x in range(SPIRIT_CELL):
            dx, dy = x - c, y - c
            r = math.hypot(dx, dy)
            if r > 6.2:
                continue
            lx, ly = dx * ca + dy * sa, -dx * sa + dy * ca
            theta = math.atan2(ly, lx)
            light = (-0.55 * dx - 0.65 * dy) / max(1.2, r)
            if r <= 1.3:
                col = G[9] if r <= 0.5 else E[3]                   # the hub burns white-hot
            elif r <= 2.8:
                col = E[3] if min(abs(lx), abs(ly)) <= 0.6 else E[0]   # a spoke, or the dark disc between them
            elif r <= 4.1:
                col = G[9] if light > 0.85 else (E[3] if light > 0.3 else (E[2] if light > -0.4 else E[1]))
            else:
                if math.cos(8.0 * theta) < 0.45 * (r - 4.1) / 2.1:
                    continue
                col = E[3] if light > 0.3 else (E[2] if light > -0.4 else E[1])
            px[(x, y)] = col
    outlined = dict(px)
    for (x, y) in list(px):
        for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + ox, y + oy
            if 0 <= nx < SPIRIT_CELL and 0 <= ny < SPIRIT_CELL and (nx, ny) not in px:
                outlined[(nx, ny)] = E[1] if (nx - c + ny - c) < -1.0 else E[0]
    return to_image(outlined, 0, 0, SPIRIT_CELL, SPIRIT_CELL)


def stack(frames):
    """Projectile frames stacked vertically with no padding (vanilla's projectile sheets)."""
    w, h = frames[0].size
    out = Image.new("RGBA", (w, h * len(frames)), (0, 0, 0, 0))
    for k, im in enumerate(frames):
        out.alpha_composite(im, (0, k * h))
    return out


def cultist_arrow():
    """The archer's arrow pointing up (D4 rule 8): ember-lit steel head, light shaft, crimson fletching, gilt nock."""
    rows = [
        "..o..",
        "..O..",
        ".sIs.",
        ".sIs.",
        "..5..",
        "..5..",
        "..3..",
        "..5..",
        "..5..",
        "..3..",
        "..5..",
        ".k5k.",
        "kM3Mk",
        "kMbMk",
        ".kbk.",
    ]
    cmap = {"o": E[3], "O": G[9], "s": ST[4], "I": ST[6], "5": H[5], "3": H[3], "k": K[1], "M": K[3], "b": G[5]}
    px = {}
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                px[(x, y)] = cmap[ch]
    return to_image(px, 0, 0, 5, len(rows))


def enchanting_residue():
    """A pinch of the cult's spent enchantment: a heap of gilt dust shot with ember, two motes rising off it."""
    rows = [
        "...........",
        "......o....",
        "...........",
        "...O.......",
        "...........",
        ".....YZ....",
        "....YLZb...",
        "...bZYYZb..",
        "..bYZoYYb..",
        ".bYZYYbOYb.",
        "gbYbYZYbbbg",
        "ggbbgbbgbgg",
    ]
    cmap = {"o": E[3], "O": E[2], "Y": G[7], "Z": G[8], "L": G[9], "b": G[5], "g": G[3]}
    px = {}
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                px[(x, y)] = cmap[ch]
    return to_image(px, 0, 0, 11, len(rows))


def enchanted_cog():
    """The Rusted Cog's own gear (art/scrap/make_scrap_art.make_cog: 8 teeth, a hub hole) in clean brass, an ember rune
    burning on each quarter of its rim and its hub lit."""
    size, cx, cy = 12, 5.5, 5.5
    teeth, r_body, r_tooth, r_hole = 8, 3.9, 5.7, 1.3
    solid = {}
    for y in range(size):
        for x in range(size):
            dx, dy = x - cx, y - cy
            r = math.hypot(dx, dy)
            ang = (math.atan2(dy, dx) + math.pi / teeth) % (2 * math.pi)
            in_tooth = (ang * teeth / (2 * math.pi)) % 1.0 < 0.5
            if r_hole < r <= (r_tooth if in_tooth else r_body):
                solid[(x, y)] = r
    px = {}
    for (x, y), r in solid.items():
        dx, dy = x - cx, y - cy
        facing = (-dx - dy) / (max(r, 0.01) * math.sqrt(2))
        edge = not all((x + ox, y + oy) in solid for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if edge:
            col = G[3] if facing < 0.2 else G[5]
        elif r < r_hole + 1.6:
            col = E[2] if facing > 0 else E[3]                 # the hub burns
        elif facing > 0.55:
            col = G[9]
        elif facing > 0.05:
            col = G[8]
        elif facing > -0.45:
            col = G[7]
        else:
            col = G[5]
        px[(x, y)] = col
    for (x, y) in ((5, 2), (2, 6), (6, 9), (9, 5)):            # the four runes on the rim
        if (x, y) in px:
            px[(x, y)] = E[3]
    return to_image(px, 0, 0, size, size)


# ------------------------------------------------------------------------------------------------------------------
# Export
# ------------------------------------------------------------------------------------------------------------------


def base_rig_lines():
    return [
        "\t\tpublic const int Idle = %d, IdleFrames = %d;" % (cc.INDEX["Idle0"], len(cc.IDLE_POSES)),
        "\t\tpublic const int Worship = %d, WorshipFrames = %d;" % (cc.INDEX["Worship0"], len(cc.WORSHIP_POSES)),
        "\t\tpublic const int Walk = %d, WalkFrames = %d;" % (cc.INDEX["Walk0"], cc.WALK),
        "\t\tpublic const int Air = %d, AirFrames = %d;" % (cc.INDEX["Air0"], len(cc.AIR_POSES)),
        "\t\t/// <summary>Game px traveled per walk frame (the body's stride).</summary>",
        "\t\tpublic const int WalkStep = %d;" % cc.WALK_STEP_GAME_PX,
    ]


def write_rig(path, cls, summary, cell, count, extra):
    w, h, ox, oy = cell
    lines = [
        "// <auto-generated> by art/cogcultists/make_cog_cultist_variants.py - do not edit by hand. </auto-generated>",
        "namespace Cogpunk.Content.CogCultists.NPCs",
        "{",
        "\t/// <summary>%s</summary>" % summary,
        "\tpublic static class %s" % cls,
        "\t{",
        "\t\tpublic const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Frames = %d;"
        % (w * 2, h * 2, ox * 2, oy * 2, count),
    ] + base_rig_lines() + extra + ["\t}", "}"]
    full = os.path.join(os.getcwd(), path)
    with open(full, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", path)


def export_sheets(name, rendered, cell):
    for suffix, idx in (("_Far", 0), ("", 1), ("_Near", 2)):
        export(grid_layer([fr[1][idx] for fr in rendered], cell), OUT + "NPCs/%s%s.png" % (name, suffix))
    export(grid_layer([fr[1][3] for fr in rendered], cell, glow=True), OUT + "NPCs/%s_Glow.png" % name)


def export_all():
    archer = render(archer_frames())
    assassin = render(assassin_frames())
    cell = fit_cell([fr[1][:3] for fr in archer + assassin])     # one cell for both: same anchor, same draw code
    index_a = {name: k for k, (name, _, _) in enumerate(archer)}
    index_s = {name: k for k, (name, _, _) in enumerate(assassin)}

    export_sheets("CogCultistArcher", archer, cell)
    heads = {label: archer[index_a["Draw" + label]][2] for label, _ in AIMS}
    write_rig(OUT + "NPCs/CogCultistArcherRigData.cs", "CogCultistArcherRigData",
              "The Cog Cultist Archer's sheets (game px, left-facing): the body's frames with its bow, then its attack.",
              cell, len(archer), [
                  "\t\tpublic const int Raise = %d;" % index_a["Raise0"],
                  "\t\t/// <summary>Full draw: level, %d degrees up, %d degrees down (in that order).</summary>" % (AIM_DEG, AIM_DEG),
                  "\t\tpublic const int Draw = %d, Release = %d, AimDegrees = %d;" % (index_a["DrawLevel"], index_a["ReleaseLevel"], AIM_DEG),
                  "\t\t/// <summary>The arrow's point at full draw per aim frame, game px from the origin (left-facing).</summary>",
                  "\t\tpublic const int HeadLevelX = %d, HeadLevelY = %d;" % (heads["Level"][0] * 2 + 1, heads["Level"][1] * 2 + 1),
                  "\t\tpublic const int HeadUpX = %d, HeadUpY = %d;" % (heads["Up"][0] * 2 + 1, heads["Up"][1] * 2 + 1),
                  "\t\tpublic const int HeadDownX = %d, HeadDownY = %d;" % (heads["Down"][0] * 2 + 1, heads["Down"][1] * 2 + 1),
              ])

    export_sheets("CogCultistAssassin", assassin, cell)
    write_rig(OUT + "NPCs/CogCultistAssassinRigData.cs", "CogCultistAssassinRigData",
              "The Cog Cultist Assassin's sheets (game px, left-facing): the body's frames with its dagger, then its lunge.",
              cell, len(assassin), [
                  "\t\tpublic const int Crouch = %d, CrouchFrames = %d;" % (index_s["Crouch0"], len(CROUCH_POSES)),
                  "\t\tpublic const int Lunge = %d, LungeFrames = %d;" % (index_s["Lunge0"], len(LUNGE_POSES)),
                  "\t\tpublic const int Recover = %d, RecoverFrames = %d;" % (index_s["Recover0"], len(RECOVER_POSES)),
              ])

    export(stack([spirit_cog_frame(k * SPIRIT_TURN / SPIRIT_FRAMES) for k in range(SPIRIT_FRAMES)]), OUT + "Projectiles/SpiritCog.png")
    export(cultist_arrow(), OUT + "Projectiles/CultistArrow.png")
    export(enchanting_residue(), OUT + "Items/EnchantingResidue.png")
    export(enchanted_cog(), OUT + "Items/EnchantedCog.png")


def preview(path):
    """Both variants' frames at 4x over dark and light, numbered, then the projectiles and items."""
    from PIL import ImageDraw
    rows = []
    for frames in (render(archer_frames()), render(assassin_frames())):
        cw, ch = 34, 32
        cols = 8
        n = len(frames)
        r = (n + cols - 1) // cols
        sheet = Image.new("RGBA", (cw * cols, ch * r * 2), (0, 0, 0, 0))
        for half, bg in ((0, (30, 34, 44, 255)), (1, (162, 186, 212, 255))):
            tile = Image.new("RGBA", (cw * cols, ch * r), bg)
            for k, (name, cvs, _) in enumerate(frames):
                t = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
                for cv in cvs:
                    t.alpha_composite(to_image(cv.px, -cw // 2 - 2, -ch + 4, cw, ch))
                tile.alpha_composite(t, ((k % cols) * cw, (k // cols) * ch))
            sheet.paste(tile, (0, half * ch * r))
        big = sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST)
        d = ImageDraw.Draw(big)
        for k, (name, _, _) in enumerate(frames):
            d.text(((k % cols) * cw * 4 + 3, (k // cols) * ch * 4 + 2), "%d %s" % (k, name), fill=(255, 255, 255, 255))
        rows.append(big)
    extras = [stack([spirit_cog_frame(k * SPIRIT_TURN / SPIRIT_FRAMES) for k in range(SPIRIT_FRAMES)]), cultist_arrow(),
              enchanting_residue(), enchanted_cog()]
    ex = Image.new("RGBA", (sum(im.width + 4 for im in extras), max(im.height for im in extras)), (30, 34, 44, 255))
    x = 0
    for im in extras:
        ex.alpha_composite(im, (x, 0))
        x += im.width + 4
    rows.append(ex.resize((ex.width * 6, ex.height * 6), Image.NEAREST))
    out = Image.new("RGBA", (max(im.width for im in rows), sum(im.height + 8 for im in rows)), (0, 0, 0, 255))
    y = 0
    for im in rows:
        out.alpha_composite(im, (0, y))
        y += im.height + 8
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    out.save(path)
    print("preview", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    if a.preview:
        preview(a.preview)
    else:
        export_all()
