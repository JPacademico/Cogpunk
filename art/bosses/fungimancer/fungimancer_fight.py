"""The Fungimancer's fight things (D4). Called by make_fungimancer_art.export_all;
run alone for a preview:

    python -P art/bosses/fungimancer/fungimancer_fight.py PREVIEW.png

Outputs under Content/Bosses/Fungimancer/:
    Projectiles/RainbowSpore.png      6 frames of 8 x 8: a pale core in a turning ring of the rainbow
    Projectiles/PolymorphBolt.png     4 frames of 12 x 12: a pink bubble with a turning swirl
    Projectiles/MushroomMissile.png   16 headings of 16 x 16 (sculpted; never rotated at runtime, D4 rule 14)
    NPCs/FloatyMushroom.png (+_Glow)  3 frames of 12 x 12: leaning left, upright, leaning right
    NPCs/OrbitMushroom.png (+_Glow)   4 frames of 16 x 16: a pulse, then swelling to hatch
    NPCs/ChannelMushroom.png (+_Glow) 6 growth stages of 42 x 36 (the redesigned Rainbow Mushroom, grown)
    Polymorph/Polymorphed.png, Polymorph/ShellShocked.png   the debuff icons (16 x 16)
"""
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "trashtr0m"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "templates"))
sys.path.insert(0, HERE)
from rig import RAMP  # noqa: E402
from sculpt import Frame, Ell, Tube, Part, render  # noqa: E402
from make_trashtr0m_art import export  # noqa: E402

K, EM, AE, SM, IV, AM, GI, FEL, EMR, PL, LE, BR = (
    RAMP[k] for k in ("crimson", "ember", "aether", "steam", "ivory", "amethyst", "gilt", "fel", "emerald", "plum", "leather", "brass")
)
CYAN = (67, 221, 248)
SPECTRUM = (K[4], EM[2], EM[3], FEL[6], EMR[4], CYAN, AE[2], AM[4])
CAP = ((5, 32, 51), (10, 47, 71), (6, 67, 88), (8, 100, 114), (11, 135, 137), (12, 176, 161), CYAN)
DARK = (8, 4, 6)


def img(px, w, h):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for (x, y), c in px.items():
        if 0 <= x < w and 0 <= y < h:
            im.putpixel((x, y), tuple(c) + (255,))
    return im


def stack(frames, w, h):
    out = Image.new("RGBA", (w, (h + 1) * len(frames)), (0, 0, 0, 0))
    for k, im in enumerate(frames):
        out.alpha_composite(im, (0, k * (h + 1)))
    return out


def outline(px, edge_colour):
    edge = {}
    for (x, y) in px:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if q not in px:
                edge[q] = edge_colour
    edge.update(px)
    return edge


def sel_outline(px, owner, w, h):
    edge = {}
    for (x, y) in px:
        out_c = owner.get((x, y), PL[0])
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if q not in px and 0 <= q[0] < w and 0 <= q[1] < h:
                edge[q] = out_c
    edge.update(px)
    return edge


def rainbow_spore():
    """Prismatic spore bolt: luminous white-steam core inside a turning 8-hue rainbow ring with soft amethyst selout."""
    frames = []
    for k in range(6):
        px = {}
        for y in range(8):
            for x in range(8):
                dx, dy = x + 0.5 - 4.0, y + 0.5 - 4.0
                d = math.hypot(dx, dy)
                if d > 3.3:
                    continue
                if d < 1.55:
                    px[(x, y)] = SM[3] if (x, y) == (3, 3) else IV[5]
                else:
                    a = (math.atan2(dy, dx) / (2 * math.pi)) % 1.0
                    px[(x, y)] = SPECTRUM[(int(a * 8) + k) % 8]
        frames.append(img(outline(px, AM[1]), 8, 8))
    return stack(frames, 8, 8)


def polymorph_bolt():
    frames = []
    for k in range(4):
        px = {}
        for y in range(12):
            for x in range(12):
                dx, dy = x + 0.5 - 6.0, y + 0.5 - 6.0
                d = math.hypot(dx, dy)
                if d > 4.75:
                    continue
                lit = -(dx + dy) / 6.0
                a = math.atan2(dy, dx) + k * math.pi / 2
                swirl = (math.sin(a * 2 + d * 1.3) > 0.55) and d > 1.2
                i = 4 + (1 if lit > 0.35 else 0) - (1 if lit < -0.35 else 0) - (1 if swirl else 0)
                px[(x, y)] = AM[max(2, min(5, i))]
        px[(4, 3)] = SM[3]
        px[(3, 4)] = AM[5]
        frames.append(img(outline(px, AM[1]), 12, 12))
    return stack(frames, 12, 12)


MISSILE_HEADINGS, MISSILE_CELL = 16, 16


def mushroom_missile():
    out = Image.new("RGBA", (MISSILE_HEADINGS * (MISSILE_CELL + 1), MISSILE_CELL), (0, 0, 0, 0))
    for k in range(MISSILE_HEADINGS):
        angle = k * 2 * math.pi / MISSILE_HEADINGS
        mirror = math.cos(angle) < -1e-6 or (abs(math.cos(angle)) <= 1e-6 and math.sin(angle) < 0)
        s = -1.0 if mirror else 1.0
        f = Frame(0.0, 0.0, angle)
        spots = ((2.2, -1.8 * s, 0.8, 0.7, 2), (1.0, 1.6 * s, 0.7, 0.6, 2), (3.2, 0.6 * s, 0.6, 0.6, 2))
        parts = [Part("stalk", Tube([(-1.0, 0.0), (-5.8, 0.4 * s)], [1.6, 1.1]), IV, 0, f, lo=2, hi=5),
                 Part("cap", Ell(1.6, 0.0, 3.2, 4.6), AM, 1, f, lo=1, hi=5, spots=spots)]
        px, _, _ = render(parts, MISSILE_CELL, MISSILE_CELL, MISSILE_CELL / 2.0, MISSILE_CELL / 2.0)
        out.alpha_composite(img(px, MISSILE_CELL, MISSILE_CELL), (k * (MISSILE_CELL + 1), 0))
    return out


def floaty_mushroom():
    frames, glows = [], []
    for lean in (-1, 0, 1):
        px, glow = {}, {}
        cx, top = 6.0 + lean * 0.6, 2.0
        for y in range(12):
            for x in range(12):
                dx, dy = (x + 0.5 - cx) / 4.6, (y + 0.5 - (top + 2.6)) / 3.0
                if dy <= 0.25 and dx * dx + dy * dy <= 1.0:
                    lit = -(dx * 0.7 + dy * 0.7)
                    i = 4 + (1 if lit > 0.45 else 0) + (1 if lit > 0.85 else 0) - (1 if lit < -0.2 else 0)
                    px[(x, y)] = CAP[max(2, min(6, i))]
                    if i >= 5:
                        glow[(x, y)] = CAP[min(6, i)]
        for y in range(5, 10):
            x = int(round(6.0 - lean * 0.35 * (y - 5) - 0.5))
            px[(x, y)] = IV[4] if y < 9 else IV[3]
            px[(x + 1, y)] = IV[3] if y < 9 else IV[2]
        g = (int(cx) - 2, 3)
        px[g] = SM[3]
        glow[g] = SM[3]
        frames.append(img(outline(px, CAP[0]), 12, 12))
        glows.append(img(glow, 12, 12))
    return stack(frames, 12, 12), stack(glows, 12, 12)


def orbit_mushroom():
    frames, glows = [], []
    for k in range(4):
        swell = (0.0, 0.0, 0.5, 1.0)[k]
        bump = 1 if k == 1 else 0
        px, glow = {}, {}
        cx, cy = 8.0, 7.6 - bump * 0.5
        rx, ry = 6.2 + swell * 1.2, 4.4 + swell * 0.9 + bump * 0.3
        for y in range(16):
            for x in range(16):
                dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                if dy <= 0.3 and dx * dx + dy * dy <= 1.0:
                    lit = -(dx * 0.7 + dy * 0.7)
                    i = 3 + (1 if lit > 0.35 else 0) + (1 if lit > 0.8 else 0) - (1 if lit < -0.25 else 0)
                    px[(x, y)] = K[max(1, min(5, i))]
        for (sx, sy) in ((5, 5), (9, 4), (11, 7), (7, 8), (4, 8)):
            q = (sx, sy - bump)
            if q in px:
                px[q] = IV[5]
                glow[q] = IV[5]
        for y in range(int(cy + ry * 0.3) + 1, 15):
            px[(7, y)] = IV[4]
            px[(8, y)] = IV[3]
            if y == 14:
                px[(6, y)] = IV[3]
                px[(9, y)] = IV[2]
        frames.append(img(outline(px, K[0]), 16, 16))
        glows.append(img(glow, 16, 16))
    return stack(frames, 16, 16), stack(glows, 16, 16)


CHANNEL_STAGES, CHANNEL_W, CHANNEL_H = 6, 42, 36
# 7 prismatic bands flowing from the crown down to the scalloped rim: (lit, mid, shade, ramp-0 selective outline)
PRISM_BANDS = (
    (K[5], K[4], K[3], K[0]),
    (EM[3], EM[2], EM[1], K[0]),
    (GI[8], GI[7], GI[5], BR[0]),
    (FEL[6], FEL[5], FEL[3], EMR[0]),
    (CYAN, CAP[5], EMR[3], CAP[0]),
    (AE[3], AE[2], AE[1], AE[0]),
    (AM[5], AM[4], AM[2], PL[0]),
)


def channel_mushroom():
    """Redesigned growing Rainbow Mushroom (attack version, 6 stages of 42 x 36 at 1x -> 84 x 72 at 2x):
    - Organic bell-parasol cap with gently scalloped eaves curving down at the sides and arching up across the center
    - Crown-to-rim prismatic rainbow bands (crimson crown through gold/emerald/cyan to violet rim) with 3-tone spherical lighting
    - Perspective underside cavity showing radial shadowed gill lamellae
    - Sculpted curved ivory stalk with ruffled annulus skirt and bulbous mycelial foot
    - Luminous spore clusters and band-matched ramp-0 selective outlines (zero harsh dark box)."""
    frames, glows = [], []
    for k in range(CHANNEL_STAGES):
        t = (k + 1) / CHANNEL_STAGES
        cx, base = CHANNEL_W / 2.0, CHANNEL_H - 2.0
        rx = 4.6 + 14.2 * t
        ry = 3.8 + 10.2 * t
        stalk_h = 3.0 + 11.5 * t
        stalk_r = 1.2 + 2.1 * t
        # Center of the cap dome sits high enough for a lush bell curve + arched gill cavity underneath
        dome_cy = base - stalk_h - ry * 0.08
        crown_y = dome_cy - ry

        px, glow, owner = {}, {}, {}

        # 1. Curved, tapered ivory stalk with bulbous foot and ruffled annulus skirt
        stalk_top = dome_cy + ry * 0.02
        for y in range(int(stalk_top), int(base) + 1):
            v = (y - stalk_top) / max(1.0, base - stalk_top)
            # Gentle organic S-bend + flared bulbous base
            bend = math.sin(v * math.pi) * (0.65 * t)
            flare = 1.0 + 0.42 * (max(0.0, v - 0.55) / 0.45) ** 2 - 0.12 * math.sin(v * math.pi)
            r_here = stalk_r * flare
            scx = cx - bend
            for x in range(CHANNEL_W):
                dx = x + 0.5 - scx
                if abs(dx) <= r_here:
                    u = dx / max(0.2, r_here)
                    # Shadow directly beneath the cap/gills
                    under_shadow = v < 0.22
                    if under_shadow:
                        col = IV[3] if u < -0.2 else IV[2] if u < 0.35 else IV[1]
                    else:
                        col = IV[5] if u < -0.32 else IV[4] if u < 0.22 else IV[3] if u < 0.68 else IV[2]
                    px[(x, y)] = col
                    owner[(x, y)] = LE[0]

        # Ruffled annulus ring / skirt a third down the stalk on stages >= 2
        if k >= 1:
            skirt_y = int(round(stalk_top + (base - stalk_top) * 0.30))
            skirt_r = stalk_r * 1.48 + 0.4
            scx = cx - math.sin(0.30 * math.pi) * (0.65 * t)
            for x in range(int(scx - skirt_r), int(scx + skirt_r) + 1):
                if 0 <= x < CHANNEL_W:
                    u = (x + 0.5 - scx) / max(0.5, skirt_r)
                    if abs(u) <= 1.0:
                        drop = 1 if math.cos(u * math.pi * 2.5) > 0.2 else 0
                        px[(x, skirt_y + drop)] = IV[5] if u < -0.2 else IV[4] if u < 0.35 else IV[3]
                        owner[(x, skirt_y + drop)] = LE[0]
                        if (x, skirt_y + drop + 1) in px:
                            px[(x, skirt_y + drop + 1)] = IV[2]

        # 2. Perspective gill cavity underneath the arched cap rim
        gill_rx = rx * 0.88
        gill_cy = dome_cy + ry * 0.14
        gill_ry = max(1.3, ry * 0.22)
        for y in range(CHANNEL_H):
            for x in range(CHANNEL_W):
                gx = (x + 0.5 - cx) / max(0.5, gill_rx)
                gy = (y + 0.5 - gill_cy) / gill_ry
                if abs(gx) <= 1.0 and -0.5 <= gy <= 1.0 and gx * gx + gy * gy <= 1.0:
                    # Radial gill pleats fanning from the stalk outward
                    pleat = int(round(abs(gx) * (5 + 5 * t))) % 2 == 0
                    if abs(gx) < 0.18:
                        col = IV[3] if gx < 0 else IV[2]
                    elif pleat:
                        col = AM[2] if gx < -0.1 else PL[2]
                    else:
                        col = PL[1] if gx < 0 else PL[0]
                    px[(x, y)] = col
                    owner[(x, y)] = PL[0]

        # 3. Sculpted bell-parasol rainbow cap (scalloped eaves drooping at sides, arched center revealing gills)
        cap_pts = set()
        for y in range(CHANNEL_H):
            for x in range(CHANNEL_W):
                dx = (x + 0.5 - cx) / rx
                if abs(dx) > 1.04:
                    continue
                # Bell profile: slightly pinched above rim then flaring out into wavy scalloped eaves
                dy = (y + 0.5 - dome_cy) / ry
                # Upper dome boundary (smooth rounded bell)
                bell_w = 1.0 + 0.06 * max(0.0, dy + 0.25)
                dx_b = dx / bell_w
                if dy < 0.0:
                    if dx_b * dx_b + dy * dy > 1.0:
                        continue
                else:
                    if abs(dx_b) > 1.0:
                        continue
                # Lower rim: arches up in center (dy ~ 0.04) and droops at the flared sides (dy ~ 0.24) with gentle scallops
                scallop = 0.035 * math.cos(dx * math.pi * (3.5 if k >= 3 else 2.5)) if k >= 1 else 0.0
                rim_dy = 0.03 + 0.22 * (dx * dx) + scallop
                if dy > rim_dy:
                    continue

                cap_pts.add((x, y))
                # Crown-to-rim dome progression so all 7 rainbow hues flow naturally over the curved cap!
                dome_h = max(1.0, (dome_cy + rim_dy * ry) - crown_y)
                v_cap = (y + 0.5 - crown_y) / dome_h
                prog = min(0.999, max(0.0, v_cap * 0.78 + abs(dx) * 0.22 + dx * 0.05))
                b_idx = min(len(PRISM_BANDS) - 1, int(prog * len(PRISM_BANDS)))
                lit_c, mid_c, shd_c, out_c = PRISM_BANDS[b_idx]

                # Spherical top-left illumination with subtle dithered band cushion
                light = -(dx * 0.68 + (dy - 0.15) * 0.62)
                if light > 0.24 or (light > 0.14 and (x + y) % 2 == 0):
                    col = lit_c
                elif light > -0.22 or (light > -0.32 and (x + y) % 2 == 0):
                    col = mid_c
                else:
                    col = shd_c
                px[(x, y)] = col
                owner[(x, y)] = out_c
                # Glow sheet preserves 3D readability: full bright on lit/mid, slightly deeper on far right shadow
                glow[(x, y)] = lit_c if light > 0.28 else mid_c if light > -0.26 else shd_c

        # 4. Luminous bioluminescent spore clusters & crown highlight across the cap
        spore_anchors = (
            (-0.36, -0.56, 2 if k >= 3 else 1),
            (0.14, -0.74, 1),
            (0.46, -0.44, 2 if k >= 4 else 1),
            (-0.66, -0.14, 1),
            (-0.08, -0.26, 2 if k >= 2 else 1),
            (0.68, -0.06, 1),
            (-0.42, 0.02, 1),
            (0.32, -0.12, 1),
        )
        if k >= 1:
            for idx_s, (sx, sy, sz) in enumerate(spore_anchors[: 3 + k]):
                qx, qy = int(round(cx + sx * rx)), int(round(dome_cy + sy * ry))
                if (qx, qy) in cap_pts:
                    px[(qx, qy)] = SM[3]
                    glow[(qx, qy)] = SM[3]
                    if sz >= 2:
                        for ox, oy, sc in ((1, 0, IV[5]), (0, 1, IV[5]), (1, 1, SM[2])):
                            if (qx + ox, qy + oy) in cap_pts:
                                px[(qx + ox, qy + oy)] = sc
                                glow[(qx + ox, qy + oy)] = sc

        # 5. Soft band-matched ramp-0 selective outline
        px = sel_outline(px, owner, CHANNEL_W, CHANNEL_H)
        frames.append(img(px, CHANNEL_W, CHANNEL_H))
        glows.append(img(glow, CHANNEL_W, CHANNEL_H))
    return stack(frames, CHANNEL_W, CHANNEL_H), stack(glows, CHANNEL_W, CHANNEL_H)


def polymorph_icon():
    FR = RAMP["frog"]
    px = {}
    for y in range(16):
        for x in range(16):
            dx, dy = (x + 0.5 - 8.0) / 6.6, (y + 0.5 - 10.0) / 4.8
            if dx * dx + dy * dy <= 1.0:
                lit = -(dx * 0.6 + dy * 0.8)
                px[(x, y)] = FR[max(2, min(6, 4 + (1 if lit > 0.3 else 0) + (1 if lit > 0.75 else 0) - (1 if lit < -0.3 else 0)))]
    for (ex, ey) in ((4, 6), (10, 6)):
        for (dx, dy) in ((0, 0), (1, 0), (0, 1), (1, 1), (-1, 1), (2, 1), (0, -1), (1, -1)):
            px[(ex + dx, ey + dy)] = FR[5]
        px[(ex, ey)] = EM[3]
        px[(ex + 1, ey)] = EM[2]
        px[(ex, ey + 1)] = EM[2]
        px[(ex + 1, ey + 1)] = DARK
    for x in range(4, 12):
        px[(x, 12)] = FR[1]
    for (x, y, c) in ((7, 2, CAP[5]), (8, 2, CAP[5]), (6, 3, CAP[4]), (7, 3, CAP[6]), (8, 3, CAP[5]), (9, 3, CAP[4]), (7, 4, IV[4]),
                      (8, 4, IV[3])):
        px[(x, y)] = c
    return img(outline(px, FR[0]), 16, 16)


def shell_shocked_icon():
    px = {}
    for y in range(16):
        for x in range(16):
            dx, dy = x + 0.5 - 8.0, y + 0.5 - 9.0
            d = math.hypot(dx, dy)
            a = math.atan2(dy, dx)
            r = 3.0 + 1.6 * (math.cos(a * 8) > 0.3)
            if d <= r:
                px[(x, y)] = SM[3] if d < 1.6 else SM[2] if d < 2.6 else SM[1]
    for (sx, sy) in ((3, 3), (12, 4), (8, 1)):
        for (dx, dy, c) in ((0, 0, GI[8]), (1, 0, GI[7]), (-1, 0, GI[7]), (0, 1, GI[7]), (0, -1, GI[7])):
            px[(sx + dx, sy + dy)] = c
    return img(outline(px, AE[0]), 16, 16)


def export_fight(out):
    export(rainbow_spore(), out + "Projectiles/RainbowSpore.png")
    export(polymorph_bolt(), out + "Projectiles/PolymorphBolt.png")
    export(mushroom_missile(), out + "Projectiles/MushroomMissile.png")
    for name, (sheet, glow) in (("FloatyMushroom", floaty_mushroom()), ("OrbitMushroom", orbit_mushroom()),
                                ("ChannelMushroom", channel_mushroom())):
        export(sheet, out + "NPCs/%s.png" % name)
        export(glow, out + "NPCs/%s_Glow.png" % name)
    export(polymorph_icon(), out + "Polymorph/Polymorphed.png")
    export(shell_shocked_icon(), out + "Polymorph/ShellShocked.png")


def preview(path, sc=6):
    tiles = [rainbow_spore(), polymorph_bolt(), mushroom_missile(), floaty_mushroom()[0], orbit_mushroom()[0], channel_mushroom()[0],
             polymorph_icon(), shell_shocked_icon()]
    w = sum(t.width * sc + 8 for t in tiles) + 8
    h = max(t.height for t in tiles) * sc + 16
    out = Image.new("RGBA", (w, h), (30, 34, 60, 255))
    x = 8
    for t in tiles:
        out.alpha_composite(t.resize((t.width * sc, t.height * sc), Image.NEAREST), (x, 8))
        x += t.width * sc + 8
    out.save(path)
    print("preview", path)


if __name__ == "__main__":
    preview(sys.argv[1] if len(sys.argv) > 1 else "fight_preview.png", sc=3)
