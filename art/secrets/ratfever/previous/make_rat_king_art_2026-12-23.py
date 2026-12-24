"""The Rat King, the Rat Fever's boss (D4), 0.67.0. Run from the repo root:

    python -P art/secrets/ratfever/make_rat_king_art.py [--preview FILE [--range 0-20] [--scale 4]] [--no-export]

User, 2026-12-23: "This invasion should have a boss at the end ... after defeating the boss of the invasion event (the rat king)". The
thief's king: a rat three times the player's height and twice as wide, one eye scarred, a torn ear, two long teeth, a gold crown with a
cog's teeth, an ermine collar over a crimson cape, a violet pinstriped waistcoat straining on its gold buttons, a chain of office, bare
pink feet; the folk tale's knot of rats hangs on the end of his tail. In his hand: The Shitgun (shitgun.py).

The heavy forms (belly, cape, collar, sleeves) are modelled with art/templates/sculpt.py (one light from the top-left), the head, ears,
crown, hands, feet, chain and gun are pixel maps placed by hand (art/templates/partkit.py). Facing left, three planes (far: tail, far leg
and arm; middle: cape, body, head; near: near leg, the gun arm). The poses move whole maps by whole pixels. The gun arm for aiming is a
sheet of its own, one cell an angle (RatKing_Gun), over body frames drawn without it.

Outputs: Content/Secrets/RatFever/Boss/RatKing.png, _Far, _Near, _Gun, _Head_Boss, RatKingRigData.cs, RatKing_Tiny.png (the little rats of
his tide), Projectiles: RatCheese.png, RatCheeseWedge.png, RatWave.png; Gores/RatKing_Gore*.png.
"""
import argparse
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("../../templates", "../../bosses/trashtr0m", "..", "."):
    sys.path.insert(0, os.path.join(HERE, d))
import sculpt  # noqa: E402
import shitgun  # noqa: E402
from make_witch_art import Drape  # noqa: E402
from partkit import Cells, Kit, bend, check, cropped, export, flat, image, sheet_preview, smooth  # noqa: E402,F401
from rig import RAMP  # noqa: E402
from sculpt import Ell, Frame, Part, Tube  # noqa: E402

OUT = "Content/Secrets/RatFever/"
JG, IV, BL, EM, IR, ST, SM, HI, OK, DE, CR, GI, RO, AM = (RAMP[k] for k in (
    "jadey_gold", "ivory", "bloom", "ember", "iron", "steel", "steam", "hide", "oak", "denim", "crimson", "gilt", "rogue", "amber"))
FUR = [JG[0], IV[1], JG[1], JG[2], JG[3], JG[5]]
# fur 0-5; pinks A-G; gold U-Z (dark to light); eye y Y k; teeth w W; red N P Q; steel h i j; black specks s
KEY = {str(i): FUR[i] for i in range(6)}
KEY.update(zip("ABCDEFG", BL))
KEY.update(y=EM[3], Y=SM[3], k=IR[0], w=IV[5], W=IV[4], s=IR[1])
KEY.update(zip("UVWXYZ", (GI[0], GI[2], GI[4], GI[6], GI[7], GI[8])))
KEY.update(N=CR[1], P=CR[3], Q=CR[5])
KEY.update(zip("hij", (ST[5], ST[7], ST[8])))
KIT = Kit(KEY, [FUR, BL, GI, CR, ST, IV, RO, DE, OK, AM], glow="y")

HEAD = check((
    "............0000000000.........",
    "..........0055544444330........",
    ".........055544444443333.......",
    "........05555444434443332......",
    ".......0555444444433443322000..",
    "......05500044344443334332222 0".replace(" ", "2"),
    ".....0554E0000443443333323222 0".replace(" ", "2"),
    "....0554kEyyy0004434333332232 0".replace(" ", "1"),
    "...055440EkyyY00433343333222210",
    ".BB55444E0000440443333322322110",
    "BCB554443E3444443333332223221 0".replace(" ", "1"),
    "BBC5444433E223343334322332211 0".replace(" ", "1"),
    "0BB44553333222233332232222211 0".replace(" ", "1"),
    ".044334553221113322222222211100",
    "..00wwW3555300001332223222110..",
    "...0wwXPPP553N000322232222110..",
    "...0ww0PQPPPPN0003222222211 0..".replace(" ", "1"),
    "....00.0PPPN00033222222111 00..".replace(" ", "1"),
    ".....005000022222232211 1100...".replace(" ", "1"),
    "......00323222222211111 00.....".replace(" ", "1"),
    "........0022221111111100.......",
    "..........000000000000.........",
), "HEAD")
HEAD_ROAR = check((                              # his mouth wide open: howling, bursting out, hit
    "............0000000000.........",
    "..........0055544444330........",
    ".........055544444443333.......",
    ".......005555444434443332......",
    ".....00555544444443344332 2000.".replace(" ", "2"),
    "...005554400044344433343322222 ".replace(" ", "0"),
    ".BB55544E000004434433333232222 ".replace(" ", "0"),
    "BCB5544EkkyyY0044343333322322 0".replace(" ", "1"),
    "BBC5444E0000004443334333322221 ".replace(" ", "0"),
    "0BB4444E343444433333332232211 0".replace(" ", "1"),
    ".00wwW0000002233433322332211 10".replace(" ", "1"),
    "..0wwXPPPPPP00322332232222211 0".replace(" ", "1"),
    "..0ww0PPQQPPPN0322222222221110.",
    "...00.NPQQQQPPN032222322211 10.".replace(" ", "1"),
    "......0NPPQQPPN03222222221110..",
    "......00NPPPPN003222222211 10..".replace(" ", "1"),
    ".....0Xw0NNNN0033222222111 0...".replace(" ", "1"),
    ".....05ww0000332223222111 00...".replace(" ", "1"),
    "......0553333322222221111 0....".replace(" ", "1"),
    ".......003222222222111 1100....".replace(" ", "1"),
    ".........0022222111111 00......".replace(" ", "1"),
    "...........00000000000.........",
), "HEAD_ROAR")
SQUINT = check((                                 # his eye screwed shut (over the eye): hurt, dying
    "4400000.",
    "40000000",
    "44044400",
    "4444440.",
), "SQUINT")
EAR = check((
    "....00000.....",
    "..005544300...",
    ".05544333320..",
    "0544DEEED3320.",
    "054DEFFFED330.",
    "044EFGFFFED30.",
    "04EFFFFFEED20.",
    "04EFFFFEED00..",
    "03EFFFEEDC20..",
    "03DEFEEDDCC20.",
    ".02DDDDDCC120.",
    ".022DDDCC1120.",
    "..02222211 0..".replace(" ", "1"),
    "....000000....",
), "EAR")
CROWN = check((
    "....UU.........UU....",
    "...UYXU..UUU..UYXU...",
    ".UUUXWU.UYYXU.UXWU.UU",
    "UYXUXWUUUYXWUUUXWUUXU",
    "UXXYYXXYYXXWWYXXWWXVU",
    ".UXYXXWWXXXWWWXWWWVU.",
    ".UYXXNPXXXhjXXXNPWVU.",
    ".UXXXPQXXXijWXXPQWVU.",
    ".UXYYXXXXXXWWWWWWVVU.",
    ".UWWWWVVWWWWVVWWWVVU.",
    "..UUUUUUUUUUUUUUUUU..",
), "CROWN")
FOOT = check((
    "......0000000..",
    "....005443220..",
    "..00EEDDDCC110.",
    ".0FE0FED0DDCB0.",
    "0FED0EDC0DCCB0.",
    "0DCB0DCB0CCBB0.",
    ".AAAAAAAAAAAA..",
), "FOOT")
HAND = check((                                   # a fist round a grip, a gold ring on it
    "..0000..",
    ".054430.",
    "0554XY30",
    "0540XW20",
    "0430330.",
    "03202200",
    ".000000.",
), "HAND")
FINGERS = check((                                # the far hand's fingers, round the fore-end from below
    ".0.00.0.",
    "05054043",
    "04043032",
    "04443320",
    ".043320.",
    "..0000..",
), "FINGERS")
CLAW = check((                                   # an open hand, its claws out
    "W.W.W...",
    "05454300",
    "04543332",
    ".0443320",
    "..04320.",
    "...000..",
), "CLAW")
MEDAL = check((                                  # the cog on his chain of office
    ".UU.UU.",
    "UYXUXWU",
    "UXYYXVU",
    ".UYsWU.",
    "UXXWWVU",
    "UWVUVVU",
    ".UU.UU.",
), "MEDAL")
BUCKLE = check((
    "UUUUUU",
    "UYYXWU",
    "UX00VU",
    "UWVVVU",
    "UUUUUU",
), "BUCKLE")
KNOT = check((                                   # the knot of rats his tail ends in
    "......EDDE.......",
    "..000DEDDED000...",
    ".05430DEED03440..",
    "054k430DD034k440.",
    "B4444300003444 4B".replace(" ", "4"),
    ".00430.040.03400.",
    "...00.05k40.00...",
    "......04440......",
    ".......0B0.......",
), "KNOT")
TINY = [check(r, "TINY") for r in (              # the little rats of his tide, a scurry of four
    ("....00............", "...0EE000000......", "..054D43333200....", "B54k44333322220...", ".0444433322222 0..".replace(" ", "1"),
     "..00033222222110DD", "....0D00..0D0.DD..", "...0DD0..0DD0....."),
    ("....00............", "...0EE000000......", "..054D43333200....", "B54k44333322220...", ".0444433322222 0.D".replace(" ", "1"),
     "..0003322222211DD.", "...0D0...00D0.....", "..0DD0....0DD0...."),
    ("..................", "....00............", "...0EE000000....D.", "..054D43333200.D..", "B54k44333322220D..",
     ".04444333222221 0.".replace(" ", "0"), "..0000D322D0000...", ".....0DD0DD0......"),
    ("....00............", "...0EE000000.....D", "..054D43333200..D.", "B54k44333322220D..", ".0444433322222 0..".replace(" ", "1"),
     "..00033222222110..", ".....0D0.0D0......", "....0DD00DD0......"),
)]

CW, CH, CX, CY = 132, 108, 64, 100               # the canvas a pose is modelled on and the rig's origin in it
BELLY = (-5.0, -28.0, 19.5, 17.0)
FRONT = -0.56                                    # where the waistcoat closes: round the belly, -1 its left edge
BREECHES = [DE[0], DE[1], DE[1], DE[2], DE[3], DE[4]]


def model(cv, parts, after=None):
    """Sculpted parts onto a canvas; `after(px, owner)` paints details on them first (cell coordinates)."""
    px, _, owner = sculpt.render(parts, CW, CH, CX, CY)
    if after:
        after(px, owner)
    for (x, y), c in px.items():
        cv.put(x - CX, y - CY, c)


def dress(ox, oy):
    """The belly's clothes, painted round its curve: belt, shirt front, gold edges, pinstripes."""
    cx, cy, rx, ry = BELLY

    def paint(px, owner):
        for q, name in owner.items():
            if name != "belly" or px[q] == RO[0]:
                continue
            lx, ly = q[0] + 0.5 - CX - cx - ox, q[1] + 0.5 - CY - cy - oy
            v = max(-0.999, min(0.999, ly / ry))
            w = math.sqrt(1 - v * v)
            u = lx / (rx * w)
            i = RO.index(px[q]) if px[q] in RO else 2
            if v > 0.70:
                px[q] = OK[0] if v > 0.89 else (OK[1], OK[1], OK[2], OK[3], OK[3], OK[4])[min(5, i)]
                continue
            gap = 0.30 * max(0.0, -0.30 - v) / 0.6 + 0.045 + 0.16 * max(0.0, v - 0.35)
            d = abs(u - FRONT)
            if d < gap:
                px[q] = IV[max(2, min(5, i))]
            elif d < gap + 0.075:
                px[q] = GI[max(3, min(8, i + 3))]
            elif abs(u) < 0.80:
                s = math.asin(max(-1.0, min(1.0, u))) * rx
                if int(math.floor(s + 100.0)) % 4 == 0 and i > 1:
                    px[q] = RO[min(5, i + 1)]
    return paint


SPECKS = ((-15, -41), (-9, -44), (-5, -41), (1, -45), (4, -41), (9, -44), (11, -39), (15, -38), (-1, -42), (-12, -43))


class Pose:
    def __init__(self, name, bob=0, lean=0, belly=0, head=(0, 0), look="shut", eye="open", near=(-9, 0), far=(9, 0), sway=0, up=0, cape=0.0,
                 lift=0, hand=(-4, -26), angle=8, gun="held", open_=0.0, shells=False, far_hand="fore", crown=(0, 0), prop=None):
        """bob, lean, head: whole px; look: shut (his mouth ajar) or roar; near, far: the feet (x, lift); sway, up: the tail; cape: its
        phase; lift: how far its hem flies up; hand, angle: the gun; gun: held, None (its arm is the aiming sheet's) or lost (on the
        ground); far_hand: "fore" (on the fore-end), a point (x, y) with an open hand, or None; crown: its offset, None: gone;
        prop: a cheese over his head."""
        self.__dict__.update(locals())
        del self.__dict__["self"]


def tail(cv, x, y, sway, up):
    tip = (x + 25 + sway, y - 5 - up)
    cv.tube([(x, y), (x + 8, y + 4), (x + 16, y + 5), (x + 23 + sway * 0.5, y + 1 - up * 0.5), tip], [6.5, 5.6, 4.6, 3.8, 2.8],
            (BL[5], BL[4], BL[3], BL[2]), BL[0], rings=(3, 1))
    cv.rows(tip[0] - 8, tip[1] - 5, KNOT)


def leg(cv, hip, foot):
    x, lift = foot
    band = (x + 1.0, -8.0 + lift)
    model(cv, [Part("leg", Tube([hip, ((hip[0] + band[0]) / 2 - 1.0, (hip[1] + band[1]) / 2), band], [8.0, 7.6, 6.0]), BREECHES, 0, lo=1, hi=5,
                    dither=0.0, lines=[[(hip[0] + 2, hip[1] + 3), (band[0] + 1, band[1] - 1)]])])
    kx, ky = int((hip[0] + band[0]) / 2 - 3), int((hip[1] + band[1]) / 2 - 1)
    for dy, row in enumerate(("abba", "bccb", "bcdb", "abba")):          # a patch
        for dx, ch in enumerate(row):
            cv.put(kx + dx, ky + dy, OK["abcd".index(ch) + 1])
    for k in range(-5, 6):                                               # the gold garter
        for dy, ch in ((0, "Y" if k < -1 else "X" if k < 3 else "V"), (1, "W" if k < 2 else "V")):
            cv.dot(band[0] + k - 1, band[1] + 1 + dy, ch)
    cv.rows(x - 7, -6 + lift, FOOT)


def gun_arm(cv, shoulder, hand, angle, open_=0.0, shells=False, gun=True):
    """The puffed sleeve, the bare forearm, the gun in the fist. Returns where the gun's points are."""
    elbow, hand = bend(shoulder, hand, 12.0, 13.5, -1)
    spots = shitgun.draw(cv, hand, angle, open_, shells=shells) if gun else {}
    sleeve(cv, shoulder, elbow, hand)
    cv.rows(hand[0] - 4, hand[1] - 3, HAND)
    return spots


def sleeve(cv, shoulder, elbow, hand):
    mx, my = (shoulder[0] + elbow[0]) / 2, (shoulder[1] + elbow[1]) / 2
    model(cv, [Part("sleeve", Tube([shoulder, elbow], [6.2, 5.4]), IV, 0, lo=2, hi=5, dither=0.0,
                    lines=[[(mx - 3, my - 3), (mx + 1, my), (elbow[0] - 1, elbow[1] + 2)]]),
               Part("fore", Tube([elbow, hand], [4.2, 3.0]), FUR, 1, lo=1, hi=5, dither=0.0, lines=tufts(elbow, hand))])


def tufts(a, b):
    """Short strokes of fur down a forearm, slanted off its axis, at fixed places along it."""
    out = []
    dx, dy = b[0] - a[0], b[1] - a[1]
    for t, side in ((0.12, 1.2), (0.30, -1.4), (0.42, 1.6), (0.60, -0.8), (0.74, 1.2)):
        x, y = a[0] + dx * t - dy * 0.07 * side, a[1] + dy * t + dx * 0.07 * side
        out.append([(x, y), (x + dx * 0.10, y + dy * 0.10)])
    return out


def king(p):
    far, mid, near = KIT.canvas(1), KIT.canvas(), KIT.canvas()
    x, y = p.lean, p.bob
    tail(far, 12 + x * 0.5, -9 + y * 0.5, p.sway, p.up)
    leg(far, (7 + x * 0.5, -15 + y), p.far)
    # the cape: its hem flies up with `lift`
    top = [(-4, -47), (4, -50), (14, -47), (21, -39), (26, -26)]
    hem = [(-4, -6 - p.lift * 0.3), (6, -3 - p.lift * 0.5), (15, -2 - p.lift * 0.8), (23, -3 - p.lift), (27, -7 - p.lift)]
    cloth = Drape(top, hem, p.cape, folds=0.17, sway=1.0, fray=0.6)

    cy = max(y, 0) if p.lift < 6 else y                                  # it rests on the ground while he rises on his toes

    def ermine(px, owner):
        for q, name in owner.items():
            if name == "cape":
                lx, ly = q[0] + 0.5 - CX - x, q[1] + 0.5 - CY - cy
                d = cloth.lines(lx)[1] - ly
                gx, gy = int(math.floor(lx)), int(math.floor(ly))
                if 4.2 <= d < 5.2 and px[q] != CR[0]:
                    px[q] = GI[5] if gx % 2 else GI[3]
                elif d > 8.0 and px[q] not in (CR[0], CR[1]) and (gx + (gy // 8) * 4) % 8 in (2, 3, 4) and gy % 8 in (2, 3, 4):
                    a, b = (gx + (gy // 8) * 4) % 8 - 3, gy % 8 - 3
                    if abs(a) + abs(b) == 1:
                        px[q] = GI[6] if a + b < 0 else GI[4]
                if d < 4.2:
                    px[q] = IR[1] if int(math.floor(lx)) % 5 == 2 and 1.5 < d < 3.4 else IV[5] if d > 2.6 else IV[4] if d > 1.2 else IV[2] if d > 0.8 else IV[0]
    model(mid, [Part("cape", cloth, CR, 0, Frame(x, cy), lo=1, hi=4, gain=0.86, bias=-0.10, ambient=0.02, dither=0.0)], ermine)
    shoulder = (8.0 + x, -40.0 + y)
    far_shoulder = (-15.0 + x, -39.0 + y)
    bx, by = x, y + p.belly
    model(mid, [Part("chest", Ell(1, -41, 14, 9.5), RO, 1, Frame(x, y), lo=1, hi=5, dither=0.0),
                Part("belly", Ell(*BELLY), RO, 2, Frame(bx, by), lo=1, hi=5, gain=1.02, ambient=0.10, dither=0.0)], dress(bx, by))
    cx, cy_, rx, ry = BELLY
    for v in (-0.42, -0.12, 0.18, 0.46):                                 # the buttons, holding on
        qx, qy = cx + bx + FRONT * rx * math.sqrt(1 - v * v), cy_ + by + v * ry
        for dx, dy, ch in ((0, 0, "Z"), (1, 0, "X"), (0, 1, "X"), (1, 1, "V")):
            mid.dot(math.floor(qx) + dx, math.floor(qy) + dy, ch)
    mid.rows(-19 + bx, -17 + by, BUCKLE)
    # the ermine collar and the chain of office on it
    hx, hy = x + p.head[0], y + p.head[1]

    def specks(px, owner):
        for sx, sy in SPECKS:
            for dx, dy in ((0, 0), (0, 1), (1, 1)):
                q = (sx + CX + x + dx, sy + CY + y + dy)
                if owner.get(q) == "collar":
                    px[q] = IR[1]
    model(mid, [Part("collar", Tube([(-19, -41), (-10, -44.5), (2, -45), (13, -42), (17, -36)], [3.6, 4.6, 5.2, 5.0, 3.4]), IV, 4, Frame(x, y),
                     lo=2, hi=5, gain=1.05, ambient=0.2, dither=0.0)], specks)
    for k in range(12):
        a = k / 11.0
        qx, qy = -19 + 24 * a, -40.0 + 6.5 * math.sin(math.pi * a) * (1.15 - 0.3 * a)
        mid.dot(math.floor(qx + x), math.floor(qy + y), "Y" if k % 2 else "W")
        mid.dot(math.floor(qx + x), math.floor(qy + y) + 1, "V")
    mid.rows(-13 + x, -36 + y, MEDAL)
    # head, ear, crown
    mid.rows(-36 + hx, -64 + hy, HEAD if p.look == "shut" else HEAD_ROAR)
    if p.eye == "shut":
        mid.rows(-28 + hx, -59 + hy + (0 if p.look == "shut" else -1), SQUINT)
    mid.rows(-12 + hx, -69 + hy, EAR)
    if p.crown is not None:
        mid.rows(-27 + hx + p.crown[0], -72 + hy + p.crown[1], CROWN)
    leg(near, (-6 + x * 0.5, -14 + y), p.near)
    # arms
    spots = {}
    if p.gun == "held":
        spots = gun_arm(near, shoulder, (p.hand[0] + x, p.hand[1] + y), p.angle, p.open_, p.shells)
    elif p.gun == "lost":
        gun_arm(near, shoulder, (p.hand[0] + x, p.hand[1] + y), 0, gun=False)
    if p.far_hand == "fore" and spots:
        fx, fy = spots["fore"]
        elbow, _ = bend(far_shoulder, (fx, fy), 11.0, 12.0, 1)
        sleeve(far, far_shoulder, elbow, (fx, fy + 1))
        near.rows(fx - 4, fy - 2, FINGERS)
    elif p.far_hand not in (None, "fore"):
        hand = (p.far_hand[0] + x, p.far_hand[1] + y)
        elbow, hand = bend(far_shoulder, hand, 11.0, 12.0, 1)
        sleeve(far, far_shoulder, elbow, hand)
        far.rows(hand[0] - 4, hand[1] - 5, CLAW, dark=0)
    if p.prop:
        px_, py_, turn = p.prop
        near.over(cheese(turn), int(px_ + x), int(py_ + y))
    return far, mid, near


# the cheese -------------------------------------------------------------------------------------------------------------

CHEESE_R, CHEESE_TURNS = 9.5, 16
HOLES = ((-3.6, -3.4, 1.9), (2.6, -4.6, 1.3), (4.4, 1.0, 1.7), (-4.8, 2.4, 1.4), (0.2, 5.2, 1.8), (-0.6, 0.4, 1.0))


def cheese(k):
    """A wheel of cheese turned k steps (22.5 degrees each), a wedge cut out of it: a dark rind, a lit face, holes; its light stays put."""
    cv = KIT.canvas()
    a = 2 * math.pi * k / CHEESE_TURNS
    ca, sa = math.cos(a), math.sin(a)
    for yy in range(-10, 10):
        for xx in range(-10, 10):
            hits, lum, rind, hole, edge = 0, 0.0, 0, 0, 0
            for j in range(3):
                for i in range(3):
                    wx, wy = xx + (i + 0.5) / 3, yy + (j + 0.5) / 3
                    lx, ly = wx * ca + wy * sa, -wx * sa + wy * ca
                    r = math.hypot(lx, ly)
                    t = math.degrees(math.atan2(ly, lx))
                    if r > CHEESE_R or (-24 < t < 24 and r > 1.0):
                        continue
                    hits += 1
                    rind += r > CHEESE_R - 1.7
                    edge += abs(abs(t) - 24) * math.pi / 180 * r < 1.1 and r > 2.0
                    lum += -(wx * 0.6 + wy * 0.8) / CHEESE_R
                    hole += any((lx - hx) ** 2 + (ly - hy) ** 2 < hr * hr for hx, hy, hr in HOLES)
            if hits < 5:
                continue
            v = lum / hits
            if rind * 2 > hits:
                c = AM[4] if v > 0.45 else AM[2] if v > -0.20 else AM[1]
            elif hole * 2 > hits:                                        # a hole: dark at its upper left, lit at its lower right
                c = GI[4] if any((wx * ca + wy * sa - hx) ** 2 + (-wx * sa + wy * ca - hy) ** 2 < (hr * 0.62) ** 2 for hx, hy, hr in HOLES) else AM[3]
            elif edge * 2 > hits:
                c = AM[5]
            else:
                c = AM[5] if v > 0.30 else AM[4] if v > -0.15 else AM[3]
            cv.put(xx, yy, c)
    body = set(cv.px)
    for (xx, yy) in list(body):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (xx + dx, yy + dy) not in body:
                cv.put(xx + dx, yy + dy, HI[0])
    return cv


# frames -----------------------------------------------------------------------------------------------------------------

WALK, STRIDE, LIFT = 8, 6.0, 4.0
OPEN = 36.0                                      # how far the barrels drop


def walk_foot(phase, middle):
    phase %= 1.0
    if phase < 0.5:
        return int(round(middle - STRIDE + 4.0 * STRIDE * phase)), 0
    k = (phase - 0.5) * 2.0
    return int(round(middle + STRIDE - 2.0 * STRIDE * smooth(k))), -int(round(math.sin(math.pi * k) * LIFT))


def frames():
    out = []
    add = lambda *a, **k: out.append(Pose(*a, **k))                      # noqa: E731
    for k in range(6):                                                   # breathing: the belly goes, the head follows
        add("Idle", bob=(0, 0, 1, 1, 1, 0)[k], head=(0, (0, 0, 0, 0, 1, 1)[k] - (0, 0, 0, 1, 1, 0)[k] * 0), sway=(0, 1, 2, 2, 1, 0)[k], cape=k / 6.0)
    for f in range(WALK):                                                # a waddle
        ph = f / WALK
        add("Walk", bob=(0, 1, 1, 0)[f % 4], lean=(0, 0, 1, 1, 0, 0, -1, -1)[f], head=(0, (0, 0, 1, 0)[f % 4]), near=walk_foot(ph, -6.0),
            far=walk_foot(ph + 0.5, 6.0), sway=(0, 1, 2, 1, 0, -1, -2, -1)[f], cape=f / WALK)
    add("Aim", bob=1, lean=1, gun=None, far_hand=None, near=(-12, 0), far=(11, 0), sway=1, cape=0.1)       # the gun is the aiming sheet's
    add("Aim", bob=1, lean=1, gun=None, far_hand=None, near=(-12, 0), far=(11, 0), sway=0, cape=0.35)
    add("Fire", bob=1, lean=4, belly=-1, head=(1, 0), look="roar", gun=None, far_hand=None, near=(-12, 0), far=(12, 0), sway=2, cape=0.6, lift=3)
    add("Fire", bob=2, lean=3, belly=0, look="roar", gun=None, far_hand=None, near=(-12, 0), far=(12, 0), sway=1, cape=0.8, lift=2)
    add("Fire", bob=1, lean=2, gun=None, far_hand=None, near=(-12, 0), far=(11, 0), sway=1, cape=0.95)
    # the reload: up, broken open, two shells in, shut
    add("Reload", bob=1, hand=(-3, -30), angle=-14, near=(-10, 0), far=(10, 0), sway=0, cape=0.0)
    add("Reload", bob=1, hand=(-3, -30), angle=-20, open_=OPEN * 0.5, near=(-10, 0), far=(10, 0), sway=1, cape=0.12)
    add("Reload", bob=1, hand=(-3, -30), angle=-20, open_=OPEN, shells=True, far_hand=(-23, -34), near=(-10, 0), far=(10, 0), sway=1, cape=0.25)
    add("Reload", bob=1, head=(0, 1), hand=(-3, -30), angle=-20, open_=OPEN, far_hand=(-18, -40), near=(-10, 0), far=(10, 0), sway=2, cape=0.4)
    add("Reload", bob=1, head=(0, 1), hand=(-3, -30), angle=-20, open_=OPEN, shells=True, far_hand=(-16, -36), near=(-10, 0), far=(10, 0), sway=1, cape=0.55)
    add("Reload", bob=0, hand=(-3, -31), angle=-22, open_=OPEN * 0.4, near=(-10, 0), far=(10, 0), sway=0, cape=0.7)
    add("Reload", bob=1, look="roar", hand=(-4, -28), angle=-4, near=(-10, 0), far=(10, 0), sway=0, cape=0.85)
    # the leap
    add("Crouch", bob=3, lean=1, head=(0, 1), near=(-11, 0), far=(11, 0), sway=1, up=1, cape=0.2)
    add("Crouch", bob=6, lean=2, head=(0, 1), near=(-12, 0), far=(12, 0), sway=2, up=2, cape=0.3)
    add("Crouch", bob=7, lean=2, head=(0, 2), look="roar", near=(-12, 0), far=(12, 0), sway=2, up=3, cape=0.35)
    add("Rise", bob=-3, lean=-2, head=(-1, -1), look="roar", hand=(-6, -31), angle=-22, near=(-8, 3), far=(12, 5), sway=-2, up=-3, cape=0.4)
    add("Rise", bob=-3, lean=-1, head=(-1, 0), hand=(-6, -30), angle=-16, near=(-9, 1), far=(11, 2), sway=-1, up=-2, cape=0.55, lift=3)
    add("Fall", bob=-2, lean=0, look="roar", hand=(-5, -31), angle=-10, near=(-12, -4), far=(8, -3), sway=0, up=5, cape=0.6, lift=11)
    add("Fall", bob=-2, lean=0, look="roar", hand=(-5, -31), angle=-12, near=(-12, -3), far=(8, -2), sway=1, up=6, cape=0.8, lift=14)
    add("Land", bob=8, lean=-1, belly=1, head=(-1, 3), hand=(-7, -20), angle=22, near=(-14, 0), far=(13, 0), sway=3, up=-1, cape=0.0, lift=9, crown=(0, -5))
    add("Land", bob=7, lean=-1, belly=2, head=(-1, 2), hand=(-7, -21), angle=20, near=(-14, 0), far=(13, 0), sway=2, up=0, cape=0.15, lift=4, crown=(0, -2))
    add("Land", bob=4, lean=0, belly=1, head=(0, 1), hand=(-6, -23), angle=14, near=(-12, 0), far=(12, 0), sway=1, cape=0.3, lift=1)
    add("Land", bob=2, lean=0, head=(0, 0), hand=(-5, -25), angle=10, near=(-10, 0), far=(10, 0), sway=0, cape=0.45)
    # down and up again
    add("Dig", bob=4, lean=-2, head=(-2, 3), hand=(2, -34), angle=-96, far_hand=(-26, -14), near=(-10, 0), far=(11, 0), sway=0, up=2, cape=0.1)
    add("Dig", bob=6, lean=-3, head=(-2, 4), look="roar", hand=(2, -34), angle=-98, far_hand=(-22, -9), near=(-10, 0), far=(11, 0), sway=2, up=4, cape=0.3)
    add("Dig", bob=6, lean=-3, head=(-2, 4), look="roar", hand=(2, -34), angle=-96, far_hand=(-28, -11), near=(-10, 0), far=(11, 0), sway=0, up=5, cape=0.5)
    add("Dig", bob=6, lean=-3, head=(-2, 4), look="roar", hand=(2, -34), angle=-98, far_hand=(-21, -8), near=(-10, 0), far=(11, 0), sway=-2, up=4, cape=0.7)
    add("Burst", bob=-4, lean=0, head=(0, -2), look="roar", hand=(-2, -48), angle=-78, far_hand=(-27, -50), near=(-7, 2), far=(9, 4), sway=-2, up=-4, cape=0.2)
    add("Burst", bob=-4, lean=0, head=(0, -1), look="roar", hand=(-2, -48), angle=-74, far_hand=(-29, -49), near=(-9, 0), far=(9, 1), sway=-1, up=-3, cape=0.45, lift=5)
    add("Burst", bob=-2, lean=0, head=(0, -1), look="roar", hand=(-3, -46), angle=-68, far_hand=(-30, -46), near=(-10, -2), far=(9, -1), sway=1, up=2, cape=0.7, lift=9)
    # the call: the gun up in the air, his snout with it
    add("Call", bob=1, hand=(-2, -38), angle=-60, far_hand=(-22, -30), near=(-10, 0), far=(10, 0), cape=0.0)
    add("Call", bob=0, lean=1, head=(1, -2), look="roar", hand=(0, -48), angle=-84, far_hand=(-26, -47), near=(-11, 0), far=(10, 0), sway=1, up=1, cape=0.25)
    add("Call", bob=0, lean=1, head=(1, -3), look="roar", hand=(0, -49), angle=-88, far_hand=(-27, -48), near=(-11, 0), far=(10, 0), sway=2, up=2, cape=0.5)
    add("Call", bob=0, lean=1, head=(1, -2), look="roar", hand=(0, -48), angle=-84, far_hand=(-26, -47), near=(-11, 0), far=(10, 0), sway=1, up=1, cape=0.75)
    # the cheese: from behind his back, over his head, bowled
    add("Bowl", bob=2, lean=2, head=(0, 1), hand=(2, -24), angle=30, far_hand=(-24, -26), near=(-9, 0), far=(11, 0), sway=1, cape=0.1, prop=(-29, -34, 0))
    add("Bowl", bob=0, lean=3, head=(1, -1), hand=(3, -24), angle=34, far_hand=(-22, -56), near=(-9, 0), far=(12, 0), sway=2, cape=0.3, prop=(-27, -70, 1))
    add("Bowl", bob=1, lean=4, head=(1, -1), look="roar", hand=(3, -24), angle=34, far_hand=(-17, -60), near=(-9, -1), far=(12, 0), sway=2, up=1, cape=0.45,
        prop=(-21, -75, 2))
    add("Bowl", bob=3, lean=-3, head=(-1, 1), look="roar", hand=(4, -26), angle=20, far_hand=(-33, -32), near=(-13, 0), far=(11, 0), sway=-1, up=3, cape=0.6, lift=4)
    add("Bowl", bob=4, lean=-4, head=(-1, 1), hand=(4, -26), angle=20, far_hand=(-32, -18), near=(-14, 0), far=(11, 0), sway=-2, up=2, cape=0.8, lift=2)
    add("Bowl", bob=3, lean=-3, head=(-1, 1), hand=(4, -26), angle=20, far_hand=(-26, -24), near=(-12, 0), far=(10, 0), sway=0, up=0, cape=0.95)
    # the rage: half his life gone
    add("Rage", bob=3, lean=1, head=(0, 2), eye="shut", hand=(0, -26), angle=26, far_hand=(-20, -40), near=(-11, 0), far=(11, 0), sway=0, cape=0.0)
    add("Rage", bob=4, lean=1, head=(1, 2), eye="shut", hand=(0, -26), angle=28, far_hand=(-20, -41), near=(-11, 0), far=(11, 0), sway=1, cape=0.15)
    add("Rage", bob=0, lean=-1, head=(-1, -2), look="roar", hand=(3, -38), angle=-40, far_hand=(-30, -48), near=(-12, 0), far=(11, 0), sway=2, up=3, cape=0.35, lift=6,
        crown=(0, -3))
    add("Rage", bob=1, lean=-1, head=(-1, -2), look="roar", hand=(3, -38), angle=-40, far_hand=(-30, -48), near=(-12, 0), far=(11, 0), sway=0, up=4, cape=0.6, lift=8,
        crown=(0, -3))
    add("Rage", bob=0, lean=-1, head=(-1, -2), look="roar", hand=(3, -38), angle=-41, far_hand=(-30, -49), near=(-12, 0), far=(11, 0), sway=-2, up=3, cape=0.85, lift=6,
        crown=(0, -3))
    # the entrance's last touch: the crown set straight
    add("Preen", bob=0, head=(0, 0), hand=(-3, -25), angle=16, far_hand=(-23, -58), sway=0, cape=0.1, crown=(2, 1))
    add("Preen", bob=0, head=(0, 1), hand=(-3, -25), angle=16, far_hand=(-24, -61), sway=1, cape=0.3, crown=(1, 0))
    add("Preen", bob=1, head=(0, 1), hand=(-3, -25), angle=16, far_hand=(-24, -61), sway=1, cape=0.5, crown=(0, 0))
    # the end: hit, the gun gone, down on his seat, his crown over his eyes, then his own court drags him under
    add("Hurt", bob=1, lean=4, head=(2, -2), look="roar", eye="shut", hand=(2, -32), angle=-30, far_hand=(-24, -48), near=(-12, -2), far=(12, 0), sway=2, up=2, cape=0.1,
        lift=5, crown=(2, -5))
    add("Hurt", bob=2, lean=5, head=(2, -1), look="roar", eye="shut", hand=(3, -33), gun="lost", far_hand=(-24, -50), near=(-13, -3), far=(13, 0), sway=3, up=3, cape=0.3,
        lift=7, crown=(3, -8))
    add("Hurt", bob=3, lean=3, head=(1, 0), look="roar", eye="shut", hand=(1, -28), gun="lost", far_hand=(-23, -46), near=(-12, 0), far=(13, 0), sway=2, up=1, cape=0.5,
        lift=3, crown=(2, -3))
    add("Sit", bob=8, lean=1, belly=1, head=(0, 2), eye="shut", hand=(-2, -19), gun="lost", far_hand=(-23, -20), near=(-15, 0), far=(13, 0), sway=1, cape=0.7, lift=2,
        crown=(-2, 4))
    add("Sit", bob=9, lean=0, belly=1, head=(-1, 3), hand=(-3, -18), gun="lost", far_hand=(-24, -19), near=(-15, 0), far=(13, 0), sway=0, cape=0.8, crown=(-4, 6))
    add("Sit", bob=9, lean=0, belly=0, head=(-1, 4), hand=(-3, -18), gun="lost", far_hand=(-24, -19), near=(-15, 0), far=(13, 0), sway=0, cape=0.9, crown=(-4, 6))
    add("Sink", bob=4, lean=0, head=(0, -1), look="roar", eye="shut", hand=(8, -58), gun="lost", far_hand=(-29, -56), near=(-12, 0), far=(12, 0), sway=-2, up=5, cape=0.1,
        lift=4, crown=None)
    add("Sink", bob=4, lean=1, head=(0, -1), look="roar", eye="shut", hand=(8, -58), gun="lost", far_hand=(-26, -58), near=(-12, 0), far=(12, 0), sway=0, up=6, cape=0.35,
        lift=6, crown=None)
    add("Sink", bob=4, lean=0, head=(0, -1), look="roar", eye="shut", hand=(8, -58), gun="lost", far_hand=(-30, -55), near=(-12, 0), far=(12, 0), sway=2, up=5, cape=0.6,
        lift=4, crown=None)
    add("Sink", bob=4, lean=-1, head=(0, -1), look="roar", eye="shut", hand=(8, -58), gun="lost", far_hand=(-32, -57), near=(-12, 0), far=(12, 0), sway=0, up=6, cape=0.85,
        lift=6, crown=None)
    return out


# the aiming sheet: the gun arm at every angle -------------------------------------------------------------------------------

AIMS = list(range(-80, 61, 10))


def aim_hand(a):
    """Where the fist is, from the rig's origin (no lean, no bob), for a gun turned `a` degrees down from level."""
    if a < 0:
        t = -a / 80.0
        return round(-4 + 3 * t - 5 * math.sin(math.pi * t)), round(-28 - 21 * t)
    t = a / 60.0
    return round(-4 + 2 * t), round(-28 + 6 * t)


def gun_cell(a):
    cv = KIT.canvas()
    spots = gun_arm(cv, (8.0, -40.0), aim_hand(a), a)
    return cv, spots["muzzle"]


# his tide, his shots, his slam ------------------------------------------------------------------------------------------------

COATS = (FUR, [IV[0], IV[1], HI[3], IV[2], IV[3], IV[4]], [HI[0], HI[1], HI[2], HI[3], HI[4], HI[6]])     # olive, ash, brown


def tiny(k, coat):
    key = dict(KEY)
    key.update({str(i): COATS[coat][i] for i in range(6)})
    kit = Kit(key, [COATS[coat], BL], "")
    cv = kit.canvas()
    cv.rows(0, 0, TINY[k])
    return image(cv, 17, 8, 0, 0)


def wedge(k):
    """A chunk of the burst cheese at heading k (45 degrees apart)."""
    cv = KIT.canvas()
    a = 2 * math.pi * k / 8
    ca, sa = math.cos(a), math.sin(a)
    for yy in range(-6, 6):
        for xx in range(-6, 6):
            wx, wy = xx + 0.5, yy + 0.5
            lx, ly = wx * ca + wy * sa, -wx * sa + wy * ca
            if not (-4.2 <= lx <= 4.2 and abs(ly) <= (lx + 4.6) * 0.42):
                continue
            v = -(wx * 0.6 + wy * 0.8) / 4.5
            c = AM[2] if lx > 2.8 else GI[4] if (lx - 0.6) ** 2 + (ly + 0.6) ** 2 < 1.1 else AM[5] if v > 0.2 else AM[4] if v > -0.4 else AM[3]
            cv.put(xx, yy, c)
    body = set(cv.px)
    for (xx, yy) in list(body):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (xx + dx, yy + dy) not in body:
                cv.put(xx + dx, yy + dy, HI[0])
    return image(cv, 14, 14, 7, 7)


CLOD = [HI[0], HI[1], HI[2], HI[3], HI[4], HI[5]]
WAVE, WAVE_FRAMES = (22, 20), 5


def wave(k):
    """The ground thrown up by his landing, running left: a crest of earth that rises, curls and drops, clods flying off it."""
    w, h = WAVE
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    top = (7.0, 13.0, 16.0, 13.0, 8.0)[k]
    val = {}
    for x in range(w):
        u = (x + 0.5) / w
        crest = math.exp(-((u - 0.34) / 0.20) ** 2) + 0.55 * math.exp(-((u - 0.68) / 0.20) ** 2)
        jag = (0.0, 0.10, -0.08, 0.13, -0.05, 0.06, -0.12, 0.09)[(x + k * 3) % 8]
        ht = top * min(1.0, crest) * (1.0 + jag)
        for y in range(h):
            up = h - y - 0.5
            if up <= ht:
                val[(x, y)] = (up / max(1.0, ht), u)
    for (x, y), (v, u) in val.items():
        rim = [d for d in ((1, 0), (-1, 0), (0, -1)) if (x + d[0], y + d[1]) not in val]
        i = 1 + int(v * 2.6) + (1 if u < 0.32 else 0)
        if (x * 7 + y * 5 + k * 11) % 13 == 0:
            i -= 1
        if rim:
            i = 1 if all(d in ((-1, 0), (0, -1)) for d in rim) else 0
        im.putpixel((x, y), tuple(CLOD[max(0, min(5, i))]) + (255,))
    for (cx, cy, r) in (((4, 15, 1), (15, 13, 1)), ((3, 7, 1), (13, 8, 1), (18, 10, 1)), ((2, 3, 1), (11, 4, 1), (18, 7, 1)), ((3, 5, 1), (17, 8, 0)),
                        ((5, 9, 0), (16, 12, 0)))[k]:
        for dx in range(r + 1):
            for dy in range(r + 1):
                if 0 <= cx + dx < w and 0 <= cy + dy < h:
                    im.putpixel((cx + dx, cy + dy), tuple(CLOD[3 - dx - dy + (0 if dx + dy else 1)]) + (255,))
    return im


HEAD_ICON = check((
    "......UU...UU...UU.......",
    ".....UYXU.UYXU.UXWU......",
    ".....UYXWUUYXWUUXWU.00...",
    ".....UYXXXXXXXXWWVU0540..",
    ".....UXNPXXhjXXNPVU5EE30.",
    ".....UXPQXXijXXPQVU4EFE30",
    ".....UWWWVVWWWVVVVU4FFE20",
    "......UUUUUUUUUUUU04FED20",
    ".....055444443333200EDD0.",
    "....05500044433332220000.",
    "...0554E00004433332210...",
    ".BB55440kkyy0433332210...",
    "BCB5444E444044333322110..",
    "BBC544444334443333222110.",
    ".0045544333344333322211 0".replace(" ", "1"),
    "..0wwW00000113333222111 0".replace(" ", "1"),
    "..0wwXPPPPN003332222110..",
    "...0w0PQPPN00333222110...",
    "....0.0NNN0033322211 0...".replace(" ", "1"),
    "......0002222222111 0....".replace(" ", "1"),
    "........0000000000.......",
), "HEAD_ICON")
QUEST_ICON = check((
    "....U...U...U...",
    "...UYU.UYU.UXU..",
    "...UYXUUYXUUXWU.",
    "...UXPXXhXXPVU00",
    "...UWWWVWWVVU0EE",
    "....UUUUUUUU0EFE",
    "...05544433200ED",
    "..055004433220 0".replace(" ", "2"),
    ".BB4400004332210",
    "BCB44kkyy4332210",
    "BBC5444E33332210",
    ".0044443333221 0".replace(" ", "1"),
    "..0ww00003322110",
    "..0wXPPN0332210.",
    "...00NN003221 0.".replace(" ", "1"),
    ".....0000000 0..".replace(" ", "0"),
), "QUEST_ICON")


def gores():
    out = {}
    for name, maps in (("Crown", ((0, 0, CROWN),)), ("Medal", ((0, 0, MEDAL),)), ("Knot", ((0, 0, KNOT),))):
        cv = KIT.canvas()
        for x, y, rows in maps:
            cv.rows(x, y, rows)
        out[name] = cropped(cv)
    cv = shitgun.KIT.canvas()
    shitgun.parts(cv)
    out["Gun"] = cropped(cv)
    return out


def column(images, gap=1):
    w, h = images[0].size
    out = Image.new("RGBA", (w, (h + gap) * len(images)), (0, 0, 0, 0))
    for k, im in enumerate(images):
        out.paste(im, (0, k * (h + gap)))
    return out


COLUMNS = 8


def table(name, values, kind="sbyte"):
    return "\t\tpublic static readonly %s[] %s = { %s };" % (kind, name, ", ".join(str(int(round(v))) for v in values))


def write_rig(fr, cells, gun_cells, muzzles):
    names = [p.name for p in fr]
    seq = "\n".join("\t\tpublic const int %s = %d, %sFrames = %d;" % (n, names.index(n), n, names.count(n)) for n in dict.fromkeys(names))
    text = """// <auto-generated> by art/secrets/ratfever/make_rat_king_art.py - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.Secrets.RatFever.Boss
{
	/// <summary>The Rat King's grid sheets (game px, facing left): far (tail, far leg and arm), middle (cape, body, head, crown), near (near leg,
	/// the gun arm), equal cells in columns with 2 px beside and under each; the origin is the ground between his feet. In the Aim and Fire
	/// frames his gun arm is missing: it is a cell of the gun sheet, one an angle (AimMin to AimMax, degrees down from level), drawn from the
	/// same origin and carried by the frame (RideX, RideY). Every point is from the origin, facing left.</summary>
	public static class RatKingRigData
	{
		public const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Columns = %d, Frames = %d;
%s
		/// <summary>His body for hits: belly, chest and head.</summary>
		public const int BodyWidth = 84, BodyHeight = 124;
		/// <summary>Px walked in one turn of the waddle (his planted feet don't slide).</summary>
		public const int WalkCycle = %d;
		public const int AimMin = %d, AimMax = %d, AimStep = %d, Aims = %d;
		public const int GunCellWidth = %d, GunCellHeight = %d, GunOriginX = %d, GunOriginY = %d, GunColumns = 5;
		/// <summary>His mouth, his crown's middle, the hand that bowls the cheese as it leaves it.</summary>
		public const int MouthX = -54, MouthY = -96, CrownX = -34, CrownY = -134, BowlX = -72, BowlY = -58;
		public const int CheeseCell = 44, CheeseTurns = %d, WedgeCell = 28, TinyWidth = 34, TinyHeight = 16, TinyFrames = 4, TinyCoats = 3;
		public const int WaveWidth = %d, WaveHeight = %d, WaveFrames = %d;
%s
%s
%s
%s
	}
}
""" % (cells.w * 2, cells.h * 2, cells.ox * 2, cells.oy * 2, COLUMNS, len(fr), seq, round(STRIDE * 8), AIMS[0], AIMS[-1], AIMS[1] - AIMS[0],
       len(AIMS), gun_cells.w * 2, gun_cells.h * 2, gun_cells.ox * 2, gun_cells.oy * 2, CHEESE_TURNS, WAVE[0] * 2, WAVE[1] * 2, WAVE_FRAMES,
       table("RideX", [p.lean * 2 for p in fr]), table("RideY", [p.bob * 2 for p in fr]),
       table("MuzzleX", [m[0] * 2 for m in muzzles], "short"), table("MuzzleY", [m[1] * 2 for m in muzzles], "short"))
    path = OUT + "Boss/RatKingRigData.cs"
    with open(os.path.join(os.getcwd(), path), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("wrote", path)


def one(rows, kit=KIT):
    cv = kit.canvas()
    cv.rows(0, 0, rows)
    return image(cv, len(rows[0]), len(rows), 0, 0)


def export_all(fr, planes):
    boss = OUT + "Boss/"
    cells = Cells([cv for pl in planes for cv in pl], COLUMNS)
    for k, suffix in enumerate(("_Far", "", "_Near")):
        export(cells.grid([pl[k] for pl in planes]), boss + "RatKing%s.png" % suffix)
    guns = [gun_cell(a) for a in AIMS]
    gun_cells = Cells([g for g, _ in guns], 5)
    export(gun_cells.grid([g for g, _ in guns]), boss + "RatKing_Gun.png")
    write_rig(fr, cells, gun_cells, [m for _, m in guns])
    coats = Image.new("RGBA", (18 * 3, 9 * 4), (0, 0, 0, 0))
    for c in range(3):
        for k in range(4):
            coats.paste(tiny(k, c), (18 * c, 9 * k))
    export(coats, boss + "RatTide.png")
    export(column([image(cheese(k), 22, 22, 11, 11) for k in range(CHEESE_TURNS)]), boss + "RatCheese.png")
    export(column([wedge(k) for k in range(8)]), boss + "RatCheeseWedge.png")
    export(column([wave(k) for k in range(WAVE_FRAMES)]), boss + "RatWave.png")
    export(one(HEAD_ICON), boss + "RatKing_Head_Boss.png")
    export(one(QUEST_ICON), OUT + "TheKingIcon.png")
    for name, im in gores().items():
        export(im, OUT + "Gores/RatKing_Gore%s.png" % name)


def render(i):
    return king(frames()[i])


def render_all(which, jobs=6):
    with ProcessPoolExecutor(jobs) as pool:
        return list(pool.map(render, which))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--range", default=None)
    ap.add_argument("--scale", type=int, default=4)
    ap.add_argument("--cols", type=int, default=8)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--no-export", action="store_true")
    a = ap.parse_args()
    fr = frames()
    which = range(len(fr))
    if a.range:
        which = [int(v) for part in a.range.split(",") for v in (range(int(part.split("-")[0]), int(part.split("-")[1]) + 1) if "-" in part else (int(part),))]
    planes = render_all(which, a.jobs)
    if a.preview:
        sheet_preview([flat(pl) for pl in planes], a.preview, a.scale, a.cols, bgs=((36, 38, 48),))
    if not a.no_export and not a.range:
        export_all(fr, planes)


if __name__ == "__main__":
    main()
