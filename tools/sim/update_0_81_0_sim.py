"""D5 proofs for Cogpunk 0.81.0: the Cursed Conductor drawn and moved anew, his ghost train, his gates. Run from the repo root:

    python -P tools/sim/update_0_81_0_sim.py --trace DIR --vanilla DIR --bench EXE [--only fight,loop,whistle,intro,burst,death,compare,frames,train] [--out DIR] [--contacts DIR] [--old DIR]

--trace: the server test's save folder (tools/server-test --only conductor --record: his scenes tick by tick, played by the mod's own code in the real town of a real world:
trace_conductor_*.jsonl, region_town.json, names_town.json). --bench: tools/fx-bench's program (his burning in and out, his gates: the mod's compiled shader). --old: a
folder with 0.80.0's CursedConductor.png, _Near, _Glow, _Rotor (for `compare`).

Writes docs/media/2026-12-26_*:
    boss-cursed-conductor-before-after.gif   0.80.0's beside him: floating, whistling, sending the train
    boss-cursed-conductor-fight.gif          he floats after somebody and leans into it, turns when they dash past, the lantern swells, trains take the tracks laid for them
    boss-cursed-conductor-loop.gif           the call, the arm, the ring of track, three laps of the train
    boss-cursed-conductor-whistle.gif        the long shriek and the wave
    boss-cursed-conductor-intro.gif, -burst.gif, -death.gif
    boss-cursed-conductor-frames.png         every move; boss-cursed-conductor-train.png: the train, its headings

Left out: sound, the camera's shakes, vanilla's dust; the light of the town is worked out once, his and his trains' laid over it.
"""
import argparse
import json
import math
import os
import pickle
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import armor_preview as ap  # noqa: E402
import conductor_view as cv  # noqa: E402
import facility_view as fv  # noqa: E402
from conductor_view import C, R, Stage  # noqa: E402

DATE, TPF = "2026-12-26", 3
SCENES = {}
LIGHTS = {92: (1.0, 0.95, 0.65), 42: (0.95, 0.85, 0.55), 4: (1.0, 0.95, 0.8), 93: (1.0, 0.95, 0.65), 33: (0.9, 0.85, 0.6), 34: (1.0, 0.95, 0.8)}
SOFT = {4, 13, 14, 15, 18, 19, 21, 28, 33, 34, 42, 50, 51, 87, 92, 93, 94, 101, 124, 135, 165, 178, 185, 186, 187, 484, 485, 461, 724, 739, 731}


def scene(fn):
    SCENES[fn.__name__.replace("scene_", "")] = fn
    return fn


class Town(fv.View):
    def __init__(self, args):
        super().__init__(os.path.join(args.trace, "region_town.json"), os.path.join(args.trace, "names_town.json"), args.vanilla)
        self.street = json.load(open(os.path.join(args.trace, "names_town.json")))["street"]
        path = os.path.join(args.trace, "light_town.pickle")
        if os.path.exists(path) and os.path.getmtime(path) > os.path.getmtime(os.path.join(args.trace, "region_town.json")):
            self.grid = pickle.load(open(path, "rb"))
        else:
            self.grid = self.light(self.sources(), ambient=(0.20, 0.19, 0.25))
            pickle.dump(self.grid, open(path, "wb"))

    def solid(self, x, y):
        c = self.at(x, y)
        if c is None:
            return True
        return c[0] >= 0 and c[0] not in SOFT

    def sources(self):
        out = []
        for j in range(self.h):
            for i in range(self.w):
                c = self.cells[j * self.w + i]
                if c[0] in LIGHTS and (c[0] != 92 or c[2] == 0):
                    out.append((self.x + i, self.y + j, *LIGHTS[c[0]]))
        return out

    def ground(self, x0, y0, w, h):
        """What stands there without light, and its light, one px a tile."""
        back, tiles, _, glow = self.layers(x0, y0, w, h)
        back.alpha_composite(tiles)
        back.alpha_composite(glow)
        lm = Image.new("RGB", (w, h))
        lm.putdata([tuple(min(255, int(v * 255)) for v in (self.grid[y0 - self.y + j][x0 - self.x + i] if 0 <= y0 - self.y + j < self.h and 0 <= x0 - self.x + i < self.w else (0, 0, 0)))
                    for j in range(h) for i in range(w)])
        return back.convert("RGB"), lm


def spread(strength):
    """A light as the game lets it fall off in the open (x0.91 a tile), one px a tile."""
    def make():
        n = 26
        im = Image.new("L", (2 * n + 1, 2 * n + 1))
        im.putdata([int(255 * strength * 0.91 ** math.hypot(i - n, j - n)) if math.hypot(i - n, j - n) < n else 0 for j in range(2 * n + 1) for i in range(2 * n + 1)])
        return im
    return cv.cached(("spread", round(strength, 2)), make)


class Set:
    """A still camera on the town."""

    def __init__(self, town, x0, y0, w, h):
        self.x0, self.y0, self.w, self.h = x0, y0, w, h
        self.bare, self.still = town.ground(x0, y0, w, h)
        self.cam = (x0 * 16, y0 * 16)

    def stage(self, dyn):
        lm = self.still.copy()
        for x, y, r, g, b in dyn:
            im = spread(1.0)
            q = Image.merge("RGB", [im.point(lambda v, k=k: min(255, int(v * k))) for k in (r, g, b)])
            i, j = int(x // 16) - self.x0 - 26, int(y // 16) - self.y0 - 26
            box = (max(0, -i), max(0, -j), min(q.width, self.w - i), min(q.height, self.h - j))
            if box[0] < box[2] and box[1] < box[3]:
                at = (i + box[0], j + box[1])
                q = q.crop(box)
                lm.paste(ImageChops.lighter(lm.crop((at[0], at[1], at[0] + q.width, at[1] + q.height)), q), at)
        st = Stage(self.w * 16, self.h * 16, self.cam, ImageChops.multiply(self.bare, lm.resize((self.w * 16, self.h * 16), Image.BILINEAR)))
        st.lm = lm
        return st

    def light_at(self, st, x, y):
        i, j = int(x // 16) - self.x0, int(y // 16) - self.y0
        return st.lm.getpixel((max(0, min(self.w - 1, i)), max(0, min(self.h - 1, j))))


def glows(row):
    """The moving lights of a tick (GhostLight, Effects)."""
    out, b = [], row.get("b")
    if b and b["fade"] > 0:
        cold = b["phase"] == "Dying" and 64 < b["time"] < C["FarewellTick"] + 10
        k = b["fade"] * (0.2 if cold else 1.4 if b["fury"] else 1)
        flare = 1 + b["throw"] / 30 if 0 <= b["throw"] <= 36 else 1
        (gx, gy), (ex, ey) = cv.seen(b, "Lantern"), cv.seen(b, "Eye")
        out += [(b["x"] + gx, b["y"] + gy, 0.2 * k * flare, 0.6 * k * flare, 0.45 * k * flare), (b["x"] + ex, b["y"] + ey, 0.15 * k, 0.45 * k, 0.35 * k), (b["x"], b["y"] + 8, 0.12 * k, 0.42 * k, 0.30 * k)]
    for tr in row["tr"]:
        for s in tr["seg"][::2]:
            v = s[4] * tr["fade"]
            out.append((s[0], s[1], 0.2 * v, 0.55 * v, 0.45 * v))
    out += [(f[0], f[1], 0.15, 0.5, 0.4) for f in row["fl"]]
    out += [(r[0], r[1], 0.1 + 0.2 * r[2], 0.35 + 0.4 * r[2], 0.3 + 0.3 * r[2]) for r in row["ri"]]
    return out


class Walker:
    """The stand-in, in Jaeger armor."""

    def __init__(self):
        self.parts = [ap.load_frames(p, 1)[0] for p in ("Content/MechArmy/Items/JaegerMask_Head.png", "Content/MechArmy/Items/JaegerPlate_Body.png", "Content/MechArmy/Items/JaegerGreaves_Legs.png")] if os.path.exists(
            "Content/MechArmy/Items/JaegerMask_Head.png") else jaeger()
        self.run = 0.0

    def draw(self, st, p, light):
        self.run += abs(p[2]) * TPF * 1.3 / 8
        im = ap.compose(*self.parts, 6 + int(self.run) % 14 if abs(p[2]) > 0.4 else 0, [0] * 20)
        im = ImageOps.mirror(im) if p[4] < 0 else im
        rgb, a = cv.premultiplied(im)
        x, y = st.at(p[0], p[1])
        st.put(rgb, a, x - 20, y + 2 - 58, (*[min(255, int(v * 0.8 + 50)) for v in light], 255))


def jaeger():
    import update_0_75_0_sim as f
    return [ap.load_frames(p, 1)[0] for p in f.SETS["Jaeger"]]


FONT = {}


def say(im, x, y, text, colour=(236, 226, 190), size=16, centre=False):
    d = ImageDraw.Draw(im)
    f = FONT.setdefault(size, ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", size))
    x -= d.textlength(text, font=f) / 2 if centre else 0
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1), (-1, -1)):
        d.text((x + dx, y + dy), text, fill=(14, 12, 18), font=f)
    d.text((x, y), text, fill=colour, font=f)


def play(args, name, a, b, view, file, note=None, focus=None, slack=8, follow=None):
    """A recorded stretch, each picture as the game would draw it."""
    import update_0_77_0_sim as g
    import update_0_78_0_sim as later
    town = cv.cached("town", lambda: Town(args))
    rows = [json.loads(line) for line in open(os.path.join(args.trace, "trace_conductor_%s.jsonl" % name), encoding="utf-8")][:b]
    cam = Set(town, *view(town, rows) if callable(view) else view)
    sh, fire, who = cv.Shaders(args.bench), cv.Fire(), Walker()
    ghost = Image.open(os.path.join(args.vanilla, "NPC_316.png")).convert("RGBA")
    asked = {}
    for k in range(a, len(rows), TPF):                              # everything the shader has to do, at once
        r = rows[k]
        q = r.get("b")
        if q:
            if 0 < q["fade"] < 1:
                asked[(k, "veil")] = sh.veil("%s%d" % (name, k), q, 1 - q["fade"], k / 60)
            gates = cv.warnings(Stage(1, 1, (-9999, -9999)), q)
            for n, (x, y, open_, seed) in enumerate(gates):
                asked[(k, "gate", n)] = sh.gate("%s%d_%d" % (name, k, n), 62.0, open_, 1.0, seed, k / 60)
        for n, (x, y, open_, i) in enumerate(r["ri"]):
            asked[(k, "rift", n)] = sh.gate("r%s%d_%d" % (name, k, n), 27.0, open_, 1.7, i * 0.381966 % 1, k / 60)
    sh.b.run()
    shots = []
    for k in range(max(0, a - 60), len(rows)):
        r = rows[k]
        fire.tick(r, rows[k - 1] if k else None)
        if k < a or (k - a) % TPF:
            continue
        st = cam.stage(glows(r))
        q = r.get("b")
        if q:
            x, y = (round(v) for v in st.at(q["x"], q["y"]))
            gates = cv.warnings(st, q)
            for n, (gx, gy, _, _) in enumerate(gates):
                sh.draw_gate(st, asked[(k, "gate", n)], *st.at(gx, gy))
            fire.draw(st, "behind", cam.light_at(st, q["x"], q["y"] + 20))
            if 0 < q["fade"] < 1:
                sh.draw_veil(st, asked[(k, "veil")], x, y)
            elif q["fade"] >= 1:
                li = tuple(int(v + (255 - v) * (0.75 if q["fury"] else 0.58)) for v in cam.light_at(st, q["x"], q["y"] - 80))
                cv.jet(st, q, x, y)
                cv.body(st, q, x, y, li)
                cv.lights(st, q, x, y)
        fire.pieces(st, (170, 165, 175))
        fire.draw(st, "front")
        for gx, gy, alpha, face, i in r["gh"]:
            fr = ghost.crop((0, (k // 8 % 4) * ghost.height // 4, ghost.width, (k // 8 % 4 + 1) * ghost.height // 4))
            rgb, al = cv.premultiplied(ImageOps.mirror(fr) if face > 0 else fr)
            m = 1 - alpha / 255
            px, py = st.at(gx, gy)
            st.put(rgb, al, px - fr.width / 2, py - fr.height / 2 - 2, cv.times((125, 228, 186, 170), m))
        fire.draw(st, "train")
        for n, (rx, ry, _, _) in enumerate(r["ri"]):
            sh.draw_gate(st, asked[(k, "rift", n)], *st.at(rx, ry))
        for tr in r["tr"]:
            cv.train(st, tr)
        cv.flames(st, r)
        who.draw(st, r["p"], cam.light_at(st, r["p"][0], r["p"][1] - 24))
        if note:
            note(st.img, r, k)
        shots.append(st.img)
    g.SLACK[file] = slack
    g.f.base.DATE = DATE
    del later
    g.save(shots, file, args, focus or (60, 40, shots[0].width - 60, shots[0].height - 40))


def wide(cx, cy, w=56, h=32):
    """A view round a point of the street (tiles from it)."""
    def view(town, rows):
        x, y = int(town.street[0] // 16), int(town.street[1] // 16)
        return x + cx - w // 2, y + cy - h, w, h
    return view


@scene
def scene_fight(args):
    play(args, "hover", 60, 600, wide(6, 5, 62, 32), "boss-cursed-conductor-fight")


@scene
def scene_loop(args):
    play(args, "loop", 6, 420, wide(-4, 24, 60, 50), "boss-cursed-conductor-loop")


@scene
def scene_whistle(args):
    play(args, "whistle", 6, 420, wide(-6, 8, 66, 34), "boss-cursed-conductor-whistle")


@scene
def scene_intro(args):
    play(args, "intro", 0, 200, wide(-20, 3, 44, 27), "boss-cursed-conductor-intro")


@scene
def scene_burst(args):
    play(args, "burst", 6, 130, wide(-20, 3, 44, 27), "boss-cursed-conductor-burst")


@scene
def scene_death(args):
    play(args, "death", 8, 240, wide(-20, 3, 56, 27), "boss-cursed-conductor-death")


@scene
def scene_compare(args):
    """0.80.0's beside him, tick by tick through the same stretch: floating, the whistle, the train sent."""
    import re
    import update_0_77_0_sim as g
    rows = [json.loads(line)["b"] for line in open(os.path.join(args.trace, "trace_conductor_loop.jsonl"), encoding="utf-8")]
    rows = rows[:10] and rows[0:150]
    old = {n: Image.open(os.path.join(args.old, "CursedConductor%s.png" % n)).convert("RGBA") for n in ("", "_Near", "_Glow", "_Rotor", "_Smoke")}
    text = open(os.path.join(args.old, "CursedConductorRigData.cs"), encoding="utf-8").read()
    bob = [int(v) for v in re.search(r"Bob = \{([^}]*)\}", text).group(1).split(",")]

    def frame_of(b, tick):
        """CursedConductor.ResolveFrame as it was."""
        t = b["time"]
        if b["phase"] != "Loop":
            return tick // 8 % 6
        if t < 60:
            return 6 if t < 6 else 10 + t // 8 % 2
        t -= 60
        return 12 if t < 6 else 13 + t // 10 % 2 if t < 40 else 15 if t < 46 else tick // 8 % 6
    W, H, foot = 340, 270, 222
    fire, shots, lead = cv.Fire(), [], 96
    calm = [dict(rows[0], clock=rows[0]["clock"] - lead + k, ph=(rows[0]["clock"] - lead + k) // 5 % 16, u=R["Idle2"] + (rows[0]["clock"] - lead + k) // 5 % 16, set=2, phase="Hover", throw=-1, pas=[-1] + rows[0]["pas"][1:]) for k in range(lead)]
    clear = [dict(q, throw=-1, pas=[-1] + q["pas"][1:]) for q in rows]
    puffs, rng = [], random.Random(4)
    for tick, b in enumerate(calm + clear):
        b = dict(b, x=0, y=0, vx=0, vy=0, flip=0)
        fire.tick({"b": b, "tr": [], "ri": []})
        f = frame_of(b, tick)
        for q in puffs:
            q[2] += 1
            q[3] = q[3] * 0.94 - 0.05
            q[1] += q[3]
            q[0] += q[4]
        if tick % 3 == 0:
            puffs.append([rng.uniform(-6, 6) - 5, 0, 0, 2.9 * rng.uniform(0.85, 1.15), rng.uniform(-0.4, 0.4)])
        puffs = [q for q in puffs if q[2] < 48]
        if tick % TPF:
            continue
        page = Image.new("RGB", (W * 2 + 6, H), (10, 10, 14))
        a = Stage(W, H, (0, 0), night(W, H))
        x, y = W // 2 + 6, foot
        for px, py, age, _, _ in puffs:
            k = min(4, int(age / 48 * 5))
            rgb, al = cv.premultiplied(old["_Smoke"].crop((0, k * 26, 24, k * 26 + 24)))
            a.put(rgb, al, x + px - 12, y + py - 12, cv.times((150, 150, 160, 255), 0.85 * (1 if age < 29 else 1 - (age - 29) / 19)))
        cx, cy = f % 2 * 118, f // 2 * 146
        for n in ("", "_Rotor", "_Near", "_Glow"):
            if n == "_Rotor":
                im, px, py = old[n].crop((0, tick // 2 % 4 * 10, 30, tick // 2 % 4 * 10 + 8)), x - 20, y - 24 + bob[f]
            else:
                im, px, py = old[n].crop((cx, cy, cx + 116, cy + 144)), x - 58, y - 142
            rgb, al = cv.premultiplied(im)
            a.put(rgb, al, px, py)
        c = Stage(W, H, (0, 0), night(W, H))
        c.cam = (-W // 2, -foot)
        fire.draw(c, "behind")
        cv.jet(c, b, W // 2, foot)
        cv.body(c, b, W // 2, foot, (255, 255, 255))
        cv.lights(c, b, W // 2, foot)
        fire.draw(c, "front")
        say(a.img, 12, 10, "Before")
        say(c.img, 12, 10, "Now")
        page.paste(a.img, (0, 0))
        page.paste(c.img, (W + 6, 0))
        shots.append(page)
    g.SLACK["boss-cursed-conductor-before-after"] = 6
    g.f.base.DATE = DATE
    g.save(shots, "boss-cursed-conductor-before-after", args, (30, 20, W * 2 - 20, H - 10))


def night(w, h):
    def make():
        im = Image.new("RGB", (w, h))
        d = ImageDraw.Draw(im)
        for k in range(9):
            d.rectangle((0, h * k // 9, w, h), fill=(26 + k * 3, 26 + k * 2, 40 + k * 2))
        return im
    return cv.cached(("night", w, h), make)


@scene
def scene_frames(args):
    """Every move, a pixel of the art to a pixel here."""
    from conductor_view import RT
    names = ["Idle2", "Idle0", "Idle4", "Turn", "Lift", "Blow", "Gasp", "Drop", "Wind", "Throw", "Points", "Back", "Tip", "Burst", "Fall", "Limp", "Salute"]
    titles = {"Idle2": "Floating", "Idle0": "Floating back (two steps of lean; one between)", "Idle4": "Floating on", "Turn": "He turns: mirrored at the last one, and back", "Lift": "The whistle: up, blown, a breath, down",
              "Wind": "He sends the train: drawn back, out, held, home", "Tip": "His entrance", "Burst": "Half his life gone", "Fall": "The end: struck, limp, and the last train whistles"}
    cw, ch, across = 132, 186, 16
    lines, row = [], []
    for n in names:
        if n in titles:
            if row:
                lines.append(row)
            lines.append(titles[n])
            row = []
        level = {"Idle0": 0, "Idle4": 4}.get(n, 6 if n in ("Blow", "Points", "Burst") else 2)
        for k in range(R[n + "Frames"]):
            row.append((R[n] + k, level, k))
            if len(row) == across:
                lines.append(row)
                row = []
    lines.append(row)
    lines = [q for q in lines if q]
    page = Image.new("RGB", (across * cw // 2 + 16, sum(26 if isinstance(q, str) else ch // 2 for q in lines) + 12), (34, 36, 48))
    y = 6
    for q in lines:
        if isinstance(q, str):
            say(page, 10, y + 4, q, (232, 205, 120), 14)
            y += 26
            continue
        for i, (u, level, k) in enumerate(q):
            st = Stage(cw, ch, (0, 0), Image.new("RGB", (cw, ch), (34, 36, 48)))
            b = dict(u=u, set=level, ph=k % 16, clock=k * 5, flip=0, thrust=1, x=0, y=0)
            cv.jet(st, b, 78, 172 - 6)
            cv.body(st, b, 78, 172 - 6, (255, 255, 255))
            page.paste(st.img.resize((cw // 2, ch // 2), Image.NEAREST), (8 + i * cw // 2, y))
        y += ch // 2
    del RT
    path = "%s/%s_boss-cursed-conductor-frames.png" % (args.out, DATE)
    page.save(path, optimize=True)
    print(path, page.size)


@scene
def scene_train(args):
    """The train on the straight, and the engine and a carriage at every fourth heading."""
    W, H = 960, 580
    st = Stage(W, H, (0, 0), night(W, H))
    seg, x = [], 880.0
    for k in range(8):
        seg.append([x, 84.0, 1.0, 0.0, 1.0])
        x -= 87 if k == 0 else 80
    for k in range(0, 60):
        cv.track(st, 40 + k * 16, 84, 1, 0, 0.55)
    cv.train(st, {"seg": seg, "fade": 1.0, "age": 6})
    for k in range(7):
        a = math.radians(-90 + 30 * k)
        cx = 74 + k * 135
        cv.train(st, {"seg": [[cx, 230, math.cos(a), math.sin(a), 1.0]], "fade": 1.0, "age": k * 2})
        for n, (kind, y) in enumerate(((1, 345), (3, 440), (7, 520))):                       # the three carriages: with the dead at the windows, the hearse, the last
            a = math.radians(-45 + 15 * k)
            seg = [[-900, 0, 1, 0, 0]] * 8
            seg[kind] = [cx, y, math.cos(a), math.sin(a), 1.0]
            cv.train(st, {"seg": seg, "fade": 1.0, "age": k * 5})
    path = "%s/%s_boss-cursed-conductor-train.png" % (args.out, DATE)
    st.img.save(path, optimize=True)
    print(path, st.img.size)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--trace")
    p.add_argument("--vanilla")
    p.add_argument("--bench")
    p.add_argument("--old")
    p.add_argument("--only")
    p.add_argument("--out", default="docs/media")
    p.add_argument("--contacts")
    args = p.parse_args()
    random.seed(1)
    for name in args.only.split(",") if args.only else SCENES:
        SCENES[name](args)


if __name__ == "__main__":
    main()
