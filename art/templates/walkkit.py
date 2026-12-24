"""How an armor walks (D4), 0.71.0 (user: "update our mod armors walking animations so they match base terraria armor walk animations quality (robes
should be compared with robes) and dont feel disruptive").

Until then each armor's generator painted every frame's outline row by row and column by column: a knee cap sat on whatever pixel came second from the
right, the legs thinned to two posts as they passed each other, an arm was cut into bands by its distance from the shoulder although it bends in the
walk. Terraria's own sheets paint a body: the leg next to us over the far one, each part (thigh, knee, shin, boot) on its leg in every frame.

So this file says what every pixel is, once, for all armors: LEGS for the 20 leg frames, ARMS for the arm cells, skirt() for robes. An armor brings its
paint (which colour a part has in the light, between, in the shade, on its edge) and gets sheets whose parts stay where they belong. The outlines are
the template's (art/templates/armor_layout.json: the wearer's skin has to be covered); what is inside them is ours, after looking at how Terraria's legs,
arms and robes move, none of their pixels. tools/check_armor_walk.py measures the result against Terraria's sheets.

    legs(frame, paint)   paint: {part: ((edge, lit, mid, dark), (edge, lit, dark))}: the near leg's, the far leg's
                         parts: thigh, knee, shin, boot, sole; "waist": seven colours from back to front, one belt or hip plate that never moves
    arm(col, row, paint) paint: {part: (edge, lit, mid, dark)}, parts: sleeve, elbow, fore, cuff (or it is the forearm's), hand; None: bare skin (left clear); "far" + part: the far arm's
    skirt(frame, paint)  paint: {code: colour}: "#" its outline, 1 lit .. 4 the crease, "v" the trim down its front, "h" and "H" the hem
Colours are whatever the caller's canvas takes (palette letters or RGB). Each returns {(x, y): colour} in a 20 x 28 cell, art px, facing right, lit from
the top-left.
"""
import json
import os

LAYOUT = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "armor_layout.json"), encoding="utf-8"))
TALL = (7, 8, 9, 14, 15, 16)                                   # the frames a step lifts the body in

STAND = {"21": "waist", "22": "thigh", "23": "knee", "24": "shin", "25": "boot", "26": "sole"}
STRIDE = {"20": "waist", "21": "thigh", "22": "thigh", "23": "knee", "24": "shin", "25": "boot", "26": "sole"}      # a frame a row taller
LIFT1 = {"20": "waist", "21": "thigh", "22": "knee", "23": "shin", "24": "boot", "25": "sole"}                      # a foot a pixel off the ground
LIFT2 = {"20": "waist", "21": "thigh", "22": "knee", "23": "boot", "24": "sole"}                                    # and two

# x 4 to 19 of each row: # the outline, 123 the near leg from its lit back to its dark front, ab the far one, | the line between them
LEGS = {
    0: (21, ("...#123|b#......",
             "...#123|b#......",
             "..#1223|b#......",
             "..#1223|b#......",
             "..#12233|b#.....",
             "..#########....."), STAND, STAND),
    5: (20, ("..##............",
             ".#aab12233#.....",
             "#aab|#.#123#....",
             "#aab#...#1233#..",
             "#ab#....#1223#..",
             "#abb#...#123#...",
             ".####....###...."), {"20": "waist", **STAND}, {"20": "waist", **STAND}),
    6: (21, ("...#12233#......",
             "....#123#.......",
             "...#1223#.......",
             "...#1223#.......",
             "...#12233#......",
             "...#######......"), STAND, STAND),
    7: (20, ("...#123|b#......",
             "...#123|b#......",
             "...#122|b#......",
             "..#1223|ab#.....",
             ".#1223|####.....",
             ".#12233#........",
             ".#######........"), STRIDE, LIFT2),
    8: (20, ("...#123|b#......",
             "...#123|b#......",
             "...#122|b#......",
             "..#123|abb#.....",
             ".#123||abbb#....",
             ".#1223######....",
             "..#####........."), STRIDE, LIFT1),
    9: (20, ("...#123|b#......",
             "...#123|b#......",
             "...#12|ab#......",
             "..#123|abb#.....",
             ".#123||abb#.....",
             ".#1223|abbb#....",
             "..##########...."), STRIDE, STRIDE),
    10: (21, ("...#12|b#.......",
              "...#12|b#.......",
              "..#123|bb#......",
              ".#1223|ab#......",
              ".#1223|abb#.....",
              ".##########....."), STAND, STAND),
    13: (21, ("...#a|123#......",
              "...#a|123#......",
              "..#ab|123#......",
              "..#a|12233#.....",
              "..#a|12233#.....",
              "..########......"), STAND, STAND),
    14: (20, ("...#a123#.......",
              "...#a|123#......",
              "...#a|1223#.....",
              "..#ab|12233#....",
              ".#ab||12233#....",
              ".#abb######.....",
              ".#####.........."), LIFT1, STRIDE),
    15: (20, ("...#a1223#......",
              "...#a|123#......",
              "...#a|123#......",
              "..#ab|1233#.....",
              ".#ab||12233#....",
              ".#abb#######....",
              "..#####........."), LIFT1, STRIDE),
    16: (20, ("...#a123#.......",
              "...#a|123#......",
              "...#a|123#......",
              "..#ab|123#......",
              ".#ab||1223#.....",
              ".#abb|12233#....",
              "..##########...."), STRIDE, STRIDE),
    17: (21, ("...#a|123#......",
              "...#a|123#......",
              "..#a|1223#......",
              ".#ab|12233#.....",
              ".#ab|122233#....",
              ".###########...."), STAND, STAND),
    18: (21, ("...#a|123#......",
              "...#a|123#......",
              "..#a|1223#......",
              ".#a|122233#.....",
              ".#ab|122233#....",
              ".###########...."), STAND, STAND),
    19: (21, ("...#a|123#......",
              "...#a|123#......",
              "..#a|1223#......",
              "..#a|1223#......",
              "..#a|12233#.....",
              "..#########....."), STAND, STAND),
}
for _f, _same in ((1, 0), (2, 0), (3, 0), (4, 0), (11, 0), (12, 6)):
    LEGS[_f] = LEGS[_same]


def leg_parts(frame):
    """{(x, y): (near leg?, part, tone)}: tone 0 the edge, 1 lit, 2 between, 3 dark."""
    top, rows, near, far = LEGS[frame]
    out = {}
    for j, row in enumerate(rows):
        y = str(top + j)
        for i, ch in enumerate(row):
            if ch == ".":
                continue
            if ch in "123":
                out[(i + 4, top + j)] = (True, near[y], int(ch))
            elif ch in "ab":
                out[(i + 4, top + j)] = (False, far[y], 1 if ch == "a" else 3)
            elif ch == "|":
                out[(i + 4, top + j)] = (True, near.get(y) or far[y], 0)
            else:                                              # an outline: the edge of the leg next to it, a sole under the one above it
                inner = [(abs(k - i), c) for k, c in enumerate(row) if c in "123ab"]
                if inner:
                    side = min(inner)[1] in "123"
                    if min(inner)[0] > 1 and j:                # a lifted foot's sole beside the other leg
                        above = [c for c in rows[j - 1][max(0, i - 1):i + 2] if c in "123ab"]
                        side = above[0] in "123" if above else side
                else:
                    above = [(abs(k - i), c) for k, c in enumerate(rows[j - 1]) if c in "123ab"] if j else []
                    side = not above or min(above)[1] in "123"
                part = (near if side else far).get(y)
                out[(i + 4, top + j)] = (side, part or "sole", 0)
    return out


WAIST_X = 7                                                    # where the waist's row begins, in every frame but the jump


def legs(frame, paint):
    out = {}
    parts = leg_parts(frame)
    for q, (near, part, tone) in parts.items():
        if part == "waist":
            row = [x for (x, y), v in parts.items() if y == q[1]]
            belt = paint["waist"]
            i = q[0] - WAIST_X if frame != 5 else round((q[0] - min(row)) * 6 / max(1, max(row) - min(row)))
            c = belt[0] if q[0] == min(row) else belt[-1] if q[0] == max(row) else belt[max(1, min(5, i))]
            if c is not None:
                out[q] = c
            continue
        n, f = paint[part]
        c = n[tone] if near else f[0 if tone == 0 else 1 if tone == 1 else 2]
        if c is not None:
            out[q] = c
    return out


def heels(frame):
    """Where a spur sits: behind the heel of the near leg and of the far one, [(x, y, near)]; the far one's only while its heel shows."""
    out = []
    parts = leg_parts(frame)
    for near in (False, True):
        boot = [q for q, (n, part, tone) in parts.items() if part == "boot" and n == near and tone]
        if boot:
            y = max(y for _, y in boot)
            x = min(x for x, yy in boot if yy == y) - 2
            if (x, y) not in parts:
                out.append((x, y, near))
            elif (x + 1, y) in parts and near:                # over the line between the legs
                out.append((x + 1, y, near))
    return out


def onto(canvas, cells):
    """The cells on a canvas of palette letters."""
    for (x, y), c in cells.items():
        canvas.set(x, y, c)
    return canvas


# ---- arms --------------------------------------------------------------------------------------------------------------------------------------------------

# the front arm in the walk: down the sleeve, round the elbow, the forearm in front of the belly; one drawing that swings with its cell (x0 of row 15).
# U sleeve, E elbow, F forearm, C its cuff, H hand; 1 lit, 2 between, 3 dark; ## the edge
WALK_ARM = (("U0", "U1", "U2", "U3", "U0"),                    # row 15
            ("U0", "U1", "U2", "F0", "C1", "H0"),
            ("U0", "U2", "E1", "F1", "C2", "H1", "H0"),
            ("E0", "E1", "E3", "F3", "C3", "H2", "H0"),
            (None, "E0", "F0", "F0", "F0", "H0"))
WALK_TOP = {3: ((6, 12, "U0"), (5, 13, "U0"), (6, 13, "U1"), (4, 14, "U0"), (5, 14, "U1"), (6, 14, "U2"), (7, 14, "U0")),
            4: ((6, 12, "U0"), (5, 13, "U0"), (6, 13, "U1"), (3, 14, "U0"), (4, 14, "U1"), (5, 14, "U2"), (6, 14, "U0")),
            5: ((6, 12, "U0"), (5, 13, "U0"), (6, 13, "U1"), (7, 13, "U0"), (4, 14, "U0"), (5, 14, "U1"), (6, 14, "U2"), (7, 14, "U0")),
            6: ((6, 12, "U0"), (7, 12, "U0"), (5, 13, "U0"), (6, 13, "U1"), (7, 13, "U0"), (5, 14, "U0"), (6, 14, "U1"), (7, 14, "U2"), (8, 14, "U0"))}
WALK_X = {3: 3, 4: 2, 5: 4, 6: 5}
# the far one: its hand and a little forearm in front of the chest
FAR_WALK = {3: ("14 0", "15 00", "16 F1H1H0", "17 F1H1H0", "18 F3H3H0", "19 00"),
            4: ("15 000", "16 F1F1H1H0", "17 F1F1H1H0", "18 F3F3H3H0", "19 000"),
            5: ("15 0", "16 H1H0", "17 H1H0", "18 H3H0", "19 0"),
            6: ("14 0", "15 0", "16 0", "17 H3H0", "18 H3H0", "19 0")}
PIVOT = {"front": (6.0, 13.5), "back": (14.0, 13.5)}
PART = {"U": "sleeve", "E": "elbow", "F": "fore", "C": "cuff", "H": "hand"}
SHARES = (0.46, 0.60, 0.74)                                    # along a straight arm: where the elbow, the forearm and the hand begin


def arm_parts(col, row):
    """{(x, y): (part, tone)} of an arm cell of the body sheet (vanilla's composite layout: front arm rows 0-1, back arm 2-3, turned arms 7 and 8)."""
    front = col == 7 or (col <= 6 and row <= 1)
    out = {}
    if row == 1 and col in WALK_X:
        for x, y, code in WALK_TOP[col]:
            out[(x, y)] = PART[code[0]], int(code[1])
        for j, line in enumerate(WALK_ARM):
            for i, code in enumerate(line):
                if code:
                    out[(WALK_X[col] + i, 15 + j)] = PART[code[0]], int(code[1])
        return out
    if row == 3 and col in FAR_WALK:
        for line in FAR_WALK[col]:
            y, codes = line.split(" ")
            cells = [("H", 0)] * len(codes) if set(codes) == {"0"} else [(codes[i], int(codes[i + 1])) for i in range(0, len(codes), 2)]
            for i, (part, tone) in enumerate(cells):
                out[(14 + i, int(y))] = PART[part], tone
        return out
    # a straight arm: from the shoulder to the hand, its parts by how far along they are, lit from the top-left
    mask = LAYOUT["body_cells"].get("%d,%d" % (col, row))
    pts = [(x, y) for y, line in enumerate(mask or ()) for x, ch in enumerate(line) if ch == "#"]
    if not pts:
        return out
    px, py = PIVOT["front" if front else "back"]
    far = max(pts, key=lambda q: (q[0] + 0.5 - px) ** 2 + (q[1] + 0.5 - py) ** 2)
    ends = [q for q in pts if (q[0] - far[0]) ** 2 + (q[1] - far[1]) ** 2 <= 6]
    ex, ey = sum(x + 0.5 for x, _ in ends) / len(ends) - px, sum(y + 0.5 for _, y in ends) / len(ends) - py
    n = (ex * ex + ey * ey) ** 0.5 or 1.0
    ex, ey = ex / n, ey / n
    along = {q: (q[0] + 0.5 - px) * ex + (q[1] + 0.5 - py) * ey for q in pts}
    reach = max(along.values())
    here = set(pts)
    nx, ny = (ey, -ex) if ey - ex < 0 else (-ey, ex)           # across it, towards the light (up and left)
    for q in pts:
        x, y = q
        t = along[q] / reach
        part = "sleeve" if t < SHARES[0] else "elbow" if t < SHARES[1] else "cuff" if t < SHARES[2] else "hand"
        if not front and part in ("sleeve", "elbow") and len(pts) < 13:
            part = "cuff" if t > 0.35 else part                # the few pixels of the far arm that show
        if any(p not in here for p in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))):
            out[q] = part, 0
        else:
            across = (x + 0.5 - px) * nx + (y + 0.5 - py) * ny
            out[q] = part, across
    inner = [v for _, v in out.values() if not isinstance(v, int)]
    if inner:
        lo, hi = min(inner), max(inner)
        for q, (part, v) in list(out.items()):
            if not isinstance(v, int):
                same = sorted(a for p2, a in out.values() if p2 == part and not isinstance(a, int))
                s = (v - lo) / (hi - lo) if hi - lo > 0.6 else 0.5
                out[q] = part, 1 if s > 0.62 else 2 if s > 0.25 or not same else 3
    return out


def arm(col, row, paint):
    front = col == 7 or (col <= 6 and row <= 1)
    out = {}
    for q, (part, tone) in arm_parts(col, row).items():
        if part == "cuff" and part not in paint:
            part = "fore"                                      # an armor's forearm is one piece; a robe's ends in a cuff
        ramp = paint[part] if front or "far" + part not in paint else paint["far" + part]
        if ramp is not None and ramp[tone] is not None:
            out[q] = ramp[tone]
    return out


# ---- robes -------------------------------------------------------------------------------------------------------------------------------------------------

# each frame's edges, row by row from its top (20 in the frames a step lifts, else 21) to row 26: as wide in every step, the hem's front lifted where a foot is
SKIRT = {
    0: ((6, 14), (6, 14), (5, 14), (5, 14), (4, 15), (4, 15)),
    6: ((6, 14), (6, 14), (5, 14), (5, 14), (4, 14), (4, 14)),
    7: ((6, 14), (6, 14), (6, 14), (5, 15), (4, 15), (4, 15), (4, 12)),
    8: ((6, 14), (6, 14), (6, 14), (5, 15), (4, 15), (4, 15), (5, 13)),
    9: ((6, 14), (6, 14), (6, 14), (5, 15), (4, 15), (4, 15), (4, 15)),
    10: ((6, 14), (6, 14), (5, 14), (5, 14), (4, 15), (4, 15)),
    12: ((6, 14), (6, 14), (5, 14), (5, 14), (4, 14), (4, 14)),
    13: ((6, 14), (6, 14), (5, 14), (5, 15), (4, 15), (4, 14)),
    14: ((6, 13), (6, 14), (6, 14), (5, 15), (4, 15), (4, 15), (4, 11)),
    15: ((6, 14), (6, 14), (6, 14), (5, 15), (4, 15), (4, 15), (5, 12)),
    16: ((6, 13), (6, 14), (6, 14), (5, 14), (4, 15), (4, 15), (4, 15)),
    17: ((6, 14), (6, 14), (5, 14), (4, 15), (4, 15), (4, 15)),
    18: ((6, 14), (6, 14), (5, 14), (5, 14), (4, 15), (4, 15)),
    5: ((6, 13), (5, 14), (4, 15), (3, 17), (3, 17), (3, 17), (4, 16)),
}
for _f, _same in ((1, 0), (2, 0), (3, 0), (4, 0), (11, 0), (19, 0)):
    SKIRT[_f] = SKIRT[_same]
FOLD = {5: -2, 7: -1, 8: -1, 9: -1, 10: -1, 14: 1, 15: 1, 16: 1}              # how far the fold over the near leg swings at the hem
TRIM = {5: 2, 7: 1, 8: 1, 9: 1, 13: 1, 14: 1, 15: 1, 16: 1, 17: 1}            # and the front's edge


def skirt_parts(frame, crease=9, trim=11):
    """{(x, y): code}: "#" the outline, "1" lit to "4" the crease, "v" the trim down the front, "h" the hem ("H" where the light meets it)."""
    spans = SKIRT[frame]
    top = 27 - len(spans)
    solid = {(x, top + j) for j, (l, r) in enumerate(spans) for x in range(l, r + 1)}
    if frame == 5:                                             # a jump: the hem lifts between the legs
        solid -= {(9, 26), (10, 26), (11, 26), (10, 25)}
    out = {}
    n = len(spans) - 1
    for (x, y) in solid:
        j = y - top
        l, r = spans[j]
        share = j / n                                          # it swings at the hem, never at the waist
        c = crease + round(FOLD.get(frame, 0) * share)
        t = trim + round(TRIM.get(frame, 0) * share)
        below, end = (x, y + 1) not in solid, x in (l, r) or (x - 1, y) not in solid or (x + 1, y) not in solid
        if below or end:
            out[(x, y)] = "#"
        elif (x, y + 2) not in solid:
            out[(x, y)] = "H" if x < c else "h"
        elif x == t:
            out[(x, y)] = "v"
        elif x == c:
            out[(x, y)] = "4"
        elif x < c:                                            # a round fold over the leg next to us: its light a pixel in from the edge
            out[(x, y)] = "2" if x == l + 1 else "1" if x == l + 2 else "2" if x < c - 1 or c - l < 5 else "3"
        elif x < t:
            out[(x, y)] = "1" if x == c + 1 else "2"           # the next one begins
        else:
            out[(x, y)] = "3" if x == t + 1 else "2" if x < r - 1 else "3"
    return out


def skirt(frame, paint, **k):
    out = {}
    for q, code in skirt_parts(frame, **k).items():
        if paint.get(code) is not None:
            out[q] = paint[code]
    return out


def check():
    """Every pixel of the wearer's skin covered in every frame, and nothing of the legs outside the template."""
    for f in range(20):
        mask = {(x, y) for y, row in enumerate(LAYOUT["legs"][f]) for x, ch in enumerate(row) if ch == "#"}
        got = set(leg_parts(f))
        assert got == mask, ("legs", f, "missing", sorted(mask - got), "extra", sorted(got - mask))
        bare = mask - set(skirt_parts(f))
        assert not bare or f == 5, ("skirt", f, sorted(bare))
    for key, rows in LAYOUT["body_cells"].items():
        col, row = (int(v) for v in key.split(","))
        if col < 2:
            continue
        mask = {(x, y) for y, line in enumerate(rows) for x, ch in enumerate(line) if ch == "#"}
        got = set(arm_parts(col, row))
        assert got == mask, ("arm", key, "missing", sorted(mask - got), "extra", sorted(got - mask))


if __name__ == "__main__":
    check()
    print("every frame covers the template")
