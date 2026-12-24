"""Source for the Grotto-Garden's small things (D4), 0.73.0: the glowing vine, the Eternal Fruit and its recharge, the quest's icon (new in 0.74.0, with its snail). Run from the repo
root:

    python -P art/secrets/grottogarden/make_garden_art.py [--preview FILE] [--no-export]

All typed by hand, letter by letter (art/templates/partkit.py). The snail is make_snail_art.py's.
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "bosses", "trashtr0m"))
from partkit import Canvas, Kit, check, export, image  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/Secrets/GrottoGarden/"
FR, EM, GI, CA, BL, CRIM, IV = (RAMP[k] for k in ("frog", "emerald", "gilt", "carmine", "bloom", "crimson", "ivory"))
SKIN = [(5, 25, 28), (10, 47, 71), (6, 67, 88), (8, 100, 114), (11, 135, 137), (12, 176, 161), (96, 196, 212), (156, 230, 232)]
KEY = {}
KEY.update(zip("ABCDEFGH", FR))
KEY.update(zip("0123456", EM))
KEY.update(zip("abcdefgh", SKIN))
KEY.update(zip("rstuv", CA))
KEY.update(L=(18, 7, 28), M=(62, 56, 116), N=(94, 92, 175), P=(135, 128, 201), x=(67, 221, 248))
KEY.update(k=CRIM[0], K=CRIM[1], w=BL[6], W=BL[5], y=GI[8], Y=GI[7], z=GI[9], o=GI[5], O=GI[3], i=IV[3], I=IV[4], j=IV[1], n=IV[5])

# the vine: three strands of three pieces (a stalk, a stalk with a bud, the tip and its lantern), 8 x 8 art pixels each; 4-6 and z shine
VINE = (
    (check(("...CE...", "..CEC...", "..CD.CE.", "...CEEC.", "...CDC..", "....CE..", "..CCEC..", "..CECD..")),
     check(("..CEC...", "..CE....", ".C.CE...", "35..CE..", "464.CDC.", "35..CE..", "...CEC..", "...CE...")),
     check(("...CE...", "..CEC...", "...CD...", "..2342..", ".246642.", ".35zz53.", ".246642.", "..2332.."))),
    (check(("...EC...", "...DE...", ".EC.EC..", ".CEDEC..", "..CDE...", "..CE....", "..CEC...", "...CE...")),
     check(("...EC...", "....EC..", "..CDEC..", ".CE.C.53", "...EC464", "...CE.53", "..CEC...", "...EC...")),
     check(("...EC...", "...CEC..", "....DC..", "...2432.", "..246642", "..35zz53", "...4664.", "....33.."))),
    (check(("...CE...", "...CDE..", "...ECE..", "..CEC...", "..CE.EC.", "..CDEC..", "...CE...", "...CEC..")),
     check(("...CE...", "..CEC...", "..CD.53.", "..CEC464", "...CE53.", ".CE.EC..", "..CCE...", "...CE...")),
     check(("...CE...", "...EC...", "..CDC...", ".2432...", "246642..", "35zz53..", ".4664...", "..33...."))),
)
GLOW = "3456z"

# the Eternal Fruit: a ruby pome, the snail's own spiral in gold on its skin, one bite gone, a leaf that never fell
FRUIT = check((
    "........BB......",
    ".......BEB.BBB..",
    "......BDB.BFGEB.",
    "......BD.BFGGDB.",
    "...kkkkDkBEFDB..",
    "..ksttkBkkBBBk..",
    ".ksuuvuskkrssrk.",
    ".ktuvwvutssssrk.",
    "ktuvwwvuuttssrrk",
    "ktuvwvuuuttssrrk",
    "ktuuvvuuuttssrrk",
    "ktuuuuuuuttssrrk",
    "ktuuuuuutttssrrk",
    "ksttuuutttsssrrk",
    "ksttttttttssrrkk",
    ".kstttttsssrrrk.",
    ".kkssttsssrrrkk.",
    "..kkrsssssrrkk..",
    "...kkkrrrrkkk...",
    ".....kkkkkk.....",
))
SPIRAL, BITE = (6.6, 11.2), (17.0, 14.4)


def fruit(cv):
    cv.rows(0, 0, FRUIT)
    line = []
    for k in range(200):
        t = k / 199
        rr, a = 0.6 + 4.2 * t, math.radians(200) - 1.7 * math.tau * t
        q = (math.floor(SPIRAL[0] + rr * 1.08 * math.cos(a)), math.floor(SPIRAL[1] + rr * math.sin(a)))
        if not line or q != line[-1]:
            line.append(q)
            if len(line) > 2 and abs(line[-1][0] - line[-3][0]) == 1 and abs(line[-1][1] - line[-3][1]) == 1:
                line.pop(-2)
    for x, y in line:
        cv.dot(x, y, "y" if (x - 7) + (y - 11) < 0 else "Y")
    for y in range(20):
        for x in range(17):
            d = math.hypot(x + 0.5 - BITE[0], y + 0.5 - BITE[1])
            if d < 3.6:
                cv.erase(x, y)
            elif d < 4.5 and (x, y) in cv.px:
                cv.dot(x, y, "k")
            elif d < 6.4 and (x, y) in cv.px and cv.px[(x, y)] != KEY["k"]:
                cv.dot(x, y, "n" if d < 5.5 else "I")


# its recharge: the core, a sprig growing out of it, and the hourglass of the mod's other recharges
REGROW = check((
    ".....BB.........",
    "....BEB.BBB.....",
    ".....BD.BFGEB...",
    ".BBB..BDFGGB....",
    "BFGEB.BDBBB.....",
    ".BEFB.BD........",
    "..BBBBDB........",
    "....kkDkkk......",
    "...ktuIIrrk.....",
    "....kInIik.OOOOO",
    ".....kIik..OoyoO",
    ".....knik...oyo.",
    "....kIjIik...y..",
    "....kInIik..oyo.",
    "...kturrrk.OoyoO",
    "....kkkkk..OOOOO",
))
# the quest: the great shell, its gold spiral, the crystals off its crest, one lamp
ICON = check((
    ".........k......",
    "........kvk..k..",
    ".x...k..kvtkkvk.",
    "xzx.kvk.kvtkvtk.",
    ".x..kvtkkvtkvtk.",
    ".g..kvLLLLLktkk.",
    ".gf.kLPYYYNLk...",
    "..ggLPYPNNYNML..",
    ".gyfLYPPYNNYML..",
    ".ggfLYPYNzNYML..",
    "..eeLYNYNNYMML..",
    "..feLYNNYYMMML..",
    "..feeLYNNMMML...",
    "...ffekktttkkkee",
    "....ffffffeeeee.",
    ".....xaxaxaxa...",
))
# the garden in the bestiary: a vine's lantern over the pool, in an arch of leaves
BIOME = check((
    "...AAAAAAAAA...",
    "..ACEFEEFEECA..",
    ".ACEFDCEDCEFCA.",
    ".AEFDA.E.ADFEA.",
    "AEFDA..D..ADEFA",
    "AEEA..CE...AEEA",
    "AFDA...E...ADFA",
    "AEDA..232..ADEA",
    "ADEA.24542.AEDA",
    "ACDA.25z52.ADCA",
    "AECA.24542.ACEA",
    "ADCAa.232.aACDA",
    "ACCAdddddddACCA",
    "ABCAecfccfeACBA",
    ".AAAAAAAAAAAAA.",
))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--no-export", action="store_true")
    a = ap.parse_args()
    kit = Kit(KEY, [FR, EM, SKIN, CA, CRIM, BL, GI, IV], glow=GLOW)
    sheet, light = Image.new("RGBA", (27, 27), (0, 0, 0, 0)), Image.new("RGBA", (27, 27), (0, 0, 0, 0))
    for c, strand in enumerate(VINE):
        for k, rows in enumerate(strand):
            cv = Canvas(kit)
            cv.rows(0, 0, rows)
            sheet.paste(image(cv, 8, 8, 0, 0), (c * 9, k * 9))
            light.paste(image(cv, 8, 8, 0, 0, True), (c * 9, k * 9))
    flat_kit = Kit(KEY, [FR, EM, SKIN, CA, CRIM, BL, GI, IV])
    out = {"GlowVineTile": sheet, "GlowVineTile_Glow": light}
    for name, rows in (("EternalFruit", FRUIT), ("EternalFruitCooldown", REGROW), ("GluttonousSnailIcon", ICON), ("GrottoGardenBiome_Icon", BIOME)):
        cv = Canvas(flat_kit)
        fruit(cv) if rows is FRUIT else cv.rows(0, 0, rows)
        out[name] = image(cv, len(rows[0]), len(rows), 0, 0)
    if a.preview:
        strand = Image.new("RGBA", (8 * 6 + 4, 40), (0, 0, 0, 0))
        for c in range(3):
            for y, k in enumerate((0, 1, 0, 1, 2)):
                strand.alpha_composite(sheet.crop((c * 9, k * 9, c * 9 + 8, k * 9 + 8)), (c * 14 + 6, y * 8))
        items = [strand] + [out[n] for n in ("EternalFruit", "EternalFruitCooldown", "GluttonousSnailIcon", "GrottoGardenBiome_Icon")]
        w = sum(i.width + 6 for i in items)
        pic = Image.new("RGBA", (w * 10, 42 * 10 * 2), (24, 30, 26, 255))
        pic.paste((160, 186, 170, 255), (0, 420, w * 10, 840))
        x = 20
        for i in items:
            big = i.resize((i.width * 10, i.height * 10), 0)
            pic.alpha_composite(big, (x, 10))
            pic.alpha_composite(big, (x, 430))
            x += big.width + 60
        pic.save(a.preview)
    if a.no_export:
        return
    for name, im in out.items():
        export(im, OUT + name + ".png")


if __name__ == "__main__":
    main()
