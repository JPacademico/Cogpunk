"""Cogpunk 0.87.0: the Lethal Learning Mechanism. His fight of that version, its scenes and their GIFs went with 0.88.0; what is left is what `update_0_88_0_sim.py` uses, too (a recorded scene with its night, its ground
and its players, his debris, the captions, the GIF with only what changes from picture to picture), and the still of his things. Run from the repo root:

    python -P tools/sim/update_0_87_0_sim.py --vanilla DIR [--out DIR]

--vanilla: vanilla's textures as PNG.
"""
import argparse
import json
import math
import os
import random
import sys
import tempfile

from PIL import Image, ImageChops, ImageDraw, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import armor_preview as ap  # noqa: E402
import update_0_80_0_sim as last  # noqa: E402
from terrain import load_frames  # noqa: E402
from update_0_75_0_sim import words  # noqa: E402

DATE, EVERY = "2026-12-28", 3
BOSS = "Content/Bosses/LethalLearningMechanism/"
SHEETS = ["LethalLearningMechanism", "LethalLearningMechanism_Glow", "MindEye", "MindCable", "MindClaw", "Projectiles/TypedKey", "Projectiles/SynapseNet", "Projectiles/WireGate"]
CREAM = (244, 232, 200)
TURN = 26
SETS = ((43, 24, 23), (46, 27, 26))                                                # Hallowed and Frost armor: who fights him at this point of the game
STRIP = 32


def V(args, name):
    return Image.open(os.path.join(args.vanilla, name + ".png")).convert("RGBA")


def person(args, who, face, frame=5, tint=None):
    """A stand-in in vanilla's armor, in the air."""
    key = (who, face, frame)
    if key not in person.kept:
        h, b, l = SETS[who % 2]
        parts = [ap.load_frames(os.path.join(args.vanilla, "Armor_%s_%d.png" % (n, k)), 1)[0] for n, k in (("Head", h), ("Body", b), ("Legs", l))]
        im = ap.compose(*parts, frame, [0] * 20)
        person.kept[key] = im if face > 0 else ImageOps.mirror(im)
    return person.kept[key]


person.kept = {}


class Scene:
    """One recorded scene: its rows, and its pictures once the bench has put them together."""

    def __init__(self, args, name):
        self.args, self.name = args, name
        homes = [d for d in args.trace if os.path.exists(os.path.join(d, "trace_mind_%s.jsonl" % name))]
        if not homes:
            sys.exit("no trace of " + name)
        home = max(homes, key=lambda d: os.path.getmtime(os.path.join(d, "trace_mind_%s.jsonl" % name)))        # the newest
        self.rows = [json.loads(q) for q in open(os.path.join(home, "trace_mind_%s.jsonl" % name), encoding="utf-8")]
        self.film = open(os.path.join(home, "mind_%s.cmd" % name), encoding="utf-8").read().split("F\n")[1:]
        self.dir = tempfile.mkdtemp(prefix="mind_")

    def ground(self, w, h):
        """A night over a plain, still; stars and a far ridge."""
        im = last.sky(w, h, (15, 17, 38), (44, 44, 84), 8)
        if self.rows[0]["floor"] > h + 2000:
            return im.convert("RGB")
        d = ImageDraw.Draw(im)
        for k in range(70):
            x, y = (k * 7919) % w, (k * 104729) % int(h * 0.62)
            d.rectangle((x // 2 * 2, y // 2 * 2, x // 2 * 2 + 1, y // 2 * 2 + 1), fill=(150, 156, 196, 255) if k % 5 == 0 else (86, 90, 132, 255))
        floor = int(self.rows[0]["floor"])
        for x in range(0, w, 4):
            top = floor - 54 - int(26 * math.sin(x / 97.0) + 18 * math.sin(x / 41.0 + 1.3)) // 4 * 4
            d.rectangle((x, top, x + 3, floor), fill=(28, 30, 58, 255))
        left = self.rows[0]["left"]
        cols, off = w // 16 + 3, int(left % 16)
        land = last.Land([floor // 16] * cols, h // 16 + 2, V(self.args, "Tiles_2"), V(self.args, "Tiles_0"), 0.5)
        im.alpha_composite(land.img.crop((off, 0, min(land.img.width, off + w), h)), (0, floor % 16))
        return im.convert("RGB")


# ---- the GIF -----------------------------------------------------------------------------------------------------------------------------------------------------------
def table(im, colours, keep):
    """A palette for `im`; `keep`: colours it needs however few pixels have them (a stone's blue cuts in a hall of green and red went gold: 0.98.0)."""
    own = im.quantize(colours - len(keep), method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    if not keep:
        return own
    flat = (own.getpalette() or [])[:3 * (colours - len(keep))] + [v for c in keep for v in c]
    out = Image.new("P", (1, 1))
    out.putpalette(flat + flat[-3:] * (256 - len(flat) // 3))
    return out


def write(args, frames, name, slack=7, tpf=EVERY, colours=200, keep=()):
    """Each frame only what has changed from what is shown, in colours of its own. What hasn't is marked with a colour nothing else has: Pillow compares each frame with the one before it and drops what looks the same
    at its edges, and with black for a mark whatever turned black there was dropped, too, and stayed on the screen (0.89.1: a third eye in the blackout that isn't in the game)."""
    path = "%s/%s_%s.gif" % (args.out, DATE, name)
    first = table(frames[0], colours, keep)
    out, shown = [frames[0].quantize(palette=first, dither=Image.Dither.NONE) if keep else first], frames[0].copy()
    for q in frames[1:]:
        r, g, b = ImageChops.difference(q, shown).split()
        same = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v <= slack else 0)
        other = ImageChops.invert(same)
        box = other.getbbox() or (0, 0, 1, 1)
        moved = q.crop(box)
        moved.paste((0, 0, 0), (0, 0), same.crop(box))
        step = q.quantize(palette=table(moved, colours, keep), dither=Image.Dither.NONE)
        step.paste(255, (0, 0), same)
        step.putpalette(((step.getpalette() or []) + [0] * 768)[:765] + [255, 0, 254])
        out.append(step)
        shown.paste(q, (0, 0), other)
    out[0].save(path, save_all=True, append_images=out[1:], duration=tpf * 1000 // 60, loop=0, optimize=False, disposal=1, transparency=255)
    print("%s: %d frames, %.1f s, %.2f MB" % (path, len(out), len(out) * tpf / 60, os.path.getsize(path) / 1e6))
    if args.contacts:
        contact(args, frames, name)


def contact(args, frames, name, cells=20, across=4, wide=480):
    pics = [frames[round(k * (len(frames) - 1) / (cells - 1))] for k in range(cells)]
    pics = [p.resize((wide, p.height * wide // p.width), Image.BOX) for p in pics]
    w, h = pics[0].size
    page = Image.new("RGB", (across * (w + 4), -(-len(pics) // across) * (h + 4)), (90, 90, 90))
    for k, q in enumerate(pics):
        page.paste(q, (k % across * (w + 4), k // across * (h + 4)))
    page.save(os.path.join(args.contacts, name + ".png"))


# ---- what each GIF shows ---------------------------------------------------------------------------------------------------------------------------------------------------
def strip(frames, say, size=16):
    """A line under the picture, outside of the game's screen."""
    out = []
    for k, im in enumerate(frames):
        page = Image.new("RGB", (im.width, im.height + STRIP), (20, 18, 27))
        page.paste(im, (0, 0))
        words(page, im.width / 2, im.height + 6, say(k), CREAM, size)
        out.append(page)
    return out


def pieces(scene, names, burst, speed, seed):
    """The mod's own debris (Throw in LethalLearningMechanism.Visuals), falling as vanilla's gores do."""
    dice = random.Random(seed)
    sheet = [Image.open(BOSS + "Gores/%s.png" % n).convert("RGBA") for n in names]
    at = next(k for k, q in enumerate(scene.rows) if q["phase"] in ("Tear", "Dying") and q["timer"] >= burst)
    x, y = scene.rows[at]["him"]
    flying = []
    for im in sheet:
        a = dice.uniform(0, math.tau)
        v = speed * dice.uniform(0.6, 1.2)
        flying.append([im, x + math.cos(a) * 80, y + math.sin(a) * 70, math.cos(a) * v, math.sin(a) * v - 2, 0.0])

    def over(k, row, top):
        if k < at:
            return
        for q in flying:
            for _ in range(EVERY if k > at else 1):
                q[4] += 0.2
                q[1] += q[3]
                q[2] += q[4]
                q[5] += q[3] * 0.1
                if q[2] > row["floor"] - 12:
                    q[2], q[3], q[4] = row["floor"] - 12, q[3] * 0.9, 0.0
            im = q[0].rotate(-math.degrees(q[5]) if q[2] < row["floor"] - 12 else 0, Image.NEAREST, expand=True)
            if 0 <= q[1] < top.width + 40 and -40 < q[2] < top.height:
                paste(top, im, int(q[1] - im.width / 2), int(q[2] - im.height / 2))
    return over


def paste(page, im, x, y):
    """alpha_composite that may hang over an edge."""
    box = (max(0, -x), max(0, -y), min(im.width, page.width - x), min(im.height, page.height - y))
    if box[2] > box[0] and box[3] > box[1]:
        page.alpha_composite(im.crop(box), (x + box[0], y + box[1]))


def icon(args, name, most=0):
    """An item's picture: vanilla's by its number, ours by its path; a soul's first frame."""
    key = (name, most)
    if key not in icon.kept:
        im = (V(args, "Item_" + name) if name.isdigit() else Image.open(name + ".png")).convert("RGBA")
        if im.height > im.width * 2.5:
            im = im.crop((0, 0, im.width, im.height // {"Item_965": 1}.get("Item_" + name, 48 if "Orbullom" in name else 4)))
        if most and max(im.size) > most:
            k = most / max(im.size)
            im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.BOX)
        icon.kept[key] = im
    return icon.kept[key]


icon.kept = {}


def things(args):
    """A still: how the bestiary shows him, his bar, what calls him, and his soul beside the other three, with every recipe that asks for it."""
    from update_0_47_0_sim import draw_bar
    page = Image.new("RGBA", (1230, 690), (30, 29, 40, 255))
    ink, pale, d = (190, 184, 206), CREAM, ImageDraw.Draw(page)
    book = Image.open(BOSS + "LethalLearningMechanism_Bestiary.png").convert("RGBA")
    book = book.resize((book.width // 2, book.height // 2), Image.NEAREST).resize((book.width // 2 * 3, book.height // 2 * 3), Image.NEAREST)
    page.alpha_composite(book, (16, 8))
    left = 500

    def put(name, x, y, zoom=2):
        """Its middle at x, y."""
        im = icon(args, name)
        im = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
        page.alpha_composite(im, (x - im.width // 2, y - im.height // 2))

    bar = Image.new("RGBA", (520, 60))
    draw_bar(bar, (0, 0), Image.open("Content/Bosses/BossBars/LethalLearningMechanismBossBar.png").convert("RGBA"), Image.open(BOSS + "LethalLearningMechanism_Head_Boss.png").convert("RGBA"), 61000, 84000)
    page.alpha_composite(bar, (left + 90, 14))

    mine = BOSS + "Items/"
    words(page, left, 96, "The Mechanical Brain calls him at night", pale, 17, centre=False)
    put(mine + "MechanicalBrain", left + 50, 158, 2)
    words(page, left + 100, 148, "=", pale, 20, centre=False)
    for k, (n, much) in enumerate((("22", 5), ("520", 3), ("521", 3), ("530", 20), ("Content/Scrap/Items/RustedCog", 10))):
        x = left + 160 + k * 96
        put(n, x, 156)
        words(page, x + 28, 166, "%d" % much, ink, 16, centre=False)
    words(page, left, 208, "iron or lead bars, Souls of Light and Night, wire, Rusted Cogs, at a Mythril or Orichalcum Anvil", ink, 14, centre=False)

    words(page, left, 256, "Four mechanical bosses, four souls", pale, 17, centre=False)
    for k, (n, who) in enumerate((("548", "Might"), ("549", "Sight"), ("547", "Fright"), (mine + "SoulOfInsight", "Insight"))):
        x = left + 60 + k * 150
        put(n, x, 322, 3)
        words(page, x, 366, who, (255, 214, 96) if k == 3 else ink, 16)

    words(page, left, 416, "Every recipe with the other three now asks for Insight, too", pale, 17, centre=False)
    for k, (n, who, much) in enumerate((("675", "True Night's Edge", 20), ("579", "Drax", 1), ("990", "Pickaxe Axe", 1), ("935", "Avenger Emblem", 5), ("Content/Mechanist/Accessories/AdvancedContainer", "Advanced Container", 1))):
        x = left + 66 + k * 146
        put(n, x, 492, 2 if n != "675" else 1)
        words(page, x, 542, who, ink, 13)
        put(mine + "SoulOfInsight", x - 14, 578, 1)
        words(page, x + 4, 568, "x%d" % much, (255, 214, 96), 15, centre=False)
    put(mine + "LethalLearningMechanismBag", left + 40, 646, 2)
    words(page, left + 84, 636, "25 to 40 Souls of Insight, 20 to 35 Hallowed Bars, for every player", ink, 15, centre=False)
    d.line((left - 24, 20, left - 24, 670), fill=(70, 66, 88), width=2)
    path = "%s/%s_boss-lethal-learning-mechanism-soul.png" % (args.out, DATE)
    page.convert("RGB").save(path)
    print(path, page.size)


def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--vanilla", required=True)
    ap_.add_argument("--out", default="docs/media")
    args = ap_.parse_args()
    last.FRAMES = load_frames("art/templates/terrain_exposure.json")
    os.makedirs(args.out, exist_ok=True)
    things(args)


if __name__ == "__main__":
    main()
