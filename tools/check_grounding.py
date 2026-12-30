"""Ground contact (user, 2026-12-22: "verify if the mod sprites are properly toutching the ground and not have that "floaty"
feel (for the ground fixed or waling sprites)").

Vanilla's measure, from its sheets and the decompiled drawing:

* Walkers: `Main.DrawNPCDirect` draws a frame's bottom 4 px under the hitbox's, and every vanilla walker sheet leaves its
  last two rows empty (Zombie, Skeleton, Guide, Merchant, Blue Slime, Bunny), so the feet end 2 px under the hitbox: one art
  pixel into the block, in every frame.
* Furniture: the bottom row is 18 px for most (`CoordinateHeights`), the art ending on the block's top edge (row 15: lamps,
  large piles) or 2 px into it (row 17: chairs, tables, chests, altars); `DrawYOffset` moves it.

Walkers (NPCs with gravity, through tools/check_hitboxes.py's placement: a layered sheet's rig origin on the hitbox's bottom
centre, `DepthLayers` cutting the art 2 px under it; a plain sheet where vanilla draws it): each frame's lowest opaque pixel
against the hitbox's bottom. A planted frame should end exactly 2 px under it. `--write` turns the measure into
Content/Visuals/GroundContactData.cs, the px each frame is drawn lower (Core/Visuals/GroundContact): a planted frame lands its
lowest pixel 2 px into the ground; a frame of a named airborne sequence (Air, Fly, TakeOff, Hover, Leap, Hop, Slam, Grab,
Dissolve, Action...) or one more than LIFT px up keeps the lift the art draws and moves by the walker's usual amount (a hop
stays a hop). Without --write the check fails when the table no longer matches the sheets.

Object tiles (`TileObjectData`) standing on the ground: the bottom row's lowest opaque pixel over every style and animation
frame against the block's top edge; above it fails.

    python -P tools/check_grounding.py [--only NAME] [--write] [--verbose]
"""
import argparse
import glob
import os
import re
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_hitboxes as hb  # noqa: E402
from packed_boxes import boxes, count as frames_of, has  # noqa: E402

ROOT = os.getcwd()
DATA = os.path.join(ROOT, "Content", "Visuals", "GroundContactData.cs")
BITE = 2                    # vanilla's walkers end 2 px under their hitbox
LIFT = 4                    # a frame further up than this, outside a named sequence, is a lift the art means
AIRBORNE = {"Air", "Fly", "TakeOff", "Hover", "Leap", "Hop", "Dissolve", "Grab", "Slam", "Jump", "Fall", "Action"}
AIRBORNE_OF = {"RatKing": {"Rise", "Flip", "Cast", "Dive", "Burst", "Tumble"},          # names of one NPC's own flights (0.68.0)
               "Bezorro": {"AirDash", "Thrust"},
               "Salamancer": {"Swim", "Spring", "Nab", "Drop"},
               "Blob": {"Form"}}
OWN_WEIGHT = {"RatKing", "Blob"}           # noGravity, but he walks: his fall is his own (RatKing.Fall)
NOT_WALKERS = {"FloatyMushroom"}    # rains down and bursts where it lands
# walkers drawn from packed frames (DepthLayers.DrawFrame: page, x, y, w, h, origin x, origin y per frame), the origin on the
# hitbox's bottom: (rig data, array prefix, {plane: sheet base}) ; Trash-Tr0m's arms are separate frames, his body stands
PACKED = {
    "Jaeger": ("Content/MechArmy/MechArmyRigData.cs", "Jaeger",
               {"Far": "Content/MechArmy/NPCs/Jaeger_Far", "Body": "Content/MechArmy/NPCs/Jaeger", "Near": "Content/MechArmy/NPCs/Jaeger_Near"}),
    "TrashTr0m": ("Content/Bosses/TrashTr0m/TrashTr0mRigData.cs", "", {"Body": "Content/Bosses/TrashTr0m/TrashTr0m"}),
    "TarTyrant": ("Content/Bosses/TarTyrant/TarTyrantRigData.cs", "",
                  {"Far": "Content/Bosses/TarTyrant/TarTyrant_Far", "Body": "Content/Bosses/TarTyrant/TarTyrant",
                   "Near": "Content/Bosses/TarTyrant/TarTyrant_Near"}),
    "Bezorro": ("Content/Bosses/Bezorro/BezorroRigData.cs", "", {"Body": "Content/Bosses/Bezorro/Bezorro"}),
    "Salamancer": ("Content/DisposalFacility/Boss/SalamancerRigData.cs", "",
                   {"Far": "Content/DisposalFacility/Boss/Salamancer_Far", "Near": "Content/DisposalFacility/Boss/Salamancer_Near"}),
    "Blob": ("Content/DisposalFacility/NPCs/BlobRigData.cs", "", {"Skin": "Content/DisposalFacility/NPCs/Blob_Skin"}),
}

# walking minions, pets and sentries (projectiles drawn by their own PreDraw): how each lands a frame on Projectile.Bottom.
# padded: the frame's row (height - FootPadding) on the ground; cell: a DepthLayers cell's rig origin there (2 rows cut
# under it); bottom+2: the frame's bottom 2 px under it
FOLLOWERS = {
    "MiceBotMinion": ("padded", "Content/Scrap/Minions/MiceBotMinion.cs", ["Content/Scrap/Minions/MiceBotMinion"]),
    "ScrappybotPet": ("padded", "Content/Scrap/Pets/ScrappybotPet.cs", ["Content/Scrap/Pets/ScrappybotPet"]),
    "TarSlimeMinion": ("padded", "Content/Junkyard/Weapons/TarSlimeMinion.cs", ["Content/Junkyard/NPCs/LivingTar"]),
    "AlarmoboMinion": ("cell", "Content/MechArmy/Minions/AlarmoboMinion.cs",
                       ["Content/MechArmy/Minions/AlarmoboMinion_Far", "Content/MechArmy/Minions/AlarmoboMinion",
                        "Content/MechArmy/Minions/AlarmoboMinion_Near"]),
    "Tr0mheadSentry": ("bottom+2", "Content/Bosses/TrashTr0m/Weapons/Tr0mheadSentry.cs", ["Content/Bosses/TrashTr0m/Weapons/Tr0mheadSentry"]),
}

# standing summons put together out of stones (0.93.0): the rig data's cells, the code that says how deep the soles are drawn (Sink), the sheet, and the pictures of a foot that stands (0.92.0, user: "verify if jade
# behemoth foot is actualy toutching the ground so it does not look disruptive")
PAWS = {"JadeBehemoth": ("Content/Research/Summons/JadeBehemothRigData.cs", "Content/Research/Summons/JadeBehemothRig.cs", "Content/Research/Summons/JadeBehemoth", ("Foot", "FootFar"))}

# vanilla's styles (decompiled TileObjectData): bottom-row heights and sizes a CopyFrom brings
STYLES = {
    "Style1x1": (1, 1, [16]), "StyleOnTable1x1": (1, 1, [16]), "Style1x2": (1, 2, [16, 16]), "Style1x2Top": (1, 2, [16, 16]),
    "Style2x1": (2, 1, [16]), "Style2x2": (2, 2, [16, 16]), "Style3x2": (3, 2, [16, 16]), "Style3x3": (3, 3, [16, 16, 16]),
    "Style2xX": (2, 3, [16, 16, 16]), "Style1xX": (1, 3, [16, 16, 16]), "Style4x2": (4, 2, [16, 16]), "Style6x3": (6, 3, [16, 16, 16]),
    "Style5x4": (5, 4, [16, 16, 16, 16]),
}


def set_defaults(body):
    m = re.search(r"void\s+SetDefaults\s*\(\s*\)\s*\{", body)
    if not m:
        return body
    depth, i = 1, m.end()
    while i < len(body) and depth:
        depth += {"{": 1, "}": -1}.get(body[i], 0)
        i += 1
    return body[m.end():i]


def floats(r):
    """Whether SetDefaults gives it no gravity, itself or in a helper of the same file it calls (`Common();`, the Fungimancer's mushrooms since 0.82.0)."""
    own = set_defaults(r["body"])
    if re.search(r"NPC\.noGravity\s*=\s*true", own):
        return True
    text = open(os.path.join(ROOT, r["path"]), encoding="utf-8-sig").read()
    for name in set(re.findall(r"(?<![\w.])(\w+)\(\);", own)):
        m = re.search(r"\bvoid\s+%s\s*\(\s*\)\s*\{([^{}]*)\}" % re.escape(name), text)
        if m and re.search(r"NPC\.noGravity\s*=\s*true", m.group(1)):
            return True
    return False


def sequences(r):
    """(start, count, name) of the named frame runs in the NPC's rig data (Name = start, NameFrames = count)."""
    out = []
    for rf in hb.rig_files(os.path.join(ROOT, r["path"]), r["body"], r.get("filetext", "")):
        consts = {}
        for m in re.finditer(r"const\s+int\s+([^;]+);", open(rf, encoding="utf-8").read()):
            for part in m.group(1).split(","):
                if "=" in part:
                    k, v = part.split("=", 1)
                    consts[k.strip()] = v.strip()
        for k, v in consts.items():
            n = consts.get(k + "Frames")
            if n and re.fullmatch(r"-?\d+", v) and re.fullmatch(r"\d+", n):
                out.append((int(v), int(n), k))
    return sorted(out)


def rig_consts(path):
    text = open(os.path.join(ROOT, path), encoding="utf-8").read()
    arrays = {m.group(1): [int(v) for v in re.findall(r"-?\d+", m.group(2))]
              for m in re.finditer(r"public static readonly (?:short|byte|int)\[\] (\w+)\s*=\s*\{([^}]*)\}", text)}
    consts = {}
    for m in re.finditer(r"const\s+int\s+([^;]+);", text):
        for part in m.group(1).split(","):
            if "=" in part:
                k, v = (x.strip() for x in part.split("=", 1))
                consts[k] = v
    return arrays, consts


def packed_gaps(name):
    """Each packed frame's gap (the lowest plane), and its named runs (Name0 or Name = start, NameFrames = count)."""
    rig, prefix, planes = PACKED[name]
    arrays, consts = rig_consts(rig)
    cache = {}
    count = min(frames_of(arrays, p, prefix) for p in planes if has(arrays, p, prefix))
    gaps = []
    for k in range(count):
        best = None
        for plane, base in planes.items():
            for page, x, y, w, h, ox, oy in boxes(arrays, plane, k, prefix):
                png = os.path.join(ROOT, base + ("" if page == 0 else "_Page%d" % page) + ".png")
                if png not in cache:
                    cache[png] = Image.open(png).convert("RGBA").getchannel("A") if os.path.exists(png) else None
                if cache[png] is None:
                    continue
                bb = cache[png].crop((x, y, x + w, y + h)).getbbox()
                if bb is None:
                    continue
                gap = oy - min(bb[3], oy + BITE)
                best = gap if best is None else min(best, gap)
        gaps.append(best)
    seq_of = {}
    for key, n in consts.items():
        if not key.endswith("Frames") or not re.fullmatch(r"\d+", n) or not key.startswith(prefix):
            continue
        stem = key[:-6]
        start = consts.get(stem + "0", consts.get(stem))
        if start is None or not re.fullmatch(r"\d+", start):
            continue
        for f in range(int(start), int(start) + int(n)):
            seq_of.setdefault(f, stem[len(prefix):].rstrip("0123456789") or stem)
    return gaps, seq_of


def table_row(name, path, layout, gaps, seq_of, vanilla, custom_draw):
    flying = AIRBORNE | AIRBORNE_OF.get(name, set())
    planted = [k for k, g in enumerate(gaps) if g is not None and seq_of.get(k) not in flying and g <= LIFT]
    pool = [gaps[k] for k in planted] or [g for g in gaps if g is not None]
    if not pool:
        return {"name": name, "skip": "empty frames"}
    usual = sorted(pool)[len(pool) // 2] + BITE
    sinks = [g + BITE if k in planted else usual for k, g in enumerate(gaps)]
    return {"name": name, "path": path, "layout": layout, "gaps": gaps, "sinks": sinks, "planted": set(planted),
            "seq_of": seq_of, "vanilla": vanilla, "custom_draw": custom_draw}


def follower_gaps(name):
    kind, cs, bases = FOLLOWERS[name]
    consts = hb.consts_in(open(os.path.join(ROOT, cs), encoding="utf-8").read())
    sheets = [Image.open(os.path.join(ROOT, b + ".png")).convert("RGBA").getchannel("A") for b in bases
              if os.path.exists(os.path.join(ROOT, b + ".png"))]
    if kind == "cell":
        rig = {k: v for k, v in rig_consts("Content/MechArmy/MechArmyRigData.cs")[1].items()}
        cw, ch, oy, n = (int(rig["Alarmobo" + k]) for k in ("CellWidth", "CellHeight", "OriginY", "Frames"))
        stride, fw, fh, pad = ch + int(rig.get("CellPadding", "2")), cw, ch, None
    else:
        n = int(hb.evaluate(consts.get("FrameCount"), consts))
        fh = hb.evaluate(consts["FrameHeight"], consts) if "FrameHeight" in consts else sheets[0].height // n
        stride = hb.evaluate(consts["FrameStride"], consts) if "FrameStride" in consts else fh
        fw = hb.evaluate(consts["FrameWidth"], consts) if "FrameWidth" in consts else sheets[0].width
        pad = hb.evaluate(consts.get("FootPadding") or consts.get("BottomPadding") or "0", consts)
    gaps = []
    for k in range(n):
        best = None
        for a in sheets:
            bb = a.crop((0, k * stride, fw, k * stride + fh)).getbbox()
            if bb is None:
                continue
            if kind == "cell":
                gap = oy - min(bb[3], oy + BITE)
            elif kind == "padded":
                gap = (fh - pad) - bb[3]
            else:
                gap = fh - BITE - bb[3]
            best = gap if best is None else min(best, gap)
        gaps.append(None if best is None else int(best))
    return gaps


def followers(only=None):
    return [table_row(name, FOLLOWERS[name][1], "projectile", follower_gaps(name), {}, False, False)
            for name in FOLLOWERS if not only or only == name]


def walkers(only=None):
    out = []
    for name in PACKED:
        if only and only != name:
            continue
        gaps, seq_of = packed_gaps(name)
        out.append(table_row(name, PACKED[name][0], "packed", gaps, seq_of, False, False))
    for r in hb.collect_npcs(only):
        if r["name"] in PACKED:
            continue
        if "skip" in r:
            out.append({"name": r["name"], "skip": r["skip"]})
            continue
        if r["name"] in NOT_WALKERS or r["name"] not in OWN_WEIGHT and floats(r):
            continue
        clip = r["origin"][1] + BITE if r["layout"] == "grid" else None   # DepthLayers draws two rows under the origin
        gaps = []
        for box in r["boxes"]:
            bb = hb.opaque_bounds(r["images"], box)
            if bb is None:
                gaps.append(None)
                continue
            bottom = bb[3] if clip is None else min(bb[3], clip)
            gaps.append(int(round(r["hit"][3] - bottom)))           # > 0: the art ends above the hitbox's bottom
        seq_of = {}
        for start, n, name in sequences(r):
            for k in range(start, start + n):
                seq_of.setdefault(k, name)
        vanilla = r["layout"] == "vanilla"
        out.append(table_row(r["name"], r["path"], r["layout"], gaps, seq_of, vanilla, vanilla and "override bool PreDraw" in r["body"]))
    return out


def read_table():
    if not os.path.exists(DATA):
        return {}
    text = open(DATA, encoding="utf-8").read()
    table = {m.group(1): ([int(v) for v in re.findall(r"-?\d+", m.group(3))], m.group(2) == "true")
             for m in re.finditer(r'\("(\w+)",\s*(true|false),\s*new\s+sbyte\[\]\s*\{([^}]*)\}\)', text)}
    for m in re.finditer(r'\("(\w+)",\s*new\s+sbyte\[\]\s*\{([^}]*)\}\)', text):
        table[m.group(1)] = ([int(v) for v in re.findall(r"-?\d+", m.group(2))], False)
    return table


def write_table(rows, follow):
    lines = []
    for w in rows:
        if "skip" in w or w["custom_draw"]:
            continue
        values = ", ".join(str(v) for v in w["sinks"])
        lines.append('\t\t\t("%s", %s, new sbyte[] { %s }),' % (w["name"], "true" if w["vanilla"] else "false", values))
    flines = ['\t\t\t("%s", new sbyte[] { %s }),' % (w["name"], ", ".join(str(v) for v in w["sinks"])) for w in follow if "skip" not in w]
    text = """// <auto-generated>
// tools/check_grounding.py --write: how many px each walker frame is drawn lower so it lands 2 px into the ground, like
// vanilla's walkers (Core/Visuals/GroundContact; user, 2026-12-22, 0.63.1: "verify if the mod sprites are properly toutching the
// ground and not have that "floaty" feel"). Measured from the sheets; re-run the tool after redrawing a walker, never edit it.
// </auto-generated>
using Cogpunk.Core.Visuals;
using Terraria.ModLoader;

namespace Cogpunk.Content.Visuals
{
	/// <summary>Registers every walker's per-frame ground offsets (NPC class name, drawn by vanilla, px per frame).</summary>
	public sealed class GroundContactData : ModSystem
	{
		private static readonly (string Name, bool Vanilla, sbyte[] Sink)[] Walkers = {
%s
		};

		/// <summary>The minions, pets and sentries that walk (projectile class name, px per frame).</summary>
		private static readonly (string Name, sbyte[] Sink)[] Followers = {
%s
		};

		public override void PostSetupContent() {
			foreach ((string name, bool vanilla, sbyte[] sink) in Walkers) {
				if (Mod.TryFind(name, out ModNPC npc)) {
					GroundContact.Set(npc.Type, sink, vanilla);
				}
			}
			foreach ((string name, sbyte[] sink) in Followers) {
				if (Mod.TryFind(name, out ModProjectile projectile)) {
					GroundContact.SetProjectile(projectile.Type, sink);
				}
			}
		}

		public override void Unload() => GroundContact.Clear();
	}
}
""" % ("\n".join(lines), "\n".join(flines))
    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    with open(DATA, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(text)
    print("wrote", os.path.relpath(DATA, ROOT), "(%d walkers, %d followers)" % (len(lines), len(flines)))


def paws(only=None):
    """[(name, [(foot, px it hangs over where it should stand)])]: the sole of each standing foot BITE px in the ground when its ankle is where the rig puts it. Which place that is, the game finds on the tiles
    (tools/server-test --only batch93, part behemoth, checks that)."""
    out = []
    for name, (rig, code, sheet, feet) in PAWS.items():
        if only and only != name:
            continue
        text = open(os.path.join(ROOT, rig), encoding="utf-8").read()
        c = {k: float(v) for k, v in re.findall(r"\b(\w+) = (-?[\d.]+)f?[,;]", text)}
        cells = [int(v) for v in re.search(r"Cells = \{([^}]*)\}", text).group(1).split(",") if v.strip()]
        sink = int(re.search(r"const int Sink = (\d+);", open(os.path.join(ROOT, code), encoding="utf-8").read()).group(1))
        a = Image.open(os.path.join(ROOT, sheet + ".png")).convert("RGBA").getchannel("A")
        bad = []
        for foot in feet:
            x, y, w, h, _, py = cells[int(c[foot]) * 6:int(c[foot]) * 6 + 6]
            box = a.crop((x, y, x + w, y + h)).getbbox()
            gap = 999 if box is None else BITE - (box[3] - py - round(c["Ankle"] / 2) * 2 + sink)              # laid on the 2 px grid (JadeBehemothRig.Pen.Put)
            if gap != 0:
                bad.append((foot, gap))
        out.append((name, bad))
    return out


def int_list(text):
    return [int(v) for v in re.findall(r"-?\d+", text)]


def tile_defs():
    """Every TileObjectData tile: its size, row heights, DrawYOffset, animation stride, anchor and sheet."""
    for path in sorted(glob.glob(os.path.join(ROOT, "Content", "**", "*.cs"), recursive=True)):
        text = open(path, encoding="utf-8").read()
        if "TileObjectData.newTile" not in text:
            continue
        for name, base, body in hb.class_blocks(text):
            if "TileObjectData.newTile" not in body:
                continue
            names = hb.consts_in(text)
            w = h = None
            heights = None
            m = re.search(r"newTile\.CopyFrom\(TileObjectData\.(\w+)\)", body)
            if m and m.group(1) in STYLES:
                w, h, heights = STYLES[m.group(1)]
                heights = list(heights)
            wm = re.search(r"newTile\.Width\s*=\s*([^;]+);", body)
            hm = re.search(r"newTile\.Height\s*=\s*([^;]+);", body)
            if wm:
                w = hb.evaluate(wm.group(1), names)
            if hm:
                h = hb.evaluate(hm.group(1), names)
            cm = re.search(r"newTile\.CoordinateHeights\s*=\s*new(?:\s*int)?\s*\[\s*\d*\s*\]\s*\{([^}]*)\}", body)
            if cm:
                heights = int_list(cm.group(1))
            if heights is not None and h is not None and len(heights) != h:
                heights = (heights + [16] * h)[:h] if len(heights) < h else heights[:h]
            dy = re.search(r"newTile\.DrawYOffset\s*=\s*(-?\d+)", body)
            drawy = int(dy.group(1)) if dy else 0
            am = re.search(r"AnimationFrameHeight\s*=\s*([^;]+);", body)
            anim = hb.evaluate(am.group(1), names) if am else None
            anchor = "bottom"
            if re.search(r"newTile\.AnchorTop\s*=\s*new", body):
                anchor = "top"
            elif re.search(r"AnchorWall\s*=\s*true", body) or "Wanted" in name:
                anchor = "wall"
            elif re.search(r"newTile\.AnchorBottom\s*=\s*AnchorData\.Empty", body):
                anchor = "none (set on the ground by code)"
            tex = re.search(r'override\s+string\s+Texture\s*=>\s*"Cogpunk/([^"]+)"', body)
            png = (os.path.join(ROOT, tex.group(1)) if tex else os.path.join(os.path.dirname(path), name)) + ".png"
            yield {"name": name, "path": os.path.relpath(path, ROOT), "png": png, "w": w, "h": h, "heights": heights,
                   "drawy": drawy, "anim": anim, "anchor": anchor}


def tile_gap(d):
    if not os.path.exists(d["png"]):
        return {"skip": "no sheet"}
    if not d["w"] or not d["h"] or not d["heights"]:
        return {"skip": "layout not readable"}
    a = Image.open(d["png"]).convert("RGBA").getchannel("A")
    obj_w = d["w"] * 18
    block_h = sum(d["heights"]) + 2 * d["h"]
    stride = max(d["anim"] or block_h, block_h)
    top_of_bottom = sum(v + 2 for v in d["heights"][:-1])
    row_h = d["heights"][-1]
    last = sum(d["heights"]) + 2 * (d["h"] - 1)                         # the sheet's last block needs no padding under it
    bottoms = []
    for y0 in range(0, a.height - last + 1, stride):
        for x0 in range(0, a.width - obj_w + 2, obj_w):
            bb = a.crop((x0, y0 + top_of_bottom, min(a.width, x0 + obj_w - 2), y0 + top_of_bottom + row_h)).getbbox()
            if bb is not None:
                bottoms.append(bb[3] + d["drawy"])
    if not bottoms:
        return {"skip": "empty bottom rows"}
    gaps = sorted(16 - b for b in bottoms)                              # > 0: the art ends above the block's top edge
    return {"min": gaps[0], "max": gaps[-1], "count": len(gaps), "rowh": row_h}


def fmt(values):
    return " ".join("." if v is None else "%+d" % v for v in values)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    fails = 0
    rows = walkers(a.only)
    follow = followers(a.only)
    if a.write:
        if a.only:
            raise SystemExit("--write needs every walker: drop --only")
        write_table(rows, follow)
    table = read_table()
    print("Walkers (px between the art's bottom and the hitbox's, after the table: every planted frame -2, vanilla's bite):")
    for w in rows + follow:
        if "skip" in w:
            print("  %-22s skipped: %s" % (w["name"], w["skip"]))
            continue
        if w["custom_draw"]:
            print("  %-22s check by hand: a plain sheet with its own PreDraw" % w["name"])
            continue
        entry = table.get(w["name"])
        if entry is None or entry[0] != w["sinks"] or entry[1] != w["vanilla"]:
            fails += 1
            print("  %-22s FAIL  the table doesn't match the sheet (run --write)" % w["name"])
            continue
        final = [None if g is None else g - s for g, s in zip(w["gaps"], w["sinks"])]
        planted = [final[k] for k in sorted(w["planted"])]
        bad = [v for v in planted if v != -BITE]
        if bad:
            fails += 1
        lifted = len(w["gaps"]) - len(planted)
        print("  %-22s %-5s %-7s %d planted frames at %s, %d kept their lift  %s" % (
            w["name"], "FAIL" if bad else "ok", w["layout"], len(planted), "-2" if not bad else fmt(sorted(set(bad))), lifted, w["path"]))
        if a.verbose:
            print("      art  " + fmt(w["gaps"]))
            print("      sink " + fmt(w["sinks"]))
            print("      now  " + fmt(final))
    for name, bad in paws(a.only):
        fails += bool(bad)
        print("  %-22s %-5s %s" % (name, "FAIL" if bad else "ok", "every foot that stands is on the ground" if not bad else "foot, px over it: " + ", ".join("%s %+d" % q for q in bad)))
    print("Object tiles (px between the bottom row's art and the block's top edge; vanilla 0 or -2):")
    for d in tile_defs():
        if a.only and a.only != d["name"]:
            continue
        if d["anchor"] in ("top", "wall"):
            print("  %-24s skipped: hangs (%s)" % (d["name"], d["anchor"]))
            continue
        g = tile_gap(d)
        if "skip" in g:
            print("  %-24s skipped: %s" % (d["name"], g["skip"]))
            continue
        float_ = g["max"] > 0
        fails += float_
        print("  %-24s %-5s bottom row %d px, %+d..%+d over %d styles/frames, anchor %s  %s" % (
            d["name"], "FLOAT" if float_ else "ok", g["rowh"], g["min"], g["max"], g["count"], d["anchor"], d["path"]))
    print("failed: %d" % fails)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
