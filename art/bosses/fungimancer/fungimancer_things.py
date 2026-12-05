"""The Fungimancer's small things (D4): its spore bolt, the mushroom that bursts out of the ground, the tongue's tip,
the treasure bag, and the redesigned Rainbow Mushroom (summon item and world tile)."""
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "trashtr0m"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "oldbrasstown"))
from rig import RAMP, Xf, Ellipse, Capsule, Poly, Canvas, dome  # noqa: E402
from westbots import finish  # noqa: E402
from make_trashtr0m_art import to_image  # noqa: E402

CA, SA, K, EM, DN, AE, SM, IV = (RAMP[k] for k in ("cactus", "sage", "crimson", "ember", "denim", "aether", "steam", "ivory"))
GI, FEL, EMR, AM, PL, LE = (RAMP[k] for k in ("gilt", "fel", "emerald", "amethyst", "plum", "leather"))
CYAN = (67, 221, 248)
TEAL_MID = (12, 176, 161)
TEAL_DARK = (5, 32, 51)


# --- projectiles and things ------------------------------------------------------------------------------------------------
def spore_bolt():
    """A spore of violet light: a round glow (aether) round a bright core, sparkles turning round it, 4 frames, 9 px."""
    out = Image.new("RGBA", (9, 4 * 10 - 1), (0, 0, 0, 0))
    for k in range(4):
        px = {}
        for y in range(9):
            for x in range(9):
                d = math.hypot(x - 4, y - 4)
                if d <= 3.3:
                    px[(x, y)] = AE[3] if d < 1.2 else AE[2] if d < 2.4 else AE[1]
        a = k * math.pi / 2
        for (r, off) in ((4.2, 0.0), (4.2, math.pi)):
            q = (int(round(4 + r * math.cos(a + off))), int(round(4 + r * math.sin(a + off))))
            if 0 <= q[0] < 9 and 0 <= q[1] < 9:
                px[q] = DN[5]
        px[(3, 3)] = SM[3]
        for (x, y), c in px.items():
            out.putpixel((x, y + k * 10), c + (255,))
    return out


def shroom_spike():
    """A glowing mushroom bursting up out of the ground, 4 frames of 14 x 18: a bump, the stalk rising, the cap open, the cap
    with spores (it lingers that way while it hurts)."""
    out = Image.new("RGBA", (14, 4 * 19 - 1), (0, 0, 0, 0))
    for k in range(4):
        cv = Canvas()
        rise = (3.0, 8.0, 12.0, 12.0)[k]
        base = 17.5
        cv.part(Xf(), Capsule((7.0, base), (7.0, base - rise), 2.2, 1.8), "steam", lambda i: 2 if i.lx < 6.8 else 1, rust=0.0)
        if k >= 1:
            cap_w = (3.5, 6.4, 6.6)[k - 1]
            cy = base - rise - 1.0
            cv.part(Xf(), Ellipse(7.0, cy + 1.0, cap_w, 4.4 if k > 1 else 2.6) - Poly([(0.0, cy + 1.2), (14.0, cy + 1.2), (14.0, 20.0), (0.0, 20.0)]),
                    "denim", dome(5.0, cy - 2.5, 7.0, lo=2, hi=5, fixed=True), rust=0.0)
            cv.part(Xf(), Ellipse(7.0, cy + 1.0, cap_w - 0.6, 0.9), "aether", lambda i: 2, rust=0.0, outline=False)
            if k >= 2:
                for (x, y) in ((5, int(cy - 1)), (9, int(cy))):
                    cv.put(x, y, SM[3])
            if k == 3:
                for (x, y) in ((2, int(cy - 4)), (11, int(cy - 3)), (7, int(cy - 5))):
                    cv.put(x, y, AE[3])
        finish(cv)
        for (x, y), c in cv.px.items():
            if 0 <= x < 14 and 0 <= y < 18:
                out.putpixel((x, y + k * 19), c + (255,))
    return out


def tongue_tip():
    cv = Canvas()
    cv.part(Xf(), Ellipse(3.5, 3.5, 3.2, 2.8), "crimson", dome(2.6, 2.4, 3.6, lo=3, hi=5, fixed=True), rust=0.0)
    finish(cv)
    return to_image(cv.px, 0, 0, 7, 7)


def bag():
    """The treasure bag: a blue cloth sack tied with a violet cord, a glowing mushroom stitched on it."""
    cv = Canvas()
    cv.part(Xf(), Ellipse(8.0, 10.0, 6.5, 5.6), "denim", dome(6.0, 8.0, 8.0, lo=2, hi=4, fixed=True), rust=0.0)
    cv.part(Xf(), Poly([(5.0, 3.0), (11.0, 3.0), (9.6, 5.6), (6.4, 5.6)]), "denim", lambda i: 3, rust=0.0)
    for x in range(6, 11):
        cv.put(x, 5, AE[2] if x % 2 else AE[3])
    cv.part(Xf(), Ellipse(8.0, 9.6, 2.6, 1.6), "steam", lambda i: 3 if i.lx < 8.0 else 2, rust=0.0, outline=False)
    cv.put(8, 11, SM[1])
    cv.put(8, 12, SM[1])
    finish(cv)
    return to_image(cv.px, 0, 0, 16, 16)


# Spectral bands from crown to rim: (lit, mid, shade, ramp-0 selective outline)
PRISM_BANDS = (
    (K[5], K[4], K[3], K[0]),
    (EM[3], EM[2], EM[1], K[0]),
    (GI[8], GI[7], GI[5], RAMP["brass"][0]),
    (FEL[6], FEL[5], FEL[3], EMR[0]),
    (CYAN, TEAL_MID, EMR[3], TEAL_DARK),
    (AE[3], AE[2], AE[1], AE[0]),
    (AM[5], AM[4], AM[3], PL[0]),
)


def summon_item():
    """Redesigned Rainbow Mushroom summon item (14 x 14 at 1x -> 28 x 28 at 2x):
    An organic curved bell-parasol toadstool with a crown-to-rim prismatic spectrum, top-left spherical shading,
    glowing pale spore spots, shadowed violet gill pleats under an arched rim, a curved ivory stem with annulus ring,
    and soft band-matched ramp-0 selective outlines (zero harsh black outline)."""
    w, h = 14, 14
    px = {}
    owner = {}

    # 1. Curved ivory stalk with gentle S-taper and bulbous base (y = 7..12)
    stalk_spans = {
        7: (6, 7),
        8: (5, 8),   # annulus ring skirt right under the gills
        9: (6, 7),
        10: (6, 8),
        11: (5, 8),
        12: (5, 8),
    }
    for y, (x0, x1) in stalk_spans.items():
        for x in range(x0, x1 + 1):
            u = (x - (x0 + x1) * 0.5) / max(1.0, (x1 - x0) * 0.5 + 0.2)
            if y == 8:
                c = IV[5] if x <= 6 else IV[3]
            elif y == 9:
                c = IV[3] if x == 6 else IV[2]
            else:
                c = IV[5] if u < -0.25 else IV[4] if u < 0.35 else IV[3]
            px[(x, y)] = c
            owner[(x, y)] = LE[0]

    # 2. Arched gill underside cavity at y = 7..8 before cap overhangs
    for x in range(3, 11):
        y_gill = 7 if 4 <= x <= 9 else 8
        px[(x, y_gill)] = AM[1] if x % 2 == 0 else PL[1]
        owner[(x, y_gill)] = PL[0]

    # 3. Bell-parasol cap silhouette (y = 1..8, flared scalloped eaves at y = 6..8, arched center at y = 6)
    cap_spans = {
        1: (5, 8),
        2: (3, 10),
        3: (2, 11),
        4: (1, 12),
        5: (1, 12),
        6: (1, 12),
    }
    cap_pts = set()
    for y, (x0, x1) in cap_spans.items():
        for x in range(x0, x1 + 1):
            cap_pts.add((x, y))
    # Flared drooping side eaves (arching over the gills in the middle)
    for x in (1, 2, 3, 10, 11, 12):
        cap_pts.add((x, 7))
    for x in (2, 11):
        cap_pts.add((x, 8))

    for (x, y) in cap_pts:
        # Smooth dome spectrum flowing from upper-left crown down toward the flared rim
        nx = (x - 6.5) / 6.2
        ny = (y - 1.2) / 6.6
        prog = min(0.999, max(0.0, ny * 0.78 + abs(nx) * 0.26 + nx * 0.08))
        b_idx = min(len(PRISM_BANDS) - 1, int(prog * len(PRISM_BANDS)))
        lit_c, mid_c, shd_c, out_c = PRISM_BANDS[b_idx]
        light = -(nx * 0.68 + (ny - 0.35) * 0.62)
        c = lit_c if light > 0.22 else mid_c if light > -0.22 else shd_c
        px[(x, y)] = c
        owner[(x, y)] = out_c

    # Luminous spore spots & crown specular glint on the cap
    for (sx, sy, sc) in ((4, 2, SM[3]), (5, 2, IV[5]), (3, 4, SM[3]), (8, 3, SM[3]), (10, 5, IV[5]), (6, 5, SM[3])):
        if (sx, sy) in cap_pts:
            px[(sx, sy)] = sc

    # 4. Band-matched selective outline around the silhouette (1 px inside 14x14 bounds)
    solid = set(px.keys())
    for (x, y) in list(solid):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            qx, qy = x + dx, y + dy
            if (qx, qy) not in solid and 0 <= qx < w and 0 <= qy < h:
                # Top-left lit cap edge uses a softer deep tone rather than harsh dark
                px[(qx, qy)] = owner[(x, y)]

    return to_image(px, 0, 0, w, h)


def _mini_rainbow_shroom(variant):
    """One 8 x 8 (1x -> 16 x 16 game px) world-tile rainbow mushroom with curved rainbow cap & selective outline."""
    px = {}
    owner = {}
    if variant == 0:
        # Balanced bell mushroom
        stalk = [(3, 5), (4, 5), (3, 6), (4, 6), (3, 7), (4, 7)]
        cap = [(2, 1), (3, 1), (4, 1), (5, 1),
               (1, 2), (2, 2), (3, 2), (4, 2), (5, 2), (6, 2),
               (1, 3), (2, 3), (3, 3), (4, 3), (5, 3), (6, 3),
               (1, 4), (2, 4), (5, 4), (6, 4)]
        gills = [(3, 4), (4, 4)]
        glint = (2, 2)
    elif variant == 1:
        # Tall slender mushroom
        stalk = [(3, 4), (4, 4), (3, 5), (4, 5), (3, 6), (4, 6), (3, 7), (4, 7)]
        cap = [(3, 0), (4, 0),
               (2, 1), (3, 1), (4, 1), (5, 1),
               (1, 2), (2, 2), (3, 2), (4, 2), (5, 2), (6, 2),
               (1, 3), (2, 3), (5, 3), (6, 3)]
        gills = [(3, 3), (4, 3)]
        glint = (3, 1)
    else:
        # Wide low parasol mushroom
        stalk = [(3, 6), (4, 6), (3, 7), (4, 7)]
        cap = [(2, 2), (3, 2), (4, 2), (5, 2),
               (1, 3), (2, 3), (3, 3), (4, 3), (5, 3), (6, 3),
               (0, 4), (1, 4), (2, 4), (3, 4), (4, 4), (5, 4), (6, 4), (7, 4),
               (0, 5), (1, 5), (6, 5), (7, 5)]
        gills = [(2, 5), (3, 5), (4, 5), (5, 5)]
        glint = (2, 3)

    for (x, y) in stalk:
        px[(x, y)] = IV[5] if x == 3 else IV[3]
        owner[(x, y)] = LE[0]
    for (x, y) in gills:
        px[(x, y)] = AM[1] if x % 2 == 0 else PL[0]
        owner[(x, y)] = PL[0]
    min_y = min(y for _, y in cap)
    max_y = max(y for _, y in cap)
    span_y = max(1.0, max_y - min_y + 0.6)
    for (x, y) in cap:
        prog = min(0.999, max(0.0, (y - min_y) / span_y * 0.8 + abs(x - 3.5) / 4.2 * 0.25))
        b_idx = min(len(PRISM_BANDS) - 1, int(prog * len(PRISM_BANDS)))
        lit_c, mid_c, shd_c, out_c = PRISM_BANDS[b_idx]
        px[(x, y)] = lit_c if x <= 3 else mid_c if x <= 5 else shd_c
        owner[(x, y)] = out_c
    px[glint] = SM[3]

    solid = set(px.keys())
    for (x, y) in list(solid):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            qx, qy = x + dx, y + dy
            if (qx, qy) not in solid and 0 <= qx < 8 and 0 <= qy < 8:
                px[(qx, qy)] = owner[(x, y)]
    return px


def tile_sheet():
    """Three rainbow mushrooms (1 x 1 tile each, 8 x 8 at 1x, 9 px apart: 18 at 2x) of different heights."""
    out = Image.new("RGBA", (27, 9), (0, 0, 0, 0))
    for k in range(3):
        px = _mini_rainbow_shroom(k)
        for (x, y), c in px.items():
            if 0 <= x < 8 and 0 <= y < 8:
                out.putpixel((x + k * 9, y), c + (255,))
    return out
