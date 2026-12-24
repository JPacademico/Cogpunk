"""Offline proofs of 0.63.1, from the real sheets, the ground table (Content/Visuals/GroundContactData.cs, through
tools/check_grounding.py) and the constants of the C# files. Run from the repo root:

    python -P tools/sim/update_0_63_1_sim.py --vanilla DIR [--only ground,barrier,cog]

DIR holds vanilla textures exported to PNG (Tiles_0, Tiles_2). Writes docs/media/2026-12-22_*:

    npcs-ground-contact.gif         the walkers that floated worst (Horacio's idle and walk, the Mechanical Bull's trot,
                                    Jaeger's walk, the Broker's walk; the Beat-Boxer's until 0.67.0 redrew it), each on a strip of
                                    vanilla grass with its hitbox's bottom on the grass line: as 0.63.0 drew them (left) and with the table's
                                    px per frame (right: every planted frame 2 px into the block, vanilla's bite)
    coghaven-bronze-cog-ground.png  the Bronze Cog on vanilla grass, 0.63.0 (its teeth 2 px over the block) and 0.63.1
    secrets-umbuzeiro-barrier.gif   one world slice, without the tree and with it: Hardmode's first stripes (decompiled
                                    smCallBack: "Hardmode Good" then "Hardmode Evil", each a GERunner swath sweeping down a
                                    diagonal) then Hardmode's spread (SpreadInfectionToNearbyTile: a random tile within 3 turns,
                                    half the time again), sped up. With the tree the evil swath and the evil spread leave its
                                    columns (to the spawn's, every depth) as they were; the Hallow's swath and spread go on

A simulation: no lighting, a slice 100 x 50 tiles with flat colours, the swaths narrower than a real world's (vanilla's are
200-250 tiles times the world's width / 4200) and the spread thousands of tries a frame.
"""
import argparse
import math
import os
import random
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import update_0_63_0_sim as P  # noqa: E402
import check_grounding as CG  # noqa: E402
import check_hitboxes as HB  # noqa: E402

OUT = "docs/media/2026-12-22_"
ZOOM = 2


# --- ground contact ----------------------------------------------------------------------------------------------------------
LANES = [("Horacio", ["Idle", "Walk"]), ("MechanicalBull", ["Trot"]), ("Jaeger", ["JaegerWalk"]), ("Broker", list(range(2, 16)))]


def ground_strip(v, width, rows=2):
    """Vanilla grass blocks along the top (their top-edge frame), dirt under them."""
    grass, dirt = Image.open(os.path.join(v, "Tiles_2.png")).convert("RGBA"), Image.open(os.path.join(v, "Tiles_0.png")).convert("RGBA")
    out = Image.new("RGBA", (width, 16 * rows), (0, 0, 0, 0))
    for i in range(0, width, 16):
        k = (i // 16) % 3
        out.alpha_composite(grass.crop((18 + 18 * k, 0, 34 + 18 * k, 16)), (i, 0))          # top exposed
        for r in range(1, rows):
            out.alpha_composite(dirt.crop((18 + 18 * k, 18, 34 + 18 * k, 34)), (i, 16 * r))   # interior
    return out


def frames_of(name):
    """(frame images placed on their ground anchor, per-frame sink): each image is (img, ax, ay) with (ax, ay) the hitbox's
    bottom centre in it, clipped as the game draws it before (clip) and after (the sink's clip)."""
    rows = [w for w in CG.walkers(name) if "skip" not in w]
    w = rows[0]
    if name in CG.PACKED:
        rig, prefix, planes = CG.PACKED[name]
        arrays, consts = CG.rig_consts(rig)
        n = len(w["gaps"])

        def cell(k, sink):
            canvas = Image.new("RGBA", (260, 220), (0, 0, 0, 0))
            ax, ay = 130, 180
            for plane, base in planes.items():
                table = arrays.get(prefix + plane + "Frames")
                page, x, y, fw, fh, ox, oy = table[k * 7:k * 7 + 7]
                if fw <= 0:
                    continue
                sheet = Image.open(base + ("" if page == 0 else "_Page%d" % page) + ".png").convert("RGBA")
                vis = min(fh, oy + CG.BITE - sink)
                canvas.alpha_composite(sheet.crop((x, y, x + fw, y + vis)), (ax - ox, ay - oy))
            return canvas, ax, ay
        return w, n, cell
    r = [x for x in HB.collect_npcs(name) if "skip" not in x][0]
    n = len(r["boxes"])
    hx = (r["hit"][0] + r["hit"][2]) / 2
    hy = r["hit"][3]

    def cell(k, sink):
        box = r["boxes"][k]
        cw, ch = box[2] - box[0], box[3] - box[1]
        img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        for im in r["images"]:
            c = im.crop(box)
            if r["layout"] == "grid":
                vis = min(ch, int(r["origin"][1]) + CG.BITE - sink)
                c = c.crop((0, 0, cw, max(0, vis)))
            img.alpha_composite(c, (0, 0))
        return img, int(hx), int(hy)
    return w, n, cell


def sequence(name, parts):
    w = [x for x in CG.walkers(name) if "skip" not in x][0]
    if isinstance(parts[0], int):
        return parts
    starts = {}
    for k, s in sorted(w["seq_of"].items()):
        starts.setdefault(s, []).append(k)
    out = []
    for p in parts:
        out += starts.get(p, starts.get(p.replace("Jaeger", ""), []))
    return out


def ground_scene(v, out):
    lanes = []
    for name, parts in LANES:
        w, n, cell = frames_of(name)
        seq = sequence(name, parts)
        lanes.append((name, w, cell, seq))
    lane_w, lane_h, gap = 300, 200, 8
    ground = ground_strip(v, lane_w)
    frames = []
    for t in range(56):
        img = Image.new("RGBA", (2 * lane_w + gap * 3 + 120, len(lanes) * (lane_h + gap) + 30), (14, 16, 24, 255))
        P.label(img, (130, 6), "0.63.0: as drawn before", 14)
        P.label(img, (130 + lane_w + gap, 6), "0.63.1: planted frames 2 px into the block (vanilla's bite)", 14)
        for li, (name, w, cell, seq) in enumerate(lanes):
            k = seq[(t // (2 if name != "Horacio" else 3)) % len(seq)]
            y0 = 30 + li * (lane_h + gap)
            P.label(img, (6, y0 + lane_h // 2 - 8), name, 13)
            for side in (0, 1):
                sink = w["sinks"][k] if side else 0
                x0 = 120 + side * (lane_w + gap)
                lane = Image.new("RGBA", (lane_w, lane_h), (30, 36, 58, 255))
                gy = lane_h - 34                                          # the grass line (hitbox bottom)
                lane.alpha_composite(ground, (0, gy))
                im, ax, ay = cell(k, sink)
                lane.alpha_composite(im, (lane_w // 2 - ax, gy - ay + sink))
                lane = lane.crop((lane_w // 2 - lane_w // (2 * ZOOM), gy - (lane_h - 16) // ZOOM,
                                  lane_w // 2 + lane_w // (2 * ZOOM), gy + 16 // ZOOM + 8))
                lane = lane.resize((lane.width * ZOOM, lane.height * ZOOM), Image.NEAREST)
                img.alpha_composite(lane, (x0, y0))
        frames.append(img)
    P.save_gif(frames, out, tpf=6)


# --- the barrier and the stripe -------------------------------------------------------------------------------------------------
SKY, GRASS, DIRT, STONE, CGRASS, EBON = P.SKY, P.GRASS, P.DIRT, P.STONE, P.CGRASS, P.EBON
HGRASS, PEARL = 6, 7
COLOUR = dict(P.COLOUR)
COLOUR.update({HGRASS: (86, 196, 226), PEARL: (214, 190, 226)})
TO_EVIL = {GRASS: CGRASS, STONE: EBON, HGRASS: CGRASS, PEARL: EBON}
TO_HALLOW = {GRASS: HGRASS, STONE: PEARL, CGRASS: HGRASS, EBON: PEARL}
COLS, ROWS = P.COLS, P.ROWS
SWATH = 6                                                     # the runner's diamond radius in this slice


SPAWN = 76                                                    # the spawn further in than 0.63.0's slice: room for the far side


def guarded(x):
    return P.TREE_X <= x <= P.SPAWN_X


def sweep(g, cx, cy, to, veto):
    for y in range(max(0, int(cy) - SWATH), min(ROWS, int(cy) + SWATH + 1)):
        for x in range(max(0, int(cx) - SWATH), min(COLS, int(cx) + SWATH + 1)):
            if abs(x - cx) + abs(y - cy) >= SWATH or g[y][x] not in to:
                continue
            if veto and guarded(x):
                continue                                          # the conversion veto (InfectionBarrierHooks)
            g[y][x] = to[g[y][x]]


def spread(g, veto, rng, tries):
    sources = [(x, y) for y in range(ROWS) for x in range(COLS) if g[y][x] in (CGRASS, EBON, HGRASS, PEARL)]
    for _ in range(tries):
        x, y = sources[rng.randrange(len(sources))]
        to = TO_EVIL if g[y][x] in (CGRASS, EBON) else TO_HALLOW
        again = True
        while again:
            again = False
            tx, ty = x + rng.randint(-P.RANGE, P.RANGE), y + rng.randint(-P.RANGE, P.RANGE)
            if not (0 <= tx < COLS and 0 <= ty < ROWS) or g[ty][tx] not in to:
                break
            if veto and to is TO_EVIL and guarded(tx):
                break                                             # vetoed: the tile stays, the chain ends
            g[ty][tx] = to[g[ty][tx]]
            sources.append((tx, ty))
            again = rng.random() < 0.5


def draw(g, surface, tree, veto, title, runners):
    P.COLOUR.update(COLOUR)
    img = P.draw_world(g, surface, tree, veto, title)
    d = ImageDraw.Draw(img)
    if veto:                                                  # the guarded columns end at the spawn's
        sx = (P.SPAWN_X + 1) * P.PX
        for y in range(26 + surface[P.SPAWN_X] * P.PX, 26 + ROWS * P.PX, 6):
            d.line([sx, y, sx, y + 3], fill=(252, 208, 46))
    for (cx, cy, col) in runners:
        x, y = cx * P.PX, 26 + cy * P.PX
        d.ellipse([x - 5, y - 5, x + 5, y + 5], outline=col, width=2)
    return img


def barrier_scene(out):
    tree = P.N.load(P.UM + "BrazilianPlumTreeTile.png")
    w, h = int(P.TREE["Width"]), int(P.TREE["Height"])
    joined = Image.new("RGBA", (w * 16, (h - 1) * 16 + 18), (0, 0, 0, 0))
    for ty in range(h):
        th = 18 if ty == h - 1 else 16
        for tx in range(w):
            joined.alpha_composite(tree.crop((tx * 18, ty * 18, tx * 18 + 16, ty * 18 + th)), (tx * 16, ty * 16))
    small = joined.resize((joined.width // 2, joined.height // 2), Image.NEAREST)
    P.SPAWN_X = SPAWN
    a, surface = P.world()
    b = [row[:] for row in a]
    rng_a, rng_b = random.Random(7), random.Random(7)
    # smCallBack: the good runner, then the evil one, each from the top along (3, 5) or (-3, 5): here the Hallow's from column 34
    # going right, the evil one from beyond the spawn going left, into the guarded columns
    good = [34.0, -4.0, 0.6]
    evil = [96.0, -4.0, -0.6]
    frames = []
    for t in range(90):
        runners = []
        if 4 <= t < 34:
            for _ in range(2):
                for r, to, veto_side, col in ((good, TO_HALLOW, False, (86, 196, 226)), (evil, TO_EVIL, True, (190, 120, 240))):
                    r[0] += r[2]
                    r[1] += 1.0
                    sweep(a, r[0], r[1], to, False)
                    sweep(b, r[0], r[1], to, veto_side)
            runners = [(good[0], good[1], (86, 196, 226)), (evil[0], evil[1], (190, 120, 240))]
        if t >= 38:
            spread(a, False, rng_a, 220)
            spread(b, True, rng_b, 220)
        phase = "Hardmode begins: the Hallow's swath, then the evil one" if t < 38 else "then Hardmode's spread (sped up)"
        top = draw(a, surface, small, False, "Without the tree: " + phase, runners)
        bot = draw(b, surface, small, True, "With the umbuzeiro: evil stops at its columns (to the spawn's); the Hallow goes on", runners)
        img = Image.new("RGBA", (top.width, top.height * 2 + 6), (14, 16, 24, 255))
        img.alpha_composite(top, (0, 0))
        img.alpha_composite(bot, (0, top.height + 6))
        frames.append(img)
    frames += [frames[-1]] * 8
    P.save_gif(frames, out, tpf=6)


def cog_scene(v, out):
    """The Bronze Cog (6 x 6, its rim on the two middle tiles of its bottom row) on vanilla grass: 0.63.0 (as its sheet sits)
    and 0.63.1 (DrawYOffset 2: its lowest teeth on the block's top edge)."""
    sheet = Image.open("Content/Coghaven/Tiles/BronzeCogTile.png").convert("RGBA")
    size = 6
    cog = Image.new("RGBA", (size * 16, size * 16), (0, 0, 0, 0))
    for ty in range(size):
        for tx in range(size):
            cog.alpha_composite(sheet.crop((tx * 18, ty * 18, tx * 18 + 16, ty * 18 + 16)), (tx * 16, ty * 16))
    ground = ground_strip(v, 160)
    img = Image.new("RGBA", (2 * 300 + 24, 196), (14, 16, 24, 255))
    for side, (dy, title) in enumerate(((0, "0.63.0: its teeth 2 px above the block"), (2, "0.63.1: DrawYOffset 2, on the block"))):
        lane = Image.new("RGBA", (160, 130), (30, 36, 58, 255))
        gy = 104
        lane.alpha_composite(ground.crop((0, 0, 160, 26)), (0, gy))
        lane.alpha_composite(cog, ((160 - cog.width) // 2, gy - cog.height + dy))
        lane = lane.crop((30, 64, 130, 116)).resize((300, 156), Image.NEAREST)
        x0 = 8 + side * (300 + 8)
        img.alpha_composite(lane, (x0, 32))
        P.label(img, (x0, 8), title, 13)
    img.save(out)
    print(out, img.size)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vanilla", required=True)
    ap.add_argument("--only", default="ground,barrier,cog")
    a = ap.parse_args()
    only = set(a.only.split(","))
    if "cog" in only:
        cog_scene(a.vanilla, OUT + "coghaven-bronze-cog-ground.png")
    if "ground" in only:
        ground_scene(a.vanilla, OUT + "npcs-ground-contact.gif")
    if "barrier" in only:
        barrier_scene(OUT + "secrets-umbuzeiro-barrier.gif")


if __name__ == "__main__":
    main()
