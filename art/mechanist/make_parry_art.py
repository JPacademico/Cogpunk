"""The parry's effect (D4). Run from the repo root:

    python -P art/mechanist/make_parry_art.py [--preview DIR] [--no-export]

0.71.0 (user: "a parry mechanic were the player can set a buton to activate a 0.33 seconds parry window ... with a cool effect"). A clockwork guard:
  - ParryRing.png, 25 frames of 52 x 52 art px (six a row, 1 px of padding), all round the player:
      0-9    the guard, 2 ticks a frame: four quarters of a brass gear snap shut round the player and the gear turns; a line of aether light in
             its groove burns down like a fuse: what is left of it is what is left of the window
      10-19  the ward after a parry, 3 ticks a frame: the band alone (its teeth have flown off), white-hot, then gold, coming apart into twelve arcs
             that shrink to nothing as the invincibility ends
      20-24  a miss, 3 ticks a frame: the light is out, the quarters come loose, drop and go
  - ParryBurst.png, 8 frames of 96 x 96 art px (four a row), 3 ticks a frame: the parry lands: the twelve teeth fly off on a shock ring
  - ParryStar.png, 6 frames of 40 x 40 art px in a row, 3 ticks a frame: the flare where the blow was met
  - ParryRecharge.png, the debuff's icon, 16 x 16 art px.
Brass and aether: a friendly effect (docs/design/art-direction.md). Drawn full-bright in game; no pixel is semi-transparent.
"""
import argparse
import math
import os
import re
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("../templates", "../bosses/trashtr0m"):
    sys.path.insert(0, os.path.join(HERE, d))
from partkit import export  # noqa: E402
import rig  # noqa: E402

GILT, AETHER, STEAM = ([tuple(c[:3]) for c in rig.RAMP[k]] for k in ("gilt", "aether", "steam"))
WHITE = STEAM[3]
OUT = "Content/Mechanist/Parry/"
RING, BURST, STAR = 52, 96, 40
GUARD, WARD, FOLD, BURSTS, STARS = 10, 10, 5, 8, 6
TEETH = 12
PITCH = 360.0 / TEETH
LIGHT = 225.0                                                  # where the light is, degrees clockwise from the right (y down): up and to the left
IN, GROOVE, RIM, EDGE, TIP = 14.2, 15.4, 16.7, 18.0, 21.0       # the gear's radii, from its middle
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def polar(x, y, size, cx=0.0, cy=0.0):
    dx, dy = x + 0.5 - size / 2 - cx, y + 0.5 - size / 2 - cy
    return math.hypot(dx, dy), math.degrees(math.atan2(dy, dx)) % 360


def lit(angle, inward=False):
    """-1 (away from the light) to 1 (towards it), for a rim facing outward (or inward) at `angle`."""
    v = math.cos(math.radians(angle - LIGHT))
    return -v if inward else v


def tone(v, dark, mid, light):
    return light if v > 0.45 else dark if v < -0.45 else mid


def gear(spin=0.0, fuse=0.0, hot=0, apart=0.0, drop=0.0, keep=1.0, dead=False):
    """The guard's gear. `fuse`: how much of the groove still burns, from the top, clockwise; `hot` 1: the flash as the quarters meet; `apart`: how far
    each quarter stands out along its diagonal; `drop`: how far they have fallen; `keep`: the share of the pixels left (a dissolve); `dead`: no light."""
    im = Image.new("RGBA", (RING, RING))
    px = im.load()
    for y in range(RING):
        for x in range(RING):
            r, a = polar(x, y, RING, 0, 0)
            q = int(a // 90)
            if apart or drop:                                  # each quarter moved out along its own diagonal
                hit = None
                for k in range(4):
                    d = math.radians(k * 90 + 45)
                    r2, a2 = polar(x, y, RING, math.cos(d) * apart, math.sin(d) * apart + drop * (1.0 if k in (0, 1) else 0.7))
                    if int(a2 // 90) == k and IN <= r2 < TIP:
                        hit = (r2, a2, k)
                        break
                if hit is None:
                    continue
                r, a, q = hit
            if keep < 1 and BAYER[y % 4][x % 4] / 16.0 >= keep:
                continue
            tooth = ((a - spin) % PITCH) / PITCH
            if r < IN or r >= TIP or (r >= EDGE and abs(tooth - 0.5) >= 0.27 - 0.035 * (r - EDGE)):
                continue
            v = lit(a)
            if r >= EDGE:                                      # a tooth: its leading side lit
                lead = lit(a - 90) if tooth < 0.5 else lit(a + 90)      # which flank of the tooth faces the light
                c = tone(v + 0.5 * lead, GILT[2], GILT[4], GILT[7])
                if r >= TIP - 1.0:
                    c = tone(v + 0.3 * lead, GILT[1], GILT[5], GILT[8])
            elif r >= RIM:
                c = tone(v, GILT[2], GILT[5], GILT[8])
            elif r >= GROOVE:
                left = (a + 90) % 360 / 360.0                  # 0 at the top, clockwise
                c = GILT[0]
                if not dead and left < fuse:
                    c = WHITE if fuse - left < 0.045 and fuse < 1 else AETHER[3] if fuse - left < 0.2 or left % 0.0834 < 0.05 else AETHER[2]
            else:
                c = tone(lit(a, True), GILT[1], GILT[3], GILT[6])
            if hot:
                c = {GILT[1]: GILT[5], GILT[2]: GILT[6], GILT[3]: GILT[7], GILT[4]: GILT[8], GILT[5]: GILT[8], GILT[6]: GILT[9], GILT[7]: GILT[9], GILT[8]: WHITE}.get(c, c)
            px[x, y] = c + (255,)
    return im


def ward(k):
    """The band alone, coming apart into twelve arcs as the invincibility runs out."""
    im = Image.new("RGBA", (RING, RING))
    px = im.load()
    share = 1.0 if k < 2 else 1.0 - (k - 1) / (WARD - 0.4)
    spin = k * 7.0
    for y in range(RING):
        for x in range(RING):
            r, a = polar(x, y, RING)
            if not IN + 0.4 <= r < EDGE + 0.8:
                continue
            part = ((a - spin) % PITCH) / PITCH
            if abs(part - 0.5) * 2 > share:
                continue
            core = GROOVE <= r < RIM
            if r >= EDGE:
                c = GILT[5] if k < 7 else GILT[3]                # a darker rim, for a bright sky
            elif k < 2:
                c = WHITE if core or k == 0 else GILT[9]
            elif k < 6:
                c = WHITE if core and abs(part - 0.5) * 2 < share * 0.6 else GILT[9] if core else GILT[8] if r < GROOVE else GILT[7]
            else:
                c = GILT[9] if core else GILT[7] if k < 8 else GILT[5]
            px[x, y] = c + (255,)
    return im


def ring_frames():
    out = [gear(0, 0, apart=6.0, keep=0.75), gear(0, 1, hot=1, apart=1.6)]
    for k in range(2, GUARD):
        out.append(gear(spin=(k - 1) * 6.0, fuse=1.0 if k == 2 else 1.0 - (k - 2) / (GUARD - 2 + 0.6), hot=1 if k == 2 else 0))
    out += [ward(k) for k in range(WARD)]
    out += [gear(spin=GUARD * 6.0, apart=0.8 + 1.7 * k, drop=0.35 * k * k, keep=1.0 - 0.21 * k, dead=True) for k in range(FOLD)]
    return out


def ease(t):
    return 1 - (1 - t) * (1 - t)


def dot(px, size, x, y, w, c, h=None):
    h = h or w
    for j in range(h):
        for i in range(w):
            a, b = int(round(x - w / 2.0)) + i, int(round(y - h / 2.0)) + j
            if 0 <= a < size and 0 <= b < size:
                px[a, b] = c + (255,)


def burst(k):
    im = Image.new("RGBA", (BURST, BURST))
    px = im.load()
    t = k / float(BURSTS - 1)
    radius = 19.5 + 25.5 * ease(t)
    thick = (3.2, 2.4, 2.0, 1.7, 1.4, 1.2, 1.0, 0.8)[k]
    ring = (WHITE, GILT[9], GILT[8], GILT[8], GILT[7], GILT[5], GILT[4], GILT[3])[k]
    core = (WHITE, WHITE, WHITE, GILT[9], GILT[8], GILT[7], GILT[5], GILT[3])[k]
    whole = (1, 1, 1, 0.86, 0.7, 0.52, 0.34, 0.18)[k]
    for y in range(BURST):
        for x in range(BURST):
            r, a = polar(x, y, BURST)
            if abs(r - radius) >= thick:
                continue
            part = ((a + 9 + k * 2) % 15) / 15.0                 # it breaks into dashes that shrink, two to a tooth
            if abs(part - 0.5) * 2 > whole:
                continue
            px[x, y] = (core if abs(r - radius) < thick * 0.4 else ring) + (255,)
    if 1 <= k < 6:                                             # a thin ring of aether follows the first
        inner = 15.0 + 20.0 * ease((k - 1) / 5.0)
        for y in range(BURST):
            for x in range(BURST):
                r, a = polar(x, y, BURST)
                if abs(r - inner) < (0, 1.3, 1.1, 0.9, 0.8, 0.7)[k] and (k < 3 or ((a - k * 4) % 30) / 30.0 < (0, 0, 0, 0.7, 0.45, 0.25)[k]):
                    px[x, y] = (AETHER[3] if k < 3 else AETHER[2]) + (255,)
    mid = BURST / 2.0
    if k < 4:                                                  # rays between the teeth
        length = (9, 13, 8, 3)[k]
        start = radius + 4
        for i in range(TEETH):
            a = math.radians(i * PITCH + 15)
            reach = length * (1.0 if i % 3 else 1.35)
            for s in range(int(reach)):
                r = start + s + k
                dot(px, BURST, mid + math.cos(a) * r, mid + math.sin(a) * r, 1, WHITE if s < reach * 0.4 else GILT[9] if s < reach * 0.75 else GILT[7])
    ahead = (4.0, 7.0, 6.5, 4.0, 0.0, -4.0, -7.0, -9.0)[k]       # the teeth lead the ring, then slow down and are left behind, falling
    for i in range(TEETH):
        a = math.radians(i * PITCH + 2 * k)
        r = min(radius + ahead + ((i * 53 % 7) - 3) * 0.6 * t, BURST / 2 - 4)
        x, y = mid + math.cos(a) * r, mid + math.sin(a) * r + 6.0 * t * t
        size = 5 if k < 4 else 4 if k < 6 else 3
        body, dark = ((WHITE, GILT[7]), (GILT[9], GILT[5]), (GILT[8], GILT[4]), (GILT[8], GILT[3]), (GILT[7], GILT[2]), (GILT[6], GILT[2]), (GILT[5], GILT[1]), (GILT[4], GILT[1]))[k]
        w, h = ((size, size - 1), (size - 1, size), (size - 1, size - 1))[(i + k) % 3]
        dot(px, BURST, x, y, w, dark, h)
        dot(px, BURST, x - 0.5, y - 0.5, max(1, w - 2), body, max(1, h - 2))
    return im


def star(k):
    """A four-pointed flare, its short points on the diagonals."""
    im = Image.new("RGBA", (STAR, STAR))
    px = im.load()
    reach, width, diagonal, core = ((11, 2.2, 5, 3.4), (19, 3.0, 9, 4.6), (16, 2.4, 7, 3.6), (11, 1.7, 4, 2.4), (7, 1.2, 2, 1.5), (3, 0.9, 0, 0.8))[k]
    for y in range(STAR):
        for x in range(STAR):
            dx, dy = abs(x + 0.5 - STAR / 2), abs(y + 0.5 - STAR / 2)
            r = math.hypot(dx, dy)
            along, across = max(dx, dy), min(dx, dy)
            beam = width * (1 - along / reach) if along < reach else -1
            u, v = (dx + dy) / math.sqrt(2), abs(dx - dy) / math.sqrt(2)
            slant = max(0.71, width * 0.7 * (1 - u / diagonal)) if diagonal and u < diagonal else -1
            c = None
            if across <= beam or v <= slant or r <= core:
                c = GILT[8] if k < 4 else GILT[7]
            if across <= beam * 0.55 or v <= slant * 0.5 or r <= core * 0.8:
                c = WHITE if k < 4 else GILT[9]
            if c:
                px[x, y] = c + (255,)
    return im


COG = ("....66....",
       ".6.6654.4.",
       "..666544..",
       ".66322354.",
       "665...3442",
       "654...3342",
       ".54532342.",
       "..444332..",
       ".4.4432.2.",
       "....22....")


def icon():
    """A small dim gear inside the violet arrows of the mod's other recharging parry (the Metal Wrench's icon)."""
    im = Image.new("RGBA", (16, 16))
    px = im.load()
    for y in range(16):
        for x in range(16):
            r, a = polar(x, y, 16)
            if 6.7 <= r < 8.1 and (190 <= a < 318 or 10 <= a < 138):
                px[x, y] = (AETHER[3] if 225 <= a < 265 and r >= 7.3 else AETHER[2] if a >= 190 else AETHER[1]) + (255,)
    for (x, y), c in {(13, 4): 2, (14, 4): 2, (15, 4): 2, (13, 5): 2, (14, 5): 2, (15, 5): 2, (14, 6): 2,
                      (2, 11): 1, (1, 11): 1, (0, 11): 1, (2, 10): 1, (1, 10): 1, (0, 10): 1, (1, 9): 1}.items():
        px[x, y] = AETHER[c] + (255,)                            # the arrowheads
    gear = {(x + 3, y + 3): GILT[int(ch)] for y, row in enumerate(COG) for x, ch in enumerate(row) if ch != "."}
    for (x, y) in list(gear):                                    # its dark line
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            gear.setdefault((x + dx, y + dy), GILT[0])
    for (x, y), c in gear.items():
        px[x, y] = c + (255,)
    return im


def grid(frames, columns):
    w, h = frames[0].size
    rows = (len(frames) + columns - 1) // columns
    im = Image.new("RGBA", (columns * (w + 1), rows * (h + 1)))
    for i, f in enumerate(frames):
        im.paste(f, (i % columns * (w + 1), i // columns * (h + 1)))
    return im


def check_code():
    """The numbers the game cuts the sheets by."""
    src = open(OUT + "ParryLayers.cs", encoding="utf-8-sig").read()
    want = {"RingCell": RING * 2, "RingColumns": 6, "GuardFrames": GUARD, "WardFrames": WARD, "FoldFrames": FOLD, "BurstCell": BURST * 2, "BurstColumns": 4,
            "BurstFrames": BURSTS, "StarCell": STAR * 2, "StarFrames": STARS, "Padding": 2}
    for name, value in want.items():
        got = re.search(r"\b%s = (\d+)" % name, src)
        if not got or int(got.group(1)) != value:
            sys.exit("ParryLayers.cs: %s should be %d" % (name, value))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--no-export", action="store_true")
    args = ap.parse_args()
    ring, bursts, stars = ring_frames(), [burst(k) for k in range(BURSTS)], [star(k) for k in range(STARS)]
    if args.preview:
        os.makedirs(args.preview, exist_ok=True)
        for name, frames, cols, z in (("ring", ring, 9, 3), ("burst", bursts, 4, 4), ("star", stars, 6, 5)):
            w, h = frames[0].size
            rows = (len(frames) + cols - 1) // cols
            sheet = Image.new("RGB", (cols * w * z, rows * h * z), (44, 48, 66))
            d = ImageDraw.Draw(sheet)
            for i, f in enumerate(frames):
                at = (i % cols * w * z, i // cols * h * z)
                if (i // cols) % 2:
                    d.rectangle((at[0], at[1], at[0] + w * z, at[1] + h * z), fill=(150, 178, 208))
                big = f.resize((w * z, h * z), Image.NEAREST)
                sheet.paste(big, at, big)
                d.text((at[0] + 3, at[1] + 2), str(i), fill=(255, 235, 160))
            sheet.save(os.path.join(args.preview, "parry_%s.png" % name))
        icon().resize((256, 256), Image.NEAREST).save(os.path.join(args.preview, "parry_icon.png"))
    if not args.no_export:
        check_code()
        export(grid(ring, 6), OUT + "ParryRing.png")
        export(grid(bursts, 4), OUT + "ParryBurst.png")
        export(grid(stars, 6), OUT + "ParryStar.png")
        export(icon(), OUT + "ParryRecharge.png")


if __name__ == "__main__":
    main()
