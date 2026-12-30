"""The Rhino Helmet's artifact chain (D4), 0.96.0 (user: "build the rhino helmet artifact node chain"). Run from the repo root:

    python -P art/artifacts/rhino_helmet/make_rhino_chain_art.py [--preview FILE]

The helm itself is make_rhino_helmet_art.py's, one look whatever the chain has become (0.98.0); this draws what the chain does (the user's since 0.97.0).

Outputs, Content/Bosses/Bezorro/Items/:
    HornClash.png                                         an attack that meets the horns, 7 frames of 56 x 56 (0.97.0)
    KabutoShell.png                                       the shell of light of the Kabuto's skill, 3 cells of 52 x 52, greys: coloured in the game (0.97.0)
    HornCharge.png                                        the bow wave of the ram, 4 frames of 36 x 44, greys only: light, coloured in the game
    Node_<Name>.png                                       the seven nodes' icons, 16 x 16
    HornsWinded.png                                       the recharge's icon
    StampedeBeetle.png                                    the Rhino Beetle's charge (its own sheets, 4 frames of 60 x 34), a spirit: its light and shade in the shell's violet, its eye lit
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("../../templates", "../../bosses/bezorro", "../../bosses/trashtr0m", "."):
    sys.path.insert(0, os.path.join(HERE, d))
from bezorro_model import CHITIN, GOLD, INK, PEWTER, TEAL  # noqa: E402
from pixkit import export, preview, sheet  # noqa: E402
from rig import RAMP  # noqa: E402
import make_rhino_helmet_art as helmet  # noqa: E402

OUT = "Content/Bosses/Bezorro/Items/"
R = {k: [tuple(c[:3]) for c in v] for k, v in RAMP.items()}
C, G, P, T = ([tuple(c[:3]) for c in ramp] for ramp in (CHITIN, GOLD, PEWTER, TEAL))
CU, EM, ST, RE = R["copper"], R["ember"], R["steel"], R["crimson"]
K = tuple(INK[:3])
LIGHTS = [ST[1], ST[4], ST[6], ST[8], (255, 255, 255)]


def at(ramp, k):
    return ramp[max(0, min(len(ramp) - 1, k))]


KEY = {"K": K, "d": at(C, 1), "v": at(C, 2), "V": at(C, 3), "U": at(C, 4), "W": at(C, 6), "w": at(C, 7), "p": at(P, 3), "P": at(P, 6), "S": at(P, 8), "g": at(G, 1), "y": at(G, 3), "Y": at(G, 4), "Z": at(G, 5), "t": at(T, 1), "T": at(T, 3),
       "Q": at(T, 5), "b": CU[1], "B": CU[2], "q": CU[3], "H": CU[4], "e": EM[2], "E": EM[3], "r": RE[2], "R": RE[4], "O": RE[5], "x": ST[2], "X": ST[5], "s": ST[7]}

ICONS = {
    "ThickSkinned": ("................", "....KKKKKKK.....", "..KKvVVUUVvKK...", ".KvVUWWUVVVvdK..", ".KVUWwUVVVVvdK..", "KvVUUVVKKVVvvdK.", "KvVVVKKggKVVvdK.", "KvVVKgYyKVVvvdK.", "KvVVKgyKVVVvddK.", "KvvVVKKVVVvvdKZ.", ".KvvVVVVVvvdKZY.",
                     ".KdvvVVVvvddKYZ.", "..KKdvvvvddKZyY.", "....KKKKKKKYy...", "..........ZY.Y..", ".........y...Z.."),
    "Rhinoplasty": ("..........KK....", ".........KwWK...", ".........KWUK...", "........KwUVK...", "........KWUVK...", ".......KwUVVK...", ".......KyYyyK...", "......KwUVVK....", "......KWUVvK....", ".....KyYyYyK....", "....KWUUVVvK....", "...KWUUVVvvK....",
                    "..KWUUVVvvdK....", ".KKUVVVvvdKK....", "KsPKKKKKKKKPsK..", "KKKKKKKKKKKKKK.."),
    "HeadFirst": ("............KKK.", "...........KsSK.", "..........KsSSK.", ".........KsSsK..", "Z...Z...KsSsK...", ".Z.Z...KsSsK....", "..ZYZ.KsSsK.....", "ZZYSYZKSsK......", "..ZYZYKsK.......", ".Z.KgKYK........", "Z.KyYgK.Z.......",
                  "..KKYyyK........", ".KrRKKgK........", "KrRrK.KK........", "KRrK............", ".KK............."),
    "Beetlemania": (".K..........K...", "KWK........KWK..", "KUWK..KK..KWUK..", ".KUWKKWWKKWUK...", "..KUUUWUUUUK....", "..KvVUUUUVvKR...", ".KvKKVUUVKKvK...", ".KKRRKVVKRRKK.R.", ".KvKOKVVKOKvK...", ".KvVKVVVVKVvKR..", "..KvVVKKVVvK....", "R.KdvKssKvdK....",
                    "...KdvKKvdK.R...", "....KKvvKK......", ".R....KK...R....", "................"),
    "Kabuto": ("......KKKK......", "....KKYZZYKK....", "...KYZVUUVZYK...", "..KYZVUWWUVZYK..", "..KYVUWUUVVVYK..", ".KYZVUUVVVVVZYK.", ".KYVVVKKKKVVVYK.", ".KYVVKyYYyKVVYK.", ".KYVVVKKKKVVVYK.", ".KyvVVVYYVVVvyK.", "..KyvVVYYVVvyK..",
              "..KyvvVYYVvvyK..", "...KyvvYYvvyK...", "....KgyYYygK....", ".....KKyyKK.....", ".......KK......."),
    "Juggernaut": ("................", "..........KKKK..", "Z.......KKUWWWK.", ".ZZ...KKUWWUUUK.", "....KKVUUUVKKK..", "ZZ.KvVUUVVK.....", "...KVVKKVVK...Z.", "Z.KvVKYyKVVK.ZY.", "..KvVVKKVVVKYSZY", "Z.KvvVVVVVVwwSSS", "..KdvvVVVVVKYSZY",
                  ".ZZKdvvVVVK..ZY.", "Z...KKddvK....Z.", "..ZZ..KKK.......", ".Z..............", "................"),
    "Stampede": ("............KK..", "...........KwWK.", "..K.......KwUK..", "KdK......KWUK...", "dvK.....KWUVK...", "KvdKKKKKKUUVK...", ".KvVUUUVKUVVKKK.", ".KVWWWUUVKVVUwSK", "KvVWUUUUVKVyVUK.", "KvVUUUVVVKVVvKK.",
                 "KdvVVVVVvKvvdK..", ".KdvvVVvvKdKK...", "..KKKKKKKKK.....", ".KtK.KtK.KtK....", "Z.KK..KK..KK....", ".Z..ZZ...ZZ..Z.."),
    "HornsWinded": ("..KKKKKKKKKKKK..", ".KxxxxxxxxxxxxK.", "KxxxxxxxxKKxxxxK", "KxxxxxxxKwWKxxxK", "KxxxxxxKwUVKxxxK", "KxxxxxxKWUKxxxxK", "KxxxxxKUUVKxxxxK", "KxxKKKKUVvKxxxxK", "KxKvUUUVVvKXxXxK", "KxKvVVVVVYKxXxxK", "KxKdvvVvKKKXxxxK", "KxxKKKKKxxxxXxxK",
                    "KxxxxsxxsxxxxxxK", "KxxsxxsxxxxxxxxK", ".KxxxxxxxxxxxxK.", "..KKKKKKKKKKKK.."),
}


def icon(rows):
    im = Image.new("RGBA", (16, 16))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in KEY and x < 16:
                im.putpixel((x, y), KEY[ch] + (255,))
    return im


def ring_of(cells, ink):
    """An outline round what is drawn, where nothing is."""
    for (x, y) in list(cells):
        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + i, y + j) not in cells:
                cells[(x + i, y + j)] = ink
    return cells


def clash():
    """Horn on steel: a star that bursts, two arcs thrown to both sides as two blades that meet, shards and a last few sparks. 7 frames of 56."""
    GL, VI = R["gilt"], R["aether"]
    out = []
    rays = ((0.0, 1.0), (math.pi / 2, 1.35), (math.pi, 1.0), (-math.pi / 2, 1.35), (0.72, 0.62), (-0.72, 0.62), (math.pi - 0.72, 0.62), (0.72 - math.pi, 0.62))
    for k in range(7):
        im = Image.new("RGBA", (56, 56))
        core, reach, gap = (4.5, 8.0, 6.5, 3.5, 0, 0, 0)[k], (9, 19, 20, 20, 21, 0, 0)[k], (0, 0, 2, 7, 13, 0, 0)[k]
        arc, thick = (0, 9.0, 14.5, 18.5, 21.5, 23.5, 25.0)[k], (0, 3.4, 3.8, 3.0, 2.0, 1.2, 0.8)[k]
        for y in range(56):
            for x in range(56):
                dx, dy = x - 27.5, y - 27.5
                d, a = math.hypot(dx, dy), math.atan2(dy, dx)
                c = None
                side = min(abs(a), math.pi - abs(a))                                                 # how far from level
                if thick and side < 1.02 - 0.05 * k:
                    bow_ = abs(d - arc) - thick * 0.5 * (1 - (side / 1.05) ** 2)
                    if bow_ < 0 and not (k >= 4 and int((a + 4) * 9) % 3 == 0):
                        lit = (arc + thick * 0.5 - d) / max(1.0, thick)
                        c = GL[9] if lit < 0.35 and k < 4 else GL[8] if lit < 0.6 and k < 5 else GL[7] if k < 5 else GL[5]
                        if lit > 0.75:
                            c = VI[2] if k < 5 else VI[1]
                for q, far in rays:
                    along, off = dx * math.cos(q) + dy * math.sin(q), abs(-dx * math.sin(q) + dy * math.cos(q))
                    tip = reach * far
                    if reach and gap <= along < tip and off < (2.6 - 0.3 * k) * (1 - (along - gap) / max(1.0, tip - gap)) + 0.2:
                        c = (255, 255, 255) if off < 0.9 and k < 3 else GL[9] if k < 3 else GL[8]
                if core and d < core:
                    c = (255, 255, 255) if d < core * 0.7 else GL[9]
                if c:
                    im.putpixel((x, y), c + (255,))
        for n in range(14 if k >= 2 else 0):                                                          # shards
            q, far = n * 2.399 + 0.3, 8 + (n * 7 % 11) + 3.2 * (k - 1)
            if n % 7 < k - 4:
                continue
            x, y = 27.5 + math.cos(q) * far * 1.15, 27.5 + math.sin(q) * far * 0.8 + 0.25 * (k - 2) ** 2
            c = (GL[8], GL[6], VI[3], GL[7], VI[2])[n % 5]
            for i, j in ((0, 0), (1, 0), (0, 1)) if k < 5 and n % 3 else ((0, 0),):
                if 0 <= int(x) + i < 56 and 0 <= int(y) + j < 56:
                    im.putpixel((int(x) + i, int(y) + j), c + (255,))
        out.append(im)
    return out


def shell():
    """The Kabuto's shell, in greys for the game to colour: the left wing case (its fellow is its mirror), the plate over them, through which the helm's own horn stands, and all of its rim for a flash. 3 cells of 52."""
    g = [R["steam"][0], R["steam"][1], R["steam"][2], R["steam"][3]]
    dim, low = R["steel"][3], R["steel"][1]
    cells = [Image.new("RGBA", (52, 52)) for _ in range(3)]

    def case(x, y):
        """Where a point lies in the two wing cases: across (0 at the seam, 1 at the rim) and down (0 to 1); None outside."""
        v = (y - 13.0) / 35.0
        if not 0 <= v <= 1:
            return None
        half = 20.5 * math.sqrt(max(0.0, math.sin(math.pi * min(1.0, 0.24 + v * 0.80)) ** 1.1))
        u = abs(x - 25.5) / max(0.1, half)
        return (u, v) if u <= 1 else None

    for y in range(52):
        for x in range(26):
            at_ = case(x, y)
            if not at_:
                continue
            u, v = at_
            rim = any(case(x + i, y + j) is None for i, j in ((-1, 0), (0, 1), (0, -1)))
            rib = min(abs(u - q) * 20 for q in (0.30, 0.56, 0.80))
            c = g[3] if rim else g[0] if x == 25 and y > 40 else g[0] if rib < 0.55 else dim if (x + y) % 2 == 0 and u > 0.62 else low if (x + y) % 2 == 0 else None
            if c:
                cells[0].putpixel((x, y), c + (255,))
            if rim:
                cells[2].putpixel((x, y), g[3] + (255,))
                cells[2].putpixel((51 - x, y), g[3] + (255,))
    for y in range(6, 19):                                                                            # the plate
        for x in range(8, 44):
            d = math.hypot((x - 25.5) / 17.0, (y - 18.5) / 9.5)
            inner = math.hypot((x - 25.5) / 14.5, (y - 20.5) / 7.0)
            if d <= 1 and inner > 1:
                edge = d > 0.90 or inner < 1.12
                cells[1].putpixel((x, y), (g[3] if d > 0.90 else g[1] if edge else dim) + (255,))
    for k in range(-7, 8):
        for q in ((25 + k, 30), (25, 30 + k)):
            cells[2].putpixel(q, g[3 if abs(k) < 4 else 1] + (255,))
    return cells


def spirit():
    """The Rhino Beetle as it charges, all three of its planes, each pixel by how light it is on the violet ramp."""
    ramp = [K] + [at(C, k) for k in (1, 2, 3, 4, 5, 6, 7)] + [(198, 189, 255), (255, 255, 255)]
    out = []
    for k in range(4):
        box = (0, (11 + k) * 70, 120, (11 + k) * 70 + 68)
        im = Image.new("RGBA", (120, 68))
        for plane in ("_Far", "", "_Near"):
            im.alpha_composite(Image.open("Content/Jungle/NPCs/RhinoBeetle%s.png" % plane).convert("RGBA").crop(box))
        im = im.resize((60, 34), Image.NEAREST)
        for y in range(34):
            for x in range(60):
                r, g, b, a = im.getpixel((x, y))
                if a:
                    lum = (r * 0.3 + g * 0.59 + b * 0.11) / 255.0
                    cold = g > r + 20                                                      # its eye and its glyph
                    im.putpixel((x, y), ((255, 255, 255) if cold else ramp[max(0, min(8, int(lum * 13.0)))]) + (255,))
        out.append(im)
    return out


def bow(k):
    """The air in front of the horns, pushed aside: two curved sheets of light, brightest at the point, and streaks blown back from it."""
    w, h, nose = 36, 44, 30.0
    im = Image.new("RGBA", (w, h))
    for y in range(h):
        for x in range(w):
            u, v = nose - x - 0.5, y + 0.5 - h / 2
            best = 0.0
            for off, bend, thick, power in ((0.0, 0.050, 3.4, 1.0), (7.0, 0.036, 2.2, 0.62)):
                d = u - off - bend * v * v - 0.5 * math.sin(v * 0.7 + k * math.pi / 2)
                t = thick * (1.0 - abs(v) / 24.0)
                if -0.8 < d < t:
                    best = max(best, power * (1.0 - max(0.0, d) / max(0.1, t)) * (1.0 - (abs(v) / 23.0) ** 1.6))
            lane = int(v + 100) % 7
            if u > 5 and lane == (3 * k) % 7 and abs(v) < 17:                                   # streaks
                best = max(best, 0.42 * (1.0 - u / 30.0) * (1.0 if (int(u) + 5 * k) % 13 < 9 else 0.0))
            i = int(best * len(LIGHTS) + (0.35 if (x + y) % 2 else 0.0))
            if i > 0:
                im.putpixel((x, y), LIGHTS[min(len(LIGHTS), i) - 1] + (255,))
    return im


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--preview")
    args = a.parse_args()
    icons = {name: icon(rows) for name, rows in ICONS.items()}
    for name, im in icons.items():
        export(im, OUT + (name if name == "HornsWinded" else "Node_" + name) + ".png")
    burst, cases = clash(), shell()
    export(sheet(burst), OUT + "HornClash.png")
    export(sheet(cases), OUT + "KabutoShell.png")
    waves = [bow(k) for k in range(4)]
    export(sheet(waves), OUT + "HornCharge.png")
    herd = spirit()
    export(sheet(herd), OUT + "StampedeBeetle.png")
    if args.preview:
        preview(burst + cases + [waves[0], herd[0]] + list(icons.values()), args.preview, scale=5)


if __name__ == "__main__":
    main()
