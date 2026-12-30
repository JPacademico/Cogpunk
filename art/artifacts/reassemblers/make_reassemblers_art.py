"""The Reassemblers (D4), 0.92.0. Run from the repo root:

    python -P art/artifacts/reassemblers/make_reassemblers_art.py [--preview FILE --vanilla DIR]

User, 2026-12-29: "add a new artifact accessory called "The Reassemblers" ... This accessory should give the equiped player 2 mechanical arms (exactly like the boss tentacles) that extend block placing
and mining range and also attack enemies spearing them ... Ensure cool design and animations like the boss tentacles wire claws."

They ARE the Lethal Learning Mechanism's tentacles, drawn by his own code (art/bosses/lethallearningmechanism/mind_cables.py: the cable with its two thin wires wound round it, laid piece by piece along
any curve, and the claw with its hot needle), a size smaller: his cable is as thick as a player's leg. They come out of a pack on the back: his collar, with a small eye of his in it.

Outputs (Content/Bosses/LethalLearningMechanism/Reassemblers/):
    ReassemblerCable.png       TURNS columns (directions over half a turn) x PHASES rows (along its pattern)
    ReassemblerClaw.png        AIMS / 2 columns; the directions over a whole turn, shut, then half open, then open
    TheReassemblers.png        the item: the pack, an arm to either side of it
    TheReassemblers_Back.png   the pack on a back (vanilla's back equip: 20 frames, the walk's bob in them)
    ReassemblersRigData.cs     the sizes
"""
import argparse
import math
import os
import sys
from collections import Counter

from PIL import Image, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("../../templates", "../../bosses/trashtr0m", "../../bosses/lethallearningmechanism"):
    sys.path.insert(0, os.path.join(HERE, d))
import mind_cables as mc  # noqa: E402
from mind_model import EMPEROR, GILT, STEEL  # noqa: E402
from pixkit import export  # noqa: E402

OUT = "Content/Bosses/LethalLearningMechanism/Reassemblers/"
FRAMES, FW, FH = 20, 20, 28                                                     # a player's frames, art px
BOB = (7, 8, 9, 14, 15, 16)                                                     # the frames of the walk in which the body is a pixel higher
SIZE = 0.76                                                                     # of his claw
CLAW_CELL = 28
CLEAR = (0, 0, 0, 0)

mc.RADIUS, mc.CELL = 1.9, 10                                                    # his is 2.6 and 12


def claw_at(u, v, talons):
    """His claw, SIZE as large, its outline as thick as ever."""
    s, edge = 1 / SIZE, False
    u, v = u * s, v * s
    for line in talons:
        best, w, n = 1e9, 0, (0, 0)
        for (x, y), r in line:
            d = math.hypot(u - x, v - y)
            if d - r < best:
                best, w, n = d - r, r, ((u - x) / (r or 1), (v - y) / (r or 1))
        if best <= 0:
            return ("steel", 5.0, n)
        edge |= best <= 0.95 * s
    if -3.0 <= u <= 6.5:
        wide = 3.9 if u < 2.6 else 3.9 - (u - 2.6) * 0.45
        if abs(v) <= wide:
            k = v / wide
            if u < 2.6:
                return ("brass", 5.4 if int((u + 3) * 0.8) % 2 else 2.8, (0, k))
            return ("dark", 5.0, (0, k))
        edge |= abs(v) <= wide + 0.95 * s
    if 6.0 <= u <= 13.8 and abs(v) <= 1.35 - max(0, u - 11.5) * 0.4:
        return ("hot" if abs(v) < 0.7 else "warm", 0, (0, 0))
    return ("edge", 0, (0, 0)) if edge else None


def claw(aim, grip):
    a = math.tau * aim / mc.AIMS
    ca, sa = math.cos(a), math.sin(a)
    talons, half, out = mc.claw_parts(grip), CLAW_CELL / 2, {}
    for y in range(CLAW_CELL):
        for x in range(CLAW_CELL):
            votes = Counter()
            for j in range(4):
                for i in range(4):
                    px, py = x + (i + 0.5) / 4 - half, y + (j + 0.5) / 4 - half
                    q = claw_at(px * ca + py * sa, -px * sa + py * ca, talons)
                    if q is None:
                        votes[None] += 1
                    elif q[0] in ("hot", "warm"):
                        votes[mc.HOT if q[0] == "hot" else mc.WARM] += 1
                    else:
                        n = q[2]
                        votes[mc.shade(q[0], q[1], (n[0] * ca - n[1] * sa, n[0] * sa + n[1] * ca))] += 1
            best, n = votes.most_common(1)[0]
            if best is None and votes[None] <= 7:
                best = max(((k, c) for k, c in votes.items() if k is not None), key=lambda q: q[1])[0]
            if best is not None:
                out[(x - CLAW_CELL // 2, y - CLAW_CELL // 2)] = best
    return out


def picture(cells, size):
    im = Image.new("RGBA", (size, size), CLEAR)
    for (x, y), c in cells.items():
        if 0 <= x + size // 2 < size and 0 <= y + size // 2 < size:
            im.putpixel((x + size // 2, y + size // 2), tuple(c) + (255,))
    return im


# --- the pack: his collar on a back ---------------------------------------------------------------
KEY = {"k": EMPEROR[0], "d": EMPEROR[3], "m": EMPEROR[5], "l": EMPEROR[7], "h": EMPEROR[8], "K": STEEL[0], "D": STEEL[2], "M": STEEL[4], "L": STEEL[6], "H": STEEL[8],
       "b": GILT[1], "g": GILT[3], "G": GILT[6], "Y": GILT[8], "o": (158, 93, 10), "O": mc.WARM, "W": mc.HOT, "r": (151, 14, 21), "R": (216, 30, 62)}
WORN = (                                                                        # its left edge at x 0 of the frame, its top at PACK_Y; the body covers the right of it
    "..kkkkk..",
    ".kLHLMMk.",
    "kGgLMDDDk",
    "kYGbkkkDk",
    "kGgkOokDk",
    ".kMkWOkDk",
    "kGgkOokDk",
    "kYGbkkkDk",
    "kGgLMDDDk",
    ".kMMDDDk.",
    "..kkkkk..",
)
PACK_Y = 10


def stamp(im, rows, x0, y0):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch in KEY and 0 <= x0 + i < im.width and 0 <= y0 + j < im.height:
                im.putpixel((x0 + i, y0 + j), tuple(KEY[ch]) + (255,))


def worn():
    im = Image.new("RGBA", (FW, FH * FRAMES), CLEAR)
    for f in range(FRAMES):
        stamp(im, WORN, 1, f * FH + PACK_Y - (f in BOB))
    return im


ICON = (                                                                        # the pack from behind: the collar's ring, his eye in it
    "..kkkkk..",
    ".kLHLMMk.",
    "kLGYGgbDk",
    "kMkkkkkDk",
    "kGkoWokbk",
    "kGkWkWkbk",
    "kGkoWokbk",
    "kDkkkkkDk",
    ".kDbbbDk.",
    "..kkkkk..",
)


def lay(im, line, pieces, claws, grip, aim=None):
    """An arm along a line of points (art px), its claw at the end."""
    def put(x, y, c):
        if 0 <= x < im.width and 0 <= y < im.height:
            im.putpixel((x, y), tuple(c) + (255,))
    mc.lay(line, put, pieces)
    (x0, y0), (x1, y1) = line[-4], line[-1]
    a = math.atan2(y1 - y0, x1 - x0) if aim is None else aim
    for (i, j), c in claws[int(round(a / math.tau * mc.AIMS)) % mc.AIMS][grip].items():
        put(int(round(x1)) + i, int(round(y1)) + j, c)


def bow(p0, p1, p2, p3, n=60):
    out = []
    for k in range(n + 1):
        t = k / n
        s = 1 - t
        out.append(tuple(p0[q] * s ** 3 + 3 * p1[q] * s * s * t + 3 * p2[q] * s * t * t + p3[q] * t ** 3 for q in (0, 1)))
    return out


def icon(pieces, claws):
    """Its arms thinner still, or they would be all there is of it."""
    global SIZE
    im = Image.new("RGBA", (40, 40), CLEAR)
    kept, SIZE, mc.RADIUS = (SIZE, mc.RADIUS), 0.56, 1.25
    small = [[mc.cable(t, p) for p in range(mc.PHASES)] for t in range(mc.TURNS)]
    grips = [[claw(a, 2)] for a in range(mc.AIMS)]
    SIZE, mc.RADIUS = kept
    lay(im, bow((17, 26), (9, 29), (6, 21), (11, 17)), small, grips, 0, math.radians(-67.5))
    lay(im, bow((23, 26), (31, 29), (34, 21), (29, 17)), small, grips, 0, math.radians(-112.5))
    dark = tuple(EMPEROR[0]) + (255,)                                            # an outline that touches nothing but outline is one too many
    px = {(x, y): im.getpixel((x, y)) for x in range(im.width) for y in range(im.height) if im.getpixel((x, y))[3]}
    for (x, y), c in px.items():
        if c == dark and all(px.get((x + i, y + j), dark) == dark for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            im.putpixel((x, y), CLEAR)
    stamp(im, ICON, 16, 21)
    box = im.getbbox()
    im = im.crop(box)
    wide, tall = im.width + im.width % 2, im.height + im.height % 2
    page = Image.new("RGBA", (wide, tall), CLEAR)
    page.paste(im, (0, 0))
    return page


RIG = """// <auto-generated> by art/artifacts/reassemblers/make_reassemblers_art.py: do not edit by hand.
namespace Cogpunk.Content.Bosses.LethalLearningMechanism.Reassemblers
{
	/// <summary>The Reassemblers' sheets (game px): the cable's pieces (a column for each of <see cref="CableTurns"/> directions over half a turn, a row for each of <see cref="CablePhases"/> along its
	/// pattern) and the claw (<see cref="ClawAims"/> directions over a whole turn, <see cref="ClawColumns"/> a row, for each of <see cref="ClawGrips"/> grips from shut to open).</summary>
	internal static class ReassemblersRigData
	{
		public const int CableTurns = %d, CablePhases = %d, CableStep = %d, CableCell = %d, CablePitch = %d;
		public const int ClawAims = %d, ClawGrips = %d, ClawColumns = %d, ClawCell = %d, ClawPitch = %d;
	}
}
"""


def all_of_it():
    pieces = [[mc.cable(t, p) for p in range(mc.PHASES)] for t in range(mc.TURNS)]
    claws = [[claw(a, g) for g in range(mc.GRIPS)] for a in range(mc.AIMS)]
    return pieces, claws


def write(pieces, claws):
    os.makedirs(OUT, exist_ok=True)
    pitch = mc.CELL + 1
    im = Image.new("RGBA", (mc.TURNS * pitch, mc.PHASES * pitch), CLEAR)
    for t in range(mc.TURNS):
        for p in range(mc.PHASES):
            im.paste(picture(pieces[t][p], mc.CELL), (t * pitch, p * pitch))
    export(im, OUT + "ReassemblerCable.png")
    pitch, columns = CLAW_CELL + 1, mc.AIMS // 2
    im = Image.new("RGBA", (columns * pitch, 2 * mc.GRIPS * pitch), CLEAR)
    for g in range(mc.GRIPS):
        for a in range(mc.AIMS):
            n = g * mc.AIMS + a
            im.paste(picture(claws[a][g], CLAW_CELL), (n % columns * pitch, n // columns * pitch))
    export(im, OUT + "ReassemblerClaw.png")
    export(icon(pieces, claws), OUT + "TheReassemblers.png")
    export(worn(), OUT + "TheReassemblers_Back.png")
    text = RIG % (mc.TURNS, mc.PHASES, mc.STEP * 2, mc.CELL * 2, mc.CELL * 2 + 2, mc.AIMS, mc.GRIPS, columns, CLAW_CELL * 2, CLAW_CELL * 2 + 2)
    with open(OUT + "ReassemblersRigData.cs", "w", encoding="utf-8", newline="\r\n") as f:
        f.write(text)


def preview(path, vanilla, pieces, claws):
    """The arms on somebody in vanilla's armor, at rest, spearing and reaching; and the icon."""
    sys.path.insert(0, os.path.join(HERE, "../../../tools/sim"))
    import armor_preview as ap
    parts = [ap.load_frames(os.path.join(vanilla, "Armor_%s_%d.png" % q), 1)[0] for q in (("Head", 41), ("Body", 24), ("Legs", 23))]
    back = worn()
    page = Image.new("RGBA", (1500, 900), (60, 64, 90, 255))
    looks = (((-22, -15), (-13, -13), 2, None), ((20, -20), (16, -17), 1, None)), (((-22, -15), (-13, -13), 1, None), ((64, -10), (30, -10), 0, None)), (((-20, 13), (-12, 10), 0, None), ((18, -23), (12, -19), 2, None))
    for n, look in enumerate(looks):
        for m, ground in enumerate(((44, 46, 66, 255), (150, 190, 232, 255))):
            im = Image.new("RGBA", (120, 74), ground)
            cx, cy = 42, 42
            for k, (goal, lead, grip, aim) in enumerate(look):
                socket = (cx - 6, cy - 1 + 4 * k - 2)
                goal = (cx + goal[0], cy + goal[1])
                away = (socket[0] - 13, socket[1] - 6 - 8 * k)
                before = (goal[0] - (6 if goal[0] > cx else -6) - (goal[0] - cx) * 0.25, goal[1] - 7 + k * 2)
                lay(im, bow(socket, away, before, goal), pieces, claws, grip, aim)
            f = Image.new("RGBA", (FW, FH), CLEAR)
            f.paste(back.crop((0, 0, FW, FH)))
            im.alpha_composite(f, (cx - 10, cy - 14))
            who = ap.compose(*parts, 0, [0] * 20).resize((20, 28), Image.NEAREST)
            im.alpha_composite(who, (cx - 10, cy - 14))
            page.paste(im.resize((480, 296), Image.NEAREST), (n * 500, m * 306))
    page.alpha_composite(icon(pieces, claws).resize((icon(pieces, claws).width * 6, icon(pieces, claws).height * 6), Image.NEAREST), (10, 640))
    page.alpha_composite(back.crop((0, 0, FW, FH)).resize((200, 280), Image.NEAREST), (280, 615))
    for g in range(3):
        for a in range(4):
            page.alpha_composite(picture(claws[a * 5][g], CLAW_CELL).resize((112, 112), Image.NEAREST), (520 + a * 120 + g * 0, 620 + g * 90))
    page.convert("RGB").save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--vanilla")
    q = ap.parse_args()
    made = all_of_it()
    if q.preview:
        preview(q.preview, q.vanilla, *made)
    else:
        write(*made)
