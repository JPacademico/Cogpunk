"""Source for the Eternal Fruit's research (D4), 0.90.0: the seven nodes' icons and the two buffs'. Run from the repo root:

    python -P art/secrets/grottogarden/make_fruit_chain_art.py [--preview FILE] [--no-export]

Typed by hand, letter by letter (art/templates/partkit.py), from the fruit itself (make_garden_art.py): each node is what became of it. The explosion itself is a shader
(art/effects/FlavourExplosion.fx).
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "bosses", "trashtr0m"))
from make_garden_art import FRUIT  # noqa: E402
from partkit import Canvas, Kit, check, export, image  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/Secrets/GrottoGarden/"
FR, EM, GI, CA, BL, CRIM, IV, STEEL, AM, PLUM, OAK, ROGUE = (RAMP[k] for k in ("frog", "emerald", "gilt", "carmine", "bloom", "crimson", "ivory", "steel", "amethyst", "plum", "oak", "rogue"))
MANA = [(31, 38, 68), (46, 58, 100), (74, 136, 244), (67, 221, 248), (156, 230, 232)]
KEY = {}
KEY.update(zip("ABCDEFGH", FR))
KEY.update(zip("0123456", EM))
KEY.update(zip("rstuv", CA))
KEY.update(k=CRIM[0], K=CRIM[1], w=BL[6], W=BL[5])
KEY.update(q=GI[0], Q=GI[1], O=GI[3], o=GI[5], Y=GI[7], y=GI[8], z=GI[9])
KEY.update(zip("abcdef", IV))
KEY.update({"7": STEEL[0], "8": STEEL[2], "9": STEEL[4], "-": STEEL[6], "=": STEEL[7], "+": STEEL[8]})
KEY.update(zip("ghijl", MANA))
KEY.update(P=PLUM[0], R=ROGUE[1], S=ROGUE[2], T=ROGUE[3], U=ROGUE[4], V=ROGUE[5], M=BL[3], N=BL[4], X=OAK[1], x=OAK[3])
RAMPS = [FR, EM, CA, BL, CRIM, GI, IV, STEEL, MANA, PLUM, OAK, ROGUE]

# 1. Yummers: served. Two slices on a plate, the leaf beside them
YUMMERS = check((
    ".........BB.........",
    "........BFGBB.......",
    "...kkk..BGFEEB......",
    "..kutskkkkBBEB......",
    "..kvfedtuuskB.......",
    ".kuffeefdeetk.......",
    ".kvfeaeeeffdsk......",
    ".kvfeaeeaefedsk.....",
    ".kufffeeaeefesk.....",
    "..kvffeeeeffdsk.....",
    "77kkvtfffffdsrk7777.",
    "7=++kkutttssrk+++=-7",
    "8-==++kkkkkk+++==-98",
    ".88--=====++===--88.",
    "...888--------888...",
    "......88888888......",
))

# 2. Glazed: honey run over it, as far as it would go
GLAZE = check((
    "................",
    "................",
    "................",
    "................",
    "...qqqq.q.......",
    "..qYYYYqqqqqq...",
    ".qYyzzyYYYYYoq..",
    ".qyzzzyyYYYYYoq.",
    "qYyzzyyYYYYYooOq",
    "qYyzyyYYYYYYooOq",
    "qYyyYYqYYYoqooOq",
    "qYyYYq.qYYoqqOOq",
    "qYyYq...qYoq.qOq",
    ".qYYq...qYYq.qOq",
    ".qYoq....qzq..q.",
    "..qzq....qYq....",
    "...q......q.....",
    "................",
    "................",
    "................",
))

# 3. Life Changing: a heart of a fruit, and the star that goes with it
LIFE_CHANGING = check((
    "........BB..........",
    ".......BEB.BB.......",
    "...kkk..BDBFGB......",
    ".kkuuskkkBDFBkk.....",
    "kuwwvuttkDBtttsk....",
    "kuwwvuuttkttttssk...",
    "kvwvuuuutttttsssk...",
    "kuvuuuuuttttssssk...",
    "kuuuuuuttttsssgrk...",
    ".kuuuuutttsssgigk...",
    ".ktuuuttttssggigg...",
    "..ktttttttgggijigggg",
    "...ktttttgiijjljjiig",
    "....kttttsgijllljig.",
    ".....ktttssgjlljg...",
    "......kttssgijjig...",
    ".......ktsgijgjig...",
    "........kkgigggig...",
    "..........gg...gg...",
))

# 4. Palate Cleanser: a scoop of ice with mint, clean as the glass it is in
CLEANSER = check((
    "...........55.......",
    ".....33...5665......",
    "....3543..345.......",
    "...35453000033......",
    "...3453ffeee3bb.....",
    "....3bffffeeedcb....",
    "...bfffffeeeeedcb...",
    "...bffwffeeWeeddb...",
    "...bfwfffWeeeeddb...",
    "..88bfffeeeedddb88..",
    "..8++======----98...",
    "..8+l========--98...",
    "...8+l=====---98....",
    "....8+====--998.....",
    ".....8888988888.....",
    "........8=98........",
    "........8=98........",
    "......888=9888......",
    ".....8+===--998.....",
    "......88888888......",
))

# 5b. what it has for a face: two sockets with a light in them, a row of teeth; its leaf has withered
SKULL = check((
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "................",
    "...PP....PP.....",
    "..PPPP..PPPP....",
    "..PMNP..PNMP....",
    "..PNwP..PwNP....",
    "...PP....PP.....",
    ".......P........",
    "......PPP.......",
    "...P.......P....",
    "...PWPWPWPWP....",
    "....P.P.P.P.....",
    "................",
    "................",
))

# 5a. its halo, a ring one can see through, and the pair of leaves under it
HALO = check((
    ".....yzzzyyY....",
    "...yz......Yo...",
    "...Yy......oO...",
    ".....YYYooO.....",
))
SPRIG = check((
    "..BBB......BB...",
    ".BFGFBB..BBGFB..",
    "..BEFGFBBFGFB...",
    "...BBEFDDEEB....",
    ".....BBDDBB.....",
))

# 6. Flavour Explosion: the fruit in the middle of its burst, split along the bites' star, juice flying
CORE = check((
    ".....BB......",
    ".....BEBBB...",
    "..kkkBDBFGB..",
    ".kuutkBkBBtk.",
    "kuwvuukttttsk",
    "kvwvuyyuttssk",
    "kuvuyzzyuttsk",
    "kuuyzffzyttsk",
    "ktuuyzzyutssk",
    ".ktuuyyutssk.",
    ".kktttttssrk.",
    "..kksstssrk..",
    "....kkkkkk...",
))

# the buffs: the fruit with its spiral, and the green one on the run
FLAVOUR = check((
    ".......BB.......",
    "......BEB.BBB...",
    "......BD.BFGEB..",
    "..kkkkBDkBEFB...",
    ".ksttskBktsBkk..",
    ".ktvwvtkttttssk.",
    "ktuwvuuyyYtttssk",
    "ktvvuyyutuYttssk",
    "ktuuyuuyYttYtssk",
    "ktuuyuYutYtYtssk",
    "ktuuYutYYttottsk",
    "ktuuuYttttottssk",
    ".kttttYYoottssk.",
    ".kstttttttsssrk.",
    "..kksstksssrkk..",
    "....kkk.kkkk....",
))
RUSH = check((
    "...........11...",
    "..........1561..",
    "...++......1531.",
    ".........00001..",
    "+++++...0344320.",
    ".......035664330",
    "..++++.045654320",
    ".......045444320",
    "+++++++044443320",
    ".......044433210",
    "...++++.03332210",
    "........0322210.",
    ".+++++...00000..",
    "................",
    "....++++........",
    "................",
))


def swap(rows, letters):
    return tuple("".join(letters.get(c, c) for c in r) for r in rows)


def spiral(cv, dy, light, dark, centre=(6.6, 11.2), size=4.2, turns=1.7):
    """The snail's own spiral on its skin (as make_garden_art.fruit draws it)."""
    line = []
    for k in range(200):
        t = k / 199
        rr, a = 0.6 + size * t, math.radians(200) - turns * math.tau * t
        q = (math.floor(centre[0] + rr * 1.08 * math.cos(a)), math.floor(centre[1] + rr * math.sin(a)))
        if not line or q != line[-1]:
            line.append(q)
            if len(line) > 2 and abs(line[-1][0] - line[-3][0]) == 1 and abs(line[-1][1] - line[-3][1]) == 1:
                line.pop(-2)
    for x, y in line:
        cv.dot(x, y + dy, light if (x - 7) + (y - 11) < 0 else dark)


def glazed(cv):
    cv.rows(0, 0, FRUIT)
    cv.rows(0, 0, GLAZE)


def fruit_of_life(cv):
    """Green and gold, whole again: no bite in it, a halo over it, a pair of leaves."""
    body = swap(FRUIT[4:], dict(k="0", r="1", s="2", t="3", u="4", v="5", w="6", B="0", D="0", E="0", F="0"))
    cv.rows(0, 6, body)
    spiral(cv, 2, "z", "Y")
    cv.rows(0, 0, HALO)
    cv.rows(0, 3, SPRIG)


def fruit_of_death(cv):
    """Gone dark; something looks out of it."""
    leaf = dict(B="q", D="X", E="X", F="x", G="x")
    top = swap(FRUIT[:4], leaf)
    body = swap(FRUIT[4:], dict(k="P", r="R", s="S", t="T", u="U", v="V", w="V", B="q", D="X", E="X", F="x", G="x"))
    cv.rows(0, 0, top + body)
    cv.rows(0, 0, SKULL)


def burst(cv):
    """The fruit in a star of light: four long points, four between them, and drops of juice past it."""
    c = 11.0
    for y in range(23):
        for x in range(23):
            dx, dy = x - c, y - c
            r, a = math.hypot(dx, dy), math.atan2(dy, dx)
            part = a / math.tau * 8
            off = abs(part - round(part)) * 2                                 # 0 on a point, 1 between two
            tip = 11.4 if round(part) % 2 == 0 else 10.6
            edge = 6.9 + (tip - 6.9) * (1 - off) ** 1.35
            if r <= edge:
                cv.dot(x, y, "O" if r > edge - 0.75 else "Y" if r > edge - 1.9 else "y" if r > edge - 3.0 else "z")
    for x, y, ch in ((4, 1, "u"), (3, 2, "t"), (18, 2, "u"), (19, 3, "s"), (1, 6, "t"), (21, 6, "u"), (2, 17, "u"), (1, 16, "s"), (20, 18, "t"), (21, 17, "u"), (7, 21, "t"), (15, 21, "u")):
        cv.dot(x, y, ch)
    cv.rows(5, 5, CORE)


NODES = (
    ("Yummers", (20, 16), lambda cv: cv.rows(0, 0, YUMMERS)),
    ("Glazed", (16, 20), glazed),
    ("LifeChanging", (20, 19), lambda cv: cv.rows(0, 0, LIFE_CHANGING)),
    ("PalateCleanser", (20, 20), lambda cv: cv.rows(0, 0, CLEANSER)),
    ("FruitOfLife", (16, 22), fruit_of_life),
    ("FruitOfDeath", (16, 20), fruit_of_death),
    ("FlavourExplosion", (23, 23), burst),
)
BUFFS = (("EternalFlavour", (16, 16), lambda cv: cv.rows(0, 0, FLAVOUR)), ("FruitRush", (16, 16), lambda cv: cv.rows(0, 0, RUSH)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--no-export", action="store_true")
    a = ap.parse_args()
    kit, out = Kit(KEY, RAMPS), {}
    for folder, kinds in (("Nodes/", NODES), ("", BUFFS)):
        for name, (w, h), draw in kinds:
            cv = Canvas(kit)
            draw(cv)
            out[folder + name] = image(cv, w, h, 0, 0)
    if a.preview:
        cell, cols = 26, 5
        rows = (len(out) + cols - 1) // cols
        pic = Image.new("RGBA", (cell * cols, cell * rows * 2), (30, 28, 44, 255))
        pic.paste((150, 178, 208, 255), (0, cell * rows, cell * cols, cell * rows * 2))
        for k, im in enumerate(out.values()):
            for half in (0, 1):
                pic.alpha_composite(im, (k % cols * cell + (cell - im.width) // 2, k // cols * cell + (cell - im.height) // 2 + half * cell * rows))
        pic.resize((pic.width * 10, pic.height * 10), 0).save(a.preview)
    if a.no_export:
        return
    for name, im in out.items():
        export(im, OUT + name + ".png")


if __name__ == "__main__":
    main()
