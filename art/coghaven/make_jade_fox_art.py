"""Generator for the Jade Token, Jade Spirit Buff icon, and Jade Spirit pet (0.6.4 WoW Pandaren Spirit redesign).
Run from the repo root:

    python -P art/coghaven/make_jade_fox_art.py [--preview FILE]

Models the Jade Spirit after the Pandaren elemental spirit silhouette and proportions (pose, proportions,
and colour families inspired by the user's reference image, built from scratch in Cogpunk's sculpt.py 4x
sub-pixel bone renderer on art/palettes/cogpunk.gpl ramps):
  - Expressive three-crested spirit mask head (pointed left/right ear tufts + central brow peak), warm
    cream/ivory muzzle & lower cheeks, carved bronze-umber mask trim, teal forehead crescent cradling a
    glowing cyan-jade third-eye gem, large luminous cyan-jade almond spirit eyes, copper nose & ':3' smile.
  - Slender swirling jade-mist upper torso with carved spiral lines and a bright cyan-jade elemental waist core.
  - Two articulated floating jade-spirit arms (far & near planes) with flared forearm sleeves/paws.
  - Legless churning Pandaren cloud-vortex base of intertwined bronze-stone ribbons & glowing jade-flame coils.

24 frames in 28x29 cells (stride 30 at 1x -> 56x60 stride at 2x, OriginX = 28, FootPadding = 2), facing 3/4 right:
  - 0..3   Idle (hover breath, 4-phase vortex swirl, subtle arm float, ear-crest tilt, peaceful blink)
  - 4..9   Glide/Trot (forward lean, 6-phase churning cloud-vortex, counter-swinging spirit arms, gentle bob)
  - 10..13 Spirit Float (phasing through walls: forward dash lean, arms streaming back, comet-wave mist tail)
  - 14..15 Settle (sinking into the mist cushion, folding arms, half-lidded eyes)
  - 16..17 Sleep (nestled serenely on folded arms in a low swirling jade-cloud pillow, slow 1px breath)
  - 18..20 Wake (half-open -> joyful upward stretch with flared core -> ready hover)
  - 21..23 Jump (rising jet, mid-air apex, falling follow-through)
"""
import argparse
import math
import os
import sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
import sculpt as sc  # noqa: E402
from make_trashtr0m_art import export  # noqa: E402

OUT = "Content/Coghaven/Pets/"
CELL_W, CELL_H, FRAMES_N = 28, 29, 24

# Exact colours from art/palettes/cogpunk.gpl
OAK = [(40, 21, 14), (76, 40, 22), (110, 60, 30), (146, 86, 42), (180, 116, 60), (212, 154, 90)]
HIDE = [(47, 27, 20), (91, 54, 38), (113, 70, 47), (138, 90, 60), (165, 113, 76), (194, 142, 98), (222, 180, 132)]
IVORY = [(52, 38, 30), (104, 84, 64), (152, 132, 104), (196, 180, 150), (228, 218, 192), (250, 246, 230)]
GILT = [(43, 26, 14), (90, 58, 23), (114, 74, 27), (138, 93, 34), (162, 116, 42),
        (184, 138, 51), (205, 163, 63), (223, 185, 78), (246, 231, 161), (255, 250, 222)]
COPPER = [(42, 18, 12), (94, 40, 23), (147, 68, 31), (196, 104, 58), (233, 160, 107)]
VERDIGRIS = [(23, 52, 48), (42, 94, 82), (71, 145, 126), (140, 201, 176)]
GHOST = [(10, 34, 32), (18, 70, 58), (30, 114, 88), (58, 166, 118), (118, 220, 162), (196, 250, 214)]
TEAL_0 = (8, 100, 114)      # Fungimancer 15 #086472
TEAL_1 = (11, 135, 137)     # Fungimancer 22 #0b8789
TEAL_2 = (12, 176, 161)     # Fungimancer 28 #0cb0a1
CYAN_HI = (67, 221, 248)    # Fungimancer 42 #43ddf8
STEAM_3 = (255, 255, 255)   # Steam 3

# Dedicated material ramps (darkest index 0 = outline, all colours strictly in cogpunk.gpl)
R_MASK_GOLD = [OAK[0], OAK[1], HIDE[2], GILT[4], HIDE[5], GILT[7], GILT[8]]
R_MASK_DARK = [OAK[0], OAK[1], OAK[2], HIDE[2], HIDE[3]]
R_MASK_CREAM = [OAK[0], HIDE[2], IVORY[2], GILT[8], IVORY[4], IVORY[5]]
R_CROWN_JADE = [GHOST[0], VERDIGRIS[0], VERDIGRIS[1], VERDIGRIS[2], VERDIGRIS[3]]
R_JADE_BODY = [GHOST[0], VERDIGRIS[0], VERDIGRIS[1], TEAL_1, TEAL_2, GHOST[4], GHOST[5]]
R_VORTEX_JADE = [GHOST[0], GHOST[1], GHOST[2], GHOST[3], TEAL_2, GHOST[4], CYAN_HI, GHOST[5]]
R_VORTEX_EARTH = [OAK[0], HIDE[1], HIDE[2], HIDE[4], GILT[5], HIDE[6]]

# Rig origin in cell coordinates (center-bottom of the spirit)
OX, OY = 14.0, 27.5


class UnionShape:
    """Seamless union of multiple sculpt primitives so multi-lobed silhouettes get one clean outer outline."""

    def __init__(self, shapes):
        self.shapes = shapes

    def bbox(self):
        bbs = [s.bbox() for s in self.shapes]
        return (
            min(b[0] for b in bbs),
            min(b[1] for b in bbs),
            max(b[2] for b in bbs),
            max(b[3] for b in bbs),
        )

    def sample(self, lx, ly):
        best = None
        for s in self.shapes:
            n = s.sample(lx, ly)
            if n is not None and (best is None or n[2] > best[2]):
                best = n
        return best


def build_spirit_frame(
    head_dx=0.0,
    head_dy=0.0,
    head_tilt=0.0,
    torso_dy=0.0,
    torso_lean=0.0,
    arm_l_ang=0.22,
    arm_r_ang=-0.20,
    arm_lift=0.0,
    vortex_phase=0,
    vortex_mode="ground",   # "ground", "float", "sleep", "jump_up", "jump_down"
    eyes="open",            # "open", "half", "shut"
    ears_fold=False,
    core_flare=False,
):
    parts = []

    # -----------------------------------------------------------------------
    # 1. Churning Jade-Flame & Bronze-Stone Cloud Vortex Base (z = 1.4..2.0)
    # -----------------------------------------------------------------------
    ph_rad = vortex_phase * math.pi * 0.5
    sw_x = math.sin(ph_rad) * 1.1
    sw_y = math.cos(ph_rad) * 0.5

    if vortex_mode == "float":
        # Streaming spirit comet tail trailing left (-X) behind the dashing spirit
        w0 = math.sin(ph_rad) * 1.0
        w1 = math.sin(ph_rad - 1.4) * 1.5
        w2 = math.sin(ph_rad - 2.8) * 1.8
        tail_pts = [(0.8, -7.8 + torso_dy), (-3.2, -7.0 + w0), (-7.5, -6.4 + w1), (-11.6, -5.9 + w2)]
        parts.append(sc.Part(
            "float_tail_jade",
            sc.Tube(tail_pts, [3.3, 2.8, 2.1, 1.1]),
            R_VORTEX_JADE, z=1.5, lo=2, hi=7, dither=0.14, glow_from=4, outline=True
        ))
        ribbon_pts = [(-0.2, -7.4 + torso_dy), (-4.0, -6.2 - w0 * 0.5), (-8.2, -5.8 - w1 * 0.4)]
        parts.append(sc.Part(
            "float_tail_earth",
            sc.Tube(ribbon_pts, [1.4, 1.1, 0.7]),
            R_VORTEX_EARTH, z=1.9, lo=2, hi=4, dither=0.0, outline=False
        ))
    elif vortex_mode == "sleep":
        # Wide, low, peaceful swirling jade-cloud cushion on the ground
        cloud_sleep = UnionShape([
            sc.Ell(0.0, -2.8, 7.6, 2.9, flat=0.14),
            sc.Ell(-3.6 + sw_x * 0.6, -2.4, 3.4, 2.3, flat=0.14),
            sc.Ell(3.8 + sw_x * 0.6, -2.3, 3.4, 2.2, flat=0.14),
        ])
        parts.append(sc.Part(
            "sleep_cloud_jade",
            cloud_sleep,
            R_VORTEX_JADE, z=1.5, lo=2, hi=6, dither=0.14, glow_from=4, outline=True
        ))
        parts.append(sc.Part(
            "sleep_cloud_earth",
            sc.Tube([(-4.6, -1.8), (0.2 + sw_x * 0.6, -3.1), (4.4, -1.7)], [1.1, 1.3, 1.0]),
            R_VORTEX_EARTH, z=1.9, lo=2, hi=4, dither=0.0, outline=False
        ))
    else:
        # Standing / gliding churning Pandaren cloud-vortex: one unified outer cloud cone + interior S-ribbons
        vy_top = -6.4 + torso_dy * 0.5 + (-0.8 if vortex_mode == "jump_up" else 0.4 if vortex_mode == "jump_down" else 0.0)
        vw = 0.86 if vortex_mode == "jump_up" else (1.08 if vortex_mode == "jump_down" else 1.0)
        vortex_shape = UnionShape([
            sc.Tube([(0.0, -1.6), (0.2 * sw_x, -4.0), (0.2, vy_top)], [6.2 * vw, 4.7 * vw, 3.3 * vw]),
            sc.Ell(-3.8 * vw + sw_x * 0.5, -2.1 + sw_y * 0.3, 2.8 * vw, 2.0, flat=0.12),
            sc.Ell(3.9 * vw + sw_x * 0.5, -2.0 - sw_y * 0.3, 2.8 * vw, 2.0, flat=0.12),
        ])
        parts.append(sc.Part(
            "vortex_jade_cloud",
            vortex_shape,
            R_VORTEX_JADE, z=1.5, lo=2, hi=7, dither=0.15,
            bumps=[(-2.2 + sw_x * 0.8, -2.4, 2.2), (2.2 + sw_x * 0.8, -3.8, 2.0)],
            glow_from=4, outline=True
        ))
        # Diagonal S-curving bronze/taupe elemental stone ribbons inside the vortex (outline=False = organic swirl!)
        parts.append(sc.Part(
            "vortex_swirl_a",
            sc.Tube([
                (-4.4 * vw, -1.5),
                (-0.6 + sw_x * 0.9, -3.1 + sw_y * 0.4),
                (3.0 * vw, -4.8 + torso_dy * 0.3),
            ], [1.15, 1.35, 0.95]),
            R_VORTEX_EARTH, z=1.85, lo=2, hi=5, dither=0.0, outline=False
        ))
        parts.append(sc.Part(
            "vortex_swirl_b",
            sc.Tube([
                (-2.2 * vw, -5.2 + torso_dy * 0.4),
                (0.8 - sw_x * 0.7, -2.6 - sw_y * 0.3),
                (4.3 * vw, -1.4),
            ], [0.9, 1.15, 1.05]),
            R_VORTEX_EARTH, z=1.9, lo=1, hi=4, dither=0.0, outline=False
        ))

    # -----------------------------------------------------------------------
    # 2. Far Spirit Arm (z = 1.1, behind torso, 1 step darker per D4 Depth rule)
    # -----------------------------------------------------------------------
    torso_cx = 0.4 + torso_lean
    torso_cy = -10.2 + torso_dy
    if vortex_mode != "sleep":
        far_sh_x, far_sh_y = torso_cx + 2.7, torso_cy - 1.9 + arm_lift
        far_frame = sc.Frame(far_sh_x, far_sh_y, angle=arm_r_ang)
        parts.append(sc.Part(
            "arm_far",
            sc.Tube([(0.0, 0.0), (1.2, 2.9), (1.7, 5.4)], [1.2, 1.85, 1.4]),
            R_JADE_BODY, z=1.1, frame=far_frame, lo=1, hi=4, dither=0.0, glow_from=4, outline=True
        ))

    # -----------------------------------------------------------------------
    # 3. Swirling Jade-Mist Upper Torso + Bright Elemental Waist Core (z = 3.0)
    # -----------------------------------------------------------------------
    if vortex_mode != "sleep":
        t_frame = sc.Frame(torso_cx, torso_cy, angle=torso_lean * 0.06)
        parts.append(sc.Part(
            "torso",
            sc.Tube([(0.0, -3.0), (0.0, 0.0), (-0.1, 2.8)], [3.1, 2.8, 2.3]),
            R_JADE_BODY, z=3.0, frame=t_frame, lo=1, hi=5, dither=0.14,
            bumps=[(0.5, -0.9, 1.8), (-0.9, 1.0, 1.5)],
            lines=[[(-1.6, -1.6), (0.4, -1.0), (1.4, 0.3), (0.1, 1.5)]],
            glow_from=(4 if core_flare else 5), outline=True
        ))
        # Glowing cyan-jade spirit flame heart where torso meets the cloud vortex
        parts.append(sc.Part(
            "waist_core",
            sc.Ell(torso_cx + 0.1, torso_cy + 2.9, 2.5 if core_flare else 2.1, 1.8, flat=0.35),
            R_VORTEX_JADE, z=3.2, lo=5, hi=7, dither=0.0, glow_from=5, outline=False
        ))

    # -----------------------------------------------------------------------
    # 4. Near Spirit Arm (z = 4.0, flared Pandaren spirit sleeve & paw)
    # -----------------------------------------------------------------------
    if vortex_mode == "sleep":
        parts.append(sc.Part(
            "sleep_paws",
            sc.Tube([(-3.2, -4.8), (0.4, -4.4), (3.5, -4.7)], [1.5, 1.7, 1.5]),
            R_JADE_BODY, z=4.0, lo=2, hi=5, dither=0.0, glow_from=5, outline=True
        ))
    else:
        near_sh_x, near_sh_y = torso_cx - 2.9, torso_cy - 1.7 + arm_lift
        near_frame = sc.Frame(near_sh_x, near_sh_y, angle=arm_l_ang)
        parts.append(sc.Part(
            "arm_near",
            sc.Tube([(0.0, 0.0), (-1.2, 3.0), (-1.5, 5.6)], [1.3, 2.0, 1.5]),
            R_JADE_BODY, z=4.0, frame=near_frame, lo=1, hi=6, dither=0.12,
            lines=[[(-0.4, 1.7), (-1.3, 3.5)]],
            glow_from=5, outline=True
        ))

    # -----------------------------------------------------------------------
    # 5. Expressive Three-Crested Chibi Spirit Mask Head (z = 5.0..5.4)
    # -----------------------------------------------------------------------
    hcx = 0.6 + head_dx + torso_lean * 1.1
    hcy = (-10.0 if vortex_mode == "sleep" else -17.4) + head_dy + torso_dy * 0.85
    h_frame = sc.Frame(hcx, hcy, angle=head_tilt)

    ear_drop = 1.2 if ears_fold else 0.0
    # Unified 3-crested Pandaren lotus/cat spirit cranium — ONE Part so no dark lines split the crown!
    head_silhouette = UnionShape([
        sc.Ell(0.2, 0.6, 8.2, 4.9, flat=0.18),
        # Broad triangular pagoda/lotus central crown peak (warm bronze-gold rim)
        sc.Poly([(-5.0, -2.0), (0.3, -6.9 + ear_drop * 0.35), (5.4, -2.0)], tilt=(-0.18, -0.38)),
        # Swept pointed left & right ear tufts
        sc.Poly([(-7.8, -0.4), (-7.5, -5.5 + ear_drop), (-3.2, -3.4)], tilt=(-0.35, -0.30)),
        sc.Poly([(3.5, -3.4), (7.7, -5.4 + ear_drop), (8.0, -0.4)], tilt=(0.28, -0.30)),
        # Wide fluffy cheek ruffs
        sc.Ell(-5.8, 1.3, 2.6, 2.4, flat=0.2),
        sc.Ell(6.0, 1.3, 2.5, 2.4, flat=0.2),
    ])
    parts.append(sc.Part(
        "head_mask",
        head_silhouette,
        R_MASK_GOLD, z=5.0, frame=h_frame, lo=2, hi=6, dither=0.0, outline=True
    ))

    # Carved dark sienna/umber eye-socket mask wings completely framing both glowing eyes
    eye_wings = UnionShape([
        sc.Tube([(-6.5, -2.3), (-4.0, 0.1), (-1.4, 0.4)], [1.9, 2.6, 1.8]),
        sc.Tube([(6.6, -2.2), (4.1, 0.1), (1.8, 0.4)], [1.8, 2.5, 1.8]),
    ])
    parts.append(sc.Part(
        "eye_wings",
        eye_wings,
        R_MASK_DARK, z=5.15, frame=h_frame, lo=1, hi=3, dither=0.0, outline=False
    ))

    # Carved jade-teal central forehead ornament & nose-bridge (tucked inside golden crown peak)
    brow_spire = sc.Tube([(0.3, -4.1 + ear_drop * 0.25), (0.3, -2.2), (0.4, 0.9)], [1.7, 2.1, 1.1])
    parts.append(sc.Part(
        "brow_spire",
        brow_spire,
        R_CROWN_JADE, z=5.20, frame=h_frame, lo=2, hi=4, dither=0.0, outline=False
    ))

    # Plump warm cream-gold lower muzzle & cheeks (starts cleanly BELOW the eyes at y >= 1.4!)
    muzzle_shape = UnionShape([
        sc.Ell(0.3, 2.8, 6.2, 2.1, flat=0.45),
        sc.Ell(-3.6, 2.6, 2.7, 1.6, flat=0.45),
        sc.Ell(3.9, 2.6, 2.6, 1.6, flat=0.45),
    ])
    parts.append(sc.Part(
        "muzzle_cream",
        muzzle_shape,
        R_MASK_CREAM, z=5.25, frame=h_frame, lo=3, hi=5, dither=0.0, outline=False
    ))

    px, glow, owners = sc.render(parts, CELL_W, CELL_H, OX, OY, ss=4)

    # -----------------------------------------------------------------------
    # 6. Hand-Placed Facial Features in Head Space (cogpunk-pixel-art §2 rule)
    # -----------------------------------------------------------------------
    def put_head_px(lx, ly, col, is_glow=False):
        wx, wy = h_frame.to_world(lx, ly)
        ix, iy = int(round(wx + OX)), int(round(wy + OY))
        if 0 <= ix < CELL_W and 0 <= iy < CELL_H:
            px[(ix, iy)] = col
            if is_glow:
                glow[(ix, iy)] = col
            elif (ix, iy) in glow:
                del glow[(ix, iy)]

    # (a) Forehead jade crescent + round glowing cyan-jade third-eye gem
    for lx, ly in [(-1.6, -2.9), (-0.6, -1.9), (0.4, -1.9), (1.4, -1.9), (2.4, -2.9)]:
        put_head_px(lx, ly, OAK[1], is_glow=False)
    put_head_px(0.4, -3.9, GHOST[4], is_glow=True)
    put_head_px(-0.6, -2.9, TEAL_2, is_glow=True)
    put_head_px(0.4, -2.9, CYAN_HI, is_glow=True)
    put_head_px(1.4, -2.9, GHOST[4], is_glow=True)

    # (b) Two large luminous pupil-less cyan-jade almond spirit eyes (framed inside dark eye_wings)
    if eyes == "open":
        # Left/near almond eye (slanted 4x3 pure glowing cyan-jade gradient)
        for lx, ly, col in [
            (-5.5, -0.9, TEAL_2),  (-4.5, -0.9, GHOST[4]), (-3.5, -0.8, CYAN_HI),
            (-5.5,  0.1, GHOST[4]), (-4.5,  0.1, GHOST[5]), (-3.5,  0.1, CYAN_HI), (-2.5, 0.1, GHOST[4]),
            (-4.5,  1.1, TEAL_2),  (-3.5,  1.1, GHOST[4]), (-2.5,  1.1, TEAL_2),
        ]:
            put_head_px(lx, ly, col, is_glow=True)
        # Right/far almond eye
        for lx, ly, col in [
            (3.5, -0.8, CYAN_HI), (4.5, -0.9, GHOST[4]), (5.5, -0.9, TEAL_2),
            (2.5,  0.1, GHOST[4]), (3.5,  0.1, CYAN_HI), (4.5,  0.1, GHOST[5]), (5.5, 0.1, GHOST[4]),
            (2.5,  1.1, TEAL_2),  (3.5,  1.1, GHOST[4]), (4.5,  1.1, TEAL_2),
        ]:
            put_head_px(lx, ly, col, is_glow=True)
    elif eyes == "half":
        for lx, col in [(-4.6, TEAL_2), (-3.6, CYAN_HI), (-2.6, GHOST[4]), (2.6, GHOST[4]), (3.6, CYAN_HI), (4.6, TEAL_2)]:
            put_head_px(lx, 0.3, col, is_glow=True)
    else:  # "shut" — serene curved sleeping/blinking eye arcs
        for lx, ly in [(-4.6, 0.1), (-3.6, 1.1), (-2.6, 0.1), (2.6, 0.1), (3.6, 1.1), (4.6, 0.1)]:
            put_head_px(lx, ly, OAK[0], is_glow=False)

    # (c) Cute terracotta-copper nose + crisp 2-row upturned ':3' spirit cat smile (1.0px exact row separation!)
    put_head_px(0.0, 1.2, COPPER[3])
    put_head_px(1.0, 1.2, COPPER[2])
    for lx, ly in [(-3.0, 2.2), (-2.0, 3.2), (-1.0, 3.2), (0.4, 2.2), (1.5, 3.2), (2.5, 3.2), (3.5, 2.2)]:
        put_head_px(lx, ly, OAK[1])

    return px, glow


def build_all_24_frames():
    frames = []

    # 0..3: Idle (serene hover, 4-phase vortex swirl, subtle arm float, crest tilt, blink on 3)
    frames.append(build_spirit_frame(head_dy=0.0, torso_dy=0.0, arm_l_ang=0.20, arm_r_ang=-0.18, vortex_phase=0))
    frames.append(build_spirit_frame(head_dy=-0.8, torso_dy=-0.5, arm_l_ang=0.28, arm_r_ang=-0.26, vortex_phase=1))
    frames.append(build_spirit_frame(head_dy=0.0, head_tilt=0.04, arm_l_ang=0.22, arm_r_ang=-0.22, vortex_phase=2))
    frames.append(build_spirit_frame(head_dy=0.4, torso_dy=0.3, arm_l_ang=0.16, arm_r_ang=-0.16, vortex_phase=3, eyes="shut"))

    # 4..9: Glide / Trot (6-frame smooth forward glide on churning vortex, counter-swinging spirit arms!)
    for k in range(6):
        ang = k * (2.0 * math.pi / 6.0)
        bob = -math.sin(ang) * 0.9
        swing = math.sin(ang - 0.5) * 0.34
        frames.append(build_spirit_frame(
            head_dx=0.8,
            head_dy=bob - 0.2,
            torso_dy=bob * 0.7,
            torso_lean=0.9,
            arm_l_ang=0.26 + swing,
            arm_r_ang=-0.24 - swing,
            vortex_phase=k % 4,
            vortex_mode="ground",
        ))

    # 10..13: Spirit Float (phasing through walls: forward dash lean, arms streaming back, 4-phase comet tail)
    for k in range(4):
        bob = -0.6 if k in (1, 2) else 0.4
        frames.append(build_spirit_frame(
            head_dx=1.8,
            head_dy=1.2 + bob,
            head_tilt=0.06,
            torso_dy=1.2 + bob,
            torso_lean=1.8,
            arm_l_ang=0.68,
            arm_r_ang=0.52,
            vortex_phase=k,
            vortex_mode="float",
            ears_fold=(k in (1, 2)),
            core_flare=True,
        ))

    # 14..15: Settle (sinking smoothly into the mist cushion — no double sleep offset!)
    frames.append(build_spirit_frame(head_dy=1.8, torso_dy=1.4, arm_l_ang=0.10, arm_r_ang=-0.10, vortex_phase=0, eyes="half"))
    frames.append(build_spirit_frame(head_dy=-1.4, vortex_phase=1, vortex_mode="sleep", eyes="half", ears_fold=True))

    # 16..17: Sleep (nestled serenely on folded paws in low swirling cloud pillow, 1px slow breath)
    frames.append(build_spirit_frame(head_dy=0.0, vortex_phase=0, vortex_mode="sleep", eyes="shut", ears_fold=True))
    frames.append(build_spirit_frame(head_dy=0.9, vortex_phase=2, vortex_mode="sleep", eyes="shut", ears_fold=True))

    # 18..20: Wake (half-open -> joyful upward stretch with flared core -> ready hover)
    frames.append(build_spirit_frame(head_dy=-1.0, vortex_phase=1, vortex_mode="sleep", eyes="half"))
    frames.append(build_spirit_frame(head_dy=-1.2, torso_dy=-0.9, arm_l_ang=0.72, arm_r_ang=-0.68, arm_lift=-0.9, vortex_phase=2, core_flare=True))
    frames.append(build_spirit_frame(head_dy=-0.3, torso_dy=-0.2, arm_l_ang=0.25, arm_r_ang=-0.22, vortex_phase=3))

    # 21..23: Jump (rising jet, mid-air apex, falling follow-through)
    frames.append(build_spirit_frame(head_dy=-1.1, torso_dy=-0.8, torso_lean=0.6, arm_l_ang=0.45, arm_r_ang=0.15, vortex_phase=1, vortex_mode="jump_up", core_flare=True))
    frames.append(build_spirit_frame(head_dy=-0.3, torso_dy=-0.2, torso_lean=0.5, arm_l_ang=0.32, arm_r_ang=-0.28, vortex_phase=2))
    frames.append(build_spirit_frame(head_dy=0.6, torso_dy=0.4, torso_lean=0.4, arm_l_ang=0.62, arm_r_ang=-0.58, arm_lift=-0.8, vortex_phase=3, vortex_mode="jump_down"))

    assert len(frames) == FRAMES_N
    return frames


def make_sheet(fr_list, glow=False):
    im = Image.new("RGBA", (CELL_W, (CELL_H + 1) * FRAMES_N), (0, 0, 0, 0))
    for k, (px, gl) in enumerate(fr_list):
        src = gl if glow else px
        oy = k * (CELL_H + 1)
        for (x, y), c in src.items():
            if 0 <= x < CELL_W and 0 <= y < CELL_H:
                im.putpixel((x, oy + y), tuple(c) + (255,))
    return im


def make_buff_icon(frame0_px):
    """16x16 (1x) -> 32x32 (2x) buff icon framing the spirit's three-crested mask head & glowing eyes."""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    # Crop head region from frame 0 (x = 7..22, y = 2..17)
    for y in range(16):
        for x in range(16):
            c = frame0_px.get((7 + x, 2 + y))
            if c is not None:
                im.putpixel((x, y), tuple(c) + (255,))
    return im


def make_jade_token():
    """14x14 (1x) -> 28x28 (2x) gilded jade talisman coin embossed with the spirit's mask & third-eye gem."""
    im = Image.new("RGBA", (14, 14), (0, 0, 0, 0))
    px = im.load()
    for y in range(14):
        for x in range(14):
            d = math.hypot(x - 6.5, y - 6.5)
            if d > 6.25:
                continue
            s = x + y
            if d > 5.25:
                col = GILT[0] if s >= 14 else (GILT[1] if s >= 10 else GILT[2])
            elif d > 4.25:
                col = GILT[9] if s < 7 else (GILT[8] if s < 10 else (GILT[6] if s < 14 else (GILT[4] if s < 17 else GILT[3])))
            else:
                col = VERDIGRIS[3] if s < 9 else (VERDIGRIS[2] if s < 12 else (VERDIGRIS[1] if s < 15 else VERDIGRIS[0]))
            px[x, y] = tuple(col) + (255,)

    # Embossed mini spirit mask + glowing cyan eyes, brow gem & smile inside coin
    for x in range(4, 10):
        for y in range(5, 10):
            s = x + y
            px[x, y] = tuple(GILT[7] if s < 12 else (GILT[5] if s < 15 else GILT[4])) + (255,)
    for x, y in [(4, 4), (6, 3), (7, 3), (9, 4)]:      # three crests
        px[x, y] = tuple(GILT[8] if x < 7 else GILT[5]) + (255,)
    px[4, 6], px[5, 6] = tuple(GHOST[4]) + (255,), tuple(CYAN_HI) + (255,)
    px[8, 6], px[9, 6] = tuple(CYAN_HI) + (255,), tuple(TEAL_2) + (255,)
    px[6, 4], px[7, 4] = tuple(GHOST[5]) + (255,), tuple(TEAL_1) + (255,)   # brow gem
    px[6, 7], px[7, 7] = tuple(COPPER[3]) + (255,), tuple(COPPER[2]) + (255,)
    for x in (5, 8):
        px[x, 8] = tuple(IVORY[4]) + (255,)
    return im


def make_preview(fr_list, path, sc_f=6, cols=6):
    rows = (FRAMES_N + cols - 1) // cols
    out = Image.new("RGBA", (cols * (CELL_W * sc_f + 6) + 6, rows * (CELL_H * sc_f + 6) + 6), (18, 21, 32, 255))
    for k, (px, gl) in enumerate(fr_list):
        bg = (28, 36, 52, 255) if k % 2 == 0 else (112, 126, 142, 255)
        im = Image.new("RGBA", (CELL_W, CELL_H), bg)
        for (x, y), c in px.items():
            if 0 <= x < CELL_W and 0 <= y < CELL_H:
                im.putpixel((x, y), tuple(c) + (255,))
        out.alpha_composite(
            im.resize((CELL_W * sc_f, CELL_H * sc_f), Image.NEAREST),
            (6 + (k % cols) * (CELL_W * sc_f + 6), 6 + (k // cols) * (CELL_H * sc_f + 6)),
        )
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    out.save(path)
    print("preview", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--no-export", action="store_true")
    args = ap.parse_args()

    fr = build_all_24_frames()
    if not args.no_export:
        export(make_sheet(fr, glow=False), OUT + "JadeFoxPet.png")
        export(make_sheet(fr, glow=True), OUT + "JadeFoxPet_Glow.png")
        export(make_buff_icon(fr[0][0]), OUT + "JadeFoxBuff.png")
        export(make_jade_token(), OUT + "JadeToken.png")
        print(f"exported {FRAMES_N} frames ({CELL_W * 2}x{(CELL_H + 1) * 2} stride 2x, OriginX={CELL_W})")
    if args.preview:
        make_preview(fr, args.preview)


if __name__ == "__main__":
    main()
