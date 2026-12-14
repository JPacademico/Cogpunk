"""Source for the 0.38.0 desert weapons (D4): the Cogscorpion's Deathsting and what it makes (the Stingwhip, the Stingspear), and the
Cacti Whip fished from the oasis. Run from the repo root:

    python -P art/desert/make_sting_cacti_art.py [--preview FILE]

Drawn at 1x and exported at 2x nearest-neighbour, Cogpunk palette only, lit from the top-left, every part outlined in ramp 0 of
its own material (its lit side a step lighter). The scorpion's parts are the Cogscorpion's (art/coghaven/make_cogscorpion_art.py):
riveted bronze (gilt) edged in the palace's red lacquer (crimson), a bulb of polished jade (ghost), a steel sting; its venom
the emerald green. The cactus is vanilla's colours in the Cogpunk palette (cactus), spines of pale ivory, a pink flower (bloom),
an oak grip. Whip sheets follow the Tar Whip's layout (art/junkyard/make_tar_weapons.py): 7 px wide (14 in game), segments facing
down with their joint at (3.5, 4): the handle (12 rows), three segment kinds (8 rows each), the tip (11 rows). The lance follows
the Tetanus's (art/bosses/trashtr0m/make_trashtr0m_loot.py: a rod rasterised from its cross-section, 56 px long, the point at
the right).

Outputs (Content/Desert/):
    Items/Deathsting.png               the accessory: a jade sting bulb on its bronze segment, its steel needle, a venom drop
    Weapons/Stingwhip.png              item: the tail coiled once, a brass knob and lacquer-wrapped grip, the sting at the top right
    Weapons/StingwhipProjectile.png    14x94 the lash: grip, three bronze tail plates, the jade bulb and sting
    Weapons/StingwhipDebuff.png        the tag's icon: the sting, a drop of venom
    Weapons/Stingspear.png             84x84 item: the lance, point to the top right
    Weapons/StingspearProjectile.png   112x18 the held lance, point to the right (turned to the aim in code)
    Weapons/StingspearProjectile_Glow.png 112x120 6 frames: venom glinting up the jade bulb, a green spark at the point
    Weapons/CactiWhip.png              item: a braided cactus stem coiled once, an oak grip, a pink flower at the tip
    Weapons/CactiWhipProjectile.png    14x94 the lash: oak grip, three spiny cactus knots, the flower
    Weapons/CactiWhipDebuff.png        the tag's icon: an areole of spines
    ../Research/LethalDose.png         the Dose's mark on an enemy (never shown in the game's UI): a venom drop under a sting
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "junkyard"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
import make_tar_weapons as tw  # noqa: E402
from make_tar_weapons import ball, tube, curve, to_canvas, despeckle, img, img_fit, edge_of  # noqa: E402
from make_trashtr0m_loot import rod  # noqa: E402
from rig import RAMP, WHITE, Canvas  # noqa: E402
import make_trashtr0m_art as boss  # noqa: E402

OUT = "Content/Desert/"
G, K, J, ST, CA, BL, OK, IV, EM = (RAMP[k] for k in ("gilt", "crimson", "ghost", "steel", "cactus", "bloom", "oak", "ivory", "emerald"))


def export(im, rel):
    boss.export(im, rel)


def outline_parts(px, parts):
    """Outline the union of several parts, each edge pixel in the colours of the part it belongs to (the later part wins where
    they overlap): its darkest shade, a step lighter where it faces the light (open to the top or the left)."""
    union = set()
    for region, _, _ in parts:
        union |= region
    ed = edge_of(union)
    for region, dark, light in parts:
        for p in ed & region:
            lit = ((p[0] - 1, p[1]) not in union or (p[0], p[1] - 1) not in union) and (p[0] + 1, p[1]) in union and (p[0], p[1] + 1) in union
            px[p] = light if (lit and light is not None) else dark
    return ed


def sheet(parts, w=7):
    out = Image.new("RGBA", (w, sum(p.height for p in parts)), (0, 0, 0, 0))
    y = 0
    for p in parts:
        out.alpha_composite(p, (0, y))
        y += p.height
    return out


# ================================================================================================
# The scorpion's sting (Deathsting, the Stingwhip's tip, the tag's icon)
# ================================================================================================
def sting(px, z, bulb_c, bulb_r, needle, needle_r, z0=1):
    """A jade bulb (the venom gland) and a steel needle along `needle` (a curve); returns (bulb region, needle region)."""
    bulb = ball(px, bulb_c, bulb_r[0], bulb_r[1], J[1:], z0, lo=0, zbuf=z, gloss=(J[4], J[5]))
    barb = tube(px, needle, needle_r[0], needle_r[1], ST[3:], z0 + 1, lo=0, hi=5, zbuf=z)
    return bulb, barb


def deathsting():
    """The accessory (16 x 16): the bronze segment it was cut from at the bottom left (a lacquer band), the jade bulb, the steel
    needle curving up and over to the right, a drop of venom hanging off the point."""
    px, z = {}, {}
    seg = ball(px, (3.6, 12.4), 3.2, 2.6, G[3:9], 0, lo=0, zbuf=z)
    bulb, barb = sting(px, z, (7.6, 8.6), (4.0, 3.4), curve((10.0, 6.6), (12.4, 2.0), (14.6, 4.4), n=8), (1.9, 0.45))
    outline_parts(px, [(seg, G[0], G[2]), (bulb, J[0], J[1]), (barb, ST[1], ST[3])])
    inner_seg = seg - edge_of(seg | bulb | barb)
    for q in inner_seg:
        if q[1] >= 13:
            px[q] = K[3] if q[0] < 4 else K[2]                     # the red lacquer along its lower edge
    for q in ((2, 11), (4, 11)):
        if q in inner_seg:
            px[q] = G[8]                                          # rivets catching the light
    cv = to_canvas(px)
    despeckle(cv)
    cv.put(14, 6, EM[4])                                          # the venom drop off the point
    cv.put(14, 7, EM[2])
    cv.put(6, 7, J[5])                                            # the bulb's glint, after the despeckle
    return img_fit(cv, 16, 16, "Deathsting")


def sting_tag_icon():
    """The Stingwhip's tag (16 x 16): the jade bulb on a lacquered band, the needle, venom dripping off it."""
    px, z = {}, {}
    band = tube(px, [(2.0, 13.0), (5.0, 10.6)], 2.0, 2.0, K[1:], 0, lo=0, zbuf=z)
    bulb, barb = sting(px, z, (7.6, 7.8), (4.2, 3.6), curve((10.2, 6.0), (13.0, 1.8), (14.8, 4.6), n=8), (1.8, 0.45))
    outline_parts(px, [(band, K[0], K[1]), (bulb, J[0], J[1]), (barb, ST[1], ST[3])])
    cv = to_canvas(px)
    despeckle(cv)
    for (x, y, col) in ((14, 6, EM[4]), (14, 7, EM[3]), (14, 9, EM[2]), (6, 6, J[5])):
        cv.put(x, y, col)
    return img(cv, 16, 16)


def lethal_dose_icon():
    """The Dose's mark (16 x 16): a fat drop of venom (emerald) under a small steel sting, a highlight on its lit shoulder."""
    px, z = {}, {}
    drop_body = ball(px, (8.0, 10.4), 4.4, 4.2, EM[1:], 0, lo=0, zbuf=z)
    drop_top = tube(px, [(8.0, 3.6), (8.0, 7.6)], 0.8, 2.9, EM[1:], 0, lo=0, zbuf=z)
    barb = tube(px, curve((11.4, 0.6), (9.4, 1.6), (8.4, 3.2), n=4), 0.9, 0.4, ST[3:], 1, lo=0, hi=5, zbuf=z)
    outline_parts(px, [(drop_body | drop_top, EM[0], EM[1]), (barb, ST[1], ST[3])])
    cv = to_canvas(px)
    despeckle(cv)
    for (x, y, col) in ((6, 8, EM[6]), (6, 9, EM[5]), (7, 7, EM[5])):
        cv.put(x, y, col)
    return img(cv, 16, 16)


# ================================================================================================
# Stingwhip
# ================================================================================================
WHIP_W, HANDLE_H, SEG_H, TIP_H = 7, 12, 8, 11


def sting_handle():
    """A brass knob at the butt (above the hand) and a grip wrapped in the palace's red lacquered cord, two brass bands."""
    px, z = {}, {}
    knob = ball(px, (3.5, 1.8), 2.6, 1.8, G[3:9], 1, lo=0, zbuf=z)
    grip = tube(px, [(3.5, 2.6), (3.5, 11.2)], 1.6, 1.5, K[1:], 0, lo=0, zbuf=z)
    outline_parts(px, [(grip, K[0], K[1]), (knob, G[0], G[2])])
    inner = grip - edge_of(knob | grip)
    for y in (5, 9):
        for x in range(1, 6):
            if (x, y) in inner:
                px[(x, y)] = G[7] if x == 2 else G[5]              # brass bands
    return img(to_canvas(px), WHIP_W, HANDLE_H)


def sting_segment(kind):
    """A bronze tail plate round the joint, riveted, its lower rim lacquered red; kinds move the rivet and the rim's shade."""
    px, z = {}, {}
    plate = ball(px, (3.5, 4.0), 2.8, 2.9, G[3:9], 1, lo=0, zbuf=z)
    nubs = set()
    for side in (-1, 1):                                          # the joint's little cog knobs either side
        nubs |= ball(px, (3.5 + side * 2.8, 4.6), 0.9, 0.8, G[2:6], 0, lo=0, zbuf=z)
    outline_parts(px, [(nubs, G[0], G[1]), (plate, G[0], G[2])])
    inner = plate - edge_of(plate | nubs)
    for q in inner:
        if q[1] >= 5:
            px[q] = K[3] if (q[0] + kind) % 4 else K[2]           # the lacquered rim
        elif q[1] == 4:
            px[q] = G[4]                                          # the plate's lower lip, in shadow
    rx = (2, 4, 3)[kind]
    if (rx, 3) in inner:
        px[(rx, 3)] = G[8]                                        # a rivet head
    return img(to_canvas(px), WHIP_W, SEG_H)


def sting_tip():
    """The Deathsting at the lash's end: the jade bulb under a last bronze ring, the steel needle curling to the side."""
    px, z = {}, {}
    ring = ball(px, (3.5, 1.4), 2.2, 1.3, G[3:9], 0, lo=0, zbuf=z)
    bulb, barb = sting(px, z, (3.5, 4.6), (2.5, 2.4), curve((3.5, 6.6), (2.0, 8.4), (3.8, 10.6), n=6), (1.5, 0.4))
    outline_parts(px, [(ring, G[0], G[2]), (bulb, J[0], J[1]), (barb, ST[1], ST[3])])
    cv = to_canvas(px)
    cv.put(2, 4, J[5])
    return img(cv, WHIP_W, TIP_H)


def stingwhip_item():
    """The inventory sprite (16 x 16): the whip hanging out from its grip at the bottom left, five bronze tail plates rising to the
    top right (every other one lacquered red underneath), the jade bulb and its sting curling down at the end."""
    px, z = {}, {}
    grip = tube(px, [(1.8, 14.2), (4.2, 11.8)], 1.6, 1.4, K[1:], 1, lo=0, zbuf=z)
    knob = ball(px, (1.4, 14.6), 1.4, 1.3, G[3:9], 2, lo=0, zbuf=z)
    centres = curve((5.8, 10.0), (6.2, 5.0), (10.2, 4.2), n=3)
    plates = []
    for k, c in enumerate(centres):
        plates.append(ball(px, c, 2.5 - k * 0.15, 2.2 - k * 0.12, G[3:9], 3 + k, lo=0, zbuf=z))
    bulb, barb = sting(px, z, (13.0, 4.8), (2.6, 2.4), curve((14.6, 2.8), (15.8, 4.8), (15.0, 7.6), n=5), (1.1, 0.4), z0=9)
    parts = [(grip, K[0], K[1]), (knob, G[0], G[2])] + [(pl, G[0], G[2]) for pl in plates] + [(bulb, J[0], J[1]), (barb, ST[1], ST[3])]
    outline_parts(px, parts)
    union = set()
    for region, _, _ in parts:
        union |= region
    ed = edge_of(union)
    for k, pl in enumerate(plates):
        if k % 2 == 0:
            for q in pl - ed:
                if q[1] >= int(centres[k][1]) + 1:
                    px[q] = K[3]                                  # the lacquered underside
    cv = to_canvas(px)
    despeckle(cv)
    cv.put(12, 4, J[5])                                           # the bulb's glint
    cv.put(15, 9, EM[4])                                          # venom off the point
    return img_fit(cv, 16, 16, "Stingwhip")


# ================================================================================================
# Stingspear: the Tetanus's lance in tarnished brass and red lacquer, the Deathsting for its head
# ================================================================================================
LANCE_LEN = 56
SHAFT0, SHAFT1 = 16.0, 34.0
BULB0, BULB1 = 36.0, 46.0


def spear_section(t):
    if t < 3.0:
        return (2.0, "gilt", 4, 8)                                # pommel knob
    if t < 4.0:
        return (3.0, "gilt", 3, 7)                                # ferrule
    if t < 12.0:
        return (2.2, "crimson", 1, 4)                             # grip wrapped in lacquered cord
    if t < 13.0:
        return (3.0, "gilt", 3, 7)
    if t < SHAFT0:
        return (3.8, "gilt", 4, 8)                                # the guard: a flared bronze plate
    if t < SHAFT1:
        return (1.9, "gilt", 3, 7)                                # the shaft: bronze tail segments
    if t < BULB0:
        return (2.6, "gilt", 4, 8)                                # a collar
    if t < BULB1:                                                 # the jade bulb, swelling then narrowing
        u = (t - BULB0) / (BULB1 - BULB0)
        return (2.0 + 1.6 * math.sin(math.pi * min(1.0, u * 1.15)), "ghost", 1, 5)
    return (max(0.45, 1.5 - (t - BULB1) * 0.13), "steel", 4, 8)   # the steel sting, filed to a point


def spear_detail(t, u, col):
    ti = int(t)
    if 4.0 <= t < 12.0 and abs(u) < 1.4:                          # the cord's diagonal turns
        return K[0] if (ti + int(math.floor(u + 0.5))) % 3 == 0 else None
    if SHAFT0 <= t < SHAFT1 and ti % 6 == 4 and abs(u) < 1.6:
        return K[2] if u < 0 else K[1]                            # a lacquer band at each segment's joint
    if SHAFT0 <= t < SHAFT1 and ti % 6 == 1 and abs(u) < 0.6:
        return G[8]                                               # a rivet on each segment
    if BULB0 + 1.5 <= t < BULB0 + 4.0 and -1.6 < u < -0.6:
        return J[5]                                               # the bulb's glint
    if t >= LANCE_LEN - 5.0 and u < 0.25:
        return ST[8] if t < LANCE_LEN - 1.5 else WHITE            # the point, bright and clean
    return None


def spear(cv, origin, angle):
    rod(cv, origin, angle, LANCE_LEN, spear_section, spear_detail)


def spear_projectile():
    cv = Canvas()
    spear(cv, (0.0, 4.5), 0.0)
    cv.put(51, 6, EM[3])                                          # a bead of venom under the sting
    return img(cv, LANCE_LEN, 9)


def spear_glow_frames():
    """Venom glinting up the jade bulb (one sweep over 6 frames) and a green spark at the point, opaque; the code fades it in with
    the charge."""
    base = Canvas()
    spear(base, (0.0, 4.5), 0.0)
    out = []
    for f in range(6):
        cv = Canvas()
        gx = int(BULB0) + 1 + f * 2 - (f // 3)
        for k, colr in enumerate((EM[4], EM[5], EM[6], EM[5])):
            x = gx + k - 1
            for y in range(1, 8):
                if base.get(x, y) in J[2:]:
                    cv.put(x, y, colr)
                    break
        tip = LANCE_LEN - 1
        cv.put(tip, 4, EM[6] if f % 2 == 0 else WHITE)
        cv.put(tip - 1, 4, EM[4])
        if f % 2 == 0:
            cv.put(tip, 3, EM[4])
            cv.put(tip, 5, EM[4])
        out.append(img(cv, LANCE_LEN, 9))
    return out


def spear_item():
    cv = Canvas()
    spear(cv, (1.5, 40.5), -45.0)
    return img_fit(cv, 42, 42, "Stingspear")


# ================================================================================================
# Cacti Whip
# ================================================================================================
def cacti_handle():
    """An oak grip bound with cactus fibre, its butt knot (above the hand) a little ball of cactus."""
    px, z = {}, {}
    knot = ball(px, (3.5, 1.8), 2.5, 1.8, CA[1:], 1, lo=0, zbuf=z)
    grip = tube(px, [(3.5, 2.6), (3.5, 11.2)], 1.6, 1.5, OK[1:], 0, lo=0, zbuf=z)
    outline_parts(px, [(grip, OK[0], OK[1]), (knot, CA[0], CA[1])])
    inner = grip - edge_of(knot | grip)
    for y in (5, 6, 9):
        for x in range(1, 6):
            if (x, y) in inner:
                px[(x, y)] = CA[3] if (x + y) % 2 else CA[2]       # the fibre's turns
    return img(to_canvas(px), WHIP_W, HANDLE_H)


def cacti_segment(kind):
    """A knot of cactus stem round the joint: ribbed, a pale spine sticking out either side (its place moves with the kind)."""
    px, z = {}, {}
    knot = ball(px, (3.5, 4.0), 2.6, 2.9, CA[1:], 1, lo=0, zbuf=z)
    outline_parts(px, [(knot, CA[0], CA[1])])
    cv = to_canvas(px)
    inner = knot - edge_of(knot)
    for q in inner:
        if q[0] == 4 and q[1] >= 3:
            cv.put(q[0], q[1], CA[1])                              # the rib's groove
    ly, ry_ = ((2, 5), (4, 3), (5, 2))[kind]
    cv.put(0, ly, IV[4])                                          # spines, pale against the stem
    cv.put(6, ry_, IV[3])
    if (2, 2) in inner:
        cv.put(2, 2, CA[4])                                        # the lit shoulder
    return img(cv, WHIP_W, SEG_H)


def cacti_tip():
    """The lash's end: a last cactus nub opening into a pink flower (five petals round a gilt heart)."""
    px, z = {}, {}
    nub = ball(px, (3.5, 2.6), 2.1, 2.2, CA[1:], 0, lo=0, zbuf=z)
    petals = set()
    for k in range(5):
        a = math.radians(90 + k * 72)
        petals |= ball(px, (3.5 + math.cos(a) * 1.7, 7.2 + math.sin(a) * 1.7), 1.25, 1.25, BL[2:7], 1, lo=0, zbuf=z)
    outline_parts(px, [(nub, CA[0], CA[1]), (petals, BL[0], BL[1])])
    cv = to_canvas(px)
    cv.put(3, 7, G[7])                                            # the flower's heart
    cv.put(4, 7, G[5])
    return img(cv, WHIP_W, TIP_H)


def cacti_item():
    """The inventory sprite (16 x 16): the cactus stem coiled once (spines along it), the oak grip at the bottom left, the flower at
    the top right."""
    px, z = {}, {}
    loop = [(8.6 + math.cos(math.radians(a)) * 4.3, 7.8 - math.sin(math.radians(a)) * 3.6) for a in range(200, -161, -30)]
    stem = tube(px, loop, 1.5, 1.3, CA[1:], 2, lo=0, zbuf=z)
    grip = tube(px, [(1.9, 13.6), (3.6, 11.9), (5.3, 10.4)], 1.6, 1.4, OK[1:], 3, lo=0, zbuf=z)
    petals = set()
    for k in range(5):
        a = math.radians(90 + k * 72)
        petals |= ball(px, (13.4 + math.cos(a) * 1.5, 3.0 + math.sin(a) * 1.5), 1.1, 1.1, BL[2:7], 4, lo=0, zbuf=z)
    outline_parts(px, [(stem, CA[0], CA[1]), (grip, OK[0], OK[1]), (petals, BL[0], BL[1])])
    cv = to_canvas(px)
    despeckle(cv)
    for k, (x, y) in enumerate(loop):                             # spines off the coil's outer edge, every other knot
        if k % 2:
            continue
        cx, cy = 8.6, 7.8
        d = math.hypot(x - cx, y - cy) or 1.0
        q = (int(math.floor(x + (x - cx) / d * 2.6)), int(math.floor(y + (y - cy) / d * 2.6)))
        if cv.get(*q) is None and 0 <= q[0] < 16 and 0 <= q[1] < 16:
            cv.put(q[0], q[1], IV[4])
    cv.put(13, 3, G[7])
    return img_fit(cv, 16, 16, "Cacti Whip")


def cacti_tag_icon():
    """The Cacti Whip's tag (16 x 16): an areole (a pad of cactus with a pale tuft) bristling with spines."""
    px, z = {}, {}
    pad = ball(px, (8.0, 9.0), 5.4, 4.6, CA[1:], 0, lo=0, zbuf=z)
    outline_parts(px, [(pad, CA[0], CA[1])])
    cv = to_canvas(px)
    despeckle(cv)
    for (x, y, col) in ((7, 8, IV[5]), (8, 8, IV[4]), (7, 9, IV[3]), (8, 9, IV[4])):
        cv.put(x, y, col)                                          # the tuft
    for (x0, y0, dx, dy) in ((6, 7, -1, -1), (9, 7, 1, -1), (7, 6, 0, -1), (10, 9, 1, 0), (5, 9, -1, 0), (8, 11, 0, 1)):
        for k in range(1, 4):
            x, y = x0 + dx * k, y0 + dy * k
            if 0 <= x < 16 and 0 <= y < 16:
                cv.put(x, y, IV[4] if k < 3 else IV[5])
    return img(cv, 16, 16)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    outputs = {
        OUT + "Items/Deathsting.png": deathsting(),
        OUT + "Weapons/Stingwhip.png": stingwhip_item(),
        OUT + "Weapons/StingwhipProjectile.png": sheet([sting_handle()] + [sting_segment(k) for k in range(3)] + [sting_tip()]),
        OUT + "Weapons/StingwhipDebuff.png": sting_tag_icon(),
        OUT + "Weapons/Stingspear.png": spear_item(),
        OUT + "Weapons/StingspearProjectile.png": spear_projectile(),
        OUT + "Weapons/StingspearProjectile_Glow.png": tw.vertical(spear_glow_frames()),
        OUT + "Weapons/CactiWhip.png": cacti_item(),
        OUT + "Weapons/CactiWhipProjectile.png": sheet([cacti_handle()] + [cacti_segment(k) for k in range(3)] + [cacti_tip()]),
        OUT + "Weapons/CactiWhipDebuff.png": cacti_tag_icon(),
        "Content/Research/LethalDose.png": lethal_dose_icon(),
    }
    if a.preview:
        ims = list(outputs.values())
        scale = 6
        w = sum(im.width for im in ims) + 4 * len(ims)
        h = max(im.height for im in ims)
        out = Image.new("RGBA", (w, h * 2 + 2), (0, 0, 0, 0))
        x = 0
        for im in ims:
            for row, bg in ((0, (34, 40, 46, 255)), (1, (170, 185, 200, 255))):
                tile = Image.new("RGBA", (im.width, im.height), bg)
                tile.alpha_composite(im)
                out.paste(tile, (x, row * (h + 2)))
            x += im.width + 4
        out.resize((out.width * scale, out.height * scale), Image.NEAREST).save(a.preview)
        print("preview", a.preview)
        return
    for rel, im in outputs.items():
        export(im, rel)


if __name__ == "__main__":
    main()
