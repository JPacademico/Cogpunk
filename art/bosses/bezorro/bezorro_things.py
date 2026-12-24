"""Everything round Bezorro but Bezorro (D4): the slash wave, the rift, the shield, the gleam, the marked dashes' numbered marks, his boss head,
his bag and the Rift Sigil. Split from make_bezorro_art.py in 0.70.0, when he was rebuilt; these are drawn as before (0.44.1, the marks 0.46.0); the wave and
the shield came down with him in 0.71.0.

Run from the repo root:
    python -P art/bosses/bezorro/bezorro_things.py
"""
import math
import os

from PIL import Image

OUT = "Content/Bosses/Bezorro/"
PAL = {
    "0": (18, 7, 28),       # Bezorro 0 (deep violet-ink outline, max=28 >= 24)
    "1": (35, 29, 63),      # BezChitin 1
    "2": (62, 56, 116),     # BezChitin 2
    "3": (89, 71, 136),     # BezChitin 3
    "4": (94, 92, 175),     # BezChitin 4
    "5": (111, 107, 187),   # BezChitin 5
    "6": (135, 128, 201),   # BezChitin 6
    "7": (46, 46, 57),      # BezPewter 1
    "8": (74, 65, 96),      # BezPewter 2
    "9": (88, 79, 109),     # BezPewter 3
    "A": (130, 121, 147),   # BezPewter 4
    "B": (149, 143, 161),   # BezPewter 5
    "C": (165, 156, 184),   # BezPewter 6
    "D": (172, 171, 178),   # BezSilver 1
    "E": (215, 215, 219),   # BezSilver 2
    "F": (63, 98, 102),     # BezTeal 1
    "G": (79, 118, 120),    # BezTeal 2
    "H": (104, 148, 149),   # BezTeal 3
    "I": (150, 114, 180),   # BezLilac 1
    "J": (192, 156, 215),   # BezLilac 2
    "K": (181, 131, 11),    # BezGold 1
    "L": (248, 210, 70),    # BezGold 2
    "M": (154, 60, 24),     # BezEmber 1
    "N": (203, 83, 22),     # BezEmber 2
    "O": (161, 124, 116),   # BezCream 1
    "P": (226, 190, 169),   # BezCream 2
    "W": (238, 241, 243),   # Steam 2 (specular white-silver in cogpunk.gpl)
    "S": (195, 200, 205),   # Steam 1
    "Q": (70, 58, 147),     # Aether 1
    "V": (124, 107, 224),   # Aether 2
    "U": (198, 189, 255),   # Aether 3
}

# 1:1 native 53 x 84 pixel-art base model reconstructed directly from the user's reference sprite


def grid_from_rows(rows, x0=0, y0=0):
    g = {}
    for dy, r in enumerate(rows):
        for dx, ch in enumerate(r):
            if ch != ".":
                g[(x0 + dx, y0 + dy)] = ch
    return g


def clean_orphans(part):
    out = {}
    for (x, y), c in part.items():
        if any((x + dx, y + dy) in part for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            out[(x, y)] = c
    return out


def add_outline(part, outline_ch="0"):
    out = dict(part)
    for (x, y) in list(part.keys()):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nb = (x + dx, y + dy)
            if nb not in out:
                out[nb] = outline_ch
    return out


def slash_wave_frames():
    w, h = 14, 24                                              # 0.71.0: at his new size (20 x 36 before)
    frames = []
    for f in range(3):
        g = {}
        for y in range(1, h - 1):
            v = (y - (h - 1) * 0.5) / ((h - 1) * 0.5)
            if abs(v) > 0.96:
                continue
            front = 11.4 - 5.8 * (v * v)
            thick = (4.8 - 3.4 * (v * v)) + 0.4 * math.sin(y * 0.9 + f * 2.1)
            back = front - max(1.2, thick)
            for x in range(0, w):
                if back <= x <= front:
                    u = (x - back) / max(1.0, front - back)
                    if u > 0.76:
                        ch = "W"
                    elif u > 0.50:
                        ch = "E"
                    elif u > 0.25:
                        ch = "J" if (y + f) % 3 != 0 else "U"
                    else:
                        ch = "V"
                    g[(x, y)] = ch
            if abs(v) < 0.78 and (y + f * 2) % 5 == 0:
                sx = max(1, int(round(back)) - 2 - (y + f) % 2)
                g[(sx, y)] = "U" if (y + f) % 2 == 0 else "V"
        frames.append(add_outline(clean_orphans(g), "0"))
    return frames, (w, h)


def rift_frames():
    w, h = 38, 90
    cx, cy = w * 0.5 - 0.5, h * 0.5 - 0.5
    frames = []
    for f in range(11):
        if f < 4:
            open_k = (f + 1) / 4.0
        elif f < 8:
            open_k = 1.0
        else:
            open_k = max(0.18, (11 - f) / 4.0)
        phase = f * 0.85
        g = {}
        half_h = 41.0 * min(1.0, 0.35 + 0.65 * open_k)
        for y in range(2, h - 2):
            v = (y - cy) / max(1.0, half_h)
            if abs(v) >= 1.0:
                continue
            jag = 1.6 * math.sin(y * 0.32 + phase) + 0.9 * math.cos(y * 0.71 - phase * 1.3)
            half_w = (13.5 * open_k) * ((1.0 - v * v) ** 0.58) + jag * 0.45 * open_k
            if half_w < 0.8:
                continue
            for x in range(1, w - 1):
                dx = abs(x - cx + jag * 0.35)
                if dx <= half_w:
                    u = dx / max(1.0, half_w)
                    if u < 0.22 * open_k:
                        ch = "W"
                    elif u < 0.44:
                        ch = "U" if (x + y + f) % 4 != 0 else "H"
                    elif u < 0.68:
                        ch = "V" if (y + f) % 3 != 0 else "G"
                    elif u < 0.88:
                        ch = "2"
                    else:
                        ch = "1"
                    g[(x, y)] = ch
        frames.append(add_outline(clean_orphans(g), "0"))
    return frames, (w, h)


def shield_frames():
    w, h = 52, 66                                              # 0.71.0: at his new size (78 x 100 before)
    cx, cy = (w - 1) * 0.5, (h - 1) * 0.5
    rx, ry = 24.5, 31.5
    frames = []
    crack_seeds = [
        [(-0.55, -0.35), (-0.20, -0.15), (0.08, -0.25), (0.42, -0.05)],
        [(-0.45, 0.28), (-0.12, 0.14), (0.18, 0.32), (0.50, 0.18)],
        [(0.05, -0.68), (-0.08, -0.32), (-0.20, -0.15)],
        [(-0.12, 0.14), (0.04, 0.55), (-0.06, 0.78)],
        [(-0.68, 0.02), (-0.34, -0.02), (-0.20, -0.15)],
        [(0.18, 0.32), (0.35, 0.62)],
    ]

    def dist_seg(px, py, ax, ay, bx, by):
        abx, aby = bx - ax, by - ay
        L2 = abx * abx + aby * aby
        t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * abx + (py - ay) * aby) / L2))
        return math.hypot(px - (ax + abx * t), py - (ay + aby * t))

    for f in range(6):
        g = {}
        shimmer_y = -0.7 + (f % 4) * 0.46
        active_cracks = crack_seeds[:3] if f == 4 else (crack_seeds if f == 5 else [])
        for y in range(1, h - 1):
            ny = (y - cy) / ry
            for x in range(1, w - 1):
                nx = (x - cx) / rx
                r = math.hypot(nx, ny)
                if r > 1.0:
                    continue
                if r >= 0.88:
                    band = abs(ny - shimmer_y) < 0.22
                    if r >= 0.96:
                        g[(x, y)] = "2"
                    elif r >= 0.92:
                        g[(x, y)] = "W" if band else "U"
                    else:
                        g[(x, y)] = "V" if not band else "J"
                    continue
                hx_u = x * 0.25
                hy_u = y * 0.25 + (0.5 if int(math.floor(hx_u)) % 2 else 0.0)
                fx = abs(hx_u - round(hx_u))
                fy = abs(hy_u - round(hy_u))
                if (fx < 0.12 or fy < 0.12) and r > 0.45:
                    band = abs(ny - shimmer_y) < 0.18
                    g[(x, y)] = "J" if band else ("3" if r > 0.68 else "1")
                if active_cracks and r < 0.93:
                    for poly in active_cracks:
                        for i in range(1, len(poly)):
                            d = dist_seg(nx, ny, poly[i - 1][0], poly[i - 1][1], poly[i][0], poly[i][1])
                            if d < (0.036 if f == 5 else 0.030):
                                g[(x, y)] = "W" if d < 0.020 else "L"
                                break
        frames.append(g)
    return frames, (w, h)


def gleam_frames():
    s = 11
    c = 5
    radii = [(3, 2), (5, 4), (4, 3), (2, 1)]
    frames = []
    for rx, ry in radii:
        g = {}
        for d in range(-rx, rx + 1):
            g[(c + d, c)] = "W" if abs(d) <= rx // 2 else "L"
            g[(c, c + d)] = "W" if abs(d) <= rx // 2 else "L"
        for dx in range(-ry, ry + 1):
            for dy in range(-ry, ry + 1):
                if abs(dx) + abs(dy) <= ry and (c + dx, c + dy) not in g:
                    g[(c + dx, c + dy)] = "W" if abs(dx) + abs(dy) <= 1 else "U"
        frames.append(g)
    return frames, (s, s)


MARK_CELL = 32
MARK_C = (MARK_CELL - 1) * 0.5


MARK_LIGHT = (-0.7071, -0.7071)          # towards the light (top-left), y down
MARK_GAP = (-60.0, -30.0)                # the brush lifts at the upper right (screen angles, y down)


MARK_TAIL = -118.0                       # the stroke thins from here into the gap
MARK_DIGITS = {
    1: ("..##..", ".###..", "####..", "..##..", "..##..", "..##..", "..##..", "..##..", "######"),
    2: (".####.", "##..##", "....##", "...##.", "..##..", ".##...", "##....", "##....", "######"),
    3: (".####.", "##..##", "....##", "..###.", "....##", "....##", "....##", "##..##", ".####."),
    4: ("....##", "...###", "..####", ".##.##", "##..##", "######", "....##", "....##", "....##"),
}


def mark_ring(r_in, r_out, hot=False, flash=False, outline=True, gap=True):
    s, c = MARK_CELL, MARK_C
    lx, ly = MARK_LIGHT
    band = {}
    for y in range(s):
        for x in range(s):
            dx, dy = x - c, y - c
            d = math.hypot(dx, dy)
            th = math.degrees(math.atan2(dy, dx))
            if gap and MARK_GAP[0] < th < MARK_GAP[1]:
                continue
            w = 1.0
            if gap and MARK_TAIL <= th <= MARK_GAP[0]:
                w = 1.0 - 0.65 * (th - MARK_TAIL) / (MARK_GAP[0] - MARK_TAIL)
            ro = r_in + (r_out - r_in) * w
            if r_in <= d <= ro:
                band[(x, y)] = (d, dx / max(d, 1e-6), dy / max(d, 1e-6), ro)
    g = {}
    for (x, y), (d, nx, ny, ro) in band.items():
        a = nx * lx + ny * ly
        mid = (r_in + ro) * 0.5
        tone = a if d >= mid else a - 0.55
        if flash:
            ch = "W" if tone > 0.2 else "L"
        elif hot:
            ch = "W" if tone > 0.78 else "L" if tone > 0.05 else "K" if tone > -0.6 else "N"
        else:
            ch = "L" if tone > 0.55 else "K" if tone > 0.12 else "N" if tone > -0.55 else "M"
            if a > 0.93 and abs(d - mid) < 0.9:
                ch = "W"
        g[(x, y)] = ch
    g = clean_orphans(g)
    if not outline:
        return g
    out = dict(g)
    for (x, y) in list(g.keys()):
        for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nb = (x + ddx, y + ddy)
            if nb in out:
                continue
            dx, dy = nb[0] - c, nb[1] - c
            d = math.hypot(dx, dy)
            a = (dx * lx + dy * ly) / max(d, 1e-6)
            out[nb] = "M" if d > r_in and a > 0.25 else "0"
    return out


def mark_star():
    s = MARK_CELL
    g = {}
    for d in range(0, 9):
        ch = "W" if d <= 3 else "L" if d <= 6 else "K"
        for v in (15 - d, 16 + d):
            if 0 <= v < s:
                for w in (15, 16):
                    g[(v, w)] = ch
                    g[(w, v)] = ch
    for p in ((13, 13), (18, 13), (13, 18), (18, 18)):
        g[p] = "U"
    return g


def mark_digit(n):
    rows = MARK_DIGITS[n]
    w, h = len(rows[0]), len(rows)
    glyph = grid_from_rows(rows, (MARK_CELL - w) // 2, (MARK_CELL - h) // 2 - 1)
    g = {(x, y): ("E" if (x + 1, y) not in glyph or (x, y + 1) not in glyph else "W") for (x, y) in glyph}
    out = dict(g)
    for (x, y) in list(g.keys()):
        for ddx in (-1, 0, 1):
            for ddy in (-1, 0, 1):
                out.setdefault((x + ddx, y + ddy), "0")
    return out


def mark_frames():
    frames = [
        mark_star(),
        mark_ring(12.2, 14.4, flash=True, outline=False, gap=False),
        mark_ring(11.0, 13.3),
        mark_ring(9.4, 12.0),
        mark_ring(9.4, 12.0, hot=True),
    ]
    frames += [mark_digit(n) for n in (1, 2, 3, 4)]
    return frames, (MARK_CELL, MARK_CELL)


HEAD_ICON_ROWS = (
    "..00........000..",
    ".0660......06620.",
    "06620..00..05220.",
    "02250.0DL0.02220.",
    "0225500BB00220DD0",
    ".022555005520DLD0",
    "..0225555520DBB0.",
    "...022255220DDD0.",
    "....0222220BDD0..",
    ".....009200DLB0..",
    "......0900LL00...",
    "......00900020...",
    "......00BBBB90...",
    ".......099990....",
    "........0000.....",
)


BAG_ROWS = (
    ".....00..00.....",
    "....05200250....",
    "....025KK520....",
    "...000LLLL000...",
    "..022200002220..",
    ".025522FF225520.",
    ".0252FFHHFF2520.",
    "0222FHHHHHHF2220",
    "022FHHLLLLHHF220",
    "022FHHL00LHHF220",
    "0122FHHLLHHF2210",
    ".0122FFFFFF2210.",
    ".01122222222110.",
    "..001112211100..",
    "....00000000....",
)


SIGIL_ROWS = (
    "......0000......",
    ".....024420.....",
    "....02455420....",
    "...0245UU5420...",
    "..0245UWWU5420..",
    "..024UW00WU420..",
    ".0245UWLLWU5420.",
    ".0245UWWWWU5420.",
    ".02445UUUU54420.",
    "..024455554420..",
    "..022444444220..",
    "...0122222210...",
    "....01111110....",
    ".....000000.....",
)


def render_cell(g, w, h, scale=2):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    for (x, y), c in g.items():
        if 0 <= x < w and 0 <= y < h:
            px[x, y] = PAL[c] + (255,)
    return im.resize((w * scale, h * scale), Image.NEAREST) if scale > 1 else im


def strip_sheet(frames_g, size, gap=2, scale=2):
    w, h = size
    out = Image.new("RGBA", (w * scale, len(frames_g) * (h * scale + gap) - gap), (0, 0, 0, 0))
    for i, g in enumerate(frames_g):
        out.paste(render_cell(g, w, h, scale), (0, i * (h * scale + gap)))
    return out


def save_png(img, rel):
    p = os.path.join(os.getcwd(), rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    img.save(p)


def icon(rows, rel):
    save_png(render_cell(grid_from_rows(rows), len(rows[0]), len(rows)), rel)


def main():
    for frames, rel in ((slash_wave_frames(), "Projectiles/BezorroSlash.png"), (rift_frames(), "BezorroRift.png"), (shield_frames(), "BezorroShield.png"),
                        (gleam_frames(), "BezorroGleam.png"), (mark_frames(), "BezorroMark.png")):
        save_png(strip_sheet(*frames), OUT + rel)
    icon(HEAD_ICON_ROWS, OUT + "Bezorro_Head_Boss.png")
    icon(BAG_ROWS, OUT + "Items/BezorroBag.png")
    icon(SIGIL_ROWS, OUT + "Items/RiftSigil.png")


if __name__ == "__main__":
    main()
