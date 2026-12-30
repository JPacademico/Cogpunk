"""0.98.0's previews (D5): the Hellish Data Center, whole and room by room, its gate and its core, and the menu with the user's logo. Run from the repo root:

    python -P tools/sim/update_0_98_0_sim.py --vanilla DIR --dump DIR --bench EXE [--only whole,rooms,gate,core,stacks,menu] [--out DIR]

--vanilla: vanilla's textures as PNG (tools/fx-bench, mode xnb; the Underworld's planes as UW_0..4). --dump: where tools/server-test left the real place (--only batch98, part place: region_center.json, names_center.json).
--bench: tools/fx-bench's program: the gate's fire and the menu's ruins are the mod's own compiled shaders, run through the game's graphics library.
The place is the server's world tile by tile (center_view.py), lit by its own lights as vanilla spreads light. Left out: sound, embers and motes (dust), the planes' slow drift in the menu, whoever plays.
"""
import argparse
import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update_0_87_0_sim as base  # noqa: E402
from center_view import OWN, WHERE, View  # noqa: E402
from update_0_75_0_sim import words  # noqa: E402
from update_0_78_0_sim import Bench  # noqa: E402

base.DATE = "2026-12-30"
CREAM = (244, 232, 200)
NOISE = "Assets/Effects/PlasmaNoise.png"


def view(args):
    return View(os.path.join(args.dump, "region_center.json"), os.path.join(args.dump, "names_center.json"), args.vanilla)


def fire(bench, key, time, fade=1.0, ripple=(0, 0, 0), look=0.0):
    """FelGate.DrawFire: the seal at `time`, the quad 160 x 208."""
    return bench.ask(key, "Assets/Effects/FelGate.fxc", "Technique1", 160, 208, "alpha", ((1, NOISE),), uTime=time, uQuad=(160.0, 208.0), uHalf=(48.0, 104.0), uRipple=(ripple[0], ripple[1], ripple[2], 0.0), uFade=fade, uCalm=0.0,
                     uLook=look)


def over(im, light, x, y):
    """A picture whose colours are multiplied by their alpha already, as AlphaBlend lays it."""
    box = im.crop((x, y, x + light.width, y + light.height)).convert("RGB")
    r, g, b, a = light.convert("RGBA").split()
    keep = ImageChops.invert(a)
    im.paste(ImageChops.add(ImageChops.multiply(box, Image.merge("RGB", (keep,) * 3)), Image.merge("RGB", (r, g, b))), (x, y))


def seal(im, bench, key, standing, x0, y0):
    """The fire and its nozzles on a shot that begins at the map's (x0, y0)."""
    gx, gy = (WHERE["GateLeft"] - x0) * 16, (WHERE["GateTop"] - y0) * 16
    if standing > 0:
        over(im, bench.get(key), gx - 32, gy)
    jaw, glow = (Image.open(OWN + "Core/GateJaw%s.png" % n).convert("RGBA") for n in ("", "_Glow"))
    for k in (0, 1):
        a, b = (ImageOps.flip(jaw), ImageOps.flip(glow)) if k else (jaw, glow)
        at = (gx + 48 - 56, gy if k == 0 else gy + 208 - 24)
        dim = ImageChops.multiply(a.convert("RGB"), Image.new("RGB", a.size, (150, 150, 96) if standing > 0 else (92, 60, 44)))
        im.paste(dim, at, a.getchannel("A"))
        if standing > 0:
            im.paste(b, at, b.getchannel("A").point(lambda v: int(v * standing)))


# ---- pictures ------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def whole(args):
    bench, v = Bench(args.bench), view(args)
    fire(bench, "whole", 2.6)
    bench.run()
    im = v.shot(-4, 2, 288, 138, time=0.30)
    seal(im, bench, "whole", 1.0, -4, 2)
    im = im.convert("RGB").resize((im.width // 2, im.height // 2), Image.LANCZOS)
    path = "%s/%s_hell-data-center.png" % (args.out, base.DATE)
    im.save(path, optimize=True)
    print(path, im.size, "%.2f MB" % (os.path.getsize(path) / 1e6))


ROOMS = (("The front, over the lava", 6, 36, 52, 50), ("The intake hall", 68, 52, 44, 34), ("The operating theatre and the pods", 60, 12, 52, 40), ("The stacks", 126, 38, 54, 48), ("The archive of minds", 182, 20, 60, 26),
         ("The choir", 180, 48, 26, 38), ("The works", 126, 88, 78, 38), ("The core", 206, 48, 72, 66))


def rooms(args):
    """Eight places at half the game's size, each with its name."""
    v = view(args)
    cut = []
    for name, x, y, w, h in ROOMS:
        im = v.shot(x, y, w, h, time=0.34).convert("RGB")
        cut.append((name, im.resize((im.width // 2, im.height // 2), Image.LANCZOS)))
    rows = ((0, 3), (1, 2, 5), (4, 6), (7,))
    wide = max(sum(cut[k][1].width + 12 for k in r) for r in rows) + 12
    high = sum(max(cut[k][1].height for k in r) + 34 for r in rows) + 12
    page, y = Image.new("RGB", (wide, high), (20, 14, 20)), 10
    for r in rows:
        tall = max(cut[k][1].height for k in r)
        x = (wide - sum(cut[k][1].width + 12 for k in r)) // 2 + 6
        for k in r:
            name, im = cut[k]
            page.paste(im, (x, y + 20))
            words(page, x + 2, y + 2, name, CREAM, centre=False)
            x += im.width + 12
        y += tall + 34
    path = "%s/%s_hell-data-center-rooms.png" % (args.out, base.DATE)
    page.save(path, optimize=True)
    print(path, page.size, "%.2f MB" % (os.path.getsize(path) / 1e6))


# ---- the gate (FelGate.cs) ------------------------------------------------------------------------------------------------------------------------------------------------------------

def gate(args):
    """Somebody comes along the causeway, is thrown back twice; the Golem falls, the seal breaks (110 ticks), they go in."""
    from update_0_97_0_sim import Wearer
    bench, v, person = Bench(args.bench), view(args), Wearer(args)
    x0, y0, w, h, every = 30, 57, 48, 30, 4
    face, floor = (WHERE["GateLeft"] - x0) * 16, (WHERE["Ground"] - y0) * 16
    x, vx, vy, y, hits, ripple, walk, log = 96.0, 0.0, 0.0, 0.0, 0, (0.0, 0.0, 99), 0.0, []
    broken = 330
    for t in range(640):
        go = 3.4 if t > 20 and (hits < 2 or t > broken + 100) and vx > -0.6 else 0.0
        if vx < -0.05 or y > 0:
            vx *= 0.955 if y > 0 else 0.86
        elif go:
            vx = min(go, vx + 0.16)
        else:
            vx = 0.0
        x += vx
        vy = vy - 0.4 if y > 0 or vy > 0 else 0.0
        y = max(0.0, y + vy)
        ripple = (ripple[0], ripple[1], ripple[2] + 1)
        if t < broken and x + 10 > face - 1:                                                     # thrown back out (RepelSpeed, RepelLift)
            x, vx, vy, hits = face - 12.0, -9.5, 4.5, hits + 1
            ripple = (-48.0, 104.0 - 21 - y, 0)
        walk += abs(vx)
        log.append((t, x, y, vx, ripple, walk, 1.0 if t < broken else max(0.0, 1 - (t - broken) / 110)))
        if x > w * 16 + 40:
            break
    shots = log[::every]
    for t, px, py, _, r, _, up in shots:
        if up > 0:
            fire(bench, "g%d" % t, 2.0 + t / 60, up, (r[0], r[1], max(0.0, 1 - r[2] / 40)), max(-1.0, min(1.0, (83 - py) / 180)))
    bench.run()
    lit = [v.lit(x0 + v.ax, y0 + v.ay, w, h)]
    v.shut, v.grids = False, None
    lit.append(v.lit(x0 + v.ax, y0 + v.ay, w, h))
    frames = []
    for t, px, py, vx, r, walk, up in shots:
        light = Image.blend(lit[1], lit[0], up)
        im = v.shot(x0, y0, w, h, time=1.2 + t / 60, light=light).convert("RGB")
        frame = 5 if py > 0 else 6 + int(walk / 11) % 14 if abs(vx) > 0.4 else 0
        who = person(frame)
        who = ImageOps.mirror(who) if vx < -0.4 and py <= 0 else who
        at = (int(px) - 48, int(floor - py) - 94)
        spot = light.getpixel((max(0, min(light.width - 1, int(px))), max(0, min(light.height - 1, int(floor - py) - 24))))
        lift = tuple(min(255, int(c * 1.25) + 26) for c in spot)
        im.paste(ImageChops.multiply(who.convert("RGB"), Image.new("RGB", who.size, lift)), at, who.getchannel("A"))
        seal(im, bench, "g%d" % t, up, x0, y0)
        if r[2] < 80 and t < broken:
            words(im, int(face) - 30, int(floor) - 130 - r[2] // 3, "Sealed until the Golem is defeated", (178, 240, 0))
        elif t >= broken:
            words(im, 12, 10, "The Golem falls: the seal cracks, its fire goes out", CREAM, centre=False)
        frames.append(im)
    base.write(args, frames, "hell-data-center-gate", slack=10, tpf=every, colours=160)


# ---- the core and the stacks -----------------------------------------------------------------------------------------------------------------------------------------------------------

def around(args, name, x0, y0, w, h, every, seconds, slack, keep=()):
    """A place for one beat of the stone (CorePulse.Seconds): the loop closes."""
    v = view(args)
    frames = [v.shot(x0, y0, w, h, time=t / 60).convert("RGB") for t in range(0, int(seconds * 60), every)]
    base.write(args, frames, name, slack=slack, tpf=every, colours=150, keep=keep)


def core(args):
    around(args, "hell-data-center-core", 214, 70, 56, 40, 7, 7.0, 10, keep=((144, 168, 208), (255, 255, 255), (12, 30, 70), (22, 44, 92), (112, 100, 160), (124, 107, 224), (198, 189, 255)))


def stacks(args):
    around(args, "hell-data-center-stacks", 127, 39, 52, 44, 7, 7.0, 12)


# ---- the menu (CogpunkMenu.cs) ----------------------------------------------------------------------------------------------------------------------------------------------------------

def menu(args):
    """The title screen at 1920 x 1080, interface at 100%, its upper middle: the ruins as MenuRuinsLighting.fxc draws them (at rest), the logo as DrawLogo lays it."""
    bench, W, H, art = Bench(args.bench), 1920, 1080, "Content/Menu/MenuRuins"
    cursor = (1310.0, 470.0)
    planes = (("Far", 60, 0.14, 0.19, 0.29, 540, 220, 0.78, 1.18, 2.35, 0.30), ("Mid", 210, 0.10, 0.14, 0.22, 440, 135, 1.18, 1.28, 2.65, 0.40), ("Close", 330, 0.08, 0.11, 0.18, 390, 82, 1.45, 1.36, 2.85, 0.62))
    for n, scroll, r, g, b, radius, z, strong, glow, deep, water in planes:
        for k in range(2):
            bench.ask("%s%d" % (n, k), "Assets/Effects/MenuRuinsLighting.fxc", "Technique1", W, H, "alpha", ((0, art + n + ".png"), (1, "Assets/Effects/MenuRuins%s_Normal.png" % n), (2, "Assets/Effects/MenuRuins%s_Light.png" % n), (3, art + n + "_Glow.png")),
                      uCursorPos=cursor, uCursorColor=(1.0, 0.86, 0.62), uAmbientTint=(r, g, b), uLightParams=(1 / radius ** 2, float(z), strong, 0.4), uGlowParams=(glow, deep, water, 1.0), uTexSize=(960.0, 540.0), uTexelPx=2.0,
                      uLayerRect=(float(k * W - scroll), 0.0, float(W), float(H)))
    bench.run()
    back = Image.new("RGB", (W, H))
    for n, scroll, *_ in planes:
        for k in range(2):
            over_at(back, bench.get("%s%d" % (n, k)), k * W - scroll)
    halo = Image.open("Assets/Effects/MenuCursorHalo.png").convert("RGB")
    for size, colour, k in ((420, (255, 224, 168), 0.26), (118, (255, 240, 200), 0.20)):
        glow_on(back, halo, cursor[0], cursor[1], size, colour, k)
    logo, steam = Image.open("Content/Menu/CogpunkLogo.png").convert("RGBA"), Image.open("Content/Menu/CogpunkLogo_Steam.png").convert("RGBA")
    left, top, frames = 960 - 240, 100 - 75, []
    for t in range(0, 336, 6):
        im, s = back.copy(), t / 60
        for k in range(4):                                                                       # DrawLogo: the steam behind it, itself, the firebox's light
            a = (s / 2.8 + k / 4) % 1
            f = min(5, int(a * 6))
            rise, drift = round(17 * a ** 0.8), round(5 * a * a + 1.5 * math.sin(a * 5 + k * 1.7) * a)
            puff = steam.crop((0, f * 24, 24, f * 24 + 24))
            im.paste(puff, (left + (10 + drift - 6) * 2, top + (7 - rise - 12 + 2) * 2), puff.getchannel("A").point(lambda q, z=0.85 * min(1.0, (1 - a) * 3): int(q * z)))
        im.paste(logo, (left, top), logo)
        glow_on(im, halo, left + 14, top + 88, 60, (255, 132, 48), 0.24 + 0.05 * math.sin(s * 7.3) + 0.04 * math.sin(s * 12.1))
        frames.append(im.crop((400, 0, 1520, 600)))
    base.write(args, frames, "menu-logo", slack=5, tpf=6, colours=230)


def over_at(im, light, x):
    if x < 0:
        light = light.crop((-x, 0, light.width, light.height))
        x = 0
    light = light.crop((0, 0, min(light.width, im.width - x), light.height))
    if light.width > 0:
        over(im, light, x, 0)


def glow_on(im, halo, cx, cy, size, colour, k):
    h = halo.resize((size, size), Image.BILINEAR)
    h = ImageChops.multiply(h, Image.new("RGB", h.size, tuple(int(c * k) for c in colour)))
    x, y = int(cx - size / 2), int(cy - size / 2)
    im.paste(ImageChops.add(im.crop((x, y, x + size, y + size)), h), (x, y))


PARTS = {"whole": whole, "rooms": rooms, "gate": gate, "core": core, "stacks": stacks, "menu": menu}

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--vanilla", required=True)
    ap.add_argument("--dump", required=True)
    ap.add_argument("--bench", required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--out", default="docs/media")
    ap.add_argument("--contacts", action="store_true")
    a = ap.parse_args()
    a.trace = a.dump
    for part in (a.only.split(",") if a.only else PARTS):
        PARTS[part](a)
