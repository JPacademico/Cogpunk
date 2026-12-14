"""Source for the Armored Beetle (D4), 0.38.0 (user, 2026-12-14: "make a variant of the rhino beetle with some armor plates called
"armored beetle" that should spawn on the fundamental ruins"). Run from the repo root:

    python -P art/secrets/make_armored_beetle_art.py [--preview FILE]

The Rhino Beetle's own model (art/jungle/make_rhino_beetle_art.py: its rig, parts, poses and frames, so the RigData and every
animation are the Rhino Beetle's) under armour the ruins' builders would have made (my calls): three lamellar plates of dark steel
riveted across the elytra, the rear one first so each plate in front overlaps and shadows the one behind it, each rimmed along
its bottom with a band of gilt (the Nagas' gold); a steel cap over the pronotum with the same gilt rim and a brass bolt; a steel
collar round the root of the great horn. The plates sit in the shell's own space (stable pixels, D4 rule 17): lit by the shell's
dome, they ride the elytra when they lift for flight (the far elytron's a step darker). The spore-green vein of the jungle beetle
becomes a glyph engraved in the middle plate glowing the ruins' violet (aether: the light the Nagas step out of), as does the glint
in its eye. The moss on the rear slope below the plates stays.

Outputs:
    Content/Secrets/Ruins/NPCs/ArmoredBeetle.png, _Far.png, _Near.png, _Glow.png   grid sheets in the Rhino Beetle's cells
                                                                                     (RhinoBeetleRigData: the same frames)
    Content/Secrets/Ruins/Gores/ArmoredBeetle_GoreHorn.png, _GoreShell.png, _GoreLeg.png, _GorePlate.png
"""
import argparse
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "jungle"))
sys.path.insert(0, os.path.join(HERE, "..", "oldbrasstown"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
sys.path.insert(0, os.path.join(HERE, "..", "mecharmy"))
import make_rhino_beetle_art as rb  # noqa: E402
from westbots import RAMP, Xf, Poly, Ellipse, Canvas, dome, P, finish, OK, IV, D, H  # noqa: E402
from rig import Minus, bolt  # noqa: E402
from make_trashtr0m_art import export, to_image  # noqa: E402
from make_mecharmy_art import fit_cell, grid_layer  # noqa: E402

OUT = "Content/Secrets/Ruins/"
ST, GI, BR, A, V = RAMP["steel"], RAMP["gilt"], RAMP["brass"], RAMP["aether"], RAMP["verd"]

CX, CY, RX, RY = rb.SHELL
CUT = CY + 3.2                                   # the plates stop above the shell's bottom rim (the epipleura stays bare)
SLANT = -0.22                                    # the plates' seams lean back towards the top (the dome turning away)
PLATES = ((10.4, 17.4), (3.2, 9.4), (-4.4, 2.2))  # rear, middle, front: a pixel of shell between each, its seam
GLYPH_AT = (6.4, -11.6)                          # on the middle plate: the RUNE pattern of the jungle beetle, now a glyph


def intersect(a, b):
    return Minus(a, Minus(a, b))


def band(x0, x1):
    top, bot = CY - RY - 3.0, CUT
    return Poly([(x0 + SLANT * (top - CY), top), (x1 + SLANT * (top - CY), top), (x1 + SLANT * (bot - CY), bot),
                 (x0 + SLANT * (bot - CY), bot)])


def plate_shade(depth):
    base = dome(CX - 3.6, CY - 4.2, 12.5, lo=2, hi=7, gain=1.75, bias=-0.12, fixed=True, dither=0.22)

    def shade(i):
        k = base(i)
        if i.ly >= CUT - 2.0:
            return 0                                 # the gilt rim is painted over this row afterwards (a placeholder)
        return max(2, k - depth)
    return shade


def plates(cv, X, post, depth=0, rims=True):
    """The three plates over a shell (closed: X the shell's transform; lifted: the elytron's), rear first. Returns each plate's
    interior (rig px), front plate last; the gilt rims (each plate's bottom inner row, lit on the left and a step down to the
    right) go into `post`, painted after finish() so its despeckle can't nibble them."""
    shell = Ellipse(CX, CY, RX + 0.5, RY + 0.5)
    inners = []
    for (x0, x1) in PLATES:
        shape = intersect(band(x0, x1), shell)
        inner = cv.part(X, shape, "steel", plate_shade(depth), shadow=(1, 1), depth=0, rust=0.0)
        rim = [q for q in inner if cv.px.get(q) == ST[0]]
        if rim and not rims:
            for q in rim:
                cv.put(q[0], q[1], ST[2])                        # a lifted elytron: the rim foreshortens to a blot, so none
        elif rim:
            xs = sorted(q[0] for q in rim)
            for q in rim:
                t = (q[0] - xs[0]) / max(1, xs[-1] - xs[0])
                cv.put(q[0], q[1], ST[3])                        # until the rim is painted
                post.append((q[0], q[1], GI[max(2, (6 if t < 0.34 else 5 if t < 0.67 else 4) - depth * 2)]))
        inners.append(inner)
    return inners


def pronotum_cap(cv, F, post):
    """A steel cap over the pronotum's top two-thirds, its gilt rim along the bottom (painted after finish, `post`)."""
    cx, cy, rx, ry = rb.PRONOTUM
    shape = intersect(Ellipse(cx, cy, rx + 0.5, ry + 0.5), Poly([(cx - 9, cy - 9), (cx + 9, cy - 9), (cx + 9, cy + 1.4), (cx - 9, cy + 1.4)]))
    base = dome(cx - 2.4, cy - 3.2, 7.6, lo=3, hi=7, gain=1.5, bias=-0.1, fixed=True, dither=0.2)

    def shade(i):
        return 0 if i.ly >= cy + 0.6 else base(i)
    inner = cv.part(F, shape, "steel", shade, shadow=(1, 1), rust=0.0)
    mid_x = P(F, (cx, cy))[0]
    for q in inner:
        if cv.px.get(q) == ST[0]:
            cv.put(q[0], q[1], ST[3])
            post.append((q[0], q[1], GI[5] if q[0] < mid_x else GI[4]))
    return inner


def horn_collar(cv, Hx):
    """A steel collar a third of the way up the great horn: a band across it, lit along its top edge."""
    (ax, ay, ar), (bx, by, br) = rb.CEPHALIC[0], rb.CEPHALIC[1]
    dx, dy = bx - ax, by - ay
    ln = math.hypot(dx, dy)
    ux, uy = dx / ln, dy / ln
    nx, ny = -uy, ux
    pts = []
    for t, side in ((0.30, 1), (0.62, 1), (0.62, -1), (0.30, -1)):
        r = ar + (br - ar) * t + 0.8
        pts.append((ax + dx * t + nx * r * side, ay + dy * t + ny * r * side))
    inner = cv.part(Hx, Poly(pts), "steel", lambda i: 6 if i.ly < ay + dy * 0.4 else 4, rust=0.0)
    return inner


def elytron_xf(T, angle, depth):
    off = (rb.FAR[0], rb.FAR[1]) if depth else (0, 0)
    hx, hy = rb.HINGE[0] + off[0], rb.HINGE[1] + off[1]
    return T.then(Xf.pose(-angle, (hx, hy), (0.0, 0.0))).then(Xf(0.86, 0.0, 0.0, 0.5, hx * (1 - 0.86), hy * (1 - 0.5))), off


def frame(p):
    """The Rhino Beetle's frame (rb.frame, step for step) with the armour on: plates after the shell or the lifted elytra, the
    cap after the pronotum, the collar after the head."""
    far, mid, near, glow = Canvas(), Canvas(), Canvas(), Canvas()
    post = []
    ox, oy = p.shudder, p.bob
    T = Xf.pose(0.0, (0.0, 0.0), (float(ox), float(oy)))
    F = Xf.pose(0.0, (0.0, 0.0), (float(ox), float(oy + p.front)))
    flying = p.elytra is not None
    for key, fk in (("f", "ff"), ("m", "fm"), ("h", "fh")):
        hx, hy = rb.HIPS[key]
        rb.leg(mid if flying else far, key, (hx + rb.FAR[0] + ox, hy + rb.FAR[1] + oy), rb.REST[key] + rb.FAR[0], p.feet[fk], 1)
    if p.wing is not None:
        rb.wing(far, T, p.wing[0] - 6.0, 1, p.wing[1])
    el = None
    shell_plates = None
    if flying:
        rb.elytron(mid, T, p.elytra + 4.0, 1)
        E1, off = elytron_xf(T, p.elytra + 4.0, 1)              # the far elytron's shell is offset by FAR in its own space
        plates(mid, E1.then(Xf.pose(0.0, (0.0, 0.0), (float(off[0]), float(off[1])))), post, depth=1, rims=False)
        rb.abdomen(mid, T)
        sh = set()
    else:
        sh = rb.shell(mid, glow, T, p)
        shell_plates = plates(mid, T, post)
    rb.pronotum(mid, F)
    pronotum_cap(mid, F, post)
    rb.thoracic(mid, F)
    Hx, _ = rb.head(mid, far, F, p)
    horn_collar(mid, Hx)
    if flying:
        el = rb.elytron(mid, T, p.elytra, 0)
        shell_plates = plates(mid, el[1], post, rims=False)
    for key, nk in (("f", "nf"), ("m", "nm"), ("h", "nh")):
        hx, hy = rb.HIPS[key]
        rb.leg(mid if flying else near, key, (hx + ox, hy + oy), rb.REST[key], p.feet[nk], 0)
    if p.wing is not None:
        rb.wing(near, T, p.wing[0], 0, p.wing[1])
    for cv in (far, mid, near):
        finish(cv)
    for (x, y, col) in post:
        if mid.px.get((x, y)) in ST[1:]:                         # still the plate (a shadow may have darkened it a step)
            mid.put(x, y, col)
    stamps(mid, glow, T, F, Hx, sh, el, shell_plates)
    return far, mid, near, glow, Hx.fwd(rb.HORN_TIP)


def stamps(mid, glow, T, F, Hx, sh, el, shell_plates):
    """After finish(): a glint on each plate's lit shoulder, a brass bolt low on each plate, the glyph on the middle plate (glowing
    the ruins' violet while the shell is closed, dim while it is open), the moss under the plates, the horn's glint, the eye."""
    X = T if sh else (el[1] if el is not None else T)
    if shell_plates:
        for k, inner in enumerate(shell_plates):
            x0, x1 = PLATES[k]
            mx = (x0 + x1) * 0.5
            for (px_, py_, col) in ((x0 + 1.6, CY - RY + 2.2, ST[8]), (x0 + 2.6, CY - RY + 1.6, ST[8]), (x0 + 1.6, CY - RY + 3.2, ST[7])):
                q = P(X, (px_ + SLANT * (py_ - CY), py_))
                if q in inner:
                    mid.put(q[0], q[1], col)
            if k != 1:
                bolt(mid, X, (mx + SLANT * (CUT - 2.6 - CY) - 0.5, CUT - 2.6), "brass", inner)
        middle = shell_plates[1]
        c = P(X, GLYPH_AT)
        for (dx, dy) in rb.RUNE:
            q = (c[0] + dx, c[1] + dy)
            if q not in middle:
                continue
            if sh:
                col = A[3] if (dx, dy) == (0, 0) else (A[2] if dx == 0 else A[1])
                mid.put_glow(q[0], q[1], col)
                glow.put_glow(q[0], q[1], col)
            else:
                mid.put(q[0], q[1], A[1] if (dx, dy) != (0, 0) else A[2])
    if sh:
        c = P(T, rb.CORAL_AT)
        for (dx, dy, k) in rb.CORAL:
            q = (c[0] + dx, c[1] + dy + 1)
            if q in sh and mid.px.get(q) in OK:
                mid.put(q[0], q[1], V[k])
    pron_gloss = ((-11.6, -14.4, ST[8]), (-10.6, -15.0, ST[8]), (-12.4, -13.4, ST[7]))
    for (x, y, col) in pron_gloss:
        q = P(F, (x, y))
        if mid.px.get(q) in ST:
            mid.put(q[0], q[1], col)
    for (x, y, col) in ((-20.2, -14.0, IV[3]), (-20.2, -15.0, H[5]), (-19.4, -11.0, H[5])):
        q = P(Hx, (x, y))
        if mid.px.get(q) in (H[2], H[3]):
            mid.put(q[0], q[1], col)
    e = P(Hx, (-14.4, -8.2))                                   # the eye: glossy black, the ruins' violet glinting in it
    for (dx, dy, col) in ((0, 0, D[1]), (1, 0, D[0]), (0, 1, D[0]), (1, 1, D[0])):
        mid.put(e[0] + dx, e[1] + dy, col)
    mid.put_glow(e[0], e[1], A[3])
    glow.put_glow(e[0], e[1], A[3])


def crop(px):
    xs = [x for (x, _) in px]
    ys = [y for (_, y) in px]
    x0, y0 = min(xs), min(ys)
    return to_image(px, x0, y0, max(xs) - x0 + 1, max(ys) - y0 + 1)


def gores():
    far, mid, near, glow, _ = frame(dict(rb.FRAMES)["Walk0"])
    plate = {q: c for q, c in mid.px.items() if c in ST or c in GI or c in BR}
    plate = {q: c for q, c in plate.items() if 2 <= q[0] <= 9 and q[1] <= -4}
    return {"ArmoredBeetle_GoreHorn": crop({q: c for q, c in mid.px.items() if q[0] <= -13 and q[1] <= -3}),
            "ArmoredBeetle_GoreShell": crop({q: c for q, c in mid.px.items() if q[0] >= -3}),
            "ArmoredBeetle_GoreLeg": crop({q: c for q, c in near.px.items() if q[0] >= 2}),
            "ArmoredBeetle_GorePlate": crop(plate)}


def export_all():
    rhino = [rb.frame(p) for _, p in rb.FRAMES]
    cell = fit_cell([fr[:3] for fr in rhino])              # the Rhino Beetle's cells: its RigData serves both
    frames = [frame(p) for _, p in rb.FRAMES]
    own = fit_cell([fr[:3] for fr in frames])
    if own[0] > cell[0] or own[1] > cell[1]:
        raise SystemExit("the armour grows the cell %s past the Rhino Beetle's %s" % (own, cell))
    for suffix, idx in (("_Far", 0), ("", 1), ("_Near", 2)):
        export(grid_layer([fr[idx] for fr in frames], cell), OUT + "NPCs/ArmoredBeetle%s.png" % suffix)
    export(grid_layer([fr[3] for fr in frames], cell, glow=True), OUT + "NPCs/ArmoredBeetle_Glow.png")
    for name, im in gores().items():
        export(im, OUT + "Gores/" + name + ".png")


def preview(path, scale=4):
    cw, ch = 64, 48
    cols = 6
    rows = (len(rb.FRAMES) + cols - 1) // cols
    sheet = Image.new("RGBA", (cw * cols, ch * rows * 2), (0, 0, 0, 0))
    for half, bg in ((0, (34, 40, 46, 255)), (1, (150, 170, 190, 255))):
        tile = Image.new("RGBA", (cw * cols, ch * rows), bg)
        for k, (n, p) in enumerate(rb.FRAMES):
            far, mid, near, _, _ = frame(p)
            t = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            for cv in (far, mid, near):
                t.alpha_composite(to_image(cv.px, -cw // 2 - 2, -ch + 4, cw, ch))
            tile.alpha_composite(t, ((k % cols) * cw, (k // cols) * ch))
        sheet.paste(tile, (0, half * ch * rows))
    sheet.resize((sheet.width * scale, sheet.height * scale), Image.NEAREST).save(path)
    print("preview", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    if a.preview:
        preview(a.preview)
    else:
        export_all()
