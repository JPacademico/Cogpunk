"""The cog-launchers' mechanism (D4), 0.84.0 (user: "improve the design of the cog launcher as it is cropping some cogs on the "reload animation""). Shared by the Cog-launcher
(make_cog_launcher_art.py) and the Runecog Launcher (art/cogcultists/runecog/make_runecog_weapons_art.py); each brings its Style.

A round drum with a window: the next cog turns in it. Two rails run out of it to a pair of claws that hold the cog to be shot. A slide on the rails throws it, runs back into the
drum, takes the next one by the hub and rolls it out into the claws, which give way and snap shut behind it; meanwhile another comes up in the window.

    frames(style)   the eight pictures of a use, {(x, y): (colour, glows)}: Fired, the slide coming back (2), the cog rolling out (3), into the claws, Loaded
Nothing is cut off: what is inside the drum is behind its rim, and `whole` refuses a picture that touches its cell's edge.
"""
import math

FRAMES = 8
LIGHT = (-0.62, -0.78)


class Style:
    """radius: the cog's; cog(angle): its pixels round (0, 0), {(x, y): (colour, glows)}; case, trim, tank, steel, grip: ramps (dark to light); dark: the drum's inside; glass: the
    window's light, or None."""

    def __init__(self, radius, cog, case, trim, tank, steel, grip, dark, vent, eye=None):
        self.r, self.cog, self.case, self.trim, self.tank, self.steel, self.grip, self.dark, self.vent, self.eye = radius, cog, case, trim, tank, steel, grip, dark, vent, eye
        self.drum = radius + 0.4                                                  # the drum's radius
        self.rail = radius + 0.9                                                  # how far the rails run from the middle line
        self.dx, self.cy = 3.4 + self.drum, self.drum + 4.0                       # its middle
        self.out = self.dx + self.drum + radius + 0.6                             # where the loaded cog sits
        self.w, self.h = int(math.ceil(self.out + radius + 4.0)), int(math.ceil(self.cy + self.drum + 5.5))


# what each picture shows: the cog in the claws or on its way (px from the claws, or None), the slide (px from the claws), how far the claws stand open, the one in the window (px
# under its middle), the kick (px back), the steam (0..3)
def steps(st):
    travel = st.out - st.dx
    return ((None, 3.0, 1.0, 0.0, 1, 1), (None, -4.5, 0.7, 0.0, 1, 2), (None, -10.0, 0.25, 0.0, 0, 3), (-travel * 0.78, None, 0.0, None, 0, 0), (-travel * 0.48, None, 0.15, 9.0, 0, 0),
            (-travel * 0.20, None, 0.75, 4.0, 0, 0), (1.0, None, 0.9, 1.0, 0, 0), (0.0, None, 0.0, 0.0, 0, 0))


def tone(ramp, level):
    return ramp[max(0, min(len(ramp) - 1, int(round(level * (len(ramp) - 1)))))]


def plate(px, inside, ramp, shade, box):
    """Fills a shape sampled 4 x 4 a pixel: `inside(x, y)`, `shade(x, y)` 0..1."""
    x0, y0, x1, y1 = box
    got = {}
    for y in range(int(y0), int(y1) + 1):
        for x in range(int(x0), int(x1) + 1):
            n = sum(inside(x + (i + 0.5) / 4, y + (j + 0.5) / 4) for i in range(4) for j in range(4))
            if n >= 8:
                got[(x, y)] = (tone(ramp, shade(x + 0.5, y + 0.5)), False)
    px.update(got)
    return got


def capsule(ax, ay, bx, by, r):
    dx, dy = bx - ax, by - ay
    n = dx * dx + dy * dy or 1e-6

    def inside(x, y):
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / n))
        return (x - ax - dx * t) ** 2 + (y - ay - dy * t) ** 2 <= r * r
    return inside


def claw(px, st, up, open_):
    """One of the two that hold the cog: from the rail's end round the cog's shoulder to a hooked point; `up` -1 or 1; open it swings away from the cog about its joint."""
    r, cx, cy = st.r, st.out, st.cy
    jx, jy = cx - r * 0.50, cy + up * st.rail
    a = math.radians(26) * open_ * up
    ca, sa = math.cos(a), math.sin(a)

    def back(x, y):                                                              # into the closed claw's space
        dx, dy = x - jx, y - jy
        return jx + dx * ca + dy * sa, jy - dx * sa + dy * ca

    def inside(x, y):
        x, y = back(x, y)
        dx, dy = x - cx, (y - cy) * up
        d, t = math.hypot(dx, dy), math.degrees(math.atan2(dy, dx))
        if not 26 <= t <= 120:
            return False
        thick = 2.1 * min(1.0, (t - 12) / 40)                                     # to a point at its tip
        return r + 0.25 <= d <= r + 0.25 + thick

    def shade(x, y):
        x, y = back(x, y)
        dx, dy = x - cx, y - cy
        d = math.hypot(dx, dy) or 1
        return 0.62 + 0.38 * ((dx * LIGHT[0] + dy * LIGHT[1]) / d) * (1 if d > r + 1.1 else -0.6)
    for q in list(px):                                                           # its shadow on the cog it holds
        x, y = back(q[0] + 0.5, q[1] + 0.5)
        dx, dy = x - cx, (y - cy) * up
        if r - 0.75 <= math.hypot(dx, dy) < r + 0.25 and 26 <= math.degrees(math.atan2(dy, dx)) <= 120:
            px[q] = (st.trim[1], False)
    got = plate(px, inside, st.trim, shade, (cx - r - 6, cy - r - 9, cx + r + 6, cy + r + 9))
    plate(px, lambda x, y: (x - jx) ** 2 + (y - jy) ** 2 <= 1.2, st.steel, lambda x, y: 0.75 if x + y < jx + jy else 0.35, (jx - 3, jy - 3, jx + 3, jy + 3))      # its joint
    return got


def gun(st, k):
    at, slide, open_, waits, kick, steam = steps(st)[k]
    px, cx, cy, r = {}, st.out, st.cy, st.r
    dx, R = st.dx, st.drum
    if slide is None:
        slide = at - r - 1.2
    sx = cx + slide
    # the rod and the slide, behind everything
    if sx > dx + 2:
        plate(px, lambda x, y: dx <= x <= sx and abs(y - cy) <= 1.0, st.steel, lambda x, y: 0.85 if y < cy else 0.35, (dx, cy - 2, sx, cy + 2))
    # the two rails
    for up in (-1, 1):
        y0 = cy + up * st.rail
        plate(px, lambda x, y: dx <= x <= cx - r * 0.3 and abs(y - y0) <= 0.95, st.steel, lambda x, y: 0.85 if y < y0 else 0.50, (dx, y0 - 2, cx, y0 + 2))
    if sx > dx + R * 0.55:
        plate(px, lambda x, y: abs(x - sx) <= 0.75 and abs(y - cy) <= r + 0.2, st.steel, lambda x, y: 0.95 if x < sx else 0.45, (sx - 2, cy - r - 1, sx + 2, cy + r + 1))
        plate(px, lambda x, y: abs(x - sx) <= 1.1 and abs(y - cy) <= 1.6, st.trim, lambda x, y: 0.85 if y < cy else 0.45, (sx - 3, cy - 3, sx + 3, cy + 3))
    # the cog in the claws, or on its way out of the drum
    if at is not None:
        ox, oy = int(round(cx + at)), int(round(cy))
        for (x, y), c in st.cog(at / (r * 0.86)).items():
            if ox + x + 0.5 > dx:
                px[(ox + x, oy + y)] = c
    for up in (-1, 1):
        claw(px, st, up, open_)
    # the steam tank behind, its brass bands, and the pipe over the top
    tx0, ty = 1.0, cy + 0.5
    plate(px, capsule(tx0 + 2.6, ty, dx, ty, 3.0), st.tank, lambda x, y: 0.60 - (y - ty) * 0.16 - (0.18 if x < tx0 + 1.2 else 0), (0, ty - 6, dx, ty + 6))
    for bx in (int(tx0 + 2),):
        for y in range(int(ty - 5), int(ty + 6)):
            if (bx, y) in px:
                px[(bx, y)] = (tone(st.trim, 0.9 if y < ty - 1 else 0.6 if y < ty + 2 else 0.35), False)
    # the grip, wrapped, and the trigger in its guard
    gx, gy = dx - 1.5, cy + R - 1.2
    lean = 0.30
    plate(px, lambda x, y: gy <= y <= gy + 5.6 and abs(x - (gx - (y - gy) * lean)) <= 2.0, st.grip, lambda x, y: 0.25 + 0.5 * (int(y - gy) % 3 != 0) - 0.12 * (x > gx - (y - gy) * lean),
          (gx - 7, gy, gx + 4, gy + 9))
    plate(px, lambda x, y: abs(math.hypot(x - (gx + 3.8), y - (gy + 1.4)) - 2.0) <= 0.5 and y > gy + 0.8, st.trim, lambda x, y: 0.55, (gx + 1, gy, gx + 9, gy + 6))
    plate(px, lambda x, y: abs(x - (gx + 3.4)) <= 0.5 and gy + 0.8 <= y <= gy + 2.6, st.steel, lambda x, y: 0.9, (gx + 3, gy, gx + 5, gy + 4))
    # the drum: its dark inside with the next cog, then the case with the window cut in it
    win = r * 0.74
    hole = {}
    plate(hole, lambda x, y: math.hypot(x - dx, y - cy) <= win + 0.4, st.dark, lambda x, y: 0.0, (dx - R, cy - R, dx + R, cy + R))
    plate(hole, lambda x, y: math.hypot(x - dx, y - cy) <= 1.05, st.steel, lambda x, y: 0.8 if x + y < dx + cy else 0.4, (dx - 2, cy - 2, dx + 2, cy + 2))      # its axle
    px.update(hole)
    spare = {}
    if waits is not None:
        spare.update({(int(round(dx)) + x, int(round(cy + waits)) + y): c for (x, y), c in st.cog(0.5 + waits * 0.16).items()})
    if at is not None and cx + at - r < dx + win:
        spare.update({(int(round(cx + at)) + x, int(round(cy)) + y): c for (x, y), c in st.cog(at / (r * 0.86)).items()})
    px.update({q: c for q, c in spare.items() if q in hole})

    def case(x, y):
        d = math.hypot(x - dx, y - cy)
        return win < d <= R

    def lit(x, y):
        d = math.hypot(x - dx, y - cy) or 1
        s = ((x - dx) * LIGHT[0] + (y - cy) * LIGHT[1]) / d
        return 0.56 + (0.40 * s if d > win + 0.9 else -0.30 * s - 0.12)
    plate(px, case, st.case, lit, (dx - R - 1, cy - R - 1, dx + R + 1, cy + R + 1))
    for n in range(8):                                                           # rivets
        a = math.tau * (n + 0.5) / 8
        q = (int(math.floor(dx + math.cos(a) * (win + R + 0.6) / 2)), int(math.floor(cy + math.sin(a) * (win + R + 0.6) / 2)))
        if q in px:
            px[q] = (st.trim[-1] if math.cos(a) * LIGHT[0] + math.sin(a) * LIGHT[1] > -0.2 else st.trim[len(st.trim) // 2], False)
    # the gauge on top: a pale dial with its needle; the pressure drops as it fires
    hx, hy = dx + 1.0, cy - R - 0.2
    plate(px, lambda x, y: math.hypot(x - hx, y - hy) <= 2.3, st.trim, lambda x, y: 0.85 if x + y < hx + hy else 0.45, (hx - 4, hy - 4, hx + 4, hy + 4))
    face = (int(hx - 1), int(hy - 1))
    for i, j in ((0, 0), (1, 0), (0, 1), (1, 1)):
        px[(face[0] + i, face[1] + j)] = (st.trim[-1], False) if st.eye is None else (st.eye[1 + (i + j == 0)], True)
    if st.eye is None:
        px[(face[0] + (0 if steam == 0 else 1), face[1] + (0 if steam < 2 else 1))] = (st.trim[0], False)
    # a dark edge round all of it, a step lighter where the light comes from
    edge = {}
    for (x, y) in px:
        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + i, y + j)
            if q not in px:
                edge[q] = (st.trim[1] if (i, j) in ((0, 1), (1, 0)) and edge.get(q, (None,))[0] != st.trim[0] else st.trim[0], False)
    edge.update(px)
    if steam:                                                                    # let out behind it, over everything
        for (x, y, s) in ((-1.0, -3.4, 2.0), (-2.4, -4.6, 1.4), (0.6, -5.4, 1.2)):
            vx, vy, vr = dx - R * 0.72 + x * steam * 0.8, cy - R - 1.2 + y * (0.25 + steam * 0.22), s * (0.65 if steam == 1 else 1.0 if steam == 2 else 0.72)
            plate(edge, lambda a, b: math.hypot(a - vx, b - vy) <= vr, st.vent, lambda a, b: 0.95 if a + b < vx + vy else 0.35, (vx - 4, vy - 4, vx + 4, vy + 4))
    return {(x - kick, y): c for (x, y), c in edge.items()}


def whole(px, w, h, what):
    assert all(0 < x < w - 1 and 0 < y < h - 1 for x, y in px), ("cut at the edge", what, sorted(q for q in px if not (0 < q[0] < w - 1 and 0 < q[1] < h - 1))[:6])
    return px


PAD, TOP = 3, 6                                                                 # how far the gun is moved into its cell (art px)
GRIP_X, GRIP_Y = 1.0, 1.0                                                       # the hand: from the cell's left edge, and under its middle


def frames(st):
    """(width, height, the eight of them) in cells of their own."""
    w, h = st.w + 2 * PAD, st.h + TOP + PAD
    return w, h, [whole({(x + PAD, y + TOP): c for (x, y), c in gun(st, k).items()}, w, h, k) for k in range(FRAMES)]


def images(st):
    """The eight, their lights, and the loaded one as an item, cut to its size."""
    from PIL import Image
    w, h, fr = frames(st)

    def draw(px, lights=False):
        im = Image.new("RGBA", (w, h))
        for q, (c, glows) in px.items():
            if glows or not lights:
                im.putpixel(q, tuple(c[:3]) + (255,))
        return im
    sheet, glow = Image.new("RGBA", (w, FRAMES * (h + 1))), Image.new("RGBA", (w, FRAMES * (h + 1)))
    for k, px in enumerate(fr):
        sheet.paste(draw(px), (0, k * (h + 1)))
        glow.paste(draw(px, True), (0, k * (h + 1)))
    loaded = draw(fr[-1])
    box = loaded.getbbox()
    return sheet, glow, loaded.crop(box), draw(fr[-1], True).crop(box)


def data(path, namespace, name, who, script, st, item):
    """The numbers CogGunLayer reads."""
    w, h = st.w + 2 * PAD, st.h + TOP + PAD
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("""namespace %s
{
	/// <summary>Written by %s: the held pictures of the %s (px), under each other with 2 px between. Hand*: where the hand holds it in a picture;
	/// ItemHeight: how tall the item's own sprite is.</summary>
	public static class %s
	{
		public const int Width = %d, Height = %d, Frames = %d, HandX = %d, HandY = %d, ItemHeight = %d;
	}
}
""" % (namespace, script, who, name, w * 2, h * 2, FRAMES, round(GRIP_X * 2), h + round(GRIP_Y * 2), item.height * 2))
    print("wrote", path)
