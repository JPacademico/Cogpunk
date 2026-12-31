"""Source for the Rusted Hook (D4, 0.99.0; user, 2026-12-30: "add a pre hardmode hook called rusted hook that can rarely drop from enemies on the mech invasion"). Run from the repo root:

    python -P art/mecharmy/make_rusted_hook_art.py [--preview FILE]

A crane's grab, torn off one of the army's machines: three claws of rusted iron, worn to bright steel at their tips and where they rub, a brass bolt they turn on. It flies open and shuts on what it bites.
Outputs (2x nearest-neighbour):
    Content/MechArmy/Items/RustedHook.png              the item: the grab on a coil of its chain
    Content/MechArmy/Items/RustedHookProjectile.png    2 frames, pointing up: open, shut
    Content/MechArmy/Items/RustedHookChain.png         2 links side by side: broad side, edge
"""
import argparse
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from rig import RAMP  # noqa: E402

CO, ST, GI = RAMP["copper"], RAMP["steel"], RAMP["gilt"]
KEY = {"k": ST[0], "a": CO[0], "b": CO[1], "c": CO[2], "d": CO[3], "e": CO[4], "3": ST[2], "4": ST[3], "5": ST[4], "6": ST[5], "7": ST[6], "8": ST[8], "g": GI[2], "G": GI[5], "Y": GI[8]}

OPEN = (
    "........k........",
    ".......k8k.......",
    "kk.....k7k.....kk",
    "k8k....kdk....k6k",
    "k7dk...kdk...kc5k",
    ".kedk..kck..kcbk.",
    ".kedck.kdk.kccbk.",
    "..kedckkckkccbk..",
    "..kkeddccccccbkk.",
    "....kkedccccbkk..",
    ".....kedYGcbk....",
    ".....kddGgcbk....",
    "......kcccbk.....",
    "......k7654k.....",
    "......kedcbk.....",
    ".......kcbk......",
    ".......k..k......",
    "........kk.......",
)
SHUT = (
    ".......k.k.......",
    "......k8k6k......",
    "......k7k5k......",
    "....kkedkcbkk....",
    "...kedck8kccbk...",
    "..kedck.7.kccbk..",
    "..kedk.kdk.kcbk..",
    "..kedk.kck.kcbk..",
    "..kedckkckkccbk..",
    "...keddccccccbk..",
    "....kedccccbkk...",
    ".....kedYGcbk....",
    ".....kddGgcbk....",
    "......k7654k.....",
    "......kedcbk.....",
    ".......kcbk......",
    ".......k..k......",
    "........kk.......",
)
FACE = (
    ".kkkk.",
    "kedcck",
    "kdkkck",
    "kck.bk",
    "kckkbk",
    "kccbbk",
    ".kkkk.",
)
EDGE = (
    "......",
    "..kk..",
    ".k6ck.",
    ".kdbk.",
    ".kcbk.",
    ".k5bk.",
    "..kk..",
)
ITEM = (
    "kk....kk..........",
    "k8k..k87k.........",
    "k7dk..kedk........",
    ".kedk..kdck.......",
    ".kedck.kdck.......",
    "..kedckkdck.kkk...",
    "...keddddckkc67k..",
    "...kkeYGcccccc5k..",
    "..k8kdGgcccbkkk...",
    "..k7dccccccbk.....",
    "...kkkkcccc6k.....",
    ".......kkk54dk....",
    "..........kdck.k..",
    "....kkkk...kk.kdk.",
    "..kkdcddkkk..kdck.",
    ".kdckkkkcddkkdck..",
    ".kckdcddkkccdckk..",
    ".kbkckkccddkkkcbk.",
    "..kkbcckkkcccckbk.",
    "...kkkbbcckkkbbk..",
    "......kkkkkkkkk...",
)


def picture(rows):
    im = Image.new("RGBA", (max(map(len, rows)), len(rows)))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != ".":
                im.putpixel((x, y), KEY[ch] + (255,))
    return im


def export(im, rel):
    os.makedirs(os.path.dirname(rel), exist_ok=True)
    im.resize((im.width * 2, im.height * 2), Image.NEAREST).save(rel)
    print("wrote %s (%dx%d)" % (rel, im.width * 2, im.height * 2))


def hook():
    im = Image.new("RGBA", (17, 18 * 2 + 1))
    im.paste(picture(OPEN), (0, 0))
    im.paste(picture(SHUT), (0, 19))
    return im


def chain():
    im = Image.new("RGBA", (13, 7))
    im.paste(picture(FACE), (0, 0))
    im.paste(picture(EDGE), (7, 0))
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    for n, r in (("OPEN", OPEN), ("SHUT", SHUT), ("FACE", FACE), ("EDGE", EDGE), ("ITEM", ITEM)):
        assert len({len(q) for q in r}) == 1, (n, [len(q) for q in r])
    if a.preview:
        page = Image.new("RGB", (900, 560), (34, 38, 48))
        page.paste((128, 136, 150), (450, 0, 900, 560))
        for k in range(2):
            x = 10 + 450 * k
            for im, px, py in ((picture(OPEN), 0, 10), (picture(SHUT), 150, 10), (picture(ITEM), 290, 10)):
                b = im.resize((im.width * 8, im.height * 8), Image.NEAREST)
                page.paste(b, (x + px, py), b)
            for n in range(6):                                  # a length of chain
                b = picture(FACE if n % 2 == 0 else EDGE).resize((48, 56), Image.NEAREST)
                page.paste(b, (x + 40, 170 + n * 40), b)
            for im, px in ((picture(OPEN), 200), (picture(SHUT), 250), (picture(ITEM), 310)):
                b = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
                page.paste(b, (x + px, 420), b)
        page.save(a.preview)
        print("preview", a.preview)
        return
    export(picture(ITEM), "Content/MechArmy/Items/RustedHook.png")
    export(hook(), "Content/MechArmy/Items/RustedHookProjectile.png")
    export(chain(), "Content/MechArmy/Items/RustedHookChain.png")


if __name__ == "__main__":
    main()
