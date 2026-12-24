"""Bezorro, Guardian of the Fundamental Stone (D4), rebuilt in 0.70.0. Run from the repo root (about 20 s):

    python -P art/bosses/bezorro/make_bezorro_art.py [--preview FOLDER] [--no-export]

User, 2026-12-24: "improve the design of bezorro since some animations of him are visualy disruptive and below average quality. including his
death animation." Until 0.55.2 he was the user's sprite cut into parts that hardly moved (previous/make_bezorro_art_0-55-2.py): the same upright
body in every attack, a stiff blade, a slash that looked like a scythe's head stuck on it, and a death that wiped him out from the feet up. Now he
is the same beetle samurai as a jointed model whose whole body does each move:

    bezorro_model.py   his bones, plates, horns, rope and sword, and how a pose becomes pixels
    bezorro_moves.py   every pose, run by run
    bezorro_light.py   the light behind a cut, his wings, his end
    bezorro_things.py  what is round him (the wave, the rift, the shield, the marks, icons), as before

0.71.0 (user: "bezorro needs to be smaller (at least 32% smaller) so the fight is more balanced for his fast moves"): the same model and moves drawn
at 0.66 of their size (bezorro_model.S), 55 px tall for 83, with fewer and bigger plates, thicker horns and limbs and the crest set by hand, after the
user's own low-density version of him (art/BeetleKnight-LowDensity.png, 56 px). The full-size one is in previous/0-70-0/.

Sheets, packed (Core/Visuals/DepthLayers.DrawFrame; BezorroRigData.cs has the tables): Bezorro_Far.png the shut wing cases, Bezorro.png him,
Bezorro_Glow.png his eye and the light in his cracks (full-bright), Bezorro_Light.png the light of his cuts (added to the scene), Bezorro_Wings.png
the lifted cases and the hind wings, for the four leans his back takes.
"""
import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bezorro_light as L  # noqa: E402
import bezorro_model as M  # noqa: E402
import bezorro_moves as V  # noqa: E402

OUT = "Content/Bosses/Bezorro/"
PAGE = 1023                                                    # art px: a texture may have 2048
WALK_STEP = V.STEP * 2

# the light of the cuts: (run, frame): (the blade's way, how far along it, how much of it, how much has died)
SWEEP = {"Steep": (V.STEEP, ((1, 1, 1.2, 0.0), (2, 2, 1.9, 0.0), (3, 2, 1.9, 0.34), (4, 2, 1.9, 0.68))),
         "Flat": (V.FLAT, ((1, 1, 1.2, 0.0), (2, 2, 1.9, 0.0), (3, 2, 1.9, 0.34), (4, 2, 1.9, 0.68))),
         "Raise": ([V.FLAT[0]] + V.RAISE[1:], ((1, 1, 1.0, 0.0), (2, 2, 1.6, 0.10))),
         "Lift": (V.LIFT, ((1, 1, 1.0, 0.25),))}


def frames():
    """Every frame in the order of the sheets: (its run, its place in the run, what draws it)."""
    out = [(run, k, ("pose", run, k)) for run, poses in V.RUNS for k in range(len(poses))]
    n = 0
    for kind, count in (("totter", len(L.TOTTER)), ("crack", len(L.STAGES)), ("part", L.BREAK), ("helmet", len(L.FALL))):
        for k in range(count):
            out.append(("End", n, (kind, k)))
            n += 1
    return out


def ground(cv):
    """What the ground hides: his feet and a planted blade end on the same line (in game all of it is drawn 2 px lower, into the ground)."""
    for q in [q for q in cv.px if q[1] >= 0]:
        cv.erase(*q)
    return cv


def render(job):
    """One frame: its planes as {name: pixels}, its points and how he leans."""
    what = job[2]
    light = M.KIT.canvas()
    p = None
    if what[0] in ("pose", "totter", "crack"):
        poses = dict(V.RUNS)
        p = poses[what[1]][what[2]] if what[0] == "pose" else L.TOTTER[what[1]] if what[0] == "totter" else L.STAGES[what[1]][0]
        back, cv, glow, r = M.draw(p)
        if what[0] == "crack":
            whole = M.KIT.canvas()
            whole.over(back)
            whole.over(cv)
            L.cracks(whole, glow, r, L.STAGES[what[1]][1])
            back, cv = M.KIT.canvas(), whole
        run, k = job[0], job[1]
        if run in SWEEP:
            for frame, at, back_, fade in SWEEP[run][1]:
                if frame == k:
                    light = L.cut_light(SWEEP[run][0], at, back_, fade)
        elif run == "Thrust" and k:
            light = L.thrust_light(p, k)
        elif run == "Hold" and k == 0:
            light = L.thrust_light(p, 2)
    else:
        back = M.KIT.canvas()
        if what[0] == "part":
            cv, glow = L.parting(what[1])
        else:
            cv, glow = L.helmet(what[1]), M.KIT.canvas()
        r = M.Rig(L.BOWED)
    eye = r.head.to_world(0.8, 3.6)
    joint = r.chest.to_world(*L.BACK)
    tip = r.tip if p is not None and p.blade is not None else r.guard
    points = [round(v * 2 * M.S) for v in (*eye, *tip, *joint)] + [L.tilt_of(p) if p is not None else 0]
    low = max((y for _, y in cv.px), default=0)
    return {"Far": ground(back).px, "Body": ground(cv).px, "Glow": ground(glow).px, "Light": ground(light).px}, points, low


def wing_job(k):
    n = len(L.TILTS)
    if k < n * 2:
        return L.cases(L.TILTS[k % n], k >= n).px
    return L.wings(L.TILTS[(k - n * 2) // 4], (k - n * 2) % 4).px


def picture(px):
    """(the cropped image, the origin inside it), or None for nothing."""
    if not px:
        return None
    x0, y0, x1, y1 = min(x for x, _ in px), min(y for _, y in px), max(x for x, _ in px), max(y for _, y in px)
    im = Image.new("RGBA", (x1 - x0 + 1, y1 - y0 + 1), (0, 0, 0, 0))
    a = im.load()
    for (x, y), c in px.items():
        a[x - x0, y - y0] = tuple(c) + (255,)
    return im, -x0, -y0


def pack(cells):
    """Cropped frames onto one page, tallest first on shelves, the same picture once; and the table (page, x, y, w, h, origin x, origin y; game px)."""
    place, seen = {}, {}
    order = sorted((k for k, c in enumerate(cells) if c), key=lambda k: (-cells[k][0].height, -cells[k][0].width, k))
    for k in order:
        seen.setdefault((cells[k][0].size, cells[k][0].tobytes()), k)
    best = None
    for width in range(240, PAGE + 1, 29):
        x = y = shelf = 0
        spots = {}
        for k in seen.values():
            w, h = cells[k][0].size
            if w > width:
                break
            if x + w > width:
                x, y, shelf = 0, y + shelf + 1, 0
            spots[k] = (x, y)
            x += w + 1
            shelf = max(shelf, h)
        else:
            if y + shelf <= PAGE and (best is None or width * (y + shelf) < best[0]):
                best = (width * (y + shelf), width, y + shelf, spots)
    if best is None:
        raise ValueError("the frames don't fit one page")
    _, _, height, spots = best
    width = max(spots[k][0] + cells[k][0].width for k in spots)
    page = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    for k, at in spots.items():
        page.paste(cells[k][0], at)
    table = []
    for k, c in enumerate(cells):
        if not c:
            table += [0] * 7
            continue
        x, y = spots[seen[(c[0].size, c[0].tobytes())]]
        table += [0, x * 2, y * 2, c[0].width * 2, c[0].height * 2, c[1] * 2, c[2] * 2]
    return page, table


def export(im, rel):
    im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(os.path.join(os.getcwd(), rel))
    print("wrote %s (%dx%d)" % (rel, im.width * 2, im.height * 2))


def rows(values, per=21, tabs="\t\t\t"):
    return ",\n".join(tabs + ", ".join(str(v) for v in values[i:i + per]) for i in range(0, len(values), per))


def write_rig(jobs, tables, points):
    runs, at = [], {}
    for i, (run, _, _) in enumerate(jobs):
        if run not in at:
            at[run] = i
            runs.append(run)
    count = {run: sum(1 for j in jobs if j[0] == run) for run in runs}
    names = ", ".join("%s = %d, %sFrames = %d" % (run, at[run], run, count[run]) for run in runs)
    lines = []
    while len(names) > 150:
        cut = names.rfind(", ", 0, 150)
        lines.append(names[:cut])
        names = names[cut + 2:]
    lines.append(names)
    n = len(L.TOTTER)
    text = """// <auto-generated> by art/bosses/bezorro/make_bezorro_art.py - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.Bosses.Bezorro
{
	/// <summary>Bezorro's packed sheets (game px, facing left; <c>DepthLayers.DrawFrame</c>): for each frame the shut wing cases (far), him (body),
	/// what glows, and the light his cut leaves; the lifted cases and the hind wings for the leans of his back. The origin is the ground point under
	/// his hips; the wings' is where they join him.</summary>
	public static class BezorroRigData
	{
		public const int Frames = %d;
%s
		/// <summary>His end's parts, frames from <see cref="End"/>: he totters and kneels, the light cracks him, he comes apart, his helmet falls.</summary>
		public const int EndCrack = %d, EndPart = %d, EndHelmet = %d;
		/// <summary>Game px he walks a frame (a planted foot stays where it is).</summary>
		public const int WalkStep = %d;
		public const int Tilts = %d, Beats = %d;
		/// <summary>The armored body's hurtbox (horns and blade left out).</summary>
		public const int BodyWidth = 32, BodyHeight = 76;
		/// <summary>For each frame, from the origin: the eye, the blade's tip (the guard while it is sheathed), where the wings join.</summary>
		public static readonly short[] EyeX = { %s };
		public static readonly short[] EyeY = { %s };
		public static readonly short[] TipX = { %s };
		public static readonly short[] TipY = { %s };
		public static readonly short[] BackX = { %s };
		public static readonly short[] BackY = { %s };
		/// <summary>Which of the <see cref="Tilts"/> the wings are drawn for fits each frame.</summary>
		public static readonly byte[] BackTilt = { %s };
""" % (len(jobs), "\n".join("\t\tpublic const int %s;" % line for line in lines), at["End"] + n, at["End"] + n + len(L.STAGES),
       at["End"] + n + len(L.STAGES) + L.BREAK, WALK_STEP, len(L.TILTS), len(L.BEATS), *(", ".join(str(p[i]) for p in points) for i in range(7)))
    for name, table, note in (("Far", tables["Far"], "the shut wing cases"), ("Body", tables["Body"], "him"), ("Glow", tables["Glow"], "his eye, the light in him"),
                              ("Light", tables["Light"], "the light of a cut"), ("Case", tables["Wings"][:len(L.TILTS) * 14], "the lifted cases, one a tilt, then the same half way up"),
                              ("Wing", tables["Wings"][len(L.TILTS) * 14:], "the hind wings, the beats of each tilt")):
        text += "\t\t/// <summary>Page, x, y, width, height, origin x, origin y of each frame: %s.</summary>\n\t\tpublic static readonly short[] %sFrames = {\n%s };\n" % (note, name, rows(table))
    text += "\t}\n}\n"
    with open(os.path.join(os.getcwd(), OUT + "BezorroRigData.cs"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--no-export", action="store_true")
    a = ap.parse_args()
    jobs = frames()
    n = len(L.TILTS) * (2 + len(L.BEATS))
    with ProcessPoolExecutor() as ex:
        done = list(ex.map(render, jobs, chunksize=2))
        wings = list(ex.map(wing_job, range(n)))
    pages, tables = {}, {}
    for name in ("Far", "Body", "Glow", "Light"):
        pages[name], tables[name] = pack([picture(d[0][name]) for d in done])
    pages["Wings"], tables["Wings"] = pack([picture(px) for px in wings])
    if not a.no_export:
        for name, page in pages.items():
            export(page, OUT + ("Bezorro.png" if name == "Body" else "Bezorro_%s.png" % name))
        write_rig(jobs, tables, [d[1] for d in done])
    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        for name, page in pages.items():
            page.save(os.path.join(a.preview, name + ".png"))
    print(len(jobs), "frames")


if __name__ == "__main__":
    main()
