"""The thin arcs of electricity (0.91.0) for the previews: placed and drawn as Content/Electric/ShockArcs.cs does it, its numbers read from there, with the mod's own sheets.

    half = outline(width, height)                       # of the body's hitbox
    arcs = crawl(half, who, stacks, PERIOD, tick)       # a spark a stack, now and then
    arcs = lap(half, who, since, tick)                  # the discharge, `since` ticks after it
    draw(page, x, y, half, arcs)                        # x, y: the middle of the body on the page (1 px of the page = 1 px of the game)
"""
import math
import os
import re

from PIL import Image, ImageChops, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOURCE = open(os.path.join(ROOT, "Content/Electric/ShockArcs.cs"), encoding="utf-8-sig").read()
U = 0xFFFFFFFF


def number(name):
    return int(re.search(r"\b%s = (\d+)" % name, SOURCE).group(1))


LIFE, STEP_TICKS, STEPS = number("Life"), number("StepTicks"), number("Steps")
PERIOD, STUN_PERIOD, HELD_PERIOD = number("Period"), number("StunPeriod"), number("HeldPeriod")
ROUND_STEP_TICKS, ROUND_STEPS = number("RoundStepTicks"), number("RoundSteps")
ROUND_TICKS = (ROUND_STEPS - 1) * ROUND_STEP_TICKS + LIFE
SHAPES, BEATS, TURNS = number("Shapes"), number("Beats"), number("Turns")
cache = {}


def art(name):
    if name not in cache:
        cache[name] = Image.open(os.path.join(ROOT, name)).convert("RGB" if "Halo" in name else "RGBA")
    return cache[name]


def outline(w, h):
    return max(8, w) / 2 + 4.0, max(8, h) / 2 + 3.0


def big(half):
    return half[0] + half[1] > 64


def reach(half):
    return 34.0 if big(half) else 20.0


def dice(a, b, c):
    h = ((2166136261 ^ (a & U)) * 16777619) & U
    h = ((h ^ (b & U)) * 16777619) & U
    h = ((h ^ (c & U)) * 16777619) & U
    h = ((h ^ (h >> 15)) * 2246822519) & U
    return h ^ (h >> 13)


def ahead(half, a, far):
    s, c = math.sin(a), math.cos(a)
    return a + far / max(4.0, math.sqrt(s * s * half[0] ** 2 + c * c * half[1] ** 2))


def make(half, a, age, shape, throws):
    s, c = math.sin(a), math.cos(a)
    n = math.hypot(c / half[0], s / half[1])
    return dict(x=c * half[0], y=s * half[1], out=(c / half[0] / n, s / half[1] / n), age=age, shape=(shape & U) % SHAPES, throws=throws)


def crawl(half, who, runners, period, clock, one_in=1):
    out, clock = [], clock + who * 37
    for r in range(runners):
        t = clock + r * period // runners
        run, t = t // period, t % period
        d = dice(who, r, run)
        if t >= (STEPS - 1) * STEP_TICKS + LIFE or (d >> 20) % one_in:
            continue
        a, far = (d & 1023) / 1023 * math.tau, reach(half) if d >> 10 & 1 else -reach(half)
        for s in range(STEPS):
            age = t - s * STEP_TICKS
            if 0 <= age < LIFE:
                out.append(make(half, a, age, d >> 11 + s * 2, s == STEPS - 1))
            a = ahead(half, a, far)
    return out


def lap(half, who, since, clock):
    if not 0 <= since < ROUND_TICKS:
        return []
    a, b = half
    way = math.pi / 2 * (3 * (a + b) - math.sqrt((3 * a + b) * (a + 3 * b)))
    steps, d, out = max(2, min(ROUND_STEPS, int(way / (reach(half) * 1.15) + 0.5))), dice(who, 77, clock - since), []
    for side in (-1, 1):
        angle = (d & 1023) / 1023 * math.tau
        for s in range(steps):
            angle = ahead(half, angle, side * way / steps * (0.5 if s == 0 else 1))
            age = since - s * ROUND_STEP_TICKS
            if 0 <= age < LIFE:
                out.append(make(half, angle, age, (d >> 10 + s * 2) + side + 1, True))
    return out


def bloom(page, x, y, size, strength):
    """Light added to what is there (the halo is a gradient on black); on a page that is see-through, laid over it as light of its own."""
    key = (size, round(strength, 3))
    if key not in cache:
        h = art("Assets/Effects/SoftHalo.png").resize((size, size), Image.BILINEAR)
        cache[key] = Image.merge("RGB", [c.point([min(255, int(v * t / 255 * strength)) for v in range(256)]) for c, t in zip(h.split(), (120, 130, 255))])
    light, box = cache[key], (x - size // 2, y - size // 2)
    under = page.crop((*box, box[0] + size, box[1] + size))
    if page.mode == "RGBA" and under.getchannel("A").getextrema()[0] < 255:
        veil = Image.new("RGBA", (size, size), (120, 130, 255, 0))
        veil.putalpha(light.getchannel("B"))
        page.alpha_composite(veil.crop((max(0, -box[0]), max(0, -box[1]), size, size)), (max(0, box[0]), max(0, box[1])))
        return
    lit = ImageChops.add(under.convert("RGB"), light)
    page.paste(lit if page.mode == "RGB" else lit.convert("RGBA"), box)


def draw(page, x, y, half, arcs):
    cell = 48 if big(half) else 32
    sheet = art("Content/Electric/ShockArcs%s.png" % ("Large" if big(half) else ""))
    for q in arcs:
        beat = 0 if q["age"] < 3 else 1 if q["age"] < 6 else 2
        turn = min(TURNS - 1, int(math.atan2(abs(q["out"][0]), abs(q["out"][1])) / (math.pi / 2) * (TURNS - 1) + 0.5))
        sx, sy = (q["shape"] * BEATS + beat) * (cell + 2), turn * (cell + 2)
        im = sheet.crop((sx, sy, sx + cell, sy + cell))
        im = ImageOps.mirror(im) if q["out"][0] > 0 else im
        im = ImageOps.flip(im) if q["out"][1] > 0 else im
        px, py = int(x + q["x"]), int(y + q["y"])
        strength = 0.3 * (1 - q["age"] / LIFE)
        if strength > 0.01:
            bloom(page, px, py, int(cell * 1.45), strength)
        page.paste(im, (px - cell // 2, py - cell // 2), im)
