"""The Cogpunk bosses' treasure bags, on vanilla 1.4's pattern (0.7.0). Run from the repo root:

    python -P art/bosses/make_boss_bags.py [--preview FILE]

Vanilla's bags (terraria.wiki.gg, every 1.4 boss bag, 32 x 32) share one design, and so do these:
- one silhouette: a plump round sack (15 art px wide) under a cinched neck tied with a cord whose loose ends trail to the
  right, the cloth above the tie flaring out in a ruffled crown;
- the sack is the boss: its colours, and its face or feature across the front (vanilla's Eye of Cthulhu bag is an eye,
  Skeletron's a skull, the Wall's a mouth of teeth, Plantera's a flower);
- lit from the top left as a ball, a ramp-dark outline (one step lighter on the lit edge, never black), a small highlight,
  two creases where the cloth gathers under the tie.
16 x 16 at 1x, exported 2x (32 x 32, vanilla's size). Vanilla also gives every bag in ItemID.Sets.BossBag its light, its
sparkles, its pulsing aura on the ground and a brighter draw (decompiled Item.UpdateItem, Main.DrawItem, Item.GetAlpha), so
the items need nothing more. The boss generators export these through bag(); each keeps its old bag function, no longer
exported.
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "trashtr0m"))
from pixkit import export  # noqa: E402
from rig import RAMP  # noqa: E402

SIZE = 16
# the shared silhouette: T the top cloth, R the tie, r its knot and loose ends, B the sack
SHAPE = (
    "....TTTTT.......",
    "...TTTTTTTT.....",
    "..TTTTTTTTTT....",
    "....TTTTTTT.....",
    ".....RRRRRrr....",
    "....BBBBBBB.r...",
    "..BBBBBBBBBBB.r.",
    ".BBBBBBBBBBBBB..",
    "BBBBBBBBBBBBBBB.",
    "BBBBBBBBBBBBBBB.",
    "BBBBBBBBBBBBBBB.",
    "BBBBBBBBBBBBBBB.",
    "BBBBBBBBBBBBBBB.",
    ".BBBBBBBBBBBBB..",
    "..BBBBBBBBBBB...",
    "....BBBBBBB.....",
)
CENTRE, RADIUS = (7.5, 10.6), (7.6, 5.7)
LIGHT = (-0.55, -0.62, 0.56)
EMBLEM_AT = (2, 7)                   # the emblem's 11 x 6 window: cols 2-12, rows 7-12


def _norm(v):
    n = math.sqrt(sum(c * c for c in v))
    return tuple(c / n for c in v)


L = _norm(LIGHT)

# ramps made of palette colours for materials the named ramps don't cover: glossy black tar (a brown shadow, grey gloss)
CUSTOM = {
    "tarsack": [(21, 22, 28), (47, 27, 20), (46, 50, 59), (79, 85, 98), (127, 135, 148)],
    # Horacio (0.55.0): the user's own colours (cogpunk.gpl HoracioSteel, HoracioCloth)
    "hsteel": [(32, 20, 28), (48, 32, 38), (64, 45, 50), (82, 60, 64), (101, 77, 79), (122, 96, 96), (146, 118, 115),
               (172, 146, 139), (203, 178, 167), (232, 214, 200)],
    "hcloth": [(32, 6, 22), (52, 8, 30), (70, 11, 38), (92, 14, 46), (116, 18, 56), (140, 28, 66), (166, 44, 78),
               (196, 72, 94)],
}


def ramp_of(name, steps):
    """The ramp cut to <steps> colours spread over it (its darkest and lightest kept): an item stays within 16 colours
    (D4 rule 5) however long the material's ramp is."""
    ramp = CUSTOM[name] if name in CUSTOM else RAMP[name]
    if len(ramp) <= steps:
        return ramp
    return [ramp[round(i * (len(ramp) - 1) / (steps - 1))] for i in range(steps)]

BAGS = {
    # Trash-Tr0m: its teal plating, the rust of its lid on top, a steel-wire tie; its orange eye slits and grill of teeth
    "TrashTr0m": dict(body="verd", top="copper", tie="steel", emblem=(
        "...........",
        "..OO...OO..",
        "..oo...oo..",
        ".MMMMMMMMM.",
        ".MWMWMWMWM.",
        "..MMMMMMM..",
    ), colours={"O": RAMP["ember"][3], "o": RAMP["ember"][2], "M": RAMP["steel"][0], "W": RAMP["steam"][1]}),
    # Tar Tyrant: glossy tar, an oak rope; the horned skull it wears, its eye a coal
    "TarTyrant": dict(body="tarsack", top="tarsack", tie="oak", emblem=(
        ".H.......H.",
        ".HHIIIIIHH.",
        "..IeIIIeI..",
        "..IIIIIII..",
        "...ItItI...",
        "...........",
    ), colours={"H": RAMP["ivory"][3], "I": RAMP["ivory"][4], "e": RAMP["ember"][2], "t": RAMP["ivory"][1]}),
    # Cursed Conductor: a ghost-grey sack under his navy cap with its gold badge, a gold braid; his glowing teal eyes
    "CursedConductor": dict(body="steel", top="denim", tie="gilt", badge=RAMP["gilt"][8], emblem=(
        "...........",
        "..GG...GG..",
        "..Gg...gG..",
        "...........",
        "...ddddd...",
        "...........",
    ), colours={"G": RAMP["ghost"][4], "g": RAMP["ghost"][5], "d": RAMP["steel"][2]}),
    # Jadey: porcelain under her grey bun, a gold band knotted with jade; her eye patches, jade eyes and forehead gem
    "Jadey": dict(body="ivory", top="steel", tie="gilt", knot=RAMP["emerald"][4], emblem=(
        "....bJb....",
        "..PP...PP..",
        "..Pe...eP..",
        ".c.......c.",
        ".....m.....",
        "...........",
    ), colours={"J": RAMP["emerald"][4], "b": RAMP["gilt"][6], "P": RAMP["steel"][2], "e": RAMP["ghost"][4],
                "c": RAMP["crimson"][4], "m": RAMP["crimson"][4]}),
    # Fungimancer: toad green under a spotted red mushroom cap, a leather cord; its red mushroom eyes and wide mouth
    "Fungimancer": dict(body="frog", top="crimson", tie="oak", spots=RAMP["ivory"][5], emblem=(
        ".RR.....RR.",
        "RRYR...RYRR",
        ".RR.....RR.",
        "...........",
        ".MMMMMMMMM.",
        "..MMMMMMM..",
    ), colours={"R": RAMP["crimson"][3], "Y": RAMP["gilt"][8], "M": RAMP["crimson"][1]}),
    # Mechactus: ribbed cactus-green & steel mech sack, crimson flower tie, ivory spines, glowing ember visor & minigun barrels
    "Mechactus": dict(body="frog", top="steel", tie="crimson", spots=RAMP["ivory"][5], emblem=(
        "..sSSSSSs..",
        ".sSEEEEESs.",
        "..sSSSSSs..",
        ".GGG...GGG.",
        ".GsG...GsG.",
        "...........",
    ), colours={"S": RAMP["steel"][5], "s": RAMP["steel"][2], "E": RAMP["ember"][3], "G": RAMP["gilt"][6]}),
    # Horacio: rose-grey plate under his crimson hood, his leather belt with its brass buckle; his breastplate's face (the
    # scowling green eye-slits and the vent of soul fire)
    "Horacio": dict(body="hsteel", top="hcloth", tie="oak", knot=RAMP["brass"][4], emblem=(
        "...........",
        ".gG.....Gg.",
        "..gG...Gg..",
        "...........",
        "...VvVvV...",
        "...vVvVv...",
    ), colours={"G": RAMP["fel"][6], "g": RAMP["fel"][4], "V": RAMP["fel"][6], "v": RAMP["fel"][2]}),
    # Lethal Learning Mechanism (0.87.0): its pink skin, a collar of dark steel; the visor of its eye with the V of its brow
    "LethalLearningMechanism": dict(body="cortex", top="cortex", tie="emperor", knot=RAMP["gilt"][7], emblem=(
        ".sSSSSSSSs.",
        "sRSSSSSSSRs",
        "sRRRSSSRRRs",
        "sRRHkkkRRRs",
        ".sRRRkRRRs.",
        "..sssssss..",
    ), colours={"S": RAMP["emperor"][7], "s": RAMP["emperor"][4], "R": (216, 30, 62), "H": (255, 214, 214), "k": RAMP["steel"][0]}),
    # Salamancer: its own black hide, sludge at the neck of it, the keepers' stripe for a tie; the sign they put on everything
    "Salamancer": dict(body="emperor", top="fellfire", tie="gilt", knot=RAMP["gilt"][7], emblem=(
        "....GGG....",
        "....gGg....",
        ".....G.....",
        "..GG...GG..",
        ".GGG...GGG.",
        ".gGg...gGg.",
    ), colours={"G": RAMP["fellfire"][6], "g": RAMP["fellfire"][4]}),
}


def _region(x, y):
    if 0 <= x < SIZE and 0 <= y < SIZE:
        c = SHAPE[y][x]
        return None if c == "." else c
    return None


def _edge(x, y):
    return any(_region(x + dx, y + dy) is None for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))


def _lit_edge(x, y):
    """An outline pixel facing the light (open to the left or above)."""
    return _region(x - 1, y) is None or _region(x, y - 1) is None


def bag(name):
    spec = BAGS[name]
    body, top, tie = ramp_of(spec["body"], 6), ramp_of(spec["top"], 4), ramp_of(spec["tie"], 4)
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    px = img.load()
    for y in range(SIZE):
        for x in range(SIZE):
            part = _region(x, y)
            if part is None:
                continue
            ramp = body if part == "B" else top if part == "T" else tie
            if _edge(x, y):
                colour = ramp[1] if _lit_edge(x, y) and part != "r" else ramp[0]
            elif part == "B":
                nx = (x + 0.5 - CENTRE[0]) / RADIUS[0]
                ny = (y + 0.5 - CENTRE[1]) / RADIUS[1]
                nz = math.sqrt(max(0.0, 1.0 - nx * nx - ny * ny))
                d = nx * L[0] + ny * L[1] + nz * L[2]
                steps = len(ramp) - 2                              # ramp[0] is the outline
                k = 1 + int(round(max(0.0, min(1.0, (d + 0.15) / 1.15)) * steps))
                if (x, y) in ((6, 6), (6, 7), (9, 6), (9, 7)):
                    k = max(1, k - 1)                              # the cloth gathered under the tie
                colour = ramp[min(len(ramp) - 1, k)]
            elif part == "T":
                k = len(ramp) - 2 if y <= 1 else (len(ramp) - 3 if y == 2 and x % 3 else max(1, len(ramp) - 4))
                colour = ramp[max(1, k)]
            elif part == "R":
                colour = ramp[len(ramp) - 2] if x % 2 == 0 else ramp[max(1, len(ramp) - 4)]
            else:
                colour = ramp[max(1, len(ramp) - 4)]
            px[x, y] = colour + (255,)
    # the top cloth's extras: a cap badge, mushroom spots
    if "badge" in spec:
        px[6, 1] = spec["badge"] + (255,)
        px[7, 1] = spec["badge"] + (255,)
    if "spots" in spec:
        for q in ((4, 1), (8, 1), (6, 2), (10, 2)):
            px[q] = spec["spots"] + (255,)
    if "knot" in spec:
        px[10, 4] = spec["knot"] + (255,)
    # the emblem, by hand
    ex, ey = EMBLEM_AT
    for j, row in enumerate(spec["emblem"]):
        for i, c in enumerate(row):
            if c != "." and _region(ex + i, ey + j) == "B":
                px[ex + i, ey + j] = spec["colours"][c] + (255,)
    # one highlight pixel at the light, on every sack
    hx, hy = 3, 8
    if px[hx, hy][3] and _region(hx, hy) == "B":
        px[hx, hy] = body[-1] + (255,)
    return img


OUT = {
    "TrashTr0m": "Content/Bosses/TrashTr0m/Items/TrashTr0mBag.png",
    "TarTyrant": "Content/Bosses/TarTyrant/Items/TarTyrantBag.png",
    "CursedConductor": "Content/Bosses/CursedConductor/Items/CursedConductorBag.png",
    "Jadey": "Content/Bosses/Jadey/Items/JadeyBag.png",
    "Fungimancer": "Content/Bosses/Fungimancer/Items/FungimancerBag.png",
    "Mechactus": "Content/Bosses/Mechactus/Items/MechactusBag.png",
    "Horacio": "Content/Bosses/Horacio/Items/HoracioBag.png",
    "Salamancer": "Content/DisposalFacility/Items/SalamancerBag.png",
    "LethalLearningMechanism": "Content/Bosses/LethalLearningMechanism/Items/LethalLearningMechanismBag.png",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--no-export", action="store_true")
    a = ap.parse_args()
    imgs = {name: bag(name) for name in BAGS}
    if not a.no_export:
        for name, img in imgs.items():
            export(img, OUT[name])
    if a.preview:
        cell = SIZE + 6
        sheet = Image.new("RGBA", (cell * len(imgs), cell * 2), (0, 0, 0, 255))
        for i, img in enumerate(imgs.values()):
            for r, bg in enumerate(((27, 32, 46, 255), (143, 163, 184, 255))):
                t = Image.new("RGBA", (cell, cell), bg)
                t.alpha_composite(img, (3, 3))
                sheet.alpha_composite(t, (i * cell, r * cell))
        sheet.resize((sheet.width * 8, sheet.height * 8), Image.NEAREST).save(a.preview)
        print("preview", a.preview)


if __name__ == "__main__":
    main()
