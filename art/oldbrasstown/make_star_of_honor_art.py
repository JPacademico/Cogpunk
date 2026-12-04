"""The Star of Honor and its flying star (D4), 0.16.0 (user: "a artifact accessory that when equipped summons a sheriff star that
floats at the diagonal top backside of the player head and flyes into enemies"). Run from the repo root:

    python -P art/oldbrasstown/make_star_of_honor_art.py [--preview FILE]

A sheriff's badge: a six-pointed star with a ball on each point and a round boss in the middle, in gilt (the long gold ramp),
lit from the top-left. Each arm is two facets split along its spine, the facet that faces the light a few steps lighter (the
way a pressed badge catches the light); the balls are little domes; the boss is a ring a step darker round a light centre
with a pale glint. Outline from its own ramp (the darkest gilt, a step lighter on the lit sides).
    Item (16 x 16 art): the badge, its point up.
    Projectile (12 x 12 art, 6 frames): the badge spinning, turned 0, 10 ... 50 degrees (a six-pointed star repeats every 60,
    so the loop is seamless); the light stays top-left as it turns (each frame rendered, never rotated at runtime: D4).

Outputs: Content/OldBrassTown/Accessories/StarOfHonor.png, Content/OldBrassTown/Accessories/StarOfHonorStar.png
"""
import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "templates"))
sys.path.insert(0, os.path.join(HERE, "..", "bosses", "trashtr0m"))
from pixkit import Pix, export, sheet, preview  # noqa: E402
from rig import RAMP  # noqa: E402

OUT = "Content/OldBrassTown/Accessories/"
GILT = RAMP["gilt"]
LIGHT = (-0.7071, -0.7071)


def badge(size, turn_deg, outer, inner, ball, boss):
    """The badge on a size x size canvas: a hexagram of `outer` / `inner` radii turned by `turn_deg` (0: a point straight up),
    balls of radius `ball` on the points, a boss of radius `boss`."""
    p = Pix(size, size)
    c = (size / 2.0, size / 2.0)
    turn = math.radians(turn_deg)
    tips = [(-math.pi / 2 + turn + k * math.pi / 3) for k in range(6)]

    corners = [(c[0] + math.cos(t) * outer, c[1] + math.sin(t) * outer) for t in tips]

    def in_triangle(x, y, a, b, d):
        def cross(p, q, r):
            return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        s1, s2, s3 = cross(a, b, (x, y)), cross(b, d, (x, y)), cross(d, a, (x, y))
        return (s1 >= 0 and s2 >= 0 and s3 >= 0) or (s1 <= 0 and s2 <= 0 and s3 <= 0)

    def in_star(x, y):
        # a hexagram: two triangles through alternate points (straight edges, so each arm is a fat triangle)
        return (in_triangle(x, y, corners[0], corners[2], corners[4]) or in_triangle(x, y, corners[1], corners[3], corners[5])
                or math.hypot(x - c[0], y - c[1]) <= inner)

    for y in range(size):
        for x in range(size):
            px, py = x + 0.5, y + 0.5
            dx, dy = px - c[0], py - c[1]
            r = math.hypot(dx, dy)
            ball_at = None
            for t in tips:
                bx, by = c[0] + math.cos(t) * (outer - 0.2), c[1] + math.sin(t) * (outer - 0.2)
                if math.hypot(px - bx, py - by) <= ball:
                    ball_at = (bx, by)
            if not in_star(px, py) and ball_at is None:
                continue
            if r <= boss:
                # the boss: a ring a step down, a light centre, a glint top-left
                if r > boss - 1.0:
                    i = 4
                else:
                    lit = (dx * LIGHT[0] + dy * LIGHT[1]) / max(boss, 1.0)
                    i = 8 if lit > 0.25 else 6
                p.put(x, y, GILT, i)
                continue
            if ball_at is not None and math.hypot(px - c[0], py - c[1]) > outer - ball - 0.6:
                bx, by = ball_at
                lit = ((px - bx) * LIGHT[0] + (py - by) * LIGHT[1]) / max(ball, 0.5)
                p.put(x, y, GILT, 8 if lit > 0.3 else 6 if lit > -0.4 else 4)
                continue
            # an arm: which point it leads to, and which side of that point's spine
            a = math.atan2(dy, dx)
            t = min(tips, key=lambda t: abs((a - t + math.pi) % (2 * math.pi) - math.pi))
            spine = (math.cos(t), math.sin(t))
            side = spine[0] * dy - spine[1] * dx                   # > 0: one facet, < 0: the other
            normal = (-spine[1], spine[0]) if side > 0 else (spine[1], -spine[0])
            facing = normal[0] * LIGHT[0] + normal[1] * LIGHT[1]
            i = 8 if facing > 0.45 else 7 if facing > 0.0 else 5 if facing > -0.45 else 4
            p.put(x, y, GILT, i)
    p.outline()
    return p


def item():
    p = badge(16, 0.0, 7.2, 4.0, 1.4, 2.5)
    if p.get(6, 6):
        p.put(6, 6, GILT, 9, lock=True)                            # the boss's glint
    return p


def spin_frames():
    frames = []
    for k in range(6):
        p = badge(12, k * 10.0, 5.5, 3.1, 1.1, 1.9)
        frames.append(p.image())
    return frames


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    a = ap.parse_args()
    img = item().image()
    export(img, OUT + "StarOfHonor.png")
    frames = spin_frames()
    export(sheet(frames), OUT + "StarOfHonorStar.png")
    if a.preview:
        preview([img] + frames, a.preview, scale=8)


if __name__ == "__main__":
    main()
