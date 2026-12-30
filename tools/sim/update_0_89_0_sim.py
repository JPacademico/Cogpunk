"""D5 proofs for Cogpunk 0.89.0: the Lethal Learning Mechanism's probes, the two of him at work together and in the dark, the node Very Cog, Very Punk and the artifact slot. Run from the repo root:

    python -P tools/sim/update_0_89_0_sim.py --vanilla DIR --trace DIR [DIR ...] --bench FILE [--only ...] [--out DIR] [--contacts DIR]

The fight is drawn as update_0_88_0_sim.py draws it (which see): the mod's own code on a real server, every sprite and every shader's box a call his own drawing made there. This file adds captions. The node and the slot are laid
out from the window's own numbers, the nodes' own rows and columns, the mod's texts and sheets.

Writes docs/media/2026-12-29_*:
    boss-lethal-learning-mechanism-arrival.gif       he comes, and two probes with him (in place of 0.87.0's)
    boss-lethal-learning-mechanism-probes.gif        two more with every tenth of his life; a probe's line, then its shot
    boss-lethal-learning-mechanism-two-of-him.gif    both at work: one fills the screen, the other aims (in place of 0.88.0's)
    boss-lethal-learning-mechanism-blackout-two.gif  both hunting in the dark, each after somebody else
    equipment-artifact-slot.png                      the node in its place, and the slot shut, open and in use
"""
import argparse
import os
import random
import re
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update_0_15_0_sim as rt  # noqa: E402
import update_0_80_0_sim as last  # noqa: E402
import update_0_87_0_sim as first  # noqa: E402
import update_0_88_0_sim as base  # noqa: E402
from terrain import load_frames  # noqa: E402
from update_0_75_0_sim import words  # noqa: E402

DATE = "2026-12-29"
base.SIZE.update(intro=(800, 480), probes=(1200, 720), together=(1920, 940), hunt=(1600, 900))
GOLD, CREAM, GREEN, GREY = (223, 185, 78), (244, 226, 176), (140, 228, 88), (190, 190, 200)


def bar(top, x, y, wide, life):
    """What is left of him, with a notch for every tenth."""
    d = ImageDraw.Draw(top)
    d.rectangle((x - 2, y - 2, x + wide + 1, y + 15), fill=(14, 12, 24, 255))
    d.rectangle((x, y, x + wide - 1, y + 13), fill=(46, 20, 30, 255))
    d.rectangle((x, y, x + int(wide * life) - 1, y + 13), fill=(216, 30, 62, 255))
    d.rectangle((x, y, x + int(wide * life) - 1, y + 3), fill=(240, 98, 110, 255))
    for k in range(1, 10):
        d.rectangle((x + wide * k // 10 - 1, y, x + wide * k // 10, y + 13), fill=(14, 12, 24, 255))


def arrival(args):
    said = [(0, "He comes in as a picture does on a bad screen"), (62, "starting up..."), (96, "looks round..."), (132, "...finds you, and roars"), (156, "and two probes come out of him: they are there from the start")]
    base.put(args, base.part(args, "intro", said, half=False), "arrival", colours=160)


def probes(args):
    q = base.Scene(args, "probes")
    lives = [r["life"] for r in q.rows]

    def over(k, row, top):
        bar(top, 300, 24, 600, row["life"])
        words(top, 990, 20, "%d%%" % round(row["life"] * 100), CREAM, 26)

    def said(k):
        life, seen = lives[k], sum(1 for v in lives[:k + 1] if abs(v - lives[k]) < 0.002)
        if life > 0.95:
            return "Two probes from the start. A line first, then it stands still, then the shot"
        return "%d%% of his life gone: two more" % round((1 - life) * 100) if seen < 22 else "One shot at a time, and none that leaves you no way out"
    base.put(args, first.strip(base.shot(args, "probes", over=over)[1], said), "probes")


NAMES = {"Hover": "resting", "Sentence": "his words, all over", "Net": "the net, all over", "Beam0": "the beam that follows, all over", "Beam1": "the turning beams, all over", "Beam2": "short shots at somebody", "Grab": "tentacles at somebody"}


def two(args):
    def over(k, row, top):
        base.tags(k, row, top)
        for at, doing, tone in ((row["him"], row["doing"][0], (255, 150, 130)), (row["copy"], row["doing"][1], (190, 170, 255))):
            if at:
                words(top, min(1780, max(140, at[0])), max(4, at[1] - 150), NAMES.get(doing, doing), tone, 26)
    q = base.Scene(args, "together")
    busy = [r["doing"][0] != "Hover" and r["doing"][1] != "Hover" for r in q.rows]
    start = max(0, next((k for k, b in enumerate(busy) if b), 0) - 12)
    base.put(args, base.part(args, "together", [(0, "Both of him attack: only one fills the screen at a time, the other aims at somebody"), (230, "They take turns, give more warning than one alone, and wait while somebody has no way out")], first=start, end=min(len(q.rows), start + 168),
                             over=over), "two-of-him", slack=11, colours=128)


def dark(args):
    base.put(args, base.part(args, "hunt", [(0, "The lights go out, for both of him"), (56, "Two eyes now: he comes at one player, then the duplicate at the other"), (462, "and the lights are back")]), "blackout-two", slack=1)


# ---- the node and the slot --------------------------------------------------------------------------------------------------------------------------------------------------
IDS = {}


def nodes():
    """The main tab's nodes round The Basics: name, column, row, icon."""
    code = open("Content/Research/ResearchNodes.cs", encoding="utf-8-sig").read().replace("\r\n", "\n")
    for m in re.finditer(r"Add\(new ResearchNode \{(.*?)\n\t\t\t\}\);", code, re.S):
        b = m.group(1)
        n, c, r = (re.search(p, b) for p in (r"Name = (\w+)", r"Column = (-?\d+)", r"Row = (-?\d+)"))
        if "Tab =" in b or not (n and c and r):
            continue
        texture, vanilla, own = (re.search(p, b) for p in (r'IconTexture = "Cogpunk/([^"]+)"', r"IconItem = ItemID\.(\w+)", r"IconItem = ModContent\.ItemType<([\w.]+)>"))
        name = own.group(1).replace(".", "/") if own else None
        if name and not os.path.exists("Content/%s.png" % name):
            name = "Research/" + name
        yield n.group(1), int(c.group(1)), int(r.group(1)), texture.group(1) if texture else vanilla.group(1) if vanilla else "Content/" + name


def icon_of(args, icon):
    if "/" in icon:
        im = Image.open(icon + ".png").convert("RGBA")
    else:
        if not IDS:
            IDS.update((m.group(1), int(m.group(2))) for m in re.finditer(r"public const short (\w+) = (-?\d+);", open(args.items, encoding="utf-8-sig").read()))
        im = first.V(args, "Item_%d" % IDS[icon])
        if icon == "Torch":
            im = im.crop((0, 0, 14, 16))
        elif icon == "FallenStar" or im.height > im.width * 3:
            im = im.crop((0, 0, im.width, im.width))
    k = min(1.0, 32 / max(im.size))
    return im if k == 1 else im.resize((max(2, round(im.width * k)), max(2, round(im.height * k))), Image.NEAREST)


def slot(args):
    ui, texts = open(rt.UI, encoding="utf-8").read(), open("Localization/en-US_Mods.Cogpunk.hjson", encoding="utf-8-sig").read().replace("\r\n", "\n")
    sx, sy = (float(re.search(r"%s\([^)]*\) => [^;]*?Clamp\([^,]+, [\d.]+f, ([\d.]+)f\)" % n, ui, re.S).group(1)) for n in ("ColumnStep", "RowStep"))
    k = {n: float(re.search(r"\b" + n + r"\s*=\s*([\d.]+)f?", ui).group(1)) for n in ("LinkWander", "LinkMargin", "LinkHeadAngle", "LinkHeadLength", "LinkMaxSteps", "LinkTaperIn", "LinkTaperOut")}
    W, H, tree = 900, 440, 520
    img = Image.new("RGBA", (W, H), (18, 16, 30, 255))
    d, rng = ImageDraw.Draw(img), random.Random(3)
    for _ in range(150):
        x, y, s = rng.randrange(tree) & ~1, rng.randrange(H) & ~1, rng.choice((2, 2, 2, 4))
        d.rectangle((x, y, x + s - 1, y + s - 1), fill=rng.choice(((46, 50, 59), (70, 58, 147), (127, 135, 148))))
    pos = {}
    for name, c, r, icon in nodes():
        x, y = round(tree / 2 - 30 + c * sx) - 28, round(H - 62 - r * sy) - 28
        if -56 < x < tree and -56 < y < H:
            pos[name] = (x, y, icon)
    code = open("Content/Research/ResearchNodes.cs", encoding="utf-8-sig").read()
    links = [(m.group(1), m.group(2)) for m in re.finditer(r"Name = (\w+),(?:(?!Name = ).)*?Links = new\[\] \{ (\w+) \}", code, re.S) if m.group(1) in pos and m.group(2) in pos]
    for shadow in (True, False):
        for n, (a, b) in enumerate(links):
            rt.new_link(d, pos[b][:2], pos[a][:2], rt.LINK_DIM, n * 257 + 5, shadow, k)
    frames = Image.open("Content/Research/UI/ResearchNode.png").convert("RGBA")
    for name, (x, y, icon) in pos.items():
        state = 2 if name == "TheBasics" else 1 if name == "VeryCogVeryPunk" else 0
        img.alpha_composite(frames.crop((0, state * 58, 56, state * 58 + 56)), (max(0, x), max(0, y)), (max(0, -x), max(0, -y)))
        im = icon_of(args, icon)
        if state == 0:
            r, g, b, a = im.split()
            im = Image.merge("RGBA", [c.point([int(v * 0.5) for v in range(256)]) for c in (r, g, b)] + [a])
        first.paste(img, im, x + 28 - im.width // 2, y + 28 - im.height // 2)
    font = ImageFont.truetype(rt.FONT, 15)

    def box(x, y, rows, right=False):
        wide = max(int(d.textlength(s, font=font)) for s, _ in rows if s) + 24
        page = Image.new("RGBA", (wide, len(rows) * 19 + 16), (28, 30, 58, 240))
        ImageDraw.Draw(page).rectangle((0, 0, page.width - 1, page.height - 1), outline=(92, 100, 160, 255), width=2)
        x = x - wide if right else x
        img.alpha_composite(page, (x, y))
        for n, (s, c) in enumerate(rows):
            if s:
                rt.text(img, (x + 12, y + 8 + n * 19), s, font, c)

    def several(key, block):
        at = texts.index("\n%s: {" % block)
        m = re.compile(r"\n\t%s:\s*\n?\t*'''\n(.*?)\n\t*'''" % key, re.S).search(texts, at)
        return [s.strip() for s in m.group(1).split("\n")] if m else [re.compile(r"\n\t%s: (.*)" % key).search(texts, at).group(1)]
    block = re.search(r"\n\t\tVeryCogVeryPunk: \{\n\t\t\tDisplayName: (.*)\n\t\t\tDescription: (.*)\n", texts)
    title, what = block.group(1), block.group(2)
    cost = int(re.search(r"VeryCogVeryPunkCost = (\d)", code).group(1))
    img2 = Image.new("RGBA", (W - tree, H), (24, 26, 40, 255))
    img.paste(img2, (tree, 0))
    d.rectangle((tree, 0, tree + 1, H), fill=(70, 66, 88, 255))
    # the slot: shut; shut and found; open with the Star of Honor in it. Each with the ordinary one above it
    star, lock, emblem = (Image.open(p).convert("RGBA") for p in ("Content/OldBrassTown/Accessories/StarOfHonor.png", "Content/Equipment/CogpunkSlot_Lock.png", "Content/Equipment/CogpunkSlot_Artifact.png"))
    backs = [Image.open("Content/Equipment/CogpunkSlot_%s.png" % n).convert("RGBA") for n in ("BackDye", "BackVanity", "Back")]
    said = [("From the start", several("SlotLocked", "Equipment"), lock, 1.0), ("Four mechs beaten", [s.format(title, cost) for s in several("SlotResearch", "Equipment")], lock, 1.0), ("Researched", several("SlotName", "Equipment"), emblem, 0.5), ("In use", ["Star of Honor"], star, 1.0)]
    for n, (when, hover, im, strength) in enumerate(said):
        y = 16 + n * 106
        rt.text(img, (tree + 16, y), when, font, GOLD)
        for m, back in enumerate(backs):
            x = tree + 16 + m * 58
            page = back.copy()
            if n < 2:
                page = Image.blend(page, Image.new("RGBA", page.size, (24, 26, 40, 255)), 0.45)
            show = im if n < 2 or m == 2 or n == 2 and m == 1 else Image.open("Content/Equipment/CogpunkSlot_Cog.png").convert("RGBA") if m == 0 else emblem
            show, much = show.copy(), strength if m == 2 or n < 2 else 0.5
            show.putalpha(show.getchannel("A").point(lambda v, q=much: int(v * q)))
            page.alpha_composite(show, (26 - show.width // 2, 26 - show.height // 2))
            img.alpha_composite(page, (x, y + 24))
        rows = [(part, CREAM if m == 0 else GREY) for m, s in enumerate(hover) for part in textwrap.wrap(s, 27)]
        for m, (s, c) in enumerate(rows):
            rt.text(img, (tree + 200, y + 22 + m * 16), s, ImageFont.truetype(rt.FONT, 12), c)
    x, y, _ = pos["VeryCogVeryPunk"]
    say = lambda key: re.compile(r"\n\t%s: (.*)" % key).search(texts, texts.index("\nResearch: {")).group(1)      # noqa: E731
    half = what.index(":") + 1
    box(tree - 8, y + 58, [(title, GOLD), (what[:half], (238, 241, 243)), (what[half:].strip(), (238, 241, 243)), ("", None), (say("Cost").format(cost, 6), GREEN), (say("ClickToResearch"), GREEN)], right=True)
    cx, cy = x + 34, y + 34
    d.polygon(((cx, cy), (cx, cy + 16), (cx + 5, cy + 12), (cx + 12, cy + 12)), fill=(240, 240, 250), outline=(20, 20, 30))
    out = os.path.join(args.out, "%s_equipment-artifact-slot.png" % DATE)
    img.resize((W * 2, H * 2), Image.NEAREST).convert("RGB").save(out, optimize=True)
    print("wrote", out)


SCENES = {"arrival": arrival, "probes": probes, "two": two, "dark": dark, "slot": slot}


def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--vanilla", required=True)
    ap_.add_argument("--trace", nargs="+", required=True)
    ap_.add_argument("--bench", required=True)
    ap_.add_argument("--items", default="", help="the decompiled ItemID.cs, for the slot's picture")
    ap_.add_argument("--only", default="")
    ap_.add_argument("--out", default="docs/media")
    ap_.add_argument("--contacts")
    args = ap_.parse_args()
    last.FRAMES = load_frames("art/templates/terrain_exposure.json")
    for d in (args.out, args.contacts):
        if d:
            os.makedirs(d, exist_ok=True)
    for name in [q for q in args.only.split(",") if q] or SCENES:
        SCENES[name](args)


if __name__ == "__main__":
    main()
