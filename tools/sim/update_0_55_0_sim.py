"""Offline simulation of Horacio, Co'ghuun Prelate, from the real sheets
(Content/Bosses/Horacio/*.png from art/bosses/horacio/make_horacio_art.py) and the constants parsed out of the C# files
(Horacio*.cs, HoracioRigData.cs, the projectiles), replayed tick by tick (60 ticks = 1 s). Run from the repo root:

    python -P tools/sim/update_0_55_0_sim.py [--only sprite,moves,attacks,rage,cinematics]

Writes to docs/media/:
    2026-12-17_boss-horacio-sprite.png      the user's three poses (mirrored to face left, as the sheets do) beside the model's
                                            matching frames at the same scale, then every frame of the sheets over dark and light
    2026-12-17_boss-horacio-moves.gif       the idle, the walk (moving at his walking speed, the planted foot holding the ground)
                                            and the charge's run, each looped
    2026-12-17_boss-horacio-attacks.gif     the five attacks against a player: the combo (its fists' strike boxes in red while
                                            they hurt), the slam and its two shockwaves (the player jumps one), the leaping slam
                                            (its landing marked through the crouch), the charge, the soul breath's fan
    2026-12-17_boss-horacio-rage.gif        half life: the roar, then a slam with soul fire erupting along the ground
    2026-12-17_boss-horacio-cinematics.gif  the awakening (the title card's moment marked) and the death (the empty armour
                                            falling apart, the soul leaving)

A simulation: no lighting, no netcode, flat ground, the player is the sims' mannequin on a script; the glow layer is added
full-bright as the game draws it (its pulse included); the parallax shift is left out (the planes are drawn stacked).
"""
import argparse
import math
import os
import re
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update_0_37_0_sim as N  # noqa: E402
from update_2026_10_27_sim import Gif  # noqa: E402

B = "Content/Bosses/Horacio/"
OUT = "docs/media/2026-12-17_"
TPF = 3                                                     # ticks a GIF frame (exact at 20 fps)


def consts(*paths):
    out = {}
    for path in paths:
        out.update(N.consts(path))
    return out


K = consts(B + "Horacio.cs", B + "Horacio.Visuals.cs")
R = consts(B + "HoracioRigData.cs")
SW = consts(B + "Projectiles/HoracioShockwave.cs")
SF = consts(B + "Projectiles/HoracioSoulFire.cs")
ER = consts(B + "Projectiles/HoracioEruption.cs")
SW.setdefault("Lifetime", int(SW["RangePx"] / K["ShockwaveSpeed"]) + 1)        # (int)(RangePx / Horacio.ShockwaveSpeed) + 1
K.setdefault("HitboxWidth", R["BodyWidth"])                                   # = HoracioRigData.BodyWidth
K.setdefault("HitboxHeight", R["BodyHeight"])


def arrays(path):
    src = open(path, encoding="utf-8").read()
    out = {}
    for m in re.finditer(r"static readonly short\[\] (\w+) = \{([^}]*)\};", src):
        out[m.group(1)] = [int(v) for v in m.group(2).split(",")]
    return out


A = arrays(B + "HoracioRigData.cs")
CELL, OXR, OYR, COLS, PAD = int(R["Cell"]), int(R["OriginX"]), int(R["OriginY"]), int(R["Columns"]), int(R["Padding"])
NF = int(R["Frames"])


def sheet_frames(path):
    im = N.load(path)
    out = []
    for f in range(NF):
        x, y = (f % COLS) * (CELL + PAD), (f // COLS) * (CELL + PAD)
        out.append(im.crop((x, y, x + CELL, y + CELL)))
    return out


FAR, MID, NEAR, GLOW = (sheet_frames(B + n) for n in ("Horacio_Far.png", "Horacio.png", "Horacio_Near.png", "Horacio_Glow.png"))


def strip(path, w, h, n):
    im = N.load(path)
    return [im.crop((0, k * (h + 2), w, k * (h + 2) + h)) for k in range(n)]


SHOCK = strip(B + "Projectiles/HoracioShockwave.png", int(SW["FrameW"]), int(SW["FrameH"]), int(SW["Frames"]))
FIRE = strip(B + "Projectiles/HoracioSoulFire.png", int(SF["FrameW"]), int(SF["FrameH"]), int(SF["Frames"]))
ERUPT = strip(B + "Projectiles/HoracioEruption.png", int(ER["FrameW"]), int(ER["FrameH"]), int(ER["Frames"]))
SOUL = strip(B + "HoracioSoul.png", 32, 48, 6)
MARK = strip(B + "HoracioMark.png", 64, 20, 4)
MAN = N.mannequin()

W, H, G = 960, 400, 340
NIGHT = ((24, 26, 44), (44, 40, 62))
DIRT, TOP = (60, 48, 40), (84, 70, 56)
RED = (255, 70, 70)


def backdrop():
    img = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([0, y, W, y], fill=tuple(int(a + (b - a) * t) for a, b in zip(*NIGHT)) + (255,))
    d.rectangle([0, G, W, H], fill=DIRT + (255,))
    d.rectangle([0, G, W, G + 3], fill=TOP + (255,))
    return img


def draw_boss(img, frame, x, bottom, face, glow=1.0, alpha=1.0):
    """The planes far, middle (+ glow added), near: the cell's origin on (x, bottom); mirrored facing right."""
    left = x - OXR if face < 0 else x - (CELL - OXR)
    top = bottom - OYR
    for layer in (FAR, MID):
        im = layer[frame] if face < 0 else layer[frame].transpose(Image.FLIP_LEFT_RIGHT)
        N.blit(img, im, left, top, alpha)
    if glow > 0.01:
        g = GLOW[frame] if face < 0 else GLOW[frame].transpose(Image.FLIP_LEFT_RIGHT)
        N.blit_add(img, g, left, top, glow * alpha)
    im = NEAR[frame] if face < 0 else NEAR[frame].transpose(Image.FLIP_LEFT_RIGHT)
    N.blit(img, im, left, top, alpha)


def draw_player(img, x, bottom, face=1, hurt=False):
    im = MAN if face > 0 else MAN.transpose(Image.FLIP_LEFT_RIGHT)
    N.blit(img, im, x - im.width / 2, bottom - im.height + 2)
    if hurt:
        d = ImageDraw.Draw(img)
        d.rectangle([x - 10, bottom - 42, x + 10, bottom], outline=RED)


# --- the timelines (Horacio.Fight.cs, line for line) ---

def ki(name):
    return int(K[name])


JAB = [ki("JabWind"), ki("JabStrike"), ki("JabHold"), ki("JabRecoil"), ki("JabSettle")]
HOOK = [ki("HookCock"), ki("HookDeep"), ki("HookSwing"), ki("HookStrike"), ki("HookFollow"), ki("HookBack"), ki("HookBack2")]
SLAM = [ki("SlamCrouch"), ki("SlamRaise"), ki("SlamApex"), ki("SlamSwing"), ki("SlamImpact"), ki("SlamHold"), ki("SlamRise"),
        ki("SlamRecover")]
BREATH = [ki("BreathRear"), ki("BreathDeep"), ki("BreathThrust"), ki("BreathHold"), ki("BreathBack"), ki("BreathBack2")]
INTRO = [ki("IntroDark"), ki("IntroSpark"), ki("IntroLift"), ki("IntroRising"), ki("IntroUp"), ki("IntroGather"), ki("IntroRoar"),
         ki("IntroSettle")]
DEATH = [ki("DeathStagger"), ki("DeathReel"), ki("DeathKnee"), ki("DeathSlump"), ki("DeathOut"), ki("DeathFall1"), ki("DeathFall2"),
         ki("DeathHeap")]
RAGE = [ki("RageGather"), ki("RageRoar"), ki("RageSettle")]


def seq(lens, t):
    for f, n in enumerate(lens):
        if t < n:
            return f
        t -= n
    return len(lens) - 1


def jab_frame(local):
    f = seq(JAB, local)
    return [1, 2, 3, 4, 5][f], f in (1, 2)


def hook_frame(local):
    f = seq(HOOK, local)
    return f, f in (2, 3)


def combo_at(t, punches):
    local = t - ki("ComboGuard")
    if local < 0:
        return -1, 0
    for p in range(punches):
        n = sum(HOOK) if p >= 2 else sum(JAB)
        if local < n:
            return p, local
        local -= n
    return punches, 0


def ri(name):
    return int(R[name])


# --- the actors ---

class Wave:
    def __init__(self, x, dirn):
        self.x, self.dir, self.age = x, dirn, 0

    def step(self):
        self.x += self.dir * K["ShockwaveSpeed"]
        self.age += 1
        return self.age < SW["Lifetime"] and 0 < self.x < W

    def box(self):
        return (self.x - SW["Width"] / 2, G - SW["Height"], self.x + SW["Width"] / 2, G)

    def draw(self, img):
        f = SHOCK[(self.age // int(SW["FrameTicks"])) % len(SHOCK)]
        im = f if self.dir < 0 else f.transpose(Image.FLIP_LEFT_RIGHT)
        N.blit(img, im, self.x - im.width / 2, G - im.height + 2)


class Fire:
    def __init__(self, x, y, vx, vy):
        self.x, self.y, self.vx, self.vy, self.age = x, y, vx, vy, 0

    def step(self, target):
        if self.age < SF["HomingTicks"]:
            speed = math.hypot(self.vx, self.vy)
            have = math.atan2(self.vy, self.vx)
            want = math.atan2(target[1] - self.y, target[0] - self.x)
            turn = (want - have + math.pi) % (2 * math.pi) - math.pi
            have += max(-SF["MaxTurn"], min(SF["MaxTurn"], turn))
            self.vx, self.vy = math.cos(have) * speed, math.sin(have) * speed
        self.x += self.vx
        self.y += self.vy
        self.age += 1
        return self.age < SF["Lifetime"] and self.y < G - 4 and 0 < self.x < W

    def draw(self, img):
        f = FIRE[(self.age // int(SF["FrameTicks"])) % len(FIRE)]
        rot = f.rotate(-math.degrees(math.atan2(self.vy, self.vx)), resample=Image.NEAREST, expand=True)
        N.blit(img, rot, self.x - rot.width / 2, self.y - rot.height / 2)


class Eruption:
    def __init__(self, x, delay):
        self.x, self.delay, self.age = x, delay, 0

    def step(self):
        self.age += 1
        return self.age - self.delay <= ER["WarnTicks"] + ER["BurnTicks"] + ER["FadeTicks"]

    def burning(self):
        t = self.age - self.delay
        return ER["WarnTicks"] + 2 <= t < ER["WarnTicks"] + ER["BurnTicks"]

    def draw(self, img):
        t = int(self.age - self.delay)
        if t < 0:
            return
        warn, burn, fade = int(ER["WarnTicks"]), int(ER["BurnTicks"]), int(ER["FadeTicks"])
        if t < warn:
            f = (t // 6) % 2
        elif t < warn + burn:
            f = 2 + min(3, (t - warn) // 3 % 4)
        else:
            f = 6 + min(1, (t - warn - burn) // (fade // 2))
        im = ERUPT[f]
        N.blit(img, im, self.x - im.width / 2, G - im.height + 2)


def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


class Scene:
    """One run of the boss against a scripted player, recorded into a Gif."""

    def __init__(self, gif, title):
        self.gif, self.title = gif, title
        self.bg = backdrop()
        self.bx, self.face = 300.0, 1
        self.px, self.py, self.pvy, self.pface = 640.0, float(G), 0.0, -1
        self.waves, self.fires, self.eruptions = [], [], []
        self.tick = 0
        self.hurt = 0
        self.label = ""

    def player_box(self):
        return (self.px - 10, self.py - 42, self.px + 10, self.py)

    def jump(self):
        if self.py >= G:
            self.pvy = -7.6

    def physics(self):
        self.pvy = min(10.0, self.pvy + 0.4)
        self.py = min(float(G), self.py + self.pvy)
        if self.py >= G:
            self.pvy = 0.0

    def update_shots(self):
        self.waves = [w for w in self.waves if w.step()]
        target = (self.px, self.py - 21)
        self.fires = [f for f in self.fires if f.step(target)]
        self.eruptions = [e for e in self.eruptions if e.step()]
        box = self.player_box()
        for w in self.waves:
            if overlaps(w.box(), box):
                self.hurt = 20
        for f in self.fires:
            if overlaps((f.x - 9, f.y - 9, f.x + 9, f.y + 9), box):
                self.hurt = 20
        for e in self.eruptions:
            if e.burning() and overlaps((e.x - ER["Width"] / 2, G - ER["Height"], e.x + ER["Width"] / 2, G), box):
                self.hurt = 20

    def frame(self, boss_frame, glow=1.0, boxes=(), mark=None, alpha=1.0, soul=None, note=""):
        img = self.bg.copy()
        for e in self.eruptions:
            e.draw(img)
        if mark is not None:
            m = MARK[(self.tick // 5) % 4]
            N.blit(img, m, mark - m.width / 2, G - m.height + 4)
        draw_boss(img, boss_frame, self.bx, G, self.face, glow, alpha)
        if soul is not None:
            N.blit(img, SOUL[(self.tick // 6) % 6], soul[0] - 16, soul[1] - 24, soul[2])
        for w in self.waves:
            w.draw(img)
        for f in self.fires:
            f.draw(img)
        draw_player(img, self.px, self.py, self.pface, self.hurt > 0)
        d = ImageDraw.Draw(img)
        for b in boxes:
            d.rectangle(list(map(int, b)), outline=RED, width=2)
        self.gif.text(img, (12, 10), self.title, big=True)
        if note:
            self.gif.text(img, (12, 34), note)
        if self.tick % TPF == 0:
            self.gif.push(img)
        self.tick += 1
        self.hurt = max(0, self.hurt - 1)


def face_of(scene):
    return 1 if scene.px > scene.bx else -1


# --- the scenes ---

def rig_xy(name, frame, scene):
    """A rig point for the boss as drawn (Horacio.RigPoint: facing right mirrors x)."""
    sx = A[name + "X"][frame]
    return scene.bx + (-sx if scene.face > 0 else sx), G + A[name + "Y"][frame]


def run_combo(s, punches=3):
    s.label = "the combo"
    s.face = face_of(s)
    total = ki("ComboGuard") + 2 * sum(JAB) + (punches - 2) * sum(HOOK)
    for t in range(total):
        p, local = combo_at(t, punches)
        boxes = []
        if p < 0:
            f = ri("Jab")
        elif p >= 2:
            k, active = hook_frame(local)
            f = ri("Hook") + k
            if active:
                x, y = rig_xy("NearFist", f, s)
                boxes.append((x - K["HookFistW"] / 2, y - K["HookFistH"] / 2, x + K["HookFistW"] / 2, y + K["HookFistH"] / 2))
                s.bx += s.face * K["HookLunge"]
        else:
            k, active = jab_frame(local)
            f = ri("Jab") + k
            if active:
                x, y = rig_xy("FarFist", f, s)
                boxes.append((x - K["JabFistW"] / 2, y - K["JabFistH"] / 2, x + K["JabFistW"] / 2, y + K["JabFistH"] / 2))
                s.bx += s.face * K["JabLunge"]
        for b in boxes:
            if overlaps(b, s.player_box()):
                s.hurt = 20
        s.physics()
        s.update_shots()
        s.frame(f, boxes=boxes, note="guard (telegraph %d ticks), jab, jab, haymaker; red = the fist's strike box" % ki("ComboGuard"))


def slam_impact(s, rage=False):
    f = ri("Slam") + ri("SlamImpact")
    a = rig_xy("FarFist", f, s)
    b = rig_xy("NearFist", f, s)
    at = (a[0] + b[0]) / 2
    s.waves.append(Wave(at - 10, -1))
    s.waves.append(Wave(at + 10, 1))
    if rage:
        toward = 1 if s.px >= at else -1
        for k in range(1, int(K["Eruptions"]) + 1):
            s.eruptions.append(Eruption(at + toward * k * K["EruptionSpacing"] * 16, (k - 1) * K["EruptionEvery"]))
    return at


def run_slam(s, rage=False, jumper=True):
    s.face = face_of(s)
    impact_tick = sum(SLAM[:4])
    for t in range(sum(SLAM)):
        f = ri("Slam") + seq(SLAM, t)
        boxes = []
        if t == impact_tick:
            slam_impact(s, rage)
        if impact_tick <= t < impact_tick + SLAM[4]:
            fi = ri("Slam") + ri("SlamImpact")
            a, b = rig_xy("FarFist", fi, s), rig_xy("NearFist", fi, s)
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            boxes.append((mx - K["ImpactW"] / 2, my - K["ImpactH"] / 2, mx + K["ImpactW"] / 2, my + K["ImpactH"] / 2))
        if jumper:
            for w in s.waves:                                  # the player jumps the wave coming at them
                if w.dir * (s.px - w.x) > 0 and abs(s.px - w.x) < 70:
                    s.jump()
        s.physics()
        s.update_shots()
        glow = 1.0 if SLAM[0] <= t < impact_tick else 0.92
        s.frame(f, glow=glow, boxes=boxes,
                note="apex %d ticks (telegraph), impact: a shockwave each way%s" % (SLAM[2], "; soul fire erupts towards the player" if rage else ""))


def run_breath(s):
    s.face = face_of(s)
    thrust = sum(BREATH[:2])
    for t in range(sum(BREATH) - BREATH[5]):
        f = ri("Breath") + seq(BREATH, t)
        if t == thrust:
            fr = ri("Breath") + ri("BreathThrust")
            vx, vy = rig_xy("Vent", fr, s)
            ang = math.atan2(s.py - 21 - vy, s.px - vx)
            n = int(K["BreathShots"])
            for k in range(n):
                a = ang + (-K["BreathSpread"] + 2 * K["BreathSpread"] * k / (n - 1))
                s.fires.append(Fire(vx, vy, math.cos(a) * K["SoulFireSpeed"], math.sin(a) * K["SoulFireSpeed"]))
        if 0 < len(s.fires) and s.fires[0].age > 20:
            s.px += 2.0 * s.pface * -1                         # the player sidesteps away
        s.physics()
        s.update_shots()
        s.frame(f, glow=1.0 if t < thrust + BREATH[2] else 0.92, note="rear back %d ticks, then a fan of %d soul fires (gentle homing %d ticks)" % (
            BREATH[0] + BREATH[1], int(K["BreathShots"]), int(SF["HomingTicks"])))


def run_leap(s):
    s.face = face_of(s)
    landing = s.px
    for t in range(ki("LeapCrouch")):
        s.physics()
        s.update_shots()
        s.frame(ri("Leap"), mark=landing, note="the crouch: the landing spot marked in soul fire (%d ticks)" % ki("LeapCrouch"))
    dx = landing - s.bx
    flight = max(int(K["LeapMinFlight"]), min(int(K["LeapMaxFlight"]), int(abs(dx) / 7)))
    vx = max(-K["LeapMaxSpeedX"], min(K["LeapMaxSpeedX"], dx / flight))
    vy = max(-18.0, min(-6.0, (0 - 0.5 * K["LeapGravity"] * flight * flight) / flight))
    y = 0.0
    for t in range(int(K["LeapMaxAir"])):
        vy = min(vy + K["LeapGravity"], K["LeapMaxFall"])
        s.bx += vx
        y += vy
        if t > 8 and y >= 0:
            y = 0.0
            break
        if t > 6:
            s.px += 2.6                                        # the player runs out from under the mark
            s.pface = 1
        f = ri("Leap") + (1 if t < ki("LeapLaunch") else 2 if vy < 0 else 3)
        s.physics()
        s.update_shots()
        _frame_at_height(s, f, y, landing)
    land_ticks = sum(SLAM[4:])
    for t in range(land_ticks):
        f = ri("Slam") + seq(SLAM, sum(SLAM[:4]) + t)
        if t == 0:
            slam_impact(s)
        for w in s.waves:
            if w.dir * (s.px - w.x) > 0 and abs(s.px - w.x) < 70:
                s.jump()
        s.physics()
        s.update_shots()
        s.frame(f, note="it lands where it marked: the slam's impact and its shockwaves")


def _frame_at_height(s, frame, y, landing):
    img = s.bg.copy()
    m = MARK[(s.tick // 5) % 4]
    N.blit(img, m, landing - m.width / 2, G - m.height + 4)
    draw_boss(img, frame, s.bx, G + y, s.face)
    for w in s.waves:
        w.draw(img)
    for f in s.fires:
        f.draw(img)
    draw_player(img, s.px, s.py, s.pface, s.hurt > 0)
    s.gif.text(img, (12, 10), s.title, big=True)
    s.gif.text(img, (12, 34), "the leap: one arc onto the mark (%.2f px/tick^2 of its own gravity)" % K["LeapGravity"])
    if s.tick % TPF == 0:
        s.gif.push(img)
    s.tick += 1
    s.hurt = max(0, s.hurt - 1)


def run_charge(s):
    s.face = face_of(s)
    windup = ki("ChargePaw") + ki("ChargeLow")
    for t in range(windup):
        s.physics()
        s.update_shots()
        s.frame(ri("Charge") + (0 if t < ki("ChargePaw") else 1), glow=1.0, note="the wind-up: head down, a foot pawing (%d ticks)" % windup)
    v = 0.0
    clock = 0.0
    start = s.bx
    for t in range(int(K["ChargeRunMax"])):
        v = min(K["ChargeSpeed"], v + K["ChargeAccel"])
        s.bx += s.face * v
        clock += min(v, R["RunStep"] / 3)
        if s.py >= G and abs(s.px - s.bx) < 120 and (s.px - s.bx) * s.face > 0:
            s.jump()                                           # the player jumps the charge
        f = ri("Charge") + ri("ChargeRun") + int(clock / R["RunStep"]) % (ri("ChargeFrames") - ri("ChargeRun"))
        hit = overlaps((s.bx - K["HitboxWidth"] / 2, G - K["HitboxHeight"], s.bx + K["HitboxWidth"] / 2, G), s.player_box())
        if hit:
            s.hurt = 20
        s.physics()
        s.update_shots()
        s.frame(f, note="the charge: %.1f px/tick, contact %d (Expert)" % (K["ChargeSpeed"], ki("ChargeDamage")))
        if (s.bx - s.px) * s.face > K["ChargeOvershoot"] or s.bx < 60 or s.bx > W - 60:
            break
    for t in range(ki("ChargeBrake") // 2):
        s.physics()
        s.update_shots()
        s.frame(ri("Charge") + ri("ChargeRun"), note="it brakes")


def run_idle(s, ticks, note=""):
    for t in range(ticks):
        s.physics()
        s.update_shots()
        s.frame(ri("Idle") + (t // 9) % ri("IdleFrames"), note=note)


def run_walk(s, ticks, speed, note=""):
    clock = 0.0
    s.face = face_of(s)
    for t in range(ticks):
        s.bx += s.face * speed
        clock += speed
        s.physics()
        s.update_shots()
        s.frame(ri("Walk") + int(clock / R["WalkStep"]) % ri("WalkFrames"), note=note)


def scene_attacks(out):
    gif = Gif("C:/Windows/Fonts/consola.ttf")
    s = Scene(gif, "Horacio: the attacks (Expert numbers)")
    s.bx, s.px = 380.0, 600.0                                  # the jabs fall short as he closes in; the haymaker lands
    run_combo(s)
    s.bx, s.px = 360.0, 560.0
    run_slam(s)
    s.waves.clear()
    s.bx, s.px, s.pface = 200.0, 620.0, -1
    run_leap(s)
    s.waves.clear()
    s.bx, s.px, s.pface = 150.0, 520.0, -1
    run_charge(s)
    s.bx, s.px, s.pface = 300.0, 700.0, -1
    run_breath(s)
    gif.save(out)


def scene_rage(out):
    gif = Gif("C:/Windows/Fonts/consola.ttf")
    s = Scene(gif, "Horacio: the rage at half life")
    s.bx, s.px = 360.0, 620.0
    s.face = 1
    for t in range(sum(RAGE)):
        f = ri("Intro") + 5 + seq(RAGE, t)
        s.physics()
        s.update_shots()
        s.frame(f, glow=1.0, note="the roar (%d ticks, untouchable, no contact damage)" % sum(RAGE))
    run_slam(s, rage=True, jumper=True)
    for t in range(70):
        s.physics()
        s.update_shots()
        s.frame(ri("Idle") + (t // 9) % ri("IdleFrames"), note="each eruption: %d ticks of warning, %d burning" % (ER["WarnTicks"], ER["BurnTicks"]))
    gif.save(out)


def scene_cinematics(out):
    gif = Gif("C:/Windows/Fonts/consola.ttf")
    s = Scene(gif, "Horacio: the awakening")
    s.bx, s.px, s.face = 420.0, 700.0, 1
    roar = sum(INTRO[:6])
    for t in range(sum(INTRO)):
        f = ri("Intro") + seq(INTRO, t)
        glow = 0.0 if t < INTRO[0] else min(1.0, (t - INTRO[0]) / INTRO[1])
        s.physics()
        s.frame(f, glow=glow, note="Horacio, Co'ghuun Prelate" if roar <= t < roar + ki("TitleHold") else "")
    s.title = "Horacio: the death"
    heap = sum(DEATH[:7])
    for t in range(sum(DEATH)):
        f = ri("Death") + seq(DEATH, t)
        glow = max(0.0, min(1.0, 1 - (t - (DEATH[0] + DEATH[1] + DEATH[2])) / (DEATH[3] + DEATH[4])))
        soul = None
        if t >= heap:
            u = min(1.0, (t - heap) / DEATH[7])
            rise = u * u * (3 - 2 * u) * 150
            alpha = u / 0.15 if u < 0.15 else 1 - max(0.0, min(1.0, (u - 0.6) / 0.4))
            soul = (s.bx + math.sin(u * 9) * 8 * -s.face, G - 30 - rise, alpha)
        s.physics()
        s.frame(f, glow=glow, soul=soul)
    gif.save(out)


def scene_moves(out):
    gif = Gif("C:/Windows/Fonts/consola.ttf")
    s = Scene(gif, "Horacio: idle, walk, the charge's run")
    s.px = 900.0
    s.bx, s.face = 480.0, 1
    run_idle(s, ri("IdleFrames") * 9 * 2, note="idle: a breath, the soul fire pulsing")
    s.bx = 260.0
    run_walk(s, 130, K["WalkSpeed"], note="walk: %.1f px/tick, a frame every %d px (the planted foot holds the ground)" % (
        K["WalkSpeed"], int(R["WalkStep"])))
    s.bx = 200.0
    clock = 0.0
    for t in range(80):
        v = K["ChargeSpeed"] * 0.55
        s.bx += v
        clock += min(v, R["RunStep"] / 3)
        s.physics()
        f = ri("Charge") + ri("ChargeRun") + int(clock / R["RunStep"]) % (ri("ChargeFrames") - ri("ChargeRun"))
        s.frame(f, note="the charge's run (shown slower): a hard lean, the tabard streaming back")
    gif.save(out)


def sprite_png(out):
    """The user's poses (mirrored) beside the model's matching frames, then every frame over dark and light."""
    from PIL import ImageFont
    font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 13)
    ref = Image.open("art/bosses/horacio/reference/horacio_user_sheet.png").convert("RGBA") if os.path.exists(
        "art/bosses/horacio/reference/horacio_user_sheet.png") else None
    picks = [ri("Idle"), ri("Walk") + 6, ri("Run")]
    z = 2
    rows = []
    top = Image.new("RGBA", (1700, 310), (24, 22, 30, 255))
    d = ImageDraw.Draw(top)
    d.text((10, 6), "the user's poses (mirrored to face left, as the sheets do) | the model's frames, both at the in-game size x2", fill=(240, 230, 200), font=font)
    x = 10
    if ref is not None:
        boxes = [(8, 4, 88, 108), (131, 4, 222, 108), (245, 4, 342, 108)]
        for b in boxes:
            r = ref.crop(b).transpose(Image.FLIP_LEFT_RIGHT)
            k = 128 / 99 * z                                   # the figure's 99 px to the model's 64 art px (128 game px)
            r = r.resize((int(r.width * k), int(r.height * k)), Image.LANCZOS)
            top.alpha_composite(r, (x, 30))
            x += r.width + 10
    x += 20
    for f in picks:
        cell = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
        for layer in (FAR, MID):
            cell.alpha_composite(layer[f])
        N.blit_add(cell, GLOW[f], 0, 0, 1.0)
        cell.alpha_composite(NEAR[f])
        c = cell.crop((40, 60, 170, 196)).resize((130 * z, 136 * z), Image.NEAREST)
        top.alpha_composite(c, (x, 30))
        x += c.width + 6
    rows.append(top.crop((0, 0, max(x + 10, 600), 310)))
    for bg in ((30, 30, 36), (176, 196, 212)):
        n = NF
        cols = 13
        cw, ch = 130, 170
        sheet = Image.new("RGBA", (cols * cw, ((n + cols - 1) // cols) * ch), bg + (255,))
        dd = ImageDraw.Draw(sheet)
        for f in range(n):
            cell = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
            for layer in (FAR, MID):
                cell.alpha_composite(layer[f])
            N.blit_add(cell, GLOW[f], 0, 0, 1.0)
            cell.alpha_composite(NEAR[f])
            sheet.alpha_composite(cell.crop((40, 30, 170, 200)), ((f % cols) * cw, (f // cols) * ch))
            dd.text(((f % cols) * cw + 3, (f // cols) * ch + 2), str(f), fill=(255, 220, 120), font=font)
        rows.append(sheet)
    W2 = max(r.width for r in rows)
    H2 = sum(r.height for r in rows) + 10 * len(rows)
    img = Image.new("RGBA", (W2, H2), (16, 16, 20, 255))
    y = 0
    for r in rows:
        img.alpha_composite(r, (0, y))
        y += r.height + 10
    img.convert("RGB").save(out)
    print(out, img.size)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    a = ap.parse_args()
    only = set(a.only.split(",")) if a.only else None

    def want(k):
        return only is None or k in only
    if want("sprite"):
        sprite_png(OUT + "boss-horacio-sprite.png")
    if want("moves"):
        scene_moves(OUT + "boss-horacio-moves.gif")
    if want("attacks"):
        scene_attacks(OUT + "boss-horacio-attacks.gif")
    if want("rage"):
        scene_rage(OUT + "boss-horacio-rage.gif")
    if want("cinematics"):
        scene_cinematics(OUT + "boss-horacio-cinematics.gif")


if __name__ == "__main__":
    main()
