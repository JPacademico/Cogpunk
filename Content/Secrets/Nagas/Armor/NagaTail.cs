using System;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using D = Cogpunk.Content.Secrets.Nagas.Armor.NagaTailData;

namespace Cogpunk.Content.Secrets.Nagas.Armor
{
	/// <summary>
	/// The tail of the Naga Scale greaves (0.84.0, user: "The tail is cool but its too stiff while running and jumping/falling it should have a more smooth gravity affecteted cloth
	/// like motion"): a chain of <see cref="Joints"/> joints with weight, dragged through the air by whoever wears it. It streams out behind a run and ripples, hangs under a jump,
	/// flies up over a fall, lies on the ground and against walls. When they stand still its muscles take over and lift it into the nagas' S, its tip curling, swaying.
	/// <para>The clients' own, for the eye only (nothing of it is sent). <see cref="Step"/> once a tick; <see cref="Paint"/> draws it as pixel art from where its joints are, on the
	/// sprites' own 2 px grid, lit from the top left, so nothing is turned or stretched (D4 rules 1 and 14). Neither makes any memory.</para>
	/// </summary>
	public sealed class NagaTail
	{
		public const int Joints = 15;
		/// <summary>From joint to joint (px).</summary>
		public const float Long = 3.7f;
		private const float Weight = 0.27f, Far = 120f, Fastest = 16f;
		private const int Rounds = 6, Smooth = 4, Samples = (Joints - 1) * Smooth + 1;

		private readonly Vector2[] at = new Vector2[Joints], was = new Vector2[Joints], rest = new Vector2[Joints];
		private readonly float[] floor = new float[Joints], wall = new float[Joints];
		private float clock, wave, calm = 1f, roll = 1f;
		private int down = 1;

		/// <summary>It has a place in the world.</summary>
		public bool Placed { get; private set; }

		/// <summary>It moved since it was last painted.</summary>
		public bool Moved { get; private set; }

		public void Forget() => Placed = false;

		private static float Share(int joint) => joint / (Joints - 1f);

		/// <summary>How thick it is there, to either side of its middle (art px).</summary>
		private static float Thick(float along) => 2.45f * MathF.Pow(1f - along, 0.55f) + 0.55f;

		/// <summary>Where it wants to be behind somebody who waits: down from the hip, along the ground, up, its tip curling back out.</summary>
		private void Pose(Vector2 root, int dir, float length) {
			rest[0] = root;
			for (int i = 1; i < Joints; i++) {
				float u = (i - 0.5f) / (Joints - 1f);
				float angle = 52f - 168f * MathF.Pow(MathHelper.Clamp((u - 0.10f) / 0.62f, 0f, 1f), 0.9f) + 118f * Math.Max(0f, u - 0.70f) / 0.30f;      // degrees under level
				angle = MathHelper.ToRadians(angle + (3f + 15f * u) * MathF.Sin(clock * MathHelper.TwoPi / 150f - u * 3.4f));
				rest[i] = rest[i - 1] + new Vector2(-dir * MathF.Cos(angle), down * MathF.Sin(angle)) * length;
			}
		}

		private void Place(Vector2 root, int dir) {
			Pose(root, dir, Long);
			Array.Copy(rest, at, Joints);
			Array.Copy(rest, was, Joints);
			roll = dir;
			calm = 1f;
			Placed = true;
		}

		/// <summary>Standing, somewhere that has no ground and no time: a mannequin, the character list.</summary>
		public void Stand(int dir, float ticks) {
			clock = ticks;
			down = 1;
			Place(Vector2.Zero, dir);
			Moved = true;
		}

		/// <summary>One tick. <paramref name="root"/>: where it grows out of them (world px); <paramref name="dir"/>: the side they look to; <paramref name="gravity"/>: 1, or -1 upside down.</summary>
		public void Step(Vector2 root, int dir, int gravity) {
			if (!MathSafety.IsFinite(root)) {
				Placed = false;
				return;
			}
			clock = (clock + 1f) % 150f;
			down = gravity;
			Moved = true;
			if (!Placed || Vector2.DistanceSquared(root, at[0]) > Far * Far) {
				Place(root, dir);
				return;
			}
			float speed = Vector2.Distance(root, at[0]);
			calm += MathHelper.Clamp(1f - MathHelper.Clamp((speed - 0.4f) / 1.8f, 0f, 1f) - calm, -0.12f, 0.022f);      // gone as they go, back slowly when they stop
			wave = (wave + 0.20f + 0.032f * speed) % MathHelper.TwoPi;
			roll += MathHelper.Clamp(dir - roll, -0.16f, 0.16f);
			float length = Long * (0.42f + 0.58f * Math.Abs(roll));                 // as they turn round it points at us for a moment, so it looks short
			Pose(root, dir, length);
			float pull = calm * calm * 0.075f, sag = Weight * down * (1f - 0.85f * calm), wind = 0.22f * Math.Min(1f, speed / 5f);
			for (int i = 1; i < Joints; i++) {
				float u = Share(i), keep = MathHelper.Lerp(0.90f, 0.95f, u);          // the air holds it back, the thin end less
				Vector2 here = at[i], move = (here - was[i]) * keep, link = here - at[i - 1];
				move = new Vector2(MathHelper.Clamp(move.X, -Fastest, Fastest), MathHelper.Clamp(move.Y, -Fastest, Fastest));
				float ripple = wind * MathF.Sin(wave - i * 0.85f) * (0.25f + 0.75f * u) / Math.Max(0.001f, link.Length());
				was[i] = here;
				at[i] = here + move + new Vector2(-link.Y, link.X) * ripple + (rest[i] - here) * pull + new Vector2(0f, sag);
			}
			was[0] = at[0];
			at[0] = root;
			Vector2 back = new Vector2(-dir * 0.788f, down * 0.616f) * length;      // it leaves the hip backwards and down, whatever the rest of it does
			for (int i = 1; i < 4; i++) {
				at[i] += (at[i - 1] + back - at[i]) * (i == 1 ? 0.55f : i == 2 ? 0.30f : 0.12f);
			}
			for (int i = 1; i < Joints; i++) {
				Feel(i);
			}
			for (int k = 0; k < Rounds; k++) {
				Hold(length);
			}
			for (int i = 1; i < Joints; i++) {
				if (!MathSafety.IsFinite(at[i]) || Vector2.DistanceSquared(at[i], root) > Joints * Joints * Long * Long * 2f) {
					Place(root, dir);                                           // whatever that was, it starts again
					return;
				}
			}
		}

		/// <summary>Every link its length, no joint bent further than it can, nothing in the ground.</summary>
		private void Hold(float length) {
			for (int i = 1; i < Joints; i++) {
				Vector2 link = at[i] - at[i - 1];
				float l = Math.Max(0.001f, link.Length());
				link *= (l - length) / l;
				if (i == 1) {
					at[1] -= link;
				}
				else {
					at[i - 1] += link * 0.5f;
					at[i] -= link * 0.5f;
				}
			}
			for (int i = 2; i < Joints; i++) {
				Vector2 over = at[i] - at[i - 2];
				float l = Math.Max(0.001f, over.Length()), least = length * (1.975f - 0.055f * Share(i));
				if (l < least) {
					over *= (least - l) / l * 0.5f;
					if (i > 2) {
						at[i - 2] -= over;
						at[i] += over;
					}
					else {
						at[2] += over * 2f;
					}
				}
			}
			for (int i = 1; i < Joints; i++) {
				if (!float.IsNaN(floor[i]) && (at[i].Y - floor[i]) * down > 0f) {
					at[i].Y = floor[i];
				}
				if (!float.IsNaN(wall[i])) {
					at[i].X = at[0].X < wall[i] ? Math.Min(at[i].X, wall[i]) : Math.Max(at[i].X, wall[i]);
				}
			}
		}

		/// <summary>What a joint would sink into: the line it can't pass, or the side of a wall that is towards its wearer. At most two tiles a joint, once a tick.</summary>
		private void Feel(int i) {
			floor[i] = wall[i] = float.NaN;
			float r = 2f * Thick(Share(i));
			Vector2 p = at[i];
			int x = (int)MathF.Floor(p.X / 16f), y = (int)MathF.Floor((p.Y + r * down) / 16f);
			if (!Solid(x, y, out Tile tile)) {
				return;
			}
			if (Main.tileSolidTop[tile.TileType]) {                             // a platform carries what comes from above
				if (down > 0 && was[i].Y + r <= y * 16f + 4f) {
					floor[i] = y * 16f - r;
				}
				return;
			}
			if (!Solid(x, y - down, out Tile next) || Main.tileSolidTop[next.TileType]) {
				floor[i] = Surface(tile, x, y, p.X) - r * down;
			}
			else {
				wall[i] = at[0].X < p.X ? x * 16f - r : (x + 1) * 16f + r;
			}
		}

		private static bool Solid(int x, int y, out Tile tile) =>
			TileSafety.TryGetTile(x, y, out tile) && tile.HasTile && !tile.IsActuated && Main.tileSolid[tile.TileType];

		private float Surface(Tile tile, int x, int y, float at) {
			float top = y * 16f, along = MathHelper.Clamp(at - x * 16f, 0f, 16f);
			return down < 0 ? top + 16f : tile.IsHalfBlock ? top + 8f : tile.Slope == SlopeType.SlopeDownLeft ? top + along : tile.Slope == SlopeType.SlopeDownRight ? top + 16f - along : top;
		}

		// ---- the picture (the main thread's: one at a time) -------------------------------------------------------------------------------------------------------------

		/// <summary>As far as it reaches from its root any way, with its thickness and its edge (art px); its picture is this many game px a side.</summary>
		private const int Reach = 34, Side = Reach * 2;
		public const int PictureSize = Side * 2;

		private static readonly Vector2[] line = new Vector2[Samples];
		private static readonly float[] nearest = new float[Side * Side];
		private static readonly short[] owner = new short[Side * Side];

		/// <summary>
		/// Paints it into <paramref name="picture"/> (at least <see cref="PictureSize"/> squared), its rows close together, and says where that belongs: from its root, game px. A disc for
		/// every sample of its line; the nearest one to a pixel has it, and where that pixel lies on the disc says what it is (belly, scales, a ring) and how much light it gets.
		/// </summary>
		public Rectangle Paint(Color[] picture) {
			Moved = false;
			float left = Reach, top = Reach, right = -Reach, bottom = -Reach;
			for (int i = 0, k = 0; i < Joints; i++) {
				for (int m = 0; m < (i < Joints - 1 ? Smooth : 1); m++, k++) {
					Vector2 q = i == Joints - 1 ? at[i] : Vector2.CatmullRom(at[Math.Max(0, i - 1)], at[i], at[i + 1], at[Math.Min(Joints - 1, i + 2)], m / (float)Smooth);
					line[k] = q = (q - at[0]) * 0.5f;
					float r = Thick(k / (Samples - 1f)) + 2f;
					left = Math.Min(left, q.X - r);
					right = Math.Max(right, q.X + r);
					top = Math.Min(top, q.Y - r);
					bottom = Math.Max(bottom, q.Y + r);
				}
			}
			int x0 = Math.Max(-Reach, (int)MathF.Floor(left)), y0 = Math.Max(-Reach, (int)MathF.Floor(top));
			int w = Math.Min(Reach - 1, (int)MathF.Ceiling(right)) - x0 + 1, h = Math.Min(Reach - 1, (int)MathF.Ceiling(bottom)) - y0 + 1;
			if (w <= 0 || h <= 0 || picture.Length < w * h * 4) {
				return Rectangle.Empty;
			}
			Array.Fill(owner, (short)-1, 0, w * h);
			Array.Fill(nearest, float.MaxValue, 0, w * h);
			for (int k = 0; k < Samples; k++) {
				float r = Thick(k / (Samples - 1f)), cx = line[k].X, cy = line[k].Y;
				int fromX = Math.Max(x0, (int)MathF.Floor(cx - r)), toX = Math.Min(x0 + w - 1, (int)MathF.Ceiling(cx + r));
				int fromY = Math.Max(y0, (int)MathF.Floor(cy - r)), toY = Math.Min(y0 + h - 1, (int)MathF.Ceiling(cy + r));
				for (int y = fromY; y <= toY; y++) {
					for (int x = fromX; x <= toX; x++) {
						float ex = x + 0.5f - cx, ey = y + 0.5f - cy, d = ex * ex + ey * ey;
						int cell = (y - y0) * w + x - x0;
						if (d < r * r && d < nearest[cell]) {
							nearest[cell] = d;
							owner[cell] = (short)k;
						}
					}
				}
			}
			for (int y = 0; y < h; y++) {
				for (int x = 0; x < w; x++) {
					int k = owner[y * w + x];
					bool edge = k < 0 && (x > 0 && owner[y * w + x - 1] >= 0 || x < w - 1 && owner[y * w + x + 1] >= 0 || y > 0 && owner[(y - 1) * w + x] >= 0 || y < h - 1 && owner[(y + 1) * w + x] >= 0);
					Color ink = k >= 0 ? Skin(k, x + x0 + 0.5f, y + y0 + 0.5f) : edge ? D.Edge : Color.Transparent;
					int to = y * w * 4 + x * 2;
					picture[to] = picture[to + 1] = picture[to + w * 2] = picture[to + w * 2 + 1] = ink;
				}
			}
			return new Rectangle(x0 * 2, y0 * 2, w * 2, h * 2);
		}

		private Color Skin(int k, float x, float y) {
			float u = k / (Samples - 1f), r = Thick(u);
			Vector2 way = (line[Math.Min(Samples - 1, k + 1)] - line[Math.Max(0, k - 1)]).SafeNormalize(Vector2.UnitX), off = new Vector2(x - line[k].X, y - line[k].Y) / r;
			float lit = -(off.X * 0.55f + off.Y * 0.83f), side = (off.X * way.Y - off.Y * way.X) * roll * down;
			if (u > 0.93f) {
				return D.Belly[lit > 0f ? 3 : 2];                                 // its tip
			}
			for (int ring = 0; ring < D.Rings.Length; ring += 2) {
				if (u > D.Rings[ring] && u < D.Rings[ring + 1]) {
					return D.Gold[lit > 0.5f ? 3 : lit > 0f ? 2 : lit > -0.45f ? 1 : 0];
				}
			}
			if (side > 0.34f) {
				return D.Belly[(lit > 0.2f ? 3 : lit > -0.45f ? 2 : 1) - ((int)(u * 26f) & 1)];
			}
			int tone = lit > 0.45f ? 3 : lit > -0.1f ? 2 : 1;
			return D.Scales[tone > 1 && (((int)(u * 30f) + (side > -0.25f ? 1 : 0)) & 1) == 1 ? tone - 1 : tone];       // row against row
		}
	}
}
