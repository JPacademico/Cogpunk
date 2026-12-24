"""Source for the Mechromancer, a Blood Moon mini-boss (D4): itself, its clockwork halo, its eyes, its Soul Fire Cog and its graves. Run from
the repo root:

    python -P art/bloodmoon/make_mechromancer_art.py [--preview FILE] [--only Float0,Cast3] [--scale 6] [--no-export]

v3, 0.72.0 (user: "redesign/rework the mechromancer so it looks cooler and better quality"). v2 (2026-11-16, flat and boxy: a front view in
brown) is previous/make_mechromancer_art_0-71-0.py, v1 previous/make_mechromancer_art_v1_2026-11-12.py. What the user set stays: a robot
necromancer with a brass skull (2026-11-12), hooded and ram-horned in a dark gilt robe, clawed hands in green fire, green eyes floating round
it (their painting of 2026-11-16, for the idea only).

A gaunt machine hunched in a torn violet robe, floating, facing left in three-quarter view, lit from the top-left. A deep cowl with ram's horns;
in it a brass skull whose jaw drops when it chants, soul fire in its sockets and behind its teeth. The robe hangs open over brass ribs with a
furnace of soul fire in them. Bell sleeves lined in crimson, long brass claws. Behind its shoulders turns a halo: a broken gear with soul fire
for its missing teeth, which it throws.

mechromancer_parts.py holds the pieces. Three planes (DepthLayers.DrawWalker grid sheets): far (the arm it casts with, the far horn), middle
(robe, ribs, mantle, cowl, skull), near (the other arm, the near horn); the glow sheet holds the soul fire. The halo and the eyes are sheets of
their own, drawn behind and round it by the game. Stable pixels (D4 rule 17): the head and the chest never turn, they move by whole pixels; the
cloth's shade is told by the share of its width, so it swings with the cloth.
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
import mechromancer_parts as M  # noqa: E402
from partkit import Canvas, Cells, cropped, export, flat, glow_of, image, sheet_preview, smooth, tidy  # noqa: E402,F401

OUT = "Content/BloodMoon/"
HEAD = (-18, -53)                                              # the cowl's top-left corner, before the head moves
FORE, NEAR = (-7.0, -30.0), (7.0, -29.5)                       # the shoulders: the arm it casts with, the other


class Pose:
    def __init__(self, t=0.0, head=(0, 0), jaw=0, fore=(-19.0, -31.0), near=(12.0, -15.0), fore_hand=(-95, 20, 26), near_hand=(118, 17, 40), fire=1, low_fire=0,
                 flick=0, lift=0, blow=1.0, blaze=0):
        self.t = t                                             # the cloth's turn, 0..1
        self.head, self.jaw = head, jaw                        # whole px; how far the jaw drops
        self.fore, self.near = fore, near                      # the wrists
        self.fore_hand, self.near_hand = fore_hand, near_hand  # (angle, spread, curl)
        self.fire, self.low_fire = fire, low_fire              # 0 none, 1 a flame, 2 flaring: in the fore hand, in the other
        self.flick, self.lift, self.blow, self.blaze = flick, lift, blow, blaze


TATTERS = (0, 5, 2, 7, 1, 4, 8, 3, 6, 0)                       # how far each strip of the torn hem hangs


def frame(p):
    far, mid, near = Canvas(M.KIT), Canvas(M.KIT), Canvas(M.KIT)
    wave = lambda y: p.blow * (0.4 + 2.6 * max(0.0, (y + 22) / 22.0) ** 1.4) * math.sin(math.tau * (p.t - (y + 22) / 38.0)) + p.blow * 2.2 * max(0.0, (y + 18) / 18.0) ** 2  # noqa: E731
    hx, hy = HEAD[0] + p.head[0], HEAD[1] + p.head[1] + p.lift
    up = p.lift
    M.horn(far, False, hx, hy)
    e, w = M.arm(far, (FORE[0], FORE[1] + up), (p.fore[0], p.fore[1] + up), 1, p.fore_hand, lit=False, swing=p.blow * math.sin(math.tau * p.t))
    flame(far, w, p.fire, p.flick)

    # the robe: torn, its end thinning away behind it
    def end(u):
        k = u * (len(TATTERS) - 1)
        i = min(len(TATTERS) - 2, int(k))
        d = TATTERS[i] + (TATTERS[i + 1] - TATTERS[i]) * (k - i)
        return -8 + d + 3.0 * u
    M.cloth(mid, [(-26, -8, 8), (-20, -7, 7), (-12, -10, 9), (3, -13, 14)], 6, wave, cut=end,
            trim=lambda u, over: ("8" if u < 0.3 else "6" if u < 0.6 else "4") if 0 <= over < 1.0 and int(u * 9) % 3 != 1 else None)
    # the stole down its front, soul runes burning on it
    stole(mid, p, wave)
    mid.rows(-9, -32 + up, M.RIBS)
    belt(mid, p)
    # the mantle on its shoulders, open over the chest, its gilt hem in points
    M.panel(mid, [(-5, -34 + up), (-9.5, -33 + up), (-12.5, -27 + up), (-11.5, -22 + up), (-9.6, -24.5 + up), (-8.4, -20.5 + up), (-7.6, -28 + up)], 2, edge=(2, 3, 4, 5))
    M.panel(mid, [(-1, -34 + up), (9, -34 + up), (13.6, -29 + up), (14.6, -23 + up), (11.6, -24.6 + up), (9.8, -20.6 + up), (6.6, -23.6 + up), (4.4, -19.6 + up), (2.6, -25 + up)],
            4, edge=(2, 3, 4, 5, 6, 7, 8), slant=0.4)
    mid.rows(hx, hy, M.HOOD)
    fx, fy = hx + M.FACE_AT[0], hy + M.FACE_AT[1]
    mid.rows(fx, fy, M.FACE)
    if p.blaze:                                                # its eyes flare
        for x, y in ((2, 6), (3, 6), (8, 6), (9, 6)):
            mid.dot(fx + x, fy + y, "u")
        for x, y in ((2, 5), (9, 5)):
            mid.dot(fx + x, fy + y, "s")
    if p.jaw:
        for y in range(p.jaw):
            for x in range(6, 13):
                mid.dot(hx + x, hy + M.JAW_AT[1] + y, "t" if (x + y) % 2 else "u")
    mid.rows(hx + M.JAW_AT[0], hy + M.JAW_AT[1] + p.jaw, M.JAW)
    M.horn(near, True, hx, hy)
    e, w = M.arm(near, (NEAR[0], NEAR[1] + up), (p.near[0], p.near[1] + up), -1, p.near_hand, swing=p.blow * math.sin(math.tau * (p.t - 0.15)))
    flame(near, w, p.low_fire, p.flick + 1)
    for cv in (far, mid, near):
        tidy(cv)
    return far, mid, near


def flame(cv, wrist, size, flick):
    if size == 1:
        cv.rows(round(wrist[0]) - 4, round(wrist[1]) - 13, M.FLAMES[flick % 3])
    elif size == 2:
        cv.rows(round(wrist[0]) - 6, round(wrist[1]) - 17, M.FLARES[flick % 2])


def stole(cv, p, wave):
    cells = {}
    for y in range(-19, 1):
        s = wave(y) * 0.9
        left = -6.4 - (y + 19) * 0.12
        for k in range(5):
            if y > -1 - abs(k - 2) * 1.5:
                continue
            x = int(round(left + k + s))
            c = ("8", "C", "D", "B", "4")[k]
            if y > -3 - abs(k - 2) * 1.5:
                c = "7" if k < 3 else "4"
            cells[(x, y)] = c
            rune = {-15: (2,), -14: (1, 3), -13: (2,), -10: (1, 2), -9: (2, 3), -6: (2,), -5: (1, 2, 3)}.get(y, ())
            if k in rune:
                cells[(x, y)] = "t" if p.blaze else "s"
    M.ink(cv, cells, "A")


def belt(cv, p):
    for x in range(-8, 8):
        for y, tones in ((-20, "886531"), (-19, "753210")):
            cv.dot(x, y, tones[min(5, max(0, (x + 8) * 6 // 16))])
        cv.dot(x, -21, "0")
        cv.dot(x, -18, "0")
    cv.rows(-6, -22, M.BUCKLE)


def frames():
    out = []
    for k in range(8):                                         # floating: it breathes, the cloth runs, the claws work
        bob = (0, 0, 1, 1, 1, 1, 0, 0)[k]
        out.append(("Float", Pose(k / 8.0, head=(0, bob), fore=(-19.0, -31.0 + bob), near=(12.0, -15.0 - bob), fore_hand=(-95, 20, 26 + 6 * (k in (3, 4, 5))),
                                  near_hand=(118, 17, 40 - 8 * (k in (1, 2, 3))), flick=k)))
    cast = (                                                   # a volley: the hand drawn in, raised, held flaring, thrown out
        dict(head=(1, 0), fore=(-14.0, -25.0), fore_hand=(-120, 16, 44), near=(13.0, -15.0), fire=1),
        dict(head=(1, 0), fore=(-18.0, -36.0), fore_hand=(-100, 20, 24), near=(14.0, -17.0), fire=1, jaw=1),
        dict(head=(1, -1), fore=(-20.0, -40.0), fore_hand=(-95, 26, 14), near=(15.0, -19.0), fire=2, blaze=1, jaw=2),
        dict(head=(1, -1), fore=(-20.0, -40.0), fore_hand=(-92, 28, 12), near=(15.0, -19.0), fire=2, blaze=1, jaw=2, flick=1),
        dict(head=(-2, 1), fore=(-26.0, -31.0), fore_hand=(178, 26, -8), near=(16.0, -20.0), near_hand=(60, 20, 30), fire=0, blaze=1, jaw=3, blow=1.7),
        dict(head=(-2, 1), fore=(-25.0, -28.5), fore_hand=(160, 18, 14), near=(15.0, -18.0), near_hand=(80, 18, 34), fire=0, jaw=1, blow=1.5),
        dict(head=(-1, 0), fore=(-21.0, -29.0), fore_hand=(215, 18, 30), near=(13.0, -16.0), near_hand=(100, 17, 38), fire=1),
    )
    for k, q in enumerate(cast):
        out.append(("Cast", Pose(k / 8.0, **q)))
    summon = (                                                 # the dead: bowed, hands to the ground, then lifted as if by strings, and flung wide
        dict(head=(-1, 2), fore=(-17.0, -19.0), fore_hand=(100, 20, 30), near=(15.0, -13.0), near_hand=(85, 20, 30), fire=0),
        dict(head=(-1, 1), fore=(-20.0, -24.0), fore_hand=(-120, 24, 34), near=(17.0, -20.0), near_hand=(-60, 24, -34), fire=1, low_fire=1, jaw=1),
        dict(head=(0, 0), fore=(-21.0, -33.0), fore_hand=(-105, 26, 24), near=(18.0, -30.0), near_hand=(-75, 26, -24), fire=1, low_fire=1, jaw=1, blaze=1),
        dict(head=(0, -1), fore=(-19.0, -41.0), fore_hand=(-98, 30, 12), near=(17.0, -40.0), near_hand=(-82, 30, -12), fire=2, low_fire=2, jaw=2, blaze=1, lift=-1),
        dict(head=(0, -1), fore=(-19.0, -41.0), fore_hand=(-95, 32, 10), near=(17.0, -40.0), near_hand=(-85, 32, -10), fire=2, low_fire=2, jaw=3, blaze=1, lift=-1, flick=1),
        dict(head=(0, 1), fore=(-25.0, -27.0), fore_hand=(165, 30, 6), near=(23.0, -25.0), near_hand=(15, 30, -6), fire=0, jaw=3, blaze=1, blow=1.8),
        dict(head=(0, 1), fore=(-23.0, -24.0), fore_hand=(140, 22, 20), near=(20.0, -20.0), near_hand=(45, 22, 20), fire=0, jaw=1, blow=1.4),
        dict(head=(0, 0), fore=(-20.0, -28.0), fore_hand=(230, 20, 28), near=(15.0, -16.0), near_hand=(90, 18, 36), fire=1),
    )
    for k, q in enumerate(summon):
        out.append(("Summon", Pose(k / 8.0, **q)))
    hurl = (                                                   # the halo: one claw picks its target, the other takes the halo back, holds it as it screams, hurls it
        dict(head=(0, 0), fore=(-22.0, -32.0), fore_hand=(200, 18, 30), near=(16.0, -30.0), near_hand=(-40, 24, -20), fire=0),
        dict(head=(1, 0), fore=(-24.0, -33.0), fore_hand=(188, 18, 16), near=(18.0, -38.0), near_hand=(-60, 26, -26), fire=0, jaw=1),
        dict(head=(2, 0), fore=(-25.0, -33.0), fore_hand=(182, 20, 6), near=(20.0, -42.0), near_hand=(-50, 24, -34), fire=0, jaw=2, blaze=1, blow=1.3),
        dict(head=(2, 0), fore=(-25.0, -33.0), fore_hand=(180, 22, 2), near=(20.0, -42.0), near_hand=(-48, 24, -36), fire=0, jaw=3, blaze=1, blow=1.3, flick=1),
        dict(head=(-3, 1), fore=(-14.0, -16.0), fore_hand=(115, 20, 30), near=(-10.0, -25.0), near_hand=(182, 28, -10), fire=0, jaw=3, blaze=1, blow=2.0),
        dict(head=(-3, 2), fore=(-16.0, -17.0), fore_hand=(130, 18, 34), near=(-8.0, -19.0), near_hand=(150, 22, 14), fire=0, jaw=1, blow=1.7),
        dict(head=(-1, 1), fore=(-18.5, -25.0), fore_hand=(215, 18, 34), near=(6.0, -14.5), near_hand=(125, 18, 34), fire=0),
    )
    for k, q in enumerate(hurl):
        out.append(("Hurl", Pose(k / 8.0, **q)))
    return out


COLUMNS = 6
LOOKS = ((0, 0), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))      # the eyes: still, then right and on clockwise
HALO_AT = (-4, -42)                                            # the middle of the halo behind its head
HALO_HURL = ((-4, -43), (2, -46), (5, -50), (5, -50), (5, -50), (-4, -42), (-4, -42))      # ... and as the claw takes it back over its shoulder


def halo_at(name, k, p):
    if name == "Hurl":
        return HALO_HURL[k]
    return HALO_AT[0] + p.head[0] // 2, HALO_AT[1] + min(1, p.head[1]) + p.lift


def palm(wrist, hand):
    """The middle of a hand (where its fire burns when it holds none)."""
    a = math.radians(hand[0])
    return wrist[0] + 4.0 * math.cos(a), wrist[1] + 4.0 * math.sin(a)


def strip(cvs, w, h, ox, oy, lamps_only=False):
    """Equal cells in one column, an art px apart."""
    out = Image.new("RGBA", (w, len(cvs) * (h + 1)), (0, 0, 0, 0))
    for k, cv in enumerate(cvs):
        out.paste(image(cv, w, h, ox, oy, lamps_only), (0, k * (h + 1)))
    return out


def pieces(draw, count):
    out = []
    for k in range(count):
        cv = Canvas(M.KIT)
        draw(cv, k)
        out.append(cv)
    return out


def write_rig(rel, cells, fr):
    names = [n for n, _ in fr]
    seq = ", ".join("%s = %d, %sFrames = %d" % (n, names.index(n), n, names.count(n)) for n in dict.fromkeys(names))
    row = lambda name, vals: "\t\tpublic static readonly int[] %s = { %s };\n" % (name, ", ".join("%d" % (2 * round(v)) for v in vals))  # noqa: E731
    seen, halos = {}, []
    for n, p in fr:
        halos.append(halo_at(n, seen.setdefault(n, 0), p))
        seen[n] += 1
    fires = [(p.fore[0], p.fore[1] + p.lift - 7) if p.fire else palm((p.fore[0], p.fore[1] + p.lift), p.fore_hand) for _, p in fr]
    lows = [(p.near[0], p.near[1] + p.lift - 7) if p.low_fire else palm((p.near[0], p.near[1] + p.lift), p.near_hand) for _, p in fr]
    with open(os.path.join(os.getcwd(), rel), "w", encoding="utf-8", newline="\n") as f:
        f.write("""// <auto-generated> by art/bloodmoon/make_mechromancer_art.py - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.BloodMoon.NPCs
{
	/// <summary>The Mechromancer's grid sheets (game px, facing left): far, middle, near and glow, equal cells with 2 px beside and under each;
	/// the origin is where its robe's hem would touch the ground. FireX/FireY: the soul fire of the arm it casts with in each frame (its palm
	/// where it holds none), LowX/LowY: the other hand's; HaloX/HaloY: the middle of the halo behind it (HaloFrames frames of HaloCell px, a
	/// quarter turn; HaloRadius to the tips of its teeth). Head: its face. Eye: the floating eyes' cells (0 looks straight out, 1 to the
	/// right, then clockwise on screen).</summary>
	public static class MechromancerRigData
	{
""")
        f.write("\t\tpublic const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Columns = %d, Frames = %d;\n"
                % (cells.w * 2, cells.h * 2, cells.ox * 2, cells.oy * 2, COLUMNS, len(fr)))
        f.write("\t\tpublic const int %s;\n" % seq)
        f.write("\t\tpublic const int HeadX = %d, HeadY = %d, EyeCell = %d, EyeFrames = %d;\n" % (2 * (HEAD[0] + 9), 2 * (HEAD[1] + 12), 2 * M.EYE_CELL, len(LOOKS)))
        f.write("\t\tpublic const int HaloCell = %d, HaloFrames = %d, HaloRadius = %d;\n" % (HALO_CELL * 2, M.HALO_FRAMES, round(M.HALO_TIP * 2)))
        for name, pts, axis in (("FireX", fires, 0), ("FireY", fires, 1), ("LowX", lows, 0), ("LowY", lows, 1), ("HaloX", halos, 0), ("HaloY", halos, 1)):
            f.write(row(name, [q[axis] for q in pts]))
        f.write("\t}\n}\n")
    print("wrote", rel)


HALO_CELL = 62


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--only")
    ap.add_argument("--scale", type=int, default=6)
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--no-export", action="store_true")
    a = ap.parse_args()
    fr = frames()
    count, names = {}, []
    for n, _ in fr:
        names.append("%s%d" % (n, count.setdefault(n, 0)))
        count[n] += 1
    if a.preview:
        pick = [names.index(n) for n in a.only.split(",")] if a.only else list(range(len(fr)))
        sheet_preview([flat(frame(fr[i][1])) for i in pick], a.preview, a.scale, a.cols, bgs=((44, 22, 34), (150, 178, 208)))
    if a.no_export:
        return
    planes = [frame(p) for _, p in fr]
    cells = Cells([cv for pl in planes for cv in pl], COLUMNS)
    for k, suffix in enumerate(("_Far", "", "_Near")):
        export(cells.grid([pl[k] for pl in planes]), OUT + "NPCs/Mechromancer%s.png" % suffix)
    export(cells.grid([glow_of(pl) for pl in planes], True), OUT + "NPCs/Mechromancer_Glow.png")
    write_rig(OUT + "NPCs/MechromancerRigData.cs", cells, fr)

    eyes = pieces(lambda cv, k: M.eye(cv, LOOKS[k]), len(LOOKS))
    cogs, graves = pieces(M.fire_cog, M.COG_FRAMES), pieces(M.grave, M.GRAVES)
    half = HALO_CELL // 2
    halos = pieces(lambda cv, k: M.halo(cv, k * M.HALO_STEP), M.HALO_FRAMES) + pieces(lambda cv, k: M.halo(cv, k * M.HALO_STEP, hot=True), M.HALO_FRAMES)
    halo_cells = Cells(halos, 1)
    for cv in halos:
        assert all(-half <= x < half and -half <= y < half for x, y in cv.px), "the halo is past its cell"
    halo_cells.w = halo_cells.h = HALO_CELL
    halo_cells.ox = halo_cells.oy = half
    halo_cells.columns = M.HALO_FRAMES // 2                    # two rows cold, two rows hot
    for name, cvs, (w, h, ox, oy) in (("NPCs/Mechromancer_Eye", eyes, (M.EYE_CELL, M.EYE_CELL, 0, 0)), ("Projectiles/SoulFireCog", cogs, (22, 22, 0, 0)),
                                      ("Projectiles/MechromancerGrave", graves, (M.GRAVE_W, M.GRAVE_H, 0, 0))):
        export(strip(cvs, w, h, ox, oy), OUT + name + ".png")
        export(strip(cvs, w, h, ox, oy, True), OUT + name + ("Glow" if name.endswith("Eye") else "_Glow") + ".png")
    export(halo_cells.grid(halos), OUT + "Projectiles/MechromancerHalo.png")
    export(halo_cells.grid(halos, True), OUT + "Projectiles/MechromancerHalo_Glow.png")

    horn, hand, skull, rag, shard = (Canvas(M.KIT) for _ in range(5))
    M.horn(horn, True)
    M.claw(hand, (0, 0), 200, 22, 24, 1.3)
    M.skull_gore(skull)
    M.robe_gore(rag)
    M.shard_gore(shard)
    for name, cv in (("Skull", skull), ("Horn", horn), ("Claw", hand), ("Robe", rag), ("Halo", shard)):
        export(cropped(cv), OUT + "Gores/Mechromancer_Gore%s.png" % name)


if __name__ == "__main__":
    main()
