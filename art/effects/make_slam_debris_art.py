"""What the bosses' slam waves carry (D4; 0.80.0, user: "improve the design/effects of every wave slam projectyle (trashtr0m, horacio) becouse currently it is
bellow average, ensure cool look"). The wave itself is a shader (art/effects/SlamWave.fx); these are the solid things that tumble in it, each drawn by hand as
letters and turned into sixteen ways here, so nothing is turned in the game (D4 rule 14). Run from the repo root:

    python -P art/effects/make_slam_debris_art.py [--preview FILE]

Assets/Effects/, cells of 18 x 18 art px, 2 px apart; a row a piece, a column a way it is turned (22.5 degrees each, clockwise):
    SlamScrap.png   Trash-Tr0m's and the Scrapmancer's: cog, riveted plate, bent pipe, spring, nut, crushed can, tyre, girder
    SlamStone.png   Horacio's: four pieces of tombstone, a broken cross, a bone
    SlamSlab.png    the Salamancer's: concrete with its iron, a striped plate, grating, a drum's lid, a crumb
    SlamSoul.png    Horacio's: a soul on its way up, four frames, facing left (full bright)
    SlamScar.png    what a wave leaves on the ground for a moment: three cracks, white (the code tints them)
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
from pixkit import export  # noqa: E402
from rig import RAMP  # noqa: E402

CELL, WAYS, OUT = 18, 16, "Assets/Effects/"
R = {k: [tuple(c[:3]) for c in v] for k, v in RAMP.items()}
ST, CO, LE, OA, GI, IV, JS, FE, FF, CH, VE = (R[k] for k in ("steel", "copper", "leather", "oak", "gilt", "ivory", "jadestone", "fel", "fellfire", "charcoal", "verd"))
KEY = {"o": ST[0], **{str(i): ST[i] for i in range(1, 9)}, "a": CO[0], "b": CO[1], "c": CO[2], "d": CO[3], "e": CO[4], "A": GI[1], "B": GI[3], "C": GI[5], "D": GI[7], "E": GI[8], "t": CH[0], "T": CH[1], "U": CH[2], "V": CH[3],
       "v": VE[1], "w": VE[2]}
STONE = {"o": JS[0], "1": JS[1], "2": JS[2], "3": JS[3], "4": JS[4], "g": FE[2], "G": FE[4], "h": FE[6], "i": IV[0], "j": IV[2], "k": IV[3], "l": IV[4], "m": IV[5]}
SLAB = {"o": ST[0], **{str(i): ST[i] for i in range(1, 9)}, "a": CO[0], "b": CO[1], "c": CO[2], "y": GI[7], "Y": GI[8], "g": FF[2], "G": FF[4], "h": FF[6]}
SOUL = {"d": FE[1], "e": FE[2], "f": FE[3], "g": FE[4], "h": FE[5], "i": FE[6], "j": FE[7], "w": (255, 255, 255), "o": FE[0]}

SCRAP = ((
    ".....ooo.....",
    "..oo.o7o.oo..",
    ".o76oo6oo65o.",
    ".o666677665o.",
    "..o65o4o56o..",
    "ooo6o...o5ooo",
    "o76o.....o54o",
    "ooo6o...o4ooo",
    "..o55o3o54o..",
    ".o55555b444o.",
    ".o54oo4oobco.",
    "..oo.o3o.oo..",
    ".....ooo.....",
), (
    "..oooooooo....",
    ".o7777766oooo.",
    "o7o6666665544o",
    "o66655bcc5o54o",
    "o6655bcdcb544o",
    ".o555bccb5444o",
    ".o5o555544o43o",
    "..o4444433333o",
    "...oooo333ooo.",
    ".......ooo....",
), (
    "...oooooo.....",
    "..ocdddcco....",
    ".ocdeedccbo...",
    ".ocdccoooooo..",
    "ooocco....o7o.",
    "o7ocbo....o6o.",
    "o6obbo....ooo.",
    "o5obbo........",
    "ooobbo........",
    "..obao........",
    "..obao........",
    "...oo.........",
), (
    "..oooooo..",
    ".o777665o.",
    "o6ooooo54o",
    ".oo777oooo",
    "o766665554",
    "oooooooo4o",
    ".o777665oo",
    "o66555544o",
    "ooooooo43o",
    ".o776655oo",
    "o65555443o",
    ".oooooooo.",
), (
    "...oooo...",
    "..o7766o..",
    ".o766655o.",
    "o766oo554o",
    "o66o..o54o",
    "o65o..o44o",
    "o655oo443o",
    ".o554443o.",
    "..o4433o..",
    "...oooo...",
), (
    "..ooooo..",
    ".o78765o.",
    "oooooooo.",
    "ocEEDcBo.",
    ".ocDDcbo.",
    ".obccbAo.",
    "oocEDcbo.",
    "ocDDCcBo.",
    "ocDCCbAo.",
    ".oooooooo",
    ".o665544o",
    "..oooooo.",
), (
    "....ttttt....",
    "..ttVUVUVtt..",
    ".tVUUUUUUUVt.",
    ".tUUTttttTUt.",
    "tVUTt...ttTUt",
    "tUUt.....tTTt",
    "tVUt.....tTUt",
    "tUUt.....tTTt",
    "tUUTt...tTTUt",
    ".tUTTtttTTTt.",
    ".tUTUTTTTUTt.",
    "..ttTUTUTtt..",
    "....ttttt....",
), (
    "oooooooooooooo..",
    "o777766666655oo.",
    "oooo6ooooo5ooo..",
    "..o6655bc544o...",
    "..o655bcdc43o...",
    "oooo5oooob3ooo..",
    "o5555bcc444433o.",
    "ooooooooooooooo.",
))
STONES = ((
    "....oooo....",
    "..oo4443oo..",
    ".o44433332o.",
    "o443o333221o",
    "o4333oo3221o",
    "o43333332o1o",
    ".o333o22211o",
    ".oo33322211o",
    "...ooo2211o.",
    "......oooo..",
), (
    "..ooooo...",
    ".o44433o..",
    "o4433332o.",
    "o433o3322o",
    "o43333221o",
    ".o3o32211o",
    ".oo322211o",
    "..oo2211o.",
    "....ooo...",
), (
    ".ooooooooo..",
    "o444443333o.",
    "o43ooo33322o",
    "o4333333221o",
    ".o33322211o.",
    "..ooo2211o..",
    ".....ooo....",
), (
    "...oo...",
    "..o43o..",
    ".o4332o.",
    "o433321o",
    "o33g221o",
    ".o3h21o.",
    ".o3g21o.",
    "..o21o..",
    "...oo...",
), (
    "....oooo.....",
    "....o43o.....",
    "....o33o.....",
    ".ooooo3ooooo.",
    "o4443332222o.",
    "o4333332211o.",
    ".ooo3322oooo.",
    "...o332o.....",
    "...o322o.....",
    "...oo21o.....",
    ".....ooo.....",
), (
    ".oo........oo.",
    "omlo......omlo",
    "ollkoooooolkko",
    ".olllllkkkkjo.",
    "ollkooooookjjo",
    "olko......okjo",
    ".oo........oo.",
))
SLABS = ((
    "...oooooooo...",
    ".oo77666655oo.",
    "o776666655544o",
    "o76o66655o544o",
    "o6666555554o4o",
    "bo655555544443",
    ".bo5o55544433o",
    "bcbo5555444oo.",
    ".b.oo544433bc.",
    ".....ooooo..b.",
), (
    ".oooooooooooo.",
    "oYYo33yyo33yyo",
    "oYo33yyo33yyoo",
    "oo33yyo33yyo3o",
    "o33yyo33yyo33o",
    "o3yyo33yyo33oo",
    ".oooooooooooo.",
), (
    "oooooooooooo",
    "o6ooo6ooo5oo",
    "o6...6...5.o",
    "o66666655555",
    "o6...6...5..",
    "o6...5...4.o",
    "o55555544444",
    "o5...5...4.o",
    "o5...5..o4.o",
    "o55555o.oo4o",
    "oooooo....oo",
), (
    "...ooooo...",
    ".oo67766oo.",
    ".o6o555o5o.",
    "o65oGGGo54o",
    "o75GGhGG54o",
    "o65GhhhG44o",
    "o65GGhGG44o",
    "o55oGGGo43o",
    ".o5o444o3o.",
    ".oo54433oo.",
    "...ooooo...",
), (
    "..ooooo..",
    ".o66655o.",
    "o66555544",
    "o6555544o",
    ".o554433o",
    "..ooooo..",
))
SOULS = ((                                                    # a soul: a skull of cold fire, its mouth open, what is left of it streaming behind
    "....oddoo.........",
    "..odfggfeo........",
    ".oegiijigeo.......",
    ".dgijwwjihed......",
    "ofijwwwwjige......",
    "ogjooijoojhfd.....",
    "ogioohioohhfed....",
    "ofijiojijihgfeo...",
    ".dgijjjjihgffeedo.",
    ".oeghohohgfgffeeed",
    "..odgohogffeffedo.",
    "...oeghgfeeedeo...",
    "....odeeedoddo....",
    "......oo..........",
), (
    "...oddoo..........",
    "..odfggeo.........",
    ".oegiijigeo.......",
    ".dgijwwjihed......",
    "ofijwwwwjige......",
    "ogjooijoojhfd.....",
    "ogioohioohhgfed...",
    "ofijiojijihgffeeo.",
    ".dgijjjjihggffeedo",
    ".oeghohohggffeedo.",
    "..odgohogfeeffeeo.",
    "...oeghgfeddeeedo.",
    "....odeedo..odo...",
    "......oo..........",
), (
    "...oddddo.........",
    "..oegggfeo........",
    ".odgiijigeo.......",
    ".dgijwwjihed......",
    "ofijwwwwjige......",
    "ogjooijoojhfeo....",
    "ogioohioohhgffeo..",
    "ofijiojijihgffeedo",
    ".dgijjjjihgfffeeo.",
    ".oeghohohgffedddo.",
    "..odgohogfeffeo...",
    "...oeghgfeeffeedo.",
    "....odeeedoodeeo..",
    "......oo....oo....",
), (
    "....oddo..........",
    "..odgggfeo........",
    ".oegiijigeo.......",
    ".dgijwwjihed......",
    "ofijwwwwjige......",
    "ogjooijoojhfd.....",
    "ogioohioohhffeo...",
    "ofijiojijihgffedo.",
    ".dgijjjjihggffeeed",
    ".oeghohohgfggfeedo",
    "..odgohogffeeedo..",
    "...oeghgfeeffeeo..",
    "....odeedoddeedo..",
    "......oo...oo.....",
))
SCARS = ((
    "................",
    "ww..www...ww.www",
    ".www..ww.ww.ww..",
    "...w...www...w..",
    ".......w......w.",
), (
    "................",
    "www.ww..www..ww.",
    "..www.ww..www.ww",
    "...w...w...w....",
    "...w.......ww...",
), (
    "................",
    ".ww.www..ww.www.",
    "ww.ww..www.ww.ww",
    "....w...w...w...",
    "....ww.......w..",
))


def turned(rows, key, angle):
    """A piece turned about its middle: every pixel takes the commonest letter of what falls in it."""
    w, h = max(len(r) for r in rows), len(rows)
    rows = [r.ljust(w, ".") for r in rows]
    c, s, n = math.cos(angle), math.sin(angle), 1 if abs(math.sin(2 * angle)) < 1e-6 else 5
    im = Image.new("RGBA", (CELL, CELL))
    for y in range(CELL):
        for x in range(CELL):
            seen = {}
            for j in range(n):
                for i in range(n):
                    dx, dy = x + (i + 0.5) / n - CELL / 2, y + (j + 0.5) / n - CELL / 2
                    u, v = math.floor(dx * c + dy * s + w / 2), math.floor(-dx * s + dy * c + h / 2)
                    ch = rows[v][u] if 0 <= u < w and 0 <= v < h else "."
                    seen[ch] = seen.get(ch, 0) + 1
            ch = max(seen, key=lambda q: (seen[q], q))
            if ch in key:
                im.putpixel((x, y), key[ch] + (255,))
    return im


def sheet(pieces, key):
    out = Image.new("RGBA", (WAYS * (CELL + 1) - 1, len(pieces) * (CELL + 1) - 1))
    for r, rows in enumerate(pieces):
        for k in range(WAYS):
            out.paste(turned(rows, key, k / WAYS * math.tau), (k * (CELL + 1), r * (CELL + 1)))
    return out


def strip(pictures, key):
    w, h = max(len(r) for p in pictures for r in p), max(len(p) for p in pictures)
    out = Image.new("RGBA", (w, len(pictures) * (h + 1) - 1))
    for k, rows in enumerate(pictures):
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch in key:
                    out.putpixel((x, y + k * (h + 1)), key[ch] + (255,))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    made = {"SlamScrap": sheet(SCRAP, KEY), "SlamStone": sheet(STONES, STONE), "SlamSlab": sheet(SLABS, SLAB), "SlamSoul": strip(SOULS, SOUL), "SlamScar": strip(SCARS, {"w": (255, 255, 255)})}
    if a.preview:
        w, h = max(i.width for i in made.values()) + 4, sum(i.height + 4 for i in made.values())
        page, y = Image.new("RGB", (w, h), (44, 48, 62)), 2
        for im in made.values():
            page.paste(im, (2, y), im)
            y += im.height + 4
        page.resize((w * 4, h * 4), Image.NEAREST).save(a.preview)
        return
    for name, im in made.items():
        export(im, OUT + name + ".png")


if __name__ == "__main__":
    main()
