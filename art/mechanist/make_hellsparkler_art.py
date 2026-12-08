"""Source for the Hellsparkler (D4), 2026-12-08 v2 redesign. Run from the repo root:

    python -P art/mechanist/make_hellsparkler_art.py [--preview FILE]

Redesign (user, 2026-12-08: "redesign hellsparkler weapon as it is bellow average in quality when compared to other base
terraria weapons, also reduce the size a bit"):
  - Reduced from the oversized, boxy 42 x 21 (84 x 42 game px) v1 polygon sprite to a sleek, compact 34 x 16 art px
    (68 x 32 game px) hand-crafted pixel-art blunderbuss gunblade (~20% shorter, ~24% trimmer vertically, sitting naturally
    in the player's hands alongside vanilla Hardmode shotguns/blasters).
  - Keeps every signature component from the concept reference & Cobalt + Hellstone + Sparkler recipe, modelled with full
    cylindrical ramp shading, selective ramp-coloured outlines, and crisp 1-px highlights:
      * Angled blued-slate pistol grip wound with diagonal gilt wire bands, steel trigger guard, and flared gold pommel;
      * Ornate gilt flintlock receiver with a teal scroll inlay, bezel-set blazing Hellstone gem, and 4-beat animated
        S-curved flintlock striker hammer (Strike, Rebound, Cocked, Poised) striking sparks off an upturned steel frizzen;
      * Deep royal cobalt-violet pressure sleeve beneath a streamlined low-profile slotted steel heat shroud;
      * Compact beveled brass furnace lantern tucked under the chamber, holding a glowing molten hellstone core;
      * Cylindrical brass barrel from a double gold collar ring, with two diagonal heat-vent louvers (flaring hot on
        strike) widening smoothly into a true 8-px trumpet blunderbuss bell muzzle;
      * Razor-sharp curved steel sabre-cleaver bayonet bound under the collar by a compact 3-turn teal silk wrap, its
        honed cutting edge sweeping 2 art px past the bell muzzle for lethal gunblade slashes.
  - Bold multi-step Aether/Amethyst phantom slash crescents (HellsparklerSlashTrail.png) matched to the new bayonet arc.
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from rig import RAMP  # noqa: E402
from make_trashtr0m_art import export, to_image, vertical  # noqa: E402

OUT = "Content/Mechanist/Weapons/"
W, H = 34, 16

GI = RAMP["gilt"]
ST = RAMP["steel"]
DN = RAMP["denim"]
AM = RAMP["amethyst"]
EM = RAMP["ember"]
CP = RAMP["copper"]
GH = RAMP["ghost"]
VD = RAMP["verd"]
AE = RAMP["aether"]

PAL = {
    # Gilt / Brass ramp (10 steps)
    "g": GI[0],   # deep warm bronze shadow outline
    "1": GI[1],   # dark bore interior & vent slot shadow
    "2": GI[2],   # selective lit-top bronze outline & deep cylinder shadow
    "3": GI[3],   # shaded brass under-curve
    "4": GI[4],   # lower-mid antique brass
    "5": GI[5],   # mid polished brass
    "6": GI[6],   # upper-mid warm gold
    "7": GI[7],   # bright lit brass ridge
    "8": GI[8],   # specular gold highlight
    "9": GI[9],   # pinpoint flared-bell rim glint
    # Steel & Cobalt-slate ramp
    "k": ST[0],   # dark steel shadow outline
    "d": DN[0],   # deep cobalt-slate outline (grip & sleeve)
    "s": ST[1],   # dark blued steel / vent slit / grip shadow
    "S": ST[2],   # slate grip mid-dark & bayonet spine fuller
    "m": ST[3],   # selective steel outline & mid-dark bevel
    "M": ST[4],   # mid steel plane & lit grip wood/slate grain
    "l": ST[5],   # light steel plane
    "L": ST[6],   # bright polished steel blade face & shroud rib
    "W": ST[8],   # razor-honed cutting edge & shroud top specular
    # Cobalt-Amethyst arcane sleeve
    "p": AM[0],   # deep royal-plum sleeve shadow outline
    "v": AM[1],   # shaded dark violet lower sleeve
    "V": AM[2],   # rich royal amethyst mid sleeve
    "u": AM[3],   # lit amethyst upper sleeve
    "U": AM[4],   # specular violet ridge glint
    # Hellstone furnace & cut ruby-ember gem
    "r": CP[0],   # dark furnace / bezel crease
    "e": EM[0],   # smoldering hellstone shadow
    "E": EM[1],   # rich crimson-ember facet / outer magma
    "o": EM[2],   # blazing hellfire orange
    "O": EM[3],   # white-hot solar ember core & spark flash
    # Teal / Jade inlay & bayonet cord wrap
    "t": GH[0],   # deep jade wrap outline
    "T": VD[1],   # shaded verdigris-teal cord turn
    "c": GH[3],   # mid jade-teal cord turn & inlay
    "C": GH[4],   # bright lit teal cord highlight & inlay glint
}

STRIKE, REBOUND, COCKED, POISED = range(4)
GRIP = (4.0, 9.0)                  # 1x: player's hand pivot on the angled pistol grip (GripX = 8, GripY = 18 at 2x)
MUZZLE = (31.5, 4.5)               # 1x: centre of the flared blunderbuss bell bore
BLADE_TIP = (33.0, 8.5)            # 1x: razor point of the curved under-barrel bayonet (projects 2 art px past bell!)
BLADE_IN = 16.5                    # 1x: radius from GRIP where the bayonet blade starts

# Base 34 x 16 gun body (without the 4-state pivoting striker hammer, which stamps over rows 0..5, cols 2..11):
#   x=0..8,   y=8..15 : angled slate-steel grip with diagonal gilt wire turns, trigger guard & flared gold pommel
#   x=4..10,  y=5..9  : ornate gilt flintlock receiver, teal scroll inlay (x=5..6) & blazing hellstone gem (x=8..9)
#   x=10..17, y=1..8  : upturned steel frizzen (x=10,y=1..2), slotted low-profile steel shroud & royal-violet sleeve
#   x=12..17, y=8..13 : compact beveled brass furnace lantern holding a molten hellstone core
#   x=18..31, y=1..8  : double gold collar (x=18..20), tapered cylindrical brass barrel with 2 diagonal vents & 8-px bell
#   x=20..33, y=8..14 : tight 3-turn teal cord wrap (x=20..23) & sweeping curved steel sabre-cleaver bayonet to (33, 8)!
BASE_ROWS = (
    # 0         1         2         3
    # 0123456789012345678901234567890123
    "..................................",  # 0: reserved for striker hammer peak & frizzen sparks
    "..........k...................262.",  # 1: frizzen tip (x=10) + blunderbuss upper bell lip (x=30..32)
    ".........mWkmmk..........22226981g",  # 2: outlined frizzen + shroud top bevel + barrel flare rise + bell top
    "..........mLsLsLm.262222588178871g",  # 3: slotted steel shroud (2 dark slits x=13,15) + collar + lit barrel + vent
    "........262mLLLmpp784677571657651g",  # 4: gem bezel top + shroud base + purple cap + double collar + mid barrel + bore
    ".....2677OO6uUUuVu663566415546541g",  # 5: gilt lockplate + 2x2 Hellstone gem (OO/oE) + violet glint + barrel + bore
    "....27654oE5VVVVVv552455444435432g",  # 6: lockplate + gem + rich royal-amethyst cylinder + shaded brass barrel
    "...25Cc43243vvvvvv43g333333224572g",  # 7: teal scroll inlay (Cc) + dark violet underside + barrel shadow + lower bell lip
    "...dMSsd752g642246gtCcTkmmmmk232km",  # 8: grip neck + trigger top + lantern cap + teal wrap + bayonet spine & tip outline
    "..dM7SsdkLmk7Ooor4gTcCTkSLLLLWmWWm",  # 9: upper gilt wire + guard + molten core + wrap + gleaming needle point (32..33,9)
    "..dSM7sdkmk.6oOOE3gtTctkSSLLLLWWm.",  # 10: wire wrap + guard loop + blazing furnace core + wrap base + swept bevel
    ".dMSMssd....5oEoE3g.kSSMSSLLLLWmk.",  # 11: slate grip grain + furnace fire + integrated tang + curved cutting edge
    ".d7MSsd.....g4EE32g..kSLWWWWWmmk..",  # 12: lower gilt wire + beveled lantern base + continuous honed sabre belly
    "28675sd......gggg.....kkkkkkkk....",  # 13: flared gold pommel top + lantern bottom + crisp blade belly outline
    "g67542g...........................",  # 14: sculpted gold butt-cap
    ".ggggg............................",  # 15: pommel base outline
)

# Four flintlock striker hammer states stamped cleanly over rows 0..5 (pivot at x=6, y=5 with brass pin '7'):
#   STRIKE  (0): slammed forward onto frizzen (x=10, y=1..2), showering flint sparks + hot barrel vents + bore flash!
#   REBOUND (1): bouncing halfway back (x=7..9, y=0..3) with lingering frizzen spark & bore ember!
#   COCKED  (2): ratcheted all the way back (x=2..5, y=2..5) under heavy spring tension!
#   POISED  (3): poised upright-back (x=4..6, y=0..4) ready to drop (also the inventory icon)!
HAMMERS = {
    STRIKE: (
        (6, 5, "7"), (7, 4, "L"), (7, 5, "s"), (7, 3, "m"), (8, 3, "W"), (8, 4, "s"),
        (8, 2, "m"), (9, 2, "W"), (9, 3, "L"), (10, 2, "o"),
        # Flint sparks off the frizzen
        (10, 0, "O"), (11, 0, "o"), (12, 1, "O"), (9, 0, "o"),
        # Blunderbuss bore flash & hot barrel vent glow
        (32, 3, "o"), (32, 4, "O"), (32, 5, "O"), (32, 6, "o"),
        (33, 4, "O"), (33, 5, "o"),
        (25, 3, "o"), (24, 4, "O"), (23, 5, "E"),
    ),
    REBOUND: (
        (6, 5, "7"), (6, 4, "m"), (7, 3, "L"), (7, 4, "s"),
        (6, 2, "m"), (7, 2, "W"), (7, 1, "m"), (8, 1, "W"), (8, 2, "L"), (9, 1, "E"),
        # Trailing spark & cooling bore ember
        (11, 0, "o"), (32, 4, "o"), (32, 5, "E"),
    ),
    COCKED: (
        (6, 5, "7"), (5, 4, "L"), (5, 5, "s"), (4, 3, "W"), (4, 4, "s"), (5, 3, "m"),
        (2, 1, "m"), (3, 1, "m"), (3, 2, "W"), (3, 3, "L"), (2, 2, "L"), (2, 3, "s"), (4, 2, "E"),
    ),
    POISED: (
        (6, 5, "7"), (5, 4, "s"), (6, 4, "L"), (4, 3, "m"), (5, 3, "L"), (6, 3, "s"),
        (3, 1, "m"), (4, 0, "m"), (5, 0, "m"), (4, 2, "W"), (5, 2, "L"), (4, 1, "W"), (5, 1, "L"), (6, 1, "E"),
    ),
}

GLOW_KEYS = {"O", "o"}

TRAIL_FRAMES = 8
TRAIL_STEP = 12                    # degrees: frame k spans (k + 1) * TRAIL_STEP (HellsparklerSlash.TrailStep)
TRAIL_PAD = 2
# Rich 5-step friendly Aether -> bright Lavender-Amethyst crescent ramp (drawn additively in game)
PHANTOM = [AE[1], AM[2], AE[2], AM[4], AE[3]]
RIM_HOT = (238, 241, 243)          # Steam 2 crisp leading-edge sheen (in cogpunk.gpl)


def gun(pose):
    """Returns (px_dict, glow_dict) for one of the four striker beats at 34 x 16 art px."""
    px = {}
    glow = {}
    for y, row in enumerate(BASE_ROWS):
        assert len(row) == W, f"Row {y} length {len(row)} != {W}"
        for x, ch in enumerate(row):
            if ch != ".":
                c = PAL[ch]
                px[(x, y)] = c
                if ch in GLOW_KEYS:
                    glow[(x, y)] = c

    for (x, y, ch) in HAMMERS[pose]:
        c = PAL[ch]
        px[(x, y)] = c
        if ch in GLOW_KEYS or (pose in (STRIKE, REBOUND) and ch == "E" and x >= 23):
            glow[(x, y)] = c

    return px, glow


def glow_image(glow):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    p = img.load()
    for (x, y), c in glow.items():
        if 0 <= x < W and 0 <= y < H:
            p[x, y] = tuple(c) + (255,)
    return img


# --- the phantom slash (curved Aether/Amethyst crescent matched to the new bayonet track) -----------------------------
def blade_track():
    gx, gy = GRIP
    outer = math.hypot(BLADE_TIP[0] - gx, BLADE_TIP[1] - gy)
    return BLADE_IN, outer, BLADE_IN + (outer - BLADE_IN) * 0.28


def trail_geometry():
    _, outer, _ = blade_track()
    span = math.radians(TRAIL_FRAMES * TRAIL_STEP)
    left = int(math.ceil(max(0.0, -outer * math.cos(span)))) + TRAIL_PAD
    w = left + int(math.ceil(outer)) + TRAIL_PAD
    top = int(math.ceil(outer)) + TRAIL_PAD
    return w, top + TRAIL_PAD, left, top


def crescent(k):
    _, outer, band_in = blade_track()
    w, h, px0, py0 = trail_geometry()
    span = math.radians((k + 1) * TRAIL_STEP)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    p = img.load()
    for y in range(h):
        for x in range(w):
            dx, dy = x + 0.5 - px0, y + 0.5 - py0
            r = math.hypot(dx, dy)
            ang = math.atan2(-dy, dx)
            if ang < -0.02 or ang > span or r > outer:
                continue
            u = max(0.0, ang) / span
            inner = band_in + (outer - band_in) * 0.84 * (u ** 0.78)
            if r < inner:
                continue
            depth = (r - inner) / max(1.0, outer - inner)
            level = ((1.0 - u) ** 1.05) * (0.22 + 0.78 * (depth ** 1.25))
            if r > outer - 1.25:
                if u < 0.18:
                    p[x, y] = RIM_HOT + (255,)
                    continue
                if u < 0.42:
                    p[x, y] = PHANTOM[-1] + (255,)
                    continue
                level = max(level, 1.0 - u * 0.8)
            if ang * r < 1.3 and u < 0.22:
                level = max(level, 0.55 * depth + 0.45)
            n = len(PHANTOM)
            idx = int(level * n + 0.12)
            if idx <= 0:
                continue
            p[x, y] = PHANTOM[min(n, idx) - 1] + (255,)
    return img


def constants():
    gx, gy = GRIP
    tip_dx, tip_dy = BLADE_TIP[0] - gx, BLADE_TIP[1] - gy
    tilt = math.atan2(tip_dy, tip_dx)
    mx, my = MUZZLE[0] - gx, gy - MUZZLE[1]
    w, h, tx, ty = trail_geometry()
    inner, outer, _ = blade_track()
    print("frame %dx%d 1x = %dx%d game px" % (W, H, 2 * W, 2 * H))
    print("grip (%.1f, %.1f) 1x = GripX %d, GripY %d" % (gx, gy, round(2 * gx), round(2 * gy)))
    print("bayonet tip %.1f px from the grip (2x), %.3f rad off its line: TipTilt = %.3f"
          % (2 * math.hypot(tip_dx, tip_dy), tilt, -tilt))
    print("bayonet from %.1f to %.1f px (2x)" % (2 * inner, 2 * outer))
    print("muzzle from the grip: MuzzleForward = %.0f, MuzzleUp = %.0f (2x px)" % (2 * mx, 2 * my))
    print("trail: frame %dx%d 1x = TrailW %d, TrailH %d; pivot (%d, %d) 1x = TrailPivotX %d, TrailPivotY %d"
          % (w, h, 2 * w, 2 * h, tx, ty, 2 * tx, 2 * ty))


def export_all():
    frames, glows = [], []
    for pose in (STRIKE, REBOUND, COCKED, POISED):
        px, glow = gun(pose)
        frames.append(to_image(px, 0, 0, W, H))
        glows.append(glow_image(glow))
    export(frames[POISED], OUT + "Hellsparkler.png")
    export(vertical(frames), OUT + "Hellsparkler_Held.png")
    export(vertical(glows), OUT + "Hellsparkler_Held_Glow.png")
    export(vertical([crescent(k) for k in range(TRAIL_FRAMES)]), OUT + "HellsparklerSlashTrail.png")
    constants()
    cols = set()
    for im in frames:
        ip = im.load()
        for yy in range(im.height):
            for xx in range(im.width):
                if ip[xx, yy][3]:
                    cols.add(ip[xx, yy])
    print("colours over the four frames:", len(cols))
    return frames, glows


def preview(path, frames, glows):
    sc = 8
    gap = 12
    w = (W * sc + gap) * 4 + gap
    trails = [crescent(k) for k in range(TRAIL_FRAMES)]
    tw, th = trails[0].size
    hgt = (H * sc + gap) * 2 + gap + th * 4 + gap
    out = Image.new("RGBA", (w, hgt), (0, 0, 0, 255))
    for row, bg in enumerate(((30, 30, 36), (196, 214, 232))):
        band = Image.new("RGBA", (w, H * sc + gap), bg + (255,))
        out.alpha_composite(band, (0, row * (H * sc + gap)))
        for k, (im, gl) in enumerate(zip(frames, glows)):
            big = im.resize((W * sc, H * sc), Image.NEAREST)
            x, y = gap + k * (W * sc + gap), row * (H * sc + gap) + gap // 2
            out.alpha_composite(big, (x, y))
            if row == 0:
                gb = gl.resize((W * sc, H * sc), Image.NEAREST)
                op, gp = out.load(), gb.load()
                for yy in range(H * sc):
                    for xx in range(W * sc):
                        r, g, b, a = gp[xx, yy]
                        if a:
                            q = op[x + xx, y + yy]
                            op[x + xx, y + yy] = (min(255, q[0] + r // 3), min(255, q[1] + g // 3), min(255, q[2] + b // 3), 255)
    y0 = (H * sc + gap) * 2 + gap
    band = Image.new("RGBA", (w, th * 4 + gap), (24, 26, 32, 255))
    out.alpha_composite(band, (0, y0 - gap // 2))
    for k, im in enumerate(trails[1::2]):
        out.alpha_composite(im.resize((tw * 4, th * 4), Image.NEAREST), (gap + k * (tw * 4 + 8), y0))
    out.save(path)
    print("preview", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    fr, gl = export_all()
    if a.preview:
        preview(a.preview, fr, gl)
