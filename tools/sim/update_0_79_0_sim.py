"""D5 proofs for Cogpunk 0.79.0: the Salamancer's leap at somebody on a catwalk, the slow motion before her last light, the Blob, and a grab that holds in a slow
motion. As in 0.75.0's (update_0_75_0_sim.py, whose place, light and drawing this uses) nothing moves by itself: every position, state, shot and hit was written
down tick by tick by the mod's own code on a dedicated server (tools/server-test --only facility --record; COGTEST_PART=leap, blob, melts and attacks). Run from the repo root:

    python -P tools/sim/update_0_79_0_sim.py --trace DIR --vanilla DIR [--bench EXE] [--only leap,blob,...] [--out DIR] [--contacts DIR]

Writes docs/media/2026-12-26_*:
    boss-salamancer-leap-grab.gif      up at the high catwalk: dodged; then caught, down with them, shaken, thrown
    facility-blob-hunt.gif             the Blob after somebody: a leap they run under, one they don't; what they do in it; out
    facility-blob-teleport.gif         it melts and is where they are running to: they turn round in time; the second time they shoot their way out, for good
    facility-blob-frames.png           every frame of it
    boss-salamancer-last-charge.gif, boss-salamancer-omega-beam.gif    (update_0_78_0_sim.py's, with the slow motion: --only charge,beam, --bench)

Left out: sound, the planes' parallax, part of the dust.
"""
import argparse
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update_0_75_0_sim as f  # noqa: E402
import update_0_77_0_sim as g  # noqa: E402
import update_0_78_0_sim as h  # noqa: E402
from update_0_75_0_sim import NPCS, S, TPF, Place, Shot, Walker, add, blit, cached, consts, draw_shot, events, fight, halo, lit, rows_of, sheet, shot_lights, snap, words  # noqa: E402

DATE = "2026-12-26"
SCENES = {}
GREEN, RED, WHITE = (178, 240, 0), (255, 90, 90), (255, 255, 255)
B = consts(NPCS + "BlobRigData.cs", NPCS + "Blob.cs")
BT = f.base.tables(NPCS + "BlobRigData.cs")
LAYERS = {"Gel": "_Gel", "Body": "", "Skin": "_Skin", "Glow": "_Glow"}


def scene(fn):
    SCENES[fn.__name__.replace("scene_", "").replace("_", "-")] = fn
    return fn


# ================================================================================================
# the leap
# ================================================================================================
@scene
def scene_leap(args):
    state = {"life": 400}

    def each(sh, n, was, row):
        p = row["p"][0]
        sh.prey = (p[0], p[1] - 21)
        if n and n["phase"] == "Bite" and n["a"][2] == 2 and int(n["a"][1] - n["a"][3]) == S["StrikeAt"] and was["a"][1] != n["a"][1]:
            state["life"] -= 180                                 # 225 through 60 defense, in Expert
            x, y = f.grip_of(n)
            sh.numbers.append((x, y - 50, 60, "180", RED))
        if p[13] == 2:
            state["air"] = (p[0], p[1])
        elif "air" in state:
            f.splash(sh, state["air"][0], state["air"][1] - 8, 34)
            sh.shake = 4
            state.pop("air")

    def note(sh, row, n, k):
        words(sh.img, 14, 10, "Life %d" % state["life"], (255, 120, 120), 16, centre=False)
        if n and n["phase"] == "Bite":
            step = int(n["a"][2])
            words(sh.img, sh.img.width / 2, 12, ("she sits down for a leap", "", "caught", "she shakes them", "and throws them", "missed: hit her")[min(5, step)], WHITE, 16)
    fight("leap", args, [(14, 150, 29, 60, 58, 37), (226, 440, 29, 60, 58, 37)], "boss-salamancer-leap-grab", titles=note, focus=(60, 60, 760, 520), each=each)


# ================================================================================================
# the Blob (Blob.PreDraw, Blob.UpdateVisuals)
# ================================================================================================
def layer(name, frame, flip, light=None):
    """One of its layers in one frame, whole: the picture, and where its origin is in it."""
    def make():
        boxes = [BT[name + "Parts"][j * 7:j * 7 + 7] for j in range(BT[name + "At"][frame], BT[name + "At"][frame + 1])]
        if not boxes:
            return None
        left, top = max(q[5] for q in boxes), max(q[6] for q in boxes)
        im = Image.new("RGBA", (left + max(q[3] - q[5] for q in boxes), top + max(q[4] - q[6] for q in boxes)))
        for page, x, y, w, hh, ox, oy in boxes:
            im.alpha_composite(sheet(NPCS + "Blob" + LAYERS[name] + ("_Page%d" % page if page else "")).crop((x, y, x + w, y + hh)), (left - ox, top - oy))
        im = lit(im, light) if light else im
        return (ImageOps.mirror(im), im.width - left, top) if flip else (im, left, top)
    return cached(("blob", name, frame, flip, light), make)


def lay(img, name, frame, x, y, flip, light=None, k=1.0):
    got = layer(name, frame, flip, light)
    if got and k > 0:
        im, ox, oy = got
        blit(img, im, x - ox, y - oy, alpha=k)


def sink_of(frame):
    names = [(n, int(B[n])) for n in ("Leap", "Form")]
    return 0 if any(a <= frame < a + int(B[n + "Frames"]) - (4 if n == "Form" else 0) for n, a in names) else 2


def core_of(b):
    return b["x"] + BT["CoreX"][b["f"]] * (1 if b["d"] < 0 else -1), b["y"] + BT["CoreY"][b["f"]]


def stream(sh, b, run):
    """Blob.DrawStream."""
    tex = sheet(NPCS + "BlobDrop")
    fx, fy, tx, ty = b["left"][0], b["left"][1] - 10, b["x"], b["y"] - 48
    ln = math.hypot(tx - fx, ty - fy) or 1
    sx, sy, high = -(ty - fy) / ln, (tx - fx) / ln, max(16, min(60, ln * 0.12))
    for k in range(16):
        late, spread, rise = k / 16 * 0.45, math.sin(k * 12.9898), 0.4 + 0.6 * abs(math.sin(k * 4.23))
        for n in (2, 1, 0):
            p = max(0.0, min(1.0, (run - late) / 0.55 - n * 0.05))
            if p <= 0 or p >= 1:
                continue
            e, arc = p * p * (3 - 2 * p), math.sin(p * math.pi)
            x, y = sh.at(fx + spread * 44 + (tx - fx - spread * 44) * e + sx * spread * 26 * arc, fy + (ty - fy) * e + sy * spread * 26 * arc - high * rise * arc)
            c, r = k % 3 * 34, (k + int(b["a"][1]) // 3) % 4 * 34
            blit(sh.img, cached(("drop", c, r), lambda: tex.crop((c, r, c + 32, r + 32))), round(x) - 16, round(y) - 16, alpha=1.0 if n == 0 else 0.45 - 0.15 * n)


THICK, FILM, FILM_HELD = 0.62, 0.24, 0.10
HELD_LIGHT = tuple(int(255 * v * 0.92) for v in (0.95, 0.98, 0.62))      # the light at its seat, a tile from where it burns (the hall's own moving lights are all green here)


def draw_blob(sh, b, under):
    """`under`: its first drawing in a frame, behind the shots and the players."""
    phase, t = b["phase"], b["a"][1]
    if not under and (phase == "Flow" or phase == "Form" and t < 10):
        stream(sh, b, ((B["FlowTicks"] if phase == "Form" else 0) + t) / (B["FlowTicks"] + 10))
    if phase == "Flow":
        return
    frame, flip = b["f"], b["d"] > 0
    x, y = sh.at(b["x"], b["y"])
    x, y = round(x), round(y) + sink_of(frame)
    here = sh.colour(b["x"], b["y"] - 40)
    if phase == "Hold":
        here = tuple(max(a, c) for a, c in zip(here, HELD_LIGHT))
    light = tuple(v // 8 * 8 + 7 for v in sh.lift(here, 0.35))
    fade = max(0.0, min(1.0, (B["DyingTicks"] - t) / 22)) if phase == "Dying" else 1.0
    film = FILM + (FILM_HELD - FILM) * min(1.0, t / 24) if phase == "Hold" else FILM
    if under:
        lay(sh.img, "Gel", frame, x, y, flip, light, round((THICK - film) / (1 - film) * fade, 2))
        return
    if phase == "Leap":
        for k in (2, 1):
            lay(sh.img, "Glow", frame, round(x - b["vx"] * k * 1.7), round(y - b["vy"] * k * 1.7), flip, k=0.34 - 0.10 * k)
    lay(sh.img, "Gel", frame, x, y, flip, light, round(film * fade, 2))
    lay(sh.img, "Body", frame, x, y, flip, light, fade)
    lay(sh.img, "Skin", frame, x, y, flip, light, fade)
    lay(sh.img, "Glow", frame, x, y, flip, None, fade)
    beat = 0.80 + 0.20 * math.sin(sh.clock / 60 * (11 if phase in ("Hold", "Dying") else 4))
    size = int(60 + 3 * t if phase == "Form" else 124) // 4 * 4
    burns = max(0.0, min(1.0, (64 - t) / 24)) if phase == "Dying" else 1.0
    cx, cy = sh.at(*core_of(b))
    add(sh.img, halo(size, size, (210, 130, 20)), (cx - size / 2, cy - size / 2), round(0.42 * beat * burns, 1))


def spray(sh, x, y, count, wide, up):
    """Blob.Splash."""
    for k in range(count):
        off = sh.rng.uniform(-wide, wide)
        if k % 3 == 0:
            sh.mote(x + off, y - sh.rng.uniform(0, 6), off * 0.05, -sh.rng.uniform(0.3, 1) * up)
        else:
            sh.motes.append([x + off, y - sh.rng.uniform(0, 6), off * 0.07, -sh.rng.uniform(0.4, 1) * up, 36, 36, "splash", 0, 1.4, 0.3])


def blob_moments(sh, b, was, state):
    phase, t, x, y = b["phase"], int(b["a"][1]), b["x"], b["y"]
    if phase == "Leap":
        if t == 1 and b["vy"] < -2:
            spray(sh, x, y, 16, 50, 4)
        if t % 3 == 0:
            sh.motes.append([x + sh.rng.uniform(-26, 26), y - 16, 0, 1, 30, 30, "splash", 0, 1.1, 0.3])
    elif phase == "Splat" and t == 1:
        spray(sh, x, y, 34, 76, 7)
        sh.shake = max(sh.shake, 3)
    elif phase == "Melt":
        spray(sh, x, y, 2, 70, 2)
    elif phase == "Form" and t < B["BallTicks"]:
        for _ in range(2):
            a = sh.rng.uniform(0, math.tau)
            sh.mote(x + math.cos(a) * 74, y - 48 + math.sin(a) * 62, -math.cos(a) * 3.7, -math.sin(a) * 3.1, 20)
    elif phase == "Hold":
        if t == 1:
            spray(sh, x, y - 40, 20, 50, 4)
        if t % 4 == 0:
            sh.mote(x + sh.rng.uniform(-44, 44), y - sh.rng.uniform(70, 108), 0, -sh.rng.uniform(0.4, 1.1))
    elif phase == "Spit" and t == B["SpitAt"]:
        spray(sh, x, y - 84, 24, 26, 8)
        sh.shake = max(sh.shake, 3)
    elif phase == "Dying":
        if t < 35 and t % 7 == 1:
            spray(sh, x, y - 60, 5, 40, 3)
        elif t == 35:
            spray(sh, x, y - 40, 60, 70, 9)
            sh.shake = 6
    if was and was["l"] > b["l"] and phase != "Dying":
        inside = phase in ("Hold", "Spit")
        sh.numbers.append((x + sh.rng.uniform(-26, 26), y - 104, 30, str(int(was["l"] - b["l"])), (190, 190, 190) if inside else (255, 160, 80)))


def eaten(sh, row, state):
    """BlobVictim.Eaten and the stain: what the held player loses."""
    p = row["p"][0]
    state["in"] = state.get("in", 0) + 1 if p[16] else 0
    if p[16] and state["in"] % B["DigestEvery"] == 0:
        state["life"] -= 7
        sh.numbers.append((p[0], p[1] - 52, 34, "7", RED))
    state["stain"] = 300 if p[16] else max(0, state.get("stain", 0) - 1)
    if state["stain"] > 0 and sh.clock % 30 == 0:
        state["life"] -= 5
        sh.numbers.append((p[0] + 12, p[1] - 44, 34, "5", (200, 230, 60)))


def blob_scene(name, args, cuts, file, note, focus, zoom=1):
    place, rows, frames = Place(args), rows_of(name, args), []
    state = {"life": 500}
    for a, b, x0, y0, w, hh in cuts:
        sh, who, old, was = Shot(place, x0, y0, w, hh), Walker(), rows[a - 1] if a else None, None
        for k in range(a, min(b, len(rows))):
            row = rows[k]
            n = next((q for q in row["n"] if q["k"] == "Blob"), None)
            if n:
                blob_moments(sh, n, was, state)
            eaten(sh, row, state)
            events(sh, row, old)
            who.tick(row["p"][0])
            sh.tick()
            if (k - a) % TPF == 0:
                lamp = 0.0 if not n else 0.2 if n["phase"] == "Flow" else 0.62
                p = row["p"][0]
                sh.begin(shot_lights(row) + ([(*core_of(n), lamp)] if n else []) + ([(p[0], p[1] - 21, 0.80)] if p[16] else []))
                if n:
                    draw_blob(sh, n, True)
                for q in row["q"]:
                    draw_shot(sh, q, sh.clock, None)
                who.draw(sh, p, rgb=tuple(max(a, c) for a, c in zip(sh.colour(p[0], p[1] - 24), HELD_LIGHT)) if p[16] else None)
                if n:
                    draw_blob(sh, n, False)
                note(sh, row, n, k, state)
                sh.end()
            old, was = row, n
        frames += sh.frames
    if zoom > 1:
        frames = [q.resize((q.width * zoom, q.height * zoom), Image.NEAREST) for q in frames]
        focus = tuple(v * zoom for v in focus)
    g.SLACK[file] = 12
    g.save(frames, file, args, focus)


@scene
def scene_blob(args):
    def note(sh, row, n, k, state):
        words(sh.img, 8, 6, "Life %d" % state["life"], (255, 120, 120), 13, centre=False)
        if state.get("stain"):
            words(sh.img, 8, 22, "Corrosive Stain", GREEN, 11, centre=False)
        if n:
            words(sh.img, sh.img.width / 2, 8, {"Wind": "down on itself: a leap", "Hold": "in it: your shots count half", "Spit": "out"}.get(n["phase"], ""), WHITE, 13)
    blob_scene("blob", args, [(14, 560, *view_of("blob", args, 14, 560, 36))], "facility-blob-hunt", note, (30, 30, 520, 250), zoom=2)


@scene
def scene_melts(args):
    def note(sh, row, n, k, state):
        words(sh.img, 8, 6, "Life %d" % state["life"], (255, 120, 120), 13, centre=False)
        if n:
            words(sh.img, sh.img.width / 2, 8, {"Melt": "it melts...", "Flow": "...runs ahead...", "Form": "...and is where you are running to", "Hold": "in it", "Dying": "killed from inside"}.get(n["phase"], ""), WHITE, 14)
    blob_scene("melts", args, [(8, 350, *view_of("melts", args, 8, 350, 58))], "facility-blob-teleport", note, (30, 30, 800, 250))


def view_of(name, args, a, b, wide):
    """A still camera that has all of it in the picture: its left column on the facility's own map, its top row, its size."""
    import json
    area = json.load(open(os.path.join(args.trace, "names_facility.json")))
    place = Place(args)
    rows = rows_of(name, args)[a:b]
    xs = [q["x"] / 16 for r in rows for q in r["n"] if q["k"] == "Blob"] + [r["p"][0][0] / 16 for r in rows]
    mid = (min(xs) + max(xs)) / 2
    left = int(mid - wide / 2) - place.ax
    if place.flip:
        left = place.aw - left - wide
    return left, 5, wide, 16


@scene
def scene_blob_frames(args):
    """Every frame of it, by its movements."""
    names = ("Idle", "Creep", "Wind", "Leap", "Splat", "Melt", "Form", "Gulp", "Hold", "Spit", "Dying")
    say = {"Idle": "at rest", "Creep": "creeping", "Wind": "before a leap", "Leap": "in the air", "Splat": "down", "Melt": "melting", "Form": "drawing itself together", "Gulp": "over somebody", "Hold": "somebody in it", "Spit": "throwing them out", "Dying": "its end"}
    cw, ch, cols = 236, 164, 7
    rows = [(n, [int(B[n]) + k for k in range(int(B[n + "Frames"]))]) for n in names]
    lines = []
    for n, fr in rows:
        for k in range(0, len(fr), cols):
            lines.append((say[n] if k == 0 else "", fr[k:k + cols]))
    out = Image.new("RGBA", (cw * cols, sum(ch + (22 if t else 0) for t, _ in lines)), (30, 34, 42, 255))
    y = 0
    for t, fr in lines:
        if t:
            words(out, 8, y + 3, t, (223, 185, 78), 14, centre=False)
            y += 22
        d = ImageDraw.Draw(out)
        d.rectangle((0, y + ch - 14, out.width, y + ch), fill=(52, 57, 67, 255))
        for k, q in enumerate(fr):
            x = k * cw + cw // 2
            for name, a in (("Gel", 0.62), ("Body", 1), ("Skin", 1), ("Glow", 1)):
                lay(out, name, q, x, y + ch - 14 + sink_of(q), False, None, a)
        y += ch
    path = "%s/%s_facility-blob-frames.png" % (args.out, DATE)
    out.convert("RGB").save(path, optimize=True)
    print(path, out.size)


@scene
def scene_grab(args):
    """Horacio's grab with time slowed to a fifth from the moment he has them (--trace: --only grabs --record)."""
    import update_0_72_0_sim as old
    old.base.DATE = DATE
    old.grabs(args, ("grab_horacio",), "boss-grab-in-slow-motion", "Time at a fifth of its speed: he still has you")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--trace")
    p.add_argument("--vanilla")
    p.add_argument("--bench")
    p.add_argument("--only")
    p.add_argument("--out", default="docs/media")
    p.add_argument("--contacts")
    args = p.parse_args()
    f.base.DATE = DATE
    f.base.ARGS = f.last.now.night.ARGS = args
    random.seed(3)
    for name in (args.only.split(",") if args.only else SCENES):
        (SCENES.get(name) or h.SCENES[name])(args)


if __name__ == "__main__":
    main()
