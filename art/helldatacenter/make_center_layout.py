"""The Hellish Data Center's map (0.98.0, user, 2026-12-30: "add a new area called "Hellish data center" to the right of hell biome. its suposed to be a hellish
facility of the cog cultists powered by the energy of a fundamental stone were they researched a way to use fel infernal energy to "ascend" into mechanical beings. ...
focus on ambience and level design"). Run from the repo root:

    python -P art/helldatacenter/make_center_layout.py [--preview FILE]

Writes Content/HellDataCenter/Generation/CenterLayout.cs: one character a tile (the legend is in that file) and one a 2 x 2 cell for the walls. The generator only has to copy
it into the world, so what is drawn here is what stands there. It always faces left: the Underworld's right end is behind it.

How it is meant to be walked, from the lava in:
    1  the causeway: an ash bank, a broken bridge over the lava, the front with the cult's sigil on it, and the gate, sealed until the Golem falls
    2  the intake hall: a nave with an ascended one's idol in it; over its door the gate's own loft (a locker)
    3  the lift shaft: every level opens onto it. Up: the operating theatre and the pod gallery, where people were made into machines, joined at their far end too
    4  the stacks: forty tiles of servers in three tiers over a trench, and the fire of the works to be seen down there
       over them the cable loft, low and full of cables; under them the works: pumps, fans and a river of lava; and across the shaft the reservoir (a locker on its island)
    5  three ways on: straight through the choir (a chapel, with an organ of steam pipes that sang to the stone); over it, from the loft, the archive of minds, and a drop at
       its end; under it, from the works, a duct
    6  the core: the stone in its ring, and room round it for what the user will put there
A line of fel light runs in the floors from the core back to the gate: whoever follows it finds the stone.
"""
import argparse
import math
import os

W, H = 284, 142
g = [[" "] * W for _ in range(H)]                    # blocks, liquid, things; ' ' outside: the ground as it is
w = [[" "] * (W // 2) for _ in range(H // 2)]        # walls, a 2 x 2 cell; ' ' none


def noise(x, s=0):
    """Smooth, 0..1, a hill every 7 columns or so."""
    def h(n):
        n = (n * 374761393 + s * 668265263) & 0xFFFFFFFF
        n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0
    i, f = math.floor(x / 5), (x / 5) % 1
    f = f * f * (3 - 2 * f)
    return (h(i) * (1 - f) + h(i + 1) * f) * 0.7 + h(x * 7 + 3) * 0.3


def box(x0, y0, x1, y1, ch, wall=None):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            g[y][x] = ch
    if wall:
        walls(x0, y0, x1, y1, wall)


def walls(x0, y0, x1, y1, wall):
    for y in range(y0 // 2, y1 // 2 + 1):
        for x in range(x0 // 2, x1 // 2 + 1):
            w[y][x] = wall


def room(x0, y0, x1, y1, wall):
    box(x0, y0, x1, y1, ".", wall)


def vault(x0, y0, x1, y1, drop, wall, sharp=2.0):
    """A room under a pointed vault: its crown at y0, its springing `drop` lower at both sides."""
    mid = (x0 + x1) / 2
    for x in range(x0, x1 + 1):
        u = abs(x - mid) / ((x1 - x0 + 1) / 2)
        top = y0 + round(drop * u ** sharp)
        for y in range(top, y1 + 1):
            g[y][x] = "."
    walls(x0, y0, x1, y1, wall)


def walk(x0, x1, y):
    """A catwalk: one row a player stands on and drops through."""
    for x in range(x0, x1 + 1):
        if g[y][x] in ".~o":
            g[y][x] = "="


def lava(x0, y0, x1, y1):
    box(x0, y0, x1, y1, "~")


def face(x0, y0, x1, y1, ch):
    """Another block where a block is: B cult brass, G grating over fire, C a line of fel light, P plating (outside, where there is no room round it)."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if g[y][x] in "#BGCP":
                g[y][x] = ch


def line(*points):
    """A line of fel light along straight runs; where it crosses the open it is simply not there."""
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        assert xa == xb or ya == yb, (xa, ya, xb, yb)
        for y in range(min(ya, yb), max(ya, yb) + 1):
            for x in range(min(xa, xb), max(xa, xb) + 1):
                if g[y][x] in "#BGP":
                    g[y][x] = "C"


def corbel(x, y0, wide=2, tall=2):
    """A rib that comes down from the ceiling at row y0, stepped."""
    for k in range(tall):
        for x1 in range(x - (1 if k == 0 else 0), x + wide + (1 if k == 0 else 0)):
            if g[y0 + k][x1] == ".":
                g[y0 + k][x1] = "#"


def bays(x0, y0, wide, many, drop):
    """A ceiling of pointed bays, one after the other: each springs `drop` rows under its crown."""
    for n in range(many):
        a = x0 + n * wide
        for x in range(a, a + wide):
            u = abs(x + 0.5 - (a + wide / 2)) / (wide / 2)
            for y in range(y0, y0 + round(drop * u ** 2.4)):
                if g[y][x] == ".":
                    g[y][x] = "#"


def window(x0, y0, x1, y1, ch="w"):
    """A pointed window: whole wall cells, its head one cell narrower to each side. w: the Underworld behind it; u: stained glass with light in it."""
    assert x0 % 2 == 0 and x1 % 2 == 1 and y0 % 2 == 0 and y1 % 2 == 1, (x0, y0, x1, y1)
    walls(x0, y0, x1, y1, ch)
    a, b = x0 // 2, x1 // 2
    if b - a >= 2:
        old = w[y0 // 2][a - 1]
        w[y0 // 2][a] = w[y0 // 2][b] = old


F = 82                                                  # the ground floor: the first row of it
LAKE = 95                                               # the lava before the front: about as high as the Underworld's own stands

# ---- the building's own ground: everything from the front on is made whole, its shell where a room is near -----------------------------------
box(52, 0, W - 1, H - 1, "#")

# ---- 1: the bank, the lava, the causeway, the front -----------------------------------------------------------------------------------------------
for x in range(0, 52):
    roof = 21 + round(5 * noise(x, 1)) - (2 if x > 40 else 0)
    bank = F + round(max(0.0, (15 - x) * 1.05) + 2 * noise(x, 2) - 1) if x < 19 else 134 + round(3 * noise(x, 3))
    edge = 2 + round(4 * noise(x + 40, 4))
    for y in range(H):
        if y <= roof:
            g[y][x] = "A" if x > 3 else " "              # the Underworld's own ceiling, made whole so the chains hang from something
        elif y >= bank:
            g[y][x] = "A"
        elif x < edge and (y < 40 or y > bank - 3) and noise(y, 5) > 0.45:
            pass                                         # a ragged end, whatever stands there
        else:
            g[y][x] = "~" if y >= LAKE else "o"
for x0, x1 in ((21, 23), (37, 39)):                     # the piers
    box(x0, F + 2, x1, 136, "P")
    box(x0 - 1, F + 2, x1 + 1, F + 2, "P")
box(16, F, 51, F + 1, "P")
box(28, F, 33, F + 1, "o")                              # and what is left where it broke
g[F][28] = g[F][33] = "P"
walk(29, 32, F)
face(16, F, 51, F, "B")
for x0, top in ((30, 54), (34, 40), (42, 28)):          # the front's own wall behind the causeway, in three steps with a spire on each
    walls(x0, top, 51, LAKE, "a")
walls(32, 48, 33, 53, "a"), walls(36, 32, 37, 39, "a"), walls(46, 22, 47, 27, "a")
for x0, y0, y1 in ((44, 62, 73), (48, 62, 73), (32, 62, 71), (38, 62, 73)):
    window(x0, y0, x0 + 1, y1, "u")

# ---- the gate tower: the gate, its loft ----------------------------------------------------------------------------------------------------------------
room(52, 69, 69, 81, "a")
GATE = (57, 69, 62, 81)
box(GATE[0], GATE[1], GATE[2], GATE[3], "x")
room(56, 54, 67, 63, "p")

# ---- 2: the intake hall ------------------------------------------------------------------------------------------------------------------------------------
vault(70, 55, 109, 81, 11, "a", 2.2)
room(68, 57, 72, 63, "p")
walk(73, 80, 64), walk(76, 82, 70)
room(110, 74, 111, 81, "p")

# ---- 3: the shaft; the pod gallery and the operating theatre -------------------------------------------------------------------------------------------------
room(112, 14, 123, 127, "s")
room(66, 34, 109, 49, "p")
room(62, 14, 109, 29, "p")
room(62, 30, 69, 49, "p")
walk(62, 69, 30), walk(62, 65, 36), walk(66, 69, 42)
room(110, 43, 111, 49, "p"), room(110, 23, 111, 29, "p")
walk(70, 82, 21), walk(97, 109, 21)                      # the theatre's gallery, for those who came to watch
for x in (75, 81, 87, 93, 99, 105):
    corbel(x, 34)
room(124, 15, 141, 19, "p")                              # the watch's loft, off the shaft's top
for k, y in enumerate((22, 30, 37, 44, 50, 57, 63, 69, 76, 82, 89, 96, 103, 110, 117)):
    walk(112, 118, y) if k % 2 == 0 else walk(117, 123, y)
for y in (30, 50, 82, 110):                             # the landings at the doors run right across
    walk(112, 123, y)

# ---- 4: the stacks; the cable loft; the works; the reservoir --------------------------------------------------------------------------------------------------
room(128, 40, 177, 81, "r")
for y in (54, 68):                                       # two tiers on both sides, a bridge between them
    box(128, y, 145, y + 1, "#"), box(160, y, 177, y + 1, "#")
walk(146, 159, 68)
walk(146, 150, 54), walk(156, 159, 54)
for y0, y1 in ((47, 53), (61, 67), (75, 81)):
    room(124, y0, 127, y1, "p")
room(128, 26, 177, 35, "p")
room(124, 29, 127, 35, "p")
room(178, 29, 181, 35, "p")

room(128, 92, 199, 117, "h")                             # the works
for x in range(128, 200):                                # its roof: broken rock over the ducts
    top = 91 + round(4 * noise(x, 7) * (0.0 if 144 <= x <= 161 else 1.0))
    for y in range(90, 97):
        g[y][x] = "." if y >= top else "#"
walls(128, 90, 199, 97, "h")
box(146, F, 159, 95, ".", "h")                          # the trench: open down to it
walk(146, 159, F)
lava(134, 118, 193, 126)
walls(134, 118, 193, 126, "h")
for x0, x1, top in ((143, 145, 114), (157, 160, 112), (173, 176, 113), (186, 188, 115)):      # what still stands in the river
    box(x0, top, x1, 126, "#")
walk(146, 156, 114), walk(161, 172, 113)
walk(135, 145, 104), walk(163, 180, 103), walk(184, 197, 106)
room(200, 101, 206, 107, "h")                            # the duct
box(194, 118, 199, 118, "#")

room(74, 92, 109, 121, "h")                              # the reservoir
for x in range(74, 110):
    top = 91 + round(4 * noise(x, 9))
    for y in range(90, 97):
        g[y][x] = "." if y >= top else "#"
walls(74, 90, 109, 97, "h")
room(110, 104, 111, 109, "h")
box(102, 110, 109, 126, "#")
lava(74, 116, 101, 126)
walls(74, 116, 101, 126, "h")
box(82, 113, 90, 126, "#")
walk(94, 101, 110), walk(76, 81, 107), walk(86, 97, 102)
room(124, 104, 127, 109, "h")
box(128, 110, 133, 117, "#")

# ---- 5: the choir; the archive ---------------------------------------------------------------------------------------------------------------------------------
vault(182, 50, 203, 81, 9, "a", 1.8)
room(178, 74, 181, 81, "a")
room(204, 73, 207, 81, "a")
room(182, 22, 275, 43, "p")
walk(188, 222, 34), walk(230, 256, 34), walk(183, 187, 39), walk(258, 262, 39)
box(182, 36, 185, 43, "#")
room(178, 29, 185, 35, "p")
bays(186, 22, 22, 3, 5), bays(252, 22, 24, 1, 5)
for x in (140, 151, 162):
    corbel(x, 26)

# ---- 6: the core ---------------------------------------------------------------------------------------------------------------------------------------------------
vault(208, 49, 275, 107, 12, "a", 3.0)
box(264, 44, 273, 60, ".", "a")                          # the drop from the archive
walk(264, 273, 44), walk(264, 269, 57), walk(268, 273, 66)
box(208, F, 215, F + 1, "#"), box(268, F, 275, F + 1, "#")
lava(208, 108, 217, 115), lava(266, 108, 275, 115)
walls(208, 108, 217, 115, "a"), walls(266, 108, 275, 115, "a")
walk(208, 213, 107)                                      # over the first lava, from the duct
for x0, x1, y in ((231, 252, 107), (233, 250, 106), (235, 248, 105), (238, 245, 104)):
    box(x0, y, x1, y, "#")
STONE = (240, 104)                                       # its left column and the row it stands on
RING = (241, 101, 12)                                    # the ring round it: its middle (between two columns) and its radius, tiles
walk(216, 221, 98), walk(262, 267, 98)
walk(212, 226, 91), walk(257, 271, 91)
walk(224, 234, 80), walk(249, 259, 80)
walk(236, 247, 71)

# ---- windows onto the Underworld ---------------------------------------------------------------------------------------------------------------------------------
for x in (76, 82, 94, 100):
    window(x, 64, x + 3, 75)
window(186, 60, 187, 71), window(198, 60, 199, 71)
for x in (212, 218, 224, 254, 260):
    window(x, 58, x + 5 if x in (218, 260) else x + 3, 77)
window(270, 62, 273, 77)
for x in (190, 200, 210, 236, 246):
    window(x, 26, x + 3, 31)

# the walls go on a cell into what is round them: a wall's last row shows its edge, and that belongs behind the floor
bare = [(x, y) for y in range(H // 2) for x in range(26, W // 2) if w[y][x] == " "]
grown = {}
for x, y in bare:
    for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1)):
        if 26 <= x + dx < W // 2 and 0 <= y + dy < H // 2 and w[y + dy][x + dx] != " ":
            grown[(x, y)] = "a" if w[y + dy][x + dx] in "wu" else w[y + dy][x + dx]
            break
for (x, y), ch in grown.items():
    w[y][x] = ch

# ---- trims --------------------------------------------------------------------------------------------------------------------------------------------------------
face(52, 67, 69, 68, "B"), face(52, F, 69, F, "B")
for x0, x1, y in ((74, 80, F), (99, 105, F), (128, 143, 54), (162, 177, 54), (128, 143, 68), (162, 177, 68), (130, 141, F), (164, 175, F), (219, 229, 108), (254, 264, 108), (187, 198, F)):
    face(x0, y, x1, y, "G")
for x0, y0, x1, y1 in ((144, 54, 145, 55), (160, 54, 161, 55), (144, 68, 145, 69), (160, 68, 161, 69), (144, F, 145, F + 2), (160, F, 161, F + 2), (208, F, 215, F), (268, F, 275, F), (218, 108, 218, 110),
                       (265, 108, 265, 110), (231, 107, 252, 107), (233, 106, 250, 106), (235, 105, 248, 105), (238, 104, 245, 104), (86, F, 93, F), (102, 110, 109, 110), (82, 113, 90, 113), (128, 110, 133, 110)):
    face(x0, y0, x1, y1, "B")
for x0, x1, y0, y1 in ((110, 111, 72, 73), (110, 111, 41, 42), (110, 111, 21, 22), (124, 127, 45, 46), (124, 127, 59, 60), (124, 127, 73, 74), (124, 127, 27, 28), (178, 181, 27, 28), (178, 181, 72, 73),
                       (204, 207, 71, 72), (110, 111, 102, 103), (124, 127, 102, 103), (200, 206, 99, 100), (68, 71, 55, 56)):
    face(x0, y0, x1, y1, "B")                            # over every door
box(86, 81, 93, 81, "B")                                 # the idol's step

# ---- the line of fel light: from the stone back to the gate --------------------------------------------------------------------------------------------------------
line((241, 105), (241, 110), (207, 110)), line((241, 110), (277, 110)), line((207, 116), (207, F + 2)), line((276, 116), (276, 46), (274, 46)), line((263, 46), (186, 46))
line((207, F + 2), (178, F + 2)), line((178, F + 2), (178, 38), (127, 38)), line((178, F + 4), (162, F + 4)), line((143, F + 4), (125, F + 4)), line((125, 128), (125, 13), (110, 13)), line((110, 128), (110, 13))
line((110, F + 3), (54, F + 3), (54, 84)), line((52, 66), (70, 66)), line((54, 66), (54, 40)), line((110, 51), (62, 51)), line((110, 31), (70, 31))

# ---- things: by their left foot, or (hanging, or on the wall) by their left head -------------------------------------------------------------------------------------
SIZE = {"r": (3, 7), "t": (5, 6), "c": (4, 3), "p": (4, 7), "O": (8, 6), "m": (5, 5), "k": (2, 2), "F": (8, 8), "l": (1, 2), "e": (1, 2), "I": (6, 9), "b": (2, 7), "M": (14, 14), "s": (3, 2), "T": (2, 3), "y": (3, 9),
        "h": (6, 7), "V": (7, 4), "d": (2, 3), "w": (4, 2), "g": (3, 6), "q": (2, 2), "v": (2, 1), "i": (1, 1), "j": (1, 1)}
HANG, FREE = "lebgij", "sFM"                               # hang from what is over them; are on the wall; the rest stand
taken, count = set(), {}


faults, placed = [], []                                    # what doesn't fit; (thing, x, y, its kind)
RACK_KINDS = (0, 1, 2, 0, 0, 2, 1, 0, 2, 0, 3, 0, 1, 0, 2, 0, 0, 2, 1, 0, 3, 0)
KINDS = {"r": lambda n, x, y: RACK_KINDS[n % len(RACK_KINDS)], "t": lambda n, x, y: n % 2, "c": lambda n, x, y: n % 2, "p": lambda n, x, y: (0, 1, 2, 3, 1, 2)[n % 6], "O": lambda n, x, y: n % 2,
         "m": lambda n, x, y: 1 if n % 4 == 2 else 0, "k": lambda n, x, y: (x * 7 + y) % 4, "b": lambda n, x, y: n % 2, "g": lambda n, x, y: n % 2, "q": lambda n, x, y: n,
         "s": lambda n, x, y: {(88, 58): 0, (78, 18): 1, (178, 75): 2, (102, 18): 3}[(x, y)],                      # intake, ascension, silence, fire
         "T": lambda n, x, y: {(83, 81): 0, (107, 49): 1, (187, 43): 2, (161, 81): 3, (144, 103): 4, (192, 81): 5, (269, 81): 6}[(x, y)]}      # the logs, in the order they were written


def things(ch, *places):
    a, b = SIZE[ch]
    for x, y in places:
        top = ch in HANG or ch in FREE
        cells = [(x + i, y + j if top else y - j) for i in range(a) for j in range(b)]
        if ch in "ble" and any(g[y - 1][x + i] in "#BGCP" for i in range(a)):
            for i in range(a):                               # under an uneven ceiling: a stone more where there is a gap over it
                for up in range(1, 4):
                    if g[y - up][x + i] != ".":
                        break
                    g[y - up][x + i] = "#"
        blocked = [(c, g[c[1]][c[0]]) for c in cells if g[c[1]][c[0]] not in ".o" or c in taken]
        if ch == "g":
            held = g[y - 1][x + 1] == "i"
        elif ch in FREE:
            held = True
        else:
            held = all(g[y - 1 if ch in HANG else y + 1][x + i] in "#BGCPA=" for i in range(a))
        if blocked or not held:
            faults.append((ch, x, y, "in its way: %s" % blocked[:3] if blocked else "nothing holds it"))
            continue
        taken.update(cells)
        g[y][x] = ch
        placed.append((ch, x, y, KINDS[ch](count.get(ch, 0), x, y) if ch in KINDS else 0))
        count[ch] = count.get(ch, 0) + 1


def ceiling(x, y=0):
    """The first open row under what is over it."""
    while g[y][x] not in ".o":
        y += 1
    return y


def strand(ch, x, y1, y0=0):
    """A chain (i) or a cable (j) from the ceiling down to row y1."""
    for y in range(ceiling(x, y0), y1 + 1):
        if g[y][x] not in ".o" or (x, y) in taken:
            break
        g[y][x] = ch
        taken.add((x, y))


def low(x, n=1, y0=0):
    """The first row that is open over all of `n` columns, from row y0 (in the ground over that room): where something hangs from an uneven ceiling."""
    return max(ceiling(x + k, y0) for k in range(n))


# the causeway
strand("i", 26, 40), strand("i", 35, 34), things("y", (17, 81), (40, 81)), things("g", (25, 41), (34, 35)), things("k", (47, 81))
things("e", (53, 69), (55, 69), (64, 69), (67, 69))
# the gate's loft
things("t", (57, 63)), things("q", (64, 63)), things("l", (62, 54))
# the intake hall
things("I", (87, 80)), things("c", (74, 81), (101, 81)), things("T", (83, 81)), things("s", (88, 58)), things("k", (95, 81), (107, 81), (97, 81))
things("l", (77, 71), (104, low(104, 1, 52))), things("b", (83, low(83, 2, 52)), (95, low(95, 2, 52)))
# the pod gallery
things("p", (72, 49), (78, 49), (84, 49), (90, 49), (96, 49), (102, 49)), things("T", (107, 49)), things("l", (78, 34), (84, 34), (90, 34), (96, 34), (102, 34), (66, 43))
# the operating theatre
things("O", (74, 29), (88, 29)), things("V", (98, 29)), things("c", (83, 29)), things("k", (71, 29), (106, 29)), things("s", (78, 18), (102, 18)), things("e", (77, 14), (92, 14), (104, 14), (66, 14), (64, 31), (73, 22), (105, 22)), things("b", (85, 14), (94, 14))
# the shaft
things("e", (114, 23), (121, 31), (114, 38), (121, 45), (114, 51), (121, 58), (114, 64), (121, 70), (114, 77), (121, 83), (114, 90), (121, 97), (114, 104), (121, 111), (114, 118))
# the stacks
things("r", *[(x, y) for y in (53, 67) for x in (129, 133, 137, 141, 162, 166, 170, 174)], *[(x, 81) for x in (131, 135, 139, 164, 168, 172)])
things("T", (161, 81)), things("k", (175, 81), (143, 81))
things("l", *[(x, 40) for x in (131, 139, 147, 153, 158, 166, 174)], *[(x, y) for y in (56, 70) for x in (132, 140, 165, 173)])
# the cable loft
things("t", (134, 35), (156, 35)), things("k", (129, 35), (148, 35), (175, 35)), things("q", (168, 35)), things("e", (144, 26), (155, 26), (167, 26))
# the watch's loft
things("q", (138, 19)), things("e", (131, 15)), things("k", (135, 19))
# the works
things("F", (136, 95), (164, 95), (184, 96)), things("h", (128, 109), (194, 117)), things("e", (140, 105), (171, 104), (190, 107), (126, 104), (203, 101)), things("T", (144, 103)), things("k", (177, 102), (172, 102)), things("y", (157, 111), (173, 112)), things("k", (143, 113), (187, 114))
# the reservoir
things("h", (103, 109)), things("F", (76, 96)), things("q", (85, 112)), things("e", (92, 103), (79, 108), (98, 111)), things("k", (87, 112))
# the choir
things("M", (186, 60)), things("s", (178, 75)), things("w", (184, 81), (198, 81)), things("d", (189, 81), (195, 81)), things("T", (192, 81)), things("l", (184, low(184, 1, 46)), (201, low(201, 1, 46)))
# the archive
things("m", *[(x, 43) for x in (190, 197, 204, 211, 218, 233, 240, 247)], *[(x, 33) for x in (194, 204, 214, 234, 244)])
things("t", (225, 43)), things("T", (187, 43)), things("q", (260, 43)), things("l", *[(x, low(x)) for x in (189, 197, 212, 219, 233, 241, 256, 270)], *[(x, 35) for x in (195, 208, 217, 236, 250)])
# the core
things("l", *[(x, low(x, 1, 46)) for x in (213, 222, 235, 248, 258)]), things("b", (216, low(216, 2, 46)), (230, low(230, 2, 46)), (252, low(252, 2, 46)), (261, low(261, 2, 46)))
things("d", (209, 81), (272, 81)), things("q", (274, 81)), things("T", (269, 81)), things("y", (222, 107), (259, 107)), things("c", (225, 107), (254, 107))


# chains and cables, over everything that is already there
for x, y1 in ((149, 53), (151, 63), (152, 58), (154, 61), (157, 53)):
    strand("j", x, y1, 38)                               # the stacks' own, down the middle
for x, n in ((131, 3), (137, 5), (142, 2), (146, 4), (147, 6), (153, 4), (158, 3), (160, 5), (164, 2), (169, 4), (173, 3), (174, 6), (176, 2)):
    strand("j", x, ceiling(x, 24) + n - 1, 24)
for x, n in ((70, 3), (72, 5), (81, 2), (83, 4), (90, 3), (97, 5), (99, 2), (108, 4)):
    strand("j", x, 14 + n - 1, 14)
for x, n in ((78, 4), (84, 7), (95, 3), (101, 6)):
    strand("i", x, ceiling(x, 88) + n - 1, 88)
for x, n in ((133, 5), (150, 9), (153, 6), (156, 11), (161, 5), (176, 4), (192, 7)):
    strand("i" if x % 2 else "j", x, ceiling(x, 88) + n - 1, 88)
for x, n in ((219, 10), (225, 14), (236, 8), (247, 9), (256, 13), (263, 6)):
    strand("j", x, ceiling(x, 46) + n - 1, 46)
for x, y1 in ((113, 21), (122, 28), (113, 36), (122, 43), (113, 49), (122, 56), (113, 62), (122, 68)):
    strand("i", x, y1, y1 - 5)


def strands():
    """The pieces of every chain (0 and 1 by turns, 2: a hook, where nothing hangs from it) and cable (3 and 4, its end 5 or 6)."""
    for y in range(H):
        for x in range(W):
            if g[y][x] in "ij":
                below = g[y + 1][x]
                chain = g[y][x] == "i"
                last = below != g[y][x] and not (chain and g[y + 1][x - 1] == "g")
                placed.append((g[y][x], x, y, (2 if last else y % 2) if chain else (5 + x % 2 if last else 3 + y % 2)))


strands()


def render(path, scale=5):
    from PIL import Image
    col = {"#": (70, 66, 78), "A": (72, 56, 60), "P": (84, 80, 94), "B": (190, 140, 50), "G": (214, 96, 30), "C": (90, 230, 60), "=": (150, 160, 170), "~": (240, 110, 20), "x": (120, 255, 60),
           "r": (60, 130, 90), "t": (90, 150, 200), "c": (120, 160, 240), "p": (120, 250, 160), "O": (220, 120, 160), "m": (170, 240, 170), "k": (150, 110, 70), "F": (130, 130, 150), "l": (140, 255, 90),
           "e": (255, 180, 60), "I": (250, 220, 120), "b": (180, 40, 50), "M": (230, 200, 110), "s": (240, 230, 90), "T": (200, 255, 200), "y": (160, 200, 255), "h": (200, 130, 70), "V": (170, 150, 120),
           "d": (255, 230, 160), "w": (120, 80, 50), "g": (140, 140, 140), "q": (255, 120, 220), "v": (220, 220, 220), "i": (160, 160, 160), "j": (90, 160, 90)}
    wall = {"p": (36, 32, 44), "r": (24, 40, 38), "a": (44, 30, 44), "s": (28, 26, 36), "h": (48, 28, 24), "w": (120, 50, 24), "u": (60, 150, 60), " ": (16, 6, 6)}
    im = Image.new("RGB", (W * scale, H * scale))
    for y in range(H):
        for x in range(W):
            ch = g[y][x]
            c = (30, 22, 24) if ch == " " else col.get(ch) if ch not in SIZE else None
            im.paste(c or wall[w[y // 2][x // 2]], (x * scale, y * scale, x * scale + scale, y * scale + scale))
    for y in range(H):
        for x in range(W):
            if g[y][x] in SIZE:
                a, b = SIZE[g[y][x]]
                y0 = y if g[y][x] in HANG or g[y][x] in FREE else y - b + 1
                im.paste(col[g[y][x]], (x * scale + 1, y0 * scale + 1, (x + a) * scale - 1, (y0 + b) * scale - 1))
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    cx, cy, r = RING
    d.ellipse(((cx + 1 - r) * scale, (cy + 0.5 - r) * scale, (cx + 1 + r) * scale, (cy + 0.5 + r) * scale), outline=(255, 220, 120), width=3)
    d.rectangle((STONE[0] * scale, (STONE[1] - 6) * scale, (STONE[0] + 4) * scale, STONE[1] * scale - 1), fill=(90, 190, 255))
    im.save(path)


CS = """using Microsoft.Xna.Framework;

namespace Cogpunk.Content.HellDataCenter.Generation
{
	/// <summary>
	/// The Hellish Data Center's map, written by art/helldatacenter/make_center_layout.py (change it there): <see cref="Width"/> x <see cref="Height"/> tiles, its gate to the left, always.
	/// <para><see cref="Rows"/>, a character a tile: a space the ground as it is, <c>A</c> ash; <c>#</c> plating near a room, ash elsewhere; <c>P</c> plating, <c>B</c> cult brass, <c>G</c> grating over
	/// fire, <c>C</c> the line of fel light; <c>.</c> air, <c>o</c> the open Underworld before it, <c>=</c> a catwalk, <c>~</c> lava; <c>x</c> the gate's opening; and things by their left foot, or
	/// (hanging, or on the wall) by their left head: <c>r</c> servers, <c>t</c> tape machine, <c>c</c> console, <c>p</c> pod, <c>O</c> operating rig, <c>m</c> shelf of minds, <c>k</c> crates, <c>F</c>
	/// fan, <c>l</c> fel lantern, <c>e</c> ember lamp, <c>I</c> idol, <c>b</c> banner, <c>M</c> organ, <c>s</c> sign, <c>T</c> log, <c>y</c> Tesla coil, <c>h</c> pump, <c>V</c> conveyor, <c>d</c>
	/// candles, <c>w</c> pew, <c>g</c> cage, <c>q</c> locker, <c>i</c> chain, <c>j</c> cable (<see cref="Things"/> has each with its kind). <see cref="Walls"/>, a character a 2 x 2 cell: <c>p</c> panels, <c>r</c> racks, <c>a</c> the cult's
	/// masonry, <c>s</c> the shaft's, <c>h</c> scorched brick, <c>w</c> a window onto the Underworld, <c>u</c> stained glass; a space none.</para>
	/// </summary>
	public static class CenterLayout
	{
		public const int Width = %d, Height = %d;
		/// <summary>The gate's opening: columns, rows (both ends in it).</summary>
		public const int GateLeft = %d, GateRight = %d, GateTop = %d, GateBottom = %d;
		/// <summary>The building's front: what is left of it is the open Underworld.</summary>
		public const int Front = %d;
		/// <summary>The core: its hall inside its plating, the row of its floor; the stone's left column and the row it stands on; the ring round it: the column on whose left edge its middle lies, its row, its
		/// radius (tiles).</summary>
		public const int CoreLeft = %d, CoreRight = %d, CoreTop = %d, CoreFloor = %d, StoneX = %d, StoneFloor = %d, RingX = %d, RingY = %d, RingRadius = %d;
		/// <summary>The sigil over the causeway, on the front: its left column and top row (12 x 12 tiles).</summary>
		public const int SigilX = %d, SigilY = %d;
		/// <summary>The lava before the front, and the causeway's floor.</summary>
		public const int LakeTop = %d, Ground = %d;

		public static readonly string[] Rows = {
%s
		};

		public static readonly string[] Walls = {
%s
		};

		/// <summary>A thing by its place in the map, as <see cref="Rows"/> has it, and which of its kinds it is.</summary>
		public readonly record struct Thing(char What, short X, short Y, byte Kind);

		public static readonly Thing[] Things = {
%s
		};

		/// <summary>The Tesla coils among them, by their left foot; and the highest locker's kind.</summary>
		public static readonly Point[] Coils = { %s };
		public const int TopLocker = %d;
	}
}
"""
OUT = "Content/HellDataCenter/Generation/CenterLayout.cs"
SIGIL = (36, 45)


def write():
    rows = "\n".join('\t\t\t"%s",' % "".join(r) for r in g)
    cells = "\n".join('\t\t\t"%s",' % "".join(r) for r in w)
    cast = [", ".join("new('%s', %d, %d, %d)" % t for t in placed[k:k + 8]) for k in range(0, len(placed), 8)]
    cast = "\n".join("\t\t\t%s," % c for c in cast)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(CS % (W, H, GATE[0], GATE[2], GATE[1], GATE[3], 52, 208, 275, 49, 108, STONE[0], STONE[1], RING[0] + 1, RING[1], RING[2], SIGIL[0], SIGIL[1], LAKE, F, rows, cells, cast,
                      ", ".join("new(%d, %d)" % (x, y) for c, x, y, _ in placed if c == "y"), min((y, k) for c, _, y, k in placed if c == "q")[1]))
    print("wrote", OUT)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    if a.preview:
        render(a.preview)
    for f in faults:
        print("FAULT", *f)
    if faults:
        raise SystemExit(1)
    if not a.preview:
        write()
    print(W, H, {ch: sum(r.count(ch) for r in g) for ch in "#ABGCP.=~xo"}, count)
