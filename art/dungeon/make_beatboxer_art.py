"""Source for the Beat-Boxer, a Cogpunk enemy of the Dungeon, and its Spring Gloves (D4). Run from the repo root:

    python -P art/dungeon/make_beatboxer_art.py [--preview FILE] [--no-export]

Redrawn 0.67.0 (user, 2026-12-23: "rework/redesign the beatboxer enemy as it is bellow average in quality and does not propper look
like a boxing robot"; the 2026-11 versions, with a golden microphone for a far fist and a bare dome of a head, are in previous/). A
heavyweight boxing robot in its guard, facing left (D4 rule 8):
  - padded red headgear with a brass cog on the brow and a cheek pad, a dark visor with two burning eyes, a grille for a jaw;
  - a riveted steel barrel of a chest with a speaker in it (it beats: it swells and glows before a combo), a champion's belt with a
    gold plate, blue satin trunks with a white stripe, high laced boxing boots with white soles;
  - round pauldrons with a red band, piston arms whose forearms are coil springs, a red glove on each; a copper exhaust on its back.

Hand-placed pixel maps on shaped limbs (art/templates/partkit.py, the Mechactus Core mech's method). Three planes
(DepthLayers.DrawWalker grid sheets, two columns): far (far leg and arm, a step darker), middle (exhaust, trunks, chest, head), near
(near leg and arm); the glow sheet holds the eyes and the speaker. Poses move whole maps by whole pixels (D4 rule 17).

    0-7    Walk        a boxer's step, the guard rolling with it          20-22  PunchNear  the near arm thrown, its glove away on its spring
    8-11   Idle        bouncing on its toes, the gloves pumping           23-25  PunchFar   the cross: the far shoulder turned in
    12-14  Air         off the ground: rise, top, fall                    26-28  Recover    the gloves home, back into the guard
    15-19  Windup      the near fist cocked by the chin, the springs squeezed, the speaker beating (the telegraph)

Outputs: Content/Dungeon/NPCs/BeatBoxer.png, _Far, _Near, _Glow, BeatBoxerRigData.cs; Projectiles/SpringPunch.png (28 x 24, the glove
in flight), SpringPunch_Spring.png (one cell of its coil); NPCs/BeatRing.png (the beat's sound ring, 5 frames); Items/SpringGloves.png;
Gores/BeatBoxer_Gore*.png.
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from partkit import Canvas, Cells, Kit, bend, check, cropped, export, flat, glow_of, image, sheet_preview, smooth  # noqa: E402,F401
from rig import RAMP  # noqa: E402

OUT = "Content/Dungeon/"
ST, CR, DE, GI, SM, EM, CO = (RAMP[k] for k in ("steel", "crimson", "denim", "gilt", "steam", "ember", "copper"))
# letters: steel 0-8; crimson leather a-f; blue satin g-l; gold U-Z (dark to light); white cloth s-v; copper m-o; ember p-r (glows)
KEY = {str(i): ST[i] for i in range(9)}
KEY.update(zip("abcdef", CR))
KEY.update(zip("ghijkl", DE))
KEY.update(zip("UVWXYZ", (GI[0], GI[1], GI[3], GI[5], GI[7], GI[8])))
KEY.update(zip("stuv", SM))
KEY.update(zip("mno", CO[1:4]))
KEY.update(zip("pqr", EM[1:]))
KIT = Kit(KEY, [ST, CR, DE, GI, SM, EM, CO], glow="pqr")

HEAD = check((
    "...aaaaaaa...",
    ".aaeffeedcaa.",
    "aeffeeeddccba",
    "aeXZYeeeedcba",
    "adYUXddddccba",
    "abWXWcccbbaaa",
    "0111111110aca",
    "0qrr1qrr1aeda",
    "0pqq1pqq1adYa",
    "087776554acWa",
    "0716161430ab.",
    ".065554430a..",
    "..00000000...",
), "HEAD")
TORSO = check((
    "....0000000000..",
    "..00888777766500",
    ".088877777766550",
    "0887000077766540",
    "0870233407666Y40",
    "0802334450665540",
    "0803ZY4450555X40",
    "0703YX4450544440",
    "0660344405444330",
    "0665000055443320",
    ".06555554443332.",
    ".05444Y443Y3220.",
    "..000000000000..",
), "TORSO")
SPEAKER = (1, 3)                                  # its place on the chest map; the beat swells its cone
BEAT = (check((
    "..0000..",
    ".023340.",
    "02334450",
    "03ZY4450",
    "03YX4450",
    "0344405.".replace("5.", "50"),
    ".000000.",
), "BEAT0"), check((
    "..0000..",
    ".034450.",
    "03qqp450",
    "0qrrqp50",
    "0qrrqp50",
    "03qqp450",
    ".000000.",
), "BEAT1"), check((
    ".000000.",
    "03qqqp40",
    "0qrrrqp0",
    "0rvvrrq0",
    "0rvvrrq0",
    "0qrrrqp0",
    ".000000.",
), "BEAT2"))
TRUNKS = check((                                  # the belt and the seat; each leg of the trunks rides its own thigh (SHORT)
    "..0WXYYXW000000.",
    ".0uXYZZYXvuutts0",
    ".0tXYUXYXuuttss0",
    "..0WXYXWkkkjjih0",
    ".0klkWkjjjkjjih0",
    ".0kkkkjjjjjjiih0",
    "..000000000000..",
), "TRUNKS")
SHORT = check((
    ".0lkkjvt0",
    "0llkkjvt0",
    "0lkkjjvt0",
    "0kkjjivs0",
    ".0000000.",
), "SHORT")
BOOT = check((
    "...aaaaa..",
    "...0vuts0.",
    "..aeedcca.",
    "..duedcba.",
    "..aeedccba",
    ".aduedccba",
    "aeeeddccba",
    "0vuuuttss0",
    ".00000000.",
), "BOOT")
BOOT_TOE = check((                                # pushing off: the heel up
    "....aaaaa.",
    "....0vuts0",
    "...aeedcca",
    "..aduedcba",
    ".aaeedccba",
    "aeduedccbs",
    "aeeedccbs0",
    "0vuutts00.",
    ".000000...",
), "BOOT_TOE")
BOOT_HEEL = check((                               # coming down: the toe up
    "...aaaaa..",
    "...0vuts0.",
    "..aeedcca.",
    ".aduedcba.",
    "aeeedccba.",
    "aeduedccba",
    "0vueddccba",
    ".00uuttss0",
    "...000000.",
), "BOOT_HEEL")
BOOTS = {"flat": BOOT, "toe": BOOT_TOE, "heel": BOOT_HEEL}
GLOVE = check((
    "....aaaaa.....",
    "..aaeffeda....",
    ".aefaeeddca00.",
    "aeffeaaaddaut0",
    "aefeeeeaadauX0",
    "adeeeedddcauY0",
    "addeeedddcauX0",
    "acdddddccbaus0",
    ".accdddccba00.",
    "..abccccba....",
    "...aaaaaa.....",
), "GLOVE")
CUFF = (11.0, 5.0)                                # where the spring joins it: the map turns about this point
SHOULDER = check((
    "..000000..",
    ".08877760.",
    "0888777650",
    "0877YX7650",
    "0776WX6540",
    "0dedccbba0",
    ".0dccbba0.",
    "..000000..",
), "SHOULDER")
ELBOW = check((
    ".000.",
    "06540",
    "05Y30",
    "04320",
    ".000.",
), "ELBOW")
KNEE = check((
    ".0000.",
    "087650",
    "07Y540",
    "065430",
    ".0000.",
), "KNEE")
SOCKET = check((                                  # an arm whose glove is away: the brass plate its spring runs out of
    ".UU..",
    "UZY0.",
    "UYX60",
    "UYX50",
    "UXW40",
    "UWV0.",
    ".UU..",
), "SOCKET")
EXHAUST = check((
    ".000.....",
    "0o1m0....",
    "0onnm000.",
    ".0on0o1m0",
    ".0on0onnm".replace("nnm", "nm0"),
    ".0on00on0",
    ".0nm00nm0",
    ".0nm00nm0",
    ".0nm00nm0",
), "EXHAUST")

ARM = (ST[7], ST[6], ST[4], ST[3])
COIL = (ST[8], ST[6], ST[4], ST[3])
JOINT = (ST[4], ST[3], ST[2], ST[1])
UPPER, FORE = 7.0, 9.0
THIGH, SHIN = 3.7, 3.3


class Pose:
    """bob: px the body sinks; lean: px the upper body goes back (+) or in (-); turn: px the far shoulder comes round; hands: the
    cuffs (x, y, the glove's angle, degrees down from level) from the body; gloves: whether each is on; feet: (x, lift, which map);
    beat: the speaker's look; head: its own offset."""

    def __init__(self, bob=0, lean=0, turn=0, near=(-3, -17, 0), far=(-9, -24, 40), near_glove=True, far_glove=True, near_foot=(-6, 0, "flat"),
                 far_foot=(8, 0, "flat"), beat=0, head=(0, 0), hips=(-3.0, 3.5)):
        self.bob, self.lean, self.turn, self.near, self.far = bob, lean, turn, near, far
        self.near_glove, self.far_glove, self.near_foot, self.far_foot = near_glove, far_glove, near_foot, far_foot
        self.beat, self.head, self.hips = beat, head, hips


def leg(cv, hip, foot):
    """A thigh in its leg of the trunks, a plated knee, a shin, the boot."""
    fx, lift, look = foot
    ankle = (fx + 1.0, -7.5 + lift)
    knee, ankle = bend(hip, ankle, THIGH, SHIN, 1)                       # knees to the front
    cv.limb(hip, knee, 5, JOINT, ST[0])
    cv.limb(knee, ankle, 4, ARM, ST[0])
    cv.rows(fx - 5, -8 + lift, BOOTS[look])
    cv.rows(hip[0] - 4.5 + (knee[0] - hip[0]) * 0.3, hip[1] - 2.0, SHORT)
    cv.rows(knee[0] - 3.0, knee[1] - 1.6, KNEE)


def arm(cv, shoulder, hand, glove, side):
    """Shoulder to cuff: a piston down to the elbow, then the coil; the glove on its end, or the bare socket. Returns the cuff."""
    x, y, angle = hand
    elbow, cuff = bend(shoulder, (x, y), UPPER, FORE, side)
    cv.limb(shoulder, elbow, 4, JOINT, ST[0])
    cv.tube([elbow, cuff], [4, 4], COIL, ST[0], rings=(2, 3))
    cv.rows(elbow[0] - 2.0, elbow[1] - 2.5, ELBOW)
    if glove:
        cv.turned(GLOVE, CUFF, angle, (math.floor(cuff[0]) + 0.5, math.floor(cuff[1]) + 0.5), "a")
    else:
        cv.rows(cuff[0] - 3.0, cuff[1] - 3.5, SOCKET)
    return cuff


def frame(p):
    far, mid, near = KIT.canvas(1), KIT.canvas(), KIT.canvas()
    bx, by = p.lean, p.bob
    hip_y = -11.0 + by
    leg(far, (p.hips[1], hip_y), p.far_foot)
    far_cuff = arm(far, (-4.0 + bx - p.turn, -23.0 + by), (p.far[0] + bx, p.far[1] + by, p.far[2]), p.far_glove, -1)
    mid.rows(5 + bx, -34 + by, EXHAUST)
    mid.rows(-7, -14 + by, TRUNKS)
    mid.rows(-8 + bx, -26 + by, TORSO)
    mid.rows(-8 + bx + SPEAKER[0], -26 + by + SPEAKER[1], BEAT[p.beat])
    mid.rows(-10 + bx + p.head[0], -36 + by + p.head[1], HEAD)
    leg(near, (p.hips[0], hip_y), p.near_foot)
    shoulder = (8.0 + bx + p.turn, -22.0 + by)
    near_cuff = arm(near, shoulder, (p.near[0] + bx, p.near[1] + by, p.near[2]), p.near_glove, -1)
    near.rows(shoulder[0] - 5, shoulder[1] - 4, SHOULDER)
    return far, mid, near, far_cuff, near_cuff


WALK, STRIDE, LIFT = 8, 4.0, 3.0


def walk_foot(phase, middle):
    """A foot's place at a phase of the walk: 0 it lands in front, 0.5 it leaves the ground behind (it slides back as the body goes on)."""
    phase %= 1.0
    if phase < 0.5:
        x = -STRIDE + 4.0 * STRIDE * phase
        return int(round(middle + x)), 0, "heel" if phase < 0.06 else ("toe" if phase > 0.4 else "flat")
    k = (phase - 0.5) * 2.0
    return int(round(middle + STRIDE - 2.0 * STRIDE * smooth(k))), -int(round(math.sin(math.pi * k) * LIFT)), "toe" if k < 0.55 else "heel"


def frames():
    out = []
    for f in range(WALK):
        ph = f / WALK
        roll = (0, 0, 1, 1, 0, 0, -1, -1)[f]                             # the guard rolls with the step
        out.append(("Walk", Pose(bob=(0, 1, 1, 0)[f % 4], near_foot=walk_foot(ph, -2.0), far_foot=walk_foot(ph + 0.5, 4.0),
                                 near=(-3 + min(roll, 0), -17 + (roll > 0), 0), far=(-9 - max(roll, 0), -24 - (roll < 0), 40), hips=(-2.0, 2.5))))
    for bob, dn, df in ((0, 0, 0), (1, 0, -1), (1, 1, 0), (0, 1, 1)):     # on its toes, one glove after the other
        out.append(("Idle", Pose(bob=bob, near=(-3, -17 + dn, 0), far=(-9, -24 + df, 40), far_foot=(8, 0, "flat" if bob else "toe"))))
    out.append(("Air", Pose(bob=-1, lean=-1, near=(-3, -18, -12), far=(-9, -25, 40), near_foot=(-6, -3, "toe"), far_foot=(7, -1, "toe"))))
    out.append(("Air", Pose(bob=-2, near=(-3, -18, -12), far=(-9, -25, 40), near_foot=(-6, -4, "flat"), far_foot=(6, -4, "toe"))))
    out.append(("Air", Pose(bob=0, lean=1, near=(-2, -19, -20), far=(-9, -26, 50), near_foot=(-7, -2, "heel"), far_foot=(8, -2, "flat"))))
    # the telegraph: the near fist drawn back past the chin, the body wound up behind it, held on the beat
    out.append(("Windup", Pose(lean=1, near=(-1, -18, 8), far=(-10, -24, 34), beat=1)))
    out.append(("Windup", Pose(bob=1, lean=2, near=(2, -19, 14), far=(-11, -23, 26), beat=0)))
    out.append(("Windup", Pose(bob=1, lean=3, near=(4, -20, 18), far=(-12, -23, 20), beat=2, near_foot=(-7, 0, "flat"))))
    out.append(("Windup", Pose(bob=2, lean=3, near=(5, -20, 18), far=(-12, -23, 20), beat=1, near_foot=(-7, 0, "flat"))))
    out.append(("Windup", Pose(bob=2, lean=3, near=(5, -20, 20), far=(-12, -23, 20), beat=2, near_foot=(-7, -1, "heel"))))
    # the jab: everything goes in behind it
    for lean, head in ((-1, (0, 0)), (-3, (-1, 0)), (-3, (-1, 1))):
        out.append(("PunchNear", Pose(bob=1, lean=lean, near=(-9, -17, 0), far=(-6, -25, 56), near_glove=False, near_foot=(-10, 0, "flat"),
                                      far_foot=(8, 0, "toe"), head=head, beat=1 if lean == -1 else 0)))
    # the cross: the far shoulder comes round and goes in a little over the first, the near arm still out on its spring; then the near
    # glove is home and the far one still away
    out.append(("PunchFar", Pose(bob=1, lean=-3, turn=2, near=(-8, -17, 0), far=(-11, -19, 0), near_glove=False, far_glove=False,
                                 near_foot=(-10, 0, "flat"), far_foot=(7, 0, "toe"), head=(-1, 0), beat=2)))
    out.append(("PunchFar", Pose(bob=1, lean=-3, turn=4, near=(-7, -17, 0), far=(-12, -19, 0), near_glove=False, far_glove=False,
                                 near_foot=(-10, 0, "flat"), far_foot=(6, 0, "toe"), head=(-2, 1), beat=1)))
    out.append(("PunchFar", Pose(bob=1, lean=-3, turn=4, near=(-2, -16, 0), far=(-12, -19, 0), far_glove=False,
                                 near_foot=(-10, 0, "flat"), far_foot=(6, 0, "toe"), head=(-1, 0))))
    out.append(("Recover", Pose(bob=1, lean=-1, turn=1, near=(-3, -16, 0), far=(-10, -22, 22), near_foot=(-8, 0, "flat"), far_foot=(8, 0, "flat"))))
    out.append(("Recover", Pose(bob=1, near=(-3, -16, 0), far=(-9, -23, 34), near_foot=(-7, 0, "flat"))))
    out.append(("Recover", Pose(near=(-3, -17, 0), far=(-9, -24, 40))))
    return out


# the glove in flight, its coil, the accessory, the parts it leaves ----------------------------------------------------------

def fist():
    """14 x 12 art px: the glove alone, level, its spring joining it on the right at the middle row."""
    cv = KIT.canvas()
    cv.rows(0, 0, GLOVE)
    return image(cv, 14, 12, 0, 1)


SPRING = check((
    ".oo.",
    "ohlo",
    "olmo",
    "omdo",
    ".oo.",
), "SPRING")


def spring_cell():
    """One 4x5 cell of the coil (8x10 in game): a steel loop seen from the side, lit on its upper left."""
    pal = {"o": ST[0], "h": ST[8], "l": ST[6], "m": ST[4], "d": ST[2]}
    im = Image.new("RGBA", (4, 5), (0, 0, 0, 0))
    for y, row in enumerate(SPRING):
        for x, ch in enumerate(row):
            if ch in pal:
                im.putpixel((x, y), tuple(pal[ch]) + (255,))
    return im


def spring_gloves_icon():
    """17 x 14: a glove on its coil spring (item palette: at most 16 colours, so the coil keeps to four steels)."""
    cv = KIT.canvas()
    cv.tube([(10.0, 6.0), (13.5, 3.5), (15.0, 0.5)], [4, 4, 4], (ST[8], ST[5], ST[3]), ST[0], rings=(2, 3))
    cv.rows(0, 1, GLOVE)
    return cropped(cv)


RINGS, RING = 5, 28                              # the beat's sound rings: frames, the side of a cell (art px)


def beat_ring(k):
    """Frame k of the ring a beat sends out of the speaker: it opens and breaks up into arcs as it goes."""
    im = Image.new("RGBA", (RING, RING), (0, 0, 0, 0))
    r = (3.4, 6.2, 8.8, 11.0, 12.8)[k]
    cols = ((EM[3], EM[3]), (EM[3], EM[2]), (EM[2], EM[2]), (EM[2], EM[1]), (EM[1], EM[1]))[k]
    gap = (0.0, 0.0, 0.18, 0.42, 0.66)[k]                                 # how much of each quarter is gone
    c = RING / 2.0
    for y in range(RING):
        for x in range(RING):
            dx, dy = x + 0.5 - c, y + 0.5 - c
            d = math.hypot(dx, dy)
            if abs(d - r) > (0.95 if k < 3 else 0.6):
                continue
            q = (math.atan2(dy, dx) / (math.pi / 2) + 0.5) % 1.0          # 0..1 through each quarter, its middle on the axes
            if abs(q - 0.5) > 0.5 - gap / 2:
                continue
            im.putpixel((x, y), tuple(cols[0] if d < r else cols[1]) + (255,))
    return im


def gores():
    head, chest, glove, boot = (KIT.canvas() for _ in range(4))
    head.rows(0, 0, HEAD)
    chest.rows(0, 0, TORSO)
    glove.rows(0, 0, GLOVE)
    boot.rows(0, 0, BOOT)
    return {"Head": cropped(head), "Chest": cropped(chest), "Glove": cropped(glove), "Boot": cropped(boot)}


COLUMNS = 2


def write_rig(path, cells, fr, planes):
    names = [n for n, _ in fr]
    seq = []
    for name in dict.fromkeys(names):
        seq.append("%s = %d, %sFrames = %d" % (name, names.index(name), name, names.count(name)))
    # where a spring leaves its socket (its plate's front), from the origin, game px
    near = [(round((pl[4][0] - 2.5) * 2), round(pl[4][1] * 2)) for pl in planes]
    far = [(round((pl[3][0] - 2.5) * 2), round(pl[3][1] * 2)) for pl in planes]
    pn, pf = near[names.index("PunchNear") + 1], far[names.index("PunchFar") + 1]
    pipes = [((9 + p.lean) * 2, (-33 + p.bob) * 2) for _, p in fr]

    def table(name, values):
        return "\t\tpublic static readonly sbyte[] %s = { %s };" % (name, ", ".join(str(v) for v in values))
    text = """// <auto-generated> by art/dungeon/make_beatboxer_art.py - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.Dungeon.NPCs
{
	/// <summary>The Beat-Boxer's grid sheets (game px, facing left): far, middle, near planes and the glow, equal cells in columns with 2 px
	/// beside and under each; the origin is the ground point between its feet. The shoulders are where its two springs run out of their
	/// brass sockets in a punch, from the origin; the sockets are the same points in every frame (for the drawing), the pipes the mouth of
	/// its exhaust. WalkCycle: px walked in one turn of the walk (its planted feet don't slide).</summary>
	public static class BeatBoxerRigData
	{
		public const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Columns = %d, Frames = %d;
		public const int %s;
		public const int WalkCycle = %d;
		public const int NearShoulderX = %d, NearShoulderY = %d, FarShoulderX = %d, FarShoulderY = %d;
%s
%s
%s
%s
%s
%s
	}
}
""" % (cells.w * 2, cells.h * 2, cells.ox * 2, cells.oy * 2, COLUMNS, len(fr), ", ".join(seq), round(STRIDE * 8), pn[0], pn[1], pf[0], pf[1],
       table("NearSocketX", [q[0] for q in near]), table("NearSocketY", [q[1] for q in near]),
       table("FarSocketX", [q[0] for q in far]), table("FarSocketY", [q[1] for q in far]),
       table("PipeX", [q[0] for q in pipes]), table("PipeY", [q[1] for q in pipes]))
    with open(os.path.join(os.getcwd(), path), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("wrote", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--scale", type=int, default=7)
    ap.add_argument("--cols", type=int, default=8)
    ap.add_argument("--no-export", action="store_true")
    a = ap.parse_args()
    fr = frames()
    planes = [frame(p) for _, p in fr]
    if a.preview:
        sheet_preview([flat(pl[:3]) for pl in planes], a.preview, a.scale, a.cols)
    if a.no_export:
        return
    cells = Cells([cv for pl in planes for cv in pl[:3]], COLUMNS)
    for k, suffix in enumerate(("_Far", "", "_Near")):
        export(cells.grid([pl[k] for pl in planes]), OUT + "NPCs/BeatBoxer%s.png" % suffix)
    export(cells.grid([glow_of(pl[:3]) for pl in planes], True), OUT + "NPCs/BeatBoxer_Glow.png")
    write_rig(OUT + "NPCs/BeatBoxerRigData.cs", cells, fr, planes)
    export(fist(), OUT + "Projectiles/SpringPunch.png")
    export(spring_cell(), OUT + "Projectiles/SpringPunch_Spring.png")
    export(spring_gloves_icon(), OUT + "Items/SpringGloves.png")
    for name, im in gores().items():
        export(im, OUT + "Gores/BeatBoxer_Gore%s.png" % name)
    rings = Image.new("RGBA", (RING, (RING + 1) * RINGS), (0, 0, 0, 0))
    for k in range(RINGS):
        rings.paste(beat_ring(k), (0, k * (RING + 1)))
    export(rings, OUT + "NPCs/BeatRing.png")


if __name__ == "__main__":
    main()
