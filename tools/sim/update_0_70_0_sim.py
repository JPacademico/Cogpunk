"""D5 proofs for Cogpunk 0.70.0: Bezorro rebuilt, the crystal lizards, the Rhino Helmet, the Auto-Drinker, the ghost cog's heal. The fight is played
by the mod's own code on a dedicated server (tools/server-test --only bezorro --record: his own hall, a stand-in player) and written down tick by
tick, his frames picked by his own C# (Bezorro.BodyFrame); this only draws it, from the real sheets, by the C# drawing code's rules. Run from the
repo root:

    python -P tools/sim/update_0_70_0_sim.py --trace DIR --vanilla DIR [--only intro,moves,...] [--contacts DIR]

--trace: the server test's save folder (trace_*.jsonl, trace_hall.json). --vanilla: vanilla textures as PNG (Dust, Item_*).

Left out: lighting (the hall evenly lit), the parallax, most dust (vanilla's, without its turning), sound, the haze's bending light.
"""
import argparse
import io
import json
import math
import os
import random
import re
import subprocess
import sys

from PIL import Image, ImageDraw, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import armor_preview as ap  # noqa: E402
import update_0_65_0_sim as base  # noqa: E402
from update_0_65_0_sim import blit, load, snap, vanilla  # noqa: E402
from update_0_66_0_sim import cached, polished, shade  # noqa: E402
from update_2026_10_27_sim import TPF, consts  # noqa: E402

base.DATE = "2026-12-24"
BZ = "Content/Bosses/Bezorro/"
OLD = "b4ede66"                                               # the last commit with the old Bezorro
R = consts(BZ + "BezorroRigData.cs", BZ + "Bezorro.cs")
V = consts(BZ + "Bezorro.Visuals.cs", BZ + "Bezorro.cs")
T = base.tables(BZ + "BezorroRigData.cs")
SINK = {m.group(1): [int(v) for v in m.group(2).split(",")] for m in
        re.finditer(r'\("(\w+)", \w+, new sbyte\[\] \{([^}]*)\}\)', open("Content/Visuals/GroundContactData.cs", encoding="utf-8").read())}
PLANES = {"Far": "_Far", "Body": "", "Glow": "_Glow", "Light": "_Light", "Case": "_Wings", "Wing": "_Wings"}
SHEETS = {}


def sheet(path):
    if path not in SHEETS:
        SHEETS[path] = load(path + ".png")
    return SHEETS[path]


def packed(plane, frame):
    """A frame off the packed sheet and its origin, or None."""
    x, y, w, h, ox, oy = T[plane + "Frames"][frame * 7 + 1:frame * 7 + 7]
    if w <= 0:
        return None
    return cached((plane, frame), lambda: sheet(BZ + "Bezorro" + PLANES[plane]).crop((x, y, x + w, y + h))), ox, oy


def draw_plane(img, plane, frame, x, y, flip, light=None, alpha=1.0, add=0.0, sink=0, whole=False, tint=None):
    """DepthLayers.DrawFrame: the origin at (x, y) of the picture."""
    got = packed(plane, frame)
    if got is None:
        return
    src, ox, oy = got
    visible = src.height if whole else min(src.height, oy + 2 - sink)
    if visible <= 0:
        return

    def make():
        im = src.crop((0, 0, src.width, visible))
        if tint:
            im = Image.merge("RGBA", tuple(c.point(lambda v, t=t: v * t // 255) for c, t in zip(im.split()[:3], tint)) + (im.split()[3],))
        elif light:
            im = shade(im, light)
        return ImageOps.mirror(im) if flip else im
    blit(img, cached(("cut", plane, frame, visible, flip, light, tint), make), x - (src.width - ox) if flip else x - ox, y - oy, alpha=alpha, add=add)


def strip(img, path, row, w, h, gap, x, y, alpha=1.0, add=0.0):
    """A cell of a strip, its middle at (x, y)."""
    blit(img, cached((path, row), lambda: sheet(path).crop((0, row * (h + gap), w, row * (h + gap) + h))), snap(x - w / 2), snap(y - h / 2), alpha=alpha, add=add)


# ================================================================================================
# his hall, from the server's own tiles
# ================================================================================================
class Hall:
    """The ruins' arena as the world generator built it, drawn from the mod's tile and wall sheets with vanilla's framing."""

    def __init__(self, trace):
        h = json.load(open(os.path.join(trace, "trace_hall.json"), encoding="utf-8"))
        self.x0, self.y0 = h["x0"] * 16, h["y0"] * 16
        rows, names, walls = h["rows"], h["names"], h["walls"]
        rng = random.Random(4)
        w, n = len(rows[0]), len(rows)
        self.image = Image.new("RGBA", (w * 16, n * 16), (20, 18, 30, 255))
        dark = (140, 134, 170)

        def tex(name):
            return sheet(name.replace("Cogpunk/", "", 1))
        for y in range(n):
            for x in range(w):
                wall = walls.get(str(rows[y][x][1]))
                if wall:
                    fx, fy = 36 * rng.choice((1, 2, 3)), 36
                    self.image.alpha_composite(shade(tex(wall).crop((fx + 8, fy + 8, fx + 24, fy + 24)), dark), (x * 16, y * 16))
        solid = [[rows[y][x][2] == 1 for x in range(w)] for y in range(n)]
        brick = "Cogpunk/Content/Secrets/Ruins/Tiles/FundamentalArenaBrickTile"
        for y in range(n):
            for x in range(w):
                if not solid[y][x]:
                    continue
                name = names.get(str(rows[y][x][0]), brick)
                name = name if "Brick" in name else brick

                def at(dx, dy):
                    return not (0 <= x + dx < w and 0 <= y + dy < n) or solid[y + dy][x + dx]
                v, up, dn, lf, rt = rng.randrange(3), not at(0, -1), not at(0, 1), not at(-1, 0), not at(1, 0)
                if up and lf:
                    c = (2 * v, 3)
                elif up and rt:
                    c = (1 + 2 * v, 3)
                elif dn and lf:
                    c = (2 * v, 4)
                elif dn and rt:
                    c = (1 + 2 * v, 4)
                elif up:
                    c = (1 + v, 0)
                elif dn:
                    c = (1 + v, 2)
                elif lf:
                    c = (0, v)
                elif rt:
                    c = (4, v)
                else:
                    c = (1 + v, 1)
                src = tex(name).crop((c[0] * 18, c[1] * 18, c[0] * 18 + 16, c[1] * 18 + 16))
                self.image.alpha_composite(shade(src, (214, 208, 234)), (x * 16, y * 16))


class Scene(base.Scene):
    """The hall, a camera on a point of it."""

    def __init__(self, w, h, zoom, hall):
        super().__init__(w, h, zoom, 0)
        self.hall = hall
        self.light = (228, 226, 240)

    def look(self, x, y, first=False):
        lo, hi = self.hall.x0 + 16, self.hall.x0 + self.hall.image.width - self.w - 16
        want = max(lo, min(hi, x - self.w / 2)), max(self.hall.y0 + 16, min(self.hall.y0 + self.hall.image.height - self.h, y - self.h / 2))
        self.cam = list(want) if first else [a + (b - a) * 0.10 for a, b in zip(self.cam, want)]

    def start(self, _=None):
        self.img = Image.new("RGBA", (self.w, self.h), (20, 18, 30, 255))
        jolt = snap(self.shake * (1 if len(self.frames) % 2 else -1))
        self.origin = (-snap(self.cam[0]), -snap(self.cam[1]) + jolt)
        blit(self.img, self.hall.image, self.origin[0] + self.hall.x0, self.origin[1] + self.hall.y0)


class Tape:
    def __init__(self, name, args):
        self.rows = [json.loads(line) for line in open(os.path.join(args.trace, "trace_%s.jsonl" % name), encoding="utf-8")]
        self.stride, self.ghosts, self.trail, self.flash = 0.0, [], 999, 999


def draw_player(scene, row, tape):
    x, y, vx, vy, face = row["p"]
    tape.stride += abs(vx) * 1.3
    frame = 5 if abs(vy) > 0.01 else 0 if abs(vx) < 0.3 else 6 + int(tape.stride / 8) % 14
    sx, sy = scene.at(x, y)
    img = cached(("run", frame, scene.light), lambda: shade(ap.compose(*polished(), frame, [0] * 20), scene.light))
    blit(scene.img, img if face == 1 else ImageOps.mirror(img), snap(sx) - 20, snap(sy) + 2 - 58)


# ================================================================================================
# Bezorro.Visuals.cs
# ================================================================================================
def quad(scene, a, b, width, rgb, k):
    """Leg/Polyline: a line of light added to the scene."""
    if k <= 0.01:
        return
    (ax, ay), (bx, by) = scene.at(*a), scene.at(*b)
    length = math.hypot(bx - ax, by - ay)
    if length < 1:
        return
    nx, ny = (by - ay) / length * width / 2, -(bx - ax) / length * width / 2
    lay = Image.new("RGBA", scene.img.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).polygon([(ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny), (ax - nx, ay - ny)], fill=tuple(int(v) for v in rgb) + (255,))
    box = lay.getbbox()
    if box:
        blit(scene.img, lay.crop(box), box[0], box[1], add=min(1.0, k))


def polyline(scene, path, share, width, rgb, k):
    total = sum(math.dist(a, b) for a, b in zip(path, path[1:])) * share
    for a, b in zip(path, path[1:]):
        n = math.dist(a, b)
        if n < 1 or total <= 0:
            continue
        t = min(1.0, total / n)
        quad(scene, a, (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), width, rgb, k)
        total -= n


EMBER, GOLD, BAND, VIOLET, LILAC, WHITE = (236, 113, 40), (255, 199, 90), (163, 48, 26), (124, 107, 224), (198, 189, 255), (255, 255, 255)
SLOW = {"Intro", "Marking"}


def telegraphs(scene, z, tape):
    path, t, phase = [tuple(q) for q in z["path"]], z["at"], z["ph"]
    if len(path) < 2:
        return
    if phase == "ZCharge":
        grow, hot = min(1.0, t / 12), max(0.0, min(1.0, (t - 12) / (R["ZChargeTicks"] - 12)))
        pulse = 0.6 + 0.4 * math.sin(t * (0.3 + hot * 0.6))
        polyline(scene, path, grow, R["ZHalfWidth"] * 2, BAND, 0.08 + 0.14 * hot)
        polyline(scene, path, grow, 2 + hot * 2, EMBER, (0.5 + 0.5 * hot) * pulse)
    elif phase == "FinalDash" and t < R["PathTelegraph"]:
        pulse = 0.55 + 0.45 * math.sin(t * 0.9)
        polyline(scene, path, 1.0, 40, BAND, 0.16 * pulse)
        polyline(scene, path, 1.0, 4, GOLD, pulse)
    elif phase in ("ZCut", "FinalDash", "Intro"):
        if tape.trail < V["TrailTicks"] and not z["hid"]:
            k = 1 - tape.trail / V["TrailTicks"]
            polyline(scene, path, 1.0, 10 * k + 2, VIOLET, 0.6 * k)
            polyline(scene, path, 1.0, 2 + 2 * k, WHITE, k)
    elif phase in ("Marking", "MarkDash"):
        marks(scene, path, t, phase == "MarkDash")


def marks(scene, path, t, striking):
    every, windup = int(R["MarkDashEvery"]), int(R["MarkDashWindup"])
    for k in range(1, len(path)):
        a, b = path[k - 1], path[k]
        if not striking:
            grow = max(0.0, min(1.0, (t - (R["MarkFirst"] + (k - 1) * R["MarkEvery"]) + 1) / V["MarkLineGrow"]))
            c = (a[0] + (b[0] - a[0]) * grow, a[1] + (b[1] - a[1]) * grow)
            quad(scene, a, c, 90, BAND, 0.12)
            quad(scene, a, c, 2, EMBER, 0.62 + 0.38 * math.sin(t * 0.22 + k * 1.7))
            continue
        age = t - (windup + (k - 1) * every)
        if age < 0:
            hot = max(0.0, min(1.0, 1 + age / (2 * every)))
            quad(scene, a, b, 90, BAND, 0.10 + 0.12 * hot)
            quad(scene, a, b, 2 + 2 * hot, tuple(p + (q - p) * hot for p, q in zip(EMBER, GOLD)), 0.6 + 0.4 * math.sin(t * (0.25 + 0.65 * hot) + k * 1.7))
        elif age < V["TrailTicks"]:
            f = 1 - age / V["TrailTicks"]
            quad(scene, a, b, 10 * f + 2, VIOLET, 0.6 * f)
            quad(scene, a, b, 2 + 2 * f, WHITE, f)
    size = int(V["MarkSize"])
    for k in range(1, len(path)):
        if not striking:
            age = max(0, t - (R["MarkFirst"] + (k - 1) * R["MarkEvery"]))
            ring = int(age / V["MarkStampTicks"]) if age < V["MarkStampFrames"] * V["MarkStampTicks"] else 3
        else:
            left = windup + (k - 1) * every + R["MarkDashTicks"] - 1 - t
            if left < 0:
                continue
            ring = 4 if left <= every and int(t / 3) % 2 == 0 else 3
        x, y = scene.at(*path[k])
        strip(scene.img, BZ + "BezorroMark", ring, size, size, 2, x, y)
        if ring >= 1:
            strip(scene.img, BZ + "BezorroMark", 5 + k - 1, size, size, 2, x, y)


def rift(scene, z):
    t, w, h = z["at"], int(V["RiftW"]), int(V["RiftH"])
    if z["ph"] != "Intro":
        return
    o, c = R["IntroRiftOpen"], R["IntroRiftClose"]
    if t >= c + 15:
        return
    frame = int(t * 4 / o) if t < o else 4 + int(t / 5) % 4 if t < c else 8 + int((t - c) / 5)
    x, y = scene.at(*z["rift"])
    strip(scene.img, BZ + "BezorroRift", min(10, frame), w, h, 2, x, y - h / 2 + 4)


def draw_bezorro(scene, z, tape):
    x, y = scene.at(z["x"], z["y"])
    flip, frame = z["d"] == 1, z["f"]
    if z["hid"]:
        return
    sink = SINK["Bezorro"][frame] if frame < len(SINK["Bezorro"]) else 0
    ax, ay = snap(x), snap(y + sink)
    for gx, gy, gf, gd, age in tape.ghosts:
        if age < 14:
            px, py = scene.at(gx, gy)
            gs = SINK["Bezorro"][gf]
            draw_plane(scene.img, "Body", gf, snap(px), snap(py + gs), gd == 1, tint=(140, 120, 230), alpha=(1 - age / 14) * 0.45, sink=gs)
    light = scene.light
    left = 1.0
    if z["ph"] == "Dying" and z["at"] > R["DeathTicks"] - R["HelmetFade"]:
        left = max(0.0, min(1.0, (R["DeathTicks"] - z["at"]) / R["HelmetFade"]))
    if z["air"] > 0.2:
        tilt = T["BackTilt"][frame]
        beat = int(z["clock"] / (1 if z["dodge"] or z["dash"] else V["WingFlapTicks"])) % int(R["Beats"])
        jx, jy = ax + (-T["BackX"][frame] if flip else T["BackX"][frame]), ay + T["BackY"][frame]
        far = tuple(int(v * 0.88) for v in light)
        half = z["air"] < 0.8
        draw_plane(scene.img, "Case", tilt + (int(R["Tilts"]) if half else 0), jx, jy, flip, light=far, whole=True)
        if not half:
            draw_plane(scene.img, "Wing", tilt * int(R["Beats"]) + beat, jx, jy, flip, light=far, alpha=V["WingOpacity"], whole=True)
    else:
        draw_plane(scene.img, "Far", frame, ax, ay, flip, light=light, sink=sink, alpha=left)
    draw_plane(scene.img, "Body", frame, ax, ay, flip, light=light, sink=sink, alpha=left)
    draw_plane(scene.img, "Glow", frame, ax, ay, flip, sink=sink, alpha=left)
    if tape.flash < 8:
        draw_plane(scene.img, "Body", frame, ax, ay, flip, add=1 - tape.flash / 8, sink=sink)
    draw_plane(scene.img, "Light", frame, ax, ay, flip, add=1.0, sink=sink)
    life, most = z["shield"]
    if z["ph"] == "Shield" and life > 0 and most > 0:
        w, h = int(V["ShieldW"]), int(V["ShieldH"])
        share = life / most
        row = 5 if share < 0.34 else 4 if share < 0.67 else int(z["at"] / 6) % 4
        strip(scene.img, BZ + "BezorroShield", row, w, h, 2, x, y - int(V["ShieldMiddle"]), add=0.7 + 0.2 * math.sin(z["at"] * 0.18))
    gleam(scene, z, ax, ay, flip, frame)


def gleam(scene, z, ax, ay, flip, frame):
    s, t, ph = -1 if flip else 1, z["at"], z["ph"]
    eye, tip = (ax + s * T["EyeX"][frame], ay + T["EyeY"][frame]), (ax + s * T["TipX"][frame], ay + T["TipY"][frame])
    n, spot = int(V["GleamFrames"]) * 3, None
    if ph == "Parry" and 0 <= t - R["ParryRaise"] + 2 < n:
        spot, k = tip, (t - R["ParryRaise"] + 2) / 3
    elif ph == "ZCharge" and 2 <= t < 2 + n:
        spot, k = eye, (t - 2) / 3
    elif ph == "Shield" and 0 <= t - R["ShieldDraw"] + 4 < n:
        spot, k = tip, (t - R["ShieldDraw"] + 4) / 3
    elif ph == "Marking":
        local = t if t < R["MarkFirst"] else (t - R["MarkFirst"]) % R["MarkEvery"]
        if local < n and (t < R["MarkFirst"] or (t - R["MarkFirst"]) // R["MarkEvery"] < 4):
            spot, k = eye, local / 3
    if spot:
        g = int(V["GleamSize"])
        strip(scene.img, BZ + "BezorroGleam", min(3, int(k)), g, g, 2, spot[0], spot[1], add=1.0)


def effects(scene, z, tape, old):
    """The sparks and jolts that go with his moments (Bezorro.Visuals' dust, thinned)."""
    new = lambda ph, at: z["ph"] == ph and z["at"] >= at and not (old and old["ph"] == ph and old["at"] >= at)  # noqa: E731
    x, y, s = z["x"], z["y"], -1 if z["d"] == 1 else 1
    if new("Counter", 1):
        tape.flash = 0
        scene.burst(x + s * -44, y - 110, 16, 4, (263, 27))
        scene.shake = 5
    if new("ZCut", 1) or new("Intro", R["IntroSlash"]) or new("FinalDash", R["PathTelegraph"]):
        tape.trail = 0
        scene.shake = 7
        if z["ph"] != "ZCut":
            tape.flash = 0
    if new("Stunned", 1):
        scene.burst(x, y - 60, 26, 6, (263, 27))
        scene.shake = 7
    if z["ph"] == "Dying":
        if new("Dying", 1):
            tape.flash = 0
            scene.burst(x, y - 60, 14, 5, (263, 263))
            scene.shake = 6
        ends = tape.ends
        if new("Dying", ends["plant"]):
            scene.burst(x + s * T["TipX"][int(R["End"]) + 6], y - 2, 12, 2.4, (1, 263))
            scene.shake = 4
        if new("Dying", ends["kneel"]):
            scene.burst(x, y - 2, 12, 2.4, (1, 1))
            scene.shake = 5
        for k in range(3):
            if new("Dying", ends["crack"][k]):
                scene.burst(x, y - 50, 8 + 4 * k, 3 + k, (27, 263))
        if ends["part"] <= z["at"] < ends["helmet"]:
            scene.spray(x - 34, y - 96, 68, 88, 27 if int(z["at"]) % 2 else 263, 0, -1.6)
        if new("Dying", ends["land"]):
            scene.burst(x + s * T["EyeX"][int(R["End"] + R["EndFrames"]) - 1], y - 8, 8, 1.8, (1, 1))
        if new("Dying", R["DeathTicks"] - R["HelmetFade"]):
            scene.burst(x + s * T["EyeX"][int(R["End"] + R["EndFrames"]) - 1], y - 16, 14, 2.6, (6, 6))


def end_ticks():
    text = open(BZ + "Bezorro.Frames.cs", encoding="utf-8").read()
    lens = [int(v) for v in re.findall(r"\d+", re.search(r"EndTicks = \{([^}]*)\}", text).group(1))]
    at = [sum(lens[:k]) for k in range(len(lens) + 1)]
    crack, part, helm = (int(R[n] - R["End"]) for n in ("EndCrack", "EndPart", "EndHelmet"))
    return {"plant": at[6], "kneel": at[8], "crack": at[crack:crack + 3], "part": at[part], "helmet": at[helm], "land": at[helm + 4]}


NAGA = consts("Content/Secrets/Nagas/NagaRigData.cs")
SLASH = consts(BZ + "Projectiles/BezorroSlash.cs")


def draw_naga(scene, n):
    path, f = "Content/Secrets/Nagas/" + n["k"], n["f"]
    cw, ch, ox, oy = (int(NAGA[k]) for k in ("CellWidth", "CellHeight", "OriginX", "OriginY"))
    cols = int(NAGA.get("Columns", 1))
    x, y = scene.at(n["x"], n["y"])
    flip = n["d"] == 1
    for suffix in ("_Far", "", "_Near", "_Glow"):
        def make(suffix=suffix):
            c, r = f % cols, f // cols
            im = sheet(path + suffix).crop((c * (cw + 2), r * (ch + 2), c * (cw + 2) + cw, r * (ch + 2) + min(ch, oy + 2)))
            im = im if suffix == "_Glow" else shade(im, scene.light)
            return ImageOps.mirror(im) if flip else im
        blit(scene.img, cached((path, suffix, f, flip), make), snap(x) - (cw - ox if flip else ox), snap(y) - oy)


def draw_shot(scene, q):
    x, y = scene.at(q["x"], q["y"])
    if q["k"] != "BezorroSlash":
        quad(scene, (q["x"] - q["vx"], q["y"] - q["vy"]), (q["x"] + q["vx"], q["y"] + q["vy"]), 2, (226, 190, 169), 0.9)
        return
    w, h = int(SLASH["FrameWidth"]), int(SLASH["FrameHeight"])
    turn = round(math.degrees(math.atan2(q["vy"], q["vx"])))
    frame = (int(SLASH["Lifetime"]) - q["left"]) // int(SLASH["FrameTicks"]) % int(SLASH["Frames"])
    im = cached(("wave", frame, turn), lambda: sheet(BZ + "Projectiles/BezorroSlash").crop((0, frame * (h + 2), w, frame * (h + 2) + h)).rotate(-turn, Image.NEAREST, expand=True))
    if q["a"] == 1:
        n = math.hypot(q["vx"], q["vy"]) or 1
        for k in (2, 1):
            blit(scene.img, im, x - q["vx"] / n * 14 * k - im.width / 2, y - q["vy"] / n * 14 * k - im.height / 2, add=0.45 / k)
    blit(scene.img, im, x - im.width / 2, y - im.height / 2)
    blit(scene.img, im, x - im.width / 2, y - im.height / 2, add=0.55 if q["a"] == 1 else 0.3)


def play(name, args, traces, size=(440, 272), zoom=2, focus=None, texts=(), extra=None, still=0):
    """Recorded stretches one after another: (trace, from, to, slowed: every n-th tick instead of every TPF-th)."""
    hall = cached("hall", lambda: Hall(args.trace))
    scene = Scene(size[0], size[1], zoom, hall)
    for trace, a, b in traces:
        tape = Tape(trace, args)
        tape.ends = end_ticks()
        rows = tape.rows[a:b]
        old = tape.rows[a - 1].get("b") if a else None
        for k, row in enumerate(rows):
            z = row.get("b")
            fx, fy = (focus or default_focus)(row, z)
            if k == 0:
                scene.look(fx, fy, True)
                scene.dust, scene.shake = [], 0
            for _ in range(1):
                scene.look(fx, fy)
            tape.trail += 1
            tape.flash += 1
            tape.ghosts = [(gx, gy, gf, gd, age + 1) for gx, gy, gf, gd, age in tape.ghosts if age < 14][-6:]
            if z:
                if (z["dodge"] or z["dash"]) and k % 2 == 0:
                    tape.ghosts.append((z["x"], z["y"], z["f"], z["d"], 0))
                effects(scene, z, tape, old)
            scene.tick()
            if k % TPF == 0:
                scene.start()
                if z:
                    rift(scene, z)
                    telegraphs(scene, z, tape)
                for n in row["n"]:
                    draw_naga(scene, n)
                if z:
                    draw_bezorro(scene, z, tape)
                for g in row["g"]:
                    helmet_on_ground(scene, g, k)
                draw_player(scene, row, tape)
                for q in row["q"]:
                    draw_shot(scene, q)
                scene.draw_effects()
                if extra:
                    extra(scene, row, k, trace)
                for t, x0, x1, s in texts:
                    if t == trace and x0 <= a + k < x1:
                        scene.label(12, 10, s)
                scene.push()
            else:
                tape.stride += abs(row["p"][2]) * 1.3
            old = z
    for _ in range(still):
        scene.frames.append(scene.frames[-1])
    scene.save(name)


def default_focus(row, z):
    px, py = row["p"][:2]
    if not z:
        return px, py - 60
    return (z["x"] + px) / 2, min(-104, (z["y"] + py) / 2 - 70)


def helmet_on_ground(scene, g, k):
    path = BZ + "Items/RhinoHelmet"
    if not os.path.exists(path + ".png"):
        return
    im = sheet(path)
    x, y = scene.at(*g)
    bob = round(math.sin(k * 0.06)) * 2
    glow = cached(("bloom", 1), lambda: bloom(46, (126, 230, 160)))
    blit(scene.img, glow, x - glow.width / 2, y - glow.height / 2 + bob, add=0.5)
    blit(scene.img, im, snap(x - im.width / 2), snap(y - im.height / 2) + bob)


def bloom(r, rgb):
    im = Image.new("RGBA", (r * 2, r * 2), (0, 0, 0, 0))
    px = im.load()
    for y in range(r * 2):
        for x in range(r * 2):
            d = math.hypot(x - r + 0.5, y - r + 0.5) / r
            if d < 1:
                k = (1 - d) ** 2
                px[x, y] = tuple(int(v * k) for v in rgb) + (255,)
    return im


SCENES = {}


def scene(fn):
    SCENES[fn.__name__.replace("scene_", "").replace("_", "-")] = fn
    return fn


@scene
def scene_intro(args):
    play("boss-bezorro-intro", args, [("intro", 45, 285)], size=(480, 272), focus=lambda r, z: ((z["rift"][0] + r["p"][0]) / 2, -104) if z else (r["p"][0], -104))


@scene
def scene_moves(args):
    play("boss-bezorro-moves", args, [("moves", 0, 600)], focus=lambda r, z: ((z["x"] * 2 + r["p"][0]) / 3, min(-104, z["y"] - 84)))


@scene
def scene_cuts(args):
    play("boss-bezorro-parry-and-flurry", args, [("parry", 20, 118), ("flurry", 20, 270)])


@scene
def scene_dashes(args):
    play("boss-bezorro-z-and-dashes", args, [("z", 20, 130), ("dashes", 20, 172)])


@scene
def scene_marks(args):
    play("boss-bezorro-marks", args, [("marks", 14, 245)], size=(480, 290))


@scene
def scene_shield(args):
    play("boss-bezorro-shield", args, [("shield", 20, 74), ("shield", 230, 372), ("stun", 60, 290)])


@scene
def scene_death(args):
    play("boss-bezorro-death", args, [("death", 26, 330)], focus=lambda r, z: (z["x"], -104) if z else (r["g"][0][0] if r["g"] else r["p"][0], -104))


# ================================================================================================
# the crystal lizards: CrystalLizard.cs step by step (Calm, Startle, Flee, Dig), in a cave of vanilla stone
# ================================================================================================
LZ = "Content/Underground/NPCs/CrystalLizard"
L, LR = consts(LZ + ".cs", LZ + "RigData.cs"), consts(LZ + "RigData.cs")
IDLE_STEPS = [int(v) for v in re.search(r"IdleSteps = \{([^}]*)\}", open(LZ + ".cs", encoding="utf-8").read()).group(1).split(",")]
GEMS = ("amethyst", "topaz", "sapphire", "emerald", "ruby", "diamond", "amber", "jade")


def grid_cell(src, index, columns, w, h):
    c, r = index % columns, index // columns
    return src.crop((c * (w + 2), r * (h + 2), c * (w + 2) + w, r * (h + 2) + h))


def lizard(img, frame, gem, x, y, flip, light=None, buried=0, tail=True):
    """CrystalLizard.PreDraw: the ground point at (x, y) of the picture; the far legs, the body in its gem's column, its gem's glow."""
    cw, ch, ox, oy = (int(LR[k]) for k in ("CellWidth", "CellHeight", "OriginX", "OriginY"))
    sink = SINK["CrystalLizard"][frame]
    visible = min(ch, oy + 2 - sink - buried)
    if visible <= 0:
        return
    for suffix, columns, column in (("_Far", 1, 0), ("", int(LR["MiddleColumns"]), gem + (0 if tail else 8)), ("_Glow", 8, gem)):
        def make(suffix=suffix, columns=columns, column=column):
            im = grid_cell(sheet(LZ + suffix), frame * columns + column, columns, cw, ch).crop((0, 0, cw, visible))
            im = shade(im, light) if light and suffix != "_Glow" else im
            return ImageOps.mirror(im) if flip else im
        blit(img, cached(("liz", suffix, frame, column, visible, flip, light), make), snap(x) - (cw - ox if flip else ox), snap(y) + sink + buried - oy)


def framed(solid, tex, light):
    """Tiles in vanilla's framing: solid[row][column]."""
    n, w, rng = len(solid), len(solid[0]), random.Random(4)
    out = Image.new("RGBA", (w * 16, n * 16))
    for y in range(n):
        for x in range(w):
            if not solid[y][x]:
                continue

            def at(dx, dy):
                return not (0 <= x + dx < w and 0 <= y + dy < n) or solid[y + dy][x + dx]
            v, up, dn, lf, rt = rng.randrange(3), not at(0, -1), not at(0, 1), not at(-1, 0), not at(1, 0)
            c = ((2 * v, 3) if up and lf else (1 + 2 * v, 3) if up and rt else (2 * v, 4) if dn and lf else (1 + 2 * v, 4) if dn and rt else
                 (1 + v, 0) if up else (1 + v, 2) if dn else (0, v) if lf else (4, v) if rt else (1 + v, 1))
            out.alpha_composite(shade(tex.crop((c[0] * 18, c[1] * 18, c[0] * 18 + 16, c[1] * 18 + 16)), light), (x * 16, y * 16))
    return out


class Cave(base.Scene):
    """A stretch of cavern: floor[c] and roof[c] are rows, the floor's 0 at y = 0."""
    TOP, DEEP = 18, 5

    def __init__(self, w, h, zoom, floor, roof):
        super().__init__(w, h, zoom, 0)
        self.floor_rows, tex = floor, vanilla("Tiles_1")
        rows = [[r - self.TOP >= floor[c] or r - self.TOP < roof[c] for c in range(len(floor))] for r in range(self.TOP + self.DEEP)]
        self.image = Image.new("RGBA", (len(floor) * 16, len(rows) * 16))
        wall = framed([[True] * 24 for _ in range(len(rows))], tex, (64, 62, 78))
        for x in range(0, self.image.width, wall.width):
            self.image.alpha_composite(wall, (x, 0))
        self.image.alpha_composite(framed(rows, tex, (188, 184, 200)))
        self.light = (206, 204, 220)

    def ground(self, x):
        return self.floor_rows[max(0, min(len(self.floor_rows) - 1, int(x // 16)))] * 16

    def blocked(self, l, r, bottom):
        """The highest floor under a box that is over its feet, or None."""
        tops = [self.floor_rows[c] * 16 for c in range(int(l // 16), int((r - 0.01) // 16) + 1) if 0 <= c < len(self.floor_rows)]
        top = min(tops)
        return top if top < bottom - 0.01 else None

    def look(self, x, y, first=False):
        want = max(16, min(self.image.width - self.w - 16, x - self.w / 2)), y - self.h * 0.62
        self.cam = list(want) if first else [a + (b - a) * 0.16 for a, b in zip(self.cam, want)]

    def start(self, _=None):
        self.img = Image.new("RGBA", (self.w, self.h), (16, 15, 22, 255))
        self.origin = (-snap(self.cam[0]), -snap(self.cam[1]))
        blit(self.img, self.image, self.origin[0], self.origin[1] - self.TOP * 16)


class LizardWalk:
    """GridWalkerNPC.Run and CrystalLizard's phases on the cave's floor; x is the hitbox's middle, y its feet."""

    def __init__(self, cave, x, gem):
        self.cave, self.x, self.y, self.gem = cave, x, cave.ground(x), gem
        self.vx = self.vy = self.counter = self.step = 0.0
        self.dir, self.phase, self.timer, self.hit, self.flee = -1, "calm", 0, False, 1
        self.half = (L["BodyRight"] - L["BodyLeft"]) / 2

    def run(self, d, speed, accel, jump):
        want = d * speed
        self.vx = min(want, self.vx + accel) if self.vx < want else max(want, self.vx - accel)
        ahead = self.cave.blocked(self.x - self.half + self.vx, self.x + self.half + self.vx, self.y)
        if ahead is not None and self.y - ahead <= 16 and self.vy == 0:
            self.step, self.y = self.step + self.y - ahead, ahead                 # Collision.StepUp: a single tile, the sprite eased up
            self.hit = False
        if self.hit and self.vy == 0:
            self.vy = -jump

    def tick(self, px):
        self.timer += 1
        t = self.timer
        if self.phase == "calm":
            beat = t % int(L["CalmCycle"])
            self.run(self.dir, L["CalmSpeed"] if beat < L["CalmWalkTicks"] else 0, L["CalmAccel"], 4)
            if t % 10 == 0 and abs(px - self.x) < 14 * 16:
                self.flee, self.phase, self.timer = (1 if self.x >= px else -1), "flee", 0
        elif self.phase == "flee":
            landed = self.vy == 0
            self.dir = self.flee
            self.run(self.flee, L["FleeSpeed"], L["FleeAccel"], L["JumpSpeed"])
            if t >= L["FleeTicks"] and landed:
                self.phase, self.timer, self.vy = "dig", 0, 0
        else:
            self.vx *= 0.6
        self.vy = min(10, self.vy + 0.3)
        self.hit = False
        if self.cave.blocked(self.x - self.half + self.vx, self.x + self.half + self.vx, self.y) is not None and self.vx:
            self.hit, self.vx = True, 0
        self.x += self.vx
        floor = min(self.cave.floor_rows[c] * 16 for c in range(int((self.x - self.half) // 16), int((self.x + self.half - 0.01) // 16) + 1))
        self.y += self.vy
        if self.y >= floor and self.vy > 0:
            self.y, self.vy = floor, 0
        self.step = max(0, self.step - 3)
        self.counter = (self.counter + abs(self.vx)) % (LR["RunStep"] * LR["RunFrames"])

    @property
    def gone(self):
        return self.phase == "dig" and self.timer >= L["DigTicks"]

    def draw(self, scene):
        buried = 0
        if self.phase == "dig":
            f = int(LR["Dig"]) + min(int(LR["DigFrames"]) - 1, int(self.timer * LR["DigFrames"] / L["DigTicks"]))
            buried = int(min(1, self.timer / L["DigTicks"]) * LR["CellHeight"]) & ~1
        elif self.phase == "flee" and self.timer < L["AlertTicks"]:
            f = int(LR["Alert"]) + (0 if self.timer < 3 else 1)
        elif self.phase == "flee" and self.vy != 0:
            f = int(LR["Run"]) + 1
        elif self.phase == "flee" or abs(self.vx) > 0.2:
            f = int(LR["Run"]) + int(self.counter / LR["RunStep"]) % int(LR["RunFrames"])
        else:
            f = int(LR["Idle"]) + IDLE_STEPS[max(0, min(len(IDLE_STEPS) - 1, int(self.timer % L["CalmCycle"] - L["CalmWalkTicks"]) // 9))]
        shift = -(L["BodyLeft"] + L["BodyRight"]) / 2
        x, y = scene.at(self.x - shift * (1 if self.dir == 1 else -1), self.y + self.step)
        lizard(scene.img, f, self.gem, x, y, self.dir == 1, scene.light, buried)


@scene
def scene_lizard(args):
    floor = [0] * 160
    for a, b, h in ((34, 40, -1), (40, 47, -2), (47, 52, -1), (62, 72, -3), (72, 80, -4), (80, 86, -2), (96, 104, 1), (118, 160, -7)):
        floor[a:b] = [h] * (b - a)
    rng = random.Random(7)
    roof, h = [], -12
    for c in range(160):
        h = max(-14, min(-11, h + (rng.choice((-1, 0, 1)) if c % 4 == 0 else 0)))
        roof.append(h - (4 if c >= 60 else 0) + (0 if c < 110 else -1))
    cave = Cave(400, 190, 2, floor, roof)
    liz, px, stride, k = LizardWalk(cave, 380, 4), -60.0, 0.0, 0
    liz.timer = 70
    cave.look(300, 0, True)
    while not liz.gone and k < 590:
        before = liz.phase, liz.timer
        liz.tick(px)
        far = liz.x - px
        speed = 1.6 if liz.phase == "calm" else 4.6
        px += speed
        stride += speed * 1.3
        cave.look(liz.x - (70 if liz.phase == "calm" else -30), liz.y)
        if liz.phase == "dig" and liz.timer % 3 == 0:
            cave.spray(liz.x - 26, liz.y - 6, 52, 6, 0, cave.rng.uniform(-2, 2), cave.rng.uniform(-3, -1), False)
        if k % 12 == 0:
            cave.spray(liz.x - 20, liz.y - 22, 40, 8, 90, life=18, scale=0.6)
        cave.tick()
        if k % TPF == 0:
            cave.start()
            py = cave.ground(px)
            sx, sy = cave.at(px, py)
            frame = 0 if not speed else 6 + int(stride / 8) % 14
            blit(cave.img, cached(("run", frame, cave.light), lambda: shade(ap.compose(*polished(), frame, [0] * 20), cave.light)), snap(sx) - 20, snap(sy) + 2 - 58)
            liz.draw(cave)
            cave.draw_effects()
            cave.push()
        k += 1
    for _ in range(10):
        cave.frames.append(cave.frames[-1])
    cave.save("underground-crystal-lizard")


def old_image(path):
    return cached(("old", path), lambda: Image.open(io.BytesIO(subprocess.run(["git", "show", "%s:%s" % (OLD, path)], capture_output=True, check=True).stdout)).convert("RGBA"))


def old_consts(path):
    text = subprocess.run(["git", "show", "%s:%s" % (OLD, path)], capture_output=True, check=True).stdout.decode("utf-8")
    return {m.group(1): int(m.group(2)) for m in re.finditer(r"(\w+) = (-?\d+)", text)}


def on(cell, size, at, zoom=1, back=(46, 50, 62)):
    """A cell on its own ground, `zoom` times bigger."""
    out = Image.new("RGBA", size, back + (255,))
    out.alpha_composite(cell, at)
    return out.resize((size[0] * zoom, size[1] * zoom), Image.NEAREST)


def poster(name, groups, width, args):
    """Named rows of cells on a dark ground, wrapped at `width` px."""
    from PIL import ImageFont
    font, big = ImageFont.truetype(base.FONT, 15), ImageFont.truetype(base.FONT, 22)
    out, y = Image.new("RGB", (width, 9000), (46, 50, 62)), 12
    d = ImageDraw.Draw(out)
    for title, cells in groups:
        d.text((14, y), title, fill=(236, 214, 112), font=big if not cells else font)
        y += 32 if not cells else 22
        x, tall = 14, 0
        for c in cells:
            if x + c.width > width - 10:
                x, y, tall = 14, y + tall + 8, 0
            out.paste(c.convert("RGB"), (x, y), c.split()[3])
            x += c.width + 6
            tall = max(tall, c.height)
        y += tall + (14 if cells else 0)
    path = "%s/%s_%s.png" % (args.out, base.DATE, name)
    out.crop((0, 0, width, y)).save(path, optimize=True)
    print(path, (width, y))


def new_lizard(frame, gem, tail=True):
    img = Image.new("RGBA", (104, 50))
    lizard(img, frame, gem, 46, 48, False, None, 0, tail)
    return img


@scene
def scene_lizard_frames(args):
    o = old_consts(LZ + "RigData.cs")
    cw, ch = o["CellWidth"], o["CellHeight"]

    def old(frame, gem):
        img = Image.new("RGBA", (104, 50))
        for suffix, columns in (("_Far", 1), ("", o["MiddleColumns"]), ("_Glow", 8)):
            im = grid_cell(old_image(LZ + suffix + ".png"), frame * columns + (gem if columns > 1 else 0), columns, cw, ch)
            img.alpha_composite(im, (2, 50 - ch))
        return img
    I, A, Ru, D = (int(LR[k]) for k in ("Idle", "Alert", "Run", "Dig"))
    pairs = [on(old(o["Idle"], 4), (108, 54), (2, 2), 3), on(new_lizard(I, 4), (108, 54), (2, 2), 3), on(old(o["Run"] + 2, 2), (108, 54), (2, 2), 3), on(new_lizard(Ru + 2, 2), (108, 54), (2, 2), 3)]
    poster("underground-crystal-lizard-frames", [("The Crystal Lizard", []), ("Before and after, at rest and running (3x)", pairs),
           ("Its crystals are the gem it drops: " + ", ".join(GEMS), [on(new_lizard(I, g), (106, 52), (1, 1), 2) for g in range(8)]),
           ("Without its tail", [on(new_lizard(Ru + 3, g, False), (106, 52), (1, 1), 2) for g in (1, 5, 6)]),
           ("Resting: it breathes, tastes the air, flicks its tail, blinks", [on(new_lizard(I + k, 0), (106, 52), (1, 1), 2) for k in range(int(LR["IdleFrames"]))]),
           ("It has noticed you", [on(new_lizard(A + k, 3), (106, 52), (1, 1), 2) for k in range(int(LR["AlertFrames"]))]),
           ("The run", [on(new_lizard(Ru + k, 7), (106, 52), (1, 1), 2) for k in range(int(LR["RunFrames"]))]),
           ("Digging away", [on(new_lizard(D + k, 6), (106, 52), (1, 1), 2) for k in range(int(LR["DigFrames"]))])], 1772, args)


# ================================================================================================
# the Rhino Helmet worn (RhinoHornsLayer), the Auto-Drinker at work
# ================================================================================================
WORN = {"Titanium": ("Armor_Body_56", "Armor_Legs_51"), "Hallowed": ("Armor_Body_24", "Armor_Legs_23"), "Frost": ("Armor_Body_27", "Armor_Legs_26"),
        "Beetle (Scale Mail)": ("Armor_Body_105", "Armor_Legs_98"), "Jaeger": ("Content/MechArmy/Armor/JaegerChestplate_Body", "Content/MechArmy/Armor/JaegerGreaves_Legs")}


def helmeted(name, frame):
    """A player in the helmet and a set's other two pieces, facing right, feet at (36, 92) of a 72 x 96 picture."""
    def make():
        body, legs = ((sheet(p) if "/" in p else vanilla(p)) for p in WORN[name])
        head, up = sheet(BZ + "Items/RhinoHelmet_Head"), sheet(BZ + "Items/RhinoHelmet_Horns")
        img = Image.new("RGBA", (72, 96))
        img.alpha_composite(ap.compose(head, body, legs, frame, [0] * 20, skin=True, face=False), (16, 34))
        img.alpha_composite(up, (0, 2 + ap.HEADGEAR_OFFSET[frame] - 2))
        return img
    return cached(("worn", name, frame), make)


@scene
def scene_helmet(args):
    from PIL import ImageFont
    small, big = ImageFont.truetype(base.FONT, 16), ImageFont.truetype(base.FONT, 24)
    names = list(WORN)
    w, h, z = 100 * len(names), 116, 2
    text = open(BZ + "Items/RhinoHelmet.cs", encoding="utf-8").read()
    n = {k: int(v) for k, v in re.findall(r"(\w+) = (\d+)", re.search(r"const int (Defense[^;]*);", text).group(1))}
    icon = sheet(BZ + "Items/RhinoHelmet")
    frames = []
    grass = framed([[False] * (len(names) * 7)] + [[True] * (len(names) * 7)] * 3, vanilla("Tiles_1"), (188, 184, 200))
    for k in range(28):
        img = Image.new("RGBA", (w, h), (70, 78, 104, 255))
        img.alpha_composite(grass.crop((k * 8 % 48, 0, k * 8 % 48 + w, 64)), (0, h - 34))
        for i, name in enumerate(names):
            img.alpha_composite(helmeted(name, 6 + (k + i * 3) % 14), (i * 100 + 14, h - 18 - 94))
        out = Image.new("RGB", (w * z, h * z + 104), (30, 32, 42))
        out.paste(img.resize((w * z, h * z), Image.NEAREST).convert("RGB"), (0, 74))
        d = ImageDraw.Draw(out)
        out.paste(icon.convert("RGB"), (14, 10), icon.split()[3])
        d.text((72, 8), "Rhino Helmet", fill=(126, 230, 160), font=big)
        d.text((72, 42), "%d defense, melee: +%d%% damage, +%d%% critical, +%d%% speed. Completes any melee or classless set, such as:" % (
            n["Defense"], n["MeleeDamage"], n["MeleeCrit"], n["MeleeSpeed"]), fill=(224, 228, 236), font=small)
        for i, name in enumerate(names):
            d.text((i * 100 * z + 100 - d.textlength(name, font=small) / 2, h * z + 79), name, fill=(236, 214, 112), font=small)
        frames.append(out)
    path = "%s/%s_artifact-rhino-helmet.gif" % (args.out, base.DATE)
    pal = [f.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=50, loop=0, optimize=True, disposal=1)
    print(path, len(frames), "frames, %.2f MB" % (os.path.getsize(path) / 1e6))
    if args.contacts:
        frames[0].save(os.path.join(args.contacts, "artifact-rhino-helmet.png"))


@scene
def scene_drinker(args):
    """AutoDrinkerPlayer: Healing Potions (100) in the bag, 400 life, blows of 65; then the sickness, and a minute later."""
    floor, roof = [0] * 60, [-13 - (c // 5) % 2 for c in range(60)]
    cave = Cave(360, 170, 2, floor, roof)
    potion, icon, sick = vanilla("Item_188"), sheet("Content/Dungeon/Items/AutoDrinker"), vanilla("Buff_21")
    slot = vanilla("Inventory_Back").resize((44, 44), Image.NEAREST)
    life, most, heal, stack, delay, x = 400, 400, 100, 5, 0, 420.0
    blows, cut, k, note = {50, 120, 190, 250}, 330, 0, ""
    cave.look(x, 0, True)
    shots = []
    while k < 480:
        if k == cut:
            delay = 45                                                   # the sickness almost over
        if k + 26 in blows:
            shots.append([x + 26 * 7, -30.0])
        for s in shots:
            s[0] -= 7
        if k in blows:
            life -= 65
            cave.number(x, -64, 65, (255, 120, 90))
            shots = [s for s in shots if s[0] > x + 8]
        delay = max(0, delay - 1)
        missing = most - life
        if delay == 0 and missing >= heal:
            life, stack, delay = life + heal, stack - 1, 3600
            cave.number(x, -84, heal, (110, 230, 110))
            for _ in range(7):
                cave.spray(x + 6, -46, 8, 6, 31, cave.rng.uniform(0.4, 1.4), -cave.rng.uniform(0.4, 1.2), True, 30)
        cave.tick()
        if k % TPF == 0:
            cave.start()
            sx, sy = cave.at(x, 0)
            blit(cave.img, cached(("run", 0, cave.light), lambda: shade(ap.compose(*polished(), 0, [0] * 20), cave.light)), snap(sx) - 20, snap(sy) + 2 - 58)
            for s in shots:
                ax, ay = cave.at(*s)
                blit(cave.img, cached("arrow", lambda: vanilla("Projectile_1").rotate(90, expand=True)), snap(ax) - 16, snap(ay) - 6)
            cave.draw_effects()
            for i, (im, label) in enumerate(((icon, ""), (potion, str(stack)))):
                cave.icon(slot, 14 + i * 50, 12)
                cave.icon(im, 14 + i * 50 + 22 - im.width // 2, 12 + 22 - im.height // 2)
                if label:
                    cave.label(14 + i * 50 + 26, 36, label)
            if delay:
                cave.icon(sick, 124, 12)
                cave.label(162, 18, "%d s" % math.ceil(delay / 60))
            cave.label(14, 64, "Life %d / %d" % (life, most), (255, 140, 120), "big")
            want = ("65 missing: a potion of 100 would be wasted" if missing == 65 else "Potion Sickness: %d missing, it waits like you would" % missing if delay and missing >= heal and k < cut else
                    "...a minute later" if cut <= k < cut + 45 else "100 missing: it drinks" if delay > 3500 else "")
            if want:
                cave.label(14, 90, want)
            cave.push()
        k += 1
    cave.save("dungeon-auto-drinker")


# ================================================================================================
# Bezorro: the old sprite, the user's own, the new one, and every frame
# ================================================================================================
GROUND = (46, 50, 62)
GROUPS = (("Standing, walking", ("Idle", "Walk")), ("Hovering, dodging in the air, jumping", ("Hover", "AirDash", "Jump")),
          ("The hand on the grip, then the draw: steep, and flat to pass over a low target", ("ToCoil", "Crouch", "Loose", "Steep", "Flat")),
          ("Back into the scabbard between cuts, and for good", ("Home", "Noto")), ("The parry: raised, held, struck", ("Raise", "Guard", "Clash")),
          ("The thrust that carries him, its hold, the blade lifted out of it", ("Thrust", "Hold", "Lift")), ("The shield's charge, the lean into the last dash", ("Charge", "Lean")),
          ("Shield broken: he reels, and hangs on his sword", ("Reel", "Stun")), ("His end", ("End",)))


def new_bezorro(frame):
    """His frame on the poster's own ground (the light is added to it), and the box it takes."""
    img = Image.new("RGBA", (360, 300), GROUND + (255,))
    x, y, box = 200, 270, [360, 300, 0, 0]
    for plane in ("Far", "Body", "Glow", "Light"):
        got = packed(plane, frame)
        if got is None:
            continue
        draw_plane(img, plane, frame, x, y, False, add=1.0 if plane == "Light" else 0.0, whole=True)
        im, ox, oy = got
        box = [min(box[0], x - ox), min(box[1], y - oy), max(box[2], x - ox + im.width), max(box[3], y - oy + im.height)]
    return img, box


def row_of(frames, pad=3):
    """Frames cut to their own width and one shared height, feet in line."""
    got = [new_bezorro(f) for f in frames]
    top, bottom = min(b[1] for _, b in got) - pad, max(b[3] for _, b in got) + pad
    return [im.crop((b[0] - pad, top, b[2] + pad, bottom)) for im, b in got]


@scene
def scene_frames(args):
    o = old_consts(BZ + "BezorroRigData.cs")

    def old(frame):
        img = Image.new("RGBA", (360, 300))
        for suffix in ("_Far", "_Shell", "", "_Near", "_Glow"):
            im = old_image(BZ + "Bezorro" + suffix + ".png")
            img.alpha_composite(grid_cell(im, frame, o["Columns"], o["Cell"], o["Cell"]), (200 - o["OriginX"], 270 - o["OriginY"]))
        b = img.getbbox()
        return img.crop((b[0] - 3, 270 - 176, b[2] + 3, 274))
    mine = Image.open("art/BeetleKnight.png").convert("RGBA")
    yours = Image.new("RGBA", (112, 180))
    yours.alpha_composite(mine, (5, 180 - 4 - mine.getbbox()[3]))
    rows = [("Bezorro", []), ("Your sprite; then before: standing, parrying, cutting, dashing, stunned", [yours] + [old(o[k]) for k in ("Idle", "Guard", "Strike", "Dash", "Kneel")]),
            ("After, the same moments", row_of([int(R[k]) + e for k, e in (("Idle", 0), ("Guard", 0), ("Steep", 2), ("Thrust", 1), ("Stun", 0))]))]
    seen = 0
    for title, names in GROUPS:
        frames = [int(R[n]) + k for n in names for k in range(int(R.get(n + "Frames", 1)))]
        seen += len(frames)
        rows.append(("%s (%d)" % (title, len(frames)), row_of(frames)))
    print("frames shown", seen, "of", int(R["Frames"]))
    poster("boss-bezorro-frames", rows, 1720, args)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--trace", required=True)
    p.add_argument("--vanilla", required=True)
    p.add_argument("--only", default="")
    p.add_argument("--out", default="docs/media")
    p.add_argument("--contacts")
    args = p.parse_args()
    base.ARGS = args
    random.seed(1)
    for name in args.only.split(",") if args.only else SCENES:
        SCENES[name](args)


if __name__ == "__main__":
    main()
