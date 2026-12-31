"""0.100.0's previews (D5). Run from the repo root:

    python -P tools/sim/update_0_100_0_sim.py --vanilla DIR --dump DIR --bench EXE [--only chain,ray,zone,dig,nodes] [--out DIR] [--contacts DIR]

--vanilla: vanilla's textures as PNG (tools/fx-bench, mode xnb). --dump: where tools/server-test left its recordings: trace_100_chain.jsonl and trace_100_ray.jsonl (`--only batch100`, COGTEST_PART=film), region_dig_NN.json,
names_dig_NN.json and trace_100_dig.json (COGTEST_PART=filmdig). --bench: tools/fx-bench's program, for what the mod's own shaders draw.
"""
import argparse
import json
import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update_0_87_0_sim as base  # noqa: E402
import update_0_92_0_sim as prev  # noqa: E402
import update_0_99_0_sim as was  # noqa: E402
from terrain import load_frames  # noqa: E402
from update_0_91_0_sim import Pops, Specks  # noqa: E402

DATE = "2026-12-31"
SCALES, ITEMS = "Content/DisposalFacility/Scales/", "Content/DisposalFacility/Items/"
GREEN, DOT = (178, 240, 0), (255, 140, 40)
CREAM = (244, 232, 200)


class Glow(was.Glow):
    """What the mod's own shaders draw, asked of the bench beforehand (0.100.0's numbers)."""

    def cloud(self, age, radius, seed):
        w, h = int(radius * 2.5) // 4 * 4, int(radius * 2.9) // 4 * 4
        at, key = (w / 2, round(radius * 1.72)), "cloud%d_%d" % (age, seed * 1000)
        for tech, blend in (("FalloutCloud", "alpha"), ("FalloutLight", "additive")):
            self.b.ask(key + tech, "Assets/Effects/Fallout.fxc", tech, w, h, blend, self.tex, uAge=(age + 0.5) / 60, uLife=1.0, uRadius=radius, uBody=radius * 0.82, uQuad=(w, h), uAt=at, uSeed=seed, uCalm=0)
        return key, "FalloutCloud", "FalloutLight", at

    def ray(self, age, at, way, head, open_):
        """OmegaRay's: 80 px of its quad behind where it begins, 200 across, 22 px to each side."""
        length, key = 80 + math.ceil(min(head + 60, 2600) / 64) * 64, "ray%d" % age
        for tech, blend in (("Ray", "alpha"), ("RayLight", "additive")):
            self.b.ask(key + tech, "Assets/Effects/OmegaRay.fxc", tech, length, 200, blend, self.tex, uTime=age / 60, uQuad=(length, 200), uAt=at, uDir=way, uFoot=80, uHalf=22, uHead=head, uOpen=open_, uCalm=0)
        return key, at, way


def trace(args, name):
    return [json.loads(line) for line in open("%s/trace_100_%s.jsonl" % (args.dump, name), encoding="utf-8")]


def words(d, x, y, text, colour, size, anchor="mm"):
    face = ImageFont.truetype("C:/Windows/Fonts/georgiab.ttf", size)
    for ox, oy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
        d.text((x + ox, y + oy), text, font=face, fill=(12, 20, 16), anchor=anchor)
    d.text((x, y), text, font=face, fill=colour, anchor=anchor)


def irradiated(im, tick, who):
    """IrradiatedFoes.DrawEffects, in full light."""
    r, g, b, a = im.split()
    return Image.merge("RGBA", (r.point(lambda v: int(v * 0.82)), g, b.point(lambda v: int(v * 0.60)), a))


def stand(page, im, x, bottom, lift, tick, who, green):
    """An enemy; irradiated: before its own light, and a breath of it over it (IrradiatedFoes.PreDraw, PostDraw)."""
    k, y = 0.82 + 0.18 * math.sin(tick / 60 * 9 + who * 1.7), bottom - im.height / 2 + lift
    if green:
        was.halo(page, x, y, 126, 126, (74, 196, 10), 0.60 * k)
    page.alpha_composite(irradiated(im, tick, who) if green else im, (int(x - im.width / 2), int(bottom - im.height + lift)))
    if green:
        was.halo(page, x, y, 76, 76, (74, 196, 10), 0.26 * k)


def spectral(page, x, floor, clock, gone=1.0):
    """The scales of light on somebody who stands in another's (IrradiatedScalesLayer, Spectral)."""
    worn = was.kept("worn", lambda: Image.open(ITEMS + "IrradiatedScales_Worn.png").convert("RGBA"))
    for q in range(5):
        k = (0.34 + 0.10 * math.sin(clock / 60 * 4 - q * 0.8)) * gone
        piece = worn.crop(((q + 1) * 54, 132, (q + 1) * 54 + 52, 132 + 64))
        lit = Image.merge("RGBA", [ch.point(lambda v, c=c: int(v * c / 255)) for ch, c in zip(piece.split()[:3], (190, 255, 120))] + [piece.getchannel("A")])
        was.added(page, lit, int(round(x)) - 32, int(round(floor)) - 62, k)


def foes(args):
    suit, big = Image.open("%s/NPC_140.png" % args.vanilla).convert("RGBA"), [was.beetle(k) for k in range(6)]
    return [suit.crop((0, k * suit.height // 15, suit.width, (k + 1) * suit.height // 15)) for k in range(15)], big


# ---- the round: Geiger Counter, Decontamination, Chain Reaction ----------------------------------------------------------------------------------------------------------------------------
def chain(args):
    told = trace(args, "chain")[20:]
    w, h, floor, at = 800, 330, 280, 92
    glow, who, back, rng, (suits, big) = Glow(args), prev.Fighter(args), was.hall(w, h, floor), random.Random(3), foes(args)
    seen, seeds = {}, {}
    for t, now in enumerate(told):                                             # a cloud is drawn at every third of its own ticks
        for (n, cx, cy, age) in now["clouds"]:
            if (n, cx) not in seeds:
                seeds[(n, cx)] = (len(seeds) * 0.381966 + 0.13) % 1
            seen[(t, n, cx)] = glow.cloud(max(0, int(age)) // 3 * 3, 96, seeds[(n, cx)])
    glow.b.run()
    pops, specks, shots, frames, caught = Pops(), Specks(12), [], [], None
    for t, now in enumerate(told):
        page = back.copy()
        burning, x = now["fire"] > 0, at + now["x"]
        caught = t if burning and caught is None else caught
        lit = [1.0] * 5 if burning else [max(0.0, min(1.0, now["charge"] * 5 - q)) for q in range(5)]
        flash = max(0.0, 1 - (t - caught) / 18) if caught is not None else 0.0
        then = told[max(0, t - 1)]
        for i, (fx, _, life, left) in enumerate(now["foes"]):
            if life <= 0:
                continue
            im = big[t // 8 % 6] if i == 5 else suits[1 + (t // 9 + i * 4) % 14]
            stand(page, im, at + fx, floor, 4, t, i, left > 0)
            lost = then["foes"][i][2] - life
            if "at%d" % i in now["note"].split():
                lost -= 62                                          # the shot itself
            if lost >= 28:                                          # what an explosion did: 150, shared by all it reached (0.101.0)
                pops.add(at + fx + rng.uniform(-6, 6), floor - 62, min((150, 75, 50, 38, 30), key=lambda v: abs(v - lost)), GREEN, 24)
            if left > 0 and rng.random() < 0.16:
                specks.add(at + fx + rng.uniform(-12, 12), floor - rng.uniform(4, 44), rng.uniform(-0.3, 0.3), -rng.uniform(0.4, 1.4), 26, rng.choice(((178, 240, 0), (118, 228, 0))), 0.0, 2)
            if left > 0 and t % 24 == i * 4:
                pops.add(at + fx + 14, floor - 34, 20, DOT, 13)
        note, target = now["note"], None
        for q in note.split():
            if q.startswith("at"):
                target = int(q[2:])
        aim = 0.02
        if caught is not None:
            goal = next((int(q[2:]) for m in told[t:t + 9] for q in m["note"].split() if q.startswith("at")), 5)
            aim = math.atan2(-6, now["foes"][goal][0])
        fresh = any("at" in m["note"] for m in told[max(0, t - 2):t + 1])
        mx, my = was.gunner(args, page, who, x, floor, aim, 3 if fresh else 0, lit, flash, burning)
        if target is not None:
            fx = at + now["foes"][target][0]
            shots.append([mx, my, fx, 3])
            pops.add(fx + rng.uniform(-10, 10), floor - 50, 62, CREAM, 17)
            was.halo(page, mx, my, 46, 46, (255, 190, 90), 0.8)
        d = ImageDraw.Draw(page)
        for s in shots:
            d.line((s[0], s[1], s[2], floor - 28), fill=(255, 226, 120, 255), width=2)
            s[3] -= 1
        shots = [s for s in shots if s[3] > 0]
        if "hit" in note:
            pops.add(x + 6, floor - 66, 30, (255, 90, 60), 24)
            for _ in range(8):
                specks.add(x, floor - 30, rng.uniform(-2, 2), -rng.uniform(0.5, 3), 18, (206, 74, 56), 0.12, 2)
            for _ in range(10):
                q = was.SEAT[max(0, min(4, int(now["charge"] * 5)))]
                specks.add(x - 20 + q[0], floor - 54 + q[1], -rng.uniform(0.3, 2.6), -rng.uniform(0.3, 2.2), 26, GREEN, 0.0, 2)
        cursed = caught is None                                                     # Cursed Inferno, until the scales wash it off
        if cursed and rng.random() < 0.5:
            specks.add(x + rng.uniform(-9, 9), floor - rng.uniform(4, 40), rng.uniform(-0.4, 0.4), -rng.uniform(0.8, 2.2), 20, rng.choice(((62, 214, 2), (30, 160, 6))), 0.0, 4)
        if "washed" in note:
            for _ in range(26):
                specks.add(x + rng.uniform(-10, 10), floor - rng.uniform(6, 48), rng.uniform(-1, 1), rng.uniform(0.6, 2.4), 24, (140, 238, 128), 0.02, 2)
        if caught is not None and t - caught < 60:
            words(d, x + 20, floor - 78 - (t - caught) * 0.4, "-Cursed Inferno", (140, 238, 128), 16)
        if burning and rng.random() < 0.3:
            q = was.SEAT[rng.randrange(5)]
            specks.add(x - 20 + q[0], floor - 54 + q[1], -rng.uniform(0.3, 1.0), -rng.uniform(0.3, 1.6), 26, GREEN, 0.0, 2)
        specks.tick()
        specks.draw(page)
        for (n, cx, cy, age) in now["clouds"]:
            glow.lay(page, seen[(t, n, cx)], at + cx, floor + cy)
        pops.tick()
        pops.draw(page)
        if t % 3 == 0:
            frames.append(page.convert("RGB"))
    first = next(t for t, m in enumerate(told) if m["clouds"])

    def said(k):
        t = k * 3
        return "Every hit taken brings the scales 1.5 seconds closer to lighting up" if t < caught else "They catch fire: one debuff is washed off, and they burn 5 seconds longer" if t < caught + 40 else \
            "Whoever you strike is irradiated and loses life" if t < first else "One dies, explodes, and the others after it"
    base.write(args, base.strip(frames, said, 15), "artifact-irradiated-scales-chain-reaction", 6)


# ---- the Omega Ray ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def ray(args):
    told = trace(args, "ray")[:240]
    wide, w, h, floor, at = 1300, 860, 400, 340, 360
    glow, who, back, rng, (suits, big) = Glow(args), prev.Fighter(args), was.hall(wide, h, floor), random.Random(3), foes(args)
    d = ImageDraw.Draw(back)                                                   # the wall it ends on
    stone = at + 640
    for j in range(floor // 16 + 1):
        for i in range(6):
            x, y = stone + i * 16, floor - 16 - j * 16
            d.rectangle((x, y, x + 15, y + 15), fill=(70, 82, 78) if (i * 3 + j * 5) % 4 else (80, 94, 88))
            d.rectangle((x, y, x + 15, y), fill=(92, 108, 100))
    d.rectangle((stone, 0, stone + 1, floor), fill=(110, 128, 118))
    for t in range(0, len(told), 3):
        r = told[t]["ray"]
        if r and r[3] < 40:
            k = r[3] / 40
            glow.sun(17 * (0.12 + 0.88 * k * k * (3 - 2 * k)), k * k, int(r[3]))
        elif r:
            glow.ray(int(r[3]) - 40, (at + r[0], floor + r[1]), (math.cos(r[2]), math.sin(r[2])), r[4], r[5])
            glow.sun(17 * r[5], 1.0, int(r[3]))
    glow.b.run()
    pops, specks, frames, out, last = Pops(), Specks(5), [], None, {}
    for t, now in enumerate(told):
        page, r = back.copy(), now["ray"]
        burning, x, feet = now["fire"] > 0, at + now["x"], floor + now["y"]
        out = t if not burning and out is None else out
        lit = [1.0] * 5 if burning else [0.0] * 5
        for i, (fx, fy, life, left) in enumerate(now["foes"]):
            im = big[t // 6 % 6] if i >= 2 else suits[1 + (t // 9 + i * 4) % 14]
            stand(page, im, at + fx, floor + fy, 4 if i < 2 else 20, t, i, left > 0)
            lost = told[max(0, t - 1)]["foes"][i][2] - life
            if lost > 100 and t - last.get(i, -99) >= 11:                          # one number in two: they would lie on each other
                last[i] = t
                pops.add(at + fx + rng.uniform(-26, 26), floor + fy - 54 + rng.uniform(-10, 10), lost, (255, 160, 60) if lost > 600 else CREAM, 22 if lost > 600 else 17)
        cx, cy = (float(q) for q in now["note"].split())
        d = ImageDraw.Draw(page)
        for ox, oy in ((-9, 0), (9, 0), (0, -9), (0, 9)):
            d.line((at + cx + ox, floor + cy + oy, at + cx + ox * 0.4, floor + cy + oy * 0.4), fill=(255, 255, 255, 255), width=2)
        key = told[t // 3 * 3]["ray"]
        if r and key and key[3] < 40 and r[3] < 40:
            for _ in range(2):
                a, far = rng.uniform(0, math.tau), rng.uniform(40, 96)
                specks.add(at + r[0] + far * math.cos(a), floor + r[1] + far * math.sin(a), -far * math.cos(a) / 14, -far * math.sin(a) / 14, 14, GREEN, 0.0, 2)
            k = key[3] / 40
            glow.lay(page, glow.sun(17 * (0.12 + 0.88 * k * k * (3 - 2 * k)), k * k, int(key[3])), at + key[0], floor + key[1])
        elif r and key and key[3] >= 40:
            ex, ey = at + key[0] + math.cos(key[2]) * (key[4] - 14), floor + key[1] + math.sin(key[2]) * (key[4] - 14)
            glow.lay_ray(page, ("ray%d" % (int(key[3]) - 40), (at + key[0], floor + key[1]), (math.cos(key[2]), math.sin(key[2]))))
            if key[6]:
                was.halo(page, ex, ey, 150, 150, (150, 240, 60), 0.8 * key[5])
                was.halo(page, ex, ey, 62, 62, (255, 255, 220), 0.8 * key[5])
                for _ in range(3):
                    a = key[2] + math.pi + rng.uniform(-1.1, 1.1)
                    v = rng.uniform(2, 8)
                    specks.add(ex, ey, v * math.cos(a), v * math.sin(a), 16, rng.choice((GREEN, (255, 255, 200), (118, 228, 0))), 0.1, 2)
            glow.lay(page, glow.sun(17 * key[5], 1.0, int(key[3])), at + key[0], floor + key[1])
        was.crest(page, x, feet, lit, 0.0, burning)
        aim = r[2] if r else math.pi / 2
        if r:
            who.draw_arm(page, x + 5, feet, aim)
        who.draw_under(page, x, feet)
        who.draw_arm(page, x, feet, aim)
        specks.tick()
        specks.draw(page)
        pops.tick()
        pops.draw(page)
        if t % 3 == 0:
            cam = int(max(0, min(wide - w, x - 190))) // 2 * 2
            frames.append(page.crop((cam, 0, cam + w, h)).convert("RGB"))
    begins = next(t for t, m in enumerate(told) if m["ray"])

    def said(k):
        t = k * 3
        return "The scales burn: the skill is ready" if t < begins else "Time slows down while her sun gathers" if t < begins + 40 else \
            "Her beam: it turns only slowly after the cursor, and pushes you back" if t < out else "It has spent the scales (3 minutes to the next)"
    base.write(args, base.strip(frames, said, 15), "artifact-irradiated-scales-omega-ray", 6)


# ---- Hot Zone, with Half-Life ---------------------------------------------------------------------------------------------------------------------------------------------------------------
def zone(args):
    w, h, floor = 600, 300, 250
    who, friend, back, rng = prev.Fighter(args), prev.Fighter(args, "titan"), was.hall(w, h, floor), random.Random(4)
    shell = [Image.open(SCALES + "HalfLifeShell.png").convert("RGBA").crop((0, k * 130, 128, k * 130 + 128)) for k in range(11)]
    field, zoned, cold = (Image.open(p).convert("RGBA") for p in ("Core/UI/BuffBackdrop.png", SCALES + "Node_HotZone.png", SCALES + "ColdScales.png"))
    mine, theirs, length, catch, blow = 150, 340, 300, 30, 190
    pops, specks, frames = Pops(), Specks(6), []

    def icon(page, x, im):
        for src in (field.crop((0, 0, 32, 32)), im):
            page.alpha_composite(src, (x - 16, floor - 118))
    for t in range(length):
        page = back.copy()
        burning = catch <= t < blow + 1
        flash = max(0.0, 1 - (t - catch) / 18) if t >= catch else 0.0
        was.crest(page, mine, floor, [1.0] * 5 if burning else [0.72 + 0.28 * t / catch if t < catch and q < 4 else (t / catch if t < catch else 0.0) for q in range(5)], flash if burning else 0.0, burning)
        who.draw_under(page, mine, floor)
        who.draw_arm(page, mine, floor, math.pi / 2)
        if burning:
            spectral(page, theirs, floor, t, min(1.0, (t - catch) / 10))
            icon(page, theirs, zoned)
            if rng.random() < 0.5:
                q, x = was.SEAT[rng.randrange(5)], rng.choice((mine, theirs))
                specks.add(x - 20 + q[0], floor - 54 + q[1], -rng.uniform(0.3, 1.0), -rng.uniform(0.3, 1.6), 26, GREEN, 0.0, 2)
        friend.draw_under(page, theirs, floor)
        friend.draw_arm(page, theirs, floor, math.pi / 2)
        d = ImageDraw.Draw(page)
        life = 60 if t < blow else 120 if t > blow + 8 else 0
        d.rectangle((theirs - 42, floor - 80, theirs + 41, floor - 73), fill=(20, 24, 26))
        d.rectangle((theirs - 40, floor - 78, theirs - 40 + life // 5, floor - 75), fill=(206, 74, 56) if life < 100 else (62, 214, 2))
        ball = theirs + 230 - (t - blow + 40) * 5.75
        if blow - 40 <= t < blow:
            was.halo(page, ball, floor - 30, 90, 90, (255, 120, 40), 0.8)
            ImageDraw.Draw(page).ellipse((ball - 13, floor - 43, ball + 13, floor - 17), fill=(255, 199, 90, 255), outline=(163, 48, 26, 255), width=4)
        k = (t - blow) // 4
        if t >= blow and k < 11:
            was.halo(page, theirs, floor - 26, 190, 190, (70, 190, 10), 0.8 * max(0.0, 1 - (t - blow) / 44))
            page.alpha_composite(shell[k], (theirs - 64, floor - 90))
            was.added(page, shell[k], theirs - 64, floor - 90, 0.4)
        if t == blow:
            pops.add(theirs + 34, floor - 62, 480, (255, 90, 60), 40)
        if t == blow + 10:
            pops.add(theirs - 30, floor - 86, 120, (62, 214, 2), 26)
        if blow <= t < blow + 60:
            words(ImageDraw.Draw(page), theirs, floor - 132 - (t - blow) * 0.3, "Scram!", GREEN, 22)
        if t == blow + 21:
            for _ in range(24):
                a = rng.uniform(0, math.tau)
                specks.add(theirs + 40 * math.cos(a), floor - 26 + 40 * math.sin(a), 3 * math.cos(a), 3 * math.sin(a), 30, GREEN, 0.0, 2)
        if t > blow + 14:
            icon(page, mine, cold)
        specks.tick()
        specks.draw(page)
        pops.tick()
        pops.draw(page)
        if t % 3 == 0:
            frames.append(page.convert("RGB"))

    def said(k):
        t = k * 3
        return "Your scales are about to catch, an ally stands near" if t < catch else "Hot Zone: they burn for the ally as well (scales of light down their back)" if t < blow else \
            "Half-Life: the hit that would kill puts them out instead, and leaves 120 life"
    base.write(args, base.strip(frames, said, 14), "artifact-irradiated-scales-hot-zone-and-half-life", 6)


# ---- the drill -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def dig(args):
    """The Drill Containment Unit at the data center's front: every tile as the game left it. First somebody with a pickaxe has been at it (nothing)."""
    from center_view import View
    shots = json.load(open("%s/trace_100_dig.json" % args.dump))
    who, rng, specks, frames = prev.Fighter(args), random.Random(2), Specks(7), []
    part = {n: Image.open("%s/Mount_Drill%s.png" % (args.vanilla, n)).convert("RGBA") for n in ("Seat", "Ring", "Diode")}
    pages = []
    for k in range(len(shots)):
        v = View("%s/region_dig_%02d.json" % (args.dump, k), "%s/names_dig_%02d.json" % (args.dump, k), args.vanilla)
        v.charge = None
        pages.append(v.shot(v.x - v.ax, v.y - v.ay, v.w, v.h, time=1.0).convert("RGBA"))
    had = None
    for t in range(len(shots) * 6):
        k = t // 6
        now, then = shots[k], shots[min(k + 1, len(shots) - 1)]
        x, y = (now["rider"][q] + (then["rider"][q] - now["rider"][q]) * (t % 6) / 6 for q in (0, 1))
        page = pages[k].copy()
        if k and t % 6 == 0:                                                      # where something has just gone
            gone = ImageChops.difference(pages[k].convert("RGB"), pages[k - 1].convert("RGB")).convert("L").resize((page.width // 16, page.height // 16), Image.BOX)
            for j in range(gone.height):
                for i in range(gone.width):
                    if gone.getpixel((i, j)) > 22:
                        for _ in range(5):
                            specks.add(i * 16 + 8, j * 16 + 8, rng.uniform(-2, 2), rng.uniform(-2.5, 1), 22, rng.choice(((104, 66, 76), (148, 106, 106), (66, 38, 50))), 0.14, 2)
        turn = t * 0.05
        ring, seat = part["Ring"].rotate(-math.degrees(turn), Image.NEAREST), part["Seat"]
        page.alpha_composite(ring, (int(x) - 40, int(y) - 40))
        who.draw_under(page, x, y + 20)
        page.alpha_composite(seat, (int(x) - 40, int(y) - 40))
        d = ImageDraw.Draw(page)
        if now["beams"]:
            mid = [sum(b[q] * 16 + 8 for b in now["beams"]) / len(now["beams"]) for q in (0, 1)]
            had = math.atan2(mid[1] - y, mid[0] - x)
        a = had or 0.0
        page.alpha_composite(part["Diode"].rotate(-math.degrees(a), Image.NEAREST), (int(x) - 40, int(y) - 40))
        for n, (bx, by) in enumerate(now["beams"]):
            sx, sy = x + 36 * math.cos(a) - (-6 if n % 2 else 8) * math.sin(a), y + 36 * math.sin(a) + (-6 if n % 2 else 8) * math.cos(a)
            light = Image.new("RGB", page.size)
            ld = ImageDraw.Draw(light)
            ld.line((sx, sy, bx * 16 + 8, by * 16 + 8), fill=(20, 90, 110), width=6)
            ld.line((sx, sy, bx * 16 + 8, by * 16 + 8), fill=(120, 230, 250), width=2)
            page = Image.merge("RGBA", (*ImageChops.add(page.convert("RGB"), light).split(), page.getchannel("A")))
            was.halo(page, bx * 16 + 8, by * 16 + 8, 44, 44, (90, 220, 255), 0.7)
        specks.tick()
        specks.draw(page)
        if t % 3 == 0:
            frames.append(page.convert("RGB"))
    base.write(args, base.strip(frames, lambda k: "No pickaxe, bomb or hammer harms a dungeon" if k * 3 < 24 else "Only the Drill Containment Unit digs through (here the Hellish Data Center)", 15), "dungeons-drill-containment-unit", 6)


def nodes(args):
    """The chain on a page: what each step asks for and does, and what the scales are worth with it, 100 being an accessory slot (docs/balance/artifacts.csv)."""
    import csv
    import re
    import update_0_93_0_sim as page
    base.DATE = DATE                                                          # which that one sets to its own
    residue, name = ITEMS + "GlowingResidue", {"Geiger Counter": "GeigerCounter", "Chain Reaction": "ChainReaction", "Hot Zone": "HotZone", "Critical Mass": "CriticalMass", "Half-Life": "HalfLife", "Omega Ray": "OmegaRay"}
    cost = {1: ((10, residue), (10, 1006)), 2: ((10, residue), (3, 1291)), 3: ((15, residue), (10, 1508)), 4: ((15, residue), (8, 2218)), 5: ((20, residue), (5, 1293), "2 points"), 6: ((30, residue), (20, 3458), "3 points")}
    rows = {}
    for r in csv.DictReader(open("docs/balance/artifacts.csv", encoding="utf-8-sig")):
        if r["name"] == "IrradiatedScales" and r["kind"] == "step":
            node, worth = r["node"].split(" (")[0], 100 * float(re.match(r"[\d.]+", r["eff_dps"]).group(0))
            key, step = "" if node == "bare" else name.get(node, node), int(r["step"])
            if key in rows:
                rows[key][4] = (min(rows[key][4][0], worth), max(rows[key][4][1], worth))
            else:
                rows[key] = [key, r["stage"], "an accessory slot", 100, (worth, worth), None, (-1 if key == "CriticalMass" else 1 if key == "HalfLife" else 0, step), cost.get(step, ())]
    page.NAMES["BuffName.PotionSickness"] = "Potion Sickness"
    page.tree(args, "The Irradiated Scales' chain", tuple(tuple(q) for q in rows.values()), ("What they are worth in a boss fight (a Destroyer Emblem: 100)", "their attack and their resistance together", ""),
              lambda n: Image.open((SCALES + "Node_%s.png" % n) if n else ITEMS + "IrradiatedScales.png").convert("RGBA"),
              ("Irradiated Scales", "10 seconds of fighting light them up, then they burn for 10: 10% more damage, critical strike chance, movement speed and damage resistance"), "research-irradiated-scales-chain",
              ((178, 240, 0), (140, 238, 128)), False, ((0, "same"), (0.4, "+40%"), (0.8, "+80%, the most")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vanilla", required=True)
    ap.add_argument("--dump", required=True)
    ap.add_argument("--bench")
    ap.add_argument("--only", default="chain,ray,zone")
    ap.add_argument("--out", default="docs/media")
    ap.add_argument("--contacts")
    args = ap.parse_args()
    base.DATE = DATE
    prev.last.FRAMES = load_frames("art/templates/terrain_exposure.json")
    for name in args.only.split(","):
        globals()[name](args)


if __name__ == "__main__":
    main()
