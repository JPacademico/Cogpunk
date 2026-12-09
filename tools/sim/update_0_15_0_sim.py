"""D5 proofs for the 0.15.0 batch (2026-12-03), from the real sprites and the constants parsed out of the C# files.
Run from the repo root:

    python -P tools/sim/update_0_15_0_sim.py [--only smoke,arrows,items]

Writes to docs/media/:
    2026-12-03_weapon-smoker-book-smoke.gif   the Smoker Book's smoke band before (0.14: 20 px puffs drawn at x0.70-0.95,
              a 38 px band) and after (0.15: 24 px puffs drawn young then full at x1, a 40 px band), each beside a
              player-height marker; SmokerSmoke.PreDraw replayed tick by tick (front speed, puff spacing, the fade, the
              rise, the fixed wobble).
    2026-12-03_research-hand-drawn-arrows.png  the research tree's links before (a dotted curve with a head of dots) and
              after (one hand-drawn pen stroke and a two-stroke head over a dark under-stroke), both drawn by replaying
              ResearchUIState.DrawLink (old: the 0.14 code; new: the 0.15 code, its hash, wander and stamps) over the
              node frames and the star field's colours.
    2026-12-03_items-0-15-0.png    the new and redrawn sprites at 4x over a dark and a light background: the Oxidated
              and Polished Rings, the Scrapmancer (the old palm and the new tome), the Elite Slayer node's icon in its
              frame, and the elite crowns (old 16x12, new 13x10, with the untouched Infernal one for scale).

A simulation: no lighting (the smoke's light is white), no world, no UI scale; the research field is a still frame.
"""
import argparse
import io
import math
import os
import re
import subprocess

from PIL import Image, ImageDraw, ImageFont

OUT = "docs/media/"
FONT = "C:/Windows/Fonts/arialbd.ttf"
TPF = 3


def const(path, name):
    src = open(path, encoding="utf-8").read()
    m = re.search(r"\b" + name + r"\s*=\s*(-?[\d.]+)f?\b", src)
    return float(m.group(1))


def git_image(path):
    data = subprocess.run(["git", "show", "HEAD:" + path], capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(data)).convert("RGBA")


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


# ---------------------------------------------------------------------------------------------------------------------
# Smoker Book smoke
# ---------------------------------------------------------------------------------------------------------------------
def scene_smoke(font):
    src = "Content/Mechanist/Weapons/SmokerBook.cs"
    speed, range_tiles = const(src, "Speed"), const(src, "RangeTiles")
    damage, steam = const(src, "Damage"), const(src, "Steam")
    band_new, fade, spacing = const(src, "BandHeight"), const(src, "FadeTicks"), const(src, "PuffSpacing")
    young_ticks = const(src, "YoungTicks")
    move_ticks = int((range_tiles * 16 + speed - 1) // speed)
    new_sheet = Image.open("Content/Mechanist/Weapons/SmokerBookSmoke.png").convert("RGBA")
    old_sheet = git_image("Content/Mechanist/Weapons/SmokerBookSmoke.png")
    new_cells = [new_sheet.crop((0, k * 50, 48, k * 50 + 48)) for k in range(8)]
    old_cells = [old_sheet.crop((0, k * 42, 40, k * 42 + 40)) for k in range(4)]
    book = Image.open("Content/Mechanist/Weapons/SmokerBook.png").convert("RGBA")
    pl = player()
    W, H = 470, 330
    f_big = ImageFont.truetype(FONT, 15)
    f_small = ImageFont.truetype(FONT, 12)
    frames = []
    total = move_ticks + int(fade) + 24
    for tick in range(0, total, TPF):
        img = Image.new("RGBA", (W, H), (34, 36, 46, 255))
        d = ImageDraw.Draw(img)
        for row, (label, old) in enumerate((("0.14: 20 px puffs at x0.70-0.95, a 38 px band", True),
                                            ("0.15: 24 px puffs, young then full, x1, a 40 px band", False))):
            y0 = 32 + row * 150
            ground = y0 + 124
            d.rectangle((0, ground, W, ground + 20), fill=(78, 64, 52, 255))
            px, py = 30, ground - 56
            img.alpha_composite(pl, (px - 20 + 20, py))
            cy = ground - 21                                  # the player's centre: the band's centre line
            img.alpha_composite(book, (px + 26, cy - 17))
            d.line((W - 18, ground - 42, W - 18, ground), fill=(140, 228, 88), width=2)      # the player's 42 px
            d.line((W - 24, ground - 42, W - 12, ground - 42), fill=(140, 228, 88), width=2)
            band = 38 if old else band_new
            d.rectangle((W - 40, cy - band / 2, W - 34, cy + band / 2), outline=(223, 185, 78))
            sx = px + 52
            t = tick - 6
            if t > 0:
                front = min(t, move_ticks) * speed
                count = min(40, int(front / spacing) + 1)
                for k in range(count):
                    along = k * spacing
                    age = t - along / speed
                    life = max(0.0, min(1.0, age / fade))
                    opacity = (1 - life) * (1 - life) * 0.85
                    if opacity <= 0.02:
                        continue
                    wobble = ((k * 37) % 7 - 3) * 1.2
                    ax, ay = sx + along, cy + wobble - age * 0.25
                    if old:
                        scale = 0.7 + 0.25 * max(0.0, min(1.0, age / 10.0))
                        cell = old_cells[k % 4].resize((round(40 * scale), round(40 * scale)), Image.NEAREST)   # point sampling, as the game
                    else:
                        cell = new_cells[k % 4 + (4 if age < young_ticks else 0)]
                    if k % 2:
                        cell = cell.transpose(Image.FLIP_LEFT_RIGHT)
                    a = cell.split()[3].point(lambda v, o=opacity: int(v * o))
                    cell = cell.copy()
                    cell.putalpha(a)
                    img.alpha_composite(cell, (int(ax - cell.width / 2), int(ay - cell.height / 2)))
            text(img, (10, y0), label, f_big)
            text(img, (W - 120, ground + 3), "player 42 px", f_small, (140, 228, 88))
        text(img, (10, 6), f"Smoker Book: {damage:g} damage, {steam:g} steam per cast", f_big, (223, 185, 78))
        frames.append(img.resize((W * 2, H * 2), Image.NEAREST).convert("RGB"))
    out = OUT + "2026-12-03_weapon-smoker-book-smoke.gif"
    pal = [f.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
    pal[0].save(out, save_all=True, append_images=pal[1:], duration=TPF * 1000 // 60, loop=0, optimize=True, disposal=1)
    print("%s: %d frames, %.1f MB" % (out, len(frames), os.path.getsize(out) / 1e6))


# ---------------------------------------------------------------------------------------------------------------------
# Research arrows
# ---------------------------------------------------------------------------------------------------------------------
UI = "Content/Research/UI/ResearchUIState.cs"
NODE = 56
LINK_DIM, LINK_LIT, LINK_SHADOW = (127, 135, 148), (223, 185, 78), (21, 22, 28)


def endpoints(a, b):
    ac, bc = ((a[0] + NODE // 2), (a[1] + NODE // 2)), ((b[0] + NODE // 2), (b[1] + NODE // 2))
    sideways = abs(bc[1] - ac[1]) < abs(bc[0] - ac[0]) // 2
    if sideways:
        right = bc[0] > ac[0]
        p0 = (a[0] + NODE if right else a[0], ac[1])
        p2 = (b[0] if right else b[0] + NODE, bc[1])
        p1 = ((p0[0] + p2[0]) / 2, (p0[1] + p2[1]) / 2 - abs(p2[0] - p0[0]) * 0.25)
    else:
        up = bc[1] <= ac[1]
        p0 = (ac[0], a[1] if up else a[1] + NODE)
        p2 = (bc[0], b[1] + NODE if up else b[1])
        p1 = ((p0[0] + p2[0]) / 2 + (p2[1] - p0[1]) * 0.25, (p0[1] + p2[1]) / 2)
    return p0, p1, p2


def old_link(d, a, b, c):
    """ResearchUIState.DrawLink until 0.15.0: a quadratic curve of 2 px dots and a head of dots."""
    p0, p1, p2 = endpoints(a, b)
    steps, last = 40, p0
    for s in range(steps + 1):
        t = s / steps
        q = ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
        d.rectangle((int(q[0]) & ~1, int(q[1]) & ~1, (int(q[0]) & ~1) + 1, (int(q[1]) & ~1) + 1), fill=c)
        if s == steps - 2:
            last = q
    dx, dy = p2[0] - last[0], p2[1] - last[1]
    n = math.hypot(dx, dy) or 1.0
    dx, dy = dx / n, dy / n
    sx, sy = -dy, dx
    for k in range(1, 5):
        for sgn in (1, -1):
            q = (p2[0] - dx * k * 2 + sgn * sx * k * 2, p2[1] - dy * k * 2 + sgn * sy * k * 2)
            d.rectangle((int(q[0]) & ~1, int(q[1]) & ~1, (int(q[0]) & ~1) + 1, (int(q[1]) & ~1) + 1), fill=c)


def new_link(d, a, b, c, seed, shadow, k):
    """ResearchUIState.DrawLink since 0.15.0, line for line (its constants read from the C#)."""
    wander_amp, head_angle, head_len = k["LinkWander"], k["LinkHeadAngle"], k["LinkHeadLength"]
    max_steps = int(k["LinkMaxSteps"])
    p0, p1, p2 = endpoints(a, b)
    ink = LINK_SHADOW if shadow else c
    off = 2.0 if shadow else 0.0
    h = (seed * 2654435761) & 0xFFFFFFFF
    h ^= h >> 15
    h = (h * 2246822519) & 0xFFFFFFFF
    h ^= h >> 13
    phase = (h & 1023) / 1023 * math.tau
    waves = 1 + ((h >> 10) & 3) * 0.5
    amp = wander_amp * (0.6 + ((h >> 12) & 3) * 0.2)
    length = math.dist(p0, p1) + math.dist(p1, p2)
    steps = max(8, min(max_steps, int(length / 2)))
    last = [None]

    def stamp(x, y, w):
        sx, sy = int(math.floor((x - w * 0.5) * 0.5)) * 2, int(math.floor((y - w * 0.5) * 0.5)) * 2
        if last[0] == (sx, sy, w):
            return
        last[0] = (sx, sy, w)
        d.rectangle((sx, sy, sx + w - 1, sy + w - 1), fill=ink)

    q = prev = p0
    for s in range(steps + 1):
        t = s / steps
        u = 1 - t
        at = (u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0], u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1])
        tx, ty = 2 * u * (p1[0] - p0[0]) + 2 * t * (p2[0] - p1[0]), 2 * u * (p1[1] - p0[1]) + 2 * t * (p2[1] - p1[1])
        n = math.hypot(tx, ty) or 1.0
        tx, ty = tx / n, ty / n
        wander = math.sin(t * waves * math.pi + phase) * amp * math.sin(t * math.pi)
        prev = q
        q = (at[0] - ty * wander + off, at[1] + tx * wander + off)
        w = 4 if s == 0 else 2 if (t < k["LinkTaperIn"] or t > k["LinkTaperOut"]) else 4
        stamp(q[0], q[1], w)
    dx, dy = q[0] - prev[0], q[1] - prev[1]
    n = math.hypot(dx, dy) or 1.0
    dx, dy = dx / n, dy / n
    for side in (-1, 1):
        spread = head_angle + (0.06 if side > 0 else -0.05)
        ln = head_len + (2 if side > 0 else 0) + ((h >> 14) & 1)
        ang = spread * side
        bx = -dx * math.cos(ang) + dy * math.sin(ang)        # (-dir) rotated by ang (Vector2.RotatedBy)
        by = -dx * math.sin(ang) - dy * math.cos(ang)
        kx, ky = -by * side, bx * side
        nsteps = int(ln / 2)
        for s in range(1, nsteps + 1):
            v = s / nsteps
            stamp(q[0] + bx * v * ln + kx * v * v * 1.6, q[1] + by * v * ln + ky * v * v * 1.6, 4 if v < 0.45 else 2)


def scene_arrows(font):
    src = open(UI, encoding="utf-8").read()
    k = {}
    for name in ("LinkWander", "LinkMargin", "LinkHeadAngle", "LinkHeadLength", "LinkMaxSteps", "LinkTaperIn", "LinkTaperOut"):
        k[name] = float(re.search(r"\b" + name + r"\s*=\s*([\d.]+)f?", src).group(1))
    frames_img = Image.open("Content/Research/UI/ResearchNode.png").convert("RGBA")
    node_frames = [frames_img.crop((0, s * 58, 56, s * 58 + 56)) for s in range(3)]
    icons = {
        "basics": "Content/Scrap/Items/RustedCog.png", "a": "Content/Scrap/Armor/ScrapHelmet.png",
        "b": "Content/Research/UI/EliteSlayer.png", "c": "Content/Scrap/Accessories/PolishedRing.png",
        "d": "Content/Bosses/TrashTr0m/Weapons/Scrapmancer.png", "e": "Content/Scrap/Accessories/OxidatedRing.png",
    }
    # a corner of the tree: The Basics at the bottom, links up (straight, left, right), one sideways along a row, and
    # one down; researched sources draw gold lines, the others grey
    layout = {"basics": (170, 300), "a": (38, 184), "b": (170, 120), "c": (302, 184), "d": (434, 184), "e": (302, 330)}
    links = [("basics", "a", True), ("basics", "b", True), ("basics", "c", True), ("c", "d", False), ("basics", "e", True),
             ("a", "b", False)]
    state = {"basics": 2, "a": 2, "b": 1, "c": 2, "d": 0, "e": 1}
    W, H = 540, 420
    halves = []
    f = ImageFont.truetype(FONT, 15)
    for title, new in (("before (0.14): dotted curve, a head of dots", False),
                       ("after (0.15): one hand-drawn stroke, two-stroke head, ink shadow", True)):
        img = Image.new("RGBA", (W, H), (18, 16, 30, 255))
        d = ImageDraw.Draw(img)
        import random
        rnd = random.Random(7)
        for _ in range(140):
            shade = rnd.randrange(4)
            col = ((46, 50, 59), (70, 58, 147), (127, 135, 148), (198, 189, 255))[shade]
            x, y, s = rnd.randrange(W), rnd.randrange(H), 4 if shade == 3 else 2
            d.rectangle((x & ~1, y & ~1, (x & ~1) + s - 1, (y & ~1) + s - 1), fill=col)
        names = list(layout)
        if new:
            for shadow in (True, False):
                for (fa, fb, lit) in links:
                    seed = names.index(fa) * 257 + names.index(fb)
                    new_link(d, layout[fa], layout[fb], LINK_LIT if lit else LINK_DIM, seed, shadow, k)
        else:
            for (fa, fb, lit) in links:
                old_link(d, layout[fa], layout[fb], LINK_LIT if lit else LINK_DIM)
        for name, (x, y) in layout.items():
            img.alpha_composite(node_frames[state[name]], (x, y))
            icon = Image.open(icons[name]).convert("RGBA")
            img.alpha_composite(icon, (x + (NODE - icon.width) // 2, y + (NODE - icon.height) // 2))
        text(img, (10, 8), title, f, (223, 185, 78))
        halves.append(img)
    out = Image.new("RGBA", (2 * W + 8, H), (0, 0, 0, 255))
    out.alpha_composite(halves[0], (0, 0))
    out.alpha_composite(halves[1], (W + 8, 0))
    path = OUT + "2026-12-03_research-hand-drawn-arrows.png"
    out.resize((out.width * 2, out.height * 2), Image.NEAREST).save(path)
    print("wrote", path)


# ---------------------------------------------------------------------------------------------------------------------
# Items
# ---------------------------------------------------------------------------------------------------------------------
def scene_items(font):
    z = 4
    f = ImageFont.truetype(FONT, 14)
    old_crowns = git_image("Content/Elites/EliteCrowns.png")
    new_crowns = Image.open("Content/Elites/EliteCrowns.png").convert("RGBA")
    infernal = Image.open("Content/Elites/EliteCrownInfernal.png").convert("RGBA").crop((0, 0, 32, 36))
    node = Image.open("Content/Research/UI/ResearchNode.png").convert("RGBA").crop((0, 0, 56, 56))
    icon = Image.open("Content/Research/UI/EliteSlayer.png").convert("RGBA")
    node.alpha_composite(icon, (12, 12))
    entries = [
        ("Oxidated Ring", Image.open("Content/Scrap/Accessories/OxidatedRing.png").convert("RGBA")),
        ("Polished Ring", Image.open("Content/Scrap/Accessories/PolishedRing.png").convert("RGBA")),
        ("Scrapmancer (old)", git_image("Content/Bosses/TrashTr0m/Weapons/Scrapmancer.png")),
        ("Scrapmancer (tome)", Image.open("Content/Bosses/TrashTr0m/Weapons/Scrapmancer.png").convert("RGBA")),
        ("Elite Slayer node", node),
    ]
    crowns = [("old " + n, old_crowns.crop((0, i * 24, 32, i * 24 + 24))) for i, n in enumerate(("Bronze", "Silver", "Gold"))]
    crowns += [("new " + n, new_crowns.crop((0, i * 20, 26, i * 20 + 20))) for i, n in enumerate(("Bronze", "Silver", "Gold"))]
    crowns.append(("Infernal (kept)", infernal))
    col_w = 62 * z // 2 + 20
    W = max(len(entries), len(crowns)) * col_w + 20
    row_h = 60 * z // 2 + 40
    out = Image.new("RGBA", (W, 2 * 2 * row_h + 20), (0, 0, 0, 255))
    for band, bg in enumerate(((30, 30, 36), (196, 214, 232))):
        y_band = 10 + band * 2 * row_h
        ImageDraw.Draw(out).rectangle((0, y_band - 10, W, y_band + 2 * row_h - 10), fill=bg + (255,))
        for row, items in enumerate((entries, crowns)):
            y = y_band + row * row_h
            for i, (label, im) in enumerate(items):
                big = im.resize((im.width * z // 2, im.height * z // 2), Image.NEAREST)   # the 2x sprites at 4x
                x = 10 + i * col_w
                out.alpha_composite(big, (x + (col_w - 20 - big.width) // 2, y + 24 + (row_h - 40 - big.height)))
                text(out, (x, y + 2), label, f)
    path = OUT + "2026-12-03_items-0-15-0.png"
    out.save(path)
    print("wrote", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    args = ap.parse_args()
    only = set(args.only.split(",")) if args.only else None
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    for name, job in (("smoke", scene_smoke), ("arrows", scene_arrows), ("items", scene_items)):
        if only is None or name in only:
            job(FONT)


if __name__ == "__main__":
    main()
