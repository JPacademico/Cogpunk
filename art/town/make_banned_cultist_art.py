"""Source for the Banned Cultist, Cogpunk's townsman who left the cult (D4), 0.101.0, 2026-12-31. Run from the repo root:

    python -P art/town/make_banned_cultist_art.py [--preview FILE]

User, 2026-12-31: "add a new town npc to our mod called "Banned cultist" ... is suposed to be a cultist that was banned because it was against forced ascention experiments. Ensure cool design so it does not look identical to the
cultist enemy. Normal town npc size." The cultists (art/cogcultists) are one shape: a pointed indigo cowl over a brass mask, a cog on the back, gold hems. He is what is left of that, and all of it the other way round:
* the cowl is down for good, a roll of indigo with a torn gold hem behind his neck; a bald old head, white hair at the back of it, a white beard down to the chest;
* half of the mask is still on: it ends in a jagged break over his nose, its one lens lit in the blue of his table's orbs;
* the brass arm they gave him before asking, bare from the shoulder, its elbow lit; the other arm in a rolled sleeve;
* an engraver's leather apron over a robe washed grey, on it their sign, a cog, crossed out in red paint.
Vanilla's townsfolk in size and frames, built as the Broker's are (art/town/make_broker_art.py, whose kit this uses): a 20x28 art cell, soles on row 25, faces left, 25 frames: 0 standing, 1 in the air, 2-15 walking, 16-17 the
gestures, 18 sitting, 19 talking, 20 blinking, 21-24 the throw (a raw cog orb in the brass hand until it leaves it).

Outputs (Content/Town/): BannedCultist.png, _Head, _Shimmer, _Shimmer_Head, BannedCultistEmote.png, Gores/BannedCultist_GoreHead, _GoreArm, _GoreLeg.png
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
import make_broker_art as kit  # noqa: E402
from pixkit import Pix, export  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/Town/"
FW, FH, SOLE = kit.FW, kit.FH, kit.SOLE
thick, blit, darker = kit.thick, kit.blit, kit.darker
R = {k: [tuple(c) for c in v] for k, v in RAMP.items()}
G, ST, RO, HI, DN, CR, AE, SM, LE, WI = (R[k] for k in ("gilt", "steel", "rogue", "hide", "denim", "crimson", "aether", "steam", "leather", "witch"))

NORMAL = dict(SKIN=(HI[0], HI[2], HI[4], HI[5], HI[6]), HAIR=(ST[3], ST[5], ST[7], ST[8], SM[3]), MASK=(G[0], G[2], G[4], G[6], G[8]), LENS=(AE[1], AE[2], AE[3], SM[3]), ROBE=(RO[0], RO[1], RO[2], RO[3], RO[4], RO[5]),
              APRON=(HI[0], LE[1], HI[2], HI[3], HI[4]), COWL=(DN[0], DN[1], DN[2], DN[3], DN[4]), HEM=(G[1], G[3], G[5], G[7]), PAINT=(CR[0], CR[2], CR[3], CR[4]), BOOT=(R["charcoal"][0], R["charcoal"][1], LE[1], LE[2]))
# shimmered: a robe of white, a silver mask and arm, the lens and the paint in the Shimmer's rose
SHIMMER = dict(NORMAL, HAIR=(R["bloom"][1], R["bloom"][2], R["bloom"][5], R["bloom"][6], SM[3]), MASK=(ST[0], ST[3], ST[5], ST[7], ST[8]), LENS=(R["bloom"][2], R["bloom"][4], R["bloom"][6], SM[3]),
               ROBE=(ST[1], ST[4], ST[6], ST[7], ST[8], SM[3]), APRON=(WI[0], WI[1], WI[2], WI[3], WI[4]), COWL=(AE[0], AE[0], AE[1], AE[2], AE[3]), HEM=(ST[2], ST[4], ST[6], ST[8]), PAINT=(R["bloom"][0], R["bloom"][2], R["bloom"][3], R["bloom"][4]))
T = {}
KEY = {}


def set_theme(theme):
    T.clear()
    T.update(theme)
    KEY.clear()
    KEY.update({
        "p": (T["SKIN"], 1), "q": (T["SKIN"], 2), "Q": (T["SKIN"], 3), "R": (T["SKIN"], 4),
        "y": (T["HAIR"], 0), "x": (T["HAIR"], 1), "w": (T["HAIR"], 2), "W": (T["HAIR"], 3), "V": (T["HAIR"], 4),
        "h": (T["MASK"], 0), "g": (T["MASK"], 1), "G": (T["MASK"], 2), "H": (T["MASK"], 3), "I": (T["MASK"], 4),
        "a": (T["ROBE"], 1), "b": (T["ROBE"], 2), "c": (T["ROBE"], 3), "d": (T["ROBE"], 4),
        "l": (T["APRON"], 1), "m": (T["APRON"], 2), "n": (T["APRON"], 3), "o": (T["APRON"], 4),
        "i": (T["COWL"], 1), "j": (T["COWL"], 2), "J": (T["COWL"], 3), "K": (T["COWL"], 4), "t": (T["HEM"], 2), "T": (T["HEM"], 3),
    })


set_theme(NORMAL)

HEAD = (                                     # 14 x 14: the bald crown, the half mask that ends in a break above the nose, the hair behind, the beard
    "....qRRRQq....",
    "..hGGRRQQQqx..",
    ".hHIIGhQQQqwx.",
    ".gHIHGGhQqqWwx",
    ".gGHHHGhqqwWwx",
    ".hGGGgGqpqwWwx",
    "..hghqhqqppWwx",
    ".qRQqqQQqqpwx.",
    ".pQqxwWwqqqwx.",
    "..xWVVWWWwxwx.",
    "..wVWWwWWWwx..",
    "..xWWwWWWwwx..",
    "...wWWWwWwx...",
    "....xwWwxx....",
)
HEAD_AT = (2, 1)
LENS_AT = (5, 4)                             # in the frame: 2 x 2, stamped after the outline

TORSO = (                                    # 11 x 9: the cowl's roll behind the neck, the robe, the apron with its strap and the sign
    "......iJKJi",
    "..cddcJKKJj",
    ".cddnoojJJj",
    ".cdnooonmjt",
    ".cdnnoonmta",
    ".cdnnnnnmca",
    ".bcnnnnnmca",
    ".bclllllmba",
    ".bccbcbcbba",
)
TORSO_AT = (5, 11)
SIGN = ((0, -1), (-1, 0), (1, 0), (0, 1))    # their cog, one tooth a side; the paint goes corner to corner


def part(rows, at, dx=0, dy=0):
    p = Pix(FW, FH)
    p.rows(at[0] + dx, at[1] + dy, rows, KEY)
    return p


def brass_arm(shoulder, hand, orb=False):
    """The arm they gave him: a round shoulder, two tubes, a lit elbow, three fingers."""
    p = Pix(FW, FH)
    M = T["MASK"]
    sx, sy = shoulder
    hx, hy = hand
    ex, ey = sx + (hx - sx) * 0.5 - (0.6 if hy > sy else 0), sy + (hy - sy) * 0.5
    thick(p, (sx, sy), (ex, ey), 1.35, M, 4, 3, 1)
    thick(p, (ex, ey), (hx, hy), 1.1, M, 3, 2, 1)
    for ox, oy, i in ((-1, 0, 4), (0, 0, 3), (-1, 1, 3), (0, 1, 1)):
        p.put(int(hx) + ox, int(hy) + oy, M, i)
    p.outline()
    p.put(int(sx) - 1, int(sy) - 1, M, 4, lock=True)
    p.put(int(round(ex)), int(round(ey)), T["LENS"], 2, lock=True)
    if orb:
        for ox, oy, c in ((-1, -2, 7), (0, -2, 5), (-2, -1, 6), (-1, -1, 8), (0, -1, 6), (1, -1, 3), (-1, 0, 5), (0, 0, 4)):
            p.put(int(hx) + ox - (1 if hx < sx else 0), int(hy) + oy - 1, tuple(G), c, lock=True)
    return p


def sleeve_arm(shoulder, hand):
    """The other one: the robe's sleeve rolled to the elbow, an old man's forearm."""
    p = Pix(FW, FH)
    sx, sy = shoulder
    hx, hy = hand
    ex, ey = sx + (hx - sx) * 0.5, sy + (hy - sy) * 0.5
    thick(p, (sx, sy), (ex, ey), 1.4, T["ROBE"], 4, 3, 1)
    thick(p, (ex, ey), (hx, hy), 1.0, T["SKIN"], 4, 3, 2)
    p.put(int(round(ex)), int(round(ey)), T["ROBE"], 4)
    p.put(int(round(ex)) - 1, int(round(ey)), T["ROBE"], 5)
    p.put(int(hx), int(hy) + 1, T["SKIN"], 2)
    p.outline()
    return darker(p) if False else p


def leg(hip, foot, lift=0, far=False):
    p = Pix(FW, FH)
    hx, hy = hip
    fy = SOLE - lift
    knee = ((hx + foot) / 2.0 - 0.5, (hy + fy) / 2.0)
    thick(p, (hx, hy), knee, 1.5, T["ROBE"], 3, 2, 1)
    thick(p, knee, (foot + 0.5, fy - 2.0), 1.3, T["BOOT"], 3, 2, 1)
    for xx in range(foot - 3, foot + 2):
        p.put(xx, fy - 1, T["BOOT"], 3 if xx < foot - 1 else 2)
        p.put(xx, fy, T["BOOT"], 1)
    p.outline()
    return darker(p) if far else p


def sit_leg(hip, far=False):
    p = Pix(FW, FH)
    hx, hy = hip
    knee = (hx - 4, hy)
    thick(p, (hx, hy), knee, 1.7, T["ROBE"], 4, 3, 1)
    heel = (knee[0] + 1, SOLE - 2)
    thick(p, knee, heel, 1.3, T["BOOT"], 3, 2, 1)
    for xx in range(int(heel[0]) - 3, int(heel[0]) + 1):
        p.put(xx, SOLE - 1, T["BOOT"], 3 if xx < int(heel[0]) - 1 else 2)
        p.put(xx, SOLE, T["BOOT"], 1)
    p.outline()
    return darker(p) if far else p


def skirt(b, front, back, near_foot):
    """The robe from the belt to the shins, wide enough for both legs, the apron's lower half over its front; its folds follow the stride."""
    p = Pix(FW, FH)
    top, hem = 19 + b, 23
    for y in range(top, hem + 1):
        t = (y - top) / max(1, hem - top)
        x0 = round(6 + (front - 6) * t)
        x1 = round(14 + (back - 14) * t)
        ap0, ap1 = x0 + 2, round(12 + (near_foot + 2 - 12) * t * 0.6)
        for x in range(x0, x1 + 1):
            k = (x - x0) / max(1, x1 - x0)
            if ap0 <= x <= ap1 and y < hem:
                v = 4 if x == ap0 else 2 if x == ap1 else 3
                p.put(x, y, T["APRON"], v - (1 if y == hem - 1 else 0))
            else:
                fold = (x + y // 2 + near_foot) % 4 == 0
                p.put(x, y, T["ROBE"], (4 if k < 0.2 else 3 if k < 0.6 else 2) - (1 if fold else 0))
    p.outline()
    for x in range(round(6 + (front - 6)) + 1, round(14 + (back - 14))):       # what is left of the gold hem
        if x % 3 != 0 and (x, hem) in p.m:
            p.put(x, hem, T["HEM"], 2 if x < 10 else 1, lock=True)
    return p


class Pose:
    def __init__(self, bob=0, near_foot=8, far_foot=11, near_lift=0, far_lift=0, brass=(5, 19), sleeve=(14, 20), sit=False, mouth=False, blink=False, orb=False):
        self.bob, self.near_foot, self.far_foot, self.near_lift, self.far_lift = bob, near_foot, far_foot, near_lift, far_lift
        self.brass, self.sleeve, self.sit, self.mouth, self.blink, self.orb = brass, sleeve, sit, mouth, blink, orb


FRONT, BACK = (7, 13), (13, 14)
NEAR_HIP, FAR_HIP = (9, 19), (11, 19)


def sign(img, b):
    """Their cog, four teeth and a rim, and two strokes of red paint across it."""
    x, y = 9, 16 + b
    H, P = T["HEM"], T["PAINT"]
    for dx, dy, i in ((0, -2, 3), (-2, 0, 3), (2, 0, 2), (0, 2, 2)):
        img.put(x + dx, y + dy, H, i)
    for k in (-2, -1, 0, 1, 2):
        img.put(x + k, y + k, P, 3 if k < 1 else 2)
        img.put(x - k, y + k, P, 3 if k < 0 else 2)


def belt(img, b):
    """A tool belt over the robe, a brass buckle, a burin and a small hammer in it."""
    y = 19 + b
    for x in range(6, 15):
        if (x, y) in img.m:
            img.put(x, y, T["APRON"], 1 if x > 11 else 2)
    img.put(10, y, T["HEM"], 3)
    img.put(11, y, T["HEM"], 2)
    for q, i in ((0, 4), (1, 3), (2, 2)):
        img.put(13, y + q - 1, tuple(ST), 8 - q * 2)


def frame(p):
    img = Pix(FW, FH)
    b = 2 if p.sit else p.bob
    if p.sit:
        blit(img, sit_leg((FAR_HIP[0], FAR_HIP[1] + b), far=True))
        blit(img, sit_leg((NEAR_HIP[0], NEAR_HIP[1] + b)))
    else:
        blit(img, leg((FAR_HIP[0], FAR_HIP[1] + b), p.far_foot, p.far_lift, far=True))
        blit(img, leg((NEAR_HIP[0], NEAR_HIP[1] + b), p.near_foot, p.near_lift))
        blit(img, skirt(b, min(6, min(p.near_foot, p.far_foot) - 2), max(14, max(p.near_foot, p.far_foot) + 2), p.near_foot))
    t = part(TORSO, TORSO_AT, 0, b)
    t.outline()
    blit(img, t)
    if not p.sit:
        belt(img, b)
    sign(img, b)
    blit(img, sleeve_arm((BACK[0], BACK[1] + b), (p.sleeve[0], p.sleeve[1] + b)))
    rows = list(HEAD)
    if p.mouth:
        rows[9] = "..xWVpyyWWxwx."
        rows[10] = "..wVWWpWWWwx.."
        rows[13] = "...xwWWwxx...."
    h = part(rows, HEAD_AT, 0, b)
    h.outline(skip=(T["LENS"],))
    blit(img, h)
    lx, ly = LENS_AT[0], LENS_AT[1] + b
    L = T["LENS"]
    for ox, oy, i in ((0, 0, 3), (1, 0, 2), (0, 1, 2), (1, 1, 1)):
        img.put(lx + ox, ly + oy, L, i if not p.blink else max(0, i - 2), lock=True)
    ex, ey = 10, 5 + b                                                          # his own eye, beyond the break
    img.put(ex, ey, T["SKIN"], 1 if p.blink else 0, lock=True)
    img.put(ex - 1, ey - 1, T["HAIR"], 2, lock=True)                             # a white brow
    img.put(ex, ey - 1, T["HAIR"], 3, lock=True)
    blit(img, brass_arm((FRONT[0], FRONT[1] + b), (p.brass[0], p.brass[1] + b), p.orb))
    return img


def walk_pose(k):
    """As the Broker's: a foot is down while it moves back and lifts as it swings forward."""
    ph = 2.0 * math.pi * k / 14.0
    s = math.cos(ph)
    swing = int(round(2.0 * s))
    return Pose(bob=-1 if abs(s) < 0.45 else 0, near_foot=8 + int(round(-3.0 * s)), far_foot=11 + int(round(3.0 * s)), near_lift=1 if math.sin(ph) < -0.5 else 0, far_lift=1 if math.sin(ph) > 0.5 else 0,
                brass=(5 + (1 if swing > 0 else -1 if swing < -1 else 0), 19), sleeve=(14 - swing, 20))


FRAMES = ([Pose(), Pose(near_foot=6, far_foot=13, near_lift=1, brass=(4, 16), sleeve=(16, 15))] + [walk_pose(k) for k in range(14)]
          + [Pose(brass=(3, 14), orb=True), Pose(brass=(3, 11), orb=True), Pose(sit=True, brass=(5, 18), sleeve=(12, 19)), Pose(mouth=True), Pose(blink=True)]
          + [Pose(brass=(9, 9), orb=True), Pose(brass=(6, 5), orb=True), Pose(brass=(2, 11)), Pose(brass=(4, 17))])


def head_only(blink=False):
    p = Pix(14, 14)
    p.rows(0, 0, HEAD, KEY)
    p.outline()
    L = T["LENS"]
    for ox, oy, i in ((0, 0, 3), (1, 0, 2), (0, 1, 2), (1, 1, 1)):
        p.put(LENS_AT[0] - HEAD_AT[0] + ox, LENS_AT[1] - HEAD_AT[1] + oy, L, max(0, i - 2) if blink else i, lock=True)
    p.put(8, 4, T["SKIN"], 1 if blink else 0, lock=True)
    p.put(7, 3, T["HAIR"], 2, lock=True)
    p.put(8, 3, T["HAIR"], 3, lock=True)
    return p


def head_icon():
    im = head_only().image()
    return im.crop(im.getbbox())


FACE = (                                     # 11 x 11, for the bubble
    "...qRRQq...",
    ".hGIRQQqx..",
    "hHIHGhQqwx.",
    "gHHHGhqqWwx",
    "hGGgGqqqWwx",
    ".hghqqqpwx.",
    "qRQqxqqwx..",
    ".xWVWWwwx..",
    ".wVWWWWwx..",
    "..wWWwwx...",
    "...xwwx....",
)


def emote(k):
    p = Pix(17, 14)
    p.rows(3, 1, FACE, KEY)
    p.outline()
    L = T["LENS"]
    for ox, oy, i in ((0, 0, 3), (1, 0, 2), (0, 1, 2), (1, 1, 1)):
        p.put(5 + ox, 3 + oy, L, max(0, i - 2) if k else i, lock=True)
    p.put(9, 4, T["SKIN"], 1 if k else 0, lock=True)
    return p.image()


def emotes():
    out = Image.new("RGBA", (34, 14), (0, 0, 0, 0))
    for k in range(2):
        out.alpha_composite(emote(k), (k * 17, 0))
    return out


def gores():
    def crop(p):
        im = p.image()
        return im.crop(im.getbbox())
    return {"BannedCultist_GoreHead": crop(head_only()), "BannedCultist_GoreArm": crop(brass_arm((5, 3), (5, 11))), "BannedCultist_GoreLeg": crop(leg((7, SOLE - 9), 8))}


def sheet():
    out = Image.new("RGBA", (FW, FH * len(FRAMES)), (0, 0, 0, 0))
    for k, p in enumerate(FRAMES):
        out.alpha_composite(frame(p).image(), (0, k * FH))
    return out


def preview(path, scale=6):
    n, cols = len(FRAMES), 13
    out = Image.new("RGBA", (FW * cols, FH * 4), (36, 40, 48, 255))
    for t, theme in enumerate((NORMAL, SHIMMER)):
        set_theme(theme)
        s = sheet()
        band = Image.new("RGBA", (FW * cols, FH * 2), (64, 70, 92, 255) if t == 0 else (150, 180, 210, 255))
        for k in range(n):
            band.alpha_composite(s.crop((0, k * FH, FW, (k + 1) * FH)), ((k % cols) * FW, (k // cols) * FH))
        if t == 0:
            band.alpha_composite(head_icon(), (12 * FW + 2, FH + 4))
        else:
            band.alpha_composite(emotes().crop((0, 0, 17, 14)), (12 * FW + 1, FH + 6))
        out.paste(band, (0, t * FH * 2))
    set_theme(NORMAL)
    out.resize((out.width * scale, out.height * scale), Image.NEAREST).save(path)
    print("preview", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    export(sheet(), OUT + "BannedCultist.png")
    export(head_icon(), OUT + "BannedCultist_Head.png")
    export(emotes(), OUT + "BannedCultistEmote.png")
    for name, im in gores().items():
        export(im, OUT + "Gores/" + name + ".png")
    set_theme(SHIMMER)
    export(sheet(), OUT + "BannedCultist_Shimmer.png")
    export(head_icon(), OUT + "BannedCultist_Shimmer_Head.png")
    set_theme(NORMAL)
    if a.preview:
        preview(a.preview)
