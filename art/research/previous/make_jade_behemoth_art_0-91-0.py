"""Source for the Jade Behemoth (D4), the Jade Coin's fourth form on the Behemoth path (0.34.2 visual & animation rework).
Run from the repo root:

    python -P art/research/make_jade_behemoth_art.py [--preview FILE]

Reworked from the user's concept reference (art/research/reference/jade_behemoth.jpg; previous trace generator archived in
art/research/previous/make_jade_behemoth_art_2026-12-10.py):
  - Eliminates the blurry 2x-shrunk JPEG trace and flat horizontal scanline cropping.
  - Models the Behemoth at crisp 1x art pixels (72 x 49 cell -> 144 x 98 game px, Stride 100) from Z-ordered articulated
    anatomical parts strictly in the Cogpunk palette (Charcoal 0, Jadestone 0..4, Sage 4, Brass/Gilt, Fel 0..7, Steam 3):
      1. Far-rear inner leg & far-front right leg (sweeping diagonal legs, depth-shaded jadestone, gleaming gold cuffs,
         glowing jade shin cylinders, and wide splayed 3-clawed stone paws).
      2. Compact, boulder-like armored jadestone hull divided into 7 beveled plates with crisp 1-px panel seams, carved
         meander/spiral reliefs, antique gold brackets, 6 chunky faceted dorsal jade crystal pillars in bold gold sockets,
         and a symmetrical 15 x 15 recessed glowing jade seal core with an exact integer center emitter pixel.
      3. Near-rear left leg (sweeping 45-deg beveled thigh ridge, outer knee jade crystal spur, gleaming gold collars,
         angled jade shin capsule, splayed 3-clawed paw) & near-front foreground leg (wide forward-angled layered chevron
         thigh plates, carved knee emblem, gold side-strut & cuff, angled jade cylinder, massive splayed 3-clawed paw).
  - 20 seamless articulated animation frames (no scanline cropping, no bitmap rotation / curved pixels, 0% loop flicker):
      0..5   Idle  (6-frame seamless breathing & harmonic crystal-to-core jade shimmer)
      6      Air   (airborne descent pose with tucked legs while leaping from its coin)
      7..9   Brace (3-frame charge-up lowering smoothly into the wide siege stance as energy converges into the core center)
      10..15 Fire  (6-frame seamless anchored siege-beam loop with smooth hydraulic recoil & traveling jade plasma pulse)
      16..19 Cool  (4-frame post-beam overheat dim, steam-vent recovery & crystal re-ignition back to Idle/Brace)
  - Dedicated heavy core laser textures:
      JadeBehemothBeam.png   24 x 22 game px per frame (6 seamless frames, Stride 24): blazing white-lime core & jade plasma sheath
      JadeBehemothSpark.png  38 x 38 game px per frame (6 frames, Stride 40): 4 core muzzle/impact flares + 2 charge-up orbs
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))

from pixkit import Pix, export, sheet  # noqa: E402
from rig import RAMP, Capsule, Ellipse, Poly, Union, seg_pixels  # noqa: E402

OUT_DIR = "Content/Research/Summons/"
RIG_PATH = OUT_DIR + "JadeBehemothRigData.cs"

CELL_W, CELL_H = 72, 49
ORIGIN_X, ORIGIN_Y = 36, 49  # 1x art px; exported 2x -> 144 x 98, Origin (72, 98), Stride 100

# ------------------------------------------------------------------------------------------------------------------
# Strictly Cogpunk palette ramps (art/palettes/cogpunk.gpl)
# ------------------------------------------------------------------------------------------------------------------
# Jadestone armor ramp: Charcoal 0 shadow outline, Jadestone 0..4, Sage 4 crown highlight (7 shades)
JSTONE = (
    (22, 24, 24),    # 0: Charcoal 0 (deep shadow outline & panel seam)
    (30, 38, 35),    # 1: Jadestone 0 (lit-side selective outline & deep cavity)
    (45, 58, 53),    # 2: Jadestone 1 (shaded stone face & carved spiral groove)
    (66, 84, 75),    # 3: Jadestone 2 (mid jadestone plate)
    (96, 124, 108),  # 4: Jadestone 3 (lit upper-left stone plane & relief ridge)
    (140, 164, 132), # 5: Jadestone 4 (crisp 1-px top-left plate bevel)
    (192, 220, 174), # 6: Sage 4 (bright crown bevel specular highlight)
)

# Antique gilded brass ramp (8 shades from Brass / Gilt)
GOLD = (
    (43, 26, 14),    # 0: Brass 0 (dark gold outline)
    (90, 58, 23),    # 1: Brass 1 (lit gold outline / deep shadow)
    (114, 74, 27),   # 2: Gilt 2
    (138, 93, 34),   # 3: Brass 2
    (162, 116, 42),  # 4: Gilt 4
    (184, 138, 51),  # 5: Brass 3
    (223, 185, 78),  # 6: Brass 4 (bright gold rim)
    (246, 231, 161), # 7: Brass 5 (specular gold glint)
)

# Vivid Fel jade crystal & core seal ramp (8 shades + Steam 3 white-hot core)
FEL = tuple(RAMP["fel"])  # 0..(12,40,22) .. 7..(226,252,150)
WHITE = RAMP["steam"][3]  # (255, 255, 255)

LIGHT_DIR = (-0.60, -0.66, 0.45)

# Core center in standing hull coordinates (dx=0, dy=0): exact integer pixel (46, 23)
BASE_CORE_X, BASE_CORE_Y = 46, 23


# ------------------------------------------------------------------------------------------------------------------
# Low-level crisp 1x pixel buffer with material-aware outlining, cast shadows, and glow mask
# ------------------------------------------------------------------------------------------------------------------
class LayerBuf:
    def __init__(self, w=CELL_W, h=CELL_H):
        self.w, self.h = w, h
        self.px = {}       # (x, y) -> (r, g, b)
        self.mat = {}      # (x, y) -> (ramp, idx)
        self.glow = {}     # (x, y) -> (r, g, b)

    def put(self, x, y, ramp, idx, glow=False):
        x, y = int(x), int(y)
        if not (0 <= x < self.w and 0 <= y < self.h):
            return
        idx = max(0, min(len(ramp) - 1, int(idx)))
        col = ramp[idx]
        self.px[(x, y)] = col
        self.mat[(x, y)] = (ramp, idx)
        if glow:
            self.glow[(x, y)] = col
        else:
            self.glow.pop((x, y), None)

    def put_raw(self, x, y, col, glow=False):
        x, y = int(x), int(y)
        if not (0 <= x < self.w and 0 <= y < self.h):
            return
        self.px[(x, y)] = col
        self.mat.pop((x, y), None)
        if glow:
            self.glow[(x, y)] = col
        else:
            self.glow.pop((x, y), None)

    def darken(self, x, y, steps=1):
        q = (int(x), int(y))
        if q not in self.mat or q in self.glow:
            return
        ramp, idx = self.mat[q]
        if idx > 1:
            nidx = max(1, idx - steps)
            self.mat[q] = (ramp, nidx)
            self.px[q] = ramp[nidx]

    def cast_shadow(self, mask, dx=1, dy=1, steps=1):
        for (x, y) in mask:
            q = (x + dx, y + dy)
            if q not in mask:
                self.darken(q[0], q[1], steps)

    def fill_shape(self, shape, ramp, shade_fn, ox=0, oy=0, outline=True, lit_outline=True, shadow=None, clip=None,
                   glow_from=None):
        x0, y0, x1, y1 = shape.bbox()
        ix0, iy0 = max(0, int(math.floor(x0 + ox)) - 1), max(0, int(math.floor(y0 + oy)) - 1)
        ix1, iy1 = min(self.w - 1, int(math.ceil(x1 + ox)) + 1), min(self.h - 1, int(math.ceil(y1 + oy)) + 1)
        mask = set()
        for y in range(iy0, iy1 + 1):
            for x in range(ix0, ix1 + 1):
                if clip is not None and (x, y) not in clip:
                    continue
                if shape.inside(x + 0.5 - ox, y + 0.5 - oy):
                    mask.add((x, y))
        if not mask:
            return set(), set()
        if shadow:
            self.cast_shadow(mask, shadow[0], shadow[1], shadow[2] if len(shadow) > 2 else 1)
        edge = set()
        if outline:
            for (x, y) in mask:
                if any((x + dx, y + dy) not in mask for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    edge.add((x, y))
        inner = mask - edge
        for (x, y) in inner:
            lx, ly = x + 0.5 - ox, y + 0.5 - oy
            idx = int(shade_fn(lx, ly))
            is_glow = glow_from is not None and idx >= glow_from
            self.put(x, y, ramp, idx, glow=is_glow)
        for (x, y) in edge:
            open_dirs = [(dx, dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + dx, y + dy) not in mask]
            only_lit = lit_outline and all(d in ((-1, 0), (0, -1)) for d in open_dirs)
            self.put(x, y, ramp, 1 if only_lit else 0, glow=False)
        return mask, inner

    def line(self, p0, p1, ramp, idx, inside=None, glow=False, no_l=True):
        pts = seg_pixels((int(round(p0[0])), int(round(p0[1]))), (int(round(p1[0])), int(round(p1[1]))))
        if no_l and len(pts) >= 3:
            clean = []
            for q in pts:
                if len(clean) >= 2:
                    a, b = clean[-2], clean[-1]
                    if abs(q[0] - a[0]) == 1 and abs(q[1] - a[1]) == 1 and (b[0] == a[0] or b[1] == a[1]):
                        clean[-1] = q
                        continue
                clean.append(q)
            pts = clean
        for (x, y) in pts:
            if inside is None or (x, y) in inside:
                self.put(x, y, ramp, idx, glow=glow)
        return pts

    def bevel_top_left(self, inner, mask, hi_idx=5):
        for (x, y) in sorted(inner):
            up_edge = (x, y - 1) not in inner
            left_edge = (x - 1, y) not in inner
            down_open = (x, y + 1) not in mask
            right_open = (x + 1, y) not in mask
            if (up_edge or left_edge) and not (down_open or right_open):
                if (x, y) in self.mat:
                    ramp, idx = self.mat[(x, y)]
                    target = min(hi_idx, idx + 1)
                    if target > idx:
                        self.put(x, y, ramp, target)

    def to_images(self):
        body = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        glow = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        bpx, gpx = body.load(), glow.load()
        for (x, y), c in self.px.items():
            bpx[x, y] = c + (255,)
        for (x, y), c in self.glow.items():
            gpx[x, y] = c + (255,)
        return body, glow


def dome_shader(cx, cy, rx, ry, lo, hi, bias=0.0):
    def fn(lx, ly):
        ux = (lx - cx) / max(1.0, rx)
        uy = (ly - cy) / max(1.0, ry)
        r2 = min(1.0, ux * ux + uy * uy)
        nz = math.sqrt(max(0.0, 1.0 - r2))
        dot = ux * LIGHT_DIR[0] + uy * LIGHT_DIR[1] + nz * LIGHT_DIR[2] + bias
        t = max(0.0, min(0.999, (dot + 0.55) / 1.45))
        return lo + int(t * (hi - lo + 1))
    return fn


def cyl_shader(p0, p1, radius, lo, hi, boost=0):
    vx, vy = p1[0] - p0[0], p1[1] - p0[1]
    ln = math.hypot(vx, vy) or 1.0
    ax, ay = vx / ln, vy / ln
    nx, ny = ay, -ax
    if nx * LIGHT_DIR[0] + ny * LIGHT_DIR[1] < 0:
        nx, ny = -nx, -ny

    def fn(lx, ly):
        dx, dy = lx - p0[0], ly - p0[1]
        lat = (dx * nx + dy * ny) / max(1.0, radius)
        lat = max(-1.0, min(1.0, lat))
        # Crisp glossy cylinder specular highlight band slightly toward lit side (lat ~ 0.35..0.75)
        if 0.25 <= lat <= 0.72:
            s = hi
        elif lat > 0.72 or (0.0 <= lat < 0.25):
            s = max(lo, hi - 1)
        elif lat >= -0.40:
            s = max(lo, lo + (hi - lo) // 2)
        else:
            s = lo
        return min(7 if hi >= 6 else hi, max(lo, s + boost))
    return fn


# ------------------------------------------------------------------------------------------------------------------
# Chunky Faceted Hexagonal Jade Crystal Pillar & Gleaming Gold Socket Collar
# ------------------------------------------------------------------------------------------------------------------
def draw_crystal(buf, tip, base, half_w, ox, oy, boost=0, collar=True, collar_w=1.35, shadow=(1, 1)):
    """Draws a chunky hexagonal jade crystal pillar matching the reference:
      - Distinct tilted bright-lime top cap facet (Fel 6..7) framed by dark emerald
      - Rich deep-emerald body (Fel 1..3) with ONE crisp glossy specular streak (Fel 4..6) down the lit ridge
      - Bold warm antique-gold socket collar at the base.
    """
    tx, ty = tip
    bx, by = base
    vx, vy = bx - tx, by - ty
    ln = math.hypot(vx, vy) or 1.0
    ux, uy = vx / ln, vy / ln
    px, py = -uy, ux
    if px * (-0.6) + py * (-0.7) < 0:
        px, py = -px, -py

    c_tip_l = (tx + px * half_w + ux * 1.15, ty + py * half_w + uy * 1.15)
    c_tip_m = (tx - ux * 0.55, ty - uy * 0.55)
    c_tip_d = (tx - px * half_w + ux * 1.15, ty - py * half_w + uy * 1.15)
    c_bas_d = (bx - px * (half_w * 0.96), by - py * (half_w * 0.96))
    c_bas_m = (bx + ux * 0.9, by + uy * 0.9)
    c_bas_l = (bx + px * (half_w * 0.96), by + py * (half_w * 0.96))
    poly = Poly([c_tip_l, c_tip_m, c_tip_d, c_bas_d, c_bas_m, c_bas_l])

    hi_cap = min(7, 6 + max(0, boost))
    lo_cap = max(1, 1 + min(0, boost))
    cap_depth = min(2.7, max(1.9, half_w * 0.78))

    def c_shade(lx, ly):
        dx, dy = lx - tx, ly - ty
        along = dx * ux + dy * uy
        across = (dx * px + dy * py) / max(0.9, half_w)
        # Tilted bright-lime hexagonal end-cap facet at the crystal tip!
        cap_edge = cap_depth - 0.35 * abs(across)
        if along < cap_edge:
            return max(lo_cap, min(7, (6 if across > -0.15 else 5) + boost))
        # Dark 1-px internal facet bevel right below the bright top cap (gives unmistakable 3D prism plane!)
        if along < cap_edge + 0.95 and across < 0.20:
            return max(lo_cap, min(hi_cap, 2 + max(0, boost)))
        # Glossy deep-emerald shaft: narrow specular ridge at across in [0.22..0.52], rich emerald body, deep shadow right
        if 0.22 <= across <= 0.52:
            s = 5 if along < ln * 0.65 else 4
        elif across > 0.52:
            s = 3
        elif across >= -0.15:
            s = 2 if along > ln * 0.6 else 3
        elif across >= -0.52:
            s = 2
        else:
            s = 1
        return max(lo_cap, min(hi_cap, s + boost))

    mask, inner = buf.fill_shape(poly, FEL, c_shade, ox=ox, oy=oy, outline=True, lit_outline=False, shadow=shadow,
                                 glow_from=5)
    # 1-2 crisp lime sparkle pixels on the cap & specular shaft ridge (as in reference!)
    for dist_u, dist_p, sh in ((0.9, 0.22, 7), (min(ln * 0.52, 4.2), 0.32, 6)):
        gx = int(round(tx + ox + px * (half_w * dist_p) + ux * dist_u))
        gy = int(round(ty + oy + py * (half_w * dist_p) + uy * dist_u))
        if (gx, gy) in inner and boost >= 0:
            buf.put(gx, gy, FEL, min(7, sh + (1 if boost > 0 and sh < 7 else 0)), glow=True)

    # Bold warm gilded brass socket collar wrapping the crystal base
    if collar:
        cw = half_w + collar_w
        p0 = (bx - ux * 1.35 + px * cw, by - uy * 1.35 + py * cw)
        p1 = (bx - ux * 1.35 - px * cw, by - uy * 1.35 - py * cw)
        p2 = (bx + ux * 2.15 - px * (cw * 0.90), by + uy * 2.15 - py * (cw * 0.90))
        p3 = (bx + ux * 2.15 + px * (cw * 0.90), by + uy * 2.15 + py * (cw * 0.90))
        cpoly = Poly([p0, p1, p2, p3])

        def g_shade(lx, ly):
            across = ((lx - bx) * px + (ly - by) * py) / max(1.0, cw)
            if across > 0.32:
                return 6
            if across > -0.12:
                return 5
            if across > -0.52:
                return 3
            return 2

        _, cinner = buf.fill_shape(cpoly, GOLD, g_shade, ox=ox, oy=oy, outline=True, lit_outline=True, shadow=(1, 1))
        ggx = int(round(bx + ox + px * (cw * 0.38) + ux * 0.3))
        ggy = int(round(by + oy + py * (cw * 0.38) + uy * 0.3))
        if (ggx, ggy) in cinner:
            buf.put(ggx, ggy, GOLD, 7)
    return mask


def draw_gold_band(buf, p0, p1, half_t=1.65, depth=0):
    """Draws a chunky, gleaming gilded cuff band (2-3 interior px thick so warm gold clearly reads!)."""
    cap = Capsule(p0, p1, half_t)
    hi = max(4, 6 - depth)
    lo = max(1, 2 - depth)
    _, inner = buf.fill_shape(cap, GOLD, cyl_shader(p0, p1, half_t + 0.3, lo, hi), outline=True, lit_outline=(depth == 0))
    if depth == 0 and inner:
        lx, ly = min(inner, key=lambda q: q[0] + q[1])
        buf.put(lx, ly, GOLD, 7)


def draw_splayed_claw_paw(buf, cx, sole_y, scale=1.0, depth=0, facing=1):
    """Draws a wide, chunky, genuinely splayed 3-clawed mechanical stone paw with separated toes on the ground line!
    `facing = 1` (front legs, splayed right) or `-1` (rear legs, splayed left).
    """
    hi = max(3, 5 - depth)
    mid = max(2, 4 - depth)
    lo = max(1, 2 - depth)

    # Raised ankle knuckle hub (sits 2 px above `sole_y` so gaps between the 3 splayed claws stay open at the floor!)
    hub = Poly([
        (cx - 3.2 * scale, sole_y - 4.4),
        (cx + 3.2 * scale, sole_y - 4.4),
        (cx + 2.6 * scale, sole_y - 2.0),
        (cx - 2.6 * scale, sole_y - 2.0),
    ])
    buf.fill_shape(hub, JSTONE, lambda lx, ly: mid if lx < cx else lo, outline=True, lit_outline=(depth == 0))

    # Three distinct splayed, perspective-stepped diagonal claws:
    #   1) Outer forward claw (steps 1 px higher in 3/4 depth)
    #   2) Rear stabilizer heel claw (steps 1 px higher on opposite side, open gap under hub!)
    #   3) Main foreground center-forward claw (reaches lowest onto `sole_y` with prominent knuckle ridge!)
    f = 1.0 if facing >= 0 else -1.0
    sy_side = sole_y - 0.9
    claw_specs = [
        # Outer forward claw
        (
            [
                (cx + f * 1.4 * scale, sole_y - 4.1),
                (cx + f * 4.8 * scale, sole_y - 3.7),
                (cx + f * 7.4 * scale, sy_side - 1.2),
                (cx + f * 7.1 * scale, sy_side + 0.1),
                (cx + f * 4.0 * scale, sy_side + 0.1),
                (cx + f * 2.1 * scale, sole_y - 2.0),
            ],
            hi - 1, mid - 1, sy_side,
        ),
        # Opposite stabilizer heel claw
        (
            [
                (cx - f * 1.6 * scale, sole_y - 4.0),
                (cx - f * 4.6 * scale, sole_y - 3.5),
                (cx - f * 6.2 * scale, sy_side - 1.1),
                (cx - f * 5.9 * scale, sy_side + 0.1),
                (cx - f * 3.1 * scale, sy_side + 0.1),
                (cx - f * 1.8 * scale, sole_y - 1.9),
            ],
            hi - 1, lo, sy_side,
        ),
        # Prominent center-forward primary claw (lowest on ground plane!)
        (
            [
                (cx - f * 1.3 * scale, sole_y - 4.2),
                (cx + f * 2.0 * scale, sole_y - 4.2),
                (cx + f * 3.9 * scale, sole_y - 1.3),
                (cx + f * 3.6 * scale, sole_y + 0.2),
                (cx - f * 0.4 * scale, sole_y + 0.2),
                (cx - f * 1.5 * scale, sole_y - 1.8),
            ],
            hi, mid, sole_y,
        ),
    ]

    for pts, top_sh, side_sh, c_sy in claw_specs:
        poly = Poly(pts)

        def c_shade(lx, ly, ts=top_sh, ss=side_sh, sy0=c_sy):
            if ly < sy0 - 2.1:
                return ts
            return ss if (lx - cx) * (-0.5) < 0.8 else max(1, ss - 1)

        buf.fill_shape(poly, JSTONE, c_shade, outline=True, lit_outline=(depth == 0))


# ------------------------------------------------------------------------------------------------------------------
# Four Articulated Sweeping Construct Legs
# ------------------------------------------------------------------------------------------------------------------
def draw_far_back_leg(buf, hip, foot_x, foot_y, jade_boost=0, air=False):
    """Far-rear inner leg: sweeping '/' diagonal from hip down-left through jade capsule to 3-clawed background paw."""
    hx, hy = hip
    ax, ay = foot_x + 0.6, foot_y - 3.8
    # Knee along the '/' diagonal
    kx, ky = hx * 0.42 + ax * 0.58 - 0.6, hy * 0.46 + ay * 0.54 - (0.8 if air else 0.0)

    draw_splayed_claw_paw(buf, foot_x, foot_y, scale=0.82, depth=1, facing=-1)
    # Angled lower ankle & gold cuff
    ankle = Capsule((kx - 0.6, ky + 3.2), (ax, ay + 0.3), 1.5, 1.4)
    buf.fill_shape(ankle, JSTONE, cyl_shader((kx - 0.6, ky + 3.2), (ax, ay), 1.5, 1, 3), outline=True, lit_outline=False)
    draw_gold_band(buf, (ax - 1.8, ay - 0.5), (ax + 1.8, ay - 0.5), 1.3, depth=1)

    # Angled '/' glowing jade shin capsule
    jx0, jy0 = kx + 0.8, ky + 0.2
    jx1, jy1 = ax + 0.8, ay - 2.2
    jcap = Capsule((jx0, jy0), (jx1, jy1), 2.3, 2.0)
    jhi = max(2, min(6, 5 + jade_boost))
    buf.fill_shape(jcap, FEL, cyl_shader((jx0, jy0), (jx1, jy1), 2.3, 1, jhi), outline=True, lit_outline=False,
                   glow_from=5)
    draw_gold_band(buf, (jx0 - 1.6, jy0 - 0.9), (jx0 + 1.6, jy0 + 0.9), 1.35, depth=1)

    # Upper dark stone thigh strut into hip
    thigh = Capsule((hx, hy), (kx + 1.2, ky), 2.7, 2.3)
    buf.fill_shape(thigh, JSTONE, cyl_shader((hx, hy), (kx + 1.2, ky), 2.7, 1, 3), outline=True, lit_outline=False)


def draw_far_front_leg(buf, hip, foot_x, foot_y, jade_boost=0, air=False):
    """Far-front right leg: tucked snugly under the jaw with a thick gold hip collar, carved stone knee housing,
    angled '\\' jade shin cylinder, gold ankle cuff, and wide splayed 3-clawed front-right paw."""
    hx, hy = hip
    ax, ay = foot_x - 1.6, foot_y - 3.8
    kx, ky = hx * 0.58 + ax * 0.42 + 0.8, hy * 0.56 + ay * 0.44 - (0.6 if air else 0.2)

    # Diagonal '\' glowing jade shin cylinder + gleaming gold ankle cuff + splayed paw in front!
    jx0, jy0 = kx + 0.4, ky + 1.2
    jx1, jy1 = ax - 0.2, ay - 1.0
    jcap = Capsule((jx0, jy0), (jx1, jy1), 2.5, 2.3)
    jhi = max(2, min(6, 5 + jade_boost))
    buf.fill_shape(jcap, FEL, cyl_shader((jx0, jy0), (jx1, jy1), 2.5, 1, jhi), outline=True, lit_outline=True,
                   glow_from=5)
    draw_gold_band(buf, (ax - 2.3, ay + 0.2), (ax + 2.1, ay - 1.5), 1.5, depth=0)
    draw_splayed_claw_paw(buf, foot_x, foot_y, scale=1.08, depth=0, facing=1)

    # Snug upper stone knee/thigh block connecting cleanly into hip (no pinched gap!)
    upper = Union(Capsule((hx, hy), (kx, ky), 3.6, 3.8), Ellipse(kx + 0.3, ky, 4.3, 3.6))
    _, kinner = buf.fill_shape(upper, JSTONE, dome_shader(kx - 1.0, ky - 1.0, 4.5, 4.0, 2, 4), outline=True,
                               lit_outline=True, shadow=(0, 1))
    ikx, iky = int(round(kx + 0.4)), int(round(ky))
    for dx, dy, sh in ((0, -1, 4), (1, -1, 4), (-1, 0, 2), (0, 0, 2), (1, 0, 4), (-1, 1, 4), (0, 1, 2)):
        if (ikx + dx, iky + dy) in kinner:
            buf.put(ikx + dx, iky + dy, JSTONE, sh)


def draw_near_back_leg(buf, hip, foot_x, foot_y, jade_boost=0, air=False):
    """Near-rear left leg: sweeping 45-deg '/' line from hip -> beveled thigh + vertical jade spur -> gold collar ->
    angled '/' jade shin capsule -> narrow double-ringed ankle -> splayed 3-clawed paw."""
    hx, hy = hip
    ax, ay = foot_x + 0.8, foot_y - 3.8
    # Keep knee & shin on a clean '/' diagonal line!
    kx, ky = hx * 0.44 + ax * 0.56 - 0.4, hy * 0.42 + ay * 0.58 - (0.8 if air else 0.4)

    draw_splayed_claw_paw(buf, foot_x, foot_y, scale=0.92, depth=0, facing=-1)
    # Angled dark-stone ankle + horizontal gold ankle cuff
    jx1, jy1 = ax + 1.8, ay - 2.8
    ankle = Capsule((jx1, jy1), (ax, ay + 0.2), 1.65, 1.55)
    buf.fill_shape(ankle, JSTONE, cyl_shader((jx1, jy1), (ax, ay), 1.65, 2, 4), outline=True)
    draw_gold_band(buf, (ax - 1.9, ay - 0.3), (ax + 1.9, ay - 0.3), 1.35)

    # Angled '/' glowing Fel-jade shin capsule + lower angled gold ring
    jx0, jy0 = kx - 0.2, ky + 0.8
    jcap = Capsule((jx0, jy0), (jx1, jy1), 2.75, 2.35)
    jhi = max(2, min(7, 6 + jade_boost))
    buf.fill_shape(jcap, FEL, cyl_shader((jx0, jy0), (jx1, jy1), 2.75, 1, jhi), outline=True, glow_from=5)
    draw_gold_band(buf, (jx1 - 1.7, jy1 - 1.0), (jx1 + 1.6, jy1 + 1.0), 1.35)

    # Small vertical green jade crystal spur perched proudly on the outer thigh/knee!
    draw_crystal(buf, (kx - 3.0, ky - 6.8), (kx - 1.8, ky - 1.6), 2.2, 0, 0, boost=jade_boost, collar=False, shadow=(0, 1))

    # Bold curved gold knee collar between thigh and jade capsule
    draw_gold_band(buf, (kx - 2.2, ky - 1.5), (kx + 2.1, ky + 1.7), 1.65)

    # Long beveled stone thigh armor plate from hip down-left to knee
    vx, vy = kx - hx, ky - hy
    ln = math.hypot(vx, vy) or 1.0
    ux, uy = vx / ln, vy / ln
    px, py = -uy, ux
    if px * (-0.6) + py * (-0.7) < 0:
        px, py = -px, -py
    thigh_poly = Poly([
        (hx + px * 3.6 - ux * 1.4, hy + py * 3.6 - uy * 1.4),
        (hx - px * 2.9 - ux * 0.6, hy - py * 2.9 - uy * 0.6),
        (kx - px * 2.5 + ux * 0.4, ky - py * 2.5 + uy * 0.4),
        (kx + px * 2.9 + ux * 0.4, ky + py * 2.9 + uy * 0.4),
    ])

    def th_shade(lx, ly):
        across = ((lx - hx) * px + (ly - hy) * py) / 3.4
        if across > 0.36:
            return 5
        if -0.16 <= across <= 0.36:
            return 4
        if across > -0.58:
            return 3
        return 2

    _, tinner = buf.fill_shape(thigh_poly, JSTONE, th_shade, outline=True, shadow=(1, 1))
    hcap = Ellipse(hx - 1.0, hy - 0.8, 3.4, 2.9)
    _, hinner = buf.fill_shape(hcap, JSTONE, dome_shader(hx - 1.8, hy - 1.6, 3.4, 2.9, 2, 5), outline=True)
    buf.line((hx - 2.9, hy + 0.3), (hx + 0.9, hy + 2.2), JSTONE, 1, inside=(tinner | hinner))


def draw_near_front_leg(buf, hip, foot_x, foot_y, jade_boost=0, air=False):
    """Massive foreground pillar leg: angles forward-right ('\\') from shoulder-hip to a wide splayed 3-clawed paw,
    with chunky overlapping chevron thigh armor, carved knee spiral, diagonal glowing jade cylinder, and golden armor strut."""
    hx, hy = hip
    ax, ay = foot_x - 1.2, foot_y - 4.0
    kx, ky = hx * 0.46 + ax * 0.54 - 0.4, hy * 0.48 + ay * 0.52 - (0.5 if air else 0.0)

    # Wide forward-angled '\' glowing Fel-jade shin cylinder (stops cleanly at the ankle cuff!)
    jx0, jy0 = kx + 0.2, ky + 0.8
    jx1, jy1 = ax + 0.2, ay - 1.2
    jcap = Capsule((jx0, jy0), (jx1, jy1), 3.3, 3.0)
    jhi = max(2, min(7, 6 + jade_boost))
    buf.fill_shape(jcap, FEL, cyl_shader((jx0, jy0), (jx1, jy1), 3.3, 1, jhi), outline=True, glow_from=5, shadow=(1, 1))

    # Angled left golden side-guard plate, gleaming horizontal gold ankle collar, then massive 3-clawed paw in front!
    strut = Capsule((jx0 - 2.8, jy0 + 0.4), (ax - 2.6, ay - 0.2), 1.45)
    buf.fill_shape(strut, GOLD, cyl_shader((jx0 - 2.8, jy0), (ax - 2.6, ay), 1.5, 2, 6), outline=True)
    draw_gold_band(buf, (ax - 3.0, ay - 0.4), (ax + 3.2, ay - 1.0), 1.55)
    draw_splayed_claw_paw(buf, foot_x, foot_y, scale=1.20, depth=0, facing=1)

    # Wide overlapping double-chevron thigh armor plates (angled down-right from hip to knee!)
    thigh_upper = Poly([
        (hx - 5.4, hy + 1.0),
        (hx - 0.6, hy - 3.0),
        (hx + 4.8, hy + 0.4),
        (kx + 4.8, ky + 0.2),
        (kx - 5.2, ky + 1.2),
    ])

    def u_shade(lx, ly):
        d = (lx - hx) * 0.55 + (ly - hy) * 0.72
        if d < -0.6:
            return 5
        if d < 2.2:
            return 4
        if d < 5.0:
            return 3
        return 2

    umask, uinner = buf.fill_shape(thigh_upper, JSTONE, u_shade, outline=True, shadow=(1, 1))
    buf.bevel_top_left(uinner, umask, hi_idx=5)
    # Crisp chevron plate seam across upper thigh!
    buf.line((hx - 4.2, hy + 1.6), (hx - 0.4, hy - 0.6), JSTONE, 1, inside=uinner)
    buf.line((hx - 0.4, hy - 0.6), (hx + 3.8, hy + 1.4), JSTONE, 1, inside=uinner)

    knee_plate = Poly([
        (kx - 5.0, ky - 1.0),
        (kx + 0.2, ky - 3.6),
        (kx + 5.2, ky - 0.6),
        (kx + 5.0, ky + 2.6),
        (kx + 1.8, ky + 1.6),
        (kx - 2.4, ky + 2.8),
        (kx - 5.0, ky + 1.6),
    ])

    def k_shade(lx, ly):
        if ly < ky - 1.5 and lx < kx + 1.6:
            return 5
        return 4 if lx < kx + 1.2 else 3

    _, kinner = buf.fill_shape(knee_plate, JSTONE, k_shade, outline=True, shadow=(0, 1))
    # Crisp carved 4x4 square spiral relief on knee guard
    ikx, iky = int(round(kx + 0.2)), int(round(ky - 0.4))
    emblem = (
        (-1, -1, 2), (0, -1, 2), (1, -1, 2), (2, -1, 4),
        (-1,  0, 2), (0,  0, 5), (1,  0, 2), (2,  0, 4),
        (-1,  1, 2), (0,  1, 2), (1,  1, 2), (2,  1, 4),
    )
    for ex, ey, sh in emblem:
        if (ikx + ex, iky + ey) in kinner:
            buf.put(ikx + ex, iky + ey, JSTONE, sh)


# ------------------------------------------------------------------------------------------------------------------
# Compact Boulder Hull, Carved Spirals, Chunky Dorsal Crystals & Symmetrical 15x15 Glowing Core Seal
# ------------------------------------------------------------------------------------------------------------------
# Bold, symmetrical 15x15 circular recessed jade core seal matching ref_core_zoom.png:
#   - Centered at (0, 0) -> (BASE_CORE_X + dx, BASE_CORE_Y + dy)
#   - Bold 2-px T-caps & symmetrical C-scroll hooks separated by crisp 1-px dark emerald channels
#   - Crisp 5x5 central square ring ('C') around a 1-px dark emerald moat ('m') and blazing central emitter ('E') at (0, 0)!
CORE_SEAL_15 = (
    "....ooooooo....",
    "..oorrrrrrroo..",
    ".ordTTTTTTTdro.",
    ".ordSSdTTdSSdro",
    "ordSdSdTTdSdSdr",
    "ordSSdCCCCCdSSr",
    "ordSddCmmmCddSr",
    "orTTTdCmEmCdTTr",
    "ordSddCmmmCddSr",
    "ordSSdCCCCCdSSr",
    "ordSdSdTTdSdSdr",
    ".ordSSdTTdSSdro",
    ".ordTTTTTTTdro.",
    "..oorrrrrrroo..",
    "....ooooooo....",
)


def stamp_meander(buf, x0, y0, pattern, key, valid_set):
    for ry, row in enumerate(pattern):
        for rx, ch in enumerate(row):
            if ch in key and (x0 + rx, y0 + ry) in valid_set:
                ramp, sh = key[ch]
                buf.put(x0 + rx, y0 + ry, ramp, sh)


def draw_hull_and_core(buf, dx, dy, crystal_boost=0, seal_mode="idle", phase=0):
    """Draws the compact round boulder hull, carved meander plates, 6 chunky dorsal crystals in gleaming gold sockets,
    and the 15x15 glowing jade core seal shifted cleanly as a rigid integer unit by (dx, dy)."""
    # 1. Back-most dorsal crystals (#6 forward-brow crystal, #5 wide crown vertical pillar)
    draw_crystal(buf, (41.5, 5.4), (39.8, 10.8), 2.5, dx, dy, boost=crystal_boost, collar=False, shadow=(0, 1))
    draw_crystal(buf, (32.8, 1.4), (32.8, 11.4), 3.4, dx, dy, boost=crystal_boost, collar=True, collar_w=1.35, shadow=(1, 1))

    # 2. Compact, tall boulder hull mass (hugs tightly round the front-right of the core, matching reference!)
    base_hull = Union(
        Ellipse(39.0, 22.0, 17.5, 13.6),
        Ellipse(31.5, 23.2, 12.6, 11.2),
        Ellipse(46.2, 23.0, 11.4, 11.2),
    )
    hmask, hinner = buf.fill_shape(base_hull, JSTONE, dome_shader(36.5, 16.8, 19.0, 15.0, 2, 4, bias=-0.05),
                                   ox=dx, oy=dy, outline=True, lit_outline=True, shadow=(1, 1))

    # Stepped dark dorsal carapace rib seams between crystal sockets
    for sx0, sy0, sx1, sy1 in ((25, 14, 31, 18), (29, 11, 35, 15), (34, 10, 39, 13)):
        buf.line((sx0 + dx, sy0 + dy), (sx1 + dx, sy1 + dy), JSTONE, 1, inside=hinner)

    # 3. Upper-Right Concentric Forehead Cowling / Hood + Bright Sage-4 Crown Bevel
    hood = Poly([
        (42.2, 10.0), (49.4, 10.4), (54.8, 13.4), (57.2, 17.0),
        (55.4, 20.0), (51.6, 18.8), (47.2, 15.0), (42.2, 14.4),
    ])

    def hood_shade(lx, ly):
        d = (lx - 43.0) * 0.36 + (ly - 10.5) * 0.76
        if d < 1.35:
            return 6
        if d < 2.8:
            return 5
        if d < 5.0:
            return 4
        return 3

    buf.fill_shape(hood, JSTONE, hood_shade, ox=dx, oy=dy, outline=True, lit_outline=True, shadow=(0, 1))
    # Notched mechanical visor block & tight front nose bumper
    visor = Poly([(53.2, 15.4), (56.8, 16.0), (56.8, 20.6), (53.6, 20.6)])
    buf.fill_shape(visor, JSTONE, lambda lx, ly: 4 if ly < 17.2 else 2, ox=dx, oy=dy, outline=True)
    snout = Poly([(56.6, 17.8), (59.6, 19.4), (59.8, 24.0), (56.8, 25.0)])
    buf.fill_shape(snout, JSTONE, lambda lx, ly: 5 if ly < 20.2 else (3 if ly < 22.6 else 2), ox=dx, oy=dy, outline=True)

    # 4. Distinct Curved Brow Arch Plate framing upper-left of core with crisp meander spiral
    brow = Poly([
        (33.8, 16.2), (37.2, 11.4), (42.8, 10.2), (44.4, 14.2),
        (39.8, 16.0), (36.4, 18.6),
    ])
    _, binner = buf.fill_shape(brow, JSTONE, lambda lx, ly: 5 if ly < 12.8 else 4, ox=dx, oy=dy, outline=True, shadow=(0, 1))
    stamp_meander(
        buf, 37 + dx, 11 + dy,
        (
            ".LLL.",
            "LgggL",
            "LgLL.",
            ".ggg.",
        ),
        {"L": (JSTONE, 5), "g": (JSTONE, 2)},
        binner,
    )

    # 5. Recessed 15x15 Circular Glowing Jade Core Seal centered at (BASE_CORE_X + dx, BASE_CORE_Y + dy)
    cx0, cy0 = BASE_CORE_X + dx - 7, BASE_CORE_Y + dy - 7
    if seal_mode == "cool_dark":
        rim_idx, bar_idx, scr_idx, sq_idx, eye_col, glow_all = 1, 2, 2, 3, FEL[3], False
    elif seal_mode == "cool_mid":
        rim_idx, bar_idx, scr_idx, sq_idx, eye_col, glow_all = 2, 3, 3, 4, FEL[5], True
    elif seal_mode == "cool_ready":
        rim_idx, bar_idx, scr_idx, sq_idx, eye_col, glow_all = 3, 5, 5, 6, FEL[6], True
    elif seal_mode == "brace":
        rim_idx = min(5, 3 + phase)
        bar_idx = min(7, 5 + (1 if phase >= 1 else 0))
        scr_idx = min(6, 5 + (1 if phase >= 1 else 0))
        sq_idx = 6 if phase < 2 else 7
        eye_col = WHITE if phase >= 2 else FEL[7]
        glow_all = True
    elif seal_mode == "fire":
        band = phase // 2  # 0, 1, 2 (each step held 2 frames -> 0% flicker!)
        rim_idx = (5, 4, 4)[band]
        bar_idx = (6, 7, 6)[band]
        scr_idx = (6, 6, 7)[band]
        sq_idx = 7
        eye_col = WHITE
        glow_all = True
    else:
        band = phase // 2  # 0, 1, 2
        rim_idx = (3, 4, 3)[band]
        bar_idx = (6, 6, 5)[band]
        scr_idx = (5, 6, 5)[band]
        sq_idx = (6, 7, 6)[band]
        eye_col = FEL[7]
        glow_all = True

    for sy, row in enumerate(CORE_SEAL_15):
        for sx, ch in enumerate(row):
            if ch == ".":
                continue
            px, py = cx0 + sx, cy0 + sy
            if ch == "o":
                buf.put(px, py, FEL, 0, glow=False)
            elif ch == "r":
                r_sh = rim_idx if sy < 11 else max(1, rim_idx - 1)
                buf.put(px, py, FEL, r_sh, glow=(glow_all and r_sh >= 4))
            elif ch in ("d", "m"):
                buf.put(px, py, FEL, 1 if ch == "d" else (2 if seal_mode == "fire" else 1), glow=False)
            elif ch == "T":
                buf.put(px, py, FEL, bar_idx, glow=glow_all)
            elif ch == "S":
                buf.put(px, py, FEL, scr_idx, glow=glow_all)
            elif ch == "C":
                buf.put(px, py, FEL, sq_idx, glow=glow_all)
            elif ch == "E":
                if eye_col == WHITE:
                    buf.put_raw(px, py, WHITE, glow=True)
                else:
                    buf.put(px, py, FEL, FEL.index(eye_col), glow=glow_all)

    # 6. Tight Diagonal Front-Right Cheek / Jaw Guard + Gleaming Curved Gold Snout Bracket
    #    (Hugs lower-right rim of core tightly while keeping central emitter (46, 23) & seal square 100% clear!)
    jaw = Poly([
        (47.4, 31.2), (55.6, 22.0), (58.2, 23.4), (57.2, 29.8),
        (52.4, 34.2), (47.4, 34.2),
    ])

    def jaw_shade(lx, ly):
        diag = (lx - 47.4) * 0.707 + (ly - 31.2) * 0.707
        if diag < 1.35:
            return 5
        if lx + (ly - 27.0) * 0.8 < 54.8:
            return 3
        return 2

    buf.fill_shape(jaw, JSTONE, jaw_shade, ox=dx, oy=dy, outline=True, lit_outline=True, shadow=(-1, 0))
    gold_nose = Poly([
        (55.4, 19.6), (58.6, 20.4), (59.2, 26.8), (57.2, 30.8),
        (55.2, 29.8), (56.8, 26.0), (56.4, 21.4),
    ])
    _, gn_in = buf.fill_shape(gold_nose, GOLD, lambda lx, ly: 6 if ly < 23.2 else (5 if ly < 27.2 else 3),
                              ox=dx, oy=dy, outline=True, lit_outline=True)
    if (57 + dx, 21 + dy) in gn_in:
        buf.put(57 + dx, 21 + dy, GOLD, 7)

    # Diagonal golden hip collar right under the jaw-to-front-right-knee joint!
    draw_gold_band(buf, (48.4 + dx, 35.2 + dy), (52.4 + dx, 31.4 + dy), 1.45, depth=0)

    # 7. Left Shoulder Armor Block with 5x5 Carved Square Spiral Relief
    shoulder = Poly([
        (28.8, 18.2), (36.8, 18.2), (38.0, 21.0), (38.0, 27.8),
        (29.2, 28.4), (28.2, 23.4),
    ])

    def sh_shade(lx, ly):
        if ly < 20.2:
            return 5
        return 4 if lx < 34.5 else 3

    _, sinner = buf.fill_shape(shoulder, JSTONE, sh_shade, ox=dx, oy=dy, outline=True, shadow=(1, 1))
    stamp_meander(
        buf, 31 + dx, 21 + dy,
        (
            "LLLLL",
            "Lgggg",
            "LgLLL",
            "LgLgL",
            "LgggL",
        ),
        {"L": (JSTONE, 4), "g": (JSTONE, 2)},
        sinner,
    )

    # 8. Bolted Golden L-Bracket below-left of core & Curved Gold Hip Collar on rear flank
    l_bracket = Poly([
        (36.8, 27.6), (41.6, 27.6), (41.6, 33.0), (39.2, 33.0),
        (39.2, 30.0), (36.8, 30.0),
    ])
    _, lb_in = buf.fill_shape(l_bracket, GOLD, lambda lx, ly: 6 if ly < 29.5 else 5, ox=dx, oy=dy, outline=True)
    if (38 + dx, 28 + dy) in lb_in:
        buf.put(38 + dx, 28 + dy, GOLD, 7)

    hip_gold = Poly([
        (18.8, 22.0), (22.2, 22.8), (22.6, 29.8), (18.8, 29.8),
    ])
    buf.fill_shape(hip_gold, GOLD, lambda lx, ly: 6 if ly < 25.5 else 4, ox=dx, oy=dy, outline=True)

    # 9. Chunky Near Dorsal & Flank Jade Crystals in Gleaming Gold Sockets (#4 upper-back, #2 mid-back, #1 lower, #3 shoulder)
    draw_crystal(buf, (24.0, 5.2), (29.6, 15.2), 3.4, dx, dy, boost=crystal_boost, collar=True, collar_w=1.4, shadow=(1, 1))
    draw_crystal(buf, (13.6, 11.4), (24.2, 18.0), 3.0, dx, dy, boost=crystal_boost, collar=True, collar_w=1.3, shadow=(1, 1))
    draw_crystal(buf, (15.8, 19.0), (21.0, 21.6), 2.3, dx, dy, boost=crystal_boost, collar=False, shadow=(1, 1))
    draw_crystal(buf, (22.4, 21.0), (26.4, 24.8), 2.7, dx, dy, boost=crystal_boost, collar=True, collar_w=1.3, shadow=(1, 1))


# ------------------------------------------------------------------------------------------------------------------
# Complete Pose Renderer & 20-Frame Seamless Animation Table
# ------------------------------------------------------------------------------------------------------------------
def render_behemoth_pose(dx=0, dy=0, stance=0, air=False, crystal_boost=0, leg_boost=0, seal_mode="idle", phase=0):
    buf = LayerBuf(CELL_W, CELL_H)

    # Planted foot centers (widen cleanly by integer `stance` in siege mode; tuck slightly when airborne)
    bf_x, bf_y = (20 if air else 19 - stance), (43 if air else 44)
    ff_x, ff_y = (56 if air else 58 + stance), (45 if air else 46)
    bn_x, bn_y = (10 if air else 8 - stance), (46 if air else 47)
    fn_x, fn_y = (37 if air else 38 + stance), (47 if air else 48)

    # Layer 1: Far legs
    draw_far_back_leg(buf, (24.5 + dx, 28.0 + dy), bf_x, bf_y, jade_boost=leg_boost, air=air)
    draw_far_front_leg(buf, (49.8 + dx, 31.0 + dy), ff_x, ff_y, jade_boost=leg_boost, air=air)

    # Layer 2: Compact Armored Hull, Carvings, Dorsal Crystal Cluster & Recessed Glowing Core Seal
    draw_hull_and_core(buf, dx, dy, crystal_boost=crystal_boost, seal_mode=seal_mode, phase=phase)

    # Layer 3: Near legs
    draw_near_back_leg(buf, (19.2 + dx, 24.2 + dy), bn_x, bn_y, jade_boost=leg_boost, air=air)
    draw_near_front_leg(buf, (31.8 + dx, 29.0 + dy), fn_x, fn_y, jade_boost=leg_boost, air=air)

    return buf.to_images()


FRAME_SPECS = (
    # 0..5: Idle (6-frame seamless breath + calm jade resonance)
    ("idle0",  0,  0, 0, False,  0,  0, "idle", 0),
    ("idle1",  0,  0, 0, False,  0,  0, "idle", 1),
    ("idle2",  0,  1, 0, False,  0,  0, "idle", 2),
    ("idle3",  0,  1, 0, False,  0,  0, "idle", 3),
    ("idle4",  0,  1, 0, False,  0,  0, "idle", 4),
    ("idle5",  0,  0, 0, False,  0,  0, "idle", 5),
    # 6: Air (leaping from coin to ground post)
    ("air0",   0, -1, 0, True,   0,  0, "idle", 2),
    # 7..9: Brace (3-frame charge-up into wide anchored siege stance)
    ("brace0", 0,  1, 0, False,  0,  0, "brace", 0),
    ("brace1", 0,  2, 1, False,  1,  1, "brace", 1),
    ("brace2", 0,  2, 1, False,  1,  1, "brace", 2),
    # 10..15: Fire (6-frame seamless sustained heavy laser loop: grounded wide brace + smooth hydraulic recoil absorb)
    ("fire0", -1,  2, 1, False,  1,  1, "fire", 0),
    ("fire1", -1,  2, 1, False,  1,  1, "fire", 1),
    ("fire2",  0,  2, 1, False,  1,  1, "fire", 2),
    ("fire3",  0,  2, 1, False,  1,  1, "fire", 3),
    ("fire4",  0,  2, 1, False,  0,  1, "fire", 4),
    ("fire5",  0,  2, 1, False,  0,  1, "fire", 5),
    # 16..19: Cool / Recharge (4-frame overheat dim, steam-vent recovery & re-ignition back to Idle/Brace)
    ("cool0",  0,  2, 1, False, -1, -1, "cool_dark",  0),
    ("cool1",  0,  1, 1, False, -1,  0, "cool_mid",   1),
    ("cool2",  0,  1, 0, False,  0,  0, "cool_mid",   2),
    ("cool3",  0,  0, 0, False,  0,  0, "cool_ready", 3),
)


# ------------------------------------------------------------------------------------------------------------------
# Dedicated Thicker Core-Centered Jade Behemoth Laser Beam & Core Aperture Flare Sprites
# ------------------------------------------------------------------------------------------------------------------
def build_behemoth_beam():
    """6 seamless frames, 12 x 11 art px -> 24 x 22 game px (Stride 24):
    A thick, continuous siege-grade Fel-jade laser column:
      - Unbroken 3-art-px (6-game-px) white-hot / pale-lime plasma spine down the center (zero beaded gaps!)
      - Traveling 12-px-period helical lime-emerald plasma surges along the inner & outer jade sheaths (2 art px/frame).
    """
    w, h = 12, 11
    frames = []
    for k in range(6):
        p = Pix(w, h)
        shift = k * 2
        for x in range(w):
            wave_top = (x - shift) % 12
            wave_bot = (x - shift + 6) % 12
            surge_t = 1 if wave_top < 5 else (0 if wave_top < 9 else -1)
            surge_b = 1 if wave_bot < 5 else (0 if wave_bot < 9 else -1)

            if wave_top < 7:
                p.put(x, 0, FEL, 3 if wave_top < 3 else 2, lock=True)
            if wave_bot < 7:
                p.put(x, 10, FEL, 3 if wave_bot < 3 else 2, lock=True)

            p.put(x, 1, FEL, 4 + max(0, surge_t), lock=True)
            p.put(x, 9, FEL, 4 + max(0, surge_b), lock=True)

            p.put(x, 2, FEL, 5 + max(0, surge_t), lock=True)
            p.put(x, 8, FEL, 5 + max(0, surge_b), lock=True)

            p.put(x, 3, FEL, 6 + (1 if wave_top in (1, 2) else 0), lock=True)
            p.put(x, 7, FEL, 6 + (1 if wave_bot in (1, 2) else 0), lock=True)

            p.put(x, 4, FEL, 7, lock=True)
            p.put(x, 6, FEL, 7, lock=True)
            p.put(x, 5, (WHITE,), 0, lock=True)
        frames.append(p.image())
    return frames


def build_behemoth_spark():
    """6 frames, 19 x 19 art px -> 38 x 38 game px (Stride 40):
      Frames 0..3: Pulsing octagonal core-aperture discharge & impact star (sits dead-center on the 15x15 core face!).
      Frames 4..5: Concentrating jade charge-up focal orbs shown at the core center during the 18-tick Brace wind-up!
    """
    size, c = 19, 9
    frames = []
    configs = (
        (3.1, 7, 4),
        (2.8, 6, 5),
        (3.3, 8, 4),
        (2.9, 6, 5),
    )
    for rad, cardinal_len, diag_len in configs:
        im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        px = im.load()
        for y in range(size):
            for x in range(size):
                dx, dy = abs(x - c), abs(y - c)
                d = math.hypot(dx, dy)
                col = None
                if d <= 1.2:
                    col = WHITE
                elif d <= 2.1:
                    col = FEL[7]
                elif d <= rad:
                    col = FEL[5] if d <= rad - 0.7 else FEL[3]
                if dx == 0 and dy <= cardinal_len:
                    s_col = WHITE if dy <= 1 else (FEL[7] if dy <= 3 else (FEL[5] if dy <= 5 else FEL[3]))
                    col = WHITE if col == WHITE else s_col
                elif dy == 0 and dx <= cardinal_len:
                    s_col = WHITE if dx <= 1 else (FEL[7] if dx <= 3 else (FEL[5] if dx <= 5 else FEL[3]))
                    col = WHITE if col == WHITE else s_col
                elif dx == dy and 2 <= dx <= diag_len:
                    if col is None or col == FEL[3]:
                        col = FEL[5] if dx <= 3 else FEL[3]
                if col is not None:
                    px[x, y] = col + (255,)
        frames.append(im)

    for stage in (0, 1):
        im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        px = im.load()
        r_core = 1.6 if stage == 0 else 2.8
        r_ring = 5.4 if stage == 0 else 4.0
        for y in range(size):
            for x in range(size):
                dx, dy = abs(x - c), abs(y - c)
                d = math.hypot(dx, dy)
                if d <= r_core:
                    col = WHITE if (stage == 1 and d <= 1.2) else (FEL[7] if d <= 1.6 else FEL[6])
                    px[x, y] = col + (255,)
                elif abs(d - r_ring) <= 0.65 and ((x + y + stage) % 2 == 0):
                    px[x, y] = FEL[5 if stage == 1 else 4] + (255,)
                elif stage == 1 and ((dx == 0 and dy <= 5) or (dy == 0 and dx <= 5)):
                    px[x, y] = FEL[6 if max(dx, dy) <= 3 else 4] + (255,)
        frames.append(im)

    return frames


# ------------------------------------------------------------------------------------------------------------------
# Export Sheets, RigData.cs, and High-Zoom Verification Sheet
# ------------------------------------------------------------------------------------------------------------------
def build_all_frames():
    cells, glows = [], []
    for (_, dx, dy, stance, air, c_boost, l_boost, seal_mode, phase) in FRAME_SPECS:
        body, glow = render_behemoth_pose(
            dx=dx, dy=dy, stance=stance, air=air,
            crystal_boost=c_boost, leg_boost=l_boost,
            seal_mode=seal_mode, phase=phase,
        )
        cells.append(body)
        glows.append(glow)
    return cells, glows


def write_rig():
    cw2, ch2 = CELL_W * 2, CELL_H * 2
    stride2 = ch2 + 2
    core_x = (2 * BASE_CORE_X + 1) - CELL_W
    core_y = (2 * BASE_CORE_Y + 1) - ch2
    core_dx = [spec[1] * 2 for spec in FRAME_SPECS]
    core_dy = [spec[2] * 2 for spec in FRAME_SPECS]

    lines = [
        "// <auto-generated> by art/research/make_jade_behemoth_art.py: do not edit by hand.",
        "namespace Cogpunk.Content.Research.Summons",
        "{",
        "\t/// <summary>The Jade Behemoth's sheet (JadeBehemoth.png, its glow JadeBehemoth_Glow.png) and dedicated core beam",
        "\t/// sheets (JadeBehemothBeam.png, JadeBehemothSpark.png): frames stacked with a 2 px gap, game px (2x art); facing",
        "\t/// right; ground line at the cell's bottom; the core emitter's exact pixel centre from bottom-middle plus per-frame",
        "\t/// offsets (CoreDX, CoreDY).</summary>",
        "\tinternal static class JadeBehemothRigData",
        "\t{",
        f"\t\tpublic const int CellWidth = {cw2}, CellHeight = {ch2}, Stride = {stride2}, Frames = {len(FRAME_SPECS)};",
        f"\t\tpublic const int OriginX = {ORIGIN_X * 2}, OriginY = {ORIGIN_Y * 2};",
        f"\t\tpublic const float CoreX = {core_x}f, CoreY = {core_y}f;",
        "\t\tpublic static readonly sbyte[] CoreDX = { " + ", ".join(str(v) for v in core_dx) + " };",
        "\t\tpublic static readonly byte[] Drop = { " + ", ".join(str(max(0, v)) for v in core_dy) + " };",
        "\t\tpublic static readonly sbyte[] CoreDY = { " + ", ".join(str(v) for v in core_dy) + " };",
        "\t\tpublic const int Idle = 0, IdleFrames = 6;",
        "\t\tpublic const int Air = 6, AirFrames = 1;",
        "\t\tpublic const int Brace0 = 7, BraceFrames = 3;",
        "\t\tpublic const int Fire = 10, FireFrames = 6;",
        "\t\tpublic const int Cool = 16, CoolFrames = 4;",
        "\t\t// Legacy aliases kept for tools/sims compatibility",
        "\t\tpublic const int Stand = Idle, Settle = Idle + 2, Brace = Brace0 + 2, BraceUp = Fire;",
        "\t\tpublic const int BeamSegmentLength = 24, BeamHeight = 22, BeamFrames = 6, BeamStride = 24, BeamFrameTicks = 2;",
        "\t\tpublic const int SparkSize = 38, SparkFrames = 4, SparkCharge0 = 4, SparkStride = 40, SparkFrameTicks = 3;",
        "\t}",
        "}",
        "",
    ]
    with open(os.path.join(ROOT, RIG_PATH), "w", encoding="utf-8", newline="\r\n") as f:
        f.write("\n".join(lines))
    print("wrote", RIG_PATH)


def export_all():
    cells, glows = build_all_frames()
    export(sheet(cells, pad=1), OUT_DIR + "JadeBehemoth.png")
    export(sheet(glows, pad=1), OUT_DIR + "JadeBehemoth_Glow.png")
    export(sheet(build_behemoth_beam(), pad=1), OUT_DIR + "JadeBehemothBeam.png")
    export(sheet(build_behemoth_spark(), pad=1), OUT_DIR + "JadeBehemothSpark.png")
    write_rig()


def preview_sheet(path):
    cells, glows = build_all_frames()
    z = 4
    cw, ch = CELL_W * z, CELL_H * z
    cols = 6
    rows = math.ceil(len(cells) / cols)
    out = Image.new("RGBA", (cols * (cw + 8) + 8, rows * (ch * 2 + 20) + 12), (24, 26, 34, 255))
    for k, (c, g) in enumerate(zip(cells, glows)):
        col, row = k % cols, k // cols
        x0 = 8 + col * (cw + 8)
        y0 = 8 + row * (ch * 2 + 20)
        big = c.resize((cw, ch), Image.NEAREST)
        dark = Image.new("RGBA", (cw, ch), (38, 40, 52, 255))
        dark.alpha_composite(big)
        light = Image.new("RGBA", (cw, ch), (202, 212, 226, 255))
        light.alpha_composite(big)
        out.alpha_composite(dark, (x0, y0))
        out.alpha_composite(light, (x0, y0 + ch + 4))
    out.save(path)
    print("wrote preview", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    args = ap.parse_args()
    if args.preview:
        preview_sheet(args.preview)
    else:
        export_all()
