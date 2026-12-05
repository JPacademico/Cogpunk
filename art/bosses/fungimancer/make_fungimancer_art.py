"""Source for the Fungimancer (D4), v5 2026-12-05: 2x2 three-plane parallax rig with clean plane separation and
anatomical channeling arm/torso transitions. Run from the repo root:

    python -P art/bosses/fungimancer/make_fungimancer_art.py [--preview FILE] [--planes FILE]
"""
import argparse
import math
import os
import sys
from collections import Counter

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "trashtr0m"))
sys.path.insert(0, HERE)
from rig import RAMP  # noqa: E402
from make_trashtr0m_art import export, to_image  # noqa: E402
import fungimancer_things as things  # noqa: E402
import fungimancer_fight as fight  # noqa: E402

OUT = "Content/Bosses/Fungimancer/"
BASE = os.path.join(HERE, "reference", "fungimancer_base_2026-11-23.png")
MODEL_CACHE = os.path.join(HERE, "fungimancer_model_1x.png")
COLUMNS = 4
AE, SM = RAMP["aether"], RAMP["steam"]

# ==========================================================================================================================
# 1. The model at half resolution
# ==========================================================================================================================
OUTLINE = {(8, 4, 6), (7, 11, 28)}
RIM = {(67, 221, 248), (74, 136, 244), (92, 172, 237), (36, 80, 141)}
SEAT_C = {(5, 32, 51), (10, 47, 71), (6, 67, 88), (8, 100, 114), (11, 135, 137), (12, 176, 161)}
SKIN_C = {(22, 36, 17), (25, 56, 10), (38, 79, 7), (52, 105, 7), (75, 138, 13), (112, 188, 34), (109, 121, 11), (39, 89, 58),
          (106, 155, 126)}
BELLY_C = {(56, 74, 54), (81, 99, 72), (106, 124, 89), (129, 146, 104), (130, 136, 89), (157, 174, 129), (167, 174, 123),
           (189, 202, 157), (191, 195, 140), (216, 218, 167), (223, 229, 187), (236, 240, 210), (146, 117, 86), (191, 168, 124),
           (104, 87, 110)}
RED_C = {(54, 5, 11), (84, 7, 16), (117, 10, 17), (151, 14, 21), (188, 24, 23), (229, 52, 26), (243, 129, 43), (201, 177, 44),
         (229, 191, 190)}
PINK_C = {(152, 21, 58), (216, 30, 62), (230, 38, 97)}
RAMPS = {
    "skin": ((25, 56, 10), (38, 79, 7), (52, 105, 7), (75, 138, 13), (112, 188, 34)),
    "belly": ((56, 74, 54), (106, 124, 89), (157, 174, 129), (191, 195, 140), (223, 229, 187), (236, 240, 210)),
    "red": ((84, 7, 16), (117, 10, 17), (151, 14, 21), (188, 24, 23), (229, 52, 26), (243, 129, 43)),
    "pink": ((117, 10, 17), (152, 21, 58), (216, 30, 62), (230, 38, 97)),
    "seat": ((10, 47, 71), (6, 67, 88), (8, 100, 114), (11, 135, 137), (12, 176, 161)),
}
DARK, SEAT_DARK = (8, 4, 6), (5, 32, 51)
SKIN_OUT, RED_OUT = (22, 36, 17), (54, 5, 11)
RIM_OF = {"skin": SKIN_OUT, "belly": SKIN_OUT, "red": RED_OUT, "pink": RED_OUT, "seat": SEAT_DARK}
OUTLINES = {DARK, SEAT_DARK, SKIN_OUT, RED_OUT}

C = {"K": DARK, "G": SKIN_OUT, "g": (25, 56, 10), "h": (38, 79, 7), "i": (52, 105, 7), "j": (75, 138, 13), "k": (112, 188, 34),
     "1": (56, 74, 54), "2": (106, 124, 89), "3": (157, 174, 129), "4": (191, 195, 140), "5": (223, 229, 187), "6": (236, 240, 210),
     "r": (84, 7, 16), "s": (117, 10, 17), "t": (151, 14, 21), "u": (188, 24, 23), "v": (229, 52, 26), "w": (243, 129, 43),
     "P": (152, 21, 58), "Q": (216, 30, 62), "R": (230, 38, 97), "n": SEAT_DARK, "A": (10, 47, 71), "B": (6, 67, 88),
     "C": (8, 100, 114), "D": (11, 135, 137), "E": (12, 176, 161), "y": (201, 177, 44), "W": (229, 191, 190), "m": RED_OUT}

HEAD = (
    "         KvusKK...",
    "         KvvKKKKK.",
    "  KKK...KuvKKw6ywK",
    " Ky6wKKKjkjiKywKvK",
    " KwKvKjkkjjiKwvKuK",
    "KKvutKjjjiiiKvuutK",
    "KjKKKjjiiiiiiKKKKh",
    "Kijjjiiiihhhhhhggg",
    ".KKKKKKKKKKKKhgggg",
    ".KKmWmmWmmKKKKgghh",
    ".K2KrQRQrK4443kkjj",
    ".K23KKKKK55545hiij",
)
HEAD_AT = (20, 5)
SEAT = (
    "AAAAABBnAAn.",
    "BBCCCBBBBAAn",
    "BCDDCCBBBAAn",
    "BCDDCCBBBAAn",
    "BCCCCBBBAnn.",
    "BBCBBAAn....",
)
SEAT_AT = (49, 45)

MOUTH_AT = (20, 13)
MOUTH = {
    2: (".KKKKKKKKKKKKhgggg",
        ".KKmWmmWmmmKKKgghh",
        ".K2KmmmmmmmK43kkjj",
        ".K23KrQRQrK545hiij",
        "  .2KKKKKK5554    "),
    3: (".KKKKKKKKKKKKhgggg",
        ".KKmWmmWmmmmKKgghh",
        ".K2KmmmmmmmmK3kkjj",
        ".K23KmmmmmmK545hii",
        "  .23KrrrrK5554   ",
        "   .3KKKKK55      "),
}
BLINK = {(22, 8): "jjj", (22, 9): "KKK", (22, 10): "iii", (33, 7): "kjjj", (33, 8): "jjjj", (33, 9): "KKKK", (33, 10): "iiii"}
TIGHT = {(22, 8): "jjj", (22, 9): "KKK", (22, 10): "KiK", (33, 7): "jjjj", (33, 8): "KjjK", (33, 9): "KKKK", (33, 10): "iKKi"}
EYES = ((22, 8, 25, 11), (33, 7, 37, 11))
EYE_GLOW = {C["w"], C["v"], C["u"], C["t"], C["y"], C["6"]}


def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def material(c, y):
    if c in OUTLINE:
        return "out"
    if c in RIM:
        return "rim"
    if c in SEAT_C:
        return "seat" if y >= 84 else "rim"
    if c in SKIN_C:
        return "skin"
    if c in PINK_C:
        return "pink"
    if c in RED_C:
        return "red"
    return "belly"


def stamp(px, at, rows):
    x0, y0 = at
    for j, r in enumerate(rows):
        for i, ch in enumerate(r):
            if ch == ".":
                px.pop((x0 + i, y0 + j), None)
            elif ch != " ":
                px[(x0 + i, y0 + j)] = C[ch]


def half_model():
    if not os.path.exists(BASE) and os.path.exists(MODEL_CACHE):
        im = Image.open(MODEL_CACHE).convert("RGBA")
        p = im.load()
        px = {(x, y): p[x, y][:3] for y in range(im.height) for x in range(im.width) if p[x, y][3]}
        return px, im.size
    im = Image.open(BASE).convert("RGBA")
    p = im.load()
    bw, bh = im.size
    lab = {(x, y): (material(p[x, y][:3], y), p[x, y][:3]) for y in range(bh) for x in range(bw) if p[x, y][3]}
    for _ in range(3):
        for (x, y), (m, c) in list(lab.items()):
            if m != "rim":
                continue
            near = [lab.get((x + dx, y + dy)) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
            mats = [n for n in near if n and n[0] not in ("rim", "out")]
            if len(mats) >= 4:
                m2 = Counter(n[0] for n in mats).most_common(1)[0][0]
                lab[(x, y)] = (m2, Counter(n[1] for n in mats if n[0] == m2).most_common(1)[0][0])
    w0, h0 = (bw + 1) // 2 + 2, (bh + 1) // 2 + 2
    mat, level, dark = {}, {}, {}
    for Y in range(h0):
        for X in range(w0):
            subs = [lab.get((2 * (X - 1) + i, 2 * (Y - 1) + j)) for j in (0, 1) for i in (0, 1)]
            subs = [s for s in subs if s and s[0] != "rim"]
            mats = [s for s in subs if s[0] != "out"]
            nd = len(subs) - len(mats)
            dark[(X, Y)] = nd
            if not mats:
                continue
            top = Counter(s[0] for s in mats).most_common(1)[0][0]
            thin = top in ("red", "pink")
            if len(mats) < (1 if thin else 2) or (len(mats) == 1 and nd >= 2 and not thin):
                continue
            mat[(X, Y)] = top
            cs = [s[1] for s in mats if s[0] == top]
            level[(X, Y)] = sum(lum(c) for c in cs) / len(cs)
    idx = {q: min(range(len(RAMPS[m])), key=lambda i: abs(lum(RAMPS[m][i]) - level[q])) for q, m in mat.items()}
    for _ in range(2):
        new = {}
        for (x, y), m in mat.items():
            near = [idx[(x + dx, y + dy)] for dx in (-1, 0, 1) for dy in (-1, 0, 1) if mat.get((x + dx, y + dy)) == m]
            best, n = Counter(near).most_common(1)[0]
            new[(x, y)] = best if n >= 4 and idx[(x, y)] != best and near.count(idx[(x, y)]) <= 1 else idx[(x, y)]
        idx = new
    px = {q: RAMPS[m][idx[q]] for q, m in mat.items()}
    for (x, y), m in mat.items():
        if dark.get((x, y), 0) >= 2 and any(mat.get(q) not in (None, m) for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))):
            px[(x, y)] = RIM_OF[m]
    for (x, y), m in list(mat.items()):
        for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if q not in mat and q not in px:
                px[q] = RIM_OF[m]
    stamp(px, HEAD_AT, HEAD)
    stamp(px, SEAT_AT, SEAT)
    for (x, y), c in list(px.items()):
        if c == DARK and any(q not in px for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))):
            near = Counter(material(px[q], 99 if px[q] in SEAT_C else 0) for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))
                           if q in px and px[q] not in OUTLINES)
            m = near.most_common(1)[0][0] if near else "skin"
            px[(x, y)] = RIM_OF.get(m, RIM_OF["skin"])
    return px, (w0, h0)


MODEL, (W0, H0) = half_model()

# ==========================================================================================================================
# 2. The planes (cleanly separated so neither parallax nor channeling leaves any arm residue on the body)
# ==========================================================================================================================
REDS = set(RAMPS["red"]) | {C["y"], C["W"], C["m"]}
PINKS = set(RAMPS["pink"])
SKINS = set(RAMPS["skin"])
BREATH_SPLIT = 26
HAND_TOP = 15
SHOULDER = 28


def far_arm(x, y):
    """The raised left (far) arm and casting hand, including the thumb/palm right-edge outline at x == 20 (y 5..11) so
    moving the hand left never leaves dark outline pixels stranded beside the snout."""
    if y <= 4 and x <= 21:
        return True
    if x == 20 and 5 <= y <= 11:
        return True
    return y <= SHOULDER and x <= (21 if y >= 20 else 19)


def is_dorsal_frill_tip(x, y, c):
    """The red dorsal frill tips on the back of his head/neck (never part of the near arm)."""
    if c not in REDS and c not in OUTLINES:
        return False
    return (y <= 18 and x >= 52) or (y in (19, 20) and x >= 58)


def resting_near_arm(x, y, c):
    """The COMPLETE resting near arm: both the pink/red forearm & hand resting across his chest (x 39..51, y 18..32) AND
    the bent green upper arm & elbow jutting out to x = 62 (x 49..62, y 19..30). Hind webbed foot (y >= 33) stays on MID
    with the mushroom pad it stands on so parallax never slides toes off the ankle."""
    if is_dorsal_frill_tip(x, y, c):
        return False
    if y == 18:
        return 48 <= x <= 51
    if y == 19:
        return 47 <= x <= 55
    if y == 20:
        return 47 <= x <= 58
    if 21 <= y <= 28:
        return 44 <= x <= 62
    if y == 29:
        return 40 <= x <= 62
    if y == 30:
        return 39 <= x <= 61
    if y == 31:
        return 39 <= x <= 47
    if y == 32:
        return 41 <= x <= 42
    return False


# Right-side back/ribcage outer X per row (y 18..32) when the resting arm is lifted off the torso:
# smoothly connects the neck under the frills (52 at y=18) down into the hip (57 at y=31..32).
TORSO_RIGHT = {
    18: 51,
    19: 52,
    20: 53,
    21: 54,
    22: 54,
    23: 55,
    24: 55,
    25: 55,
    26: 56,
    27: 56,
    28: 56,
    29: 56,
    30: 57,
    31: 57,
    32: 57,
}


def sculpt_clean_torso(mid):
    """Fills and reshapes the torso under the resting near arm (y = 18..32) so MID has a clean, anatomically rounded
    pale-belly-to-green-ribcage transition with ZERO leftover red/pink/outline arm pixels."""
    # Remove the two tiny stray orange reduction specks on the upper belly
    for stray in ((41, 18), (43, 21)):
        if stray in mid:
            mid[stray] = C["3"]

    for y, xr in TORSO_RIGHT.items():
        # Clear any pixel past xr on this row except dorsal frill tips
        for x in range(38, W0):
            c = mid.get((x, y))
            if c is not None and not is_dorsal_frill_tip(x, y, c) and x > xr:
                del mid[(x, y)]

        # Belly-to-green-side boundary curves gently with the ribcage
        skin_start = xr - (6 if y <= 21 else 7 if y <= 28 else 8)
        for x in range(38, xr + 1):
            cur = mid.get((x, y))
            if cur is not None and is_dorsal_frill_tip(x, y, cur):
                continue
            # Preserve clean existing belly pixels on the left unless missing or contaminated by arm colours/outlines
            contaminated = cur is None or cur in REDS or cur in PINKS or cur in OUTLINES
            if x < skin_start - 3 and not contaminated:
                continue

            if x == xr:
                mid[(x, y)] = C["G"]
            elif x >= xr - 2:
                mid[(x, y)] = C["g"]
            elif x >= xr - 4:
                mid[(x, y)] = C["h"]
            elif x >= skin_start:
                mid[(x, y)] = C["i"] if x >= skin_start + 1 else C["j"] if y <= 25 else C["2"]
            elif x == skin_start - 1:
                mid[(x, y)] = C["2"] if y >= 28 else C["3"]
            elif x == skin_start - 2:
                mid[(x, y)] = C["3"] if y >= 29 else C["4"]
            else:
                if contaminated:
                    mid[(x, y)] = C["4"] if y <= 23 or y >= 29 else C["5"]


def split_planes():
    far, mid, near = {}, {}, {}
    for (x, y), c in MODEL.items():
        if far_arm(x, y):
            far[(x, y)] = c
        elif resting_near_arm(x, y, c):
            near[(x, y)] = c
        else:
            mid[(x, y)] = c

    # Rebuild the clean torso underneath the resting near arm on MID (eliminates all idle & channeling residue)
    sculpt_clean_torso(mid)

    # Carry the far arm 4 px under the shoulder behind MID so camera parallax never opens a gap
    for y in range(17, SHOULDER + 1):
        edge = [x for (x, yy) in far if yy == y]
        if not edge:
            continue
        xr = max(edge)
        c = far.get((xr - 1, y), far[(xr, y)])
        for k in range(1, 5):
            if (xr + k, y) in mid:
                far.setdefault((xr + k, y), c if c not in OUTLINES else C["g"])
    return far, mid, near


FAR0, MID0, NEAR0 = split_planes()


def build_raised_near_arms():
    """Builds the anatomically connected raised & mid-swing poses for the near (right) arm during Channel & Prism:
    - Mirrors the far casting forearm & open red hand (green forearm, crimson hand) onto the right side
    - Connects it seamlessly to a rounded green deltoid/shoulder emerging from UNDER the dorsal red frills (y >= 19)
      with no harsh vertical cut across the chest or frills."""
    axis, dy = 70, -4
    raised = {}
    for (x, y), c in FAR0.items():
        if x > 18:
            continue
        rx, ry = axis - x, y + dy
        # Keep only the forearm and open red hand above the elbow (ry <= 18); sculpt the elbow & shoulder cleanly below
        if ry <= 18:
            raised[(rx, ry)] = c

    # Sculpted curved shoulder + bicep + upward elbow (y = 17..24) emerging naturally from the right upper ribcage (x 50..62)
    shoulder_rows = {
        17: (56, "GijjkiiG"),
        18: (55, "GhijjkiiG"),
        19: (51, "jiihijjjihG"),
        20: (50, "ijjihijjiiG"),
        21: (50, "iihhhiiiiGG"),
        22: (51, "ihggggghhG"),
        23: (52, "hgggggggG"),
        24: (53, "GGGGGGGG"),
    }
    for y, (x0, row) in shoulder_rows.items():
        for i, ch in enumerate(row):
            raised[(x0 + i, y)] = C[ch]

    # Mid-swing pose (used for ArmsUp1 and ArmsDown0): forearm & open red hand swept halfway up at shoulder/head height,
    # anchored to the exact same shoulder under the dorsal frills!
    swing_up = {}
    for (x, y), c in FAR0.items():
        if x <= 18 and y <= 16:
            # Shift hand slightly further out and lower (midway between chest rest and full skyward raise)
            rx, ry = (72 - x), y + 4
            swing_up[(rx, ry)] = c
    swing_bridge = {
        19: (51, "jiihhGGGG"),
        20: (50, "ijjiihjjiiG"),
        21: (50, "iihhijjkjiGG"),
        22: (51, "ihghijjjihG"),
        23: (51, "hggghiiiihG"),
        24: (52, "ggggghhhhG"),
        25: (53, "GGGGGGGGG"),
    }
    for y, (x0, row) in swing_bridge.items():
        for i, ch in enumerate(row):
            swing_up[(x0 + i, y)] = C[ch]

    # Slight follow-through difference for ArmsDown0 (1 px lower hand)
    swing_down = {}
    for (x, y), c in swing_up.items():
        swing_down[(x, y + (1 if y <= 18 else 0))] = c
    for x in range(56, 63):
        if (x, 20) in swing_down and (x, 19) not in swing_down:
            swing_down[(x, 19)] = swing_down[(x, 20)]

    return raised, swing_up, swing_down


NEAR_RAISED, NEAR_SWING_UP, NEAR_SWING_DOWN = build_raised_near_arms()
RAISED_HAND = (70 - 13, 2 - 4)


# ==========================================================================================================================
# 3. Poses
# ==========================================================================================================================
MARGIN_X, MARGIN_TOP, MARGIN_BOTTOM = 4, 9, 1
W, H = W0 + 2 * MARGIN_X, H0 + MARGIN_TOP + MARGIN_BOTTOM
SEAT_MID_X = 34
OX, OY = MARGIN_X + SEAT_MID_X, MARGIN_TOP + H0 - 1
THROAT = (28.0, 18.0)
MOUTH_PT = (26.0, 14.0)
HAND_POINT = (13, 2)
SPROUTS = ((21, 23), (36, 21), (28, 31), (44, 27), (17, 34), (49, 15), (31, 40))
SPROUT_CAP, SPROUT_LIGHT, SPROUT_STALK = C["E"], (67, 221, 248), C["W"]


class Pose:
    def __init__(self, breath=0, hand=(0, 0), magic=0, blink=None, sac=0.0, mouth=1, sprouts=0, frills=0, chest=0, near_up=0,
                 tremble=0):
        self.breath, self.hand, self.magic, self.blink, self.sac = breath, hand, magic, blink, sac
        self.mouth, self.sprouts, self.frills, self.chest = mouth, sprouts, frills, chest
        self.near_up = near_up            # 0 resting, 1 swinging up, 2 raised, 3 swinging down
        self.tremble = tremble            # 0/1: both raised hands tremble 1 px up


def lift_upper(plane, b, keep_lower=True):
    """A breath: the plane's pixels above BREATH_SPLIT rise b px; the split row is repeated under them."""
    if not b:
        return dict(plane)
    out = {}
    for (x, y), c in plane.items():
        if y < BREATH_SPLIT:
            out[(x, y - b)] = c
        elif keep_lower:
            out[(x, y)] = c
    for (x, y), c in plane.items():
        if y == BREATH_SPLIT:
            for k in range(1, b + 1):
                out.setdefault((x, y - k), c)
    return out


def move_hand(plane, dx, dy):
    """Pivots the raised far hand & vertical forearm (x <= 15 or y <= 19) cleanly from the elbow while keeping the
    horizontal upper arm (x >= 16, y >= 20) solid and tear-free."""
    if not (dx or dy):
        return dict(plane)
    out = {}
    elbow_y = 22
    span = elbow_y - HAND_TOP
    for (x, y), c in sorted(plane.items(), key=lambda kv: -kv[0][1]):
        if y <= HAND_TOP:
            f = 1.0
        elif y <= elbow_y and x <= 16:
            f = max(0.0, (elbow_y - y) / span)
        elif x <= 18 and y <= 25:
            # Gentle elbow follow without shearing horizontal bicep rows apart
            f = 0.25 if (y <= 22 and dy < -2) else 0.0
        else:
            f = 0.0
        out[(x + int(round(dx * f)), y + int(round(dy * f)))] = c

    # Close any 1-2 px vertical gap opened along the forearm/wrist when dy < 0
    for _ in range(2):
        for x in range(6, 20):
            for y in range(HAND_TOP - 5, elbow_y + 2):
                if (x, y) not in out and (x, y - 1) in out and (x, y + 1) in out:
                    out[(x, y)] = out[(x, y + 1)]
    return out


def tremble_near_raised(plane, dy):
    """Lifts the raised near hand & forearm by `dy` px while keeping the shoulder (y >= 19) anchored on the torso."""
    if not dy:
        return dict(plane)
    out = {}
    for (x, y), c in sorted(plane.items(), key=lambda kv: kv[0][1]):
        shift = dy if y <= 16 else 0
        out[(x, y - shift)] = c
    for x in range(53, 64):
        for y in range(14, 19):
            if (x, y) not in out and (x, y - 1) in out and (x, y + 1) in out:
                out[(x, y)] = out[(x, y + 1)]
    return out


def frill_wave(plane, k):
    """The dorsal frills' tips wave upward on a breath without leaving disconnected tip pixels."""
    if not k:
        return dict(plane)
    out = {}
    for (x, y), c in plane.items():
        if is_dorsal_frill_tip(x, y, c):
            out[(x, y - (k + (1 if x >= 57 else 0)))] = c
    for (x, y), c in plane.items():
        if not is_dorsal_frill_tip(x, y, c):
            out.setdefault((x, y), c)
    return out


def ellipse(cx, cy, rx, ry):
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1.0:
                yield (x, y)


def sac(plane, s, lift):
    if s <= 0:
        return
    rx, ry = 2.5 + 3.5 * s, 1.5 + 2.5 * s
    cx, cy = THROAT[0], THROAT[1] - lift + 0.5 + 1.5 * s
    pts = set(ellipse(cx, cy, rx, ry))
    for (x, y) in pts:
        u, v = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
        edge = any(q not in pts for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))
        lit = -(u * 0.6 + v * 0.8)
        plane[(x, y)] = (DARK if edge and v > -0.35 else C["3"] if edge else C["6"] if lit > 0.5 else C["5"] if lit > 0.0
                         else C["4"] if lit > -0.45 else C["3"])


def face(plane, p, lift):
    if p.mouth in MOUTH:
        stamp_shift(plane, MOUTH_AT, MOUTH[p.mouth], lift)
    lids = TIGHT if p.blink == "tight" else BLINK if p.blink else None
    if lids:
        for (x, y), row in lids.items():
            for i, ch in enumerate(row):
                plane[(x + i, y - lift)] = C[ch]


def stamp_shift(plane, at, rows, lift):
    stamp(plane, (at[0], at[1] - lift), rows)


def magic(glow, level, hand):
    cx, cy = HAND_POINT[0] + hand[0], HAND_POINT[1] + hand[1]
    n = 7 + 6 * level
    for i in range(n):
        a = i * 2.39996 + level * 0.7
        r = 1.0 + (i / n) ** 0.6 * (2.0 + 1.5 * level)
        q = (int(round(cx + math.cos(a) * r)), int(round(cy + math.sin(a) * r)))
        glow[q] = SM[3] if r < 1.6 else AE[3] if i % 3 else AE[2]


def sprouts(plane, glow, n, lift):
    shape = ((0, -2, SPROUT_CAP, True), (-1, -1, SPROUT_CAP, True), (0, -1, SPROUT_LIGHT, True), (1, -1, SPROUT_CAP, True),
             (-2, -1, DARK, False), (2, -1, DARK, False), (-1, 0, DARK, False), (0, 0, SPROUT_STALK, False),
             (1, 0, DARK, False), (0, 1, SPROUT_STALK, False))
    for (x, y) in SPROUTS[:n]:
        y -= lift if y < BREATH_SPLIT else 0
        for (dx, dy, c, g) in shape:
            plane[(x + dx, y + dy)] = c
            if g:
                glow[(x + dx, y + dy)] = c


def reshape_raised_shoulder(mid, b):
    """Slightly lifts and rounds the right upper ribcage/axilla on MID when the near arm is swung up or raised so the
    body contour naturally follows the upward pull of the arm."""
    for (x, y, ch) in ((52, 18, "i"), (53, 18, "h"), (54, 18, "G"),
                       (53, 19, "i"), (54, 19, "h"), (55, 19, "G")):
        mid[(x, y - b)] = C[ch]
    # Tuck the lower lateral ribcage in 1 px at y = 26..29 so the chest looks stretched upward during channeling
    for y in (26, 27, 28, 29):
        if (56, y) in mid:
            del mid[(56, y)]
            mid[(55, y)] = C["G"]
            mid[(54, y)] = C["g"]


def frame(p):
    """One frame -> (far, mid, near, glow), each {(x, y): rgb} in the cell (margins added)."""
    b = p.breath
    far = move_hand(lift_upper(FAR0, b), *p.hand)
    mid = frill_wave(lift_upper(MID0, b), p.frills)

    if p.near_up == 0:
        # Entire resting arm rides the upper-body breath cleanly as one unit (zero detached outlines or mid residue)
        shift_y = b + p.chest
        near = {(x, y - shift_y): c for (x, y), c in NEAR0.items()}
    else:
        reshape_raised_shoulder(mid, b)
        src = NEAR_RAISED if p.near_up == 2 else NEAR_SWING_UP if p.near_up == 1 else NEAR_SWING_DOWN
        if p.near_up == 2 and p.tremble:
            src = tremble_near_raised(src, p.tremble)
        near = {(x, y - b): c for (x, y), c in src.items()}

    sac(mid, p.sac, b)
    face(mid, p, b)
    glow = {}
    for (x0, y0, x1, y1) in EYES:
        for y in range(y0, y1):
            for x in range(x0, x1):
                c = mid.get((x, y - b))
                if c in EYE_GLOW and not p.blink:
                    glow[(x, y - b)] = c
    if p.magic:
        magic(glow, p.magic, (p.hand[0], p.hand[1] - b))
    if p.sprouts:
        sprouts(mid, glow, p.sprouts, b)
    sh = (MARGIN_X, MARGIN_TOP)
    return tuple({(x + sh[0], y + sh[1]): c for (x, y), c in d.items()} for d in (far, mid, near, glow))


FRAMES = (
    [("Idle0", Pose()), ("Idle1", Pose(hand=(-1, 0))), ("Idle2", Pose(breath=1, hand=(-1, -1))),
     ("Idle3", Pose(breath=1, hand=(-1, -1), frills=1)), ("Idle4", Pose(hand=(-1, 0), frills=1)), ("Idle5", Pose(blink=True))]
    + [("Cast0", Pose(hand=(1, 1))), ("Cast1", Pose(hand=(0, -1), magic=1)), ("Cast2", Pose(breath=1, hand=(0, -2), magic=2, chest=0)),
       ("Cast3", Pose(breath=1, hand=(-2, 0), mouth=2)), ("Cast4", Pose(hand=(-2, 1), mouth=2)), ("Cast5", Pose(hand=(-1, 0)))]
    + [("Croak0", Pose(sac=0.3)), ("Croak1", Pose(sac=0.7, breath=1)), ("Croak2", Pose(sac=1.0, breath=1)),
       ("Croak3", Pose(sac=0.8, mouth=3)), ("Croak4", Pose(sac=0.3))]
    + [("Fizzle0", Pose(blink="tight", mouth=2, hand=(1, 1))), ("Fizzle1", Pose(blink=True, mouth=3, hand=(2, 2)))]
    + [("Intro0", Pose(blink=True)), ("Intro1", Pose())]
    + [("Raise0", Pose(breath=1, hand=(0, -2), magic=1)), ("Raise1", Pose(breath=1, hand=(0, -4), magic=2, mouth=2))]
    + [("Shake0", Pose(breath=1, hand=(0, -4), magic=2)), ("Shake1", Pose(breath=1, hand=(1, -4), magic=2)),
       ("Shake2", Pose(breath=1, hand=(0, -3), magic=2)), ("Shake3", Pose(breath=1, hand=(1, -3), magic=2))]
    + [("Release0", Pose(hand=(-2, -2), mouth=2, magic=1))]
    + [("Lower0", Pose(hand=(-1, 0)))]
    + [("ArmsUp0", Pose(hand=(0, -1), chest=1)), ("ArmsUp1", Pose(breath=1, hand=(0, -3), near_up=1, mouth=2)),
       ("ArmsUp2", Pose(breath=1, hand=(0, -4), near_up=2, mouth=2))]
    + [("Hold0", Pose(breath=1, hand=(0, -4), near_up=2, mouth=2)), ("Hold1", Pose(breath=1, hand=(0, -5), near_up=2, mouth=2, tremble=1))]
    + [("ArmsDown0", Pose(hand=(0, -2), near_up=3)), ("ArmsDown1", Pose(hand=(-1, 0)))]
)
INDEX = {n: k for k, (n, _) in enumerate(FRAMES)}
SEQUENCES = ("Idle", "Cast", "Croak", "Fizzle", "Intro", "Raise", "Shake", "Release", "Lower", "ArmsUp", "Hold", "ArmsDown")


# ==========================================================================================================================
# 4. Outputs
# ==========================================================================================================================
def grid(images):
    rows = (len(images) + COLUMNS - 1) // COLUMNS
    out = Image.new("RGBA", ((W + 1) * COLUMNS, (H + 1) * rows), (0, 0, 0, 0))
    for k, px in enumerate(images):
        bx, by = (k % COLUMNS) * (W + 1), (k // COLUMNS) * (H + 1)
        for (x, y), c in px.items():
            if 0 <= x < W and 0 <= y < H:
                out.putpixel((bx + x, by + y), tuple(c) + (255,))
    return out


def composite(fr):
    out = {}
    for d in fr[:3]:
        out.update(d)
    return out


def write_rig(path):
    xs = sorted(x for (x, y) in MODEL if 12 <= y <= 47)
    left, right = xs[len(xs) // 40] + MARGIN_X - OX, xs[-len(xs) // 40] + MARGIN_X - OX + 1
    top = 6 + MARGIN_TOP - OY
    seq = []
    for name in SEQUENCES:
        n = sum(1 for (fn, _) in FRAMES if fn.startswith(name) and fn[len(name):].isdigit())
        seq.append("%s = %d, %sFrames = %d" % (name, INDEX[name + "0"], name, n))

    def rel(x, y):
        return int(round((x + MARGIN_X - OX) * 2)), int(round((y + MARGIN_TOP - OY) * 2))
    near = [rel(HAND_POINT[0] + p.hand[0], HAND_POINT[1] + p.hand[1] - p.breath) for (_, p) in FRAMES]
    near2 = [rel(RAISED_HAND[0], RAISED_HAND[1] - p.breath - p.tremble) if p.near_up == 2 else rel(44.0, 30.0 - p.breath)
             for (_, p) in FRAMES]
    mx, my = rel(*MOUTH_PT)
    tx, ty = rel(*THROAT)
    lines = [
        "// <auto-generated> by art/bosses/fungimancer/make_fungimancer_art.py - do not edit by hand. </auto-generated>",
        "namespace Cogpunk.Content.Bosses.Fungimancer",
        "{",
        "\t/// <summary>The Fungimancer's grid sheets (game px, facing left): its far, middle and near planes and its glow, equal",
        "\t/// cells in <see cref=\"Columns\"/> columns with 2 px right of and under each; the origin is under its seat's middle.",
        "\t/// Body*: its hitbox from the origin. Per frame, from the origin, facing left: NearX/NearY the raised (far) hand's",
        "\t/// fingertips (its spells leave them); Near2X/Near2Y the other hand (raised in the channel); Lift the breath (0/1 art",
        "\t/// px the upper body is raised: the overlays follow it). Mouth: the mouth's middle (the burp leaves it). Overlays (the",
        "\t/// burp's throat and mouth, the hypnotic eyes, the death's puff): their own cells and origins, drawn at the body's",
        "\t/// origin; Burp and Eyes cells come in two rows, lift 0 then lift 1.</summary>",
        "\tpublic static class FungimancerRigData",
        "\t{",
        "\t\tpublic const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Frames = %d, Columns = %d;"
        % (W * 2, H * 2, OX * 2, OY * 2, len(FRAMES), COLUMNS),
    ]
    for k in range(0, len(seq), 4):
        lines.append("\t\tpublic const " + "int " + ", ".join(seq[k:k + 4]) + ";")
    lines += [
        "\t\tpublic const int BodyLeft = %d, BodyRight = %d, BodyTop = %d, BodyBottom = 0;" % (left * 2, right * 2, top * 2),
        "\t\tpublic const int MouthX = %d, MouthY = %d, ThroatX = %d, ThroatY = %d;" % (mx, my, tx, ty),
        "\t\tpublic const int BurpCellW = %d, BurpCellH = %d, BurpOriginX = %d, BurpOriginY = %d, BurpFrames = %d;" % BURP_RIG,
        "\t\tpublic const int EyeCellW = %d, EyeCellH = %d, EyeOriginX = %d, EyeOriginY = %d, EyeFrames = %d;" % EYE_RIG,
        "\t\tpublic const int PuffCellW = %d, PuffCellH = %d, PuffOriginX = %d, PuffOriginY = %d, PuffFrames = %d;" % PUFF_RIG,
        "\t\tpublic static readonly short[] NearX = { %s };" % ", ".join(str(a) for a, _ in near),
        "\t\tpublic static readonly short[] NearY = { %s };" % ", ".join(str(b) for _, b in near),
        "\t\tpublic static readonly short[] Near2X = { %s };" % ", ".join(str(a) for a, _ in near2),
        "\t\tpublic static readonly short[] Near2Y = { %s };" % ", ".join(str(b) for _, b in near2),
        "\t\tpublic static readonly byte[] Lift = { %s };" % ", ".join(str(p.breath) for _, p in FRAMES),
        "\t}",
        "}",
        "",
    ]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    print("wrote", path)


FACE_BOX = (15, 11, 42, 29)
BURP_POSES = (dict(sac=0.4), dict(sac=0.8), dict(sac=1.15), dict(sac=0.6, mouth=3), dict(sac=0.2, mouth=2))


def crop_cell(px, box):
    x0, y0, x1, y1 = box
    cx0, cy0 = x0 + MARGIN_X, y0 + MARGIN_TOP - 1
    w, h = x1 - x0, y1 - y0 + 1
    cell = {(x - cx0, y - cy0): c for (x, y), c in px.items() if cx0 <= x < cx0 + w and cy0 <= y < cy0 + h}
    return cell, w, h, OX - cx0, OY - cy0


def burp_cells():
    rows = []
    for b in (0, 1):
        row = []
        for kw in BURP_POSES:
            mid = frame(Pose(breath=b, **kw))[1]
            row.append(crop_cell(mid, FACE_BOX))
        rows.append(row)
    return rows


RAINBOW = (RAMP["crimson"][4], RAMP["ember"][2], RAMP["ember"][3], RAMP["fel"][6], RAMP["emerald"][4], (67, 221, 248),
           RAMP["aether"][2], RAMP["amethyst"][4])
EYE_FRAMES = 8
EYE_BOX = (21, 6, 38, 12)


def ring_order(x0, y0, x1, y1):
    top = [(x, y0) for x in range(x0, x1)]
    right = [(x1 - 1, y) for y in range(y0 + 1, y1)]
    bottom = [(x, y1 - 1) for x in range(x1 - 2, x0 - 1, -1)]
    left = [(x0, y) for y in range(y1 - 2, y0, -1)]
    return top + right + bottom + left


def eye_cells():
    rows = []
    for b in (0, 1):
        row = []
        for k in range(EYE_FRAMES):
            px = {}
            for (x0, y0, x1, y1) in EYES:
                ring = ring_order(x0, y0, x1, y1)
                for i, (x, y) in enumerate(ring):
                    px[(x + MARGIN_X, y - b + MARGIN_TOP)] = RAINBOW[(i + k) % len(RAINBOW)]
                inner = [(x, y) for y in range(y0 + 1, y1 - 1) for x in range(x0 + 1, x1 - 1)]
                for (x, y) in inner:
                    px[(x + MARGIN_X, y - b + MARGIN_TOP)] = RAINBOW[(len(RAINBOW) - k + 3) % len(RAINBOW)]
            row.append(crop_cell(px, EYE_BOX))
        rows.append(row)
    return rows


def prism_eye_cells():
    rows = []
    for b in (0, 1):
        row = []
        for k in range(EYE_FRAMES):
            px = {}
            for (x0, y0, x1, y1) in EYES:
                for y in range(y0, y1):
                    for x in range(x0, x1):
                        px[(x + MARGIN_X, y - b + MARGIN_TOP)] = RAINBOW[((x - x0) + (y - y0) - k) % len(RAINBOW)]
                px[(x0 + MARGIN_X, y0 - b + MARGIN_TOP)] = SM[3]
                cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
                px[(cx + MARGIN_X, cy - b + MARGIN_TOP)] = DARK
            row.append(crop_cell(px, EYE_BOX))
        rows.append(row)
    return rows


PUFF_W, PUFF_H, PUFF_FRAMES = 84, 76, 8


def puff_cell(k, seed=11):
    import random
    rnd = random.Random(seed)
    blobs = [(rnd.uniform(-24, 24), rnd.uniform(-52, -4), rnd.uniform(12, 18), rnd.uniform(0, math.tau)) for _ in range(13)]
    grow = (0.35, 0.7, 1.0, 1.08, 1.12, 1.1, 0.98, 0.85)[k]
    thin = (0.0, 0.0, 0.0, 0.02, 0.08, 0.2, 0.38, 0.56)[k]
    ox, oy = PUFF_W // 2, PUFF_H - 4
    bands = (RAMP["amethyst"][2], RAMP["amethyst"][4], RAMP["amethyst"][5], RAMP["steam"][1], RAMP["steam"][2], RAMP["steam"][3])
    px = {}
    for y in range(PUFF_H):
        for x in range(PUFF_W):
            v = 0.0
            for (bx, by, r, ph) in blobs:
                cx = ox + bx * (0.7 + 0.3 * grow) + math.cos(ph + k * 0.6) * 1.5
                cy = oy + by * (0.6 + 0.4 * grow) + math.sin(ph + k * 0.6) * 1.5 - k * 1.2
                v = max(v, 1.0 - math.hypot(x + 0.5 - cx, y + 0.5 - cy) / (r * grow))
            n = 0.5 + 0.5 * math.sin(x * 0.45 + y * 0.31 + k * 0.9) * math.cos(x * 0.27 - y * 0.52 - k * 0.4)
            v = v * (0.85 + 0.15 * n) - thin
            if v <= 0.05:
                continue
            f = v * 8.0
            band = min(len(bands) - 1, int(f))
            if (x + y) % 2 == 0 and f - int(f) > 0.78 and band < len(bands) - 1:
                band += 1
            px[(x, y)] = bands[band]
    spr = random.Random(seed + 3)
    for i in range(18):
        q = (int(ox + spr.uniform(-30, 30) * grow), int(oy - 26 + spr.uniform(-26, 22) * grow))
        if q in px and (i + k) % 3:
            px[q] = RAMP["ember"][3] if i % 2 else (67, 221, 248)
    edge = {}
    for (x, y) in px:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if q not in px and 0 <= q[0] < PUFF_W and 0 <= q[1] < PUFF_H:
                edge[q] = RAMP["amethyst"][1]
    px.update(edge)
    return px


def overlay_sheet(rows, w, h):
    out = Image.new("RGBA", ((w + 1) * len(rows[0]), (h + 1) * len(rows)), (0, 0, 0, 0))
    for r, row in enumerate(rows):
        for k, cell in enumerate(row):
            for (x, y), c in cell[0].items():
                out.putpixel((k * (w + 1) + x, r * (h + 1) + y), tuple(c) + (255,))
    return out


_burp = burp_cells()
_eyes = eye_cells()
_prism_eyes = prism_eye_cells()
BURP_RIG = (_burp[0][0][1] * 2, _burp[0][0][2] * 2, _burp[0][0][3] * 2, _burp[0][0][4] * 2, len(BURP_POSES))
EYE_RIG = (_eyes[0][0][1] * 2, _eyes[0][0][2] * 2, _eyes[0][0][3] * 2, _eyes[0][0][4] * 2, EYE_FRAMES)
PUFF_RIG = (PUFF_W * 2, PUFF_H * 2, (PUFF_W // 2) * 2, (PUFF_H - 4) * 2, PUFF_FRAMES)


def crop(px, keep):
    sel = {q: c for q, c in px.items() if keep(q[0] - MARGIN_X, q[1] - MARGIN_TOP)}
    xs, ys = [x for x, _ in sel], [y for _, y in sel]
    return to_image(sel, min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1)


def export_all():
    frames = [frame(p) for _, p in FRAMES]
    export(grid([f[0] for f in frames]), OUT + "Fungimancer_Far.png")
    export(grid([f[1] for f in frames]), OUT + "Fungimancer.png")
    export(grid([f[2] for f in frames]), OUT + "Fungimancer_Near.png")
    export(grid([f[3] for f in frames]), OUT + "Fungimancer_Glow.png")
    write_rig(OUT + "FungimancerRigData.cs")
    base = composite(frames[0])
    export(crop(base, lambda x, y: 19 <= x <= 38 and 3 <= y <= 17), OUT + "Fungimancer_Head_Boss.png")
    export(overlay_sheet(_burp, _burp[0][0][1], _burp[0][0][2]), OUT + "Fungimancer_Burp.png")
    export(overlay_sheet(_eyes, _eyes[0][0][1], _eyes[0][0][2]), OUT + "Fungimancer_Eyes.png")
    export(overlay_sheet(_prism_eyes, _prism_eyes[0][0][1], _prism_eyes[0][0][2]), OUT + "Fungimancer_PrismEyes.png")
    puff = Image.new("RGBA", (PUFF_W, (PUFF_H + 1) * PUFF_FRAMES), (0, 0, 0, 0))
    for k in range(PUFF_FRAMES):
        for (x, y), c in puff_cell(k).items():
            puff.putpixel((x, k * (PUFF_H + 1) + y), tuple(c) + (255,))
    export(puff, OUT + "Fungimancer_Puff.png")
    export(_shared_bag("Fungimancer"), OUT + "Items/FungimancerBag.png")
    export(things.summon_item(), OUT + "Items/RainbowMushroom.png")
    export(things.tile_sheet(), OUT + "Tiles/RainbowMushroomTile.png")
    fight.export_fight(OUT)
    return frames


def sheet_preview(frames, path, sc=4, cols=6, names=None):
    rows = (len(frames) + cols - 1) // cols
    out = Image.new("RGBA", (cols * (W * sc + 8) + 8, rows * (H * sc + 8) + 8), (24, 24, 30, 255))
    for k, fr in enumerate(frames):
        im = Image.new("RGBA", (W, H), (30, 34, 60, 255) if k % 2 == 0 else (52, 58, 84, 255))
        for d in fr[:3]:
            for (x, y), c in d.items():
                if 0 <= x < W and 0 <= y < H:
                    im.putpixel((x, y), tuple(c) + (255,))
        out.alpha_composite(im.resize((W * sc, H * sc), Image.NEAREST), (8 + (k % cols) * (W * sc + 8), 8 + (k // cols) * (H * sc + 8)))
    out.save(path)
    print("preview", path)


def planes_preview(fr, path, sc=6):
    def comp(dfar, dnear):
        out = {}
        for (x, y), c in fr[0].items():
            out[(x + dfar, y)] = tuple(int(v * 0.88) for v in c)
        out.update(fr[1])
        for (x, y), c in fr[2].items():
            out[(x + dnear, y)] = c
        return out
    panels = (fr[0], fr[1], fr[2], comp(0, 0), comp(-1, 1), comp(1, -1))
    out = Image.new("RGBA", (len(panels) * (W * sc + 8) + 8, H * sc + 16), (24, 24, 30, 255))
    for k, d in enumerate(panels):
        im = Image.new("RGBA", (W, H), (30, 34, 60, 255))
        for (x, y), c in d.items():
            if 0 <= x < W and 0 <= y < H:
                im.putpixel((x, y), tuple(c) + (255,))
        out.alpha_composite(im.resize((W * sc, H * sc), Image.NEAREST), (8 + k * (W * sc + 8), 8))
    out.save(path)
    print("planes", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--planes")
    ap.add_argument("--no-export", action="store_true")
    args = ap.parse_args()
    frames = [frame(p) for _, p in FRAMES] if args.no_export else export_all()
    if args.preview:
        sheet_preview(frames, args.preview)
    if args.planes:
        planes_preview(frames[0], args.planes)
    print("cell %d x %d (1x), %d frames, model %d x %d" % (W, H, len(FRAMES), W0, H0))


def _shared_bag(name):
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "make_boss_bags.py")
    spec = importlib.util.spec_from_file_location("make_boss_bags", path)
    bags = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bags)
    return bags.bag(name)


if __name__ == "__main__":
    main()
