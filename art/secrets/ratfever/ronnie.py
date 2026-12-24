"""Rabies Ronnie (D4), 0.68.0: drawn for make_rats_art.py.

User, 2026-12-23: "rabies ronnie (taking the place of fever rat) that should look like a sewer rat with rabies". A big brown sewer rat on all
fours: hackles up in wet spikes, sewage running down its back and dripping off it, a bite out of one ear, bloodshot eyes with pinprick
pupils (one wider than the other), its jaws dripping foam, and a rusty tin can stuck on its tail.

A puppet of smooth shapes (art/templates/sculpt.py) with the eyes, teeth, foam and can placed by hand. Facing left, three planes.
"""
import math

import sculpt
from partkit import Kit, check
from rig import RAMP
from sculpt import Ell, Frame, Part, Poly, Tube

CH, IV, UM, BL, FR, CR, SM, IR, EM, CO, ST, JG = (RAMP[k] for k in (
    "charcoal", "ivory", "umbu_bark", "bloom", "frog", "crimson", "steam", "iron", "ember", "copper", "steel", "jadey_gold"))
FUR = [CH[0], IV[0], UM[1], UM[3], IV[1], IV[2], IV[3]]                 # wet brown: grey in its light, black in its folds
SLIME = [FR[1], FR[2], FR[3], FR[4], FR[5], FR[6]]
SKIN = [BL[0], BL[1], BL[2], BL[3], BL[4], BL[5]]
KEY = {str(i): FUR[i] for i in range(7)}
KEY.update(zip("ABCDEF", SKIN))
KEY.update(zip("lmnopq", SLIME))
KEY.update(w=IV[5], W=IV[4], v=IV[3], M=SM[3], L=SM[2], K=SM[1], k=IR[0], R=CR[3], r=CR[4], N=CR[1], P=CR[2], y=EM[3])
KEY.update(zip("abcde", (IR[1], CO[1], CO[2], ST[5], ST[7])))
KIT = Kit(KEY, [FUR, SKIN, SLIME, SM, CR, IV, ST, CO], glow="Rr")

CW, CH_, CX, CY = 96, 64, 44, 50
SIZE = 0.85                                                              # 0.69.0 (user: "all rat enemies from the invasion should be a bit smaller"): the poses
                                                                         # below are in the 0.68.0 rat's px, brought down before they become pixels
CAN = check((
    ".aaa.",
    "aedba",
    "aecba",
    "aedba",
    ".aaa.",
), "CAN")


def step(v):
    return math.floor(v * SIZE + 0.5) / SIZE


def model(cv, parts):
    px, _, owner = sculpt.render(sculpt.scaled(parts, SIZE), CW, CH_, CX, CY)
    for (x, y), c in px.items():
        cv.put(x - CX, y - CY, c)
    return {(x - CX, y - CY): n for (x, y), n in owner.items()}


def union(*shapes):
    from make_rat_thief_art import Union
    return Union(*shapes)


class Pose:
    """long: how stretched he is (0 gathered, 1 flat out); bob: px down; near, far: ((front x, lift), (hind x, lift)); head: its offset, nod: his
    snout up (degrees); jaw 0 to 1; hackles: how far they stand; sway, up: the tail; foam: how much of it, drip: the slime's drops."""

    def __init__(self, name, bob=0, long=0.3, near=((-9, 0), (8, 0)), far=((-6, 0), (5, 0)), head=(0, 0), nod=0, jaw=0.5, hackles=1.0, sway=0, up=0, foam=1, drip=0, arch=0.0):
        self.__dict__.update(locals())
        del self.__dict__["self"]


def leg(top, foot, back, z, w=2.0):
    """A bent leg and a pink clawed foot."""
    fx, fy = foot
    dx, dy = fx - top[0], fy - top[1]
    d = math.hypot(dx, dy)
    l = max(3.4, d * 0.56)
    k = math.sqrt(max(0.0, l * l - d * d / 4))
    s = 1 if back else -1
    knee = (top[0] + dx / 2 - s * dy / max(0.1, d) * k * -1, top[1] + dy / 2 + s * dx / max(0.1, d) * k * -1)
    return [Part("leg", Tube([top, knee, (fx + 0.6, fy - 1.6)], [w + (0.9 if back else 0.2), w * 0.8, w * 0.55]), FUR, z, lo=1, hi=4, dither=0.0),
            Part("foot", Tube([(fx + 1.0, fy - 0.9), (fx - 2.2, fy - 0.8)], [1.1, 1.0]), SKIN, z + 0.1, lo=1, hi=4, dither=0.0)]


def ronnie(p):
    far, mid, near = KIT.canvas(1), KIT.canvas(), KIT.canvas()
    L = p.long
    # each mass goes by whole pixels of the sheet: moved by a fraction it would shade anew where it stands (flicker, D4 rule 17)
    chest = (step(-6.0 - 3.4 * L), step(-8.0 + p.bob + 0.8 * L))
    rump = (step(7.0 + 2.4 * L), step(-8.6 + p.bob + 0.6 * L))
    back = (step(1.0), step(-10.4 + p.bob - p.arch + 2.0 * L))
    (ffx, ffl), (fhx, fhl) = p.far
    (nfx, nfl), (nhx, nhl) = p.near
    # far: the tail with its can, the far legs
    tx, ty = rump[0] + 6.0, rump[1] + 1.4
    line = [(tx, ty), (tx + 5, ty + 1.0 - p.up * 0.4), (tx + 10, ty - 0.6 - p.up + p.sway * 0.5), (tx + 14.5, ty - 3.2 - p.up * 1.4 + p.sway), (tx + 18, ty - 3.4 - p.up * 1.2 + p.sway * 1.6)]
    line = [(x * SIZE, y * SIZE) for x, y in line]
    far.tube(line, [3.2, 2.8, 2.4, 2.0, 1.8], (SKIN[4], SKIN[3], SKIN[2]), SKIN[0], rings=(3, 1))
    far.rows(line[3][0] - 2.5, line[3][1] - 2.5, CAN, dark=0)
    model(far, leg((chest[0] + 1.5, chest[1] + 2.5), (ffx, ffl), False, 0) + leg((rump[0] - 1.0, rump[1] + 1.5), (fhx, fhl), True, 0))
    # middle: the body, the hackles, the slime
    spine = union(Ell(rump[0], rump[1], 7.4, 6.4), Ell(back[0], back[1] + 1.2, 7.2, 5.6), Ell(chest[0], chest[1], 6.2, 5.4))
    strands = [[(rump[0] - 2, rump[1] - 1), (rump[0] + 1, rump[1] + 1.4)], [(rump[0] + 2, rump[1] - 3), (rump[0] + 5, rump[1] - 0.6)], [(back[0] - 1, back[1] + 2), (back[0] + 2, back[1] + 4)],
               [(chest[0] + 2, chest[1] + 0.6), (chest[0] + 4.4, chest[1] + 2.6)], [(back[0] + 4, back[1] + 3), (back[0] + 6.4, back[1] + 5.4)], [(rump[0] - 4, rump[1] + 2), (rump[0] - 1.6, rump[1] + 4)],
               [(chest[0] - 1, chest[1] - 2.0), (chest[0] + 1.4, chest[1] - 0.4)]]
    parts = [Part("body", spine, FUR, 2, lo=1, hi=5, gain=1.05, ambient=0.12, dither=0.0, lines=strands)]
    def ridge(x):                                                        # the line of his back at x
        ys = []
        for ell in spine.shapes:
            u = (x - ell.cx) / ell.rx
            if abs(u) < 1:
                ys.append(ell.cy - ell.ry * math.sqrt(1 - u * u))
        return min(ys) if ys else back[1]
    for k in range(8):                                                   # wet tufts standing up from his neck to his rump, leaning back
        x = chest[0] - 3.0 + (rump[0] + 5.0 - chest[0]) * k / 7.0
        y, h = ridge(x), (2.4, 3.6, 2.8, 4.2, 3.0, 3.8, 2.6, 3.2)[k] * p.hackles
        parts.append(Part("spike%d" % k, Poly([(x - 2.2, y + 2.2), (x - 0.6, y - h * 0.55), (x + 1.6 + h * 0.7, y - h), (x + 2.8, y + 0.4), (x + 2.6, y + 2.4)], tilt=(-0.4, -0.7)), FUR, 2.5 + 0.01 * k,
                          lo=1, hi=4, dither=0.0, lines=[[(x + 0.2, y + 1.6), (x + 1.8, y - 0.4)]]))
    d = 1                                                                # sewage over its back: a thick skin of it, runs of every length
    sx = back[0] + 0.5
    skin = [Ell(sx - 4.6, ridge(sx - 4.6) + 1.6, 2.6, 1.7), Ell(sx - 0.8, ridge(sx - 0.8) + 1.9, 3.4, 2.1), Ell(sx + 3.6, ridge(sx + 3.6) + 2.0, 3.6, 2.2), Ell(sx + 7.6, ridge(sx + 7.6) + 1.8, 2.6, 1.8)]
    runs = [(-5.6, 1.6 + 0.5 * d, 0.9), (-2.4, 4.4 + 0.5 * ((d + 1) % 4), 1.3), (0.8, 2.6, 0.9), (3.4, 6.0 + 0.6 * ((d + 2) % 4), 1.5), (6.6, 3.4 + 0.5 * ((d + 3) % 4), 1.0), (9.0, 4.6, 1.1)]
    slime = skin + [Tube([(sx + x, ridge(sx + x) + 1.4), (sx + x + 0.2, ridge(sx + x) + 1.4 + ln)], [w * 0.8, w]) for x, ln, w in runs]
    parts.append(Part("slime", union(*slime), SLIME, 3, lo=1, hi=4, gain=1.25, ambient=0.05, dither=0.0))
    model(mid, parts)
    # the head
    H = Frame(step(chest[0] - 6.4 + p.head[0]), step(chest[1] - 2.0 + p.head[1]), math.radians(p.nod))
    parts = []
    EF = Frame(*H.to_world(0.6, -3.4), H.a)
    parts += [Part("ear2", Ell(-0.4, -1.8, 2.0, 2.4, flat=0.5), FUR, 0, EF, lo=1, hi=2, dither=0.0)]
    skull = union(Ell(0.4, 0, 5.2, 4.4), Ell(-5.2, 1.2, 4.2, 2.6))
    parts.append(Part("head", skull, FUR, 1, H, lo=1, hi=5, gain=1.08, ambient=0.12, dither=0.0, lines=[[(1.6, 0.6), (3.6, 1.8)], [(0.4, 2.2), (2.2, 3.2)], [(2.4, -2.2), (4.2, -1.2)]]))
    a = 6.0 + p.jaw * 34.0
    J = Frame(*H.to_world(-0.4, 2.0), H.a - math.radians(a))
    parts += [Part("mouth", Poly([H.to_world(-0.6, 1.8), H.to_world(-4.6, 2.6), H.to_world(-8.8, 2.4), J.to_world(-6.8, 0.6), J.to_world(-0.4, 1.0)]), CR, 2, lo=1, hi=1, dither=0.0, outline=False),
              Part("jaw", Tube([(1.0, 1.4), (-3.2, 1.5), (-6.4, 0.9)], [1.9, 1.5, 1.1]), FUR, 3, J, lo=1, hi=3, dither=0.0)]
    E = Frame(*H.to_world(3.4, -3.0), H.a + math.radians(14))
    parts += [Part("ear", Ell(0.6, -1.8, 2.9, 3.2, flat=0.45), FUR, 4, E, lo=1, hi=4, dither=0.0), Part("earin", Ell(0.3, -1.5, 1.9, 2.2, flat=0.4), SKIN, 5, E, lo=2, hi=4, dither=0.0, outline=False)]
    own = model(mid, parts)
    face(mid, H, J, p, own)
    for dx, dy in ((2, -4), (3, -4), (3, -3)):                            # the bite out of his ear
        x, y = E.to_world(dx + 0.2, dy)
        mid.erase(math.floor(x * SIZE), math.floor(y * SIZE))
    # near legs
    claws = lambda q: [near.put(math.floor(q[0] * SIZE - 2.9), round(q[1] * SIZE) - 1, KEY[c], dark=0) for c in "W"]      # noqa: E731
    model(near, leg((chest[0] + 0.5, chest[1] + 2.0), (nfx, nfl), False, 1, 2.2) + leg((rump[0] + 0.5, rump[1] + 1.0), (nhx, nhl), True, 1, 2.4))
    claws((nfx, nfl))
    claws((nhx, nhl))
    return far, mid, near


def face(cv, H, J, p, own):
    def at(x, y, f=H):
        wx, wy = f.to_world(x, y)
        return int(math.floor(wx * SIZE)), int(math.floor(wy * SIZE))

    def dot(x, y, ch, f=H):
        q = at(x, y, f)
        cv.put(q[0], q[1], KEY[ch], ch in KIT.glow)
    # teeth: two long yellow ones above, a crooked one below
    tx, ty = at(-7.6, 2.8)
    for dx, dy, ch in ((0, 0, "w"), (1, 0, "W"), (0, 1, "w"), (1, 1, "W"), (0, 2, "v"), (3, 0, "w")):
        cv.put(tx + dx, ty + dy, KEY[ch])
    if p.jaw > 0.25:
        x, y = at(-5.4, 0.2, J)
        cv.put(x, y, KEY["W"])
        cv.put(x + 2, y, KEY["v"])
        x, y = at(-3.0, 0.4, J)
        cv.put(x, y, KEY["R"])
        cv.put(x + 1, y, KEY["r"])
    # the nose, wet
    nx, ny = at(-9.4, 0.0)
    for dx, dy, ch in ((0, 0, "C"), (1, 0, "D"), (0, 1, "B"), (1, 1, "C")):
        cv.put(nx + dx, ny + dy, KEY[ch])
    # the near eye: bulging, bloodshot, a pinprick of a pupil; the far one, narrower, over the bridge
    ex, ey = at(-1.8, -1.8)
    rows = (".000.", "0MMr0", "MMkR0", "RMMr0", ".RR0.")
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch != ".":
                cv.put(ex + c - 3, ey + r - 2, KEY[ch], ch in KIT.glow)
    fx, fy = at(-4.8, -2.2)
    for dx, dy, ch in ((0, 0, "M"), (0, 1, "k"), (-1, 1, "R"), (0, -1, "0")):
        cv.put(fx + dx, fy + dy, KEY[ch], ch in KIT.glow)
    # foam round his jaws, running off his chin
    if p.foam:
        k = p.foam
        for x, y, ch in ((-7.4, 1.2, "M"), (-6.4, 1.4, "L"), (-8.2, 0.6, "L"), (-5.2, 1.8, "M"), (-4.2, 1.8, "L"), (-6.8, 2.4, "M"), (-5.8, 2.6, "K"), (-7.8, 1.8, "M")):
            dot(x, y, ch, J)
        x, y = at(-7.0, 2.6, J)
        for d in range(1 + k % 3):
            cv.put(x, y + d, KEY["M" if d % 2 == 0 else "L"])
        cv.put(x + 3, y + (k + 1) % 2, KEY["L"])


def frames():
    out = []
    # a mad gallop: gathered, driving off, flat out, reaching, landing, gathering
    run = [dict(bob=-1, long=0.0, near=((-6, -1), (4, -1)), far=((-3, -2), (1, -2)), nod=-4, jaw=0.4, arch=2.0),
           dict(bob=-1, long=0.35, near=((-14, -4), (10, 0)), far=((-10, -5), (7, 0)), head=(0, -2), nod=0, jaw=0.6, arch=0.6),
           dict(bob=-3, long=1.0, near=((-19, -3), (18, -4)), far=((-15, -5), (15, -5)), head=(1, -4), nod=10, jaw=0.9, arch=-1.0, up=1),
           dict(bob=-2, long=0.9, near=((-19, 0), (17, -6)), far=((-15, -2), (14, -7)), head=(1, -3), nod=6, jaw=0.9, arch=-1.0, up=2),
           dict(bob=0, long=0.5, near=((-10, 0), (13, -5)), far=((-7, 0), (10, -4)), nod=-2, jaw=0.6, arch=0.4, up=1),
           dict(bob=0, long=0.1, near=((-5, 0), (7, -3)), far=((-2, 0), (4, -2)), nod=-6, jaw=0.4, arch=1.6)]
    for k, r in enumerate(run):
        out.append(Pose("Run", sway=(0, 1, 1, 0, -1, -1)[k], foam=1 + k % 3, drip=k, **r))
    for k in range(4):                                                   # twitching where he stands
        out.append(Pose("Idle", bob=(0, 1, 1, 0)[k], long=0.2, nod=0, jaw=0.5, sway=(0, 1, 1, 0)[k], foam=1, drip=k,
                        arch=1.0))
    out.append(Pose("Crouch", bob=3, long=0.1, near=((-8, 0), (9, 0)), far=((-5, 0), (6, 0)), head=(2, 1), nod=2, jaw=0.5, hackles=1.3, up=2, foam=2, drip=0, arch=1.4))
    out.append(Pose("Crouch", bob=4, long=0.0, near=((-8, 0), (9, 0)), far=((-5, 0), (6, 0)), head=(3, 1), nod=10, jaw=1.0, hackles=1.6, up=3, foam=3, drip=1, arch=2.0))
    out.append(Pose("Leap", bob=-5, long=1.0, near=((-19, -9), (16, -2)), far=((-15, -10), (13, -3)), head=(1, -4), nod=18, jaw=1.0, up=-1, foam=3, drip=2, arch=-1.0))
    out.append(Pose("Leap", bob=-5, long=0.9, near=((-20, -5), (15, -9)), far=((-16, -7), (12, -10)), head=(1, -4), nod=4, jaw=1.0, up=3, foam=1, drip=3, arch=-0.6))
    return out
