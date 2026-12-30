"""Source for Cogpunk's boss health bars (0.47.0, 2026-12-16, user: "make custom stylized health bars for the mod bosses (like
some mods do). Not convoluted."). Run from the repo root:

    python -P art/ui/make_boss_bars.py

One shared design, one texture per boss: a brass pressure gauge that houses the boss's head icon, two riveted brass rails
along the bar with notches at its quarters, a rounded brass end cap holding a gem in the boss's colour, and the bar's fluid
in that colour (lit from the top like a glass tube: a shine near the top, darker towards the bottom, a bright meniscus at its
tip). The shield (Bezorro's) is a pale steam fluid over the life.

tModLoader draws it with its own fancy bar (decompiled BossBarLoader.DrawFancyBar_TML), so the texture keeps vanilla's
layout: 516 x 348 game px, six frames of 516 x 58 stacked, no gaps; the bar's inside starts at (32, 24) and is 456 x 22, the
icon is centred at (17, 34) (its socket 26 x 28 from (4, 20)). Frames: 0 the housing (drawn over the fluid, the bar's inside
left clear), 1 the fluid's tip (a 2 px strip read at x 32), 2 the fluid (a 2 px strip at x 32, stretched), 3 the background
(drawn at 20% by the game), 4 and 5 the shield's tip and fluid. Drawn at 1x (258 x 174) and exported 2x nearest-neighbour
(D4), from the Cogpunk palette only.

Outputs: Content/Bosses/BossBars/<Boss>BossBar.png for each boss in BOSSES.
"""
import math
import os

from PIL import Image

ROOT = os.getcwd()
OUT = "Content/Bosses/BossBars/"
W, FH = 258, 29                                  # 1x: the sheet's width and one frame's height (516 x 58 in game)
FRAMES = 6
BAR_X0, BAR_X1, BAR_Y0, BAR_Y1 = 16, 243, 12, 22  # the bar's inside (inclusive, 1x): (32, 24) 456 x 22 in game
GAUGE = (8.5, 17.0)                              # the icon's centre (17, 34 in game)

# palette (art/palettes/cogpunk.gpl)
BRASS = [(43, 26, 14), (90, 58, 23), (138, 93, 34), (184, 138, 51), (223, 185, 78), (246, 231, 161)]
IRON = [(21, 22, 28), (46, 50, 59), (79, 85, 98)]
WHITE = (255, 255, 255)
STEAM = [(79, 85, 98), (138, 144, 150), (195, 200, 205), (238, 241, 243), (255, 255, 255)]
LIGHT = (-0.7071, -0.7071)                       # towards the light: the top-left, y down

# each boss's fluid, dark to light (five palette colours; the gem uses the same)
BOSSES = {
    "TrashTr0m": [(42, 18, 12), (94, 40, 23), (147, 68, 31), (196, 104, 58), (233, 160, 107)],           # Copper: rust
    "TarTyrant": [(47, 27, 20), (91, 54, 38), (113, 70, 47), (165, 113, 76), (222, 180, 132)],           # Leather, Hide: tar
    "CursedConductor": [(18, 21, 38), (46, 58, 100), (46, 128, 160), (96, 196, 212), (156, 230, 232)],   # Denim, RuinsWater: ghost blue
    "Jadey": [(7, 48, 37), (61, 162, 122), (93, 201, 140), (123, 217, 167), (196, 250, 214)],            # JadeyJade, Ghost: jade
    "Fungimancer": [(22, 58, 52), (46, 108, 60), (72, 136, 62), (106, 162, 66), (190, 212, 120)],        # Frog: the toad
    "Mechactus": [(26, 46, 20), (46, 84, 30), (74, 124, 42), (112, 164, 58), (140, 228, 88)],             # Cactus, Fel: saguaro & lime circuits
    "Bezorro": [(35, 29, 63), (62, 56, 116), (94, 92, 175), (135, 128, 201), (192, 156, 215)],           # BezChitin, BezLilac
    "Horacio": [(16, 76, 33), (30, 120, 40), (40, 168, 52), (72, 204, 62), (140, 228, 88)],              # Fel: his soul fire
    "RatKing": [(218, 58, 2), (247, 107, 32), (243, 175, 47), (253, 192, 77), (255, 233, 126)],          # Amber: his cheese
    "LethalLearningMechanism": [(84, 7, 16), (151, 14, 21), (216, 30, 62), (232, 86, 86), (255, 214, 214)],   # the red of its eye
    "Salamancer": [(4, 78, 16), (30, 160, 6), (62, 214, 2), (118, 228, 0), (228, 242, 10)],              # Fellfire: its sludge
}

# the fluid's rows, top to bottom (indices into its five colours; 'W' white): a glass tube lit from the top
FILL_ROWS = (3, 4, 3, 2, 2, 2, 2, 1, 1, 1, 0)
TIP_ROWS = (4, "W", 4, 4, 3, 3, 3, 3, 2, 2, 1)
assert len(FILL_ROWS) == BAR_Y1 - BAR_Y0 + 1


class Sheet:
    def __init__(self):
        self.px = {}

    def put(self, frame, x, y, c):
        if 0 <= x < W and 0 <= y < FH:
            self.px[(x, frame * FH + y)] = c

    def get(self, frame, x, y):
        return self.px.get((x, frame * FH + y))

    def image(self):
        im = Image.new("RGBA", (W, FH * FRAMES), (0, 0, 0, 0))
        p = im.load()
        for (x, y), c in self.px.items():
            p[x, y] = c + (255,)
        return im.resize((W * 2, FH * FRAMES * 2), Image.NEAREST)


def ring_tone(dx, dy, d, r_in, r_out):
    """A brass ring lit from the top-left like a tube: its outer face bright towards the light, its inner face in its own shadow."""
    a = (dx * LIGHT[0] + dy * LIGHT[1]) / max(d, 1e-6)
    tone = a if d >= (r_in + r_out) * 0.5 else a - 0.5
    return BRASS[5] if tone > 0.62 else BRASS[4] if tone > 0.2 else BRASS[3] if tone > -0.25 else BRASS[2] if tone > -0.62 else BRASS[1]


def housing(s, gem):
    """Frame 0: the rails, the quarters' notches, the rivets, the end cap and its gem, the gauge round the icon."""
    f = 0
    for x in range(13, 247):                          # the rails, tucked under the gauge and the cap
        s.put(f, x, 9, BRASS[0])
        s.put(f, x, 10, BRASS[4])
        s.put(f, x, 11, BRASS[2])
        s.put(f, x, 23, BRASS[3])
        s.put(f, x, 24, BRASS[2])
        s.put(f, x, 25, BRASS[0])
    for q in (0.25, 0.5, 0.75):                       # notches at the quarters, top and bottom (a gauge's scale)
        x = BAR_X0 + round((BAR_X1 - BAR_X0 + 1) * q)
        s.put(f, x, 11, BRASS[0])
        s.put(f, x, 23, BRASS[1])
    for k in range(8):                                # rivets between the eighths
        x = BAR_X0 + int((BAR_X1 - BAR_X0 + 1) * (k + 0.5) / 8)
        for y0 in (10, 23):
            s.put(f, x, y0, BRASS[5])
            s.put(f, x + 1, y0, BRASS[3])
            s.put(f, x, y0 + 1, BRASS[3])
            s.put(f, x + 1, y0 + 1, BRASS[1])
    # the end cap: a rounded brass block, domed towards the top-left light
    x0, x1, y0, y1, rad = 244, 252, 7, 27, 3.0
    cap = set()
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            cx = min(max(x + 0.5, x0 + rad), x1 + 1 - rad)
            cy = min(max(y + 0.5, y0 + rad), y1 + 1 - rad)
            if math.hypot(x + 0.5 - cx, y + 0.5 - cy) <= rad:
                cap.add((x, y))
    for (x, y) in cap:
        edge = any((x + dx, y + dy) not in cap for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if edge:
            s.put(f, x, y, BRASS[0])
            continue
        u = ((x - x0) / (x1 - x0)) * 0.55 + ((y - y0) / (y1 - y0)) * 0.45
        s.put(f, x, y, BRASS[5] if u < 0.12 else BRASS[4] if u < 0.32 else BRASS[3] if u < 0.58 else BRASS[2] if u < 0.8 else BRASS[1])
    gx, gy = 248.0, 17.0                              # the gem
    for y in range(13, 22):
        for x in range(244, 253):
            d = math.hypot(x + 0.5 - gx, y + 0.5 - gy)
            if d <= 2.9:
                a = ((x + 0.5 - gx) * LIGHT[0] + (y + 0.5 - gy) * LIGHT[1]) / max(d, 1e-6)
                c = gem[1] if d > 2.2 else gem[4] if a > 0.5 and d > 0.9 else gem[3] if a > -0.3 else gem[2]
                s.put(f, x, y, c)
    s.put(f, 247, 15, WHITE)                          # its glint
    # the gauge round the icon: a brass ring, a dark recessed dial, four bolts
    cx, cy = GAUGE
    r_in, r_out = 6.0, 8.6
    for y in range(0, FH):
        for x in range(0, 20):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            d = math.hypot(dx, dy)
            if d <= r_out:
                if d >= r_in:
                    s.put(f, x, y, ring_tone(dx, dy, d, r_in, r_out))
                else:
                    a = (dx * LIGHT[0] + dy * LIGHT[1]) / max(d, 1e-6)
                    s.put(f, x, y, IRON[0] if a > 0.3 and d > 4.4 else IRON[2] if a < -0.55 and d > 4.6 else IRON[1])
            elif d <= r_out + 1.0:
                s.put(f, x, y, BRASS[0])
    for ang in (225, 315, 135, 45):                   # bolts on the ring (the top-left one catches the light)
        bx = int(cx + math.cos(math.radians(ang)) * 7.3)
        by = int(cy + math.sin(math.radians(ang)) * 7.3)
        s.put(f, bx, by, BRASS[5] if ang == 225 else BRASS[4])
        s.put(f, bx + 1, by + 1, BRASS[1])


def fluid(s, frame, ramp, rows, full):
    for k, idx in enumerate(rows):
        c = WHITE if idx == "W" else ramp[idx]
        for x in (range(BAR_X0, BAR_X1 + 1) if full else (BAR_X0,)):
            s.put(frame, x, BAR_Y0 + k, c)


def bar(ramp):
    s = Sheet()
    housing(s, ramp)
    fluid(s, 1, ramp, TIP_ROWS, False)
    fluid(s, 2, ramp, FILL_ROWS, True)
    for y in range(BAR_Y0, BAR_Y1 + 1):               # the background: the empty tube, dark iron (drawn at 20% by the game)
        for x in range(BAR_X0, BAR_X1 + 1):
            s.put(3, x, y, IRON[0])
    fluid(s, 4, STEAM, TIP_ROWS, False)
    fluid(s, 5, STEAM, FILL_ROWS, True)
    return s.image()


def main():
    os.makedirs(os.path.join(ROOT, OUT), exist_ok=True)
    for name, ramp in BOSSES.items():
        im = bar(ramp)
        assert im.size == (516, 348), im.size
        path = os.path.join(ROOT, OUT, name + "BossBar.png")
        im.save(path)
        print("wrote", OUT + name + "BossBar.png", im.size)


if __name__ == "__main__":
    main()
