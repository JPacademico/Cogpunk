"""D5 proofs for Cogpunk 0.77.0: the Salamancer's new attacks and the rouba-brisa on walls and ceilings. As in 0.75.0's (update_0_75_0_sim.py, whose place, light and
drawing this uses) nothing moves by itself: every position, state, shot and hit was written down tick by tick by the mod's own code on a dedicated server
(tools/server-test --only facility --record; COGTEST_PART=attacks and walls). Run from the repo root:

    python -P tools/sim/update_0_77_0_sim.py --trace DIR --vanilla DIR [--only fan,bite,...] [--out DIR] [--contacts DIR]

Writes docs/media/2026-12-25_*:
    boss-salamancer-tail-fan.gif       the sweep and its fan of six, both kinds
    boss-salamancer-bubble.gif         the bubble: burped, adrift, burst by itself; another one, shot down
    boss-salamancer-bite.gif           the lunge: missed; then caught, shaken, thrown into the basin
    boss-salamancer-dive.gif           somebody across the hall: into the near basin, out of the far one
    boss-salamancer-plates-laser.gif   her plates fill, the shield, the breath
    boss-salamancer-shout.gif          the four patterns
    facility-rouba-brisa-walls.gif     up a wall, along the ceiling, and down on somebody

and, asked for by name (--only intro,walk,death,current,irradiated-zombie,rouba-brisa,...), the scenes of update_0_75_0_sim.py, lighter by the same writer.
Left out: sound, the planes' parallax, part of the dust.
"""
import argparse
import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update_0_75_0_sim as f  # noqa: E402
from update_0_74_0_sim import table_of  # noqa: E402
from update_0_75_0_sim import (BOSS_HOME, NPCS, S, TPF, Piece, Place, Shot, Walker, add, blit, cached, cell_at, consts, draw_shot, events, fight, halo, light_of, lit, rows_of,  # noqa: E402
                               sheet, snap, words)

GREEN, WHITE = (178, 240, 0), (235, 255, 190)
BB = consts(BOSS_HOME + "RadiationBubble.cs")
SCENES = {}


SLACK = {}                                                    # how far a pixel may be from what is shown and still stay (0-255 a channel), by picture
HALF = ("boss-salamancer-shout", "boss-salamancer-dive")      # the whole hall: a pixel of the art to a pixel here


def save(frames, name, args, focus=(200, 60, 900, 480), cells=20, across=4, zoom=1):
    """The GIF (each frame only what has changed from what is shown, in a palette of its own: 0.74.0's way, with some slack so that a light that breathes costs
    nothing), and twenty of its pictures on one sheet."""
    slack = SLACK.get(name, 9)
    if name in HALF:
        frames = [q.resize((q.width // 2, q.height // 2), Image.NEAREST) for q in frames]
        focus = tuple(v // 2 for v in focus)
    path = "%s/%s_%s.gif" % (args.out, f.base.DATE, name)
    out = [frames[0].quantize(palette=table_of((frames[0].crop(focus), 150), (frames[0], 105)), dither=Image.Dither.NONE)]
    shown = frames[0].convert("RGB").copy()
    for q in frames[1:]:
        r, g, b = ImageChops.difference(q, shown).split()
        same = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v <= slack else 0)
        other = ImageChops.invert(same)
        box = other.getbbox() or (0, 0, 1, 1)
        moved = q.crop(box)
        moved.paste((0, 0, 0), (0, 0), same.crop(box))
        step = q.quantize(palette=table_of((moved, 255)), dither=Image.Dither.NONE)
        step.paste(255, (0, 0), same)
        out.append(step)
        shown.paste(q, (0, 0), other)
    out[0].save(path, save_all=True, append_images=out[1:], duration=TPF * 1000 // 60, loop=0, optimize=False, disposal=1, transparency=255)
    print("%s: %d frames, %.1f s, %.2f MB" % (path, len(out), len(out) * TPF / 60, os.path.getsize(path) / 1e6))
    if args.contacts:
        im, pics = Image.open(path), []
        for k in range(cells):
            im.seek(round(k * (im.n_frames - 1) / (cells - 1)))
            p = im.convert("RGB")
            pics.append(p if name in HALF else p.resize((im.width // 2, im.height // 2), Image.BOX))
        w, h = pics[0].size
        page = Image.new("RGB", (across * (w + 4), -(-len(pics) // across) * (h + 4)), (90, 90, 90))
        for k, q in enumerate(pics):
            page.paste(q, (k % across * (w + 4), k // across * (h + 4)))
        page.save(os.path.join(args.contacts, name + ".png"))


f.save = save                                                 # `fight` writes with it too


def scene(fn):
    SCENES[fn.__name__.replace("scene_", "").replace("_", "-")] = fn
    return fn


# ================================================================================================
# the bubble
# ================================================================================================
def bubbles(sh, n, row):
    """RadiationBubble.PreDraw."""
    for b in row["n"]:
        if b["k"] != "RadiationBubble":
            continue
        clock = b["a"][1]
        grow, left = S["BurpGrow"], S["BurpGrow"] + BB["DriftTicks"] - clock
        grown = min(1.0, clock / grow)
        frame = min(4, int(grown * 5)) if clock < grow else 5 + int(clock) // 6 % 8
        last = 1 - max(0, left) / BB["LastTicks"] if left < BB["LastTicks"] else 0.0
        x, y = sh.at(b["x"], b["y"] - b["h"] / 2)
        x, y = round(x) + (2 if last > 0 and int(clock) // 2 % 2 == 0 else 0), round(y)
        pulse = 0.5 + 0.5 * math.sin(clock * (0.12 + 0.35 * last))
        size = int(60 + 130 * grown + 50 * last) // 6 * 6
        add(sh.img, halo(size, size, (80, 210, 10)), (x - size / 2, y - size / 2), 0.35 + 0.4 * last * pulse)
        cell = (frame // 7 * 106, frame % 7 * 106, frame // 7 * 106 + 104, frame % 7 * 106 + 104)
        add(sh.img, light_of(BOSS_HOME + "RadiationBubble_Inside", cell), (x - 52, y - 52), 0.55 + 0.45 * last * pulse)
        blit(sh.img, cached(("bubble", cell), lambda: sheet(BOSS_HOME + "RadiationBubble").crop(cell)), x - 52, y - 52)
    for b in list(getattr(sh, "popped", [])):
        age = sh.clock - b[2]
        if age >= 18:
            sh.popped.remove(b)
            continue
        x, y = sh.at(b[0], b[1])
        k = age // 3
        blit(sh.img, cached(("pop", k), lambda k=k: sheet(BOSS_HOME + "BubbleBurst").crop((0, k * 146, 144, k * 146 + 144))), snap(x) - 72, snap(y) - 72)


def bubble_moments(sh, n, was, row):
    """What it does as it goes, and as it bursts."""
    now = {b["i"]: b for b in row["n"] if b["k"] == "RadiationBubble"}
    for i, b in now.items():
        if sh.rng.random() < 0.2:
            a = sh.rng.uniform(0, math.tau)
            sh.mote(b["x"] + math.cos(a) * 44, b["y"] - b["h"] / 2 + math.sin(a) * 44, 0, 0.8)
        old = getattr(sh, "had", {}).get(i)
        if old and old["l"] > b["l"]:
            sh.numbers.append((b["x"], b["y"] - 90, 30, str(int(old["l"] - b["l"])), (255, 160, 80)))
    for i, b in getattr(sh, "had", {}).items():
        if i not in now:
            y = b["y"] - b["h"] / 2
            sh.popped = getattr(sh, "popped", []) + [(b["x"], y, sh.clock)]
            for _ in range(30):
                a, v = sh.rng.uniform(0, math.tau), sh.rng.uniform(1, 6)
                sh.mote(b["x"] + math.cos(a) * 40, y + math.sin(a) * 40, math.cos(a) * v, math.sin(a) * v)
    sh.had = now


# ================================================================================================
# lines and rings of light (Salamancer.CriticalVisuals; the last charge itself is in update_0_78_0_sim.py, which uses these)
# ================================================================================================


def along(s, p, mx, my):
    a, r = s[0] + s[2] * p * p, s[1] * (1 - p * p * (0.6 + 0.4 * p))
    return mx + math.cos(a) * r, my + math.sin(a) * 0.85 * r


def lay(sh, draw, k=1.0):
    """What `draw(d)` puts on black, added to the picture."""
    layer = Image.new("RGB", sh.img.size)
    draw(ImageDraw.Draw(layer))
    a = sh.img.getchannel("A")
    out = ImageChops.add(sh.img.convert("RGB"), layer if k >= 1 else layer.point(lambda v: int(v * k)))
    sh.img.paste(out, (0, 0))
    sh.img.putalpha(a)


def shade(c, k):
    k = max(0.0, min(1.0, k))
    return tuple(int(v * k) for v in c)


def ring(d, x, y, r, thick, colour, squash=1.0):
    if r > 1:
        d.ellipse((x - r, y - r * squash, x + r, y + r * squash), outline=colour, width=max(1, int(thick)))


# ================================================================================================
# the scenes
# ================================================================================================
@scene
def scene_fan(args):
    def note(sh, row, n, k):
        if n and n["phase"] == "Sweep":
            words(sh.img, sh.img.width / 2, 12, "six shards, room for a player between any two" if n["a"][1] > 41 else "", GREEN, 14)
    fight("fan", args, [(4, 230, 45, 70, 54, 28)], "boss-salamancer-tail-fan", titles=note, focus=(60, 60, 820, 430), each=bubble_moments, over=bubbles)


@scene
def scene_bubble(args):
    def note(sh, row, n, k):
        b = next((q for q in row["n"] if q["k"] == "RadiationBubble"), None)
        if b and b["a"][1] > S["BurpGrow"]:
            words(sh.img, sh.img.width / 2, 12, "shot down before its time" if b["l"] < b["m"] else "bursts in %.1f s" % max(0, (S["BurpGrow"] + BB["DriftTicks"] - b["a"][1]) / 60), GREEN, 15)
    fight("bubble", args, [(24, 370, 46, 68, 56, 31), (404, 540, 50, 68, 56, 31, "fan")], "boss-salamancer-bubble", titles=note, focus=(60, 60, 860, 480), each=bubble_moments, over=bubbles)


@scene
def scene_bite(args):
    state = {"life": 400}

    def each(sh, n, was, row):
        if n and n["phase"] == "Bite" and n["a"][2] == 2 and int(n["a"][1] - n["a"][3]) == S["StrikeAt"]:
            state["life"] -= 180                                 # 225 through 60 defense, in Expert
            x, y = f.grip_of(n)
            sh.numbers.append((x, y - 50, 60, "180", (255, 80, 90)))
        p = row["p"][0]
        if p[13] == 2 and row is not None:
            state["air"] = (p[0], p[1])
        elif "air" in state:
            f.splash(sh, state["air"][0], state["air"][1] - 8, 34)
            sh.shake = 4
            state.pop("air")

    def note(sh, row, n, k):
        words(sh.img, 14, 10, "Life %d" % state["life"], (255, 120, 120), 16, centre=False)
        if row["p"][0][9] > 0:
            words(sh.img, 14, 30, "Corrosive Stain", GREEN, 13, centre=False)
        if n and n["phase"] == "Bite":
            step = int(n["a"][2])
            words(sh.img, sh.img.width / 2, 12, ("", "", "the bite", "she shakes them", "and throws them", "missed")[min(5, step)], (255, 255, 255), 16)
    fight("bite", args, [(8, 122, 42, 70, 62, 29), (186, 400, 66, 70, 62, 29)], "boss-salamancer-bite", titles=note, focus=(60, 60, 860, 430), each=each)


@scene
def scene_dive(args):
    fight("dive", args, [(20, 330, 22, 64, 106, 36)], "boss-salamancer-dive", focus=(60, 120, 1600, 560))


@scene
def scene_plates(args):
    def note(sh, row, n, k):
        if not n:
            return
        if n["phase"] == "Walk" and n["lit"] < f.PLATES:
            words(sh.img, sh.img.width / 2, 12, "plate %d of %d" % (n["lit"], f.PLATES), GREEN, 16)
        elif n["shield"] > 0 and n["phase"] == "Breath" and n["a"][1] < S["ChargeTicks"]:
            words(sh.img, sh.img.width / 2, 12, "all of them: a shield, and then the laser", GREEN, 16)
    rows = rows_of("plates", args)
    start = next(k for k, r in enumerate(rows) if r["n"] and r["n"][0]["lit"] >= 8)
    fight("plates", args, [(start, start + 470, 48, 70, 52, 29)], "boss-salamancer-plates-laser", titles=note, focus=(60, 60, 800, 440), each=bubble_moments, over=bubbles)


@scene
def scene_shout(args):
    fight("shout", args, [(8, 440, 28, 60, 98, 39)], "boss-salamancer-shout", focus=(60, 60, 1480, 600))


@scene
def scene_walls(args):
    """The rouba-brisa up a wall, along the ceiling, down on somebody; then shot."""
    place, rows = Place(args), rows_of("walls", args)
    sh, who = Shot(place, 44, 4, 32, 17), Walker()
    old = None
    for k, row in enumerate(rows[4:430]):
        b, was = (next((q for q in r["n"] if q["k"] == "RoubaBrisa"), None) if r else None for r in (row, old))
        who.tick(row["p"][0])
        if b and was and was["l"] > b["l"]:
            sh.numbers.append((b["x"], b["y"] - 34, 30, str(int(was["l"] - b["l"])), (255, 160, 80)))
        if was and not b:
            place.gores = getattr(place, "gores", []) + [Piece(NPCS + "Gores/RoubaBrisa_Gore%d" % g, was["x"], was["y"] - 10, sh.rng.uniform(-3, 3), -sh.rng.uniform(1, 4), (place.ay + 19) * 16) for g in (1, 2, 3)]
            sh.burst(was["x"], was["y"] - 12, 22, 3.5, 10)
        for g in getattr(place, "gores", []):
            g.tick()
        place.gores = [g for g in getattr(place, "gores", []) if g.age < 150]
        events(sh, row, old)
        sh.tick()
        old = row
        if k % TPF:
            continue
        sh.begin([(b["x"], b["y"] - 12, 0.6 if b["a"][0] in (1, 2) else 0.35)] if b else [])
        for g in place.gores:
            g.draw(sh, sh.lift(sh.colour(g.x, g.y - 8), 0.1))
        if b and b["a"][0] != 3:
            f.crab(sh, b)
        who.draw(sh, row["p"][0])
        for q in row["q"]:
            draw_shot(sh, q, sh.clock, None)
        if b:
            words(sh.img, sh.img.width / 2, sh.img.height - 22, "gathers itself" if b["a"][0] == 1 else "leaps" if b["a"][0] == 2 else ("on the floor", "on the wall", "on the ceiling")[int(b["grip"])], GREEN, 14)
        sh.end()
    save([q.resize((q.width * 2, q.height * 2), Image.NEAREST) for q in sh.frames], "facility-rouba-brisa-walls", args, (40, 40, 980, 500))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--trace", required=True)
    p.add_argument("--vanilla", required=True)
    p.add_argument("--only")
    p.add_argument("--out", default="docs/media")
    p.add_argument("--contacts")
    args = p.parse_args()
    f.base.ARGS = f.last.now.night.ARGS = args
    random.seed(3)
    for name in (args.only.split(",") if args.only else SCENES):
        (SCENES.get(name) or f.SCENES[name])(args)               # the older scenes too, written the lighter way


if __name__ == "__main__":
    main()
