"""Source for the Cursed Conductor's lantern bolt, the ghost flame (D4), 2026-12-02. Run from the repo root:

    python -P art/bosses/cursedconductor/make_ghost_flame_art.py [--preview FILE]

User, 2026-12-02: "give his projectiles (the ghost flames) a rework so it looks visualy better (more ghostly, small
trail)". The 2026-11-05 flame was a green campfire flame (three tongues over a white heart, its tongues always up,
whatever way it flew); its pixels are in previous/make_conductor_art_2026-12-01.py (FLAME_ART).

The head: a wailing ghost of green ghost fire, 12x12 at 1x (make_conductor_art.py writes FLAME and FLAME_FRAMES into
the RigData as FlameCell = 2x and FlameFrames). A dome of pale fire, brightest up and left where the light gathers,
cooler and darker down and to the right; long drooping eye pits and a mouth that opens to a wail and closes; under it
a hem of fire tongues, and a wave runs along the hem from left to right, one pixel a frame (the four frames loop).
Never rotated: the face stays upright whatever way it flies; the trail shows the way. It is light, so no dark outline:
its own greens ring it, a mid step on the lit side, a dark one on the far side. Stable pixels (D4 rule 17): the dome
and the eyes never move; only the hem's tongues and the mouth change between frames.

The trail: ConductorFlame_Trail.png, 4 puffs of ghost fire (8x8 cells at 1x), from a big bright one to a small dim
one, their light up and left as the head's; the game lays them on the bolt's last positions, swaying, see-through and
fading (a cloudy tail that bends with its path, never a dark smear).

Outputs (2x):
    Content/Bosses/CursedConductor/Projectiles/ConductorFlame.png        24 x 104: 4 frames, 2 px under each
    Content/Bosses/CursedConductor/Projectiles/ConductorFlame_Trail.png  16 x 72: 4 puffs, 2 px under each
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "trashtr0m"))
from rig import RAMP  # noqa: E402
from make_trashtr0m_art import export, vertical  # noqa: E402

OUT = "Content/Bosses/CursedConductor/Projectiles/"
GH, S = RAMP["ghost"], RAMP["steam"]

FLAME = 12                 # the head's cell, 1x (CursedConductorRigData.FlameCell = 2x this)
FLAME_FRAMES = 4
TRAIL = 8                  # a trail puff's cell, 1x (ConductorFlame.TrailCell = 2x this)
TRAIL_FRAMES = 4

# the dome and the body: each row's first and last column (a 10 px round top, then straight sides)
BODY_ROWS = {0: (4, 7), 1: (2, 9), 2: (2, 9), 3: (1, 10), 4: (1, 10), 5: (1, 10), 6: (1, 10), 7: (1, 10), 8: (1, 10)}
# the hem: every column of the body hangs a tongue 1-3 rows under row 8; the wave runs right a column a frame
HEM_WAVE = (2, 3, 2, 1)
LIGHT = (3.2, 2.2)          # where the light gathers: up and left in the dome
# the face (by hand, D4 rule 13: features placed at the target size): the eye pits droop outward (sorrow); the mouth
# wails open in frames 1 and 2
EYE_PITS = ((4, 4), (3, 5), (4, 5), (3, 6), (4, 6), (7, 4), (7, 5), (8, 5), (7, 6), (8, 6))
EYE_DROOP = ((3, 7), (8, 7))   # the pits run down at their outer corners: a weeping ghost
MOUTH_ROWS = (2, 3, 3, 2)   # rows of the mouth from row 7, per frame
GLINT = (3, 2)


def mask(k):
    m = set()
    for y, (x0, x1) in BODY_ROWS.items():
        for x in range(x0, x1 + 1):
            m.add((x, y))
    for x in range(1, 11):
        for y in range(9, 9 + HEM_WAVE[(x - k) % 4]):
            m.add((x, y))
    return m


def body_step(x, y):
    """The ramp step of an inner pixel: the light's pool, the pale body, its cool lower right, the hem's fire."""
    d = math.hypot(x + 0.5 - LIGHT[0], (y + 0.5 - LIGHT[1]) * 0.9)
    step = 5 if d < 2.1 else 4 if d < 5.4 else 3 if d < 7.6 else 2
    if y >= 10:
        step = min(step, 2)          # the tongues' tips: the fire thins
    elif y == 9:
        step = min(step, 3)
    return step


def head(k):
    """Frame k (12x12, 1x)."""
    m = mask(k)
    px = {}
    for (x, y) in m:
        edge = [(x + dx, y + dy) not in m for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        if any(edge):
            far = edge[0] or edge[2]                        # an edge facing right or down: away from the light
            near = edge[1] or edge[3]
            if y >= 9:
                px[(x, y)] = GH[1] if y >= 10 or far else GH[2]
            elif far and not near:
                px[(x, y)] = GH[1]
            elif far and near:                              # a corner both ways (the dome's top right): the mid step
                px[(x, y)] = GH[2] if x < 6 else GH[1]
            else:
                px[(x, y)] = GH[3] if (x + y) < 6 else GH[2]
        else:
            px[(x, y)] = GH[body_step(x, y)]
    for q in EYE_PITS:
        px[q] = GH[0]                                       # the pits
    for q in EYE_DROOP:
        px[q] = GH[1]                                       # their floors, lit a step by the fire inside
    rows = MOUTH_ROWS[k]
    for r in range(rows):
        for x in (5, 6):
            px[(x, 7 + r)] = GH[0] if r < rows - 1 else GH[1]
    px[GLINT] = S[2]
    img = Image.new("RGBA", (FLAME, FLAME), (0, 0, 0, 0))
    p = img.load()
    for (x, y), col in px.items():
        p[x, y] = col + (255,)
    return img


# the trail's puffs, drawn by hand at their size: digits are ghost steps, '.' is empty; light up and left
PUFFS = (
    ("..3443..",
     ".345543.",
     "34555443",
     "45554433",
     "34544332",
     "23443322",
     ".233322.",
     "..2222.."),
    ("........",
     "..3443..",
     ".345443.",
     ".454433.",
     ".444332.",
     ".233322.",
     "..2222..",
     "........"),
    ("........",
     "........",
     "...44...",
     "..4543..",
     "..4433..",
     "...33...",
     "........",
     "........"),
    ("........",
     "........",
     "........",
     "...44...",
     "...43...",
     "........",
     "........",
     "........"),
)


def puff(k):
    img = Image.new("RGBA", (TRAIL, TRAIL), (0, 0, 0, 0))
    p = img.load()
    for y, row in enumerate(PUFFS[k]):
        for x, c in enumerate(row):
            if c != ".":
                p[x, y] = GH[int(c)] + (255,)
    return img


def export_all():
    export(vertical([head(k) for k in range(FLAME_FRAMES)]), OUT + "ConductorFlame.png")
    export(vertical([puff(k) for k in range(TRAIL_FRAMES)]), OUT + "ConductorFlame_Trail.png")


# --- preview: the frames, and the bolt as the game lays it out (ConductorFlame.PreDraw's numbers) -----------------
PUFF_ALPHA = (0.8, 0.65, 0.5, 0.35)
HEAD_ALPHA, GLOW = 0.88, 0.3


def faded(img, a):
    out = img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, al = px[x, y]
            px[x, y] = (r, g, b, int(al * a))
    return out


def add_glow(base, img, at, a):
    bp, ip = base.load(), img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, al = ip[x, y]
            if al and 0 <= at[0] + x < base.width and 0 <= at[1] + y < base.height:
                q = bp[at[0] + x, at[1] + y]
                bp[at[0] + x, at[1] + y] = (min(255, q[0] + int(r * a)), min(255, q[1] + int(g * a)),
                                            min(255, q[2] + int(b * a)), 255)


def bolt(panel, k, head_at, step):
    """A bolt flying along `step` (art px a tick): its puffs at the last positions, the head over them."""
    hx, hy = head_at
    for i in range(TRAIL_FRAMES - 1, -1, -1):
        back = i + 2                 # oldPos[2..5]: the first puff just clears the head
        sway = round(math.sin((k * 5 + back * 9) * 0.21) * 0.9)
        cx = hx - step[0] * back - step[1] * sway * 0.5
        cy = hy - step[1] * back + step[0] * sway * 0.5
        panel.alpha_composite(faded(puff(i), PUFF_ALPHA[i]), (round(cx - TRAIL / 2), round(cy - TRAIL / 2)))
    at = (round(hx - FLAME / 2), round(hy - FLAME / 2))
    panel.alpha_composite(faded(head(k), HEAD_ALPHA), at)
    add_glow(panel, head(k), at, GLOW)


def preview(path):
    w, h = 132, 44
    sheet = Image.new("RGBA", (w, h * 2), (0, 0, 0, 0))
    for row, bg in enumerate(((20, 24, 30, 255), (150, 180, 210, 255))):
        panel = Image.new("RGBA", (w, h), bg)
        for k in range(FLAME_FRAMES):
            panel.alpha_composite(head(k), (2 + k * 14, 2))
        panel.alpha_composite(head(0), (2 + 4 * 14, 2))          # the loop: frame 0 again after frame 3
        for k in range(TRAIL_FRAMES):
            panel.alpha_composite(puff(k), (2 + k * 9, 16))
        bolt(panel, 1, (52, 30), (3.5, 0.0))                     # 7 px a tick in the game = 3.5 art px
        bolt(panel, 2, (84, 32), (2.5, 2.5))
        bolt(panel, 3, (118, 36), (0.0, 3.5))
        sheet.paste(panel, (0, row * h))
    sheet.resize((w * 6, h * 2 * 6), Image.NEAREST).save(path)
    print("preview", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    if a.preview:
        preview(a.preview)
    else:
        export_all()
