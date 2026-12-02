"""Generate the Jade Spirit pet (`JadeFoxPet`), buff icon (`JadeFoxBuff`), and `JadeToken` at 1x -> 2x nearest-neighbor.

    python -P art/coghaven/make_jade_fox_art.py [--preview FILE] [--no-export]

0.7.1 Rework:
  - Compact 24 x 24 art-pixel cells (48 x 50 stride at 2x, maintaining the exact in-game pet size).
  - Redesigned Asian Kitsune / Bakeneko porcelain spirit cat mask (15 x 12 art px): bold pointed cat ears
    with cinnabar inner triangles, gilded jade forehead jewel, glazed ivory cheeks tapering to a clean
    feline chin, swept-up cinnabar kumadori eye-corner & whisker markings, luminous slanted cyan-jade
    spirit eyes, and a delicate upturned feline lip crease.
  - Procedural 4x-supersampled gaseous spirit body with a continuous traveling S-wave spine, phase-lagged
    spirit-sleeve tendrils, advecting vapour puffs, and detaching tail wisps across 40 smooth frames:
      0..7   Idle hover (8-frame seamless S-wave + blink on frame 7)
      8..15  Glide (8-frame diagonal streaming S-wave + trailing vapour wisps)
      16..21 Fast catch-up float (6-frame horizontal phantom ribbon wave)
      22..26 Settle (5-frame swirling condensation into the mask)
      27..30 Sleep (4-frame serene hovering mask, eyes shut, brow gem dark)
      31..35 Wake (5-frame brow-gem spark & unfurling gas vortex)
      36..39 Vertical air motion (36..37 rising jet, 38..39 descending billow)
  - 100% opaque pixels in all exported PNGs (strict `art/palettes/cogpunk.gpl` compliance; glow & halo
    handled additively in C#).
"""
import argparse
import math
from pathlib import Path
import sys
from PIL import Image

ART = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ART / "templates"))
sys.path.insert(0, str(ART / "bosses" / "trashtr0m"))
from pixkit import export, sheet  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/Coghaven/Pets/"
CELL_W, CELL_H = 26, 26

GILT = RAMP["gilt"]
IVORY = RAMP["ivory"]
OAK = RAMP["oak"]
HIDE = RAMP["hide"]
CRIMSON = RAMP["crimson"]
COPPER = RAMP["copper"]
VERDIGRIS = RAMP["verd"]
GHOST = RAMP["ghost"]

CYAN = (67, 221, 248)        # Fungimancer 42 in cogpunk.gpl
TEAL = (12, 176, 161)        # Fungimancer 28 in cogpunk.gpl
TEAL_SHADOW = (11, 135, 137) # Fungimancer 22 in cogpunk.gpl

# ---------------------------------------------------------------------------
# 1. Sleek Porcelain Asian Cat / Kitsune Mask (15 x 12 art px, slight 3/4 right)
# ---------------------------------------------------------------------------
MASK_PAL = {
    "d": OAK[0],        # deep dark-umber shadow outline
    "o": OAK[1],        # warm lit-side / jaw selective outline
    "h": HIDE[2],       # soft mouth & brow crease
    "b": GILT[4],       # shaded antique gold trim
    "g": GILT[6],       # mid gold trim
    "G": GILT[8],       # bright gold highlight
    "s": IVORY[2],      # porcelain cheek shadow
    "i": IVORY[3],      # porcelain mid-ivory
    "I": IVORY[4],      # warm glazed porcelain
    "P": IVORY[5],      # bright top-left porcelain highlight
    "r": CRIMSON[2],    # deep cinnabar ear/marking shade
    "R": CRIMSON[3],    # vivid cinnabar Asian mask paint & nose
    "c": COPPER[3],     # warm terracotta accent
    "v": VERDIGRIS[1],  # dark jade bezel
    "V": VERDIGRIS[2],  # mid jade
}

# 15 wide x 12 tall: wide cheekbones, bold pointed cat ears, clean tapered chin!
MASK_ROWS = (
    ".oo.........od.",
    "oGgo..ovo..ogbd",
    "oPRgoovVvoogRbd",
    "oIGRbgvVvgbrIbd",
    "oIPPIbGGGbiIIod",
    "oIPPPIIIIIIIisd",
    "oRIIPIIIIIIIrsd",
    "oIRPIIIIIIIirsd",
    ".oRIIIIIIIIrsd.",
    ".oIIIIhRcIIisd.",
    "..obsihoisbsd..",
    "....odddddo....",
)


def build_cat_mask(eyes="open", lit=True):
    """Returns (face_rgba, glow_rgba) at 15x12 art px (100% opaque where non-empty)."""
    w, h = 15, 12
    face = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    for y, row in enumerate(MASK_ROWS):
        for x, ch in enumerate(row):
            if ch != ".":
                face.putpixel((x, y), (*MASK_PAL[ch], 255))

    # Forehead jade spirit jewel (x=7, y=2..3)
    if lit:
        for x, y, col in ((7, 2, GHOST[5]), (7, 3, CYAN), (6, 3, TEAL)):
            face.putpixel((x, y), (*col, 255))
            glow.putpixel((x, y), (*col, 255))
    else:
        for x, y, col in ((7, 2, VERDIGRIS[2]), (7, 3, VERDIGRIS[1]), (6, 3, VERDIGRIS[0])):
            face.putpixel((x, y), (*col, 255))

    # Swept-up Asian feline eyes (left/near x=3..5, right/far x=9..11, slight 3/4 right perspective)
    if eyes == "open":
        # Crisp dark upper cat-liner lashes sweeping outward & upward
        for x, y in ((2, 5), (3, 5), (4, 5), (10, 5), (11, 5), (12, 5)):
            face.putpixel((x, y), (*CRIMSON[1], 255))
        eye_pts = (
            # Near left eye (slanted almond, 3x2 glowing cyan-jade)
            (3, 6, GHOST[4]), (4, 6, GHOST[5]), (5, 6, CYAN),
            (4, 7, TEAL),     (5, 7, GHOST[4]),
            # Far right eye (slanted almond, 3x2 glowing cyan-jade)
            (9, 6, CYAN),     (10, 6, GHOST[5]), (11, 6, GHOST[4]),
            (9, 7, GHOST[4]), (10, 7, TEAL),
        )
        for x, y, col in eye_pts:
            face.putpixel((x, y), (*col, 255))
            glow.putpixel((x, y), (*col, 255))
    elif eyes == "half":
        for x, y in ((3, 6), (4, 6), (5, 6), (9, 6), (10, 6), (11, 6)):
            face.putpixel((x, y), (*OAK[1], 255))
        for x, y, col in ((4, 7, CYAN), (5, 7, GHOST[4]), (9, 7, GHOST[4]), (10, 7, CYAN)):
            face.putpixel((x, y), (*col, 255))
            glow.putpixel((x, y), (*col, 255))
    else:  # "shut" — serene curved closed feline lashes
        for x, y in ((3, 6), (4, 7), (5, 7), (9, 7), (10, 7), (11, 6)):
            face.putpixel((x, y), (*OAK[1], 255))

    return face, glow


# ---------------------------------------------------------------------------
# 2. Procedural 4x-Supersampled Flowing Gas / Ectoplasm Spirit Body
# ---------------------------------------------------------------------------
def sample_capsule(px, py, ax, ay, bx, by, ra, rb):
    """Smooth normalized density [0..1+] inside a tapered segment from (ax, ay, ra) to (bx, by, rb)."""
    vx, vy = bx - ax, by - ay
    l2 = vx * vx + vy * vy or 1e-9
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / l2))
    cx = ax + vx * t
    cy = ay + vy * t
    r = ra + (rb - ra) * t
    if r <= 0.05:
        return 0.0
    d = math.hypot(px - cx, py - cy)
    if d >= r:
        return 0.0
    q = 1.0 - d / r
    return q * q * (3.0 - 2.0 * q)


def render_gas_body(
    anchor_x: float,
    anchor_y: float,
    phase: float,
    mode: str = "idle",   # "idle", "glide", "stream", "rise", "descend"
    scale: float = 1.0,
):
    """Renders a gaseous, billowing S-curving jade ectoplasm body at 4x sub-pixel density into (CELL_W, CELL_H).
    Returns (body_rgba, body_glow_rgba) with 100% opaque pixels from Cogpunk's jade/ghost ramps.
    """
    body = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
    glow = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
    if scale <= 0.04:
        return body, glow

    # Configure spine geometry & traveling wave parameters per motion state
    if mode == "idle":
        length = 12.4 * scale
        lean_x = -0.6 * scale
        wave_amp = 2.85 * scale
        wave_freq = 1.35
        base_r = 4.6 * scale
        sleeve_spread = 1.15 * scale
    elif mode == "glide":
        length = 12.2 * scale
        lean_x = -5.8 * scale
        wave_amp = 2.95 * scale
        wave_freq = 1.45
        base_r = 4.5 * scale
        sleeve_spread = 0.95 * scale
    elif mode == "stream":
        length = 9.4 * scale
        lean_x = -10.4 * scale
        wave_amp = 2.65 * scale
        wave_freq = 1.55
        base_r = 4.3 * scale
        sleeve_spread = 0.75 * scale
    elif mode == "rise":
        length = 13.0 * scale
        lean_x = -1.2 * scale
        wave_amp = 2.15 * scale
        wave_freq = 1.55
        base_r = 4.1 * scale
        sleeve_spread = 0.85 * scale
    else:  # "descend" — vapour billows wider & trails slightly upward around the cheeks
        length = 9.6 * scale
        lean_x = -1.0 * scale
        wave_amp = 2.45 * scale
        wave_freq = 1.30
        base_r = 5.0 * scale
        sleeve_spread = 1.35 * scale

    # Build 12-node S-curving spine + advecting vapour puff radii
    n_seg = 12
    spine = []
    for k in range(n_seg + 1):
        u = k / n_seg
        # Traveling S-wave: crests originate under the mask and roll continuously to the curling tip!
        envelope = (u ** 0.78) * (1.0 - 0.15 * u)
        sway = math.sin(2.0 * math.pi * wave_freq * u - phase) * wave_amp * envelope
        sx = anchor_x + lean_x * (u ** 1.18) + sway
        sy = anchor_y + length * u + math.cos(phase + u * 2.5) * 0.25 * scale

        # Tapered gas radius modulated by rolling smoke billows moving with `-phase`
        puff = 1.0 + 0.22 * math.sin(2.0 * math.pi * 1.8 * u - phase * 1.0)
        r = base_r * ((1.0 - u) ** 0.72) * puff + 0.45 * scale * (1.0 - u)
        spine.append((sx, sy, max(0.25, r)))

    # Two phase-lagged wispy spirit-sleeve tendrils curling out from the upper gas cloud
    sl_ang = phase - 1.05
    left_sleeve = [
        (anchor_x - 2.2 * sleeve_spread, anchor_y + 1.0 * scale, 2.2 * scale),
        (anchor_x - (4.0 + 0.9 * math.sin(sl_ang)) * sleeve_spread + lean_x * 0.22,
         anchor_y + (3.4 + 0.6 * math.cos(sl_ang)) * scale, 1.55 * scale),
        (anchor_x - (3.5 - 1.1 * math.cos(sl_ang)) * sleeve_spread + lean_x * 0.38,
         anchor_y + 5.4 * scale, 0.75 * scale),
    ]
    right_sleeve = [
        (anchor_x + 2.3 * sleeve_spread, anchor_y + 1.0 * scale, 2.0 * scale),
        (anchor_x + (3.8 - 0.9 * math.sin(sl_ang)) * sleeve_spread + lean_x * 0.15,
         anchor_y + (3.3 - 0.5 * math.cos(sl_ang)) * scale, 1.45 * scale),
        (anchor_x + (3.2 + 1.0 * math.cos(sl_ang)) * sleeve_spread + lean_x * 0.28,
         anchor_y + 5.1 * scale, 0.70 * scale),
    ]

    # Detaching ectoplasm wisp puff pinching off past the tail tip and vanishing over each 2*pi cycle
    wisp_prog = (phase / (2.0 * math.pi)) % 1.0
    tip_x, tip_y, _ = spine[-1]
    prev_x, prev_y, _ = spine[-3]
    dir_x, dir_y = tip_x - prev_x, tip_y - prev_y
    d_len = math.hypot(dir_x, dir_y) or 1.0
    wisp_x = tip_x + (dir_x / d_len) * (1.1 + 2.2 * wisp_prog) * scale + math.sin(phase * 2.0) * 0.5
    wisp_y = tip_y + (dir_y / d_len) * (0.9 + 1.8 * wisp_prog) * scale
    wisp_r = 1.45 * scale * math.sin(math.pi * wisp_prog) if scale >= 0.65 else 0.0

    # Supersample 4x4 per art pixel for buttery-smooth 1-pixel curve progression
    ss = 4
    dens_grid = {}
    light_grid = {}

    for y in range(CELL_H):
        for x in range(CELL_W):
            acc_d = 0.0
            acc_l = 0.0
            hits = 0
            for sy_i in range(ss):
                py = y + (sy_i + 0.5) / ss
                for sx_i in range(ss):
                    px = x + (sx_i + 0.5) / ss
                    best_d = 0.0
                    # Main S-curve vapour spine
                    for k in range(n_seg):
                        ax, ay, ra = spine[k]
                        bx, by, rb = spine[k + 1]
                        d = sample_capsule(px, py, ax, ay, bx, by, ra, rb)
                        # Boost core density near upper torso under the mask
                        d *= (1.18 - 0.24 * (k / n_seg))
                        if d > best_d:
                            best_d = d
                    # Spirit-sleeve tendrils
                    if sleeve_spread > 0.2:
                        for chain in (left_sleeve, right_sleeve):
                            for k in range(len(chain) - 1):
                                ax, ay, ra = chain[k]
                                bx, by, rb = chain[k + 1]
                                d = sample_capsule(px, py, ax, ay, bx, by, ra, rb) * 0.86
                                if d > best_d:
                                    best_d = d
                    # Detaching wisp
                    if wisp_r > 0.25:
                        wd = math.hypot(px - wisp_x, py - wisp_y)
                        if wd < wisp_r:
                            d = ((1.0 - wd / wisp_r) ** 1.5) * 0.78
                            if d > best_d:
                                best_d = d

                    if best_d >= 0.22:
                        hits += 1
                        acc_d += best_d
                        # Top-left directional light bias + upward core glow under chin
                        lit_bias = ((anchor_x - px) * 0.045 + (anchor_y + 3.0 - py) * 0.04)
                        acc_l += lit_bias
            if hits * 2 >= ss * ss:
                dens_grid[(x, y)] = acc_d / hits
                light_grid[(x, y)] = acc_l / hits

    # Despeckle isolated 1-neighbour pixels so vapour silhouettes stay lush and cohesive
    for _ in range(2):
        to_drop = [
            (x, y) for (x, y) in dens_grid
            if sum((x + dx, y + dy) in dens_grid for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) == 0
            and sum((x + dx, y + dy) in dens_grid for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx, dy) != (0, 0)) <= 1
            and dens_grid[(x, y)] < 0.55
        ]
        for pt in to_drop:
            del dens_grid[pt]

    # Shade into crisp flat Cogpunk jade-ectoplasm bands with selective vapour rim (zero black!)
    for (x, y), d in dens_grid.items():
        is_edge = any((x + dx, y + dy) not in dens_grid for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        lb = light_grid[(x, y)]
        val = d + lb

        if is_edge:
            # Detached wisps & thin vapour tips take mid-jade (GHOST[2]/VERDIGRIS[1]) instead of dark outline specks
            n_card = sum((x + dx, y + dy) in dens_grid for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if n_card <= 1:
                col = TEAL_SHADOW if val > 0.45 else GHOST[2]
                body.putpixel((x, y), (*col, 255))
                continue
            top_or_left_open = ((x - 1, y) not in dens_grid) or ((x, y - 1) not in dens_grid)
            if top_or_left_open and val > 0.42:
                col = GHOST[2] if val > 0.68 else GHOST[1]
            else:
                col = VERDIGRIS[0] if top_or_left_open else GHOST[0]
            body.putpixel((x, y), (*col, 255))
            continue

        # Interior vapour bands + subtle part-relative checker only on narrow band transitions
        if val >= 0.96:
            col = GHOST[5]
            is_glow = True
        elif val >= 0.84:
            col = CYAN if (x + y) % 2 == 0 else GHOST[4]
            is_glow = True
        elif val >= 0.70:
            col = GHOST[4]
            is_glow = True
        elif val >= 0.56:
            col = TEAL
            is_glow = True
        elif val >= 0.44:
            col = TEAL_SHADOW
            is_glow = False
        else:
            col = GHOST[2] if val >= 0.34 else GHOST[1]
            is_glow = False

        body.putpixel((x, y), (*col, 255))
        if is_glow:
            glow.putpixel((x, y), (*col, 255))

    return body, glow


def compose_pose(mask_x: int, mask_y: int, phase: float, mode="idle", scale=1.0, eyes="open", lit=True):
    """Composites the gas spirit body underneath the carved porcelain Asian cat mask."""
    # Gas body originates tucked right behind the lower chin of the 15x12 mask
    chin_x = mask_x + 7.2
    chin_y = mask_y + 10.2
    canvas, glow = render_gas_body(chin_x, chin_y, phase, mode=mode, scale=scale)

    face, face_glow = build_cat_mask(eyes=eyes, lit=lit)
    # Clear any gas glow occluded behind the opaque porcelain mask before compositing mask glow
    for fy in range(face.height):
        for fx in range(face.width):
            if face.getpixel((fx, fy))[3] > 0:
                tx, ty = mask_x + fx, mask_y + fy
                if 0 <= tx < CELL_W and 0 <= ty < CELL_H:
                    glow.putpixel((tx, ty), (0, 0, 0, 0))

    canvas.alpha_composite(face, (mask_x, mask_y))
    glow.alpha_composite(face_glow, (mask_x, mask_y))
    return canvas, glow


def build_all_poses():
    """36 frames total (52 x 1944 at 2x, under the 2048 texture cap) matching JadeFoxPet.cs."""
    frames = []

    # 0..7: Idle Hover (8 frames: full seamless 2*pi S-wave gas cycle, gentle 1px float, quick natural blink on 7)
    idle_y = (1, 1, 0, 0, 1, 2, 2, 1)
    for k in range(8):
        theta = k * (2.0 * math.pi / 8.0)
        eyes = "shut" if k == 7 else "open"
        frames.append(compose_pose(5, idle_y[k], theta, mode="idle", scale=1.0, eyes=eyes))

    # 8..15: Glide (8 frames: forward lean, full seamless 2*pi diagonal streaming S-wave + detaching wisps)
    glide_y = (1, 0, 0, 1, 2, 2, 1, 1)
    for k in range(8):
        theta = k * (2.0 * math.pi / 8.0)
        frames.append(compose_pose(7, glide_y[k], theta, mode="glide", scale=1.0, eyes="open"))

    # 16..21: Fast Catch-Up Float (6 frames: horizontal comet-ribbon S-wave)
    float_y = (2, 1, 1, 2, 2, 1)
    for k in range(6):
        theta = k * (2.0 * math.pi / 6.0)
        frames.append(compose_pose(10, float_y[k], theta, mode="stream", scale=1.0, eyes="half" if k in (2, 3) else "open"))

    # 22..25: Settle (4 frames: swirling gas draws smoothly up into the chin as eyes close & gem dims)
    settle_specs = [
        (5, 2, 0.6, 0.78, "half", True),
        (5, 3, 2.0, 0.52, "half", True),
        (5, 5, 3.4, 0.26, "shut", False),
        (5, 6, 4.8, 0.08, "shut", False),
    ]
    for mx, my, ph, sc_v, ey, lt in settle_specs:
        frames.append(compose_pose(mx, my, ph, mode="idle", scale=sc_v, eyes=ey, lit=lt))

    # 26..27: Sleep (2 frames: peaceful hovering porcelain cat mask alone, slow 1px breath, zero light)
    for my in (6, 7):
        frames.append(compose_pose(5, my, 0.0, mode="idle", scale=0.0, eyes="shut", lit=False))

    # 28..31: Wake (4 frames: brow gem relights -> swirling gas vortex unfurls downward from the chin!)
    wake_specs = [
        (5, 5, 0.5, 0.28, "half", True),
        (5, 3, 1.9, 0.62, "half", True),
        (5, 0, 3.3, 1.05, "open", True),
        (5, 1, 4.7, 1.00, "open", True),
    ]
    for mx, my, ph, sc_v, ey, lt in wake_specs:
        frames.append(compose_pose(mx, my, ph, mode="idle", scale=sc_v, eyes=ey, lit=lt))

    # 32..35: Vertical Air Motion (32..33 rising jet, 34..35 descending billow)
    frames.append(compose_pose(6, 0, 1.0, mode="rise", scale=1.0, eyes="open"))
    frames.append(compose_pose(6, 0, 4.1, mode="rise", scale=1.0, eyes="open"))
    frames.append(compose_pose(5, 2, 0.8, mode="descend", scale=1.0, eyes="open"))
    frames.append(compose_pose(5, 2, 3.9, mode="descend", scale=1.0, eyes="open"))

    assert len(frames) == 36
    return frames


def buff_icon():
    """16 x 16 art px -> 32 x 32 2x buff icon framing the Asian spirit cat mask & a curl of jade mist."""
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    # Subtle swirling jade mist collar at the bottom of the icon
    mist_rows = (
        "....1245421.....",
        "...124665421....",
        "....01244210....",
    )
    mist_pal = {
        "0": GHOST[0], "1": GHOST[1], "2": GHOST[2],
        "4": TEAL, "5": GHOST[4], "6": CYAN,
    }
    for ry, r in enumerate(mist_rows):
        for rx, ch in enumerate(r):
            if ch != ".":
                im.putpixel((rx, 13 + ry), (*mist_pal[ch], 255))
    face, _ = build_cat_mask("open", lit=True)
    im.alpha_composite(face, (0, 1))
    return im


def jade_token():
    """14 x 14 art px -> 28 x 28 2x gilded jade talisman coin embossed with the spirit cat mask."""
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
            px[x, y] = (*col, 255)

    # Embossed miniature porcelain-and-gold cat mask inside the coin
    for x in range(4, 10):
        for y in range(5, 10):
            s = x + y
            px[x, y] = (*(IVORY[4] if s < 12 else (IVORY[3] if s < 15 else IVORY[2])), 255)
    for x, y in ((4, 4), (9, 4)):                       # pointed cat ears
        px[x, y] = (*CRIMSON[3], 255)
    px[6, 4], px[7, 4] = (*CYAN, 255), (*TEAL, 255)     # forehead jade gem
    px[4, 6], px[5, 6] = (*GHOST[4], 255), (*CYAN, 255) # slanted left spirit eye
    px[8, 6], px[9, 6] = (*CYAN, 255), (*TEAL, 255)     # slanted right spirit eye
    px[6, 7], px[7, 7] = (*CRIMSON[3], 255), (*COPPER[2], 255)
    px[5, 8], px[8, 8] = (*HIDE[2], 255), (*HIDE[2], 255)
    return im


def preview(frames, path):
    columns, tile_w, tile_h = 8, CELL_W + 4, CELL_H + 4
    rows = math.ceil(len(frames) / columns)
    canvas = Image.new("RGBA", (columns * tile_w, rows * tile_h), (18, 22, 34, 255))
    for i, (sprite, _) in enumerate(frames):
        background = (24, 30, 46, 255) if (i + i // columns) % 2 == 0 else (108, 122, 138, 255)
        tile = Image.new("RGBA", (tile_w, tile_h), background)
        tile.alpha_composite(sprite, (2, 2))
        canvas.alpha_composite(tile, ((i % columns) * tile_w, (i // columns) * tile_h))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    canvas.resize((canvas.width * 5, canvas.height * 5), Image.Resampling.NEAREST).save(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview")
    parser.add_argument("--no-export", action="store_true")
    args = parser.parse_args()
    frames = build_all_poses()
    if not args.no_export:
        export(sheet([sprite for sprite, _ in frames]), OUT + "JadeFoxPet.png")
        export(sheet([glow for _, glow in frames]), OUT + "JadeFoxPet_Glow.png")
        export(buff_icon(), OUT + "JadeFoxBuff.png")
        export(jade_token(), OUT + "JadeToken.png")
    if args.preview:
        preview(frames, args.preview)


if __name__ == "__main__":
    main()
