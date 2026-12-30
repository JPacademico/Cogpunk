using System;
using System.Collections.Generic;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent;
using Terraria.ModLoader;

namespace Cogpunk.Core.Visuals
{
	/// <summary>
	/// Draws a whip as one body (0.97.0): a strip that hangs from the hand to the tip, laid along the lash's points slice by slice, each turned with it. The sheets are art/whips/make_lashes_art.py's, all laid out alike:
	/// strips of <see cref="Wide"/> px side by side, whose first <see cref="Body"/> rows repeat towards the hand and whose <see cref="Outer"/> last ones taper to the tip; then a column with the grip and, under it, a tip for each
	/// strip. The strip is counted from the tip, so a rope that is let out or taken in comes out of the hand and never stretches. Clients only.
	/// </summary>
	public sealed class LashRibbon : ModSystem
	{
		public const int Wide = 24, Body = 96, Outer = 128, Stride = 26;
		private const int PartWide = 32, GripHigh = 48, TipTop = 50, TipStride = 46, TipHigh = 44, FlashCell = 64, FlashFrames = 5, Most = 96;

		private static readonly float[] run = new float[Most], turn = new float[Most];
		private static List<Vector2> on;
		private static int count, near;
		private static Color light;
		private static Asset<Texture2D> flash;

		public override void Load() => flash = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/LashCrack");

		public override void Unload() => (flash, on) = (null, null);

		/// <summary>Takes <paramref name="points"/> as the line that is drawn along next; its length, px.</summary>
		public static float Measure(List<Vector2> points) {
			(on, count, near) = (points, Math.Min(points.Count, Most), 0);
			for (int k = 0; k < count; k++) {
				run[k] = k == 0 ? 0f : run[k - 1] + Vector2.Distance(points[k - 1], points[k]);
				Vector2 way = points[Math.Min(count - 1, k + 1)] - points[Math.Max(0, k - 1)];
				turn[k] = way.LengthSquared() > 0.001f ? way.ToRotation() : k > 0 ? turn[k - 1] : 0f;
			}
			return count > 1 ? run[count - 1] : 0f;
		}

		/// <summary>How far down the line its point number <paramref name="k"/> is.</summary>
		public static float Along(int k) => run[Math.Clamp(k, 0, Math.Max(0, count - 1))];

		/// <summary>The point <paramref name="along"/> px down the line, and which way it runs there.</summary>
		public static Vector2 At(float along, out float way) {
			if (near > 0 && run[near] > along) {
				near = 0;
			}
			while (near < count - 2 && run[near + 1] < along) {
				near++;
			}
			float part = Math.Max(0.001f, run[near + 1] - run[near]), p = MathHelper.Clamp((along - run[near]) / part, 0f, 1f);
			way = turn[near] + MathHelper.WrapAngle(turn[near + 1] - turn[near]) * p;
			return Vector2.Lerp(on[near], on[near + 1], p);
		}

		/// <summary>Strip number <paramref name="strip"/> from <paramref name="from"/> to <paramref name="to"/> px down the line, in slices of <paramref name="step"/> px; <paramref name="lit"/>: by its own light.</summary>
		public static void Lay(Texture2D sheet, int strip, float from, float to, float seen, int step, bool lit = false) {
			if (count < 2 || seen <= 0f || !float.IsFinite(to)) {
				return;
			}
			int slice = 0;
			for (float e = from; e < to && slice < 600; e += step, slice++) {
				float y = Body + Outer - (to - e);
				if (y < Body) {
					y = Body - (Body - y) % Body;
				}
				Vector2 at = At(e, out float way);
				if (slice % 4 == 0) {
					light = lit ? Color.White : Lighting.GetColor(at.ToTileCoordinates());
				}
				int row = Math.Clamp((int)y / 2 * 2, 0, Body + Outer - step - 2);
				Main.EntitySpriteDraw(sheet, at - Main.screenPosition, new Rectangle(strip * Stride, row, Wide, step + 2), light * seen, way - MathHelper.PiOver2, new Vector2(Wide * 0.5f, 0f), 1f, SpriteEffects.None);
			}
		}

		/// <summary>The grip, in the hand; <paramref name="strips"/>: how many strips the sheet has.</summary>
		public static void Grip(Texture2D sheet, int strips) => Piece(sheet, new Rectangle(strips * Stride, 0, PartWide, GripHigh), new Vector2(PartWide * 0.5f, 12f), 1f, 1f);

		/// <summary>The tip of strip <paramref name="strip"/>, its joint <paramref name="along"/> px down the line.</summary>
		public static void Tip(Texture2D sheet, int strips, int strip, float along, float seen) =>
			Piece(sheet, new Rectangle(strips * Stride, TipTop + strip * TipStride, PartWide, TipHigh), new Vector2(PartWide * 0.5f, 4f), Math.Max(0f, along), seen);

		private static void Piece(Texture2D sheet, Rectangle source, Vector2 origin, float along, float seen) {
			if (count < 2 || seen <= 0f) {
				return;
			}
			Vector2 at = At(along, out float way);
			Main.EntitySpriteDraw(sheet, at - Main.screenPosition, source, Lighting.GetColor(at.ToTileCoordinates()) * seen, way - MathHelper.PiOver2, origin, 1f, SpriteEffects.None);
		}

		/// <summary>A drop hanging off the line, straight down whatever way the whip lies: cell <paramref name="size"/> of the tar's three.</summary>
		public static void Drop(Texture2D sheet, int strips, float along, int size, float seen) {
			Vector2 at = At(along, out _);
			Rectangle source = new(strips * Stride + 2 + 10 * Math.Clamp(size, 0, 2), Body + Outer - 20, 6, 20);
			Main.EntitySpriteDraw(sheet, at - Main.screenPosition, source, Lighting.GetColor(at.ToTileCoordinates()) * seen, 0f, new Vector2(3f, 0f), 1f, SpriteEffects.None);
		}

		/// <summary>A stroke of light.</summary>
		public static void Line(Vector2 a, Vector2 b, float wide, Color colour) {
			Vector2 way = b - a;
			colour.A = 0;
			Main.EntitySpriteDraw(TextureAssets.MagicPixel.Value, a - Main.screenPosition, new Rectangle(0, 0, 1, 1), colour, way.ToRotation(), new Vector2(0f, 0.5f), new Vector2(way.Length() + 1f, wide), SpriteEffects.None);
		}

		/// <summary>Where the tip cracks: a star that bursts, <paramref name="age"/> 0 to 1.</summary>
		public static void Flash(Vector2 at, Color colour, float age) {
			if (flash?.IsLoaded != true) {
				return;
			}
			colour.A = 0;
			Rectangle source = new(0, Math.Clamp((int)(age * FlashFrames), 0, FlashFrames - 1) * (FlashCell + 2), FlashCell, FlashCell);
			Main.EntitySpriteDraw(flash.Value, at - Main.screenPosition, source, colour, 0f, new Vector2(FlashCell * 0.5f), 1f, SpriteEffects.None);
			Main.EntitySpriteDraw(flash.Value, at - Main.screenPosition, source, new Color(255, 255, 255, 0) * (0.6f * (1f - age)), 0f, new Vector2(FlashCell * 0.5f), 1f, SpriteEffects.None);
		}
	}
}
