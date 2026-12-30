"""Source for what else stands and hangs in the Hellish Data Center (D4, 0.98.0). Run from the repo root:

    python -P art/helldatacenter/make_center_props_art.py [--preview FILE] [--only NAME,...]

    AscensionPodTile   4x7 x4  what the cult calls ascending, in four steps: an arm of brass, half of the body, all of it, and one that broke. 6 frames
    OperatingRigTile   8x6 x2  a table under three arms at work on someone, and one between two. 8 frames
    MindShelfTile      5x5 x2  jars of minds on two boards, and a shelf with one gone and one broken. 4 frames
    AscendedIdolTile   6x9     the first of them, in brass, a cog for a halo
    SteamOrganTile     14x14   the organ of steam pipes they sang to the stone with. 4 frames
    CultBannerTile     2x7 x2  the sigil on red cloth, a verse in cogs on black. 4 frames
    CandleStandTile    2x3     three candles that burn green. 4 frames
    CultPewTile        4x2     a bench
    HangingCageTile    3x6 x2  empty, and one who was not worth the brass
    HellCrateTile      2x2 x4  a crate, a drum of cable, a barrel that leaks, spare limbs
    HellSignTile       3x2 x4  intake, ascension, silence, fire
    FelLanternTile, EmberLampTile  1x2, hanging
    HellStrandTile     1x1     chain (3 links), cable and its end (2)
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centerkit import Art, CHAR, COPPER, CORTEX, CRIM, EMBER, FELL, GILT, IVORY, K, NAGA, OAK, STEEL, beam, cage_shadow, disc, edge, flame, gear, noise, plate, post, rope, sag  # noqa: E402
from make_center_machines_art import BRAIN, BRAIN_KEY, fluid, main  # noqa: E402

SKIN = [(76, 40, 22), (110, 60, 30), (165, 113, 76), (194, 142, 98), (222, 180, 132)]


def person(a, x0, y0, made, asleep=True):
    """Someone upright in the fluid, 14 wide and 32 tall, seen from the front; `made` 0..3: how much of them is brass."""
    def c(brass, i):
        return GILT[(1, 3, 5, 7, 8)[i]] if brass else SKIN[i]
    parts = (                                                              # (name, brass from step, boxes x0, y0, x1, y1)
        ("head", 3, ((5, 1, 9, 7), (4, 2, 10, 5))), ("neck", 2, ((6, 8, 8, 9),)), ("chest", 2, ((3, 10, 11, 17), (4, 18, 10, 19))), ("left arm", 1, ((1, 11, 2, 19), (0, 20, 1, 24))),
        ("right arm", 3, ((12, 11, 13, 19), (12, 20, 13, 24))), ("hips", 2, ((4, 20, 10, 21),)), ("left leg", 2, ((4, 22, 6, 31),)), ("right leg", 3, ((8, 22, 10, 31),)))
    for name, step, boxes in parts:
        brass = made >= step
        for bx0, by0, bx1, by1 in boxes:
            for y in range(by0, by1 + 1):
                for x in range(bx0, bx1 + 1):
                    u = (x - bx0) / max(1, bx1 - bx0)
                    i = 3 if u < 0.34 else 2 if u < 0.75 else 1
                    if brass and (y - by0) % 5 == 4 and "arm" in name + "leg":
                        i = max(0, i - 2)                                  # its joints
                    a.set(x0 + x, y0 + y, c(brass, i))
    if made >= 3:
        for x in (5, 9):
            a.set(x0 + x, y0 + 4, FELL[7], True)
        for x in (6, 7, 8):
            a.set(x0 + x, y0 + 6, K)
    else:
        for x in (5, 8):
            a.set(x0 + x, y0 + 4, SKIN[0]), a.set(x0 + x + 1, y0 + 4, SKIN[0] if asleep else IVORY[5])
        for x in range(4, 11):
            a.set(x0 + x, y0 + 1, OAK[1] if x % 2 else OAK[0])
        a.set(x0 + 7, y0 + 6, SKIN[1])
    if made < 2:                                                           # a cloth round the hips
        for y in range(19, 25):
            for x in range(4, 11):
                if y < 22 or x != 7:
                    a.set(x0 + x, y0 + y, CRIM[1 if (x + y // 2) % 3 else 0] if y > 19 else CRIM[2])
    if made >= 2:                                                          # what beats in it now
        for y in range(12, 16):
            for x in range(5, 9):
                a.set(x0 + x, y0 + y, K)
        for x, y, i in ((6, 13, 7), (7, 13, 6), (6, 14, 6), (7, 14, 4)):
            a.set(x0 + x, y0 + y, FELL[i], True)
    elif made == 1:
        for y in range(11, 19):
            a.set(x0 + 3, y0 + y, CRIM[2 if y % 3 else 1])                 # where the arm goes in


def pod(kind, frame):
    a = Art(32, 56)
    broken = kind == 3
    for y in range(7, 48):                                                 # the glass: a tall bell
        half = 12.5 * min(1.0, math.sqrt(max(0.0, 1 - ((15 - y) / 8.6) ** 2)) if y < 15 else 1.0)
        for x in range(32):
            d = abs(x + 0.5 - 16)
            if d <= half:
                if broken:
                    a.set(x, y, K if (x * 3 + y) % 11 else STEEL[1])
                else:
                    u = d / half + 0.08 * math.sin(y * 0.5 + kind)
                    a.set(x, y, FELL[3 if u < 0.30 else 2 if u < 0.68 else 1], True)
    if not broken:
        person(a, 9, 12 + (1 if frame in (2, 3, 4) else 0), kind + 1)
        for k in range(5):
            x = 5 + (k * 9 + kind * 4) % 22
            y = 46 - (k * 8 + frame * 38 // 6 + kind * 3) % 38
            if (x, y) in a.lit and abs(x + 0.5 - 16) < 11:
                a.set(x, y, FELL[7], True), a.set(x + 1, y, FELL[5], True), a.set(x, y + 1, FELL[5], True)
        for y in range(13, 45):
            if y % 13 not in (0, 1, 2):
                a.set(5, y, FELL[6], True)
            if 16 < y < 26:
                a.set(26, y, FELL[5], True)
        rope(a, [(16, 7), (15, 10), (16, 13)], NAGA, 1, 2)
    else:                                                                  # shards still in its frame, brass fingers over the sill, the fluid on the floor
        for x in range(3, 29):
            top = 9 + (2, 7, 11, 6, 3, 1, 4, 9, 13, 8, 4, 2, 5, 8, 3, 1, 3, 7, 10, 6, 2, 4, 9, 12, 6, 3)[x - 3]
            low = 47 - (13, 9, 6, 3, 5, 8, 4, 2, 1, 1, 3, 5, 2, 1, 2, 4, 7, 5, 3, 2, 5, 9, 12, 14, 15, 16)[x - 3]
            for y in range(8, 48):
                if (x, y) in a.px and (y <= top or y >= low):
                    a.set(x, y, FELL[3] if y in (top, low) else FELL[1], y in (top, low))
        a.rows(18, 36, ("..kk....", ".kYyk...", ".kyhyk..", "..khyyk.", "...khyyk", "....khyk", "...kyhhk", "..kykykk", "..kykyk.", "...k.k.."), {"k": GILT[0], "h": GILT[3], "y": GILT[5], "Y": GILT[7]})
        for x in range(1, 31):
            if noise(x // 2, 5, 1) > 0.25:
                a.set(x, 55, FELL[4 if x % 5 else 6], True)
    for y in range(12, 48):                                                # its ribs
        a.set(2, y, NAGA[5]), a.set(3, y, NAGA[3]), a.set(28, y, NAGA[3]), a.set(29, y, NAGA[1])
    for y0, y1 in ((0, 7), (47, 54)):
        beam_cap(a, y0, y1)
    if not broken:
        for x, on in ((9, 0), (13, 1), (17, 2), (21, 3)):
            lit = (frame + on) % 3 != 0
            a.set(x, 51, (FELL[6] if lit else FELL[2]) if on != 3 else (EMBER[2] if lit else EMBER[1]), True)
    edge(a)
    return a


def beam_cap(a, y0, y1):
    """A pod's cap or foot: a stepped drum of iron with a brass band."""
    for y in range(y0, y1 + 1):
        inset = max(0, 6 - y * 2) if y0 == 0 else 0
        for x in range(inset, 32 - inset):
            u = (x - inset) / max(1, 31 - 2 * inset)
            i = 5 if 0.12 < u < 0.38 else 4 if u < 0.62 else 3 if u < 0.85 else 2
            if y == y0:
                i = min(6, i + 1)
            if y == y1:
                i = max(0, i - 2)
            a.set(x, y, NAGA[i] if y not in (y1 - 2, y1 - 1) or y0 else GILT[min(9, i + (1 if y == y1 - 2 else -1))])
    if y0:
        for x in range(0, 32):
            u = x / 31
            a.set(x, y0 + 1, GILT[7 if 0.12 < u < 0.4 else 5 if u < 0.7 else 3]), a.set(x, y0 + 2, GILT[4 if u < 0.5 else 2])


def arm(a, base, elbow, hand, tool, frame, spark):
    """One of the rig's arms: two rods on brass joints, and what is at its end."""
    rope(a, [base, elbow], STEEL, 6, 2), rope(a, [elbow, hand], STEEL, 5, 2)
    for x, y in (base, elbow):
        disc(a, x + 0.5, y + 0.5, 1.7, GILT, 3, 8)
    x, y = round(hand[0]), round(hand[1])
    if tool == "drill":
        for k, w in enumerate((2, 2, 1, 1, 0)):
            for i in range(-w, w + 1):
                a.set(x + i, y + k, STEEL[7 if (i + k + frame) % 3 == 0 else 4])
    elif tool == "claw":
        for i, j in ((-2, 1), (-3, 2), (-3, 3), (-2, 4), (2, 1), (3, 2), (3, 3), (2, 4), (-1, 0), (0, 0), (1, 0)):
            a.set(x + i, y + j, GILT[6 if i < 0 else 4])
    else:
        a.rect(x - 1, y, x + 1, y + 2, COPPER[3])
        a.set(x, y + 3, FELL[7], True)
        if spark:
            for i, j, c in ((0, 4, 7), (-1, 5, 6), (1, 5, 6), (-3, 4, 5), (3, 6, 6), (-2, 7, 5), (2, 3, 5), (4, 4, 4)):
                a.set(x + i, y + j, FELL[c], True)


def rig(kind, frame):
    a = Art(64, 48)
    t = frame / 8 * math.tau
    for x0 in (3, 58):                                                     # the gantry
        post(a, x0, 5, x0 + 2, 47, NAGA, 1, 5)
        a.rect(x0 - 2, 45, x0 + 4, 47, NAGA[3])
    beam(a, 1, 2, 62, 6, NAGA, 1, 6)
    for x in range(2, 62, 6):
        a.set(x, 4, GILT[6]), a.set(x + 1, 4, GILT[3])
    for x in range(26, 39):                                                # its lamps
        a.set(x, 7, NAGA[4]), a.set(x, 8, NAGA[2])
        if x % 4 != 1:
            a.set(x, 9, GILT[9], True), a.set(x, 10, GILT[8], True)
    for y in range(37, 48):                                                # the table: a post with a wheel, a slab
        a.set(31, y, STEEL[5]), a.set(32, y, STEEL[4]), a.set(33, y, STEEL[2]), a.set(30, y, STEEL[3])
    gear(a, 32, 42, 3.6, 8, GILT, 1, 7, hole=0.2, tooth=1.2, turn=frame * 45 / 8)
    a.rect(24, 46, 40, 47, NAGA[4])
    beam(a, 8, 33, 55, 36, STEEL, 1, 7)
    for x in (12, 26, 40, 52):
        a.set(x, 34, K), a.set(x, 35, K)
    if kind == 0:                                                          # someone on it, head to the left: legs of brass already, the chest open
        for x in range(12, 18):                                            # the head, in a brace
            for y in range(27, 33):
                if (x, y) not in ((12, 27), (17, 27), (12, 32)):
                    a.set(x, y, SKIN[3 if y < 29 else 2 if y < 31 else 1])
        for y in range(27, 33):
            a.set(12, y, OAK[1])
        a.set(15, 29, SKIN[0]), a.set(17, 30, SKIN[1])
        a.set(14, 26, GILT[7]), a.set(15, 26, GILT[6]), a.set(16, 26, GILT[4])
        for x in range(18, 34):
            for y in range(27 + (1 if x < 20 or x > 31 else 0), 33):
                a.set(x, y, SKIN[3 if y < 29 else 2 if y < 31 else 1])
        for x in range(21, 30):                                            # what is in there now
            a.set(x, 27, GILT[6 if x < 25 else 4]), a.set(x, 28, K), a.set(x, 29, K), a.set(x, 30, GILT[2])
        beat = frame % 4 in (0, 1)
        for x, y, i in ((24, 28, 7), (25, 28, 6), (26, 28, 5), (24, 29, 5), (25, 29, 6), (26, 29, 4)):
            a.set(x, y, FELL[i if beat else max(2, i - 2)], True)
        for x in range(20, 31):                                            # an arm along the side
            a.set(x, 31, SKIN[2]), a.set(x, 32, SKIN[1])
        a.set(31, 31, SKIN[3]), a.set(31, 32, SKIN[2])
        for x in range(34, 55):                                            # the legs
            for y in range(28, 33):
                a.set(x, y, GILT[(7, 5, 4, 3, 2)[y - 28]] if x not in (35, 44, 45, 52) else GILT[(3, 2, 2, 1, 1)[y - 28]])
        for y in range(25, 33):
            a.set(54, y, GILT[5 if y < 29 else 3]), a.set(55, y, GILT[3])
        rope(a, [(29, 29), (35, 38), (46, 40), (57, 34)], FELL, 2, 1)
        dip = math.sin(t)
        arm(a, (18, 7), (13 + dip, 14), (20 + 2 * dip, 18 + 2 * dip), "claw", frame, False)
        arm(a, (32, 9), (38 - dip, 14 + dip), (30 + dip, 20 + 2 * abs(math.sin(t / 2 * 2))), "drill", frame, False)
        arm(a, (46, 7), (53, 13 + dip), (44 - 2 * dip, 20), "torch", frame, frame in (1, 2, 5))
    else:                                                                  # between two: straps, tools, what is left over
        for x in (16, 28, 44):
            rope(a, [(x, 33), (x - 2, 38), (x + 1, 41)], CRIM, 2)
        a.rows(38, 28, ("...kkkkk....", "..kYyyyhkkk.", ".kyyhhhhyyhk", "kYyhkkkkkkk.", "kyhk........"), {"k": GILT[0], "Y": GILT[7], "y": GILT[5], "h": GILT[3]})
        a.rows(12, 30, (".kkkk..", "kSssddk", "kkkkkkk"), {"k": K, "S": STEEL[8], "s": STEEL[6], "d": STEEL[3]})
        for x, y in ((22, 32), (23, 32), (24, 32), (34, 32), (35, 32), (36, 32), (30, 32)):
            a.set(x, y, CRIM[1])
        for base, elbow, hand, tool in (((18, 7), (13, 11), (17, 16), "claw"), ((32, 9), (37, 13), (33, 16), "drill"), ((46, 7), (51, 11), (47, 15), "torch")):
            arm(a, base, elbow, hand, tool, 0, False)
    edge(a)
    return a


def jar(a, x0, y0, frame, seed, state=0):
    """A mind in its jar, 11 x 15; state 1: empty and dark, 2: broken."""
    if state == 0:
        fluid(a, x0 + 1, y0 + 2, x0 + 9, y0 + 12, (frame * 2 + seed) % 6, seed)
        small = ("..kkkkk.", ".kdecbdk", "kdcbdecd", "kcbdcbdc", "kbdcbbck", ".kkbckk.", "...ka...")
        a.rows(x0 + 1 + seed % 2, y0 + 4 + (1 if (frame + seed) % 4 in (1, 2) else 0), small, BRAIN_KEY)
        a.set(x0 + 2, y0 + 4, FELL[6], True), a.set(x0 + 2, y0 + 5, FELL[5], True), a.set(x0 + 2, y0 + 8, FELL[5], True)
    else:
        for y in range(y0 + 2, y0 + 13):
            for x in range(x0 + 1, x0 + 10):
                gone = state == 2 and y < y0 + 4 + (x * 5 + seed) % 7
                if not gone:
                    a.set(x, y, STEEL[2] if x in (x0 + 1, x0 + 2) else STEEL[1] if (x + y) % 7 else STEEL[2])
        if state == 2:
            for x in range(x0 + 1, x0 + 10):
                a.set(x, y0 + 12, FELL[3 if x % 3 else 5], True)
    for x in range(x0, x0 + 11):
        u = (x - x0) / 10
        i = 7 if 0.1 < u < 0.4 else 5 if u < 0.7 else 3
        a.set(x, y0 + 13, GILT[i]), a.set(x, y0 + 14, GILT[max(1, i - 3)])
        if state < 2 and 0 < x - x0 < 10:
            a.set(x, y0, GILT[max(1, i - 1)]), a.set(x, y0 + 1, GILT[max(1, i - 3)])
    a.set(x0 + 4, y0 + 13, IVORY[4]), a.set(x0 + 5, y0 + 13, IVORY[4]), a.set(x0 + 6, y0 + 13, IVORY[3])


def shelf(kind, frame):
    a = Art(40, 40)
    a.rect(2, 3, 37, 38, NAGA[0])
    for y in range(3, 38):
        for x in range(3, 37):
            if noise(x // 3, y, 4) > 0.8:
                a.set(x, y, NAGA[1])
    for x0, hi in ((0, 5), (37, 3)):
        post(a, x0, 2, x0 + 2, 39, NAGA, 1, hi)
        for y in (3, 20, 37):
            a.set(x0, y, GILT[6]), a.set(x0 + 1, y, GILT[5]), a.set(x0 + 2, y, GILT[2])
    for y in (0, 1, 2):
        for x in range(1 if y else 3, 39 if y else 37):
            a.set(x, y, NAGA[(5, 4, 2)[y]])
    for x in (12, 20, 28):
        a.set(x, 0, GILT[7]), a.set(x, 1, GILT[4])
    states = ((0, 0, 0), (0, 0, 0)) if kind == 0 else ((0, 1, 0), (2, 0, 0))
    for row, y0 in enumerate((4, 22)):
        for n in range(3):
            jar(a, 4 + n * 11, y0, frame, row * 3 + n + kind * 2, states[row][n])
        for x in range(3, 37):
            a.set(x, y0 + 15, NAGA[5 if x % 9 else 3]), a.set(x, y0 + 16, NAGA[2])
    edge(a)
    return a


def idol():
    """One who ascended: a robed figure of brass, arms open, a small sun of fel light over each palm, a cog behind the head, on a stepped plinth."""
    a = Art(48, 72)
    gear(a, 24, 17, 14.6, 16, GILT, 1, 6, hole=0.72, tooth=2.0)
    for k in range(8):                                                      # rays between the halo and the head
        t = math.radians(k * 45 + 22.5)
        rope(a, [(24 + 6.5 * math.cos(t) - 0.5, 17 + 6.5 * math.sin(t) - 0.5), (24 + 10.5 * math.cos(t) - 0.5, 17 + 10.5 * math.sin(t) - 0.5)], GILT, 3)
    for y in range(24, 61):                                                  # the robe: shoulders, waist, hem, in folds
        v = (y - 24) / 36
        half = 8.0 - 2.6 * math.sin(min(1, v * 2.3) * math.pi / 2) + 9.5 * max(0.0, v - 0.28) ** 1.25
        for x in range(math.floor(24 - half), math.ceil(24 + half)):
            u = (x + 0.5 - 24) / half
            fold = math.sin((u * 2.9 + 0.55 * math.sin(v * 3)) * math.pi)
            i = 4.4 - 2.2 * u + (1.5 * fold if v > 0.22 else 0.4 * fold)
            a.set(x, y, GILT[max(1, min(8, round(i)))])
    for s in (-1, 1):                                                        # the arms: a sleeve, a forearm of rods, an open hand
        for k in range(15):
            u = k / 14
            x, y = 24 + s * (7 + 9 * u), 28 + 7 * math.sin(u * 2.4)
            w = 2.6 + 1.8 * u if u < 0.72 else 1.3
            for j in range(math.floor(y - w), math.ceil(y + w) + 1):
                for i in (0, 1):
                    a.set(math.floor(x) + i * s, j, GILT[max(1, min(8, round((6 if s < 0 else 5) - 3.2 * (j - y + w) / (2 * w) - (1.5 if u > 0.72 and k % 2 else 0))))])
        hx = 24 + s * 17
        for i, j, c in ((-2, 33, 7), (-1, 33, 7), (0, 33, 6), (1, 33, 5), (2, 33, 4), (-2, 32, 7), (2, 32, 5), (-1, 34, 4), (0, 34, 4), (1, 34, 3)):
            a.set(hx + i, j, GILT[c])
        for i, j, c in ((0, 27, 5), (-1, 28, 6), (0, 28, 7), (1, 28, 5), (-1, 29, 5), (0, 29, 7), (1, 29, 4), (0, 30, 4), (-2, 28, 3), (2, 28, 3), (0, 26, 3)):
            a.set(hx + i, j, FELL[c], True)
    for y in range(9, 26):                                                    # the head in its hood
        v = (y - 9) / 16
        half = 5.6 * math.sin(math.pi * min(1, 0.22 + v * 0.62)) + 0.4
        for x in range(math.floor(24 - half), math.ceil(24 + half)):
            u = (x + 0.5 - 24) / half
            a.set(x, y, GILT[max(1, min(9, round(6.2 - 2.6 * u - 2.2 * (v - 0.2))))])
    for y in range(13, 22):
        w = 3 if y < 20 else 2
        for x in range(24 - w, 24 + w):
            a.set(x, y, GILT[(3, 2, 2, 1)[min(3, (y - 13) // 3)]])
    for x, c in ((22, 7), (25, 6)):
        a.set(x, 16, FELL[c], True), a.set(x, 17, FELL[4], True)
    for y in (19, 21):
        for x in range(22, 26):
            a.set(x, y, GILT[0])
    gear(a, 24, 33.5, 3.2, 8, GILT, 3, 9, hole=0.36, tooth=1.2)
    a.set(23, 33, FELL[7], True), a.set(24, 33, FELL[6], True), a.set(23, 34, FELL[5], True), a.set(24, 34, FELL[4], True)
    for x0, x1, y0, y1, m in ((9, 38, 60, 63, 4), (6, 41, 64, 67, 3), (3, 44, 68, 71, 2)):
        plate(a, x0, y0, x1, y1, NAGA, m)
    for x in range(10, 38, 4):
        a.set(x, 66, GILT[5]), a.set(x + 1, 66, GILT[3])
    edge(a)
    return a


def organ(frame):
    """Five towers of steam pipes in an iron case, a rose of cogs over them, the keys below; the light in the pipes' mouths climbs from one to the next."""
    a = Art(112, 112)
    plate(a, 4, 72, 107, 111, NAGA, 2)                                          # the case
    a.rect(6, 74, 105, 109, NAGA[1])
    for x in range(2, 110):
        for y, i in ((70, 5), (71, 4), (72, 2)):
            a.set(x, y, NAGA[i])
        a.set(x, 73, GILT[6 if x < 56 else 4])
        for y, i in ((109, 4), (110, 3), (111, 2)):
            a.set(x, y, NAGA[i])
    for x0 in (4, 25, 46, 64, 85, 105):                                          # its posts
        post(a, x0, 74, x0 + 2, 108, NAGA, 1, 5)
        a.set(x0, 90, GILT[6]), a.set(x0 + 1, 90, GILT[5]), a.set(x0 + 2, 90, GILT[2])
    towers = ((5, 5, 40, -1), (27, 4, 28, 0), (45, 5, 12, 1), (68, 4, 28, 0), (86, 5, 40, -1))       # left, pipes, top of the tallest, which way they fall
    count = 0
    for tx, n, top, way in towers:
        wide = n * 4 + (2 if n == 5 else 0)
        for k in range(n):
            x0 = tx + 1 + k * 4
            mid = abs(k - (n - 1) / 2)
            y0 = top + round(mid * 5) + (abs(way) * (k if tx < 56 else n - 1 - k) * 0)
            for y in range(y0, 70):
                for i in range(4):
                    s = (6, 8, 5, 2)[i]
                    a.set(x0 + i, y, (GILT if (k + n) % 2 else COPPER)[min(s, 8) if (k + n) % 2 else (3, 4, 2, 1)[i]])
            for i in range(4):
                a.set(x0 + i, y0, GILT[(7, 9, 6, 3)[i]]), a.set(x0 + i, y0 + 1, K)
            lit = (count - frame * 2) % 8
            for y in range(60, 65):                                               # its mouth
                for i in (1, 2):
                    a.set(x0 + i, y, FELL[7 if lit in (0, 1) and y < 63 else 6 if lit < 2 else 4 if lit < 4 else 2], True)
            a.set(x0 + 1, 59, GILT[3]), a.set(x0 + 2, 59, GILT[2])
            count += 1
        for x in range(tx - 1, tx + wide + 1):                                    # the band that holds them, and a pointed gable's foot
            a.set(x, 52, NAGA[5 if x % 6 else 6]), a.set(x, 53, NAGA[3]), a.set(x, 54, NAGA[1])
    gear(a, 56, 12, 9.0, 14, GILT, 1, 8, hole=0.30, tooth=1.8, spokes=7, turn=frame * 360 / 14 / 4)
    a.ell(56, 12, 2.4, 2.4, lambda u, v: (FELL[7 if u + v < 0 else 5], True))
    for x0, y0 in ((15, 30), (93, 30)):
        gear(a, x0 + 1.5, y0, 5.0, 10, GILT, 1, 7, hole=0.4, tooth=1.4, turn=-frame * 9)
    for s in (-1, 1):                                                            # iron arches from tower to tower
        rope(a, [(56 + s * 11, 22), (56 + s * 18, 24), (56 + s * 26, 28), (56 + s * 34, 34), (56 + s * 41, 38)], NAGA, 4, 2)
    a.rect(38, 80, 73, 96, NAGA[0])                                               # the keys: three rows, a music stand, stops to both sides
    for r in range(3):
        y = 86 + r * 4
        for x in range(40 - r, 72 + r):
            a.set(x, y, IVORY[5 if x % 2 else 3]), a.set(x, y + 1, IVORY[3 if x % 2 else 2] if x % 7 != 3 else K), a.set(x, y + 2, NAGA[4]), a.set(x, y + 3, NAGA[1])
    plate(a, 46, 77, 65, 84, OAK, 2)
    for y in (79, 81):
        for x in range(49, 63):
            if noise(x, y, 3) > 0.35:
                a.set(x, y, IVORY[4])
    for s, x0 in ((0, 29), (1, 76)):
        for r in range(3):
            for n in range(2):
                a.set(x0 + n * 4, 81 + r * 5, IVORY[5]), a.set(x0 + 1 + n * 4, 81 + r * 5, IVORY[4]), a.set(x0 + n * 4, 82 + r * 5, IVORY[2]), a.set(x0 + 1 + n * 4, 82 + r * 5, IVORY[1])
    for x0 in (9, 89):                                                             # the bellows' windows, fire behind them
        for y in range(80, 104):
            for x in range(x0, x0 + 13):
                in_ = y > 80 + abs(x - x0 - 6) * 0.8
                if in_:
                    n = noise(x + frame * 3, y - frame * 2, 6)
                    a.set(x, y, (EMBER[2] if n > 0.55 and y > 92 else EMBER[1] if n > 0.25 or y > 98 else CRIM[1]) if x % 4 != 1 else K, x % 4 != 1)
    rope(a, [(56, 97), (56, 108)], NAGA, 4, 2)
    for x in range(44, 68):
        a.set(x, 103, OAK[4 if x < 56 else 3]), a.set(x, 104, OAK[2]), a.set(x, 105, OAK[1])
    for x in (46, 47, 64, 65):
        for y in range(106, 110):
            a.set(x, y, OAK[1 if x % 2 else 2])
    edge(a)
    return a


SIGIL = ("...kYk...", ".kkYYYkk.", "kYkyyykYk", ".ky.y.yk.", "kYyyOyyYk", ".ky.y.yk.", "kYkyyykYk", ".kkYYYkk.", "...kYk...")


def banner(kind, frame):
    a = Art(16, 56)
    ramp = CRIM if kind == 0 else CHAR + CHAR[-1:]
    beam(a, 0, 1, 15, 3, GILT, 1, 8)
    for y in range(4, 55):
        v = y / 55
        shift = round(1.1 * v * math.sin(frame / 4 * math.tau + y * 0.16))
        for x in range(1, 15):
            if y > 48 and abs(x + 0.5 - 8) < (y - 48) * 1.1:
                continue                                                        # its swallow tail
            wave = math.sin(x * 0.7 + frame / 4 * math.tau + y * 0.10)
            i = 2 + (1 if wave > 0.45 else 0) - (1 if wave < -0.45 else 0)
            if x in (1, 14):
                a.set(x + shift, y, GILT[5 if x == 1 else 3])
            else:
                a.set(x + shift, y, ramp[max(0, min(4, i))])
        if y == 6:
            for x in range(2, 14):
                a.set(x + shift, y, GILT[4])
    s = round(0.4 * math.sin(frame / 4 * math.tau + 2.5))
    key = {"k": GILT[1], "Y": GILT[7], "y": GILT[5], "O": FELL[6]}
    a.rows(3 + s, 12, SIGIL, key, "O")
    if kind == 0:                                                              # the flame under it
        for y, r in enumerate((".....", "..o..", ".oY.o", ".oYoo", "ooYYo", "oYwYo", "oYwYo", ".oYo.", "..o..")):
            for x, ch in enumerate(r):
                if ch in "oYw":
                    a.set(5 + s + x, 24 + y, {"o": EMBER[2], "Y": EMBER[3], "w": GILT[9]}[ch])
        for y in range(36, 46, 3):
            for x in range(4, 12):
                if (x + y) % 3:
                    a.set(x + s, y, GILT[3])
    else:
        for y in range(25, 46, 4):                                              # its verse: a row of cogs and strokes each
            for n in range(3):
                x = 4 + n * 3 + s
                if (n + y // 4) % 3 == 0:
                    a.set(x, y, GILT[6]), a.set(x + 1, y, GILT[5]), a.set(x, y + 1, GILT[4]), a.set(x + 1, y + 1, GILT[3])
                else:
                    a.set(x, y, GILT[5]), a.set(x, y + 1, GILT[4]), a.set(x, y + 2, GILT[3])
    edge(a)
    return a


def candles(frame):
    a = Art(16, 24)
    for x in range(5, 11):
        a.set(x, 23, NAGA[4]), a.set(x, 22, NAGA[5] if 5 < x < 10 else None)
    post(a, 7, 11, 8, 22, NAGA, 2, 5)
    rope(a, [(2, 12), (3, 14), (6, 15), (9, 15), (12, 14), (13, 12)], NAGA, 5)
    for n, (x, y, tall) in enumerate(((1, 11, 4), (7, 10, 5), (12, 11, 3))):
        a.rect(x - 0, y, x + 2, y, GILT[5])
        for k in range(tall):
            a.set(x, y - 1 - k, IVORY[5]), a.set(x + 1, y - 1 - k, IVORY[3])
        flame(a, x + 1, y - 2 - tall, 4 + (1 if (frame + n) % 4 == 1 else 0), 3.2, (frame / 4 + n * 0.37) % 1)
    edge(a, NAGA[0])
    return a


def pew():
    a = Art(32, 16)
    for x0 in (0, 28):
        plate(a, x0, 1, x0 + 3, 15, NAGA, 3)
        a.set(x0 + 1, 0, GILT[7]), a.set(x0 + 2, 0, GILT[5]), a.set(x0 + 1, 6, GILT[5]), a.set(x0 + 2, 6, GILT[3])
    for y, i in ((2, 4), (3, 3), (4, 2), (5, 3), (6, 2), (9, 5), (10, 4), (11, 2)):
        for x in range(4, 28):
            a.set(x, y, OAK[max(0, i - (1 if noise(x // 3, y, 6) > 0.7 else 0))])
    for y in range(12, 16):
        a.set(15, y, OAK[2]), a.set(16, y, OAK[1])
    edge(a)
    return a


def cage(kind):
    a = Art(24, 48)
    for y in range(0, 8):
        half = 1 + y * 1.35
        for x in range(24):
            if abs(x + 0.5 - 12) <= half and (y > 5 or abs(abs(x + 0.5 - 12) - half) < 1.3 or x in (11, 12)):
                a.set(x, y, NAGA[5 if x < 12 else 3])
    a.rect(10, 0, 13, 1, STEEL[5])
    if kind == 1:                                                               # what is left in it
        key = {"w": IVORY[4], "i": IVORY[3], "d": IVORY[1], "k": K, "g": GILT[5], "h": GILT[3]}
        a.rows(6, 16, ("...wwwi...", "..wwwwwi..", "..wkwkwi..", "..wwwwii..", "...wkwi...", "....ii....", "..wwwwwi..", ".w.wiwi.i.", ".w.wiwi.g.", ".w.wiwi.g.", ".i..ii..g.", ".i.wwwi.h.", ".wwwwwwwi.",
                       "..wii.wii.", "..wi...wi.", "..wi...wi.", "..wi...wi.", "..ii...ii.", ".wii..wii."), key)
    for x, i in ((2, 5), (7, 4), (12, 4), (17, 3), (21, 2)):
        for y in range(8, 43):
            a.set(x, y, NAGA[i])
            if x in (2, 21):
                a.set(x + (1 if x == 2 else -1), y, NAGA[max(0, i - 2)])
    for y in (8, 25, 42):
        for x in range(1, 23):
            a.set(x, y, NAGA[6 if x < 9 else 5 if x < 16 else 3]), a.set(x, y + 1, NAGA[3 if x < 14 else 1])
    for y in range(44, 48):
        half = (47 - y) * 2.6 + 1
        for x in range(24):
            if abs(x + 0.5 - 12) <= half:
                a.set(x, y, NAGA[4 if x < 12 else 2])
    edge(a)
    return a


def crates():
    out = []
    a = Art(16, 16)                                                              # a crate with the cog on it
    a.rect(0, 1, 15, 15, OAK[3])
    for y in range(1, 16):
        for x in range(16):
            a.set(x, y, OAK[(4 if y % 5 == 1 else 1 if y % 5 == 0 else 3 if noise(x // 3, y, 2) < 0.7 else 2)])
    for x0 in (0, 13):
        for y in range(1, 16):
            for k in range(3):
                a.set(x0 + k, y, NAGA[(5, 4, 2)[k]])
        for y in (3, 12):
            a.set(x0 + 1, y, GILT[7])
    gear(a, 8, 8.5, 3.0, 8, GILT, 2, 8, hole=0.34, tooth=1.1)
    out.append(a)
    a = Art(16, 16)                                                              # a drum of cable, on its side
    a.ell(6.5, 8.5, 6.5, 7.2, lambda u, v: OAK[4 if u + v < -0.5 else 3 if u + v < 0.5 else 2])
    a.ell(6.5, 8.5, 2.0, 2.2, lambda u, v: K)
    for y in range(3, 15):
        for x in range(9, 14):
            if (x - 6.5) ** 2 / 60 + (y - 8.5) ** 2 / 36 < 1.1:
                a.set(x, y, (FELL[2], FELL[1], NAGA[2])[(x + y) % 3])
    for y in range(2, 16):
        if abs(y - 8.5) < 7:
            a.set(14, y, OAK[3]), a.set(15, y, OAK[1])
    a.set(4, 4, OAK[5]), a.set(3, 5, OAK[5]), a.set(4, 9, GILT[5]), a.set(9, 5, GILT[5])
    out.append(a)
    a = Art(16, 16)                                                              # a barrel that leaks
    a.bar(3, 1, 12, 14, NAGA, 1, 6)
    for y in (2, 7, 12):
        for x in range(3, 13):
            a.set(x, y, GILT[(3, 5, 7, 7, 6, 5, 4, 3, 2, 1)[x - 3]])
    for x, y, c in ((8, 8, 6), (8, 9, 5), (9, 10, 5), (8, 11, 6), (8, 13, 5), (8, 14, 6), (9, 14, 5)):
        a.set(x, y, FELL[c], True)
    for x in range(4, 15):
        a.set(x, 15, FELL[6 if x in (8, 9) else 4 if x % 4 else 5], True)
    out.append(a)
    a = Art(16, 16)                                                              # limbs waiting for someone
    key = {"k": GILT[0], "Y": GILT[7], "y": GILT[5], "h": GILT[3], "s": STEEL[5], "S": STEEL[7], "d": STEEL[2]}
    a.rows(0, 2, ("......kk........", ".....kYyk.......", ".....kyhk..kk...", "....kYhk..kSsk..", "....kyhk.kSsk...", "...ksdk..ksdk...", "..kYyhkkkkYyk...", ".kYyhkkYyykhyk..", ".kyhkkYyhhhkhyk.", "kkkkkkkkkkkkkkkk",
                 "kSsSsssssssssdk.", "kYykkkYyykkyyyhk", "kyhhhhyyhhhhyhhk", "kkkkkkkkkkkkkkkk"), key)
    out.append(a)
    for a in out:
        edge(a)
    return [[a] for a in out]


def sign(kind):
    a = Art(24, 16)
    plate(a, 0, 0, 23, 15, NAGA, 3)
    a.rect(1, 1, 22, 14, (GILT[5], CRIM[2], IVORY[3], GILT[5])[kind])
    for x in range(1, 23):
        a.set(x, 1, (GILT[7], CRIM[4], IVORY[5], GILT[7])[kind]), a.set(x, 14, (GILT[3], CRIM[1], IVORY[1], GILT[3])[kind])
    if kind == 0:                                                                # leave yourself here: a man, an arrow, a cog
        a.rows(3, 3, ("..##.", "..##.", ".####", "#.##.", "..##.", ".#..#", ".#..#", "##.##"), {"#": K})
        a.rows(9, 6, ("..#..", "...#.", "#####", "...#.", "..#.."), {"#": K})
        gear(a, 18.5, 8, 2.8, 8, [K] * 5, 0, 4, hole=0.36, tooth=1.2)
    elif kind == 1:                                                              # a figure with a halo, going up
        gear(a, 12, 5.5, 3.4, 10, GILT, 5, 8, hole=0.66, tooth=1.0)
        a.rows(9, 4, ("..##..", "..##..", ".####.", "#.##.#", "..##..", "..##..", ".#..#.", ".#..#."), {"#": GILT[8]})
        for x0 in (4, 18):
            a.rows(x0, 5, (".#.", "###", ".#.", ".#.", ".#."), {"#": GILT[7]})
    elif kind == 2:                                                              # not a word: a mouth behind a bar
        a.ell(12, 8, 6, 5, lambda u, v: IVORY[4] if u * u + v * v < 0.72 else K)
        for x in range(8, 16):
            a.set(x, 9, K)
        for x in range(8, 16, 2):
            a.set(x, 8, K), a.set(x, 10, K)
        a.set(9, 6, K), a.set(10, 6, K), a.set(13, 6, K), a.set(14, 6, K)
        for k in range(10):
            a.set(7 + k, 12 - k, CRIM[3]), a.set(8 + k, 12 - k, CRIM[2])
    else:                                                                        # fire below
        for y in range(3, 13):
            half = (y - 2) * 0.62
            for x in range(24):
                if abs(x + 0.5 - 12) <= half:
                    a.set(x, y, K)
        a.rows(9, 6, ("..o..", ".oo..", ".oYo.", "oYYoo", "oYwYo", ".ooo."), {"o": EMBER[2], "Y": EMBER[3], "w": GILT[9]})
        for x in list(range(2, 7)) + list(range(17, 22)):
            for y in range(11, 14):
                if (x + y) % 4 < 2:
                    a.set(x, y, K)
    edge(a)
    for x, y in ((1, 1), (22, 1), (1, 14), (22, 14)):
        a.set(x, y, STEEL[6])
    return a


def lanterns():
    a = Art(8, 16)
    a.rows(0, 0, ("...54...", "...3....", "...54...", "..5432..", ".654321.", ".5yggb3.", ".5gYYg2.", ".5gYwg2.", ".5gYYg2.", ".5bggb2.", ".654321.", "..5432..", "...32...", "...g....", "........", "........"),
           {**{str(i): NAGA[i] for i in range(7)}, "y": FELL[7], "g": FELL[4], "Y": FELL[6], "w": FELL[7], "b": FELL[3]}, "yYgwb")
    b = Art(8, 16)
    b.rows(0, 0, ("...54...", "...3....", "..5432..", ".654321.", ".4oYo o4", ".4YwYo2.", ".4oYo.2.", ".654321.", "..3.2...", "...o....", "........"),
           {**{str(i): NAGA[i] for i in range(7)}, "o": EMBER[2], "Y": EMBER[3], "w": GILT[9]}, "oYw")
    for y in range(4, 7):
        b.set(6, y, NAGA[2]), b.set(1, y, NAGA[5]), b.set(7, y, None)
        for x in range(2, 6):
            if (x, y) not in b.px:
                b.set(x, y, EMBER[1], True)
    return a, b


def strands():
    """Seven pieces: three of chain (its last with a hook), two of cable, two ends of one."""
    out = []
    for k in range(3):
        a = Art(8, 8)
        for y in range(8):
            v = (y + k * 0) % 4
            if (y // 4) % 2 == 0:
                for x in ((3, 4) if v in (0, 3) else (2, 5)):
                    a.set(x, y, STEEL[6 if x < 4 else 3])
            else:
                a.set(3, y, STEEL[5]), a.set(4, y, STEEL[2])
        if k == 2:
            for y in range(5, 8):
                for x in range(8):
                    a.set(x, y, None)
            for x, y in ((3, 5), (4, 6), (4, 7), (3, 7), (2, 6)):
                a.set(x, y, STEEL[5 if x < 4 else 3])
        out.append(a)
    for k in range(4):
        a = Art(8, 8)
        for y in range(8 if k < 2 else 4 + (k == 3)):
            x = 3 + (1 if (y + k * 4) % 8 in (3, 4, 5) else 0)
            a.set(x, y, NAGA[4]), a.set(x + 1, y, NAGA[1])
            if y == 5 and k == 0:
                a.set(x, y, GILT[5]), a.set(x + 1, y, GILT[2])
        if k >= 2:
            y = 4 + (k == 3)
            for x, j, c in ((2, y, GILT[6]), (3, y, GILT[5]), (4, y, GILT[4]), (5, y, GILT[2]), (3, y + 1, GILT[4]), (4, y + 1, GILT[2])):
                a.set(x, j, c)
            a.set(3, y + 2, FELL[7], True), a.set(4, y + 2, FELL[5], True)
        out.append(a)
    return [[a] for a in out]


L, E_ = lanterns()
THINGS = {
    "AscensionPodTile": (4, 7, [[pod(k, f) for f in range(6)] for k in range(4)]),
    "OperatingRigTile": (8, 6, [[rig(k, f) for f in range(8)] for k in range(2)]),
    "MindShelfTile": (5, 5, [[shelf(k, f) for f in range(4)] for k in range(2)]),
    "AscendedIdolTile": (6, 9, [[idol()]]),
    "SteamOrganTile": (14, 14, [[organ(f) for f in range(4)]]),
    "CultBannerTile": (2, 7, [[banner(k, f) for f in range(4)] for k in range(2)]),
    "CandleStandTile": (2, 3, [[candles(f) for f in range(4)]]),
    "CultPewTile": (4, 2, [[pew()]]),
    "HangingCageTile": (3, 6, [[cage(k)] for k in range(2)]),
    "HellCrateTile": (2, 2, crates()),
    "HellSignTile": (3, 2, [[sign(k)] for k in range(4)]),
    "FelLanternTile": (1, 2, [[L]]),
    "EmberLampTile": (1, 2, [[E_]]),
    "HellStrandTile": (1, 1, strands()),
}

if __name__ == "__main__":
    main(THINGS)
