"""D5 proofs for 0.36.0 (2026-12-10): the Jade Cursed Glaives' transformations, their smaller Fell crescents, the new fan and
the infused glow. Offline simulations with the real sheets and the C# constants (parsed from the sources). Run from the repo
root:

    python -P tools/sim/update_0_36_0_sim.py --glow-jobs JOBS --glow-dir DIR     # 1. the glow renders to ask FNA for
    fxtest.exe batch JOBS                                                        # 2. the FNA harness (see the cogpunk memory)
    python -P tools/sim/update_0_36_0_sim.py --glow-dir DIR [--only gif,png]     # 3. the proofs

Writes to docs/media/:
    2026-12-10_weapon-jade-glaive-forms.gif   two scenes. The Jade Demon Glaive, infused (its blades' glow is
              JadeGlaiveGlow.fxc rendered through tModLoader's own FNA, cell by cell, and added here): two crossing slashes
              (JadeGlaiveSlash: 16-tick swings, its own sheet on the base glaive's 3D swing, the shared phantom slash), each
              launching a Fell crescent (JadeFellSlash: 12 px a tick, its heading's row, forming / full / breaking) that
              pierces the first cursed enemy and ends in the second; every hit on a cursed enemy shares half its damage with
              the other cursed enemies (JadeGlaiveResearch.Share); then the throw (JadeGlaiveThrown: 16 px a tick for 22
              tiles, back at 18 turning 0.2 a tick) flies through a stone pillar with its fan (JadeFellThrowAura: 12 phases,
              0.33 rad a tick). The Fellflame Glaive, infused: its slashes and warmer crescents, Cursed Inferno on what they
              hit, then its jade beam (JadeFellBeam: hitscan, through the first enemy, stopping in the second, x3 on the one
              turned to jade), twice, 36 ticks apart.
    2026-12-10_weapon-jade-glaive-forms.png   the forms' inventory sprites beside the base glaive, their research icons in a
              node square, the Fell crescent before (0.35.0's drawn arc: radius 42, 10 px, 1.8 rad) and after (the sheet, every
              eighth heading), the fan's phases, the beam and its star; 2x over dark and light.

A simulation: no lighting, no world but a floor and a pillar, no netcode; the aim is level, so the slash frames aren't turned;
the enemies are the Rust Collector's first frame (cursed: a jade tint; turned to jade: solid jade); the player is the sims'
mannequin. Damage numbers are a character's with every node (64 base): illustrative.
"""
import argparse
import math
import os
import re
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT = "docs/media/"
FONT = "C:/Windows/Fonts/arialbd.ttf"
TPF = 3
W = "Content/Bosses/Jadey/Weapons/"
FORMS = ("JadeDemonGlaive", "FellflameGlaive")
GLOW_TINT = {"JadeDemonGlaive": (170, 255, 60), "FellflameGlaive": (215, 255, 50)}
GLOW_TIMES = (0.0, 0.5, 1.0, 1.5)
GLOW_STRENGTH = 0.6


# ---------------------------------------------------------------------------------------------------------------------
# constants from the C#
# ---------------------------------------------------------------------------------------------------------------------
def consts(*paths):
    out = {}
    for path in paths:
        src = open(path, encoding="utf-8").read()
        for m in re.finditer(r"const\s+(?:int|float|double)\s+([^;]+);", src):
            for part in m.group(1).split(","):
                if "=" not in part:
                    continue
                name, expr = (s.strip() for s in part.split("=", 1))
                expr = re.sub(r"(\d)f\b", r"\1", expr)
                try:
                    out.setdefault(name, float(eval(expr, {}, dict(out))))
                except Exception:
                    pass
    return out


def arrays(path):
    src = open(path, encoding="utf-8").read()
    return {m.group(1): [int(v) for v in m.group(2).split(",")]
            for m in re.finditer(r"readonly (?:short|byte|int)\[\] (\w+) = \{([^}]*)\}", src)}


R = consts(W + "JadeGlaiveRigData.cs")
RA = arrays(W + "JadeGlaiveRigData.cs")
F = consts(W + "JadeGlaiveFormRigData.cs")
FA = arrays(W + "JadeGlaiveFormRigData.cs")
TH = consts(W + "JadeGlaiveThrown.cs")
IT = consts(W + "JadeCursedGlaives.cs")
FELL = consts(W + "JadeFellProjectiles.cs")
BM = consts(W + "JadeFellBeam.cs")
JR = consts(W + "JadeGlaiveResearch.cs")


# ---------------------------------------------------------------------------------------------------------------------
# images
# ---------------------------------------------------------------------------------------------------------------------
def load(path):
    return Image.open(path).convert("RGBA")


def blit(dst, src, x, y, alpha=1.0):
    x, y = int(round(x)), int(round(y))
    if alpha < 1.0:
        src = src.copy()
        src.putalpha(src.getchannel("A").point(lambda a: int(a * alpha)))
    dst.alpha_composite(src, (max(0, x), max(0, y)), (max(0, -x), max(0, -y)))


def blit_add(dst, src, x, y, k=1.0, tint=(255, 255, 255)):
    """Added like vanilla's alpha-0 colours: the source's colour (where opaque) times the tint and k onto the scene."""
    x, y = int(round(x)), int(round(y))
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(dst.width, x + src.width), min(dst.height, y + src.height)
    if x1 <= x0 or y1 <= y0:
        return
    part = src.crop((x0 - x, y0 - y, x1 - x, y1 - y))
    rgb = Image.new("RGB", part.size, (0, 0, 0))
    rgb.paste(part.convert("RGB"), (0, 0), part.getchannel("A"))
    r, g, b = rgb.split()
    rgb = Image.merge("RGB", (r.point(lambda v: int(v * k * tint[0] / 255)), g.point(lambda v: int(v * k * tint[1] / 255)),
                              b.point(lambda v: int(v * k * tint[2] / 255))))
    region = dst.crop((x0, y0, x1, y1))
    a = region.getchannel("A")
    region = ImageChops.add(region.convert("RGB"), rgb).convert("RGBA")
    region.putalpha(a)
    dst.paste(region, (x0, y0))


def add_rgb(dst, img, x, y):
    """An opaque glow render (black = nothing) added."""
    rgba = img.convert("RGBA")
    blit_add(dst, rgba, x, y)


def text(img, xy, s, font, fill=(238, 241, 243)):
    d = ImageDraw.Draw(img)
    for ox, oy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        d.text((xy[0] + ox, xy[1] + oy), s, fill=(21, 22, 28), font=font)
    d.text(xy, s, fill=fill, font=font)


def player():
    import armor_preview as ap
    heads = ap.load_frames("Content/Scrap/Armor/ScrapHelmet_Head.png", 4)
    bodies = ap.load_frames("Content/Scrap/Armor/ScrapBreastplate_Body.png", 4)
    legs = ap.load_frames("Content/Scrap/Armor/ScrapLeggings_Legs.png", 4)
    return ap.compose(heads[0], bodies[0], legs[0], 0, [0] * 20)


def enemy():
    src = open("Content/Junkyard/NPCs/RustCollector.cs", encoding="utf-8").read()
    frames = int(re.search(r"FrameCount\s*=\s*(\d+)", src).group(1))
    sheet = load("Content/Junkyard/NPCs/RustCollector.png")
    fh = sheet.height // frames
    return sheet.crop((0, 0, sheet.width, fh - 2))


def tinted(img, rgb, amount):
    out = img.copy()
    px = out.load()
    for y in range(out.height):
        for x in range(out.width):
            r, g, b, a = px[x, y]
            if a:
                px[x, y] = (int(r + (rgb[0] - r) * amount), int(g + (rgb[1] - g) * amount), int(b + (rgb[2] - b) * amount), a)
    return out


def cell(sheet, col, row, w, h, gap=2):
    return sheet.crop((col * (w + gap), row * (h + gap), col * (w + gap) + w, row * (h + gap) + h))


# ---------------------------------------------------------------------------------------------------------------------
# the glow (FNA renders)
# ---------------------------------------------------------------------------------------------------------------------
def slash_cells(form):
    return int(FA["CellWidth"][FORMS.index(form)]), int(FA["CellHeight"][FORMS.index(form)])


def spin_cell(form):
    return int(FA["SpinCell"][FORMS.index(form)])


def glow_jobs(jobs_path, glow_dir):
    fx = os.path.abspath("Assets/Effects/JadeGlaiveGlow.fxc")
    lines = []
    for form in FORMS:
        cw, ch = slash_cells(form)
        sc = spin_cell(form)
        tint = GLOW_TINT[form]
        for kind in (0, 1):
            for f in range(int(R["FramesPerSlash"])):
                for ti, t in enumerate(GLOW_TIMES):
                    out = os.path.abspath(os.path.join(glow_dir, "%s_slash_%d_%d_%d.png" % (form, kind, f, ti)))
                    lines.append("\t".join(map(str, (fx, os.path.abspath(W + form + "_Slash.png"), out, kind * (cw + 2), f * (ch + 2), cw, ch,
                                                     t, GLOW_STRENGTH, *tint))))
        for k in range(int(R["SpinFrames"])):
            col, row = k // int(R["SpinRows"]), k % int(R["SpinRows"])
            for ti, t in enumerate(GLOW_TIMES):
                out = os.path.abspath(os.path.join(glow_dir, "%s_spin_%d_%d.png" % (form, k, ti)))
                lines.append("\t".join(map(str, (fx, os.path.abspath(W + form + "_Thrown.png"), out, col * (sc + 2), row * (sc + 2), sc, sc,
                                                 t, GLOW_STRENGTH, *tint))))
    os.makedirs(glow_dir, exist_ok=True)
    with open(jobs_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote %d glow jobs to %s" % (len(lines), jobs_path))


class Glow:
    def __init__(self, glow_dir):
        self.dir = glow_dir
        self.cache = {}

    def get(self, name):
        if self.dir is None:
            return None
        if name not in self.cache:
            p = os.path.join(self.dir, name)
            self.cache[name] = load(p) if os.path.exists(p) else None
        return self.cache[name]

    def slash(self, form, kind, f, tick):
        return self.get("%s_slash_%d_%d_%d.png" % (form, kind, f, (tick // 30) % len(GLOW_TIMES)))

    def spin(self, form, k, tick):
        return self.get("%s_spin_%d_%d.png" % (form, k, (tick // 30) % len(GLOW_TIMES)))


# ---------------------------------------------------------------------------------------------------------------------
# the scenes
# ---------------------------------------------------------------------------------------------------------------------
SW, SH, GROUND = 720, 300, 252
PX = 150
PC = (PX, GROUND - 21)                         # the wielder's centre (a 42 px tall player)
ENEMIES = (PX + 200, PX + 268, PX + 420)
PILLAR = (PX + 330, PX + 362)


class Number:
    def __init__(self, x, y, s, rgb, born):
        self.x, self.y, self.s, self.rgb, self.born = x, y, s, rgb, born


def backdrop(pillar):
    img = Image.new("RGBA", (SW, SH), (30, 32, 40, 255))
    d = ImageDraw.Draw(img)
    for x in range(0, SW, 16):
        d.rectangle([x, GROUND, x + 15, SH], fill=(66, 62, 72, 255), outline=(48, 45, 54, 255))
    if pillar:
        for y in range(GROUND - 96, GROUND, 16):
            for x in range(PILLAR[0], PILLAR[1], 16):
                d.rectangle([x, y, x + 15, y + 15], fill=(84, 80, 92, 255), outline=(52, 49, 58, 255))
    return img


def draw_slash(img, sheets, form, kind, age, glow, tick, front):
    """JadeGlaiveSlash.PreDraw facing right, aimed level: the trail on the base cells, the glaive on its form's, the glow."""
    length = IT["UseTime"] / JR["InfusionMultiplier"]
    p = min(1.0, age / length)
    f = min(int(p * R["FramesPerSlash"]), int(R["FramesPerSlash"]) - 1)
    if bool(RA["Near"][f]) != front:                 # frames behind the body are drawn before the player
        return
    cw, ch = slash_cells(form)
    k = FORMS.index(form)
    trail = cell(sheets[form + "_Trail"], kind, f, cw, ch)          # 0.36.1: the form's own trail, at its longer reach
    blit_add(img, trail, PC[0] - FA["OriginX"][k], PC[1] - FA["OriginY"][k], 0.85,
             (255, 255, 120) if form == "FellflameGlaive" else (140, 228, 88))
    glaive = cell(sheets[form + "_Slash"], kind, f, cw, ch)
    x, y = PC[0] - FA["OriginX"][k], PC[1] - FA["OriginY"][k]
    blit(img, glaive, x, y)
    g = glow.slash(form, kind, f, tick)
    if g is not None:
        add_rgb(img, g, x, y)


def fell_frame(sheets, age, left_ticks):
    if age < FELL["FormingTicks"]:
        f = 0
    elif left_ticks <= FELL["BreakingTicks"]:
        f = 3
    else:
        f = 1 + (int(age) // int(FELL["ShimmerTicks"])) % 2
    c = int(F["FellCell"])
    return cell(sheets["fell"], f, 0, c, c)       # heading 0: flying right


def scene(form, sheets, glow, font, gif_frames):
    """One form's scene: two slashes with crescents, then the throw (demon) or the beam (fellflame)."""
    hero = player()
    foe = enemy()
    cursed = tinted(foe, (96, 214, 150), 0.35)
    stone = tinted(foe, (96, 214, 150), 0.85)
    demon = form == "JadeDemonGlaive"
    states = ["cursed", "cursed", "cursed"] if demon else ["plain", "stone", "plain"]
    damage = 36 + 4 * 7
    slash_dmg = int(round(damage * JR["InfusionMultiplier"]))
    fell_dmg = int(round(damage * FELL["DamageScale"] * JR["InfusionMultiplier"]))
    numbers, flames = [], []
    crescents = []                                   # [x, age, hits, alive]
    glaive = None                                    # thrown: [x, y, vx, vy, phase, travelled, spin, hits]
    beams = []                                       # [start x, length, age, target]
    total = 150
    label = "Jade Demon Glaive" if demon else "Fellflame Glaive"
    for tick in range(total):
        # --- the swings and their crescents
        if tick in (0, 16):
            crescents.append([PC[0], 0, 0, True])
        for c in crescents:
            if not c[3]:
                continue
            c[0] += FELL["Speed"]
            c[1] += 1
            for i, ex in enumerate(ENEMIES):
                if c[2] < 2 and abs(c[0] - ex) < 14 and ("hit%d" % i) not in c:
                    c.append("hit%d" % i)
                    c[2] += 1
                    hit(numbers, flames, states, i, fell_dmg, tick, demon)
                    if c[2] >= 2:
                        c[3] = False                     # pierced once: the second enemy ends it
            if c[1] >= FELL["Life"]:
                c[3] = False
        # --- the throw (demon) / the beams (fellflame)
        if tick == 44 and demon:
            glaive = [PC[0], PC[1], TH["ThrowSpeed"], 0.0, 0, 0.0, 0, 0, 0.0]
        if glaive is not None:
            glaive[6] += 1
            glaive[8] += FELL["SpinRate"]
            if glaive[4] == 0:
                glaive[0] += glaive[2]
                glaive[5] += abs(glaive[2])
                if glaive[5] >= TH["RangePx"]:
                    glaive[4], glaive[7] = 1, 0
            else:
                hx, hy = PC[0] - glaive[0], PC[1] - glaive[1]
                dist = math.hypot(hx, hy)
                if dist < TH["CatchDistance"]:
                    glaive = None
                else:
                    want = (hx / dist * TH["ReturnSpeed"], hy / dist * TH["ReturnSpeed"])
                    glaive[2] += (want[0] - glaive[2]) * TH["ReturnTurn"]
                    glaive[3] += (want[1] - glaive[3]) * TH["ReturnTurn"]
                    glaive[0] += glaive[2]
                    glaive[1] += glaive[3]
            if glaive is not None and glaive[7] == 0:
                for i, ex in enumerate(ENEMIES):
                    if abs(glaive[0] - ex) < TH["HitSize"] / 2:
                        glaive[7] = 1                      # one enemy a way
                        hit(numbers, flames, states, i, int(round(damage * 1.2 * JR["InfusionMultiplier"])), tick, demon)
                        break
        if not demon and tick in (46, 46 + int(BM["RechargeTicks"])):
            start = PC[0] + BM["MuzzleDistance"]
            first, second = ENEMIES[0], ENEMIES[1]
            length = (second - start)                          # stops in the second enemy it crosses
            beams.append([start, length, 0])
            hit(numbers, flames, states, 0, int(round(damage * 1.2 * JR["InfusionMultiplier"])), tick, demon)
            mult = BM["PetrifiedMultiplier"] * (1.2 if states[1] == "stone" else 1.0)
            hit(numbers, flames, states, 1, int(round(damage * 1.2 * JR["InfusionMultiplier"] * mult)), tick, demon, tag=" x3")
        for b in beams:
            b[2] += 1
        if tick % TPF:
            continue
        # --- drawing
        img = backdrop(demon)
        for i, ex in enumerate(ENEMIES):
            spr = stone if states[i] == "stone" else cursed if states[i] == "cursed" else foe
            blit(img, spr, ex - spr.width // 2, GROUND - spr.height + 2)
        for age_slash, kind in ((tick, 0), (tick - 16, 1)):
            if 0 <= age_slash < 16:
                draw_slash(img, sheets, form, kind, age_slash, glow, tick, front=False)
        blit(img, hero, PX - hero.width // 2, GROUND - hero.height + 4)
        for age_slash, kind in ((tick, 0), (tick - 16, 1)):
            if 0 <= age_slash < 16:
                draw_slash(img, sheets, form, kind, age_slash, glow, tick, front=True)
        tint = (255, 255, 140) if not demon else (255, 255, 255)
        for c in crescents:
            if c[3]:
                fr = fell_frame(sheets, c[1], FELL["Life"] - c[1])
                half = fr.width // 2
                for back in (2, 1):
                    blit_add(img, fr, c[0] - back * 2 * FELL["Speed"] - half, PC[1] - half, 0.32 / back, tint)
                blit_add(img, fr, c[0] - half, PC[1] - half, 1.0, tint)
        if glaive is not None:
            draw_throw(img, sheets, glow, form, glaive, tick)
        for b in beams:
            draw_beam(img, sheets, b)
        for fl in flames:
            age = tick - fl[2]
            if 0 <= age < 50:
                for k in range(3):
                    fx = fl[0] + ((k * 7 + age) % 13) - 6
                    fy = fl[1] - (age * 0.8 + k * 6) % 20
                    ImageDraw.Draw(img).rectangle([fx, fy, fx + 1, fy + 1], fill=(118, 228, 0, 255) if k % 2 else (228, 242, 10, 255))
        for n in numbers:
            age = tick - n.born
            if 0 <= age < 45:
                text(img, (n.x - 10, n.y - 26 - age * 0.6), n.s, font, n.rgb)
        text(img, (12, 10), label + "  (infused: the blades' glow)", font, (196, 246, 48) if demon else (228, 242, 10))
        if demon:
            text(img, (12, 30), "hits on a cursed enemy: half the damage to every other cursed one", font)
            if glaive is not None:
                text(img, (12, 50), "throw: through terrain, with the Fell fan", font)
        else:
            text(img, (12, 30), "crescents and beam: Cursed Inferno", font)
            if beams:
                text(img, (12, 50), "jade beam: pierces one, x3 on jade (36-tick recharge)", font)
        text(img, (12, SH - 24), "crescent: 2/3 the size, pierces once", font, (190, 196, 204))
        gif_frames.append(img.convert("RGB"))


def hit(numbers, flames, states, i, dmg, tick, demon, tag=""):
    ex = ENEMIES[i]
    numbers.append(Number(ex, GROUND - 40, str(dmg) + tag, (255, 196, 90), tick))
    if demon and states[i] == "cursed":
        share = int(dmg * JR["DemonShare"])
        for j, other in enumerate(ENEMIES):
            if j != i and states[j] == "cursed":
                numbers.append(Number(other + 8, GROUND - 52, str(share), (150, 238, 120), tick))
    if not demon:
        flames.append((ex, GROUND - 30, tick))


def draw_throw(img, sheets, glow, form, g, tick):
    sc = spin_cell(form)
    frames = int(R["SpinFrames"])
    spin = 1 if g[2] >= 0 else -1
    f = (int(g[6]) * int(TH["SpinFramesPerTick"]) * spin) % frames
    sheet = sheets[form + "_Thrown"]
    rows = int(R["SpinRows"])
    fr = cell(sheet, f // rows, f % rows, sc, sc)
    x, y = g[0] - sc / 2, g[1] - sc / 2
    for k in range(int(TH["BlurFrames"]), 0, -1):
        b = (f - spin * k) % frames
        blit(img, cell(sheet, b // rows, b % rows, sc, sc), x, y, 0.5 / (k + 1))
    blit(img, fr, x, y)
    gl = glow.spin(form, f, tick)
    if gl is not None:
        add_rgb(img, gl, x, y)
    aura = sheets["aura"]
    aw, ah, n = int(F["AuraWidth"]), int(F["AuraHeight"]), int(F["AuraFrames"])
    phase = g[8] % (2 * math.pi / 3)
    k = int(phase / (2 * math.pi / 3) * n) % n
    tint = (255, 255, 150) if form == "FellflameGlaive" else (255, 255, 255)
    last = cell(aura, 0, (k - 1) % n, aw, ah)
    cur = cell(aura, 0, k, aw, ah)
    if spin < 0:
        last, cur = last.transpose(Image.FLIP_LEFT_RIGHT), cur.transpose(Image.FLIP_LEFT_RIGHT)
    blit_add(img, last, g[0] - aw / 2, g[1] - ah / 2, 0.35, tint)
    blit_add(img, cur, g[0] - aw / 2, g[1] - ah / 2, 0.95, tint)


def draw_beam(img, sheets, b):
    start, length, age = b
    if age > BM["Lifetime"]:
        return
    seg, hgt, n = int(F["BeamSegment"]), int(F["BeamHeight"]), int(F["BeamFrames"])
    frame = min(n - 1, int((max(age, 1) - 1) / BM["FadeFrameTicks"]))
    fade = 1.0 if frame < n - 1 else max(0.0, min(1.0, (BM["Lifetime"] - age + 1) / BM["FadeFrameTicks"]))
    # the shared laser bloom, as soft added bands (not its shader)
    d = Image.new("RGBA", (int(length) + 8, 32), (0, 0, 0, 0))
    dd = ImageDraw.Draw(d)
    for r, k in ((14, 0.10), (9, 0.16), (5, 0.24)):
        dd.rectangle([0, 16 - r, d.width, 16 + r], fill=(120, 255, 90, 255))
        blit_add(img, d, start, PC[1] - 16, k * fade)
        d = Image.new("RGBA", d.size, (0, 0, 0, 0))
        dd = ImageDraw.Draw(d)
    strip = cell(sheets["beam"], 0, frame, seg, hgt)
    t = 0
    while t < length:
        w = int(min(seg, length - t))
        blit_add(img, strip.crop((0, 0, w, hgt)), start + t, PC[1] - hgt / 2, fade)
        t += seg
    sf = min(int(F["SparkFrames"]) - 1, int((max(age, 1) - 1) / BM["SparkFrameTicks"]))
    s = int(F["SparkSize"])
    star = cell(sheets["spark"], 0, sf, s, s)
    blit_add(img, star, start - s / 2, PC[1] - s / 2, fade)
    blit_add(img, star, start + length - s / 2, PC[1] - s / 2, fade)


def gif(glow_dir):
    font = ImageFont.truetype(FONT, 13)
    sheets = {"trail": load(W + "JadeGlaiveSlash_Trail.png"), "fell": load(W + "JadeFellSlash.png"), "aura": load(W + "JadeFellThrowAura.png"),
              "beam": load(W + "JadeFellBeam.png"), "spark": load(W + "JadeFellBeamSpark.png")}
    for form in FORMS:
        sheets[form + "_Slash"] = load(W + form + "_Slash.png")
        sheets[form + "_Thrown"] = load(W + form + "_Thrown.png")
        sheets[form + "_Trail"] = load(W + form + "_Trail.png")
    glow = Glow(glow_dir)
    frames = []
    for form in FORMS:
        scene(form, sheets, glow, font, frames)
    path = OUT + "2026-12-10_weapon-jade-glaive-forms.gif"
    pal = [f.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
    pal[0].save(path, save_all=True, append_images=pal[1:], duration=TPF * 1000 // 60, loop=0, optimize=True, disposal=1)
    print("%s: %d frames, %.1f s, %.2f MB" % (path, len(frames), len(frames) * TPF / 60, os.path.getsize(path) / 1e6))
    return frames


# ---------------------------------------------------------------------------------------------------------------------
# the sheet
# ---------------------------------------------------------------------------------------------------------------------
def old_crescent():
    """0.35.0's FellArc.Draw at full opacity: three stacked quads a segment over 1.8 rad of a 42 px circle, 10 px at most."""
    img = Image.new("RGBA", (110, 110), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy, r, sweep, seg = 55 - 24, 55, 42, 1.8, 12
    for colour, k in (((16, 76, 33), 1.0), ((72, 204, 62), 0.62), ((226, 252, 150), 0.24)):
        prev = None
        for s in range(seg + 1):
            a = sweep * (s / seg - 0.5)
            p = (cx + math.cos(a) * r, cy + math.sin(a) * r)
            if prev is not None:
                t = max(2.0, 10 * math.sin(math.pi * (s / seg - 0.5 / seg))) * k
                d.line([prev, p], fill=colour + (255,), width=max(1, int(round(t))))
            prev = p
    return img


def glow_pair(form, glow_dir):
    """A spin cell plain and with the infused glow added (the glow is JadeGlaiveGlow.fxc rendered through FNA)."""
    sc = spin_cell(form)
    sprite = cell(load(W + form + "_Thrown.png"), 0, 0, sc, sc)
    pair = Image.new("RGBA", (sc * 2 + 8, sc), (0, 0, 0, 0))
    pair.alpha_composite(sprite, (0, 0))
    lit = Image.new("RGBA", (sc, sc), (0, 0, 0, 0))
    lit.alpha_composite(sprite)
    g = Glow(glow_dir).spin(form, 0, 30) if glow_dir else None
    if g is not None:
        base = Image.new("RGBA", (sc, sc), (30, 30, 36, 255))
        base.alpha_composite(lit)
        add_rgb(base, g, 0, 0)
        lit = base
    pair.alpha_composite(lit, (sc + 8, 0))
    return pair


def png(glow_dir=None):
    font = ImageFont.truetype(FONT, 12)
    rows = []
    icons = [load(W + "JadeCursedGlaives.png"), load(W + "JadeDemonGlaive.png"), load(W + "FellflameGlaive.png")]
    nodes = []
    for form in FORMS:
        box = Image.new("RGBA", (56, 56), (0, 0, 0, 0))
        dd = ImageDraw.Draw(box)
        dd.rectangle([0, 0, 55, 55], fill=(52, 40, 30, 255), outline=(184, 138, 51, 255), width=2)
        ic = load(W + form + "_Node.png")
        box.alpha_composite(ic, ((56 - ic.width) // 2 & ~1, (56 - ic.height) // 2 & ~1))
        nodes.append(box)
    fell = load(W + "JadeFellSlash.png")
    c = int(F["FellCell"])
    heads = [cell(fell, 1, h, c, c) for h in range(0, int(F["FellHeadings"]), 4)]
    aura = load(W + "JadeFellThrowAura.png")
    aw, ah = int(F["AuraWidth"]), int(F["AuraHeight"])
    auras = [cell(aura, 0, k, aw, ah) for k in (0, 3, 6, 9)]
    beam = load(W + "JadeFellBeam.png")
    strip = Image.new("RGBA", (int(F["BeamSegment"]) * 6, beam.height), (0, 0, 0, 0))
    for k in range(6):
        strip.alpha_composite(beam, (k * int(F["BeamSegment"]), 0))
    spark = load(W + "JadeFellBeamSpark.png")
    groups = [("inventory: base / Jade Demon / Fellflame", icons), ("research icons", nodes),
              ("Fell crescent: 0.35.0 drawn arc vs 0.36.0 sheet (every 4th heading)", [old_crescent()] + heads),
              ("throw fan: 4 of 12 phases", auras), ("jade beam segments and star", [strip, spark])]
    if glow_dir:
        groups.append(("infused glow, rendered through FNA: plain / infused", [glow_pair(f, glow_dir) for f in FORMS]))
    for bg in ((30, 30, 36), (196, 214, 232)):
        for title, ims in groups:
            w = max(sum(i.width + 12 for i in ims) + 12, int(font.getlength(title)) + 20)
            h = max(i.height for i in ims) + 34
            band = Image.new("RGBA", (w, h), bg + (255,))
            text(band, (8, 4), title, font)
            x = 12
            for im in ims:
                band.alpha_composite(im, (x, 26))
                x += im.width + 12
            rows.append(band)
    width = max(r.width for r in rows)
    sheet = Image.new("RGBA", (width, sum(r.height for r in rows)), (0, 0, 0, 255))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height
    sheet = sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST)
    path = OUT + "2026-12-10_weapon-jade-glaive-forms.png"
    sheet.save(path)
    print(path, sheet.size)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--glow-dir")
    ap.add_argument("--glow-jobs")
    ap.add_argument("--contact")
    args = ap.parse_args()
    if args.glow_jobs:
        glow_jobs(args.glow_jobs, args.glow_dir)
        return
    only = set(args.only.split(",")) if args.only else {"gif", "png"}
    if "gif" in only:
        frames = gif(args.glow_dir)
        if args.contact:
            picks = [frames[k] for k in (2, 7, 22, 25, 52, 66, 78) if k < len(frames)]   # slash, pierce, throw, fellflame, beams
            cols = 2
            w, h = frames[0].width, frames[0].height
            sheet = Image.new("RGB", (cols * w, ((len(picks) + cols - 1) // cols) * h))
            for k, f in enumerate(picks):
                sheet.paste(f.resize((w, h), Image.NEAREST), ((k % cols) * w, (k // cols) * h))
            sheet.save(args.contact)
    if "png" in only:
        png(args.glow_dir)


if __name__ == "__main__":
    main()
