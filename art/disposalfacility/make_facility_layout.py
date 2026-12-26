"""The Ancient Disposal Facility's map (0.75.0, user: "add a new area/dungeon that can generate at the ice underground biome called "Ancient
disposal facility" ... a abandoned nuclear waste repository ... Ensure cool level design for the whole area"). Run from the repo root:

    python -P art/disposalfacility/make_facility_layout.py [--preview FILE]

Writes Content/DisposalFacility/Generation/FacilityLayout.cs: one character a tile (the legend is in that file) and one a 2 x 2 cell for the walls.
The generator only has to copy it into the world (mirrored in half of them), so what is drawn here is what stands there.

How it is meant to be played, from the ice down:
    1  the portal: a concrete mouth in the ice, choked by the jungle's vines until Plantera falls
       the airlock: two low bulkheads; the control room behind it, two floors high, its window over the works
    2  the lift shaft: down it, or off to either side: the store (a dead end with a locker) on the first level; on the second the laboratory
       (specimen tanks, one of them broken from the inside), the cask gallery under its crane, and across from them the cooling basin, whose
       best locker lies on its bottom, under the sludge
    3  the drain: the flooded lowest level, crossed on broken catwalks, from the gallery's far stair or straight from the shaft; in its middle
       the hatch
    4  the containment hall: a vault with a sludge basin at each end, catwalks to fight from, and the vessel it broke out of
"""
import argparse
import os

W, H = 152, 106
g = [["#"] * W for _ in range(H)]                    # blocks, liquid, things
w = [["c"] * (W // 2) for _ in range(H // 2)]        # walls, a 2 x 2 cell


def box(x0, y0, x1, y1, ch, wall=None):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            g[y][x] = ch
    if wall:
        for y in range(y0 // 2, y1 // 2 + 1):
            for x in range(x0 // 2, x1 // 2 + 1):
                w[y][x] = wall


def room(x0, y0, x1, y1, wall="c"):
    box(x0, y0, x1, y1, ".", wall)


def walk(x0, x1, y):
    """A catwalk: one row a player stands on and drops through."""
    for x in range(x0, x1 + 1):
        if g[y][x] in ".~":
            g[y][x] = "="


def pool(x0, y0, x1, y1):
    box(x0, y0, x1, y1, "~")


def trim(x0, y0, x1, y1):
    """Hazard stripes on blocks."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if g[y][x] in "#L":
                g[y][x] = "H"


def lead(x0, y0, x1, y1):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if g[y][x] in "#":
                g[y][x] = "L"


def put(ch, x, y):
    """A thing, by its left foot: the lowest row it fills (or, hanging, the row right under the ceiling)."""
    assert g[y][x] in ".", (ch, x, y, g[y][x])
    g[y][x] = ch


# ---- 1: the portal, the airlock, the control room, the shaft, the store ---------------------------------------------------------------------
room(0, 8, 9, 18)                                       # the mouth; the vines fill columns 4-7
for x in range(4, 8):
    for y in range(8, 19):
        g[y][x] = "V"
room(10, 5, 25, 18)                                     # the portal hall
room(26, 12, 39, 18, "p")                               # the airlock, low
room(40, 5, 85, 18, "p")                                # the control room
room(86, 12, 97, 18, "p")
room(98, 5, 113, 53, "s")                               # the lift shaft, all the way to the drain
room(114, 11, 146, 18, "c")                             # the store
trim(0, 5, 9, 7), trim(0, 19, 9, 19)
trim(26, 10, 27, 11), trim(38, 10, 39, 11), trim(26, 19, 39, 19)
trim(86, 10, 87, 11), trim(96, 10, 97, 11)
walk(46, 72, 12)                                        # the control room's gallery, stairs at its ends
walk(41, 44, 15), walk(74, 78, 15)
box(58, 13, 59, 18, "."), box(66, 17, 72, 18, ".")
for y, x0, x1 in ((19, 98, 105), (25, 106, 113), (31, 98, 105), (37, 106, 113), (43, 98, 105), (49, 106, 113)):
    walk(x0, x1, y)                                      # the shaft's landings, from side to side
pool(123, 19, 131, 21), walk(125, 129, 18)

# ---- 2: the laboratory, the cask gallery, the far stair, the cooling basin -------------------------------------------------------------------
room(58, 24, 97, 37, "p")
room(8, 22, 57, 37, "c")
room(8, 38, 17, 53, "s")
room(114, 25, 146, 37, "p")
pool(118, 32, 139, 41)                                   # the cooling basin stands over the floor in its own rim
for y in range(32, 42):
    for x in range(118, 140):
        w[y // 2][x // 2] = "p"
box(116, 32, 117, 37, "#"), box(140, 32, 141, 37, "#")
trim(116, 32, 117, 32), trim(140, 32, 141, 32)
walk(114, 115, 35), walk(120, 125, 31), walk(129, 133, 29), walk(142, 143, 35)
walk(66, 84, 30), walk(58, 60, 33), walk(91, 95, 33)
walk(20, 50, 28), walk(14, 17, 32), walk(52, 55, 32)
pool(22, 38, 29, 41), pool(38, 38, 45, 41)
for y, x0, x1 in ((38, 9, 13), (43, 12, 17), (48, 9, 13)):
    walk(x0, x1, y)
pool(8, 54, 12, 56)                                      # what runs down the far stair's wall gathers under it
pool(108, 54, 113, 56)                                   # and under the shaft's
trim(96, 38, 97, 38), trim(20, 38, 21, 38), trim(30, 38, 31, 38), trim(36, 38, 37, 38), trim(46, 38, 47, 38)

# ---- 3: the drain and the hatch ----------------------------------------------------------------------------------------------------------------
room(18, 44, 97, 53, "d")
pool(22, 54, 62, 56)                                     # the channel in its floor, and what is left of the catwalk over it
trim(20, 54, 21, 54), trim(63, 54, 64, 54)
for x0, x1, y in ((21, 28, 52), (32, 38, 51), (43, 47, 52), (52, 59, 51)):
    walk(x0, x1, y)
box(70, 54, 81, 59, ".")
walk(70, 81, 54)
trim(68, 54, 69, 59), trim(82, 54, 83, 59)
room(90, 48, 97, 53, "d")

# ---- 4: the containment hall ---------------------------------------------------------------------------------------------------------------------
ax0, ax1, ay0, ay1 = 24, 127, 60, 95
for x in range(ax0, ax1 + 1):
    u = (x + 0.5 - (ax0 + ax1 + 1) / 2) / ((ax1 - ax0 + 1) / 2)
    top = ay0 + round(9 * max(0.0, (abs(u) - 0.42) / 0.58) ** 1.6 * 1.25)      # a flat crown, shoulders that come down
    for y in range(top, ay1 + 1):
        g[y][x] = "."
for y in range(ay0 // 2, 104 // 2):
    for x in range(ax0 // 2, ax1 // 2 + 1):
        w[y][x] = "a"
pool(24, 96, 37, 101), pool(114, 96, 127, 101)
lead(20, 54, 131, 105)
trim(38, 96, 41, 96), trim(110, 96, 113, 96)
walk(42, 57, 87), walk(94, 109, 87)
walk(28, 36, 80), walk(115, 123, 80)
walk(60, 71, 78), walk(80, 91, 78)
walk(68, 83, 69), walk(72, 79, 63)


def spout(x, y, into):
    """Sludge out of a wall: its spring one tile deeper in, half a block for a lip, the open on the side `into` (-1 left, 1 right)."""
    assert g[y][x] in "#LH" and g[y][x - into] in "#LH" and g[y][x + into] in ".~", (x, y, g[y][x - 1:x + 2])
    g[y][x], g[y][x - into] = "F", "S"


spout(7, 27, 1), spout(114, 42, -1), spout(23, 76, 1), spout(128, 76, -1), spout(98, 33, -1) if False else None

# ---- things: by their left foot, or (hanging) by the cell under the ceiling ---------------------------------------------------------------------

SIZE = {"s": (2, 2), "l": (1, 1), "d": (2, 2), "t": (3, 5), "c": (3, 2), "k": (2, 2), "b": (4, 3), "q": (4, 5), "v": (1, 1), "f": (1, 1)}
HANG, FREE = "lvf", "s"                                    # these hang; these are on the wall; the rest stand
taken = set()


def things(ch, *places):
    a, b = SIZE[ch]
    for x, y in places:
        cells = [(x + i, y + j if ch in HANG else y - j) for i in range(a) for j in range(b)]
        for c in cells:
            assert g[c[1]][c[0]] == "." and c not in taken, (ch, x, y, c, g[c[1]][c[0]], c in taken)
        for i in range(a):
            if ch in HANG:
                assert g[y - 1][x + i] in ("#LH=" if ch == "l" else "#LH"), ("nothing to hang from", ch, x, y)
            elif ch not in FREE:
                assert g[y + 1][x + i] in "#LH=", ("nothing to stand on", ch, x, y)
        taken.update(cells)
        g[y][x] = ch


things("s", (12, 13), (21, 13), (30, 15), (88, 15), (117, 14), (60, 28), (9, 28), (66, 48), (84, 48), (47, 91), (103, 91))
things("l", (13, 5), (22, 5), (29, 12), (36, 12), (45, 5), (55, 5), (65, 5), (75, 5), (83, 5), (91, 12), (101, 5), (110, 5), (118, 11), (128, 11), (140, 11), (62, 24), (72, 24), (82, 24), (92, 24),
       (12, 22), (22, 22), (34, 22), (44, 22), (54, 22), (118, 25), (130, 25), (143, 25), (24, 44), (34, 44), (46, 44), (57, 44), (68, 44), (79, 44), (91, 44), (52, 60), (64, 60), (87, 60), (99, 60))
# and under the catwalks, down where people walk: the shafts' landings, the control room's gallery, the laboratory's, the crane's, the hall's
things("l", (102, 20), (109, 26), (102, 32), (109, 38), (102, 44), (109, 50), (11, 39), (15, 44), (11, 49), (50, 13), (59, 13), (68, 13), (72, 31), (79, 31), (26, 29), (35, 29), (45, 29),
       (46, 88), (53, 88), (98, 88), (105, 88), (65, 79), (86, 79))
things("d", (11, 18), (18, 18), (20, 18), (34, 18), (83, 18), (116, 18), (119, 18), (134, 18), (136, 18), (139, 18), (145, 18), (47, 37), (49, 37), (84, 53), (87, 53), (65, 53),
       (50, 95), (52, 95), (98, 95), (100, 95))
things("t", (63, 37), (69, 37), (75, 37), (81, 37), (87, 37))
things("c", (46, 18), (52, 18), (62, 18), (68, 18), (54, 11), (61, 11), (93, 37), (70, 29), (77, 29))
things("k", (142, 18), (77, 18), (144, 37), (55, 37), (13, 53))
things("q", (18, 37), (31, 37), (51, 37))
things("f", (26, 22), (43, 44), (124, 25), (38, 44), (55, 44), (104, 5), (40, 22))
things("v", *[(x, 5) for x in (10, 11, 12, 14, 16, 17, 19, 20, 24, 25)], *[(x, 12) for x in (27, 28, 30, 34, 37)], (43, 5), (46, 5))
things("b", (74, 95))
sunk = (128, 41)                                             # the best locker, on the cooling basin's bottom (it stands in the sludge)


def render(path, scale=6):
    from PIL import Image
    col = {"#": (96, 106, 102), "L": (62, 68, 84), "H": (214, 176, 40), ".": None, "=": (150, 160, 170), "~": (70, 210, 40), "V": (60, 130, 60), "s": (240, 230, 90), "l": (255, 170, 60),
           "d": (230, 190, 40), "t": (120, 250, 160), "c": (120, 160, 240), "k": (240, 120, 60), "b": (255, 40, 40), "q": (200, 200, 210), "f": (160, 255, 60), "v": (90, 180, 90), "S": (70, 210, 40), "F": (180, 255, 90)}
    wall = {"c": (34, 40, 39), "p": (30, 34, 46), "s": (22, 24, 32), "d": (26, 34, 28), "a": (24, 20, 34)}
    im = Image.new("RGB", (W * scale, H * scale))
    for y in range(H):
        for x in range(W):
            c = col.get(g[y][x])
            im.paste(c if c and g[y][x] not in SIZE else wall[w[y // 2][x // 2]], (x * scale, y * scale, x * scale + scale, y * scale + scale))
    for y in range(H):
        for x in range(W):
            if g[y][x] in SIZE:
                a, b = SIZE[g[y][x]]
                y0 = y if g[y][x] in HANG else y - b + 1
                im.paste(col[g[y][x]], (x * scale + 1, y0 * scale + 1, (x + a) * scale - 1, (y0 + b) * scale - 1))
    im.save(path)


CS = """namespace Cogpunk.Content.DisposalFacility.Generation
{
	/// <summary>
	/// The Ancient Disposal Facility's map, written by art/disposalfacility/make_facility_layout.py (change it there): <see cref="Width"/> x <see
	/// cref="Height"/> tiles, its mouth on the left (mirrored in half of the worlds).
	/// <para><see cref="Rows"/>, a character a tile: <c>#</c> concrete near a room, the ground elsewhere; <c>L</c> lead plating, <c>H</c> hazard stripes;
	/// <c>.</c> air, <c>=</c> a catwalk, <c>~</c> sludge; <c>V</c> the vines' opening; <c>S</c> a spring in the wall and <c>F</c> its lip, half a block; and
	/// things by their left foot (or the cell they hang in): <c>s</c> sign, <c>l</c> lamp, <c>d</c> drums, <c>t</c> specimen tank, <c>c</c> console, <c>k</c>
	/// locker, <c>q</c> cask, <c>b</c> the hall's lever, <c>v</c> hanging vines, <c>f</c> a dripping ceiling. <see cref="Walls"/>, a character a 2 x 2
	/// cell: <c>c</c> concrete, <c>p</c> panels, <c>s</c> the shafts' panels, <c>d</c> the drain's concrete, <c>a</c> the containment hall's.</para>
	/// </summary>
	internal static class FacilityLayout
	{
		public const int Width = %d, Height = %d;
		/// <summary>The vines' opening: columns, rows.</summary>
		public const int GateLeft = %d, GateRight = %d, GateTop = %d, GateBottom = %d;
		/// <summary>The containment hall inside its plating, its floor's row, and the hatch over it.</summary>
		public const int HallLeft = %d, HallRight = %d, HallTop = %d, HallBottom = %d, HallFloor = %d, HatchLeft = %d, HatchRight = %d, HatchTop = %d;
		/// <summary>The lever's left foot, and the locker on the cooling basin's bottom.</summary>
		public const int LeverX = %d, LeverY = %d, SunkX = %d, SunkY = %d;

		public static readonly string[] Rows = {
%s
		};

		public static readonly string[] Walls = {
%s
		};
	}
}
"""


def write():
    rows = "\n".join('\t\t\t"%s",' % "".join(r) for r in g)
    walls = "\n".join('\t\t\t"%s",' % "".join(r) for r in w)
    path = "Content/DisposalFacility/Generation/FacilityLayout.cs"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(CS % (W, H, 4, 7, 8, 18, ax0, ax1, ay0, 101, 96, 70, 81, 54, 74, 95, sunk[0], sunk[1], rows, walls))
    print("wrote", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    if a.preview:
        render(a.preview)
    else:
        write()
    print(W, H, {ch: sum(r.count(ch) for r in g) for ch in "#LH.=~VSF"})
