"""The Shitgun's pixel maps (D4), 0.67.0: shared by the item (make_shitgun_art.py) and the Rat King who carries it (make_rat_king_art.py).

User, 2026-12-23: "a new artifact ranged weapon called "The Shitgun" (a playword on shotgun) that should look like a double barrel
shotgun (example on the prompt image)". The example (a small sprite of a double-barrel with a gold skull over its breech, two bands
round the barrels, a wooden fore-end and a stock wrapped in bandage) is a guide for its shape and colours only: this one is drawn from
scratch at its own size, and its skull is a rat's, its front teeth over the barrels.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "bosses", "trashtr0m"))
from partkit import Kit, check  # noqa: E402
from rig import RAMP  # noqa: E402

ST, GI, OK, IV, CR, EM = (RAMP[k] for k in ("steel", "gilt", "oak", "ivory", "crimson", "ember"))
# steel 0-8, gold U-Z (dark to light), wood o-t, bandage H-M, the skull's ruby eye N P
KEY = {str(i): ST[i] for i in range(9)}
KEY.update(zip("UVWXYZ", (GI[0], GI[2], GI[4], GI[6], GI[7], GI[8])))
KEY.update(zip("opqrst", OK))
KEY.update(zip("HIJKLM", IV))
KEY.update(N=CR[3], P=CR[5])
KIT = Kit(KEY, [ST, GI, OK, IV, CR, EM])

# Pointing right (the item, the player's hand). The barrels and the fore-end hinge down from the breech when it is broken open.
BARRELS = check((
    ".00UUU000000UUU00000",
    "077YZX7787877YZX8860",
    "055XYW666666XYW67850",
    "033WXV555555WXV56740",
    "000UVU000000UVU00000",
    "066XYW777766XYW78860",
    "044WXV555555WXV56740",
    "022VWV444444VWV45630",
    ".00UUU000000UUU00000",
), "BARRELS")
FOREND = check((
    ".oooooooooo.",
    "orsttsssrrqo",
    "oqrrrqrrqppo",
    ".oooooooooo.",
), "FOREND")
BREECH = check((
    ".0000000..",
    "065443310.",
    "0543W43210",
    "043WXW3210",
    "0432V32110",
    "0322221110",
    ".000000000",
), "BREECH")
SKULL = check((                                  # a rat's skull in gold: round cheekbones, a ruby eye, two long teeth over the barrels
    "..UUU.........",
    ".UYXVUUUU.....",
    "UYZYXYYXXUU...",
    "UXYYZZYYXXXUU.",
    "VXYYUUUYYXXWXU",
    "UXYUPNNUYXXWVU",
    ".UXUNN0UXWVUU.",
    ".UWXUUUXWUZMU.",
    "..UVWWWWVUZMU.",
    "...UUUUUU.LKU.",
    "..........UU..",
), "SKULL")
STOCK = check((
    ".........oo0",
    ".......ooL10",
    ".....ooLMKo0",
    "...ooKLKLJo.",
    ".oorLMKLJKo.",
    "osrqKJLJIo..",
    "orqqpKIoo...",
    "oqqppooo....",
    ".oooo.......",
), "STOCK")
TRIGGER = check((
    "U....U",
    "UX.3.U",
    ".UWVU.",
), "TRIGGER")

W, H = 31, 16                                    # art px of the whole gun, closed
AT = {"STOCK": (0, 7), "BREECH": (8, 5), "BARRELS": (11, 4), "FOREND": (14, 12), "SKULL": (7, 0), "TRIGGER": (9, 12)}


def parts(cv, open_=0.0):
    """The gun pointing right on `cv`, its top-left at (0, 0)."""
    cv.rows(*AT["TRIGGER"], TRIGGER)
    cv.rows(*AT["STOCK"], STOCK)
    cv.rows(*AT["FOREND"], FOREND)
    cv.rows(*AT["BARRELS"], BARRELS)
    cv.rows(*AT["BREECH"], BREECH)
    cv.rows(*AT["SKULL"], SKULL)
    return cv


# Turned and broken open ---------------------------------------------------------------------------------------------------

def compose(names):
    """Those parts of the gun as one map of letters, W x H, pointing right."""
    grid = [["."] * W for _ in range(H)]
    table = {"STOCK": STOCK, "BREECH": BREECH, "BARRELS": BARRELS, "FOREND": FOREND, "SKULL": SKULL, "TRIGGER": TRIGGER}
    for name in names:
        x0, y0 = AT[name]
        for dy, row in enumerate(table[name]):
            for dx, ch in enumerate(row):
                if ch != "." and 0 <= y0 + dy < H and 0 <= x0 + dx < W:
                    grid[y0 + dy][x0 + dx] = ch
    return tuple("".join(r) for r in grid)


FRONT = compose(("FOREND", "BARRELS"))           # what drops when it breaks open
BACK = compose(("TRIGGER", "STOCK", "BREECH", "SKULL"))
WHOLE = compose(("TRIGGER", "STOCK", "FOREND", "BARRELS", "BREECH", "SKULL"))
GRIP = (8.0, 11.0)                               # the wrist of the stock, where a hand holds it
HINGE = (13.0, 12.5)                             # under the breech
MUZZLE = (31.0, 8.5)                             # between the two bores
FORE = (20.0, 14.0)                              # under the fore-end, where the other hand goes


def left(p):
    """A point of the map once it is mirrored to point left."""
    return W - p[0], p[1]


def draw(cv, at, angle, open_=0.0, dark=0, shells=False):
    """The gun pointing LEFT, turned `angle` degrees down from level, its grip at `at`, its barrels dropped `open_` degrees. Drawn with its
    own letters and laid over `cv`. Returns {name: where its muzzle, fore-end and hinge are}."""
    from partkit import mirror, point
    tmp = KIT.canvas(dark)
    grip = left(GRIP)
    hinge = point(at, grip, angle, *left(HINGE))
    if open_ < 1.0:
        tmp.turned(mirror(WHOLE), grip, angle, at, "0")
    else:
        tmp.turned(mirror(FRONT), left(HINGE), angle + open_, hinge, "0")
        tmp.turned(mirror(BACK), grip, angle, at, "0")
        if shells:                                                       # two brass heads in the bores' back ends
            for k in (0, 1):
                x, y = point(hinge, left(HINGE), angle + open_, W - 12.0, 6.0 + 4.0 * k)
                for dx, dy, ch in ((0, 0, "Z"), (1, 0, "Y"), (0, 1, "X"), (1, 1, "W")):
                    tmp.dot(int(x) + dx, int(y) + dy, ch)
    cv.over(tmp)
    a = angle + open_
    return {"muzzle": point(hinge, left(HINGE), a, *left(MUZZLE)), "fore": point(hinge, left(HINGE), a, *left(FORE)), "hinge": hinge}
