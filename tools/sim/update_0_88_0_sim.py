"""D5 proofs for Cogpunk 0.88.0: the Lethal Learning Mechanism's new fight (Shocked!: update_0_91_0_sim.py). Run from the repo root:

    python -P tools/sim/update_0_88_0_sim.py --vanilla DIR --trace DIR [DIR ...] --bench FILE [--only ...] [--out DIR] [--contacts DIR]

--trace: what `tools/server-test --only mind --record` wrote (mind_<scene>.cmd, trace_mind_<scene>.jsonl). Nothing of him is imitated here: his fight is the mod's own code on a real server, and every sprite of him and
his shots, every box his shaders fill, is a call his own drawing code made there, laid down again by the game's graphics library (--bench: tools/fx-bench, mode replay) with the mod's own screen shader over it. This file
adds what isn't his: the night, the ground, the players (and, on those he holds, the claw before them, their bones and arcs, from the mod's own sheets), the captions, his rags. A scene wider than a picture can be is
shown at half its size: every pixel of the art is one pixel then. --vanilla: vanilla's textures as PNG. Left out: sound, dust, the world's light on the ground.
"""
import argparse
import json
import math
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import shock_arcs as sa  # noqa: E402
import update_0_80_0_sim as last  # noqa: E402
import update_0_87_0_sim as before  # noqa: E402
from terrain import load_frames  # noqa: E402
from update_0_75_0_sim import words  # noqa: E402

DATE, EVERY = "2026-12-29", 3
BOSS, FXS = before.BOSS, "Assets/Effects/"
SHEETS = before.SHEETS + ["../../../Assets/Effects/SoftHalo", "MindProbe", "MindProbe_Glow", "MindProbeWires"]        # in the order of MindArt.Names (the probes since 0.89.0)
ELECTRIC = "Content/Electric/Electrocuted_"
JOLT = 56                                                                          # LethalLearningMechanism.JoltAt
before.DATE = DATE


class Scene(before.Scene):
    def held(self, top, n, face, hold):
        """Somebody in a claw: shaken by the current, their bones and the arcs as ElectrocutedLayer draws them, the claw before them as MindClawLayer does."""
        x, y, cx, cy, ticks = hold
        im = before.person(self.args, n, face, 5)
        shocked = ticks >= JOLT
        if shocked and (ticks - JOLT) < 26 and (ticks - JOLT) // 4 % 2 == 0:
            dark = Image.new("RGBA", im.size, (10, 10, 14, 255))
            dark.putalpha(im.getchannel("A"))
            bones = Image.open(ELECTRIC + "Bones.png").convert("RGBA")
            bones = bones if face > 0 else ImageOps.mirror(bones)
            dark.alpha_composite(bones, ((im.width - bones.width) // 2, (im.height - bones.height) // 2))
            im = dark
        elif shocked:
            im = Image.blend(im, Image.composite(Image.new("RGBA", im.size, (180, 220, 255, 255)), im, im.getchannel("A")), 0.35)
        im = im.rotate(-5 * face if shocked and ticks % 6 < 3 else 5 * face if shocked else 7 * math.sin(ticks * 0.21), Image.NEAREST, expand=True)
        before.paste(top, im, int(x - im.width / 2), int(y + 21 + 2 - 29 - im.height / 2))
        if shocked and not ((ticks - JOLT) < 26 and (ticks - JOLT) // 4 % 2 == 0):                  # nothing over the bones: they must read in a blink
            half, since = sa.outline(20, 42), ticks - JOLT
            sa.draw(top, int(x), int(y), half, sa.lap(half, n, since, ticks) if since < sa.ROUND_TICKS else sa.crawl(half, n, 2, sa.HELD_PERIOD, ticks))
        claw = Image.open(BOSS + "MindClaw.png").convert("RGBA").crop((cx, cy, cx + 72, cy + 72))
        before.paste(top, claw, int(x - 36), int(y - 36))

    def film_of(self, size, first=0, end=None, over=None):
        """Every picture through the bench, a few at a time side by side."""
        w, h = size
        self.first, self.end = first, end or len(self.film)
        self.ground(w, h).save(os.path.join(self.dir, "ground.png"))
        head = ["T\t%d\t%s" % (k, os.path.abspath(BOSS + n + ".png")) for k, n in enumerate(SHEETS)]
        Image.new("RGBA", (1, 1), (255, 255, 255, 255)).save(os.path.join(self.dir, "white.png"))
        head.append("T\t%d\t%s" % (len(SHEETS), os.path.join(self.dir, "white.png")))
        head += ["A\t%s\t%s" % (n, os.path.abspath(FXS + n + ".fxc")) for n in ("MindArc", "MindBeam")] + ["N\t" + os.path.abspath(FXS + "PlasmaNoise.png")]
        turn, lines = 0.0, []
        q = lambda v: ",".join("%.4f" % a for a in v)                              # noqa: E731
        for k, (row, film) in enumerate(zip(self.rows, self.film)):
            turn = max(0.0, min(1.0, turn + (EVERY if row["up"] else -EVERY) / before.TURN))
            row["turn"] = turn
            if not self.first <= k < self.end:
                continue
            world, _, dark = film.partition("K\t")
            part = ["F\t%d\t%d\t%s" % (w, h, os.path.join(self.dir, "ground.png")), world.rstrip("\n")]
            top = Image.new("RGBA", (w, h))
            for n, (x, y, face, hold) in enumerate(row["players"]):
                if hold:
                    self.held(top, n, face, hold)
                    continue
                im = before.person(self.args, n, face, 0 if abs(y + 21 - row["floor"]) < 4 else 5)
                before.paste(top, im, int(round(x)) - 20, int(round(y)) + 21 + 2 - 58)
            if over:
                over(k, row, top)
            top.save(os.path.join(self.dir, "top%d.png" % k))
            part.append("P\t" + os.path.join(self.dir, "top%d.png" % k))
            if turn > 0 or row["glitch"] > 0.01 or row["broken"][3] > 0.01 or row["other"][3] > 0.01 or row["hand"][3] > 0.01:
                part.append("X\t%s\tTechnique1\tuTurn=%.4f\tuBreak=%.4f\tuBeat=%d\tuSpot=%s\tuOther=%s\tuHand=%s\tuViewTopLeft=0,0\tuViewSize=%d,%d" % (os.path.abspath(FXS + "MindGlitch.fxc"), turn, row["glitch"],
                            row["t"] // 3 % 977, q(row["broken"]), q(row["other"]), q(row["hand"]), w, h))
            if dark:
                cover, _, eye = dark.partition("\n")
                part += ["K\t" + cover, eye.rstrip("\n")]
            part.append("E\t" + os.path.join(self.dir, "out%d.png" % k))
            lines.append("\n".join(p for p in part if p))
        path = os.path.join(self.dir, "film.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(head + lines))
        done = subprocess.run([self.args.bench, "replay", path], capture_output=True, text=True, cwd=os.path.dirname(self.args.bench))
        if done.returncode or not os.path.exists(os.path.join(self.dir, "out%d.png" % (self.end - 1))):
            sys.exit("the bench failed on %s: %s" % (self.name, done.stderr[-900:]))
        for k in range(self.first, self.end):
            yield Image.open(os.path.join(self.dir, "out%d.png" % k)).convert("RGB")


SIZE = {"words": (1600, 900), "net": (1920, 940), "follow": (1600, 900), "spin": (1600, 900), "snipe": (1600, 900), "grab": (1000, 700), "graball": (1100, 760), "invert": (1600, 1000), "dark": (1600, 900), "swap": (1600, 900), "blink": (1600, 900),
        "hand": (800, 450), "split": (1400, 800), "two": (1920, 940), "trade": (1400, 800), "copyend": (1200, 760), "death": (800, 500), "eye": (330, 330), "intro": (800, 480)}


def shot(args, name, half=True, crop=None, first=0, end=None, over=None):
    """A scene's pictures, at half its size when it is a wide one."""
    q, out = Scene(args, name), []
    for im in q.film_of(SIZE[name], first, end, over):
        if crop:
            im = im.crop(crop)
        out.append(im.resize((im.width // 2, im.height // 2), Image.NEAREST) if half else im)
    return q, out


def tags(k, row, top):
    for n, (x, y, *_) in enumerate(row["players"]):
        words(top, x, y - 66, "ABCD"[n], (255, 214, 96) if n == 0 else (120, 214, 255), 30)


def whom(k, row, top):
    """Over each of the two: who it is, and whom it is after."""
    tags(k, row, top)
    for at, who, name, tone in ((row["him"], row["after"][0], "he", (255, 150, 130)), (row["copy"], row["after"][1], "the duplicate", (190, 170, 255))):
        if at and 0 <= who < 4:
            words(top, at[0], max(4, at[1] - 150), "%s, after %s" % (name, "ABCD"[who]), tone, 26)


def put(args, frames, name, slack=7, colours=200):
    before.write(args, frames, "boss-lethal-learning-mechanism-" + name, slack=slack, colours=colours)


def timed(rows, said):
    """The caption for each picture: the last whose tick has come."""
    return lambda k: [text for at, text in said if rows[k]["t"] >= at][-1]


def part(args, name, said, first=0, end=None, over=None, half=True, crop=None):
    q, frames = shot(args, name, half, crop, first, end, over)
    return before.strip(frames, timed(q.rows[first:end], said))


def words_(args):
    put(args, part(args, "words", [(0, "His words: a line as wide as the screen, and it keeps over you while he writes"), (76, "The spaces are the way through. At somebody who flies they come up from below, too"), (150, "Or from a side; each time in another order")]), "words")


def net(args):
    put(args, part(args, "net", [(0, "The net now covers the whole screen, for everybody in it"), (84, "First a signal runs along each line, then lightning follows it")], over=tags), "net")


def beam(args):
    frames = part(args, "follow", [(0, "The beam, from any direction: 1. it turns after you")], first=7, end=60)
    frames += part(args, "spin", [(0, "2. two or three of them turn round him")], first=9, end=70)
    frames += part(args, "snipe", [(0, "3. he turns up somewhere, looks and fires, at somebody else each time")], first=4, end=88, over=tags)
    put(args, frames, "beam")


def grab(args):
    frames = part(args, "grab", [(0, "With others: one tentacle for each of you, four at the most"), (98, "Whoever is caught is drawn in and can do nothing, and nothing else can hurt them"), (152, "Then the current runs through the tentacles: three shocks"), (208, "and he throws them away")], first=4, end=78,
                  half=False, crop=(50, 0, 950, 640))
    frames += part(args, "graball", [(0, "Alone: all eight of them go for you"), (112, "All eight again. One is enough to catch you")], first=4, end=88, half=False, crop=(160, 30, 1060, 670))
    put(args, frames, "grab", slack=9, colours=160)


def upside(args):
    put(args, part(args, "invert", [(0, "Upside down: first everybody is brought to one place"), (64, "Five gates, each with its opening somewhere else; the lights ahead of it show where"), (300, "They go through you: one hard hit, no dragging")], first=2, end=170, crop=(60, 40, 1540, 940),
                   over=lambda k, row, top: tags(k, row, top) if row["timer"] < 50 and row["phase"] == "Invert" else None), "upside-down", slack=11, colours=128)


def dark(args):
    put(args, part(args, "dark", [(0, "Blackout: only his eye, and the players' own small ones"), (112, "He comes five times, at another player each time, with all of his brain"), (400, "and the lights are back")]), "blackout", slack=1)


def tricks(args):
    frames = part(args, "blink", [(0, "Tricks at any moment: he blinks behind you, also in the middle of an attack")], first=10, end=54)
    frames += part(args, "swap", [(0, "Two players change places, no tentacles needed; both keep their speed")], first=10, end=50, over=tags)
    q, hand_ = shot(args, "hand", half=False, end=40)
    frames += before.strip(hand_, lambda k: "What you hold changes places with something else you carry")
    put(args, frames, "tricks")


def duplicate(args):
    rags = before.pieces(Scene(args, "split"), ["Mind_Skin%d" % k for k in range(6)], 78, 9, 5)
    frames = part(args, "split", [(0, "Half his life: the skin tears off"), (118, "and there are two of him, shuffled like cups"), (232, "The false one has six tentacles. Alone, you are only fooled by it")], first=20, over=rags)
    frames += part(args, "trade", [(0, "As long as it lives, the two change places again and again")], first=3, end=66)
    put(args, frames, "duplicate")


def two(args):
    put(args, part(args, "two", [(0, "With more players the duplicate attacks too, but never the one he is after")], end=124, over=whom), "two-of-him", slack=11, colours=128)


def arrival(args):
    q = Scene(args, "intro")
    said = [(62, "he comes in as a picture does on a bad screen"), (96, "starting up..."), (132, "looks round..."), (148, "...and finds you"), (999, "Lethal Learning Mechanism")]
    before.write(args, before.strip(q.film_of(SIZE["intro"]), lambda k: next(t for n, t in said if q.rows[k]["timer"] < n and q.rows[k]["phase"] == "Intro" or n == 999)), "boss-lethal-learning-mechanism-arrival")


def eye(args):
    q = Scene(args, "eye")
    before.write(args, before.strip([im.resize((im.width * 2, im.height * 2), Image.NEAREST) for im in q.film_of(SIZE["eye"])], lambda k: q.rows[k]["what"], 19), "boss-lethal-learning-mechanism-eye")


def end(args):
    q, late = Scene(args, "death"), []
    blast = next(k for k, r in enumerate(q.rows) if r["phase"] == "Dying" and r["timer"] >= 206)
    wreck = before.pieces(q, ["Mind_Plate%d" % k for k in range(6)] + ["Mind_Barrel", "Mind_Barrel", "Mind_RimLeft", "Mind_RimRight"], 206, 11, 9)
    for k, im in enumerate(q.film_of(SIZE["death"], over=wreck)):
        t = 1 - (k - blast) * EVERY / 26
        late.append(Image.blend(im, Image.new("RGB", im.size, (255, 255, 255)), 0.95 * t * t) if k >= blast and t > 0 else im)
    before.write(args, before.strip(late, lambda k: "His end: panic, a blue screen, and off" if k < blast else "His end"), "boss-lethal-learning-mechanism-end")


SCENES = {"words": words_, "net": net, "beam": beam, "grab": grab, "upside": upside, "dark": dark, "tricks": tricks, "duplicate": duplicate, "two": two, "arrival": arrival, "eye": eye, "end": end}


def main():
    ap_ = argparse.ArgumentParser()
    ap_.add_argument("--vanilla", required=True)
    ap_.add_argument("--trace", nargs="+", required=True)
    ap_.add_argument("--bench", required=True)
    ap_.add_argument("--only", default="")
    ap_.add_argument("--out", default="docs/media")
    ap_.add_argument("--contacts")
    ap_.add_argument("--look", help="only a sheet of each scene's pictures, into this folder")
    ap_.add_argument("--full", help="scene:row,row...: those pictures in full, into --look")
    args = ap_.parse_args()
    last.FRAMES = load_frames("art/templates/terrain_exposure.json")
    for d in (args.out, args.contacts, args.look):
        if d:
            os.makedirs(d, exist_ok=True)
    only = [q for q in args.only.split(",") if q]
    if args.full:
        name, _, rows = args.full.partition(":")
        rows = [int(q) for q in rows.split(",")]
        q = Scene(args, name)
        for k, im in zip(range(rows[0], rows[-1] + 1), q.film_of(SIZE[name], rows[0], rows[-1] + 1)):
            if k in rows:
                im.save(os.path.join(args.look, "%s_%d.png" % (name, k)))
        return
    if args.look:
        args.contacts = args.look
        for name in only or SIZE:
            before.contact(args, list(Scene(args, name).film_of(SIZE[name])), name, cells=16, across=4, wide=480)
            print(name)
        return
    for name in only or SCENES:
        SCENES[name](args)


if __name__ == "__main__":
    main()
