"""Source for the Sheriff's Revolver, its bullet and cylinder pips and the Cursed Whistle (D4),
2026-11-04. Run from the repo root:

    python -P art/oldbrasstown/make_revolver_art.py [--preview FILE]

Designs (user, 2026-11-04; the looks are my calls):
* Sheriff's Revolver (a gun: it points right, D4 rule 8). Redrawn 2026-11-05 (user: "remake the sheriff pistol design,
  it should look like a polished brass powerful magnum revolver"; the 2026-11-04 version is in previous/): a big-bore
  magnum all in polished brass (the gilt ramp, 10 shades, so the metal can gleam): a long heavy barrel with a vent rib
  on top and a full-length underlug, a dark bore, a tall front sight, a big fluted cylinder with its lit lips, a heavy
  frame with an engraved scroll, a steel hammer cocked back, a steel trigger guard, and an ivory grip with a brass
  sheriff's star inlaid. One outlined silhouette with the parts shaded inside it (small parts drown in their own
  outlines) and long specular lines along the barrel. Made smaller in the hand 2026-11-05b (user: "decrease a bit the
  size"): 22x12 at 1x, the 26x14 version in previous/make_revolver_art_2026-11-05.py.
* Its bullet: a brass slug with an aether glint at its base (friendly colours, D3), 16 headings (0 = right, clockwise),
  each drawn at its heading (never rotated as a bitmap); its smoke trail is drawn by the game (Core/Visuals/SmokeTrails).
* The cylinder pips shown over the holder's head: a brass round, and an empty chamber.
* Broken Whistle (removed 2026-12-02, 0.10.1: only the Cursed Whistle is left, built on its drawing; redrawn 2026-12-02, user: "redesign and improve the broken whistle and cursed whistle as they are
  currently ugly and bellow the average when compared to terraria item sprite quality"; the 14x14 rasterized version is
  in previous/make_revolver_art_2026-11-05b.py): 16x16, drawn by hand pixel by pixel. A conductor's pea whistle side on:
  the flat mouthpiece running left off the top of the round chamber (the slot where the air escapes cut into its top at
  the join, a lit streak along it, the dark mouth at its end), the chamber facing us (a bright rim round a recessed face:
  the recess dark under its top rim and lit on its far wall), an iron lanyard ring on its shoulder and a chain of iron
  links hanging from it. Broken: a crack down the chamber (its lit lip beside it), a chip gone from the rim, verdigris
  specks, a dented streak and a crushed mouth, the chain snapped two links down.
* Cursed Whistle: the same whistle, its brass gone green with verdigris (the mid tones), an iron staple across the crack
  and the Conductor's ghost light shining out of the crack and the slot (the ghost ramp); its chain whole.

Outputs:
    Content/OldBrassTown/Weapons/SheriffsRevolver.png          44x24 (52x28 until 2026-11-05b)
    Content/OldBrassTown/Weapons/SheriffsBullet.png            16 headings, 14 px cells, stride 16
    Content/OldBrassTown/Weapons/SheriffsRevolver_Round.png    2 frames, 8 px, stride 10
    Content/Bosses/CursedConductor/Items/CursedWhistle.png     32x32 (28x28 until 2026-12-02)
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from rig import RAMP, Xf, Poly, Ellipse, Ring, Union, box, Canvas, flat, dome, face, cyl, glint, selout  # noqa: E402
from make_trashtr0m_art import export, to_image, vertical  # noqa: E402

I, B, C, E, S, A, V, LE, BO = (RAMP[k] for k in ("iron", "brass", "copper", "ember", "steam", "aether", "verd", "leather", "bone"))
GUN_W, GUN_H = 22, 12
G, ST, IV = RAMP["gilt"], RAMP["steel"], RAMP["ivory"]
BULLET_HEADINGS = 16
BULLET_CELL = 7
ROUND = 4
WHISTLE = 16


def revolver():
    """22x12 at 1x (44x24 in game), pointing right, the grip down and back: the polished brass magnum. 2026-11-05b (user:
    "decrease a bit the size of the sheriffs revolver on the player hand as it is too big right now"): redrawn about 85%
    as long (it was 26x14, previous/make_revolver_art_2026-11-05.py) with every part kept: the barrel assembly still
    takes rows 1-7 (the vent rib, its vents, the long highlight, the lower flank, the seam, the underlug's lit top, its
    outline), the cylinder 5 px with two flutes, the grip a row shorter."""
    cv = Canvas()
    grip_shape = Poly([(1.2, 6.6), (7.2, 6.6), (6.6, 12.0), (1.2, 12.0), (0.2, 10.2)])
    frame_shape = Poly([(3.2, 2.0), (9.4, 2.0), (10.2, 3.0), (10.2, 7.6), (6.2, 8.2), (3.2, 7.2)])
    cyl_shape = box(9.0, 0.6, 14.0, 7.6)
    barrel_shape = box(13.6, 1.8, 22.0, 5.0)
    rib_shape = box(13.6, 0.8, 21.8, 2.0)
    lug_shape = box(13.6, 4.8, 21.4, 7.8)
    hammer_shape = Poly([(1.2, 0.0), (4.0, 0.0), (5.8, 2.6), (3.0, 2.6)])
    sil = cv.part(Xf(), Union(grip_shape, frame_shape, cyl_shape, barrel_shape, rib_shape, lug_shape, hammer_shape), "gilt",
                  face((-0.4, -0.6, 0.7), lo=3, hi=7, ramp_len=10, gain=1.3, fixed=True), rust=0.0)
    # the ivory grip and its inlaid brass star
    grip = cv.part(Xf(), grip_shape, "ivory", face((-0.6, -0.3, 0.75), lo=2, hi=5, ramp_len=6, gain=1.2, bias=0.2, fixed=True),
                   outline=False, clip=sil, rust=0.0)
    for (dx, dy, k) in ((0, -1, 8), (-1, 0, 7), (0, 0, 9), (1, 0, 6), (0, 1, 5)):
        if (4 + dx, 9 + dy) in grip:
            cv.put(4 + dx, 9 + dy, G[k])                           # a small star: its points one shade each
    for x in range(2, 8):                                          # the grip's seam to the frame
        if (x, 6) in sil:
            cv.put(x, 6, IV[1])
    # the steel hammer, cocked back
    cv.part(Xf(), hammer_shape, "steel", face((-0.5, -0.5, 0.7), lo=4, hi=7, ramp_len=9, fixed=True), outline=False, clip=sil, rust=0.0)
    # the frame: an engraved scroll
    for (x, y, k) in ((5, 4, 3), (6, 3, 3), (7, 3, 3), (8, 4, 3), (7, 5, 4), (5, 5, 8), (8, 3, 8)):
        if (x, y) in sil:
            cv.put(x, y, G[k])
    # the fluted cylinder: dark grooves with lit lips, its front and back seams, a glint
    cylp = cv.part(Xf(), cyl_shape, "gilt", cyl((9.0, 4.2), (14.0, 4.2), 3.4, lo=3, hi=8, gain=1.4, fixed=True), outline=False, clip=sil,
                   rust=0.0)
    for x in (10, 12):
        for y in (2, 3, 4, 5):
            if (x, y) in cylp:
                cv.put(x, y, G[2] if y < 5 else G[1])
                if (x + 1, y) in cylp:
                    cv.put(x + 1, y, G[8] if y < 4 else G[6])
    for y in range(1, 8):
        for x in (9, 14):
            if (x, y) in sil:
                cv.put(x, y, G[2])
    glint(cv, 11, 1, "gilt")
    # the barrel: the vent rib's specular line, the barrel's lit flank, the underlug, the bore, the front sight
    for x in range(14, 22):
        if (x, 1) in sil:
            cv.put(x, 1, G[9] if x % 4 else G[8])                   # the vent rib
        if (x, 2) in sil:
            cv.put(x, 2, G[4] if x % 2 else G[3])                   # its vents
        if (x, 3) in sil:
            cv.put(x, 3, G[8])                                      # the barrel's long highlight
        if (x, 4) in sil:
            cv.put(x, 4, G[6])
        if (x, 5) in sil and x < 21:
            cv.put(x, 5, G[2])                                      # the seam over the underlug
        if (x, 6) in sil and x < 20:
            cv.put(x, 6, G[7] if x < 18 else G[6])                  # the underlug's lit top
    for y in (3, 4):
        if (21, y) in sil:
            cv.put(21, y, ST[1])                                    # the dark bore
    cv.put(20, 0, G[8])                                              # the tall front sight
    cv.put(21, 0, G[5])
    # the steel trigger guard and the trigger
    for (x, y) in ((8, 8), (8, 9), (9, 9), (10, 8)):
        cv.put(x, y, ST[2])
    cv.put(9, 8, ST[6])
    selout(cv)
    return to_image(cv.px, 0, 0, GUN_W, GUN_H)


def bullet(heading_deg):
    """A brass slug flying along heading_deg (0 = right, clockwise), an aether glint at its base (friendly, D3)."""
    cv = Canvas()
    c = BULLET_CELL / 2.0
    xf = Xf.pose(heading_deg, (0.0, 0.0), (c, c))
    cv.part(xf, Ellipse(0.4, 0.0, 2.2, 1.3), "gilt", dome(0.2, -0.4, 2.2, lo=4, hi=8, fixed=True), rust=0.0)
    q = xf.fwd((-1.2, 0.0))
    x, y = int(q[0]), int(q[1])
    if (x, y) in cv.px:
        cv.put(x, y, A[2])
    return to_image(cv.px, 0, 0, BULLET_CELL, BULLET_CELL)


def rounds():
    """Frame 0: a brass round seen from its base (a lit rim, a primer); frame 1: an empty, dark chamber."""
    rim = ((1, 0), (2, 0), (0, 1), (3, 1), (0, 2), (3, 2), (1, 3), (2, 3))
    full, empty = Canvas(), Canvas()
    for q in rim:
        full.put(q[0], q[1], B[1])
        empty.put(q[0], q[1], I[3])
    for (x, y, col) in ((1, 1, B[5]), (2, 1, B[4]), (1, 2, B[4]), (2, 2, B[3])):
        full.put(x, y, col)
    for (x, y, col) in ((1, 1, I[0]), (2, 1, I[0]), (1, 2, I[0]), (2, 2, I[1])):
        empty.put(x, y, col)
    return vertical([to_image(full.px, 0, 0, ROUND, ROUND), to_image(empty.px, 0, 0, ROUND, ROUND)])


# The whistles, drawn by hand at 16x16 (2026-12-02). Digits are brass steps (0 darkest .. 5 brightest), a/b/c/e/f iron
# (0, 1, 2, 3, 4), v/w/x/y verdigris (0..3), g/h/j/k ghost (2..5), "." empty. Lit from the top-left: the outlines are the
# ramps' own darks (1 on the lit side, 0 on the far side).
WHISTLE_MAP = (
    "................",
    "................",
    "................",
    "11111..1110.....",
    "145540055440....",
    "0333225122230...",
    "0000014233320...",
    ".....14233420...",
    ".....13334420...",
    "......122210....",
    ".......0000.....",
    "................",
    "................",
    "................",
    "................",
    "................",
)
WHISTLE_COLOURS = {str(k): B[k] for k in range(6)}
WHISTLE_COLOURS.update({"a": I[0], "b": I[1], "c": I[2], "e": I[3], "f": I[4]})
WHISTLE_COLOURS.update({"v": V[0], "w": V[1], "x": V[2], "y": V[3]})
WHISTLE_COLOURS.update({"g": RAMP["ghost"][2], "h": RAMP["ghost"][3], "j": RAMP["ghost"][4], "k": RAMP["ghost"][5]})
WHISTLE_RING = ((13, 3, "e"), (14, 3, "e"), (12, 4, "e"), (15, 4, "c"), (15, 5, "b"), (13, 6, "b"), (14, 6, "a"))
WHISTLE_LINK = ((0, 0, "e"), (1, 0, "c"), (0, 1, "c"), (1, 1, "b"))          # a chain link face on, lit top-left


def whistle_chain(corners, joins):
    """Links face on at their top-left corners, joined by links edge on (one dark pixel)."""
    out = [(x + dx, y + dy, c) for (x, y) in corners for dx, dy, c in WHISTLE_LINK]
    return tuple(out + [(x, y, "b") for (x, y) in joins])


WHISTLE_CHAIN = whistle_chain(((14, 7), (12, 10), (9, 12), (6, 13)), ((14, 9), (11, 12), (8, 13)))
WHISTLE_SNAPPED = whistle_chain(((14, 7), (12, 10)), ((14, 9),)) + ((11, 12, "b"),)          # two links, a half
WHISTLE_CRACK = ((9, 3, "0"), (9, 4, "0"), (9, 5, "0"), (10, 6, "0"), (10, 7, "0"), (11, 8, "0"))
WHISTLE_BROKEN = WHISTLE_CRACK + (
    (8, 5, "4"), (9, 6, "4"), (9, 7, "4"),             # the crack's lit lip
    (12, 8, "."),                                      # a chip gone from the rim
    (11, 7, "x"), (8, 9, "w"),                         # verdigris specks
    (0, 3, "."), (2, 4, "3"),                          # the mouth crushed, the streak dented
)
WHISTLE_AGED = {"5": "4", "4": "3", "3": "x", "2": "w"}   # cursed: the mid tones gone to verdigris
WHISTLE_CURSED = (
    (9, 3, "1"), (9, 4, "k"), (10, 6, "k"), (10, 7, "j"), (11, 8, "h"),   # the ghost light out of the crack
    (8, 5, "c"), (9, 5, "f"), (10, 5, "c"),                               # an iron staple across it
    (5, 4, "k"), (6, 4, "j"),                                             # and out of the slot
)


def whistle(cursed):
    """16x16: the Broken Whistle, or the Cursed Whistle (see the module's notes)."""
    grid = [list(WHISTLE_AGED.get(c, c) if cursed else c for c in row) for row in WHISTLE_MAP]
    marks = WHISTLE_RING + (WHISTLE_CHAIN + WHISTLE_CURSED if cursed else WHISTLE_SNAPPED + WHISTLE_BROKEN)
    for (x, y, c) in marks:
        grid[y][x] = c
    img = Image.new("RGBA", (WHISTLE, WHISTLE), (0, 0, 0, 0))
    p = img.load()
    for y, row in enumerate(grid):
        for x, c in enumerate(row):
            if c != ".":
                p[x, y] = WHISTLE_COLOURS[c] + (255,)
    return img


def export_all():
    export(revolver(), "Content/OldBrassTown/Weapons/SheriffsRevolver.png")
    export(vertical([bullet(k * 360.0 / BULLET_HEADINGS) for k in range(BULLET_HEADINGS)]), "Content/OldBrassTown/Weapons/SheriffsBullet.png")
    export(rounds(), "Content/OldBrassTown/Weapons/SheriffsRevolver_Round.png")
    export(whistle(True), "Content/Bosses/CursedConductor/Items/CursedWhistle.png")


def preview(path):
    """Dark and light backdrops, 6x."""
    sheet = Image.new("RGBA", (96, 64), (0, 0, 0, 0))
    for row, bg in enumerate(((36, 40, 48, 255), (150, 180, 210, 255))):
        panel = Image.new("RGBA", (96, 32), bg)
        panel.alpha_composite(revolver(), (2, 2))
        panel.alpha_composite(whistle(True), (45, 1))
        panel.alpha_composite(rounds(), (64, 2))
        for k in range(8):
            panel.alpha_composite(bullet(k * 45.0), (2 + k * 9, 20))
        sheet.paste(panel, (0, row * 32))
    sheet.resize((sheet.width * 6, sheet.height * 6), Image.NEAREST).save(path)
    print("preview", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    if a.preview:
        preview(a.preview)
    else:
        export_all()
