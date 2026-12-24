"""Source for the Broker, Cogpunk's werewolf townsperson (D4), 0.61.0, 2026-12-21. Run from the repo root:

    python -P art/town/make_broker_art.py [--preview FILE]

User, 2026-12-21: "add a new node to the economic node chain after free market called "werewolf of wallstreet" ... unlocks a
new town NPC. This town npc should look like a werewolf business man (base game werewolf with a suitcase and suit and tie)".
The vanilla Werewolf (NPC 104) gives the head (the long muzzle, the swept-back ears, the red eye, the slate-blue fur: the
palette's Wolf ramp, its own colours) and only that; the rest is a townsperson's body in a business suit, drawn here.

Vanilla's townsfolk (art/town/make_ghedalari_art.py's notes, measured on terraria.wiki.gg's sprites): a 20x28 art cell, a big
head, limbs 3 px thick, flat areas of 3-4 shades a material, every part outlined in its own darkest shade, only whole pixels
moving between frames. Built from hand-placed parts (ASCII rows) and limbs drawn as 3 px tubes.

Design (my calls inside the user's brief):
* The head: a wolf's muzzle pointing forward (left) with its black nose and a fang over the lip, the red eye with a glint,
  tall ears swept back, a ruff of fur at the collar.
* A charcoal-blue two-button suit (the Steel ramp) over a white shirt and a red tie with a gold clip, a white pocket square.
* Furred paws out of white cuffs, polished black shoes.
* A brown leather briefcase (Leather and Oak, a brass clasp and corners) in the front hand (0.61.1, user: "the suiticase
  should be in his other hand not the back hand").
* He throws gold coins at danger with his free hand, and gestures with it when he talks.
* 0.61.1 (user: "broker walk animation is currently backwards ... his arms does not seem correctly positioned and are almost on his
  back"): each foot lifts while it swings forward and stays down while it moves back (the Ghedalari's cycle, copied at first,
  lifted it on the way back: a moonwalk). His jacket is drawn three-quarters to the front (the lapels, the shirt and the tie
  face us), so his arms hang at its two sides, one each: the front one (-x) with the briefcase, the back one (+x) free; both
  used to hang together at the jacket's back edge.

Frames (vanilla's town NPC sheet, decompiled NPC.VanillaFindFrame; Main.npcFrameCount 25, ExtraFramesCount 9,
AttackFrameCount 4, AnimationType = the Guide): 0 standing, 1 in the air, 2-15 walking, 16-17 the chat gestures, 18 sitting,
19 talking, 20 blinking, 21-24 the throw. 40x56 frames with no gap, the soles on row 50; faces left.

Outputs (Content/Town/):
    Broker.png                   40x1400  25 frames
    Broker_Head.png              the map and housing head
    Broker_Shimmer.png, Broker_Shimmer_Head.png   the shimmered look (a white wolf in a navy suit with a gold tie)
    Gores/Broker_GoreHead.png, _GoreArm.png, _GoreLeg.png
    BrokerEmote.png, StonksEmote.png, SilverBulletEmote.png, FullMoonEmote.png   0.61.1 (user: "Add new talking balloons
                                 sunny interactions beetween the mod town npcs and other town npcs"): emote bubbles, two frames
                                 of vanilla's 34x28 cell side by side (decompiled EmoteBubble.Draw: a mod emote is
                                 Frame(2, 1, frame)); vanilla draws the bubble round them: his face (blinking), a chart
                                 jumping up off a stack of gold, a silver bullet with a running glint, a full moon flaring.
                                 StonksEmote has its two frames again mirrored (136x28; see with_mirrored)
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from pixkit import Pix, export  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/Town/"
FW, FH = 20, 28
SOLE = 25                                    # the shoes' bottom row (1x): 50-51 in game

WO, ST, SM, CR, CA, LE, OK, GI, DN, IV, CH = (RAMP[k] for k in ("wolf", "steel", "steam", "crimson", "carmine", "leather",
                                                                  "oak", "gilt", "denim", "ivory", "charcoal"))

# every ramp's index 0 is its outline (pixkit's outline() writes it)
NORMAL = dict(
    FUR=(WO[0], WO[1], WO[2], WO[3], WO[4], WO[5], WO[6]),
    SUIT=(ST[0], ST[1], ST[3], ST[4], ST[5]),
    TIE=(CR[1], CR[2], CR[3], CR[4]),
    CLIP=(GI[1], GI[3], GI[5], GI[7]),
    EYE=(CA[3], SM[2]),
)
# the shimmered look (vanilla's townsfolk each have one): a white wolf in a navy suit with a gold tie
SHIMMER = dict(
    FUR=(IV[0], IV[1], IV[2], IV[3], IV[4], IV[5], SM[2]),
    SUIT=(DN[0], DN[1], DN[2], DN[3], DN[4]),
    TIE=(GI[1], GI[3], GI[5], GI[7]),
    CLIP=(CR[1], CR[2], CR[3], CR[4]),
    EYE=(GI[7], SM[2]),
)
SHIRT = (ST[2], SM[0], SM[1], SM[2])
SHOE = (CH[0], CH[1], CH[3], SM[1])
CASE = (LE[0], LE[1], LE[2], OK[4])
NOSE = (CH[0], CH[1], CH[2])

FUR = SUIT = TIE = CLIP = EYE = None
KEY = {}


def set_theme(theme):
    global FUR, SUIT, TIE, CLIP, EYE, KEY
    FUR, SUIT, TIE, CLIP, EYE = (theme[k] for k in ("FUR", "SUIT", "TIE", "CLIP", "EYE"))
    KEY = {
        "k": (FUR, 0), "a": (FUR, 1), "s": (FUR, 2), "S": (FUR, 3), "L": (FUR, 4), "M": (FUR, 5), "N": (FUR, 6),
        "n": (NOSE, 1), "u": (NOSE, 2),
        "w": (SHIRT, 3), "v": (SHIRT, 2), "x": (SHIRT, 1),
        "c": (SUIT, 0), "d": (SUIT, 1), "C": (SUIT, 2), "D": (SUIT, 3), "H": (SUIT, 4),
        "r": (TIE, 1), "R": (TIE, 2), "P": (TIE, 3),
        "g": (CLIP, 2), "G": (CLIP, 3),
    }


set_theme(NORMAL)

# --- parts as pixel rows (facing left) --------------------------------------------------------------------------------------
HEAD = (                                     # 16 x 13: the ruff of the crown, the ear swept back, the dark brow over the eye,
    "........kk......",                      # the pale muzzle and its black nose, a fang over the lip, the jaw, the ruff
    "......kkMLk..k..",
    ".....kMLLSak.kSk",
    "....kLMMLSSakSak",
    "...kLMLSSsSSsak.",
    "..kSakkkSssaak..",
    ".kLSkaaaSssak...",
    "kMMLSSaasssak...",
    "kNLLSSSsssak....",
    "knkaaaasssak....",
    ".kwkSSssaSak....",
    "..kkSSsaSSak....",
    "....kSSSSak.....",
)
HEAD_AT = (1, 0)
EYE_AT = ((6, 6), (7, 6))                    # the eye in the frame (the red, then its glint), stamped after the outline
EYE_SHUT = ((6, 6), (7, 6))

TORSO = (                                    # 10 x 9: the ruff under the jaw, the white collar and the red tie, the lapels
    "...SLS....",                            # of the jacket, a pocket square, two buttons, the hem
    "..cwwvc...",
    ".cHwrvDc..",
    "cHDdRdDdc.",
    "cHDdPdwDc.",
    "cDDdRdDdc.",
    "cDDdgdDdc.",
    "cDDDRDDdc.",
    ".cDcccDc..",
)
TORSO_AT = (5, 11)


def part(rows, at, dx=0, dy=0):
    p = Pix(FW, FH)
    p.rows(at[0] + dx, at[1] + dy, rows, KEY)
    return p


def blit(dst, src):
    for q, v in src.m.items():
        dst.m[q] = v


def darker(p, steps=1):
    for q, (ramp, i) in list(p.m.items()):
        if i > 1:
            p.m[q] = (ramp, max(1, i - steps))
    return p


def thick(p, a, b, r, ramp, lit, mid, dark):
    """A limb from a to b (pixel centres) r px each side of its axis: lit on its upper-left side, dark on the other."""
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    ln = math.hypot(dx, dy) or 1e-6
    nx, ny = -dy / ln, dx / ln
    if nx + ny > 0:
        nx, ny = -nx, -ny
    x0, x1 = int(min(ax, bx) - r - 1), int(max(ax, bx) + r + 2)
    y0, y1 = int(min(ay, by) - r - 1), int(max(ay, by) + r + 2)
    for y in range(y0, y1):
        for x in range(x0, x1):
            px, py = x + 0.5, y + 0.5
            t = max(0.0, min(1.0, ((px - ax - 0.5) * dx + (py - ay - 0.5) * dy) / (ln * ln)))
            cx, cy = ax + 0.5 + dx * t, ay + 0.5 + dy * t
            if math.hypot(px - cx, py - cy) <= r:
                side = (px - cx) * nx + (py - cy) * ny
                p.put(x, y, ramp, lit if side > 0.35 else (dark if side < -0.35 else mid))


# --- limbs ----------------------------------------------------------------------------------------------------------------
def arm(shoulder, hand, far=False):
    """A suit sleeve from the shoulder to the wrist, a white cuff, a furred paw with a claw."""
    p = Pix(FW, FH)
    sx, sy = shoulder
    hx, hy = hand
    ex, ey = sx + (hx - sx) * 0.5, sy + (hy - sy) * 0.5
    thick(p, (sx, sy), (ex, ey), 1.3, SUIT, 3, 2, 1)
    thick(p, (ex, ey), (hx, hy), 1.1, SUIT, 3, 2, 1)
    wx, wy = sx + (hx - sx) * 0.82, sy + (hy - sy) * 0.82             # the cuff
    p.put(int(round(wx)), int(round(wy)), SHIRT, 3)
    p.put(int(round(wx)) - 1, int(round(wy)), SHIRT, 3)
    for (ox, oy, i) in ((-1, 0, 4), (0, 0, 3), (-1, 1, 3), (0, 1, 2)):  # the paw
        p.put(int(hx) + ox, int(hy) + oy, FUR, i)
    p.outline()
    p.put(int(hx) - 2, int(hy) + 1, SHIRT, 2)                         # a claw, pale, past the outline
    if far:
        darker(p)
    return p


def briefcase(hand):
    """The briefcase hanging from the far paw: a 7 x 5 leather case, a darker seam along its lid, brass corners and clasp, its
    handle in the paw."""
    p = Pix(FW, FH)
    hx, hy = hand
    x0, y0 = int(hx) - 3, int(hy) + 2
    p.rect(x0, y0, x0 + 6, y0 + 4, CASE, 2)
    for x in range(x0, x0 + 7):
        p.put(x, y0, CASE, 3)                                         # the lit lid
        p.put(x, y0 + 1, CASE, 1)                                     # its seam
    p.put(int(hx) - 1, y0 - 1, CASE, 1)                               # the handle
    p.put(int(hx), y0 - 1, CASE, 1)
    p.outline()
    p.put(x0 + 3, y0 + 1, CLIP if CLIP else (GI[1], GI[3], GI[5], GI[7]), 3, lock=True)   # the clasp
    p.put(x0 + 1, y0 + 4, CLIP, 2, lock=True)                          # the brass corners
    p.put(x0 + 5, y0 + 4, CLIP, 2, lock=True)
    return p


def leg(hip, foot, lift=0, far=False):
    """A trouser leg from the hip down to the shoe: the thigh and the shin as 3 px tubes (a slight bend at the knee), the shoe
    a polished black wedge pointing left. `foot` is the shoe's heel column."""
    p = Pix(FW, FH)
    hx, hy = hip
    fy = SOLE - lift
    knee = ((hx + foot) / 2.0 - 0.5, (hy + fy) / 2.0)
    thick(p, (hx, hy), knee, 1.5, SUIT, 3, 2, 1)
    thick(p, knee, (foot + 0.5, fy - 2.0), 1.3, SUIT, 3, 2, 1)
    for xx in range(foot - 3, foot + 2):                              # the shoe: 5 wide, 2 tall, the toe forward (left)
        p.put(xx, fy - 1, SHOE, 2 if xx < foot - 1 else 1)
        p.put(xx, fy, SHOE, 1)
    p.outline()
    p.put(foot - 2, fy - 1, SHOE, 3, lock=True)                       # the polish
    if far:
        darker(p)
    return p


def sit_leg(hip, far=False):
    p = Pix(FW, FH)
    hx, hy = hip
    knee = (hx - 4, hy)
    thick(p, (hx, hy), knee, 1.5, SUIT, 3, 2, 1)
    heel = (knee[0] + 1, SOLE - 2)
    thick(p, knee, heel, 1.3, SUIT, 3, 2, 1)
    for xx in range(int(heel[0]) - 3, int(heel[0]) + 1):
        p.put(xx, SOLE - 1, SHOE, 2 if xx < int(heel[0]) - 1 else 1)
        p.put(xx, SOLE, SHOE, 1)
    p.outline()
    if far:
        darker(p)
    return p


# --- frames ---------------------------------------------------------------------------------------------------------------
class Pose:
    def __init__(self, bob=0, near_foot=8, far_foot=11, near_lift=0, far_lift=0, case_hand=(4, 20), free_hand=(15, 19),
                 sit=False, mouth=False, blink=False):
        self.bob = bob
        self.near_foot, self.far_foot = near_foot, far_foot
        self.near_lift, self.far_lift = near_lift, far_lift
        self.case_hand, self.free_hand = case_hand, free_hand
        self.sit, self.mouth, self.blink = sit, mouth, blink


FRONT_SHOULDER, BACK_SHOULDER = (6, 13), (13, 13)          # the jacket's two sides (0.61.1; both used to hang at its back)
NEAR_HIP, FAR_HIP = (8, 19), (11, 19)


def frame(p):
    img = Pix(FW, FH)
    b = 2 if p.sit else p.bob
    # the far leg, darker
    blit(img, sit_leg((FAR_HIP[0], FAR_HIP[1] + b), far=True) if p.sit
         else leg((FAR_HIP[0], FAR_HIP[1] + b), p.far_foot, p.far_lift, far=True))
    # the near leg, then the jacket over both
    blit(img, sit_leg((NEAR_HIP[0], NEAR_HIP[1] + b)) if p.sit else leg((NEAR_HIP[0], NEAR_HIP[1] + b), p.near_foot, p.near_lift))
    t = part(TORSO, TORSO_AT, 0, b)
    t.outline()
    blit(img, t)
    rows = list(HEAD)
    if p.mouth:
        rows[9] = "knkkkkasssak...."                    # the jaw dropped: the mouth open under the muzzle
        rows[10] = ".kwSSsssaSak...."
    h = part(rows, HEAD_AT, 0, b)
    h.outline()
    blit(img, h)
    # the arms at the jacket's two sides: the free one at its back edge, then the briefcase hanging from the front paw and the
    # front arm over its handle
    blit(img, arm((BACK_SHOULDER[0], BACK_SHOULDER[1] + b), (p.free_hand[0], p.free_hand[1] + b)))
    ch = (p.case_hand[0], p.case_hand[1] + b)
    blit(img, briefcase(ch))
    blit(img, arm((FRONT_SHOULDER[0], FRONT_SHOULDER[1] + b), ch))
    # the eye over everything (no outline): red with a white glint, shut to a fur line on a blink
    if p.blink:
        img.put(EYE_SHUT[0][0], EYE_SHUT[0][1] + b, FUR, 1)
        img.put(EYE_SHUT[1][0], EYE_SHUT[1][1] + b, FUR, 1)
    else:
        img.put(EYE_AT[0][0], EYE_AT[0][1] + b, EYE, 0, lock=True)
        img.put(EYE_AT[1][0], EYE_AT[1][1] + b, EYE, 1, lock=True)
    return img


def walk_pose(k):
    """Frame k of the 14-frame walk (vanilla's frames 2-15, played forwards as he walks left). A foot's column is 8 - 3 cos(ph)
    (near) or 11 + 3 cos(ph) (far): it moves back (+x) while sin(ph) has its sign, so that is when it is down and pushing,
    and it lifts on the swing forward (-x). The free arm swings against the front leg; the case swings a pixel."""
    ph = 2.0 * math.pi * k / 14.0
    s = math.cos(ph)
    near = 8 + int(round(-3.0 * s))
    far = 11 + int(round(3.0 * s))
    near_lift = 1 if math.sin(ph) < -0.5 else 0                # swinging forward (its column falling)
    far_lift = 1 if math.sin(ph) > 0.5 else 0
    bob = -1 if abs(s) < 0.45 else 0
    swing = int(round(2.0 * s))
    return Pose(bob=bob, near_foot=near, far_foot=far, near_lift=near_lift, far_lift=far_lift,
                case_hand=(4 + (1 if swing > 0 else 0), 20), free_hand=(15 - swing, 19))


FRAMES = ([Pose(), Pose(near_foot=6, far_foot=13, near_lift=1, case_hand=(4, 18), free_hand=(16, 16))]
          + [walk_pose(k) for k in range(14)]
          + [Pose(free_hand=(6, 16)), Pose(free_hand=(14, 8)),                         # 16-17: the gestures (the free hand)
             Pose(sit=True, case_hand=(5, 19)), Pose(mouth=True), Pose(blink=True),   # 18 sit, 19 talk, 20 blink
             Pose(free_hand=(17, 12)), Pose(free_hand=(14, 6)),                        # 21-22: the free arm back, up
             Pose(free_hand=(4, 12)), Pose(free_hand=(6, 17))])                        # 23-24: the throw, the follow-through


def image(p):
    return frame(p).image()


def head_only(blink=False):
    h = Pix(16, 13)
    h.rows(0, 0, HEAD, KEY)
    h.outline()
    ex, ey = EYE_AT[0][0] - HEAD_AT[0], EYE_AT[0][1] - HEAD_AT[1]
    if blink:
        h.put(ex, ey, FUR, 1)
        h.put(ex + 1, ey, FUR, 1)
    else:
        h.put(ex, ey, EYE, 0, lock=True)
        h.put(ex + 1, ey, EYE, 1, lock=True)
    return h


def head_icon():
    im = head_only().image()
    return im.crop(im.getbbox())


# --- emote bubbles (0.61.1) -------------------------------------------------------------------------------------------------
EMOTE_W, EMOTE_H = 17, 14
EM, ST2, IVR = RAMP["emerald"], RAMP["steel"], RAMP["ivory"]
GREEN = (EM[0], EM[1], EM[2], EM[3], EM[4])
SILVER = (ST2[0], ST2[3], ST2[5], ST2[7], ST2[8])
MOON = (IVR[0], IVR[2], IVR[3], IVR[4], IVR[5])
COIN = (GI[1], GI[3], GI[5], GI[7], GI[8])


def _line(p, a, b, ramp, i):
    """A pixel-perfect line from a to b (Bresenham), one shade."""
    (x0, y0), (x1, y1) = a, b
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    for _ in range(64):
        p.put(x0, y0, ramp, i)
        if (x0, y0) == (x1, y1):
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


FACE = (                                     # 10 x 10: his head small enough for the bubble (vanilla's faces are ~9 x 10)
    "......k.k.",
    ".....kMkSk",
    "....kMLLSk",
    "..kkLMLSsk",
    ".kLaaaassk",
    "kMMLLSssak",
    "knLSSSsak.",
    "kwkaassak.",
    ".kkSSsak..",
    "...kkkk...",
)
FACE_EYE = (3, 4)


def emote_face(blink):
    p = Pix(EMOTE_W, EMOTE_H)
    p.rows(3, 1, FACE, KEY)
    p.outline()
    ex, ey = 3 + FACE_EYE[0], 1 + FACE_EYE[1]
    if blink:
        p.put(ex, ey, FUR, 1)
        p.put(ex + 1, ey, FUR, 1)
    else:
        p.put(ex, ey, EYE, 0, lock=True)
        p.put(ex + 1, ey, EYE, 1, lock=True)
    return p.image()


def emote_stonks(frame):
    """A bright green chart line that dips and then jumps up to an arrowhead, off a stack of gold coins; the second frame lifts
    the arrow a pixel."""
    p = Pix(EMOTE_W, EMOTE_H)
    up = frame
    for (x, y, i) in ((2, 9, 3), (3, 9, 4), (4, 9, 3), (5, 9, 2), (2, 10, 2), (3, 10, 3), (4, 10, 2), (5, 10, 1),
                      (2, 11, 1), (3, 11, 2), (4, 11, 2), (5, 11, 1)):
        p.put(x, y, COIN, i)                                           # the coins
    pts = [(5, 7), (8, 4), (10, 6), (13, 2 - up)]
    for a, b in zip(pts, pts[1:]):
        _line(p, a, b, GREEN, 4)
        _line(p, (a[0], a[1] + 1), (b[0], b[1] + 1), GREEN, 2)          # the line's shaded underside
    tx, ty = pts[-1]
    head = ((tx - 2, ty), (tx - 1, ty), (tx, ty), (tx, ty + 1), (tx, ty + 2), (tx - 1, ty + 1))
    for (x, y) in head:
        p.put(x, y, GREEN, 4)                                          # the arrowhead
    for a, b in zip(pts, pts[1:]):
        _line(p, (a[0], a[1] - 1), (b[0], b[1] - 1), GREEN, 3)          # a lit top edge, so the outline has room
    p.outline()
    for a, b in zip(pts, pts[1:]):
        _line(p, a, b, GREEN, 4)                                       # the bright core over the outline pass
    for (x, y) in head:
        p.put(x, y, GREEN, 4, lock=True)
    return p.image()


def emote_bullet(frame):
    """A silver bullet tilted up and forward: its rounded tip up-right, a darker rim at the base of the case, a glint running
    along it (the second frame moves it up the case)."""
    p = Pix(EMOTE_W, EMOTE_H)
    thick(p, (4.0, 10.0), (10.0, 4.0), 1.7, SILVER, 3, 2, 1)           # the case
    thick(p, (10.0, 4.0), (12.0, 2.0), 1.1, SILVER, 4, 3, 2)           # the rounded tip
    for (x, y) in ((3, 9), (4, 10), (5, 11)):
        p.put(x, y, SILVER, 1)                                         # the rim
    p.outline()
    gx, gy = (6, 6) if frame == 0 else (9, 3)
    p.put(gx, gy, SILVER, 4, lock=True)                               # the glint
    p.put(gx + 1, gy - 1, SILVER, 4, lock=True)
    return p.image()


def emote_moon(frame):
    """A full moon with its craters; the second frame flares a ring of light round it."""
    p = Pix(EMOTE_W, EMOTE_H)
    cx, cy, r = 8, 7, 4.6
    for y in range(EMOTE_H):
        for x in range(EMOTE_W):
            d = math.hypot(x + 0.5 - cx - 0.5, y + 0.5 - cy - 0.5)
            if d <= r:
                lit = (x - cx) + (y - cy) < -1                          # the top-left is lit
                p.put(x, y, MOON, 4 if lit and d < r - 1.5 else 3 if d < r - 1 else 2)
    for (x, y) in ((9, 6), (10, 6), (7, 9), (10, 9)):
        p.put(x, y, MOON, 2)                                           # the craters
    p.outline()
    if frame:
        for (x, y) in ((8, 1), (2, 7), (14, 7), (8, 13), (3, 3), (13, 3)):
            p.put(x, y, MOON, 4, lock=True)                             # the flare
    return p.image()


def emote_sheet(make):
    """Two frames side by side, each in a 17 x 14 cell (34 x 28 in game), centred and set in the bubble's middle."""
    out = Image.new("RGBA", (EMOTE_W * 2, EMOTE_H), (0, 0, 0, 0))
    for k in range(2):
        im = make(k)
        bb = im.getbbox()
        if bb is not None and (im.width, im.height) != (EMOTE_W, EMOTE_H):
            im = im.crop(bb)
            out.alpha_composite(im, (k * EMOTE_W + (EMOTE_W - im.width) // 2, max(0, EMOTE_H - im.height)))
        else:
            out.alpha_composite(im, (k * EMOTE_W, 0))
    return out


def with_mirrored(sheet):
    """The sheet's two frames, then the same two mirrored. Vanilla flips a bubble and its emote when the speaker faces right
    (decompiled EmoteBubble.GetPosition: SpriteEffects from direction != -1; Draw draws the emote with the bubble's effect),
    which would turn a rising chart into a falling one: StonksEmote.GetFrame takes a mirrored frame then, so the flip puts it
    back."""
    out = Image.new("RGBA", (sheet.width * 2, sheet.height), (0, 0, 0, 0))
    out.alpha_composite(sheet, (0, 0))
    for k in range(2):
        cell = sheet.crop((k * EMOTE_W, 0, (k + 1) * EMOTE_W, EMOTE_H)).transpose(Image.FLIP_LEFT_RIGHT)
        out.alpha_composite(cell, (sheet.width + k * EMOTE_W, 0))
    return out


def emotes():
    return {"BrokerEmote": emote_sheet(lambda k: emote_face(k == 1)),
            "StonksEmote": with_mirrored(emote_sheet(emote_stonks)),
            "SilverBulletEmote": emote_sheet(emote_bullet),
            "FullMoonEmote": emote_sheet(emote_moon)}


def gores():
    def crop(p):
        im = p.image()
        return im.crop(im.getbbox())
    return {"Broker_GoreHead": crop(head_only()),
            "Broker_GoreArm": crop(arm((4, 2), (4, 10))),
            "Broker_GoreLeg": crop(leg((7, SOLE - 9), 8))}


def sheet():
    out = Image.new("RGBA", (FW, FH * len(FRAMES)), (0, 0, 0, 0))
    for k, p in enumerate(FRAMES):
        out.alpha_composite(image(p), (0, k * FH))
    return out


def export_all():
    set_theme(NORMAL)
    export(sheet(), OUT + "Broker.png")
    export(head_icon(), OUT + "Broker_Head.png")
    for name, im in gores().items():
        export(im, OUT + "Gores/" + name + ".png")
    for name, im in emotes().items():
        export(im, OUT + name + ".png")
    set_theme(SHIMMER)
    export(sheet(), OUT + "Broker_Shimmer.png")
    export(head_icon(), OUT + "Broker_Shimmer_Head.png")
    set_theme(NORMAL)


def preview(path, scale=6):
    rows = []
    for theme in (NORMAL, SHIMMER):
        set_theme(theme)
        rows.append(sheet())
    set_theme(NORMAL)
    cols = 13
    n = len(FRAMES)
    out = Image.new("RGBA", (FW * cols, FH * 4 * 2), (0, 0, 0, 255))
    for t, sh in enumerate(rows):
        for half, bg in ((0, (36, 40, 48, 255)), (1, (150, 180, 210, 255))):
            band = Image.new("RGBA", (FW * cols, FH * 2), bg)
            for k in range(n):
                band.alpha_composite(sh.crop((0, k * FH, FW, (k + 1) * FH)), ((k % cols) * FW, (k // cols) * FH))
            out.paste(band, (0, (t * 2 + half) * FH * 2))
    out.resize((out.width * scale, out.height * scale), Image.NEAREST).save(path)
    print("preview", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    if a.preview:
        preview(a.preview)
    else:
        export_all()
