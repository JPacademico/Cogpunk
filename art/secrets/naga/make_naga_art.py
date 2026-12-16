"""Source for the Nagas of the Fundamental Ruins (D4), 0.37.2, 2026-12-12. Run from the repo root:

    python -P art/secrets/naga/make_naga_art.py [--preview FILE]

User, 2026-12-12: "i recently added the naga enemies to the ruins but the design ist visualy pleasing. rework the design to
match the prompt model as close as possible as a base model and then redesign/rebuild the animation frames to match. Ensure
good quality and no visual disruption, glitches or cropping. dont change any other propperty of the enemy this is a visual
update."

Base model (52 x 61 at 1x, 104 x 122 in game, mirrored to face left per D4 rule 8): reconstructed 1:1 from the user's prompt
sprite and locked to the Cogpunk palette ramps (nagascale, hide, oak, gilt, ivory, jadey_jade for the Mage, ember for the
Raider). Every feature of the prompt design is preserved:
  - Predatory forward-jutting cobra snout, glowing eye, tan lower jaw, swept dark-mauve outer hood, ribbed tan inner hood;
  - Segmented tan throat and chest with three horizontal glowing chest bars;
  - Bare muscular dark-mauve shoulders (no pauldrons), diagonal gold bicep bands (double on near arm, single on far arm),
    wrapped leather-and-gold bracers (two glowing studs on the near wrist cuff), large three-clawed hands;
  - V-tapered waist in a V-shaped gold belt with a glowing gem, gold hip tassets, long gold-bordered dark tabard with a
    stepped vertical glowing crystal and a bottom gold diamond-lattice gem;
  - Muscular dark-mauve digitigrade thighs with tan inner undersides, leather-and-gold shin greaves with gold knee and ankle
    bands, wide three-toed clawed feet;
  - Tall S-curved whip tail rising behind the hips with tan belly scales along its lower curve and curled tip.

Rigging & animation (D4 rules 11, 14): segmented into 17 anatomical parts across the three depth planes (far: far arm, far
leg, S-curved tail; middle: near leg, pelvis/tassets, torso, head/hood, swaying tabard; near: near arm) plus the fullbright
glow sheet. Hidden joint overlaps are filled behind every pivot so limb rotations and runtime parallax (+/-2 game px) never
open seams. Posed parts are inverse-sampled through a Scale3x (EPX) edge-preserving grid (RotSprite, zero blended colours)
and wrapped in a 1 px ramp-0 silhouette outline per anatomical group; all pixels stay at or above the floor line (ry <= -1)
so nothing is ever clipped by DepthLayers.GroundOverlap.

Frames (18, 2 columns): 0-3 idle, 4-11 walk (WalkStep = 6 game px = 3 art px planted-foot slide), 12-17 action (Mage cast
with open conjuring palm, fanged hiss and storm sparks; Raider crouch, fanged coil hiss, double-claw leap, raking strike and
skid recovery).

Outputs (Content/Secrets/Nagas/): NagaMage.png, NagaMage_Far.png, NagaMage_Near.png, NagaMage_Glow.png, the same for
NagaRaider, NagaRigData.cs; gores NagaMage_Gore{Head,Arm,Tail}.png / NagaRaider_Gore{Head,Arm,Tail}.png; InfusedPoison.png.
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ART, "templates"))
sys.path.insert(0, os.path.join(ART, "bosses", "trashtr0m"))
from sculpt import Ell, Tube, Part, render  # noqa: E402
from rig import RAMP  # noqa: E402
from make_trashtr0m_art import export  # noqa: E402

ROOT = os.getcwd()
OUT = "Content/Secrets/Nagas/"
SC, HI, OK, G, JD, EM, IV = (RAMP[k] for k in ("nagascale", "hide", "oak", "gilt", "jadey_jade", "ember", "ivory"))
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
IRON, CRIMSON = RAMP["iron"], RAMP["crimson"]
WHITE_FANG_PALETTE = dict(zip(SC, (IRON[1], IRON[2], IRON[3], IRON[4], IV[3], IV[4], IV[5])))
WHITE_FANG_PALETTE.update({EM[1]: CRIMSON[3], EM[2]: CRIMSON[4], EM[3]: CRIMSON[5]})

IDLE, IDLE_FRAMES = 0, 4
WALK, WALK_FRAMES = 4, 8
ACTION, ACTION_FRAMES = 12, 6
FRAMES, COLUMNS = 18, 2
WALK_STEP = 6  # game px per walk frame (3 art px exact planted-foot slide)

# Canonical 52 x 61 1x left-facing base grid; ground is y = 61 (planted soles sit at y = 60 -> ry = -1), hip centre x = 20.
BASE_W, BASE_H = 52, 61
BASE_OX, BASE_OY = 20, 61

BASE_TOKENS = [
    "..................................S0S0S0S0S0............................................................",
    "..........................S0S0S0S0S5S5S5S5S5S0S0S0......................................................",
    "......................S0S0S5S5S5S5S5S5S2S2S2S5S5S5S0S0..................................................",
    "....................S0S5S5S5S5S2S2S2S2S5S5S5S5S5S5S5S5S0S0S0............................................",
    "..................S0S5S5S5S1S1S5S5S5S5S5S5S1S1S1S1S1S1S3S5S5S0S0........................................",
    "................S0S5S5S1S0A4S1S5S5S5S1S1S1H3H3S1H5H5H5S1S1S1S5S5S0......................................",
    "................S0S5S1S1S1S0S4S1S1S1K4H6H6H3H3H3S1H5H5H5H5H5S1S4S5S0....................................",
    "..................S0H5H4H1S3S1H3H3H3S1H6H6H6H3H3H3S1H5H5H5H5S1S4S5S0....................................",
    "....................S0S0S0S0S1S6H5H5H3S1H3H3H6H6H3S1H3S5H3H3H5H1S1S5S0..................................",
    "............................S0S1H3H3H3S1H6H6H6H6H3H3S1H5H5H5H5S1S1S5S0..................................",
    "............................S0S1H5H5H5H1H3H3H3H3H5H3S1H3H3H5H5S1S1S5S0..................................",
    "..............................S0H1H3H3H1H6H6H6H6H3H3S1H5H5H3S5S1S1S5S0..................................",
    "..............................S0H1H5H5H1H6H6H6H3H4H3S1H5H5H5S1S3S4S0....................................",
    "..............................S0S1H5S1H3H3H3H3H6H4S1H5S5H5H5S1S4S4S0....................................",
    "............................S0H3H3S6H2H6H6H6H6K5S1H5H5H5H4S1S4S4S0......................................",
    "............................S0H5H5S1H3H3H3H3H3S1S1S1S1H5S1S4S0S0........................................",
    "..........................S0S3S1S1H6H6H6H6H6S1S2S5S5S5S1S4S0............................................",
    "........................S0S5S1H6H6H3H3H3H3S1S4S3S5S5S5S5S0..............................................",
    "......................S0S5S1H6H5H3H6H6H6H6K4S1S1S1S5S5S5S0..............................................",
    "......................S0S4S1H6G5H3H3H3H3H3H3S1S6S6S1S5S5S0..............................................",
    "........................S0S1H3H3H6H6A4A4A4H3S4S1S6S6S1S1G7S0............................................",
    "......................S0S4S1H6H3H6H6H3H2H3H3S4S1S6S6S1G7K1S0............................................",
    "......................S0S6H2H2K5H3K5H6A4A4H3S1S2S1S1G6K1G7G6S0..........................S0S0S0S0........",
    "......................S0H3S6S1H6H4H6H4H2H3S1S2S2S0S0S0G7H1S3S2S0S0....................S0S5S5S5S5S0S0....",
    "....................S0G7G7S2S1H1H6H3H4A4A4S1S2S0......S0S5S5S3S4S5S0................S0S5S5S3S3H5K5K5S0..",
    "....................S0S1S1G7G6S1H5H3H6H4S1S1S0..........S0S5S5S5S4S3S0............S0S5S5S3S3S0S0S0K5K5S0",
    "................S0S0S1H4H4S1S1S1H6H3H3H1G7G6S0..........S0S5S5S3H1S4S0............S0S5S3S3S0......S0K5S0",
    "..............S0G7H1S6H4H4S0S0G7S1S1G7G7H1S0..............S0H1G5G7G5G2S0........S0S5S5S3S0..........S0S0",
    "............S0G7K1G7S6H4S0....S0G7G7G6A4G5G6S0............S0G1H1H1G7G6S0......S0S5S5S3S0................",
    "............S0G7H1K1H1S1S0....S0G7G4H1A3G7G6S0............S0H1G6G6H1S0........S0S5S5S3S0................",
    "............G7G7H1K1G6S0....S0G7K2H1G7H1H1S0................S0S0H1G7G6S0......S0S5S5S5S0................",
    "..........S0H1H1G7G6S0......S0S1G7G7H1G7S1S4S0S0................S0H1K1S0......S0S5S5S5S5S0..............",
    "........S0G4G7K1S1S0......S0S4S1K1K1H1G7H1S1S4S4S0..............S0A4G4A4S0....S0S3S5S5S5S0..............",
    "......S0G7S1S1G7S0........S0S1S4S4S4S4S4S4S4S1S1S0..........S0S0H2G7H2H1S0......S0S3S5S5S5S0............",
    "....S0S1S1G7G2S0........S0G6G6H1S1S1S1H1S1S1G6G6G6S0......S0S5S5S2H1G7G6S0........S0S4S5S5S5S0..........",
    "..S0H1S5S5S1S1S5S0....S0G7G7S1G7G6G7G7G7H1G7S1G7G7G7S0..S0S5S5S4S5S5S1S0..........S0S3S5S5S5S0..........",
    "..S0S5S5S1S0S1S5S0....S0S1S1G6G5S1S1A2A2G5G5G6H1S1S1S0..S0S5S0..S0S5S5S5S0..........S0S3S5S5S0..........",
    "S0S5S1S5S0..S0S0....S0G7G7H1S0G6S1S1A3A4S1G5G7G6S1S4S2S0..S0S0....S0S5S0............S0S3S5S5S5S0........",
    "S0S5S1S0S5S0........S0S1S1G7S0G6S1S1A3A4S1G5G7G7G7S2S1S0..........S0S5S0............S0S4S4S4H5S0........",
    "..S0S0..S0S0........S0S5H1G7S0G6S1S1A3A4S1G5S1H1S1S1S4S4S0......S0S5S0..............S0S4S4S4K5S0........",
    "..................S0S2S5S5S2S0G6S1A3A4A3S1G5S1S2S4S4S2S4H1S0......S0................S0S4S4S4K5S0........",
    "..................S0S5S5S5S3S0G6S1A4A4S1S1G5H1S2S4S4S4S3S2S2S0....................S0S3S4S4S4K5S0........",
    "..................S0S5S5S3S3S0G6S1S1A4S1S1G5S1S1S2S4S4S4S2S2S4S0S0................S0S4S4S4S2K5S0........",
    "..................S0S3S3S3S1S0G6S1S1S1S1S1G5S1H3H1S2S2S4S4S4H1S4S4S0S0..........S0S4S4S4S4S3K5S0........",
    "....................S0S3S3S1S0G6S1S1S1S1S1G5S1H3H4S1S2S4S4S4S1S4S4S4S4S0S0S0S0S0S4S4S4S3S2H5S0..........",
    "....................S0S3S3S3S0G6S1S1S1S1S1G4S1H4H4S1S1S4S4S1G7S1S4S4S4S4S4S4S4S4S4S4S4S2K5H5S0..........",
    "......................S0S3S3S0G6S1S1G6S1S1G4S1H4S6H4S1S1S1G7G7S1S2S4S4S4S4S4S4S4S4S2S2S2K5S0............",
    "....................S0S1S1H1S0G5S1G6A4G5S1G4S1S1S6H4S1G6G7G7S1H1S2S3S4S4S4S4S4S4S3S2S2K5K5S0............",
    "....................S0G7G7G6S0G5G6G1A3G1G5G4S1S0H4H4H4S1K1H1K1H1S1S2S2S4S4S4S4S2S2S2H5H5S0..............",
    "......................S0H1H1S0G5G1G6G1G5G1G4S0..S0H4H4S1S1K1G4H1S1H4H4S2S2S3S2S2H5H5H5H4S0..............",
    "......................S0G5H1K1S0G6G6G6G5G5S0S0....S0S0H4S1K1G4H1S1H4H4H4H4H5H5H5H5K5H5S0................",
    "......................S0G5H1S1S0S0S0S0S0S0............S0S0S1H1G4H1S1H4H4H4H5H5H5H5S0S0..................",
    "......................S0G5H1S0............................S0H1G4H1S1S0S0S0S0S0S0S0......................",
    "....................S0G7G7H1S0............................S0S1G5G5S0....................................",
    "....................S0S1S1G7G6S0..........................S0G6G7G7G6S0..................................",
    "....................S0S5S5S1G6S0..........................S0S1H1H1S1S0..................................",
    "..................S0S5S5S5S3S0............................S0S1S5S5S0....................................",
    "................S0S5S5S2S5S0..............................S0S1S5S5S5S0..................................",
    "..............S0S4S5S1S5S5S0..............................S0S5S1S5S1S5S0................................",
    "............S0S5S4S1S0S5S1S0............................S0S5S0S0S3S0S5S0................................",
    "............S0..S0S0..S0S0..............................S0S0....S0..S0S0................................",
]

BASE_PARTS = [
    ".................HHHHH..............................",
    ".............HHHHHHHHHHHH...........................",
    "...........HHHHHHHHHHHHHHHH.........................",
    "..........HHHHHHHHHHHHHHHHHHHH......................",
    ".........HHHHHHHHHHHHHHHHHHHHHHH....................",
    "........HHHHHHHHHHHHHHHHHHHHHHHHH...................",
    "........HHHHHHHHHHHHHHHHHHHHHHHHHH..................",
    ".........HHHHHHHHHHHHHHHHHHHHHHHHH..................",
    "..........HHHHHHHHHHHHHHHHHHHHHHHHH.................",
    "..............HHHHHHHHHHHHHHHHHHHHH.................",
    "..............HHHHHHHHHHHHHHHHHHHHH.................",
    "...............HHHHHHHHHHHHHHHHHHHH.................",
    "...............HHHHHHHHHHHHHHHHHHH..................",
    "...............HHHHHHHHHHHHHHHHHHH..................",
    "..............HHHHHHHHHHHHHHHHHHH...................",
    "..............HHHHHHHHHHHHHHHHHH....................",
    ".............uHHHHHHHHUUUUUHHH......................",
    "............uuTTTTTTTTUUUUUUU.......................",
    "...........uuuTTTTTTTTTTUUUUU.......................",
    "...........uuuTTTTTTTTTUUUUUU.......................",
    "............uuTTTTTTTTTTUUUUUU......................",
    "...........uuuTTTTTTTTTTUUUUUU......................",
    "...........uuuTTTTTTTTTUUUUUUUU.............WWWW....",
    "...........uuuTTTTTTTTTTTUUUUUUUU..........WWWWWWW..",
    "..........uuuuuTTTTTTTTT...UUUUUUU........WWWWWWWWW.",
    "..........uuuuuTTTTTTTT.....UUUUUUU......WWWWWWWWWWW",
    "........fffffffTTTTTTTT.....FFFFFFF......WWWWW...WWW",
    ".......fffffffTTTTTTTT.......FFFFFFF....WWWWW.....WW",
    "......fffffff..TTTTTTTT......FFFFFFF...WWWWW........",
    "......fffffff..TTTTTTTT......FFFFFF....WWWWW........",
    "......ffffff..TTTTTTTT........FFFFFF...WWWWW........",
    ".....ffffff...TTTTTTTTTT........FFFF...WWWWWW.......",
    "....ffffff...TTTTTTTTTTTT.......FFFFF..WWWWWW.......",
    "...ffffff....PPPPPPPPPPPP.....FFFFFFF...WWWWWW......",
    "..nnnnnn....PPPPPPPPPPPPPP...NNNNNNNN....WWWWWW.....",
    ".nnnnnnnn..PPPPBBBBBBBPPPPP.NNNNNNNN.....WWWWWW.....",
    ".nnnnnnnn..PPPPBBBBBBBPPPPP.NNN.NNNNN.....WWWWW.....",
    "nnnnn.nn..PPPPBBBBBBBBPPLLLL.NN..NNN......WWWWWW....",
    "nnnnnn....PPPPBBBBBBBBPPPLLL.....NNN......WWWWWW....",
    ".nn.nn....llllBBBBBBBBLLLLLLL...NNN.......WWWWWW....",
    ".........lllllBBBBBBBBLLLLLLLL...N........WWWWWW....",
    ".........lllllBBBBBBBBLLLLLLLLL..........WWWWWWW....",
    ".........lllllBBBBBBBBLLLLLLLLLLL........WWWWWWW....",
    ".........lllllBBBBBBBBLLLLLLLLLLLLL.....WWWWWWWW....",
    "..........llllBBBBBBBBLLLLLLLLLWWWWWWWWWWWWWWWW.....",
    "..........llllBBBBBBBBLLLLLLLLLWWWWWWWWWWWWWWWW.....",
    "...........lllBBBBBBBBLLLLLSSSSWWWWWWWWWWWWWWW......",
    "..........llllBBBBBBBBLLLLLSSSSWWWWWWWWWWWWWWW......",
    "..........ssssBBBBBBBBLLLLLSSSSSWWWWWWWWWWWWW.......",
    "...........sssBBBBBBBBL.LLLSSSSSSWWWWWWWWWWWW.......",
    "...........sssBBBBBBBBL..LLSSSSSSWWWWWWWWWWW........",
    "...........sssBBBBBBB......SSSSSSWWWWWWWWWW.........",
    "...........ssss..............SSSWWWWWWWWW...........",
    "..........sssss..............SSSSS..................",
    "..........ssssss.............SSSSSS.................",
    "..........mmmmmm.............MMMMMM.................",
    ".........mmmmmm..............MMMMM..................",
    "........mmmmmm...............MMMMMM.................",
    ".......mmmmmmm...............MMMMMMM................",
    "......mmmmmmmm..............MMMMMMMM................",
    "......m.mm.mm...............MM..M.MM................",
]

CODE_TO_PART = {
    "H": "HeadHood", "T": "Torso", "P": "Pelvis", "B": "Tabard",
    "U": "NearUpper", "F": "NearFore", "N": "NearHand",
    "u": "FarUpper", "f": "FarFore", "n": "FarHand",
    "L": "NearThigh", "S": "NearShin", "M": "NearFoot",
    "l": "FarThigh", "s": "FarShin", "m": "FarFoot",
    "W": "Tail",
}

TOKEN_TABLE = {}
for _rn, _ch in (("nagascale", "S"), ("hide", "H"), ("oak", "K"), ("gilt", "G"), ("ivory", "I")):
    for _idx, _col in enumerate(RAMP[_rn]):
        TOKEN_TABLE[_ch + str(_idx)] = ("rgb", _col)
for _lv in (2, 3, 4):
    TOKEN_TABLE["A" + str(_lv)] = ("accent", _lv)


def lerp(a, b, t):
    return a + (b - a) * t


def disc(cx, cy, r, tok_val):
    out = {}
    r2 = r * r
    lim = int(math.ceil(r))
    ix, iy = int(round(cx)), int(round(cy))
    for dy in range(-lim, lim + 1):
        for dx in range(-lim, lim + 1):
            if dx * dx + dy * dy <= r2:
                out[(ix + dx, iy + dy)] = tok_val
    return out


def decode_base():
    parts = {name: {} for name in CODE_TO_PART.values()}
    for y in range(BASE_H):
        trow = BASE_TOKENS[y]
        prow = BASE_PARTS[y]
        for x in range(BASE_W):
            tk = trow[2 * x:2 * x + 2]
            pc = prow[x]
            if tk != ".." and pc != ".":
                parts[CODE_TO_PART[pc]][(x, y)] = TOKEN_TABLE[tk]
    return parts


def prepare_interior(pmap, extra_fills=None):
    """Strip outer SC[0] silhouette outline while preserving 1 px claw/toe tips and merging hidden joint overlap fills."""
    interior = {q: t for q, t in pmap.items() if t != ("rgb", SC[0])}
    for q in pmap:
        if q not in interior and not any((q[0] + dx, q[1] + dy) in interior for dx, dy in N4):
            orth = [(q[0] + dx, q[1] + dy) for dx, dy in N4 if (q[0] + dx, q[1] + dy) in pmap]
            touch = [r for r in orth if any((r[0] + dx, r[1] + dy) in interior for dx, dy in N4)]
            if len(touch) == 1 and len(orth) == 1:
                interior[touch[0]] = ("rgb", SC[2])
    if extra_fills:
        for q, t in extra_fills.items():
            if q not in interior:
                interior[q] = t
    return interior


def scale3x(pmap):
    """EPX / Scale3x edge-preserving pixel-art upscaler (zero blended RGB values; exact original at every 3x3 centre)."""
    out = {}
    for (x, y), E in pmap.items():
        A = pmap.get((x - 1, y - 1))
        B = pmap.get((x, y - 1))
        C = pmap.get((x + 1, y - 1))
        D = pmap.get((x - 1, y))
        F = pmap.get((x + 1, y))
        G_ = pmap.get((x - 1, y + 1))
        H_ = pmap.get((x, y + 1))
        I = pmap.get((x + 1, y + 1))

        if B != H_ and D != F:
            E0 = D if D == B and D is not None else E
            E1 = B if ((D == B and D is not None and E != C) or (B == F and B is not None and E != A)) else E
            E2 = F if B == F and B is not None else E
            E3 = D if ((D == B and D is not None and E != G_) or (D == H_ and D is not None and E != A)) else E
            E4 = E
            E5 = F if ((B == F and B is not None and E != I) or (H_ == F and H_ is not None and E != C)) else E
            E6 = D if D == H_ and D is not None else E
            E7 = H_ if ((D == H_ and D is not None and E != I) or (H_ == F and H_ is not None and E != G_)) else E
            E8 = F if H_ == F and H_ is not None else E
        else:
            E0 = E1 = E2 = E3 = E4 = E5 = E6 = E7 = E8 = E

        bx, by = 3 * x, 3 * y
        out[(bx, by)] = E0
        out[(bx + 1, by)] = E1
        out[(bx + 2, by)] = E2
        out[(bx, by + 1)] = E3
        out[(bx + 1, by + 1)] = E4
        out[(bx + 2, by + 1)] = E5
        out[(bx, by + 2)] = E6
        out[(bx + 1, by + 2)] = E7
        out[(bx + 2, by + 2)] = E8
    return out


class PartSprite:
    def __init__(self, pmap, extra_fills=None, raw_interior=False):
        self.interior = dict(pmap) if raw_interior else prepare_interior(pmap, extra_fills)
        self.s3 = scale3x(self.interior)
        xs = [q[0] for q in self.interior]
        ys = [q[1] for q in self.interior]
        self.bbox = (min(xs) - 1, min(ys) - 1, max(xs) + 1, max(ys) + 1)

    def sample_affine(self, pivot_src, pivot_dst, angle_rad=0.0):
        c, s = math.cos(angle_rad), math.sin(angle_rad)
        sx0, sy0 = pivot_src
        dx0, dy0 = pivot_dst
        x0, y0, x1, y1 = self.bbox
        txs, tys = [], []
        for cx, cy in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
            ux, uy = cx - sx0, cy - sy0
            txs.append(dx0 + ux * c - uy * s)
            tys.append(dy0 + ux * s + uy * c)
        ix0, ix1 = int(math.floor(min(txs))) - 2, int(math.ceil(max(txs))) + 2
        iy0, iy1 = int(math.floor(min(tys))) - 2, int(math.ceil(max(tys))) + 2
        out = {}
        s3 = self.s3
        for ty in range(iy0, iy1 + 1):
            for tx in range(ix0, ix1 + 1):
                vx = (tx + 0.5) - dx0
                vy = (ty + 0.5) - dy0
                lx = sx0 + vx * c + vy * s
                ly = sy0 - vx * s + vy * c
                tok = s3.get((int(math.floor(lx * 3.0)), int(math.floor(ly * 3.0))))
                if tok is not None:
                    out[(tx, ty)] = tok
        return out

    def sample_tail(self, root_src, root_dst, phase=0.0, amp=0.0, pitch_rad=0.0, stretch_x=1.0, flatten_y=1.0):
        """Smooth curvilinear warp of the S-curved whip tail anchored at root_src -> root_dst."""
        sx0, sy0 = root_src
        dx0, dy0 = root_dst
        c, s = math.cos(-pitch_rad), math.sin(-pitch_rad)
        x0, y0, x1, y1 = self.bbox
        ix0 = int(math.floor(dx0 - 4))
        ix1 = int(math.ceil(dx0 + (x1 - sx0) * max(1.0, stretch_x) + 10))
        iy0 = int(math.floor(dy0 - (sy0 - y0) - 12))
        iy1 = int(math.ceil(dy0 + (y1 - sy0) + 10))
        out = {}
        s3 = self.s3
        for ty in range(iy0, iy1 + 1):
            for tx in range(ix0, ix1 + 1):
                vx = (tx + 0.5) - dx0
                vy = (ty + 0.5) - dy0
                # Normalised arc distance from pelvis root so root (s_norm == 0) never detaches!
                dist = max(0.0, math.hypot(max(0.0, vx - 2.0), max(0.0, -vy + 3.0)) - 2.0)
                sn = min(1.35, dist / 25.0)
                if amp != 0.0 and sn > 0.0:
                    w = sn ** 1.35
                    vx -= amp * 0.75 * w * math.sin(phase - 3.0 * sn)
                    vy -= amp * 1.05 * w * math.cos(phase - 2.6 * sn)
                # Inverse rotate & stretch back into base tail coordinates
                rx = vx * c - vy * s
                ry = vx * s + vy * c
                if rx > 2.0:
                    rx = 2.0 + (rx - 2.0) / stretch_x
                if ry < 0.0:
                    ry = ry / flatten_y
                lx = sx0 + rx
                ly = sy0 + ry
                tok = s3.get((int(math.floor(lx * 3.0)), int(math.floor(ly * 3.0))))
                if tok is not None:
                    out[(tx, ty)] = tok
        return out


def outline_group(interior_map, outline_tok=("rgb", SC[0])):
    out = dict(interior_map)
    for (x, y) in list(interior_map.keys()):
        for dx, dy in N4:
            q = (x + dx, y + dy)
            if q not in out:
                out[q] = outline_tok
    return out


def build_head_variants(base_head, head_extra):
    """Build closed, flared-hood, and fanged-hiss cobra head sprites directly from the canonical HeadHood pixels."""
    closed_int = prepare_interior(base_head, head_extra)

    # Flared cobra hood (+1 px wider outer hood arch on x >= 24, y in 3..15)
    flared_int = {}
    for (x, y), tok in closed_int.items():
        flared_int[(x, y)] = tok
        if 3 <= y <= 15 and x >= 24:
            flared_int[(x + 1, y)] = tok

    # Hissing open-jaw fanged cobra head (built on flared hood): lower jaw hinges down 2 px, baring curved ivory fangs!
    hiss_int = {}
    jaw_pixels = {}
    for (x, y), tok in flared_int.items():
        if y >= 7 and x <= 14:
            jaw_pixels[(x, y)] = tok
        else:
            hiss_int[(x, y)] = tok
    # Shift lower tan jaw down +2 px (hinged at x = 14)
    for (x, y), tok in jaw_pixels.items():
        drop = 2 if x <= 12 else 1
        hiss_int[(x + 1 if x <= 11 else x, y + drop)] = tok
    # Dark mouth gape + gleaming curved ivory cobra fangs
    for mx in range(11, 15):
        for my in (7, 8):
            hiss_int.setdefault((mx, my), ("rgb", SC[1]))
    hiss_int[(10, 7)] = ("rgb", IV[5])
    hiss_int[(10, 8)] = ("rgb", IV[3])
    hiss_int[(12, 7)] = ("rgb", IV[4])

    return (
        PartSprite(closed_int, raw_interior=True),
        PartSprite(flared_int, raw_interior=True),
        PartSprite(hiss_int, raw_interior=True),
    )


def build_hand_variants(near_wrist=(33.0, 33.5), far_wrist=(5.5, 34.0)):
    """Bespoke 1x interior hand maps for spellcasting ('cast', open 3-clawed palm facing -x)
    and melee lunging ('slash', spread raking 3-clawed talons facing -x) matching the prompt model's mauve claws."""
    def make_cast(wx, wy):
        ix, iy = int(round(wx)), int(round(wy))
        m = {}
        # Palm hub
        for dx in range(-3, 2):
            for dy in range(-1, 2):
                m[(ix + dx, iy + dy)] = ("rgb", SC[4] if dy <= 0 else SC[3])
        # Upper raptorial claw arcing up-left
        for q, c in (((-2, -2), SC[5]), ((-3, -3), SC[5]), ((-4, -3), SC[4]), ((-5, -2), SC[3])):
            m[(ix + q[0], iy + q[1])] = ("rgb", c)
        # Middle claw reaching forward-left
        for q, c in (((-4, 0), SC[5]), ((-5, 0), SC[4]), ((-6, 1), SC[3])):
            m[(ix + q[0], iy + q[1])] = ("rgb", c)
        # Lower thumb claw curving down-left
        for q, c in (((-2, 2), SC[4]), ((-3, 3), SC[4]), ((-4, 3), SC[3])):
            m[(ix + q[0], iy + q[1])] = ("rgb", c)
        return PartSprite(m, raw_interior=True)

    def make_slash(wx, wy):
        ix, iy = int(round(wx)), int(round(wy))
        m = {}
        for dx in range(-3, 2):
            for dy in range(-1, 2):
                m[(ix + dx, iy + dy)] = ("rgb", SC[4] if dy <= 0 else SC[3])
        # Three fierce extended raking talons with ivory/scale razor tips
        for q, c in (((-3, -2), SC[5]), ((-4, -3), SC[5]), ((-5, -3), SC[4]), ((-6, -2), IV[4])):
            m[(ix + q[0], iy + q[1])] = ("rgb", c)
        for q, c in (((-4, 0), SC[5]), ((-5, 0), SC[5]), ((-6, 0), SC[4]), ((-7, 1), IV[4])):
            m[(ix + q[0], iy + q[1])] = ("rgb", c)
        for q, c in (((-3, 2), SC[4]), ((-4, 3), SC[4]), ((-5, 3), SC[3]), ((-6, 4), IV[3])):
            m[(ix + q[0], iy + q[1])] = ("rgb", c)
        return PartSprite(m, raw_interior=True)

    return {
        "near_cast": make_cast(*near_wrist),
        "near_slash": make_slash(*near_wrist),
        "far_cast": make_cast(*far_wrist),
        "far_slash": make_slash(*far_wrist),
    }


def build_rig_library():
    raw = decode_base()

    torso_extra = {}
    for yy in range(17, 23):
        for xx in range(20, 24):
            torso_extra[(xx, yy)] = ("rgb", SC[3] if xx < 22 else SC[2])
    for yy in range(32, 35):
        for xx in range(15, 22):
            torso_extra[(xx, yy)] = ("rgb", SC[2])

    head_extra = {}
    for yy in range(16, 18):
        for xx in range(15, 21):
            head_extra[(xx, yy)] = ("rgb", HI[4] if yy == 16 else HI[3])

    pelvis_extra = {}
    for yy in range(35, 39):
        for xx in range(15, 22):
            pelvis_extra[(xx, yy)] = ("rgb", SC[2])

    tail_extra = {}
    for xx in range(23, 34):
        y_top = 42 + max(0, (xx - 23) // 2)
        y_bot = min(50, y_top + 5)
        for yy in range(y_top, y_bot + 1):
            tail_extra[(xx, yy)] = ("rgb", HI[4] if yy >= y_bot - 1 and xx >= 27 else SC[3])

    far_upper_extra = {**{(xx, yy): ("rgb", SC[3]) for yy in range(18, 24) for xx in range(13, 16)},
                       **disc(11.5, 25.5, 1.2, ("rgb", SC[3]))}
    far_fore_extra = {**disc(11.5, 25.5, 1.2, ("rgb", SC[3])), **disc(5.5, 34.0, 1.1, ("rgb", SC[3]))}
    far_hand_extra = disc(5.5, 34.0, 1.1, ("rgb", SC[3]))

    near_upper_extra = disc(31.5, 26.0, 1.3, ("rgb", SC[3]))
    near_fore_extra = {**disc(31.5, 26.0, 1.3, ("rgb", SC[3])), **disc(33.0, 33.5, 1.2, ("rgb", SC[3]))}
    near_hand_extra = disc(33.0, 33.5, 1.2, ("rgb", SC[4]))

    far_thigh_extra = {**{(xx, yy): ("rgb", SC[3]) for yy in range(36, 42) for xx in range(12, 17)},
                       **disc(12.0, 47.5, 1.2, ("rgb", SC[3]))}
    far_shin_extra = {**disc(12.0, 47.5, 1.2, ("rgb", SC[3])), **disc(12.5, 54.5, 1.1, ("rgb", SC[3]))}
    far_foot_extra = disc(12.5, 54.5, 1.1, ("rgb", SC[4]))

    near_thigh_extra = {**{(xx, yy): ("rgb", SC[3]) for yy in range(36, 39) for xx in range(21, 25)},
                        **disc(26.8, 46.5, 1.3, ("rgb", SC[3]))}
    near_shin_extra = {**disc(26.8, 46.5, 1.3, ("rgb", SC[3])), **disc(30.5, 54.5, 1.2, ("rgb", SC[3]))}
    near_foot_extra = disc(30.5, 54.5, 1.2, ("rgb", SC[4]))

    head_closed, head_flare, head_hiss = build_head_variants(raw["HeadHood"], head_extra)
    hands = build_hand_variants()

    return {
        "HeadClosed": head_closed,
        "HeadFlare": head_flare,
        "HeadHiss": head_hiss,
        "Torso": PartSprite(raw["Torso"], torso_extra),
        "Pelvis": PartSprite(raw["Pelvis"], pelvis_extra),
        "Tabard": PartSprite(raw["Tabard"]),
        "NearUpper": PartSprite(raw["NearUpper"], near_upper_extra),
        "NearFore": PartSprite(raw["NearFore"], near_fore_extra),
        "NearHand": PartSprite(raw["NearHand"], near_hand_extra),
        "NearHandCast": hands["near_cast"],
        "NearHandSlash": hands["near_slash"],
        "FarUpper": PartSprite(raw["FarUpper"], far_upper_extra),
        "FarFore": PartSprite(raw["FarFore"], far_fore_extra),
        "FarHand": PartSprite(raw["FarHand"], far_hand_extra),
        "FarHandCast": hands["far_cast"],
        "FarHandSlash": hands["far_slash"],
        "NearThigh": PartSprite(raw["NearThigh"], near_thigh_extra),
        "NearShin": PartSprite(raw["NearShin"], near_shin_extra),
        "NearFoot": PartSprite(raw["NearFoot"], near_foot_extra),
        "FarThigh": PartSprite(raw["FarThigh"], far_thigh_extra),
        "FarShin": PartSprite(raw["FarShin"], far_shin_extra),
        "FarFoot": PartSprite(raw["FarFoot"], far_foot_extra),
        "Tail": PartSprite(raw["Tail"], tail_extra),
    }


LIB = build_rig_library()

# Rest-pose joint pivots in 52 x 61 base coordinates
HIP_REST = (19.0, 35.5)
WAIST_REST = (18.5, 32.5)
NECK_REST = (18.5, 16.0)
TABARD_REST = (18.0, 35.5)
TAIL_REST = (24.0, 43.0)
HEAD_PT_REST = (12.0, 6.0)

SH_N_REST, EL_N_REST, WR_N_REST = (25.0, 18.5), (31.5, 26.0), (33.0, 33.5)
SH_F_REST, EL_F_REST, WR_F_REST = (14.0, 19.5), (11.5, 25.5), (5.5, 34.0)
HP_N_REST, KN_N_REST, AK_N_REST = (24.0, 38.5), (26.8, 46.5), (30.5, 54.5)
HP_F_REST, KN_F_REST, AK_F_REST = (15.0, 38.5), (11.5, 47.0), (12.5, 54.5)


def rot_pt(pt, piv, rad):
    ux, uy = pt[0] - piv[0], pt[1] - piv[1]
    c, s = math.cos(rad), math.sin(rad)
    return (piv[0] + ux * c - uy * s, piv[1] + ux * s + uy * c)


def solve_ik(root, target, r0, r1, r2, bend_sign):
    """Exact 2-bone IK preserving the rest bone lengths (|r1-r0|, |r2-r1|) and returning
    (mid_joint, end_joint, rot_upper_rad, rot_lower_rad) relative to the rest bone angles."""
    u_rest = (r1[0] - r0[0], r1[1] - r0[1])
    l_rest = (r2[0] - r1[0], r2[1] - r1[1])
    la = math.hypot(*u_rest)
    lb = math.hypot(*l_rest)
    ang_u0 = math.atan2(u_rest[1], u_rest[0])
    ang_l0 = math.atan2(l_rest[1], l_rest[0])

    dx, dy = target[0] - root[0], target[1] - root[1]
    d = max(abs(la - lb) + 0.05, min(la + lb - 0.02, math.hypot(dx, dy)))
    a = math.atan2(dy, dx)
    cos_b = max(-1.0, min(1.0, (la * la + d * d - lb * lb) / (2.0 * la * d)))
    b = math.acos(cos_b) * bend_sign
    mid = (root[0] + math.cos(a + b) * la, root[1] + math.sin(a + b) * la)
    ux, uy = target[0] - mid[0], target[1] - mid[1]
    ul = math.hypot(ux, uy) or 1.0
    end = (mid[0] + ux / ul * min(lb, ul), mid[1] + uy / ul * min(lb, ul))

    ang_u = math.atan2(mid[1] - root[1], mid[0] - root[0]) - ang_u0
    ang_l = math.atan2(end[1] - mid[1], end[0] - mid[0]) - ang_l0
    return mid, end, ang_u, ang_l


class Pose:
    def __init__(self, **kw):
        self.hip_dx = 0.0
        self.hip_dy = 0.0
        self.pelvis_deg = 0.0
        self.torso_deg = 0.0      # negative leans upper body forward-left (-x)
        self.torso_dy = 0.0
        self.head_deg = 0.0       # negative pitches snout down-left; positive tilts up
        self.head_dx = 0.0
        self.head_dy = 0.0
        self.head_mode = "closed"  # 'closed' | 'flare' | 'hiss'
        self.tabard_deg = 0.0     # positive swings bottom of tabard forward-left (-x); negative trails back (+x)
        self.near_wrist = WR_N_REST
        self.far_wrist = WR_F_REST
        self.near_hand_mode = "idle"  # 'idle' | 'cast' | 'slash'
        self.far_hand_mode = "idle"
        self.near_hand_deg = None
        self.far_hand_deg = None
        self.near_ankle = AK_N_REST
        self.far_ankle = AK_F_REST
        self.near_foot_deg = 0.0
        self.far_foot_deg = 0.0
        self.tail_phase = 0.0
        self.tail_amp = 0.0
        self.tail_pitch_deg = 0.0
        self.tail_stretch = 1.0
        self.tail_flatten = 1.0
        self.magic = 0.0          # 0..1 Mage conjure spark aura at near hand
        self.slash_gleam = 0.0    # 0..1 Raider venom/amber claw glint
        for k, v in kw.items():
            setattr(self, k, v)


def clamp_above_floor(pmap, max_y=BASE_OY - 1):
    """Ensure zero pixels ever drop below y = 60 (ry = -1) so DepthLayers.GroundOverlap never crops anything."""
    ys = [y for (_, y) in pmap]
    if not ys or max(ys) <= max_y:
        return pmap
    # Shift only overhanging bottom rows cleanly onto max_y without squashing the whole body
    out = {}
    for (x, y), tok in pmap.items():
        ny = min(max_y, y)
        # Keep non-outline interior over outline if collision occurs at the sole row
        if (x, ny) not in out or out[(x, ny)] == ("rgb", SC[0]):
            out[(x, ny)] = tok
    # Ensure bottom-most row at max_y has clean dark sole outline where interior landed on max_y
    for (x, y), tok in list(out.items()):
        if y == max_y and tok != ("rgb", SC[0]):
            out[(x, y)] = ("rgb", SC[0])
            if (x, y - 1) not in out:
                out[(x, y - 1)] = tok
    return out


def add_cast_sparks(near_plane, glow_tokens, hx, hy, magic):
    """Crisp pixel-art jade lightning conjure sigil in the Mage's casting palm."""
    if magic <= 0.0:
        return
    cx, cy = int(round(hx)) - 3, int(round(hy))
    # Core spark
    glow_tokens[(cx, cy)] = ("accent", 4)
    near_plane[(cx, cy)] = ("accent", 4)
    if magic >= 0.35:
        for dx, dy, lv in ((-1, 0, 4), (1, 0, 3), (0, -1, 4), (0, 1, 3)):
            glow_tokens[(cx + dx, cy + dy)] = ("accent", lv)
            near_plane.setdefault((cx + dx, cy + dy), ("accent", lv))
    if magic >= 0.75:
        # Outer crackling storm ring & arcs
        ring = ((-2, -1, 3), (-2, 1, 3), (0, -2, 3), (0, 2, 3), (-3, 0, 4),
                (-3, -2, 2), (-3, 2, 2), (1, -2, 2), (1, 2, 2))
        for dx, dy, lv in ring:
            glow_tokens[(cx + dx, cy + dy)] = ("accent", lv)
            if abs(dx) + abs(dy) <= 3:
                near_plane.setdefault((cx + dx, cy + dy), ("accent", lv))


def add_slash_gleam(near_plane, glow_tokens, hx, hy, strength):
    """Fierce amber/venom talon gleam on the Raider's raking strike frames."""
    if strength <= 0.0:
        return
    cx, cy = int(round(hx)) - 5, int(round(hy))
    pts = [(cx, cy, 4), (cx - 1, cy + 1, 4), (cx + 1, cy - 2, 3), (cx, cy + 3, 3)]
    if strength >= 0.9:
        pts += [(cx - 2, cy + 2, 4), (cx, cy - 3, 4), (cx - 1, cy + 4, 2)]
    for x, y, lv in pts:
        glow_tokens[(x, y)] = ("accent", lv)
        near_plane[(x, y)] = ("accent", lv)


def render_pose(p, variant):
    pelv_rad = math.radians(p.pelvis_deg)
    torso_rad = math.radians(p.torso_deg)
    head_rad = torso_rad + math.radians(p.head_deg)
    tab_rad = pelv_rad + math.radians(p.tabard_deg)

    hip_pos = (HIP_REST[0] + p.hip_dx, HIP_REST[1] + p.hip_dy)
    waist_base = rot_pt(WAIST_REST, HIP_REST, pelv_rad)
    waist_pos = (waist_base[0] + p.hip_dx, waist_base[1] + p.hip_dy + p.torso_dy)

    def torso_xf(pt):
        r = rot_pt(pt, WAIST_REST, torso_rad)
        return (r[0] + (waist_pos[0] - WAIST_REST[0]), r[1] + (waist_pos[1] - WAIST_REST[1]))

    def pelv_xf(pt):
        r = rot_pt(pt, HIP_REST, pelv_rad)
        return (r[0] + p.hip_dx, r[1] + p.hip_dy)

    neck_pos = torso_xf(NECK_REST)
    neck_pos = (neck_pos[0] + p.head_dx, neck_pos[1] + p.head_dy)
    tab_pos = pelv_xf(TABARD_REST)
    tail_pos = pelv_xf(TAIL_REST)

    sh_n = torso_xf(SH_N_REST)
    sh_f = torso_xf(SH_F_REST)
    hp_n = pelv_xf(HP_N_REST)
    hp_f = pelv_xf(HP_F_REST)

    # Solve 2-bone IK for all 4 limbs (arms bend elbow down/back: bend_sign = -1; knees bend forward-left: bend_sign = +1 / -1)
    # Wait: verify bend_sign from rest vectors!
    # For NearArm: u=(6.5, 7.5) [49 deg], end=(8.0, 15.0) [62 deg] -> upper angle 49 < chord 62 -> b = 49 - 62 < 0 -> bend_sign = -1!
    # For FarArm: u=(-2.5, 6.0) [112.6 deg], chord=(-8.5, 14.5) [120.4 deg] -> 112.6 - 120.4 < 0 -> bend_sign = -1!
    # For NearLeg: u=(2.8, 8.0) [70.7 deg], chord=(6.5, 16.0) [67.9 deg] -> 70.7 - 67.9 > 0 ->Wait: in +y down, 70.7 deg is FURTHER clockwise (more +y/-x)! So b > 0 -> bend_sign = +1!
    # For FarLeg: u=(-3.5, 8.5) [112.4 deg], chord=(-2.5, 16.0) [98.9 deg] -> 112.4 - 98.9 = +13.5 deg > 0 -> bend_sign = +1!
    el_n, wr_n, ang_nu, ang_nf = solve_ik(sh_n, p.near_wrist, SH_N_REST, EL_N_REST, WR_N_REST, -1.0)
    el_f, wr_f, ang_fu, ang_ff = solve_ik(sh_f, p.far_wrist, SH_F_REST, EL_F_REST, WR_F_REST, -1.0)
    kn_n, ak_n, ang_nt, ang_ns = solve_ik(hp_n, p.near_ankle, HP_N_REST, KN_N_REST, AK_N_REST, +1.0)
    kn_f, ak_f, ang_ft, ang_fs = solve_ik(hp_f, p.far_ankle, HP_F_REST, KN_F_REST, AK_F_REST, +1.0)

    nh_rad = math.radians(p.near_hand_deg) if p.near_hand_deg is not None else (ang_nf * 0.65)
    fh_rad = math.radians(p.far_hand_deg) if p.far_hand_deg is not None else (ang_ff * 0.65)
    nf_rad = math.radians(p.near_foot_deg)
    ff_rad = math.radians(p.far_foot_deg)

    # --- FAR PLANE (FarArm -> FarLeg -> Tail) ---
    far_arm = {}
    far_arm.update(LIB["FarUpper"].sample_affine(SH_F_REST, sh_f, ang_fu))
    far_arm.update(LIB["FarFore"].sample_affine(EL_F_REST, el_f, ang_ff))
    fh_sprite = LIB["FarHandCast"] if p.far_hand_mode == "cast" else (
        LIB["FarHandSlash"] if p.far_hand_mode == "slash" else LIB["FarHand"])
    far_arm.update(fh_sprite.sample_affine(WR_F_REST, wr_f, fh_rad if p.far_hand_mode == "idle" else 0.0))

    far_leg = {}
    far_leg.update(LIB["FarThigh"].sample_affine(HP_F_REST, hp_f, ang_ft))
    far_leg.update(LIB["FarShin"].sample_affine(KN_F_REST, kn_f, ang_fs))
    far_leg.update(LIB["FarFoot"].sample_affine(AK_F_REST, ak_f, ff_rad))
    far_leg = clamp_above_floor(outline_group(far_leg))

    tail_int = LIB["Tail"].sample_tail(
        TAIL_REST, tail_pos,
        phase=p.tail_phase, amp=p.tail_amp,
        pitch_rad=math.radians(p.tail_pitch_deg),
        stretch_x=p.tail_stretch, flatten_y=p.tail_flatten,
    )
    tail_grp = clamp_above_floor(outline_group(tail_int))

    far_plane = {}
    far_plane.update(outline_group(far_arm))
    far_plane.update(far_leg)
    far_plane.update(tail_grp)

    # --- MID PLANE (NearLeg -> Pelvis+Torso+HeadHood -> Tabard) ---
    near_leg = {}
    near_leg.update(LIB["NearThigh"].sample_affine(HP_N_REST, hp_n, ang_nt))
    near_leg.update(LIB["NearShin"].sample_affine(KN_N_REST, kn_n, ang_ns))
    near_leg.update(LIB["NearFoot"].sample_affine(AK_N_REST, ak_n, nf_rad))
    near_leg = clamp_above_floor(outline_group(near_leg))

    head_sprite = LIB["HeadHiss"] if p.head_mode == "hiss" else (
        LIB["HeadFlare"] if p.head_mode == "flare" else LIB["HeadClosed"])
    head_samp = head_sprite.sample_affine(NECK_REST, neck_pos, head_rad)
    torso_samp = LIB["Torso"].sample_affine(WAIST_REST, waist_pos, torso_rad)
    pelv_samp = LIB["Pelvis"].sample_affine(HIP_REST, hip_pos, pelv_rad)

    upper_body = {}
    upper_body.update(pelv_samp)
    upper_body.update(head_samp)
    upper_body.update(torso_samp)
    for q, tok in head_samp.items():
        if q[0] >= neck_pos[0] + 3.0 or q[1] <= neck_pos[1] - 0.5:
            upper_body[q] = tok

    tab_grp = clamp_above_floor(outline_group(LIB["Tabard"].sample_affine(TABARD_REST, tab_pos, tab_rad)))

    mid_plane = {}
    mid_plane.update(near_leg)
    mid_plane.update(outline_group(upper_body))
    mid_plane.update(tab_grp)

    # --- NEAR PLANE (NearArm + optional spell/strike effects) ---
    near_arm = {}
    near_arm.update(LIB["NearUpper"].sample_affine(SH_N_REST, sh_n, ang_nu))
    near_arm.update(LIB["NearFore"].sample_affine(EL_N_REST, el_n, ang_nf))
    nh_sprite = LIB["NearHandCast"] if p.near_hand_mode == "cast" else (
        LIB["NearHandSlash"] if p.near_hand_mode == "slash" else LIB["NearHand"])
    near_arm.update(nh_sprite.sample_affine(WR_N_REST, wr_n, nh_rad if p.near_hand_mode == "idle" else 0.0))
    near_plane = clamp_above_floor(outline_group(near_arm))

    glow_extra = {}
    if variant == "mage" and p.magic > 0.0:
        add_cast_sparks(near_plane, glow_extra, wr_n[0], wr_n[1], p.magic)
    elif variant == "raider" and p.slash_gleam > 0.0:
        add_slash_gleam(near_plane, glow_extra, wr_n[0], wr_n[1], p.slash_gleam)

    # Convert from base space (x, y) -> rig space (rx = x - BASE_OX, ry = y - BASE_OY) and resolve variant colours
    def materialize_plane(pmap):
        rgb_out, glow_out = {}, {}
        for (x, y), (kind, val) in pmap.items():
            rq = (x - BASE_OX, y - BASE_OY)
            if kind == "accent":
                c = JD[val] if variant == "mage" else (EM[3] if val >= 4 else (EM[2] if val == 3 else EM[1]))
                rgb_out[rq] = c
                glow_out[rq] = c
            else:
                rgb_out[rq] = val
        return rgb_out, glow_out

    far_rgb, far_glow = materialize_plane(far_plane)
    mid_rgb, mid_glow = materialize_plane(mid_plane)
    near_rgb, near_glow = materialize_plane(near_plane)
    _, extra_glow = materialize_plane(glow_extra)

    # Respect occlusion across planes for glow: a far-plane glow covered by mid/near doesn't shine through solid body
    glow = {}
    for q, c in far_glow.items():
        if q not in mid_rgb and q not in near_rgb:
            glow[q] = c
    for q, c in mid_glow.items():
        if q not in near_rgb:
            glow[q] = c
    glow.update(near_glow)
    glow.update(extra_glow)

    head_pt = rot_pt(HEAD_PT_REST, NECK_REST, head_rad)
    head_world = (head_pt[0] + (neck_pos[0] - NECK_REST[0]) - BASE_OX,
                  head_pt[1] + (neck_pos[1] - NECK_REST[1]) - BASE_OY)
    hand_off = -4.0 if p.near_hand_mode in ("cast", "slash") else -1.5
    hand_world = (wr_n[0] + hand_off - BASE_OX, wr_n[1] - BASE_OY)

    info = {"near_hand": hand_world, "head": head_world}
    return {"far": far_rgb, "mid": mid_rgb, "near": near_rgb}, glow, info


# --- Animation Poses (18 frames) -------------------------------------------------------------------------------------
def idle_pose(i):
    """4-frame breathing & hood-flare idle; body shifts hold 2 frames (1,2 up; 0,3 rest) so flicker is 0.00%."""
    up = i in (1, 2)
    ph = i * (math.tau / IDLE_FRAMES)
    return Pose(
        torso_dy=-1.0 if up else 0.0,
        head_dy=-0.2 if up else 0.0,
        head_mode="flare" if i in (1, 2) else "closed",
        near_wrist=(WR_N_REST[0], WR_N_REST[1] + (-1.0 if up else 0.0)),
        far_wrist=(WR_F_REST[0], WR_F_REST[1] + (-1.0 if up else 0.0)),
        tail_phase=ph,
        tail_amp=1.1,
    )


def walk_pose(i):
    """8-frame grounded 3/4 warrior stride (WalkStep = 6 game px = 3 art px per frame).
    Each leg strides 12 art px (+3 art px/frame while planted) around its own 3/4 hip socket so both legs stay
    muscular, untangled and locked to the floor without moonwalking."""
    far_stance = (9.5, 12.5, 15.5, 18.5)
    far_swing = (20.5, 17.0, 13.0, 10.0)
    near_stance = (19.5, 22.5, 25.5, 28.5)
    near_swing = (30.5, 27.5, 23.5, 20.5)
    swing_lift = (-1.5, -4.5, -4.5, -2.0)
    swing_toe = (8.0, 15.0, 10.0, -5.0)
    bobs = (1.0, 1.5, -0.5, -1.0)

    half = i % 4
    bob = bobs[half]
    if i < 4:
        fa_x, fa_y, ff_deg = far_stance[half], 54.5, 0.0
        na_x, na_y, nf_deg = near_swing[half], 54.5 + swing_lift[half], swing_toe[half]
    else:
        na_x, na_y, nf_deg = near_stance[half], 54.5, 0.0
        fa_x, fa_y, ff_deg = far_swing[half], 54.5 + swing_lift[half], swing_toe[half]

    swing_s = math.cos(i * math.tau / WALK_FRAMES)
    nw_x = lerp(33.5, 23.5, 0.5 + 0.5 * swing_s)
    nw_y = lerp(33.5, 31.0, 0.5 + 0.5 * swing_s) + bob * 0.5
    fw_x = lerp(4.5, 12.5, 0.5 + 0.5 * swing_s)
    fw_y = lerp(33.5, 34.5, 0.5 + 0.5 * swing_s) + bob * 0.5

    return Pose(
        hip_dy=bob,
        torso_deg=-3.5,
        head_deg=2.5,
        head_mode="flare" if half in (1, 2) else "closed",
        tabard_deg=-3.5 + 3.0 * math.sin(i * math.tau / WALK_FRAMES),
        near_ankle=(na_x, na_y),
        far_ankle=(fa_x, fa_y),
        near_foot_deg=nf_deg,
        far_foot_deg=ff_deg,
        near_wrist=(nw_x, nw_y),
        far_wrist=(fw_x, fw_y),
        tail_phase=i * (math.tau / WALK_FRAMES),
        tail_amp=1.7,
    )


def mage_action_pose(i):
    """6-frame Naga Mage conjuration (CastTicks = 36, ConjureTick = 15 -> frame Action + 2):
    0 gather -> 1 raise & flare -> 2 thrust conjure palm + fanged hiss -> 3 channel hold -> 4 release -> 5 recover."""
    table = [
        # 0: Draw arcane energy inward
        Pose(hip_dy=0.5, torso_deg=3.0, head_deg=-2.0, head_mode="flare", tabard_deg=2.0,
             near_wrist=(29.0, 28.0), far_wrist=(8.0, 29.0),
             tail_phase=0.6, tail_amp=1.4, tail_pitch_deg=4.0, magic=0.35),
        # 1: Raise claws to chest, flare hood wide
        Pose(hip_dy=0.0, torso_deg=5.0, head_deg=3.0, head_mode="flare", tabard_deg=3.5,
             near_wrist=(21.0, 23.5), far_wrist=(6.5, 24.5), near_hand_mode="cast", far_hand_mode="cast",
             tail_phase=1.3, tail_amp=1.6, tail_pitch_deg=8.0, magic=0.65),
        # 2: CONJURE THRUST (Action + 2, ConjureTick = 15 -> CastHandX, CastHandY)!
        Pose(hip_dx=-1.5, hip_dy=0.5, torso_deg=-8.0, head_deg=4.0, head_mode="hiss", tabard_deg=-6.0,
             near_wrist=(8.5, 21.5), far_wrist=(4.5, 25.5), near_hand_mode="cast", far_hand_mode="cast",
             near_ankle=(31.0, 54.5), far_ankle=(11.5, 54.5),
             tail_phase=2.1, tail_amp=1.8, tail_pitch_deg=11.0, magic=1.0),
        # 3: Channel hold
        Pose(hip_dx=-1.5, hip_dy=0.5, torso_deg=-7.0, head_deg=3.0, head_mode="hiss", tabard_deg=-5.0,
             near_wrist=(9.0, 21.0), far_wrist=(5.0, 25.0), near_hand_mode="cast", far_hand_mode="cast",
             near_ankle=(31.0, 54.5), far_ankle=(11.5, 54.5),
             tail_phase=2.8, tail_amp=1.6, tail_pitch_deg=9.0, magic=0.85),
        # 4: Release follow-through
        Pose(hip_dx=-0.5, hip_dy=0.0, torso_deg=-3.0, head_deg=1.0, head_mode="flare", tabard_deg=-2.5,
             near_wrist=(17.5, 26.0), far_wrist=(5.0, 29.5), near_hand_mode="idle",
             tail_phase=3.5, tail_amp=1.3, tail_pitch_deg=4.0, magic=0.35),
        # 5: Smooth recovery to neutral
        Pose(hip_dy=0.0, torso_deg=-1.0, head_mode="closed", tabard_deg=-1.0,
             near_wrist=(27.5, 31.0), far_wrist=(5.5, 32.5),
             tail_phase=4.2, tail_amp=1.1, tail_pitch_deg=1.5, magic=0.0),
    ]
    return table[i]


def raider_action_pose(i):
    """6-frame Naga Raider lunge:
    0-1 Windup (crouch -> deep fanged hiss coil), 2 Leap rising, 3 Leap raking strike (StrikeX, StrikeY),
    4-5 Recover (landing skid -> rise to stance)."""
    table = [
        # 0: Windup crouch
        Pose(hip_dx=1.5, hip_dy=3.0, torso_deg=-10.0, head_deg=8.0, head_mode="flare", tabard_deg=-4.0,
             near_wrist=(33.5, 30.5), far_wrist=(10.0, 31.5),
             near_ankle=(31.0, 54.5), far_ankle=(13.5, 54.5),
             tail_phase=0.8, tail_amp=1.2, tail_pitch_deg=8.0, tail_stretch=0.92),
        # 1: Deep coil + venomous cobra hiss
        Pose(hip_dx=3.0, hip_dy=5.0, torso_deg=-16.0, head_deg=13.0, head_mode="hiss", tabard_deg=-7.0,
             near_wrist=(34.5, 27.5), far_wrist=(12.5, 29.0), near_hand_mode="slash", far_hand_mode="slash",
             near_ankle=(31.5, 54.5), far_ankle=(14.5, 54.5),
             tail_phase=1.5, tail_amp=1.4, tail_pitch_deg=14.0, tail_stretch=0.86, slash_gleam=0.45),
        # 2: Rising airborne pounce (velocity.Y < 0)
        Pose(hip_dx=-2.5, hip_dy=-3.5, pelvis_deg=-8.0, torso_deg=-22.0, head_deg=14.0, head_mode="hiss", tabard_deg=-16.0,
             near_wrist=(5.5, 23.0), far_wrist=(2.0, 20.5), near_hand_mode="slash", far_hand_mode="slash",
             near_ankle=(33.0, 51.5), far_ankle=(22.0, 50.5), near_foot_deg=18.0, far_foot_deg=16.0,
             tail_phase=2.4, tail_amp=0.8, tail_pitch_deg=-10.0, tail_stretch=1.08, tail_flatten=0.82, slash_gleam=0.85),
        # 3: Descending double-claw raking strike (Action + 3 -> StrikeX, StrikeY; velocity.Y >= 0)
        Pose(hip_dx=-3.5, hip_dy=-1.5, pelvis_deg=-5.0, torso_deg=-25.0, head_deg=12.0, head_mode="hiss", tabard_deg=-14.0,
             near_wrist=(3.5, 28.5), far_wrist=(1.5, 25.0), near_hand_mode="slash", far_hand_mode="slash",
             near_ankle=(27.5, 51.5), far_ankle=(11.0, 51.0), near_foot_deg=10.0, far_foot_deg=-8.0,
             tail_phase=3.1, tail_amp=1.0, tail_pitch_deg=-6.0, tail_stretch=1.06, tail_flatten=0.86, slash_gleam=1.0),
        # 4: Landing skid impact (grounded, knees absorbing skid)
        Pose(hip_dx=-1.5, hip_dy=4.0, torso_deg=-14.0, head_deg=8.0, head_mode="flare", tabard_deg=8.0,
             near_wrist=(23.0, 35.0), far_wrist=(5.0, 34.5),
             near_ankle=(31.0, 54.5), far_ankle=(10.5, 54.5),
             tail_phase=3.9, tail_amp=1.5, tail_pitch_deg=10.0),
        # 5: Recovery rise back toward neutral stance
        Pose(hip_dx=-0.5, hip_dy=1.5, torso_deg=-5.0, head_deg=3.0, head_mode="closed", tabard_deg=3.0,
             near_wrist=(29.5, 34.0), far_wrist=(5.5, 34.0),
             near_ankle=(30.5, 54.5), far_ankle=(12.0, 54.5),
             tail_phase=4.6, tail_amp=1.1, tail_pitch_deg=4.0),
    ]
    return table[i]


def pose_of(frame, variant):
    if frame < WALK:
        return idle_pose(frame - IDLE)
    if frame < ACTION:
        return walk_pose(frame - WALK)
    return mage_action_pose(frame - ACTION) if variant == "mage" else raider_action_pose(frame - ACTION)


def render_all(variant):
    return [render_pose(pose_of(k, variant), variant) for k in range(FRAMES)]


def composite_visible(planes, glow):
    c = {}
    for pl in ("far", "mid", "near"):
        c.update(planes[pl])
    c.update(glow)
    return c


def deflicker_plane(frames, plane_key, start, count, loop):
    """Eliminate single-frame interior non-motion colour flashes on a single plane (matching check_flicker.py's exact rule)
    without ever touching silhouette boundaries or moving limbs."""
    if count < 3:
        return 0
    near9 = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
    orth5 = ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))
    fixed = 0
    for _ in range(3):
        seq = [frames[start + i][1] if plane_key == "glow" else frames[start + i][0][plane_key] for i in range(count)]
        rng = range(count) if loop else range(1, count - 1)
        for i in rng:
            prv = seq[(i - 1) % count]
            cur = seq[i]
            nxt = seq[(i + 1) % count]
            flashes = []
            for (x, y), cb in cur.items():
                # Must be interior (opaque with all 4 orthogonal neighbours opaque) in all three frames
                if not all((x + dx, y + dy) in m for m in (prv, cur, nxt) for dx, dy in orth5):
                    continue
                ca, cc = prv[(x, y)], nxt[(x, y)]
                if ca != cc or cb == ca:
                    continue
                # Check if cb came from motion in the 3x3 neighbourhood of prv or nxt
                if any(m.get((x + dx, y + dy)) == cb for m in (prv, nxt) for dx, dy in near9):
                    continue
                flashes.append(((x, y), ca))
            for q, ca in flashes:
                cur[q] = ca
            fixed += len(flashes)
    return fixed


def deflicker(frames, start, count, loop):
    total = 0
    for pl in ("far", "mid", "near", "glow"):
        total += deflicker_plane(frames, pl, start, count, loop)
    return total


def bounds(all_frames):
    xs, ys = [], []
    for frames in all_frames:
        for planes, glow, _ in frames:
            for pl in list(planes.values()) + [glow]:
                for (x, y) in pl:
                    xs.append(x)
                    ys.append(y)
    return min(xs), min(ys), max(xs), max(ys)


def sheet(frames, layer, w, h, ox, oy, pad=1):
    rows = (FRAMES + COLUMNS - 1) // COLUMNS
    im = Image.new("RGBA", ((w + pad) * COLUMNS - pad, (h + pad) * rows - pad), (0, 0, 0, 0))
    for k, (planes, glow, _) in enumerate(frames):
        src = glow if layer == "glow" else planes[layer]
        bx, by = (k % COLUMNS) * (w + pad), (k // COLUMNS) * (h + pad)
        for (x, y), c in src.items():
            cx, cy = x + ox, y + oy
            if not (0 <= cx < w and 0 <= cy < h):
                raise SystemExit("pixel (%d, %d) of frame %d is outside its %dx%d cell" % (x, y, k, w, h))
            im.putpixel((bx + cx, by + cy), tuple(c) + (255,))
    return im


def gores(variant):
    """Death pieces cut directly from the new canonical base parts: Head (hooded cobra head), Arm (near arm + bracer),
    Tail (outer S-curved whip tail)."""
    raw = decode_base()
    groups = {
        "Head": [raw["HeadHood"]],
        "Arm": [raw["NearUpper"], raw["NearFore"], raw["NearHand"]],
        "Tail": [{q: t for q, t in raw["Tail"].items() if q[0] >= 36}],
    }
    out = {}
    for gname, pmaps in groups.items():
        merged_int = {}
        for pm in pmaps:
            merged_int.update(prepare_interior(pm))
        outlined = outline_group(merged_int)
        px = {}
        for q, (kind, val) in outlined.items():
            if kind == "accent":
                px[q] = JD[val] if variant == "mage" else (EM[3] if val >= 4 else (EM[2] if val == 3 else EM[1]))
            else:
                px[q] = val
        xs, ys = [x for x, _ in px], [y for _, y in px]
        x0, y0 = min(xs), min(ys)
        im = Image.new("RGBA", (max(xs) - x0 + 1, max(ys) - y0 + 1), (0, 0, 0, 0))
        for (x, y), c in px.items():
            im.putpixel((x - x0, y - y0), tuple(c) + (255,))
        out[gname] = im
    return out


SHIELD_RIM = 0.92   # NagaStorm.fx's Shield brightens its rim from 0.76 of the radius: the art stays within 0.92 of it


def shield_bubble(all_frames):
    """The lightning shield's bubble round a Naga (NagaShield.PreDraw, 0.37.2). The hood and the tail reach well past the
    40 x 84 hitbox the bubble is otherwise sized from, so for a Naga it is drawn round the art: the ellipse centred on the
    union of every frame's pixels (both variants, every plane and the glow), its axes in the union's proportions, grown until
    every pixel's corners sit within SHIELD_RIM of it. One size for every frame, so it never jumps. Returns game px, facing
    left: the centre from the origin and the quad's even width and height (the shader's ellipse fills it less 2 px a side)."""
    pts = set()
    for frames in all_frames:
        for planes, glow, _ in frames:
            pts.update(composite_visible(planes, glow))
    xs, ys = [x for x, _ in pts], [y for _, y in pts]
    x0, x1, y0, y1 = min(xs), max(xs) + 1, min(ys), max(ys) + 1
    cx, cy, a, b = (x0 + x1) / 2.0, (y0 + y1) / 2.0, (x1 - x0) / 2.0, (y1 - y0) / 2.0
    s = max(math.hypot((ex - cx) / a, (ey - cy) / b) for x, y in pts for ex, ey in ((x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)))
    w = int(math.ceil(4.0 * a * s / SHIELD_RIM + 4.0))
    h = int(math.ceil(4.0 * b * s / SHIELD_RIM + 4.0))
    return int(round(2 * cx)), int(round(2 * cy)), w + w % 2, h + h % 2


def write_rig(path, w, h, ox, oy, mage_frames, raider_frames):
    def pt(info, key):
        x, y = info[key]
        return int(round(2 * x)), int(round(2 * y))

    cast = mage_frames[ACTION + 2][2]
    strike = raider_frames[ACTION + 3][2]
    cx, cy = pt(cast, "near_hand")
    sx, sy = pt(strike, "near_hand")
    hx, hy = pt(mage_frames[0][2], "head")
    bx, by, bw, bh = shield_bubble((mage_frames, raider_frames))
    src = ("// Generated by art/secrets/naga/make_naga_art.py: do not edit (0.37.2, 2026-12-12).\n"
           "namespace Cogpunk.Content.Secrets.Nagas\n{\n"
           "\t/// <summary>The Nagas' grid sheets (game px, facing left): far, middle, near planes and the glow, equal cells in %d\n"
           "\t/// columns, 2 px between them; the origin is the ground under the hips. Frames: idle, walk, then the action (the Mage's\n"
           "\t/// cast, the Raider's lunge). Points are from the origin, facing left.</summary>\n"
           "\tpublic static class NagaRigData\n\t{\n"
           "\t\tpublic const int CellWidth = %d, CellHeight = %d, OriginX = %d, OriginY = %d, Frames = %d, Columns = %d;\n"
           "\t\tpublic const int Idle = %d, IdleFrames = %d, Walk = %d, WalkFrames = %d, Action = %d, ActionFrames = %d;\n"
           "\t\t/// <summary>Game px the body moves per walk frame (a planted foot's slide).</summary>\n"
           "\t\tpublic const int WalkStep = %d;\n"
           "\t\t/// <summary>The Mage's casting hand at the cast's thrust (frame Action + 2), the Raider's claws at the strike (Action + 3),\n"
           "\t\t/// the head (the hiss, the eyes).</summary>\n"
           "\t\tpublic const int CastHandX = %d, CastHandY = %d, StrikeX = %d, StrikeY = %d, HeadX = %d, HeadY = %d;\n"
           "\t\t/// <summary>The lightning shield's bubble round a Naga (NagaShield): the ellipse that holds every frame inside its\n"
           "\t\t/// rim, its centre from the origin (facing left) and its quad's size.</summary>\n"
           "\t\tpublic const int BubbleX = %d, BubbleY = %d, BubbleWidth = %d, BubbleHeight = %d;\n"
           "\t}\n}\n") % (COLUMNS, 2 * w, 2 * h, 2 * ox, 2 * oy, FRAMES, COLUMNS, IDLE, IDLE_FRAMES, WALK, WALK_FRAMES, ACTION,
                         ACTION_FRAMES, int(round(WALK_STEP)), cx, cy, sx, sy, hx, hy, bx, by, bw, bh)
    with open(os.path.join(ROOT, path), "w", encoding="utf-8", newline="\n") as f:
        f.write(src)
    print("wrote", path)


def frame_image(planes, glow, w, h, ox, oy, bg):
    im = Image.new("RGBA", (w, h), bg + (255,))
    for plane in ("far", "mid", "near"):
        for (x, y), c in planes[plane].items():
            im.putpixel((x + ox, y + oy), tuple(c) + (255,))
    for (x, y), c in glow.items():
        im.putpixel((x + ox, y + oy), tuple(c) + (255,))
    return im


def infused_poison_icon():
    """The Infused Poison debuff icon (16 x 16 at 1x, 32 x 32 in game): a Naga's fang curving down out of a scrap of its jaw, a
    drop of jade venom hanging from its point with a glint of drunk mana (aether) inside, and a small mana star beside it."""
    spine = []
    for k in range(6):
        a = math.radians(178.0 - k * 13.0)
        spine.append((11.0 + 6.4 * math.cos(a), 3.6 + 6.4 * math.sin(a)))
    radii = [2.3, 2.1, 1.75, 1.3, 0.85, 0.45]
    tip = spine[-1]
    parts = [
        Part("Gum", Ell(4.4, 2.7, 3.4, 1.4, flat=0.2), SC, 3, lo=1, hi=5),
        Part("Fang", Tube(spine, radii), IV, 2, lo=1, hi=5),
        Part("Thread", Tube([tip, (tip[0] + 0.5, tip[1] + 1.0)], [0.45, 0.7]), JD, 3, lo=2, hi=4, glow_from=4),
        Part("Drop", Ell(tip[0] + 0.9, tip[1] + 3.0, 2.5, 2.1, flat=0.1), JD, 3, lo=1, hi=5, glow_from=4),
    ]
    px, glow, owner = render(parts, 16, 16, 0, 0)
    ae = RAMP["aether"]
    cx, cy = int(round(tip[0] + 0.4)), int(round(tip[1] + 2.6))
    for q, c in (((cx, cy), ae[3]), ((cx + 1, cy + 1), ae[2])):
        if owner.get(q) == "Drop":
            px[q] = c
            glow[q] = c
    for q, c in (((12, 5), ae[3]), ((11, 5), ae[2]), ((13, 5), ae[2]), ((12, 4), ae[2]), ((12, 6), ae[2]),
                 ((11, 4), ae[0]), ((13, 4), ae[0]), ((11, 6), ae[0]), ((13, 6), ae[0]), ((12, 3), ae[1]), ((12, 7), ae[1]),
                 ((10, 5), ae[1]), ((14, 5), ae[1])):
        if q not in px:
            px[q] = c
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for (x, y), c in px.items():
        if 0 <= x < 16 and 0 <= y < 16:
            im.putpixel((x, y), tuple(c) + (255,))
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    ap.add_argument("--white-fang", action="store_true", help="Export White Fang's recoloured Raider sheets and death sprites.")
    args = ap.parse_args()
    data = {v: render_all(v) for v in ("mage", "raider")}
    for v, frames in data.items():
        n = (deflicker(frames, IDLE, IDLE_FRAMES, True)
             + deflicker(frames, WALK, WALK_FRAMES, True)
             + deflicker(frames, ACTION, ACTION_FRAMES, False))
        print("%s: %d one-frame colour pops evened out" % (v, n))
    x0, y0, x1, y1 = bounds(data.values())
    # Generous 3 art-px (6 game-px) margin on every side so parallax (+/-2 game px) never touches a cell edge
    ox, oy = -x0 + 3, -y0 + 3
    w, h = x1 - x0 + 7, y1 - y0 + 7
    w += w % 2
    h += h % 2
    if args.white_fang:
        export_white_fang(data["raider"], w, h, ox, oy)
        return
    names = {"mage": "NagaMage", "raider": "NagaRaider"}
    for v, frames in data.items():
        n = names[v]
        export(sheet(frames, "mid", w, h, ox, oy), OUT + n + ".png")
        export(sheet(frames, "far", w, h, ox, oy), OUT + n + "_Far.png")
        export(sheet(frames, "near", w, h, ox, oy), OUT + n + "_Near.png")
        export(sheet(frames, "glow", w, h, ox, oy), OUT + n + "_Glow.png")
        for g, im in gores(v).items():
            export(im, OUT + "Gores/" + n + "_Gore" + g + ".png")
    export(infused_poison_icon(), OUT + "InfusedPoison.png")
    write_rig(OUT + "NagaRigData.cs", w, h, ox, oy, data["mage"], data["raider"])
    print("cell %dx%d (1x), origin (%d, %d), bounds (%d..%d, %d..%d)" % (w, h, ox, oy, x0, x1, y0, y1))
    if args.preview:
        tiles = []
        for v in ("mage", "raider"):
            for k, (planes, glow, _) in enumerate(data[v]):
                tiles.append(frame_image(planes, glow, w, h, ox, oy, (40, 40, 48)))
        cols = 9
        z = 3
        sheet_im = Image.new("RGBA", (cols * (w * z + 4), ((len(tiles) + cols - 1) // cols) * (h * z + 4)), (22, 22, 28, 255))
        for k, t in enumerate(tiles):
            sheet_im.paste(t.resize((w * z, h * z), Image.NEAREST), ((k % cols) * (w * z + 4), (k // cols) * (h * z + 4)))
        sheet_im.save(args.preview)
        print("preview", args.preview)


def export_white_fang(raider_frames, w, h, ox, oy):
    name = "Content/Secrets/Wanted/WhiteFang"
    for layer, suffix in (("mid", ""), ("far", "_Far"), ("near", "_Near"), ("glow", "_Glow")):
        export(white_fang_colors(sheet(raider_frames, layer, w, h, ox, oy)), name + suffix + ".png")
    for piece, image in gores("raider").items():
        export(white_fang_colors(image), "Content/Secrets/Wanted/Gores/WhiteFang_Gore" + piece + ".png")


def white_fang_colors(image):
    pixels = image.load()
    for y in range(image.height):
        for x in range(image.width):
            r, g, b, alpha = pixels[x, y]
            if (r, g, b) in WHITE_FANG_PALETTE:
                pixels[x, y] = (*WHITE_FANG_PALETTE[r, g, b], alpha)
    return image


if __name__ == "__main__":
    main()
