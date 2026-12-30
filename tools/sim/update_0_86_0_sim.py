"""D5 proofs for Cogpunk 0.86.0: plants, insects and slimes burn harder, and the Pyromania node. Run from the repo root:

    python -P tools/sim/update_0_86_0_sim.py --vanilla DIR --trace DIR [--only fire,node] [--out DIR] [--contacts DIR]

--trace: what `tools/server-test --only fire --record` wrote (trace_fire.jsonl: life lost and time left on fire, tick by tick, of real enemies on a real server). --vanilla: vanilla's textures as PNG
(tools/fx-bench, mode xnb).

Writes docs/media/2026-12-28_*:
    combat-fire-burns.gif       the same Hellfire on a zombie, a slime, a hornet and a man-eater; three seconds of it without and with Pyromania
    research-pyromania.png      the node in its place in the tree, with what the window says of it
Left out: sound, the world's light; the flames are drawn here, not vanilla's own dust.
"""
import argparse
import json
import math
import os
import random
import re
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update_0_15_0_sim as rt  # noqa: E402
from update_0_83_0_sim import V, add, big, blit, cached, f, g, halo, last, sheet, turned, words  # noqa: E402

DATE, TPF = "2026-12-28", 3
CREAM = (244, 226, 176)
SCENES = {}


def scene(fn):
    SCENES[fn.__name__.replace("scene_", "")] = fn
    return fn


# ---- burning -----------------------------------------------------------------------------------------------------------------------------------------------------------
FLAME = ((255, 246, 196), (255, 214, 92), (255, 150, 40), (214, 72, 24), (120, 34, 24))


class Fire:
    """Flames as squares that rise, shrink and cool, on the sprites' own grid."""

    def __init__(self, seed):
        self.p, self.rng = [], random.Random(seed)

    def feed(self, x, y, w, h, hard):
        r = self.rng
        for _ in range(3 if hard else 2):
            self.p.append([x + r.uniform(-w / 2, w / 2), y + r.uniform(-h * 0.3, h * 0.5), r.uniform(-0.3, 0.3), -r.uniform(0.9, 1.7), r.uniform(14, 24), 24, r.choice((4, 4, 6))])
        if hard and r.random() < 0.34:                                             # BurnsNPC.Flare: a tall lick
            self.p.append([x + r.uniform(-w * 0.4, w * 0.4), y - h * 0.2, r.uniform(-0.2, 0.2), -r.uniform(1.8, 3.4), r.uniform(22, 32), 32, 8])

    def tick(self):
        for q in self.p:
            q[0], q[1], q[3], q[4] = q[0] + q[2] + math.sin((q[1] + q[4]) * 0.3) * 0.25, q[1] + q[3], q[3] * 0.985, q[4] - 1
        self.p = [q for q in self.p if q[4] > 0]

    def draw(self, img):
        for x, y, _, _, left, life, size in sorted(self.p, key=lambda q: q[4]):
            k = 1 - left / life
            s = max(2, int(size * (1 - k * 0.7)) // 2 * 2)
            c = FLAME[min(4, int(k * 5))]
            add(img, Image.new("RGB", (s, s), c), (int(x) // 2 * 2 - s // 2, int(y) // 2 * 2 - s // 2), 0.85)


def tinted(im, k):
    r, gg, b, a = im.split()
    return Image.merge("RGBA", [c.point([min(255, int(v * m)) for v in range(256)]) for c, m in zip((r, gg, b), k)] + [a])


def cut(im, n, k=0):
    h = im.height // n
    return im.crop((0, k * h, im.width, k * h + h))


@scene
def scene_fire(args):
    with open(os.path.join(args.trace, "trace_fire.jsonl"), encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh]
    Z, w, top, low = 2, 420, 136, 118
    back = last.sky(w, top + low + 4, (40, 38, 70), (118, 84, 104), 6)
    d = ImageDraw.Draw(back)
    d.rectangle((0, top - 20, w, top), fill=(74, 58, 48, 255))
    d.rectangle((0, top - 20, w, top - 18), fill=(112, 88, 62, 255))
    d.rectangle((0, top, w, top + 3), fill=(18, 16, 24, 255))
    d.rectangle((0, top + low - 34, w, top + low + 4), fill=(74, 58, 48, 255))
    d.rectangle((0, top + low - 34, w, top + low - 32), fill=(112, 88, 62, 255))
    zombie, slime = V(args, "NPC_3").crop((0, 0, 38, 46)), tinted(cut(V(args, "NPC_1"), 2), (0.42, 0.66, 1.0))
    hornet, eater = V(args, "NPC_42"), V(args, "NPC_43")
    who = ((52, "a zombie", False), (157, "a slime", True), (262, "a hornet", True), (367, "a man-eater", True))
    fires = [Fire(k) for k in range(6)]
    boxes = [(20, 40), (32, 24), (34, 30), (30, 34), (20, 40), (20, 40)]
    pops, was, shots = [], [0] * 6, []
    n0 = max(r[5][1] for r in rows)                                                 # Pyromania's time, the longer bar
    for t, row in enumerate(rows):
        ground = top - 20
        at = [(52, ground - 22), (157, ground - 12), (262, ground - 40 + round(math.sin(t * 0.09) * 3)), (367, ground - 44 + round(math.sin(t * 0.06) * 2)),
              (112, top + low - 34 - 22), (308, top + low - 34 - 22)]
        for k, (x, y) in enumerate(at):
            if row[k][1] > 0:
                fires[k].feed(x, y, *boxes[k], k in (1, 2, 3))
            fires[k].tick()
            if row[k][0] > was[k]:
                pops.append([x + (k * 7 + row[k][0]) % 17 - 8, y - boxes[k][1] / 2 - 8, 0, str(row[k][0] - was[k])])
                was[k] = row[k][0]
        for q in pops:
            q[1] -= 0.55
            q[2] += 1
        pops = [q for q in pops if q[2] < 26]
        if t % TPF:
            continue
        im = back.copy()
        x, y = at[3]                                                                # the man-eater's vine
        for s in range(0, ground - y, 6):
            q = s / max(1, ground - y)
            cx = 367 + math.sin(q * 3.0 + t * 0.03) * 5 * q
            ImageDraw.Draw(im).rectangle((cx - 2, y + 8 + s, cx + 1, y + 13 + s), fill=(58, 96, 40, 255) if s // 6 % 2 else (82, 128, 52, 255))
        bob = slime.crop((0, 0, slime.width, slime.height))
        for k, pic in ((0, zombie), (1, bob), (2, cut(hornet, max(1, hornet.height // 40), t // 4 % 3)), (3, cached(("eater", t // 8 % 3), lambda: cut(eater, 3, t // 8 % 3))), (4, zombie), (5, zombie)):
            px, py = at[k]
            if k == 3:
                turned(im, pic, (pic.width / 2, pic.height / 2), (px, py), math.pi)
            else:
                blit(im, pic, round(px) - pic.width // 2, (ground if k < 4 else top + low - 34) + 3 - pic.height if k in (0, 1, 4, 5) else round(py) - pic.height // 2)
        for k in range(6):
            if fires[k].p:
                s = 88 if k in (1, 2, 3) else 66
                add(im, halo(s, s, (255, 130, 40)), (at[k][0] - s // 2, at[k][1] - s // 2), 0.42)
            fires[k].draw(im)
        for k, (x, all_) in enumerate(((112, 180), (308, 270))):                      # how long it still burns
            y, left = top + low - 14, row[4 + k][1]
            dr = ImageDraw.Draw(im)
            dr.rectangle((x - 68, y, x + 67, y + 5), fill=(34, 28, 34, 255))
            dr.rectangle((x - 67, y + 1, x - 67 + round(133 * left / n0), y + 4), fill=(255, 158, 48, 255) if left else (34, 28, 34, 255))
            dr.rectangle((x - 67 + round(133 * 180 / n0), y - 1, x - 66 + round(133 * 180 / n0), y + 6), fill=(224, 210, 180, 255))
        out = big(im, Z).convert("RGBA")
        for x, y, age, s in pops:
            words(out, x * Z, y * Z, s, (255, 150, 60), 15)
        for k, (x, name, hard) in enumerate(who):
            words(out, x * Z, (top - 15) * Z, name, CREAM, 16)
            words(out, x * Z, 24, "%d" % row[k][0], (255, 196, 90) if hard else (214, 206, 214), 30 if hard else 26)
        words(out, 12, 4, "life lost to the same Hellfire", CREAM, 15, centre=False)
        for k, (x, name) in enumerate(((112, "3 seconds of fire"), (308, "with Pyromania"))):
            words(out, x * Z, (top + 6) * Z, name, CREAM, 18)
            words(out, x * Z, (top + low - 30) * Z, "%.1f s left" % (row[4 + k][1] / 60) if row[4 + k][1] else "out, after %d life" % row[4 + k][0], (255, 196, 90) if row[4 + k][1] else (190, 184, 200), 16)
        shots.append(out.convert("RGB"))
    g.SLACK["combat-fire-burns"] = 6
    g.save(shots, "combat-fire-burns", args, (20, 40, w * Z - 20, (top + low) * Z - 20))


# ---- the node ----------------------------------------------------------------------------------------------------------------------------------------------------------
ICONS = {"TheBasics": 3509, "MineAndCraft": 11, "Squire": 3800, "DilatedPupils": 236, "Slimed": 23, "Seasoning": 345, "PassiveIncome": 87, "YouBrokeIt": 398, "BuildTerraria2": 1923, "Sparkling": 3069,
         "BetterSparks": 8, "InducedCombustion": 2701, "Pyromania": 2590, "Parry": "Content/MechArmy/Items/CogpunkerManual", "CausesAutism": "Content/Bosses/TrashTr0m/Items/TetanusShot",
         "UnholyCarpentry": "Content/Research/Altar/DemonTable"}


@scene
def scene_node(args):
    """The middle of the main tab as the window lays it out (its steps, frames, hand-drawn links), every secret there already found, the cursor on the new node."""
    ui, code = open(rt.UI, encoding="utf-8").read(), open("Content/Research/ResearchNodes.cs", encoding="utf-8").read()
    k = {n: float(re.search(r"\b" + n + r"\s*=\s*([\d.]+)f?", ui).group(1)) for n in ("LinkWander", "LinkMargin", "LinkHeadAngle", "LinkHeadLength", "LinkMaxSteps", "LinkTaperIn", "LinkTaperOut")}
    sx, sy = (float(re.search(r"%s\([^)]*\) => [^;]*?Clamp\([^,]+, [\d.]+f, ([\d.]+)f\)" % n, ui, re.S).group(1)) for n in ("ColumnStep", "RowStep"))
    texts = open("Localization/en-US_Mods.Cogpunk.hjson", encoding="utf-8").read()
    W, H = 736, 420
    img = Image.new("RGBA", (W, H), (18, 16, 30, 255))
    d, rng = ImageDraw.Draw(img), random.Random(3)
    for _ in range(170):
        x, y, s = rng.randrange(W) & ~1, rng.randrange(H) & ~1, rng.choice((2, 2, 2, 4))
        d.rectangle((x, y, x + s - 1, y + s - 1), fill=rng.choice(((46, 50, 59), (70, 58, 147), (127, 135, 148))))
    pos, cost = {}, {}
    for name in ICONS:
        body = re.search(r"Name = %s,.*?\n\t\t\t\}\);" % name, code, re.S).group(0)
        column, line = (int(re.search(r"%s = (-?\d+)" % w, body).group(1)) for w in ("Column", "Row"))
        pos[name] = (round(140 + column * sx) - 28, round(H / 2 - 6 + line * sy) - 28)
    links = [(m.group(1), o) for m in re.finditer(r"Name = (\w+),(?:(?!Name = ).)*?Links = new\[\] \{ (\w+) \}", code, re.S) for o in [m.group(2)] if m.group(1) in pos and o in pos]
    for shadow in (True, False):
        for i, (a, b) in enumerate(links):
            rt.new_link(d, pos[b], pos[a], rt.LINK_LIT if b == "TheBasics" else rt.LINK_DIM, i * 257 + 5, shadow, k)
    frames = sheet("Content/Research/UI/ResearchNode")
    for name, (x, y) in pos.items():
        img.alpha_composite(frames.crop((0, (s := 2 if name == "TheBasics" else 1 if name in ("Pyromania", "MineAndCraft") else 0) * 58, 56, s * 58 + 56)), (x, y))
        icon = V(args, "Item_%d" % ICONS[name]) if isinstance(ICONS[name], int) else sheet(ICONS[name])
        if name in ("Torch",):
            icon = icon.crop((0, 0, icon.width, icon.width))
        m = min(1.0, 32 / max(icon.size))
        if m < 1:
            icon = icon.resize((max(2, round(icon.width * m)), max(2, round(icon.height * m))), Image.NEAREST)
        if s == 0:
            icon = tinted(icon, (0.55, 0.55, 0.6))
        img.alpha_composite(icon, (x + 28 - icon.width // 2, y + 28 - icon.height // 2))
    # what it says under the cursor
    block = re.search(r"\n\t\tPyromania: \{\n\t\t\tDisplayName: (.*)\n\t\t\tDescription: (.*)\n", texts.replace("\r\n", "\n"))
    say = lambda key: re.search(r"\n\t%s: (.*)" % key, texts.replace("\r\n", "\n")[texts.replace("\r\n", "\n").index("\nResearch: {"):]).group(1)      # noqa: E731
    points = int(re.search(r"Name = Pyromania,.*?Cost = (\d)", code, re.S).group(1))
    rows = [(block.group(1), (223, 185, 78)), (block.group(2), (238, 241, 243)), ("", None), (say("Cost").format(points, 3), (140, 228, 88)), (say("Requires").format("The Basics"), (140, 228, 88)), ("", None),
            (say("ClickToResearch"), (140, 228, 88))]
    font = ImageFont.truetype(rt.FONT, 15)
    x, y = pos["Pyromania"][0] + 44, pos["Pyromania"][1] + 44
    wide = max(int(d.textlength(s, font=font)) for s, _ in rows) + 24
    box = Image.new("RGBA", (wide, len(rows) * 19 + 16), (28, 30, 58, 238))
    ImageDraw.Draw(box).rectangle((0, 0, box.width - 1, box.height - 1), outline=(92, 100, 160, 255), width=2)
    img.alpha_composite(box, (x, y))
    for i, (s, c) in enumerate(rows):
        if s:
            rt.text(img, (x + 12, y + 8 + i * 19), s, font, c)
    cx, cy = pos["Pyromania"][0] + 34, pos["Pyromania"][1] + 32
    d = ImageDraw.Draw(img)
    d.polygon(((cx, cy), (cx, cy + 16), (cx + 5, cy + 12), (cx + 12, cy + 12)), fill=(240, 240, 250), outline=(20, 20, 30))
    out = os.path.join(args.out, "%s_research-pyromania.png" % DATE)
    img = img.resize((W * 2, H * 2), Image.NEAREST).convert("RGB")
    img.save(out, optimize=True)
    print("wrote", out, img.size)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--vanilla", required=True)
    a.add_argument("--trace", required=True)
    a.add_argument("--only", default="")
    a.add_argument("--out", default="docs/media")
    a.add_argument("--contacts", default="")
    args = a.parse_args()
    f.base.DATE = DATE
    for n in (args.only.split(",") if args.only else SCENES):
        SCENES[n](args)


if __name__ == "__main__":
    main()
