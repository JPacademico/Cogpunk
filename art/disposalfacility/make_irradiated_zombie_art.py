"""Source for the Irradiated Zombie and its head (D4; 0.75.0; redrawn in 0.76.0, user: "irradiated zombies should look like deafult terraria zombies but with a
hazmat suit"). Run from the repo root:

    python -P art/disposalfacility/make_irradiated_zombie_art.py [--preview FILE]

One of the repository's keepers. Built and posed as vanilla's zombies are (17 x 23 art px: a big head, one arm held out dripping, the other forearm across
the belly, legs that go from together to a stride; its Raincoat and Eskimo zombies set how a suit sits on them), drawn from nothing in our own palette: a
yellow hazard suit, torn at the sleeves and a knee, a hood with a steel-framed visor whose glass has gone, a filter at the chin, the sign on the chest;
in the visor a green face and an eye that glows. Every pixel typed by hand; facing left, the origin on the ground between the feet; the head's is its
middle. (0.75.0's, a running, big-headed one: previous/make_irradiated_zombie_art_0-75-0.py.)
    IrradiatedZombie.png, _Glow.png       run 6, stagger 2 (one column)
    IrradiatedZombieHead.png, _Glow.png   hover 6, spit 4 (one column)
    CorrosiveSpit.png                     3 frames of a glob, 1 px gutter
    Gores/IrradiatedZombie_Gore1-4.png, Gores/IrradiatedZombieHead_Gore1-2.png
"""
import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from partkit import Kit, Cells, check, cropped, export, glow_of, sheet_preview, tidy  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/DisposalFacility/NPCs/"
SUIT, SKIN, STEEL, FELL, IVORY, CRIMSON = (RAMP[k] for k in ("ghedalar_gold", "belly", "steel", "fellfire", "ivory", "crimson"))
KEY = {"0": SUIT[0], "1": SUIT[1], "2": SUIT[2], "3": SUIT[3], "4": SUIT[4], "5": SUIT[5],
       "a": SKIN[4], "b": SKIN[3], "c": SKIN[2], "d": SKIN[1], "e": SKIN[0], "f": SKIN[5],
       "k": STEEL[0], "B": STEEL[1], "C": STEEL[2], "S": STEEL[3], "T": STEEL[5], "U": STEEL[7], "W": STEEL[8],
       "q": CRIMSON[1], "r": CRIMSON[2], "R": CRIMSON[3], "t": IVORY[4], "u": IVORY[2],
       "l": FELL[2], "m": FELL[3], "n": FELL[4], "o": FELL[5], "p": FELL[6], "y": FELL[7]}
KIT = Kit(KEY, [SUIT, SKIN, STEEL, FELL, IVORY, CRIMSON], glow="nopy")

# the head: a hood that hangs onto the shoulders, its visor's frame, a face behind what is left of the glass, a filter at the chin
HEAD = check((
    "...00000.....",
    "..0554430....",
    ".055444330...",
    ".0STTTS4320..",
    "0SWaabcS320..",
    "0TfpWbcS4320.",
    "0TaoWbcS4320.",
    "0SbbbkcS3320.",
    ".0SrkrdS33210",
    ".0UTSS3332210",
    "..0Uk00322210"), "head")
OPEN = check((                                                # its jaw has dropped
    "...00000.....",
    "..0554430....",
    ".055444330...",
    ".0STTTS4320..",
    "0SWaabcS320..",
    "0TfpWbcS4320.",
    "0TaoWbcS4320.",
    "0SbtktkS3320.",
    "0SkrrrkS3320.",
    ".0btkbdS33210",
    ".0UTSS3332210",
    "..0Uk00322210"), "open")
SPIT = check((
    "...00000.....",
    "..0554430....",
    ".055444330...",
    ".0STTTS4320..",
    "0SWaabcS320..",
    "0TfpWbcS4320.",
    "0TaoWbcS4320.",
    "0nkoopkS3320.",
    "noopyokS3320.",
    "0mooonkS33210",
    ".0mUTS3332210",
    "..0Uk00322210"), "spit")
# the chest and both arms: the far one held out and dripping, the near one's elbow behind, its forearm across the belly, tape round the wrist
CHEST = check((
    ".000.05544332030.",
    "0abc0554443320430",
    "0bc345kyk33054320",
    "0R00344kk33044320",
    "rR.0344000444320.",
    ".r.0330aabS33200.",
    "...0330bbc0000...",
    "...02230RrR20...."), "chest")
HIGH = check((                                                # thrown back: the far arm up, the near forearm off the belly
    "0ab005544332030..",
    "0bc355444332043..",
    ".0r034kyk3305432.",
    "..r0344kk3304432.",
    "...03444330S3320.",
    "...0333330aab00..",
    "...03333200bbc0..",
    "...02223200rR0..."), "high")
# legs, from together to a stride; the near one torn at the knee
LEGS = tuple(check(rows, "legs") for rows in ((
    "....02222220.....",
    "....0443a320.....",
    "....0330cR20.....",
    "....03200320.....",
    "....0SC0SSC0.....",
    "...00BB0CBB00....",
    "...0000000000...."), (
    "....02222220.....",
    "....04330a320....",
    "...0330..0cR20...",
    "...0320..00320...",
    "...0SC0..0SSC0...",
    "..00BB0.0CBB00...",
    "..00000.000000..."), (
    "....02222220.....",
    "...0443303a30....",
    "..04330..0cR30...",
    ".003200...03320..",
    ".0SC0......0SSC0.",
    ".0CBB0....0CBBB0.",
    "..0000....000000."), (
    "....02222220.....",
    "....04a34320.....",
    "....0cR03320.....",
    "....0220330......",
    "....0SC0SSC0.....",
    "...00BB0CBB00....",
    "...0000000000...."), (
    "....02222220.....",
    "....03a004320....",
    "...0cR0..03320...",
    "...0220..00320...",
    "...0SC0..0SSC0...",
    "..00BB0.0CBB00...",
    "..00000.000000..."), (
    "....02222220.....",
    "...03a3304430....",
    "..0ccR0..03330...",
    ".002200...03320..",
    ".0SC0......0SSC0.",
    ".0CBB0....0CBBB0.",
    "..0000....000000.")))
RUN = 6


def zombie(legs, rows=CHEST, head=HEAD, bob=0, lean=0):
    cv = KIT.canvas()
    cv.rows(-8, -7, LEGS[legs])
    cv.rows(-8 + lean, -14 + bob, rows)
    cv.rows(-6 + lean, -24 + bob + (0 if head is HEAD else -1), head)
    for x, y, ch in ((2, -10, "m"), (3, -10, "n"), (3, -9, "m"), (-2, -16, "n")) if rows is CHEST else ():      # what has dripped on it glows
        if (x + lean, y + bob) in cv.px and cv.px[(x + lean, y + bob)] in [tuple(c) for c in SUIT[2:]]:
            cv.dot(x + lean, y + bob, ch)
    return cv


def run(f):
    """Vanilla's shuffle, quicker: together, a step, a stride, and the other foot."""
    return zombie(f, bob=(0, 0, 1)[f % 3], head=OPEN if f >= 3 else HEAD)


def stagger(f):
    return zombie(1, HIGH, OPEN, bob=0, lean=1 + f)


SPINE = ("0tu0", ".00.", "0uu0", ".00.", ".0u0", "..0.")
RAG = check((                                                 # the collar it tore out of
    ".0243322310..",
    "..0R2rr0R0...",
    "...0r00q0....",
    "....0..0....."), "rag")


def head(rows, sway, bob):
    """The head alone, its middle at the origin: a torn collar, a stump of spine that swings under it. Nothing behind it: until 0.77.0 it flew on a tail of
    green fire (user: "remove the green effect from the back of the floating head it is feeling disruptive")."""
    cv = KIT.canvas()
    drop = len(rows) - 11
    for j, row in enumerate(SPINE):
        cv.rows(round(-2 + sway * j / 3), 5 + j + bob + drop, (row,))
    cv.rows(-6, 4 + bob + drop, RAG)
    cv.rows(-7, -6 + bob, rows)
    return cv


def hover(f):
    s = math.sin(f / 6 * math.tau)
    return head(OPEN if f in (2, 3) else HEAD, 1.6 * s, (0, 0, 1, 1, 1, 0)[f])


def spit(f):
    return head((HEAD, OPEN, SPIT, OPEN)[f], (0, 0.6, 1.8, 1.0)[f], (0, -1, 0, 0)[f])


def glob(f):
    cv = KIT.canvas()
    rows = ((".nnn.....", "nypynm...", "yqqpponm.".replace("q", "y"), "npyponmm.", ".noonm...", "..mm....."),
            ("..nnn....", ".npypnmm.", "nyyypoonm", ".noyponm.", "..nonm...", "...m....."),
            (".nnnm....", "noypnnm..", "npyypoonm", "nopyonm..", ".nnomm...", "........."))[f]
    cv.rows(0, 0, rows)
    return cv


def gores():
    a, b, c, d = (KIT.canvas() for _ in range(4))
    a.rows(0, 0, ("00544332000", "05443320453", "45kyk430544", "3444330a443", ".044330aab3", ".033320Rbc2", ".0332210Rr0", "..0220.0r.."))
    b.rows(0, 0, (".000...", "0abc000", "0bc3440", "0R00330", "rR..00.", ".r....."))
    c.rows(0, 0, (".04430", "0433a0", "0330cR", "00320.", "0SSC0.", "0CBB0.", ".0000."))
    d.rows(0, 0, ("..00...", ".0uu00.", "0tu0uu0", ".00.0u0", "...0u0.", "..0uu0.", "...00.."))
    return a, b, c, d


def head_gores():
    a, b = KIT.canvas(), KIT.canvas()
    a.rows(0, 0, HEAD[:5])
    b.rows(0, 0, HEAD[6:])
    return a, b


def rig(name, what, cells, count, seqs, extra=""):
    """The numbers the code reads: its cells and where each sequence starts (game px)."""
    text = "\n".join("\t\tpublic const int %s = %d, %sFrames = %d;" % (n, at, n, k) for n, at, k in seqs)
    with open(OUT + name + "RigData.cs", "w", encoding="utf-8", newline="\n") as f:
        f.write("""// <auto-generated> by art/disposalfacility/%s - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.DisposalFacility.NPCs
{
	/// <summary>%s</summary>
	public static class %sRigData
	{
		public const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Frames = %d;
%s
%s	}
}
""" % (os.path.basename(__file__), what, name, cells.w * 2, cells.h * 2, cells.ox * 2, cells.oy * 2, count, text, extra))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    body = [run(f) for f in range(RUN)] + [stagger(f) for f in range(2)]
    heads = [hover(f) for f in range(6)] + [spit(f) for f in range(4)]
    globs = [glob(f) for f in range(3)]
    if a.preview:
        sheet_preview(body + heads[::2] + globs[:1], a.preview, scale=9, cols=7)
        sys.exit()
    for name, cvs in (("IrradiatedZombie", body), ("IrradiatedZombieHead", heads), ("CorrosiveSpit", globs)):
        cells = Cells(cvs)
        export(cells.grid(cvs), OUT + name + ".png")
        if name != "CorrosiveSpit":
            export(cells.grid([glow_of([c]) for c in cvs]), OUT + name + "_Glow.png")
        if name == "IrradiatedZombie":
            rig(name, "The Irradiated Zombie's sheet (game px, facing left): equal cells in one column, 2 px under each; the origin is the ground between its feet.", cells, len(cvs),
                (("Run", 0, RUN), ("Stagger", RUN, 2)))
        elif name == "IrradiatedZombieHead":
            rig(name, "Its head on its own; the origin is the head's middle.", cells, len(cvs), (("Hover", 0, 6), ("Spit", 6, 4)))
    for name, gs in (("IrradiatedZombie", gores()), ("IrradiatedZombieHead", head_gores())):
        for k, g in enumerate(gs):
            export(cropped(g), OUT + "Gores/%s_Gore%d.png" % (name, k + 1))
