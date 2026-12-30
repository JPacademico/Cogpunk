"""The Naga Scale armor (D4), 0.84.0 (user: "it should have the same color of the actual naga enemy scales ... the armor does not look like a cool scale amor it looks silly. rework
this armor with the new colors and a better design using more of the be the golden belts and ornaments that the naga uses and a ancient/tribal style (take reference from naga
enemies design)"). The green one of 0.83.0 is in previous/make_naga_armor_art_0-83-0.py. Run from the repo root:

    python -P art/secrets/naga/make_naga_armor_art.py [--preview FILE]

Whoever wears it is a naga (make_naga_art.py is the model, its ramps are the paint): dark mauve scales, a tan ribbed throat, gold on everything, jade alight in it.
  - the hood is the nagas' head in profile: flat, its snout out over the brow, a jade eye on its side, the hood spread behind with the ribs of its inside showing; a gold crown
    with a jade stone; the wearer is two lights in the dark under it. Nothing goes below row 12 (SKILL.md 3.50);
  - the robe: a gold collar with a jade stone and fangs strung under it, the throat's plates down the chest with three bars that light up one after another (NagaArmorLayers draws
    them), shoulders of scale rows between two gold bands, a gold band round the arm, gold and jade at the wrist;
  - the greaves: a gold belt, the nagas' long tabard with its crystal, scaled legs, one gold greave each, bare scaled feet.
The tail is painted by the game itself, every tick, from a chain that has weight (NagaTail.cs); this script writes its colours and where its rings sit (NagaTailData.cs).
Drawn at 1x facing right on the shared layout (art/templates/armor_layout.json, walkkit), exported 2x.

Outputs, Content/Secrets/Nagas/Armor/: NagaScale{Hood,Vestments,Greaves}.png and their _Head, _Body, _Legs sheets, NagaScaleHood_Eyes.png, NagaScaleVestments_Bars.png,
NagaTailData.cs, the two buff icons; Content/Secrets/Nagas/NagaScale.png, the scale they are made of. (NagaSpirit*.png, the serpent of the set: make_naga_spirit_art.py.)
"""
import argparse
import json
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(ART, "templates"))
sys.path.insert(0, os.path.join(ART, "bosses", "trashtr0m"))
import walkkit  # noqa: E402
from pixkit import export  # noqa: E402
from rig import RAMP  # noqa: E402

R = {k: [tuple(c[:3]) for c in v] for k, v in RAMP.items()}
NS, HI, G, JJ, OK, IV, GH, EM = (R[k] for k in ("nagascale", "hide", "gilt", "jadey_jade", "oak", "ivory", "ghost", "ember"))
OUT = "Content/Secrets/Nagas/Armor/"
FW, FH = 20, 28
LAYOUT = json.load(open(os.path.join(ART, "templates", "armor_layout.json"), encoding="utf-8"))
KEY = {str(k): NS[k] for k in range(7)}                                          # scales
KEY.update({"l": HI[0], "m": HI[1], "n": HI[2], "o": HI[3], "p": HI[4], "q": HI[5], "t": HI[6],                 # the throat and the hood's inside
            "a": G[0], "b": G[2], "c": G[4], "d": G[6], "e": G[7], "f": G[8],                                   # gold
            "B": JJ[0], "j": JJ[1], "J": JJ[2], "K": JJ[3], "L": JJ[4], "M": JJ[5], "w": IV[4]})                # jade, fangs


def stamp(px, rows, x0, y0, key=KEY):
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in key:
                px[(x0 + x, y0 + y)] = key[ch]
    return px


# ---- the hood ---------------------------------------------------------------------------------------------------------------------------------------------------------
HOOD = (
    ".....000000000......",
    "...00566555444400...",
    "..05655544dfb43330..",
    ".055443dfeLMebdK3220",
    ".0544332bcJKcb222210",
    "0543mqpo0bccb0111100",
    "054oqtqo000000000...",
    "053nqpon0KK000K0b...",
    "054oqtqp00000000d...",
    "0543nqpod000000dc...",
    ".0543oqtobddddcb0...",
    "..0554nqpoqtqpob0...",
    "...003bdfedfedcb0...",
)
EYES = {(9, 7): JJ[5], (10, 7): JJ[5], (14, 7): JJ[5], (10, 3): JJ[5], (11, 3): JJ[5], (10, 4): JJ[4], (11, 4): JJ[4], (15, 3): JJ[5]}      # alight: the wearer's, the crown's stone, the snake's


def head_frame():
    return stamp({}, HOOD, 0, 0)


# ---- the robe's top ---------------------------------------------------------------------------------------------------------------------------------------------------
TORSO = (                                                                       # x 6..13, y 13..20: B the three bars, dark here
    "0dfJKedb",
    "0wbwbwb1",
    "054pBBB1",
    "043qtqp1",
    "054pBBB1",
    "032oqtq1",
    "043pBBB1",
    "adfecKeb",
)
BARS = ((10, 15), (10, 17), (10, 19))                                            # where they are (3 px wide), the first to fill last: NagaArmorLayers
SHOULDER = (                                                                    # x 2..9, y 11..17: scale rows between two gold bands
    "..0000..",
    ".056540.",
    "05353420",
    "0dfeddc0",
    "05353420",
    "0dcdbdb0",
    ".010101.",
)
BACK_SHOULDER = ("00.", "430", "dcb", "320", "cb.")

ARMS = {"sleeve": (NS[0], NS[5], NS[4], NS[2]), "elbow": (G[0], G[8], G[6], G[4]), "fore": (NS[0], NS[5], NS[3], NS[2]), "cuff": (G[0], G[8], JJ[3], G[4]), "hand": None,
        "farsleeve": (NS[0], NS[3], NS[2], NS[1]), "farelbow": (G[0], G[5], G[4], G[2]), "farfore": (NS[0], NS[3], NS[2], NS[1]), "farcuff": (G[0], G[5], JJ[2], G[2]), "farhand": None}


def body_cells():
    out = {}
    for key in LAYOUT["body_cells"]:
        col, row = (int(v) for v in key.split(","))
        if col in (0, 1):
            if row in (0, 2):
                px = stamp({}, TORSO, 6, 13)
            elif col == 0:
                px = stamp({}, SHOULDER, 2, 11)
            else:
                px = stamp({}, BACK_SHOULDER, 14, 12)
        else:
            px = walkkit.arm(col, row, ARMS)
        out[(col, row)] = px
    return out


# ---- the greaves with the tabard ----------------------------------------------------------------------------------------------------------------------------------------
LEGS = {"waist": (G[0], G[5], G[7], G[8], G[6], G[4], G[0]),
        "thigh": ((NS[0], NS[5], NS[4], NS[2]), (NS[0], NS[3], NS[2])), "knee": ((NS[0], NS[4], NS[3], NS[2]), (NS[0], NS[2], NS[1])),
        "shin": ((G[0], G[8], G[6], G[4]), (G[0], G[5], G[3])), "boot": ((NS[0], NS[6], NS[4], NS[3]), (NS[0], NS[3], NS[2])),
        "sole": ((NS[0],) * 4, (NS[0],) * 3)}
SWAY = {5: 2, 7: 1, 8: 1, 9: 1, 10: 0, 14: -1, 15: -1, 16: -1, 17: 0}                # how far the tabard's foot swings
TABARD = ("dLK1d", "d1L1d", "c1K1c", "c1J1c", "dbLbd", ".cdc.")


def legs_frame(f):
    px = walkkit.legs(f, LEGS)
    top = min(y for _, y in px)
    px[(8 if f == 5 else 7, top + 1)] = G[6]                                      # the belt's plate over the hip
    for k, row in enumerate(TABARD):
        s = round(SWAY.get(f, 0) * k / 5)
        stamp(px, (row,), 9 + s, top + k)
    return px


# ---- sheets ------------------------------------------------------------------------------------------------------------------------------------------------------------
def image(px, w=FW, h=FH):
    im = Image.new("RGBA", (w, h))
    for (x, y), c in px.items():
        if 0 <= x < w and 0 <= y < h:
            im.putpixel((x, y), tuple(c) + (255,))
    return im


def head_sheet(px=None):
    im, frame = Image.new("RGBA", (FW, FH * 20)), image(px or head_frame())
    for f, dy in enumerate(LAYOUT["head_bob"]):
        cell = Image.new("RGBA", (FW, FH))
        cell.paste(frame, (0, dy))
        im.paste(cell, (0, f * FH))
    return im


def body_sheet():
    im = Image.new("RGBA", (FW * 9, FH * 4))
    for (col, row), px in body_cells().items():
        im.paste(image(px), (col * FW, row * FH))
    return im


def legs_sheet():
    im = Image.new("RGBA", (FW, FH * 20))
    for f in range(20):
        im.paste(image(legs_frame(f)), (0, f * FH))
    return im


# ---- icons -------------------------------------------------------------------------------------------------------------------------------------------------------------
VEST = (                                                                        # the vestments laid out, both shoulders
    "..000.....000..",
    ".05650ded05430.",
    "0535420e0534320",
    "0dfedcdKdcdedb0",
    "0535420J0534320",
    "0dcdb0wbw0cdbd0",
    ".01010LML01010.",
    ".05430tqp03210.",
    ".0dfd0LML0dcb0.",
    ".0430oqtqo0320.",
    "..00oLMMLo000..",
    "...adfeKedcb...",
    "....0cdJdb0....",
    "......0b0......",
)
GREAVES = (
    ".adefeKeedcba.",
    ".0dcdeJdecdb0.",
    "05430dLd05320.",
    "05430dKd04320.",
    "05420cLc04310.",
    "04320cJc03210.",
    "0dfd0dbd0dcb0.",
    "0cdb0.d.0cba0.",
    "05430...04320.",
    "0565430.0544320",
    "0000000.0000000",
)
SCALE = (                                                                       # two scales of a naga, one over the other: a ridge down each, the tan skin still at the root
    ".....00....",
    "....0660...",
    "...065530..",
    "..06546320.",
    ".0654654320",
    ".0544654320",
    ".0544653210",
    ".0434653210",
    "..04354320.",
    "..0034320..",
    ".0650oo0...",
    "054300q0...",
    "03210.0....",
    ".000.......",
)
QUICK = (                                                                       # the serpent, coiled to strike, its tail a bolt
    "......0000......",
    "....00544300....",
    "...0543eYy210...",
    "...043322a2110..",
    "...03cddddcc0...",
    "....0bw..bw.....",
    "..000tq0........",
    ".0543tqo0.000...",
    "05432qpo1054300.",
    "0432.0000432210.",
    "043200544322100Y",
    "0143354332210.YY",
    ".0114433221100Y.",
    "...000111000.YYe",
    "............Ye..",
    "............Y...",
)
SHED = (                                                                        # the skin it left: empty, pale, its eye a hole
    "................",
    "....iiiiii......",
    "...iWsWsWWi.....",
    "..iWs..iWsWi....",
    "..iWi.aaiWWi....",
    "..iWWi..iWsi....",
    "...iWsii.ii.....",
    "....iWsWi.......",
    ".....iiWsii.....",
    "...ii..iWsWi....",
    "..iWWi...iWsi...",
    ".iWs.i....iWWi..",
    ".iWWi....iWsWi..",
    "..iWsiiiiWsWi...",
    "...iiWsWWiii....",
    ".....iiii.......",
)


QUICK_KEY = {"0": GH[0], "1": GH[1], "2": GH[2], "3": GH[3], "4": GH[4], "5": GH[5], "a": G[0], "b": G[2], "c": G[4], "d": G[6], "e": G[8], "o": HI[3], "p": HI[4],
             "q": HI[5], "t": HI[6], "w": IV[5], "i": IV[3], "W": IV[5], "s": IV[4], "y": EM[2], "Y": EM[3]}                                       # the serpent is a spirit: jade


def icon(rows):
    return image(stamp({}, rows, 0, 0, QUICK_KEY), 16, 16)


def crop(im):
    return im.crop(im.getbbox())


def drawn(rows):
    w = max(len(r) for r in rows)
    return crop(image(stamp({}, rows, 0, 0), w, len(rows)))


# ---- the tail's colours ------------------------------------------------------------------------------------------------------------------------------------------------
RINGS = ((0.13, 0.185), (0.52, 0.56), (0.60, 0.64))                               # its gold rings, as shares of its length


def tail_data():
    def ramp(cs):
        return ", ".join("new(%d, %d, %d)" % tuple(c) for c in cs)
    with open(OUT + "NagaTailData.cs", "w", encoding="utf-8", newline="\n") as f:
        f.write("""using Microsoft.Xna.Framework;

namespace Cogpunk.Content.Secrets.Nagas.Armor
{
	/// <summary>Written by art/secrets/naga/make_naga_armor_art.py: what the Naga Scale armor's tail (<see cref="NagaTail"/>) is painted with, each from its shade to its light, and where
	/// its gold rings sit (shares of its length: from, to).</summary>
	public static class NagaTailData
	{
		public static readonly Color Edge = new(%d, %d, %d);
		public static readonly Color[] Scales = { %s };
		public static readonly Color[] Belly = { %s };
		public static readonly Color[] Gold = { %s };
		public static readonly float[] Rings = { %s };
	}
}
""" % (*NS[0], ramp(NS[2:6]), ramp((HI[3], HI[4], HI[5], HI[6])), ramp((G[4], G[6], G[7], G[8])), ", ".join("%gf, %gf" % r for r in RINGS)))
    print("wrote", OUT + "NagaTailData.cs")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    bars = Image.new("RGBA", (FW * 9, FH * 4))
    for col, row in ((0, 0), (1, 0), (0, 2), (1, 2)):
        for x, y in BARS:
            for i, c in enumerate((JJ[4], JJ[5], JJ[4])):
                bars.putpixel((col * FW + x + i, row * FH + y), c + (255,))
    sheets = {"NagaScaleHood_Head": head_sheet(), "NagaScaleVestments_Body": body_sheet(), "NagaScaleGreaves_Legs": legs_sheet(),
              "NagaScaleHood_Eyes": head_sheet(EYES), "NagaScaleVestments_Bars": bars, "NagaScaleHood": crop(image(head_frame())), "NagaScaleVestments": drawn(VEST),
              "NagaScaleGreaves": drawn(GREAVES), "SerpentsHaste": icon(QUICK), "ShedSkin": icon(SHED), "../NagaScale": drawn(SCALE)}
    if a.preview:
        page, x = Image.new("RGB", (130, 24), (58, 66, 88)), 2
        for n in ("NagaScaleHood", "NagaScaleVestments", "NagaScaleGreaves", "../NagaScale", "SerpentsHaste", "ShedSkin"):
            page.paste(sheets[n], (x, 2), sheets[n])
            x += sheets[n].width + 4
        page.resize((1300, 240), Image.NEAREST).save(a.preview)
        return
    for name, im in sheets.items():
        export(im, os.path.normpath(OUT + name + ".png").replace(os.sep, "/"))
    tail_data()


if __name__ == "__main__":
    main()
