"""Source for the Cursed Conductor, his ghost train and what they fight with (D4). Run from the repo root:

    python -P art/bosses/cursedconductor/make_conductor_art.py [--preview FILE] [--only him,train,things]

Redrawn 0.81.0 (user: "now redesign/improve cursed conductor sprites and animations so it cooler and smoother"; the version before: previous/make_conductor_art_0-80-0.py,
with the history of the design in its notes). He is in conductor_model.py, his moves in conductor_moves.py, the train in ghost_train.py; this packs them:

    Content/Bosses/CursedConductor/
      CursedConductor.png (Body), _Near, _Stack, _Glow      above the belt: what he does (PackedParts: a few boxes a frame, DepthLayers.DrawParts)
      CursedConductor_Hem, _Tail, _HemGlow                  below it: the coat and the turbine, on their own clock
      CursedConductor_Rotor, _Jet, _Smoke, _Wisp, _Wail, _Rays   the vanes in the drum's window (a hole in the Hem's sheet); its ghost fire; its soot; a lick of ghost fire;
                                                            the lantern's glass as its soul cries; its rays (a 1x glow)
      CursedConductorRigData.cs                             the tables, the sequences, where his lantern, eyes, jaw, stacks and hand are in every frame
      CursedConductor_Head_Boss.png, Gores/*, Buffs/ConductorCurse.png, Items/CursedConductorBag.png
      Projectiles/GhostTrain.png, _Glow, _Car, _CarGlow, _Rail (GhostTrainData.cs), ConductorFlame.png, _Trail (make_ghost_flame_art.py)
"""
import argparse
import math
import os
import sys
from multiprocessing import Pool

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import conductor_model as M  # noqa: E402
import conductor_moves as V  # noqa: E402
import ghost_train as G  # noqa: E402

OUT = "Content/Bosses/CursedConductor/"
PAGE = 1024
ST, GI, IV, GH, DE = M.ST, M.GI, M.IV, M.GH, M.DE


def export(im, path):
    """1x to 2x, nearest neighbour."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(path)
    print("wrote %s (%dx%d)" % (path, im.width * 2, im.height * 2))


def crop(px):
    if not px:
        return None
    xs, ys = [q[0] for q in px], [q[1] for q in px]
    x0, y0 = min(xs), min(ys)
    im = Image.new("RGBA", (max(xs) - x0 + 1, max(ys) - y0 + 1))
    for (x, y), c in px.items():
        im.putpixel((x - x0, y - y0), tuple(c[:3]) + (255,))
    return im, -x0, -y0


def split(px, left=7, cost=260):
    """Scattered pixels as a few tight boxes rather than one loose one (make_salamancer_art.py's): cut where that saves the most, while it saves anything."""
    xs, ys = [q[0] for q in px], [q[1] for q in px]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    best, where = cost, None
    for axis, lo, hi in ((0, x0, x1), (1, y0, y1)):
        side, low, high = {}, {}, {}
        for q in px:
            a, b = q[axis], q[1 - axis]
            u = side.get(a)
            side[a] = (min(u[0], b), max(u[1], b)) if u else (b, b)
        m0, m1, last = 1e9, -1e9, None
        for a in range(lo, hi + 1):
            if a in side:
                m0, m1, last = min(m0, side[a][0]), max(m1, side[a][1]), a
            low[a] = (last - lo + 1) * (m1 - m0 + 1)
        m0, m1, last = 1e9, -1e9, None
        for a in range(hi, lo - 1, -1):
            if a in side:
                m0, m1, last = min(m0, side[a][0]), max(m1, side[a][1]), a
            high[a] = (hi - last + 1) * (m1 - m0 + 1)
        for a in range(lo, hi):
            gain = (x1 - x0 + 1) * (y1 - y0 + 1) - low[a] - high[a + 1]
            if gain > best:
                best, where = gain, (axis, a)
    if where is None or left <= 0:
        return [px]
    axis, a = where
    one, two = {q: c for q, c in px.items() if q[axis] <= a}, {q: c for q, c in px.items() if q[axis] > a}
    return split(one, (left - 1) // 2 + (left - 1) % 2, cost) + split(two, (left - 1) // 2, cost)


def pack(cells):
    """Cropped pictures on shelves over as many pages as it takes, the same picture once; the table (page, x, y, w, h, origin x, origin y; game px)."""
    seen, pages, spots = {}, [], {}
    page, x, y, shelf = -1, PAGE, PAGE, 0
    for k in sorted((k for k, c in enumerate(cells) if c), key=lambda k: (-cells[k][0].height, -cells[k][0].width, k)):
        key = (cells[k][0].size, cells[k][0].tobytes())
        if key in seen:
            spots[k] = spots[seen[key]]
            continue
        seen[key] = k
        w, h = cells[k][0].size
        if x + w > PAGE:
            x, y, shelf = 0, y + shelf + 1, 0
        if y + h > PAGE:
            page, x, y, shelf = page + 1, 0, 0, 0
            pages.append(Image.new("RGBA", (PAGE, PAGE)))
        pages[page].paste(cells[k][0], (x, y))
        spots[k] = (page, x, y)
        x += w + 1
        shelf = max(shelf, h)
    pages = [p.crop((0, 0, p.getbbox()[2], p.getbbox()[3])) for p in pages]
    table = []
    for k, c in enumerate(cells):
        table += [spots[k][0], spots[k][1] * 2, spots[k][2] * 2, c[0].width * 2, c[0].height * 2, c[1] * 2, c[2] * 2] if c else [0] * 7
    return pages, table


def rows(values, per=28):
    return ",\n".join("\t\t\t" + ", ".join(str(v) for v in values[i:i + per]) for i in range(0, len(values), per))


class Layers:
    """Layers of packed parts: their boxes, where each picture's begin, their pages written out."""

    def __init__(self, names):
        self.cells = {n: [] for n in names}
        self.at = {n: [0] for n in names}

    def add(self, name, px, left=3, cost=400):
        for part in split(px, left, cost) if px else ():
            self.cells[name].append(crop(part))
        self.at[name].append(len(self.cells[name]))

    def write(self, path_of):
        text, counts, size = [], {}, 0
        for name, cells in self.cells.items():
            pages, table = pack(cells)
            counts[name] = len(pages)
            base = path_of(name)
            for k in range(1, 9):                                   # pages of a bigger layout
                if k >= len(pages) and os.path.exists(base + "_Page%d.png" % k):
                    os.remove(base + "_Page%d.png" % k)
            for k, im in enumerate(pages):
                export(im, base + ("" if k == 0 else "_Page%d" % k) + ".png")
                size += im.width * im.height * 16
            text.append("\t\tpublic static readonly short[] %sAt = {\n%s\n\t\t};" % (name, rows(self.at[name], 40)))
            text.append("\t\tpublic static readonly short[] %sParts = {\n%s\n\t\t};" % (name, rows(table)))
        return "\n".join(text), counts, size


def lamps(planes):
    """What glows of some planes, where no nearer one covers it."""
    out = {}
    for p in planes:
        for q in p.px:
            out.pop(q, None)
        out.update(p.glow)
    return out


# ---- what turns, burns and smokes ---------------------------------------------------------------------------------------------------------------------

ROTORS, JETS, PUFFS, WISPS = 8, 8, 8, 8
JET, PUFF, WISP = (26, 20), 16, 12


def image(px, w, h, ox=0, oy=0):
    im = Image.new("RGBA", (w, h))
    for (x, y), c in px.items():
        if 0 <= x + ox < w and 0 <= y + oy < h:
            im.putpixel((x + ox, y + oy), tuple(c[:3]) + (255,))
    return im


def column(ims):
    out = Image.new("RGBA", (max(i.width for i in ims), sum(i.height + 1 for i in ims)))
    y = 0
    for i in ims:
        out.paste(i, (0, y))
        y += i.height + 1
    return out


def rotor(k):
    """The vanes going round in the drum's window: eight of them, an eighth of their spacing a picture, crowded towards the edges, ghost light between them."""
    x0, y0, w, h = M.ROTOR
    px = {}
    for x in range(w):
        for y in range(h):
            px[(x, y)] = GH[2 if y in (1, 2) and 3 < x < w - 3 else 1 if y in (1, 2) else 0]
    for v in range(8):
        a = math.tau * (v + k / ROTORS) / 8
        if math.cos(a) <= 0.05:
            continue
        s = math.sin(a)
        x = int(math.floor(w / 2.0 + w / 2.0 * s * 0.99))
        wide = 2 if math.cos(a) > 0.55 else 1
        for y in range(h):
            for i in range(wide):
                xx = x + i + (1 if y >= h // 2 else 0)
                if 0 <= xx < w:
                    px[(xx, y)] = ST[max(1, (8 if s < -0.2 else 7 if s < 0.4 else 5) - i * 3 - (y == h - 1) * 2)]
    return image(px, w, h)


def churn(x, y, n, seed):
    """Noise without corners that comes round again every `n` cells of y."""
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = M.smooth(x - ix), M.smooth(y - iy)
    g = lambda i, j: M.noise(i, j % n, seed)      # noqa: E731
    return (g(ix, iy) * (1 - fx) + g(ix + 1, iy) * fx) * (1 - fy) + (g(ix, iy + 1) * (1 - fx) + g(ix + 1, iy + 1) * fx) * fy


def jet(k, power):
    """The ghost fire out of the bell, its mouth at the top: white in its heart, racing down, torn into tongues at its end. `power` 0 it chokes, 1 he floats, 2 he is
    driven."""
    w, h = JET
    px = {}
    long, wide = ((6.5, 7.0), (13.5, 9.0), (19.5, 10.4))[power]
    t = k / JETS
    for y in range(h):
        v = (y + 0.5) / long
        if v >= 1.15:
            break
        half = wide * max(0.0, 1 - v * 0.92) ** 0.62
        for x in range(w):
            u = (x + 0.5 - w / 2.0) / max(0.8, half)
            n = 0.62 * churn(x / 3.4, y / 4.2 - 4 * t, 4, 3) + 0.38 * churn(x / 1.8, y / 2.6 - 8 * t, 8, 7)
            body = 1 - abs(u) ** 1.7 - v * 0.95 + (n - 0.5) * (0.35 + 1.5 * v)
            if body <= 0.03 or power == 0 and n < 0.42:
                continue
            hot = 2.0 + 3.3 * body + 0.9 * (n - 0.5) - 0.8 * v
            px[(x, y)] = GH[max(2, min(5, int(round(hot))))]
    return image(px, w, h)


def puff(k):
    """Soot out of the bell: a small dense ball, lit green from under it at first; it billows, pales, comes apart."""
    px = {}
    c = PUFF / 2.0
    f = k / (PUFFS - 1.0)
    r = 3.2 + 4.6 * f ** 0.6
    lobes = [(c, c + 0.10 * r, r * 0.72)]
    for n in range(6):
        a = 0.5 + n * math.tau / 6 + 0.35 * f
        lobes.append((c + math.cos(a) * r * 0.52, c + math.sin(a) * r * 0.46, r * (0.46 + 0.07 * (n % 3))))
    for y in range(PUFF):
        for x in range(PUFF):
            hit = None
            for lx, ly, lr in lobes:                                # the lobe nearest to us here
                dx, dy = (x + 0.5 - lx) / lr, (y + 0.5 - ly) / lr
                q = 1 - dx * dx - dy * dy
                if q > 0 and (hit is None or math.sqrt(q) * lr > hit[0]):
                    hit = (math.sqrt(q) * lr, dx, dy)
            if hit is None:
                continue
            if f > 0.5 and churn(x / 2.2 + 5 * k, y / 2.2, 64, 5) < (f - 0.5) * 1.35:
                continue
            _, dx, dy = hit
            tone = 2.3 + 1.0 * f - 1.35 * (0.55 * dx + 0.80 * dy)
            i = math.floor(tone)
            i += 1 if tone - i > 0.62 or tone - i > 0.38 and (x + y) % 2 == 0 else 0
            low = (y + 0.5 - c) / r
            if k < 4 and low > 0.20 + 0.12 * k and dy > 0:
                px[(x, y)] = GH[max(1, 4 - k - (1 if low < 0.5 else 0))]
            else:
                px[(x, y)] = ST[max(1, min(5, i))]
    return image(px, PUFF, PUFF)


def wisp(k):
    """A lick of ghost fire that has got loose: it stands up, thins, goes."""
    px = {}
    f = k / (WISPS - 1.0)
    c = WISP / 2.0
    high, wide = (4.5 + 5.5 * math.sin(math.pi * min(1.0, f * 1.15 + 0.12))), 3.3 * (1 - f) ** 0.7 + 0.5
    foot = WISP - 1.5 - 3.0 * f
    for y in range(WISP):
        v = (foot - y - 0.5) / high
        if not 0 <= v < 1:
            continue
        mid = c + 1.7 * v * math.sin(v * 3.6 + k * 0.9)
        w = wide * math.sin(math.pi * min(1.0, 0.16 + 0.84 * v) ** 0.8) * (1 - 0.35 * v)
        for x in range(WISP):
            u = abs(x + 0.5 - mid) / max(0.5, w)
            if u < 1:
                px[(x, y)] = GH[max(2, min(5, int(round(5.4 - 1.9 * u - 1.7 * v - 1.4 * f))))]
    return image(px, WISP, WISP)


def wail(k):
    """The glass of his lantern as its light swells: the soul in it crying out (the game lays this over whatever he does)."""
    pl = M.Plane()
    M.flame(pl, -M.GLOBE[0], -M.GLOBE[1], k, 1.0)
    return image(pl.px, 8, 6)


def rays(size=192, n=10):
    """The light that falls out of the lantern as it swells: long and short shafts, a 1x glow on black (drawn added)."""
    im = Image.new("RGB", (size, size))
    c = size / 2.0
    for y in range(size):
        for x in range(size):
            dx, dy = x + 0.5 - c, y + 0.5 - c
            r = math.hypot(dx, dy) / c
            if r >= 1:
                continue
            a = math.atan2(dy, dx) / math.tau * n
            i = math.floor(a + 0.5)
            d = abs(a - i)
            long = 0.62 + 0.38 * M.noise(i % n, 3, 9)
            v = max(0.0, 1 - d / 0.30) ** 1.6 * max(0.0, 1 - r / long) ** 1.5 * min(1.0, r * 7)
            v = int(255 * min(1.0, v))
            im.putpixel((x, y), (v, v, v))
    return im


# ---- his map icon, what is left of him ----------------------------------------------------------------------------------------------------------------

ICON = M.check([
    "......aaaaaaaa.....",
    "...aaabccccccbaaa..",
    "..abcddeeeedddccba.",
    "..abcdFHIJIHFdccba.",
    "..aabccFIJHGcccbba.",
    "...BGHIJJJIHGFEDC..",
    ".00000000000000000.",
    "056776543200000000.",
    ".0123321000000000..",
    "..0y00012000y0450C.",
    "..0xz*0030z*zx0440.",
    "..00xy0430yx000330.",
    "..0tuutssstuuts320.",
    ".tuuuuuttuuuuuts20.",
    ".qstttsrrstttsrq0..",
    "...00GxHyHyGxE000..",
    "....0GxGyGyFxD0....",
    ".....0FxGyFxD0.....",
    "......0FxFxD0......",
    ".......0EDC0.......",
])

def loose():
    """His cap, his head, his coat, his lantern, his turbine: the gores."""
    X = M.Plane()
    cap = M.Plane()
    M.stamp(cap, M.CAP, 0, 0)
    head = M.Plane()
    ln = lambda y: 0      # noqa: E731
    M.grille(head, 0, 14, 2, 0.1, 0, ln)
    M.stamp(head, M.FACE, 0, 0)
    coat = M.Plane()
    M.chest(coat, ln, 0)
    M.belt(coat, ln)
    M.epaulette(coat, -1, (-12, M.SHOULDER - 2))
    M.epaulette(coat, 1, (12, M.SHOULDER - 2))
    lamp = M.Plane()
    M.lantern(lamp, (0, 0), 0, 0, dead=True)
    drum = M.Plane()
    M.turbine(drum, ln, 0.0)
    del X
    return {"GoreCap": cap, "GoreHead": head, "GoreCoat": coat, "GoreLantern": lamp, "GoreTurbine": drum}


# ---- him ----------------------------------------------------------------------------------------------------------------------------------------------

def one_upper(p):
    planes, points = M.upper(p)
    return [q.px for q in planes], lamps(planes), points


def one_lower(q):
    ph, lean, trail, flare, beat = q
    tail, hem = M.lower(ph, lean, trail, flare, 1.0, beat)
    return tail.px, hem.px, dict(hem.glow), int(round(lean)), int(round(lean * (M.WAIST + 11) / float(M.WAIST)))


POINTS = ("glass", "eye", "eye2", "jaw", "lid", "lid2", "hand", "crown")


def write_him():
    seqs = V.uppers()
    with Pool(min(10, os.cpu_count() or 4)) as pool:
        ups = pool.map(one_upper, [p for _, ps in seqs for p in ps], chunksize=4)
        lows = pool.map(one_lower, V.lowers(), chunksize=4)
    la = Layers(("Stack", "Body", "Near", "Glow", "Tail", "Hem", "HemGlow"))
    for planes, glow, _ in ups:
        la.add("Stack", planes[0], 3, 150)
        la.add("Body", planes[1], 1, 900)
        la.add("Near", planes[2], 3, 400)
        la.add("Glow", glow, 7, 90)
    for tail, hem, glow, _, _ in lows:
        la.add("Tail", tail, 1, 500)
        la.add("Hem", hem, 1, 900)
        la.add("HemGlow", glow, 2, 90)
    text, counts, size = la.write(lambda n: OUT + "CursedConductor" + ("" if n == "Body" else "_" + n))
    at, names = 0, []
    for name, ps in seqs:
        names.append("%s = %d, %sFrames = %d" % (name, at, name, len(ps)))
        at += len(ps)
    rest = ups[2 * V.PHASES][2]                                    # at rest, leaning no way
    body = set(ups[2 * V.PHASES][0][1])
    top = min(y for _, y in body)
    pts = []
    for n in POINTS:
        label = {"glass": "Lantern", "eye": "Eye", "eye2": "FarEye", "jaw": "Jaw", "lid": "Lid", "lid2": "FarLid", "hand": "Hand", "crown": "Crown"}[n]
        for i, axis in enumerate("XY"):
            pts.append("\t\tpublic static readonly short[] %sAt%s = {\n%s\n\t\t};" % (label, axis, rows([u[2][n][i] * 2 for u in ups], 40)))
    x0, y0, rw, rh = M.ROTOR
    src = """// <auto-generated> by art/bosses/cursedconductor/make_conductor_art.py - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.Bosses.CursedConductor
{
	/// <summary>The Cursed Conductor's packed sheets (game px, facing left; <c>DepthLayers.DrawParts</c>; the origin is under his turbine's bell). Two clocks: above the
	/// belt (<see cref="Frames"/> pictures: Stack behind him, Body, Near, Glow) what he does; below it (<see cref="LowerFrames"/>: Tail behind him, Hem, HemGlow) the coat
	/// and the turbine, <see cref="LowerPhases"/> pictures a turn in <see cref="LowerSets"/> ways of standing in the wind: leant back two steps to forward two, then half
	/// blown wide, then wide. The Idle sequences are the same leans. <c>*AtX/Y</c>: where something of him is in each upper picture.</summary>
	public static class CursedConductorRigData
	{
		public const int Frames = %d, LowerFrames = %d, LowerPhases = %d, LowerSets = %d, Leans = %d;
		public const int %s;
		public const int %s;
		public const int %s;
		public const int %s;
		/// <summary>His hitbox from the origin: the coat, the head and cap, the turbine.</summary>
		public const int BodyLeft = %d, BodyRight = %d, BodyTop = %d, BodyBottom = 2;
		/// <summary>The lantern's glass as he holds it at rest (what the server throws from).</summary>
		public const int LanternX = %d, LanternY = %d;
		/// <summary>The bell's mouth, the drum's window; how far each lower set has swung them (px).</summary>
		public const int ExhaustX = 0, ExhaustY = 2, RotorX = %d, RotorY = %d, RotorWidth = %d, RotorHeight = %d, RotorFrames = %d;
		public static readonly sbyte[] BellShift = { %s };
		public static readonly sbyte[] RotorShift = { %s };
		public const int JetWidth = %d, JetHeight = %d, JetFrames = %d, SmokeCell = %d, SmokeFrames = %d, WispCell = %d, WispFrames = %d, RaysSize = 192;
		public const int FlameCell = %d, FlameFrames = %d, FlameTrailCell = %d, FlameTrailFrames = %d, Bits = %d;
		/// <summary>Pages of each layer.</summary>
		public const int %s;
%s
		/// <summary>Page, x, y, width, height, origin x, origin y of each box; those of picture f from <c>At[f]</c> to <c>At[f + 1]</c>.</summary>
%s
	}
}
"""
    fl = flame_module()
    sets = [lows[k * V.PHASES] for k in range(len(V.LEANS) + 2)]
    src %= (at, len(lows), V.PHASES, len(sets), len(V.LEANS), ", ".join(names[:5]), ", ".join(names[5:10]), ", ".join(names[10:15]), ", ".join(names[15:]),
            -26, 26, top * 2 + 4, rest["glass"][0] * 2, rest["glass"][1] * 2, x0 * 2, y0 * 2, rw * 2, rh * 2, ROTORS,
            ", ".join(str(s[3] * 2) for s in sets), ", ".join(str(s[4] * 2) for s in sets), JET[0] * 2, JET[1] * 2, JETS, PUFF * 2, PUFFS, WISP * 2, WISPS,
            fl.FLAME * 2, fl.FLAME_FRAMES, fl.TRAIL * 2, fl.TRAIL_FRAMES, 6, ", ".join("%sPages = %d" % q for q in counts.items()), "\n".join(pts), text)
    with open(OUT + "CursedConductorRigData.cs", "w", encoding="utf-8", newline="\n") as f:
        f.write(src)
    print("him:", at, "pictures above the belt,", len(lows), "below; pages", counts, "%.1f MB of texture" % (size / 1e6))


# ---- the train ----------------------------------------------------------------------------------------------------------------------------------------

def one_train(job):
    what, kind, phase, h = job
    shapes = G.engine(phase) if what == "engine" else G.car(kind, phase * 2) if what == "car" else G.track()
    return G.at_heading(shapes, G.heading(h), 30 if what == "engine" else 25 if what == "car" else 13)


CAR_PHASES = 2


def write_train():
    jobs = [("engine", 0, p, h) for p in range(G.PHASES) for h in range(G.HEADINGS)] + [("car", k, p, h) for k in range(G.KINDS) for p in range(CAR_PHASES) for h in range(G.HEADINGS)]
    jobs += [("track", 0, 0, h) for h in range(G.HEADINGS)]
    with Pool(min(10, os.cpu_count() or 4)) as pool:
        got = pool.map(one_train, jobs, chunksize=6)
    la = Layers(("Engine", "EngineGlow", "Car", "CarGlow", "Rail"))
    for (what, *_), (px, glow) in zip(jobs, got):
        if what == "track":
            la.add("Rail", px, 3, 60)
            continue
        name = "Engine" if what == "engine" else "Car"
        la.add(name, px, 1, 900)
        la.add(name + "Glow", glow, 3, 120)
    where = {"Engine": "", "EngineGlow": "_Glow", "Car": "_Car", "CarGlow": "_CarGlow", "Rail": "_Rail"}
    text, counts, size = la.write(lambda n: OUT + "Projectiles/GhostTrain" + where[n])
    src = """// <auto-generated> by art/bosses/cursedconductor/make_conductor_art.py - do not edit by hand. </auto-generated>
namespace Cogpunk.Content.Bosses.CursedConductor.Projectiles
{
	/// <summary>The ghost train's packed sheets (game px, facing right, the origin its middle; <c>DepthLayers.DrawParts</c>): at <see cref="Headings"/> headings from
	/// straight up to straight down; the left half is the same mirrored. A picture's number: the engine's <c>phase * Headings + heading</c>, a carriage's
	/// <c>(kind * CarPhases + phase) * Headings + heading</c>, a stretch of track's its heading.</summary>
	public static class GhostTrainData
	{
		public const int Headings = %d, Phases = %d, CarKinds = %d, CarPhases = %d;
		/// <summary>Pages of each layer.</summary>
		public const int %s;
%s
	}
}
""" % (G.HEADINGS, G.PHASES, G.KINDS, CAR_PHASES, ", ".join("%sPages = %d" % q for q in counts.items()), text)
    with open(OUT + "Projectiles/GhostTrainData.cs", "w", encoding="utf-8", newline="\n") as f:
        f.write(src)
    print("train:", len(jobs), "pictures; pages", counts, "%.1f MB of texture" % (size / 1e6))


# ---- the rest -----------------------------------------------------------------------------------------------------------------------------------------

def flame_module():
    import make_ghost_flame_art as fl
    return fl


def write_things():
    """What turns, burns and smokes, his icon and his pieces. The curse's icon and the tiny bits of him are still those `previous/make_conductor_art_0-80-0.py` drew."""
    export(column([rotor(k) for k in range(ROTORS)]), OUT + "CursedConductor_Rotor.png")
    sheet = Image.new("RGBA", ((JET[0] + 1) * 3, (JET[1] + 1) * JETS))
    for p in range(3):
        for k in range(JETS):
            sheet.paste(jet(k, p), (p * (JET[0] + 1), k * (JET[1] + 1)))
    export(sheet, OUT + "CursedConductor_Jet.png")
    export(column([puff(k) for k in range(PUFFS)]), OUT + "CursedConductor_Smoke.png")
    export(column([wisp(k) for k in range(WISPS)]), OUT + "CursedConductor_Wisp.png")
    export(column([wail(k) for k in range(2)]), OUT + "CursedConductor_Wail.png")
    rays().save(OUT + "CursedConductor_Rays.png")
    icon = M.Plane()
    M.stamp(icon, ICON, 0, 0)
    export(image(icon.px, 20, 20), OUT + "CursedConductor_Head_Boss.png")
    for name, pl in loose().items():
        export(crop(pl.px)[0], OUT + "Gores/CursedConductor_%s.png" % name)
    for old in ("CursedConductor_LanternGlow.png", "CursedConductor_Far.png", "Projectiles/GhostTrain_RailDiagonal.png"):
        if os.path.exists(OUT + old):
            os.remove(OUT + old)
            print("removed", OUT + old)
    flame_module().export_all()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="him,train,things")
    a = ap.parse_args()
    for part in a.only.split(","):
        {"him": write_him, "train": write_train, "things": write_things}[part]()
