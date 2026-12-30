"""D5 proof for Cogpunk 0.83.0: the Orbullom's ring; and what later scripts draw a recorded weapon with (its cogs, sparks, lash, field and slam: update_0_84_0_sim.py, update_0_85_0_sim.py, where
the Enchanted Cog's weapons are drawn since 0.85.0). Run from the repo root:

    python -P tools/sim/update_0_83_0_sim.py --vanilla DIR [--out DIR] [--contacts DIR]

--vanilla: vanilla's textures as PNG (tools/fx-bench, mode xnb; its armor sheets as body_<n>.png or Armor_Body_<n>.png).

Writes docs/media/2026-12-26_artifact-orbullom.gif: worn over a robe, scales and plate, in the game's own order: the arm and the shoulder next to us are drawn after the head.
"""
import argparse
import json
import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import armor_preview as ap  # noqa: E402
import update_0_75_0_sim as f  # noqa: E402
import update_0_77_0_sim as g  # noqa: E402
import update_0_80_0_sim as last  # noqa: E402
from terrain import load_frames  # noqa: E402
from update_0_75_0_sim import add, blit, cached, consts, halo, sheet, words  # noqa: E402

DATE, TPF = "2026-12-26", 3
ORB, RUNE = "Content/Artifacts/Orbullom/", "Content/CogCultists/Weapons/"
CULT = tuple("Content/CogCultists/Armor/CogCultist" + s for s in ("Hood_Head.png", "Robes_Body.png", "Robes_Legs.png"))
SCENES = {}


def scene(fn):
    SCENES[fn.__name__.replace("scene_", "")] = fn
    return fn


def V(args, name):
    def find():
        for p in (os.path.join(args.vanilla, name + ".png"), os.path.join(args.vanilla, "..", "w85", "body", name.replace("Armor_Body_", "") + ".png")):
            if os.path.exists(p):
                return Image.open(p).convert("RGBA")
        raise SystemExit("no " + name)
    return cached(("v83", name), find)


def fade(im, k):
    return im if k >= 1 else f.faded(im, k)


def big(im, z):
    return im.convert("RGB").resize((im.width * z, im.height * z), Image.NEAREST)


# ================================================================================================
# the Orbullom
# ================================================================================================
OC = consts(ORB + "Orbullom.cs")


@scene
def scene_orb(args):
    """Three wearers: a gem robe, the Jungle set, the Spectre robe; the middle one casts."""
    Z, W, H = 3, 270, 120
    sets = ((60, 93, 52), (8, 14, 135), (66, 14, 218))
    legs = {0: 93, 1: 14, 2: 14}
    parts = [[Image.new("RGBA", (40, 1120)), V(args, "Armor_Body_%d" % b[0]), V(args, "Armor_Legs_%d" % legs[k])] for k, b in enumerate(sets)]
    back = last.sky(W, H, (16, 14, 38), (40, 34, 74))
    rng, d = random.Random(4), ImageDraw.Draw(back)
    for _ in range(50):
        x, y = rng.randrange(W) // 2 * 2, rng.randrange(H - 40) // 2 * 2
        d.rectangle((x, y, x + 1, y + 1), fill=rng.choice(((120, 118, 170, 255), (170, 170, 210, 255), (90, 84, 140, 255))))
    land = last.Land([6] * (W // 16 + 1), 8, V(args, "Tiles_2"), V(args, "Tiles_0"), 0.5)
    lit, flash, bolts, shots, floor = 0, 0, [], [], 96
    for t in range(300):
        cast = t % 24
        if cast == 10 and t < 290:
            if lit >= OC["Every"] - 1:
                lit, flash = 0, int(OC["FlashTicks"])
            else:
                lit += 1
            bolts.append([135 + 24, floor - 27, 0])
        flash = max(0, flash - 1)
        for b in bolts:
            b[0], b[2] = b[0] + 4.6, b[2] + 1
        bolts = [b for b in bolts if b[0] < W + 20]
        if t % TPF:
            continue
        im = back.copy()
        im.alpha_composite(land.img.crop((0, 0, W, H)), (0, 0))
        for k, x in enumerate((45, 135, 225)):
            walk = 6 + t // 4 % 14 if k != 1 else (3 if 6 <= cast < 20 else 0)
            last.globe(im, lambda crown, k=k, walk=walk: ap.compose(*parts[k], walk, [0] * 20, skin=True, face=False, crown=crown), x, floor, t + k * 40, lit if k == 1 else k + 1, flash / OC["FlashTicks"] if k == 1 else 0.0)
        if 6 <= cast < 20:
            blit(im, V(args, "Item_165").resize((21, 24), Image.NEAREST), 143, floor - 40)
        for x, y, age in bolts:
            for n in range(6, -1, -1):
                s = 18 - n * 2
                add(im, halo(s, s, (40, 90, 230)), (x - n * 5 - s / 2, y + math.sin((age - n) * 0.5) * 3 - s / 2), 0.9 - n * 0.12)
        out = big(im, Z).convert("RGBA")
        for k, (x, n) in enumerate(((45, "Sapphire Robe"), (135, "Jungle"), (225, "Spectre Robe"))):
            words(out, x * Z, 8, n, (196, 190, 226), 14)
        shots.append(out.convert("RGB"))
    g.SLACK["artifact-orbullom"] = 6
    g.save(shots, "artifact-orbullom", args, (60, 60, 700, 330))


# ================================================================================================
# the Enchanted Cog's weapons, off the server's own record
# ================================================================================================
SIZES = {"Head": ("RuneCogHead", 22, 12, math.pi / 2), "Small": ("RuneCogSmall", 26, 12, math.pi / 2), "Middle": ("RuneCog", 38, 12, math.pi / 2), "Saw": ("CogwrenchWheel", int(consts(RUNE + "CogwrenchData.cs")["WheelCell"]), 12, math.tau / 5)}
GLOW = (255, 170, 60)


def cog(img, x, y, angle, size, opacity=1.0):
    name, cell, frames, turn = SIZES[size]
    k = min(frames - 1, int((angle / turn - math.floor(angle / turn)) * frames))
    im = cached(("cog", name, k), lambda: sheet(RUNE + name).crop((0, k * (cell + 2), cell, k * (cell + 2) + cell)))
    blit(img, fade(im, opacity), round(x) - cell // 2, round(y) - cell // 2)


def shine(img, x, y, size, k, rgb=GLOW):
    s = int(size) // 2 * 2
    if s > 2 and k > 0:
        add(img, halo(s, s, rgb), (round(x) - s // 2, round(y) - s // 2), min(1.0, k))


def ghosts(img, trail, size, copies, k):
    name, cell = SIZES[size][:2]
    im = cached(("ghost", name), lambda: ImageChops.multiply(Image.composite(sheet(RUNE + name).crop((0, 0, cell, cell)).convert("RGB"), Image.new("RGB", (cell, cell)),
                                                                             sheet(RUNE + name).crop((0, 0, cell, cell)).getchannel("A")), Image.new("RGB", (cell, cell), (255, 176, 70))))
    for n in range(min(copies, len(trail)) - 1, 0, -1):
        x, y = trail[n]
        add(img, im, (round(x) - cell // 2, round(y) - cell // 2), k * (1 - n / copies))


class Sparks:
    def __init__(self):
        self.p, self.rng = [], random.Random(5)

    def burst(self, x, y, n, speed, drift=(0, 0), life=22):
        for _ in range(n):
            a, s = self.rng.uniform(0, math.tau), self.rng.uniform(0.2, 1) * speed
            self.p.append([x, y, math.cos(a) * s + drift[0], math.sin(a) * s + drift[1], life * self.rng.uniform(0.6, 1.1), self.rng.random() < 0.4])

    def tick(self):
        for q in self.p:
            q[0], q[1], q[2], q[3], q[4] = q[0] + q[2], q[1] + q[3], q[2] * 0.95, q[3] * 0.95 + 0.06, q[4] - 1
        self.p = [q for q in self.p if q[4] > 0]

    def draw(self, img):
        for x, y, _, _, life, pale in self.p:
            s = 4 if life > 9 else 2
            add(img, Image.new("RGB", (s, s), (255, 236, 170) if pale else (255, 178, 60)), (int(x) // 2 * 2, int(y) // 2 * 2), min(1.0, life / 10))


def load_trace(args, name):
    with open(os.path.join(args.trace, "trace_%s.jsonl" % name), encoding="utf-8") as h:
        return [json.loads(line) for line in h]


def turned(img, im, pivot, at, angle, k=1.0):
    """A sprite turned about a point of its own (radians, clockwise), as the game turns what is held."""
    s = int(math.hypot(im.width, im.height)) + 4
    pad = Image.new("RGBA", (s * 2, s * 2))
    pad.paste(im, (s - int(round(pivot[0])), s - int(round(pivot[1]))))
    pad = pad.rotate(-math.degrees(angle), resample=Image.NEAREST, center=(s, s))
    blit(img, fade(pad, k), round(at[0]) - s, round(at[1]) - s)


class Field:
    """The recorder's flat field with what was built on it, by day in the Hallow's evening light."""

    def __init__(self, args, rows, left, w, h, floor, walls=()):
        self.args, self.w, self.h, self.left, self.floor = args, w, h, left, floor
        x0 = rows[0]["p"][0]
        first, cols = math.floor((left) / 16), w // 16 + 2
        col = lambda c: round(100 + (c * 16 + 8 - x0) / 16)                            # noqa: E731
        ground = floor // 16
        heights = [ground - max([up for a, b, up in walls if a <= col(first + k) < b] or [0]) for k in range(cols)]
        self.land = last.Land(heights, h // 16 + 2, V(args, "Tiles_2"), V(args, "Tiles_0"), 0.62)
        self.dx = first * 16 - left
        self.back = last.sky(w, h, (44, 40, 86), (150, 104, 128), 9)

    def frame(self):
        im = self.back.copy()
        im.alpha_composite(self.land.img, (self.dx, 0)) if self.dx >= 0 else im.paste(self.land.img, (self.dx, 0), self.land.img)
        return im


SL = consts("Core/Combat/SlamSwing.cs")
WRENCH = consts(RUNE + "CogwrenchData.cs")
REACH, GRIP, WIDE, SCALE = WRENCH["Hub"] + 2, 20, WRENCH["Tip"] - 4, 1.1        # Cogwrench.Shape (its wheel's middle and radius), SwingPose.SwordScale


def slam_angle(done, ground):
    """SlamSwing.Angle."""
    ph = lambda a, b: max(0.0, min(1.0, (done - a) / (b - a)))                       # noqa: E731
    if done < SL["LiftEnd"]:
        return ground + (SL["RaisedAngle"] - ground) * (1 - (1 - ph(0, SL["LiftEnd"])) ** 3)
    if done < SL["HangEnd"]:
        return SL["RaisedAngle"] - SL["HangDrift"] * ph(SL["LiftEnd"], SL["HangEnd"])
    if done < SL["ImpactAt"]:
        a = SL["RaisedAngle"] - SL["HangDrift"]
        return a + (ground - a) * ph(SL["HangEnd"], SL["ImpactAt"]) ** 3
    return ground - (SL["BounceLift"] * math.sin(math.pi * ph(SL["ImpactAt"], SL["BounceEnd"])) if done < SL["BounceEnd"] else 0)


def slam_ground():
    """SlamSwing.GroundAngle, standing."""
    reach, below = 10 + (REACH - GRIP) * SCALE, 3 + WIDE * SCALE
    return max(SL["RestMin"], min(SL["RestMax"], math.asin(max(-1, min(1, 23 / math.hypot(reach, below)))) - math.atan2(below, reach)))


def slam_corner(cx, cy, a):
    """Where the sprite's corner is with the arm along `a` (decompiled Player.GetFrontHandPosition, full stretch, facing right)."""
    return cx + math.cos(a) * 10 - 4 - 3 * math.sin(a) - math.cos(a) * GRIP * SCALE, cy + math.sin(a) * 10 - 2 + 3 * math.cos(a) - math.sin(a) * GRIP * SCALE


def gunner(img, parts, gun, frame, done, cx, cy, rot):
    """CogGunLayer, in the game's order: what is under the gun, the gun, the near arm over it."""
    n = consts(gun + "Data.cs")
    w, h = int(n["Width"]), int(n["Height"])
    k = max(0, min(int(n["Frames"]) - 1, int(done * n["Frames"])))
    under, over = cached(("gunner", gun, frame), lambda: ap.compose(*parts, frame, [0] * 20, face=False, split=True))
    blit(img, under, round(cx) - 20, round(cy) + 21 + 2 - 58)
    turned(img, cached(("held", gun, k), lambda: sheet(gun + "_Held").crop((0, k * (h + 2), w, k * (h + 2) + h))), (n["HandX"], n["HandY"]), (cx - 2, cy - 2), rot)
    blit(img, over, round(cx) - 20, round(cy) + 21 + 2 - 58)


GEAR = consts(RUNE + "Cogmancer.cs")


def great_gear(img, x, y, way, left):
    """CogmancerGear.PreDraw."""
    o, tt, c = int(GEAR["OpenTicks"]), int(GEAR["TurnTicks"]), int(GEAR["CloseTicks"])
    age, way = o + tt + c - left, 1 if way >= 0 else -1
    if age < o:
        k, alpha = min(5, age * 6 // o), 1.0
    elif age < o + tt:
        turn = (age - o) // 3 % 12
        k, alpha = 6 + (turn if way > 0 else (12 - turn) % 12), 1.0
    else:
        gone = age - o - tt
        k, alpha = 18 + min(4, gone * 5 // c), 1 - gone / c * 0.5
    open_, shut, flash = min(1.0, age / o), min(1.0, left / c), max(0.0, 1 - age / 9)
    shine(img, x, y, 250 * open_, (0.38 + 0.35 * flash) * shut)
    pic = cached(("great", k), lambda: sheet(RUNE + "CogmancerGear").crop((k % 6 * 144, k // 6 * 144, k % 6 * 144 + 142, k // 6 * 144 + 142)))
    blit(img, fade(pic, alpha), round(x) - 71, round(y) - 71)
    shine(img, x, y, 60, 0.55 * open_ * shut)


def lash(img, pts, left):
    pic = sheet(RUNE + "RunespringWhipLash")
    part = lambda k: cached(("lash", k), lambda: pic.crop((0, k * 28, 16, k * 28 + 28)))        # noqa: E731
    tip = len(pts) - 1
    for k in range(1, tip):
        (ax, ay), (bx, by) = pts[k], pts[k + 1]
        n, a = math.hypot(bx - ax, by - ay), math.atan2(by - ay, bx - ax) - math.pi / 2
        s = 0.0
        while s < n:
            turned(img, part(1), (8, 5), (ax + (bx - ax) * s / max(1, n), ay + (by - ay) * s / max(1, n)), a)
            s += 8
        if k % 5 == 0:
            turned(img, part(2), (8, 6), (ax, ay), a)
    (ax, ay), (bx, by) = pts[0], pts[1]
    turned(img, part(0), (8, 8), (ax, ay), math.atan2(by - ay, bx - ax) - math.pi / 2)
    shine(img, pts[tip][0], pts[tip][1], 56, 0.38)
    cog(img, pts[tip][0], pts[tip][1], left * 0.42, "Small")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--vanilla", required=True)
    a.add_argument("--only", default="")
    a.add_argument("--out", default="docs/media")
    a.add_argument("--contacts", default="")
    args = a.parse_args()
    last.FRAMES = load_frames("art/templates/terrain_exposure.json")
    f.base.DATE = DATE
    for n in (args.only.split(",") if args.only else SCENES):
        SCENES[n](args)


if __name__ == "__main__":
    main()
