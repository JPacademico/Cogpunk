using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Electric
{
	/// <summary>One thin arc on somebody's outline, this tick.</summary>
	public struct ShockArc
	{
		/// <summary>Its middle, from the middle of who bears it, and which way is out of them there.</summary>
		public Vector2 At, Out;
		public int Age, Shape;
		/// <summary>It throws a spark off as it breaks.</summary>
		public bool Throws;
	}

	/// <summary>
	/// What electricity in somebody looks like (0.91.0, user: "improve the visual effect of the shocked debuff it needs to be better looking and less invasive a bit more discrete so it does not appera too
	/// atention grabing and looks better on big bosses (instead of full covered in electricity rays)"): thin arcs that keep to the <b>outline</b> of the body, an ellipse round its box, and leave the body
	/// itself alone. How big it is changes nothing but the size of the arcs and how far apart they are in a <see cref="Round"/>: a boss gets as few as a slime.
	/// <list type="bullet">
	/// <item><see cref="Crawl"/>: now and then a spark runs a few arcs' length along the outline, each struck where the last one ends, and is gone. One runner a stack.</item>
	/// <item><see cref="Round"/>: the discharge. From one point both ways round, once, in a third of a second.</item>
	/// </list>
	/// Where they are follows from the tick and who it is alone, so nothing is kept and every client sees them alike. An arc is a drawn sprite, never turned: the sheets (art/electric/make_electric_art.py)
	/// have five ways for an outline to lie, and flips give the rest.
	/// </summary>
	public sealed class ShockArcs : ILoadable
	{
		/// <summary>Ticks an arc lives; from one arc of a run to the next; arcs in a run.</summary>
		public const int Life = 10, StepTicks = 5, Steps = 5;

		/// <summary>From one run of a runner to its next: on who is charged, on who is stunned, and while the current holds a player.</summary>
		public const int Period = 110, StunPeriod = 60, HeldPeriod = 44;

		public const int RoundStepTicks = 2, RoundSteps = 6, RoundTicks = (RoundSteps - 1) * RoundStepTicks + Life;

		/// <summary>The most there can be on one body at a time.</summary>
		public const int Most = 2 * RoundSteps;

		private const int Shapes = 4, Beats = 3, Turns = 5, SmallCell = 32, LargeCell = 48;

		private static Asset<Texture2D> small, large, halo;

		public void Load(Mod mod) {
			small = DepthLayers.RequestOptional("Cogpunk/Content/Electric/ShockArcs");
			large = DepthLayers.RequestOptional("Cogpunk/Content/Electric/ShockArcsLarge");
			halo = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SoftHalo");
		}

		public void Unload() => small = large = halo = null;

		/// <summary>Half the width and height of the outline of a body in a box this big.</summary>
		public static Vector2 Outline(int width, int height) => new(Math.Max(8, width) * 0.5f + 4f, Math.Max(8, height) * 0.5f + 3f);

		private static bool Big(Vector2 half) => half.X + half.Y > 64f;

		/// <summary>The length of outline an arc covers.</summary>
		private static float Reach(Vector2 half) => Big(half) ? 34f : 20f;

		private static uint Dice(int a, int b, int c) {
			unchecked {
				uint h = (2166136261u ^ (uint)a) * 16777619u;
				h = (h ^ (uint)b) * 16777619u;
				h = (h ^ (uint)c) * 16777619u;
				h = (h ^ (h >> 15)) * 2246822519u;
				return h ^ (h >> 13);
			}
		}

		/// <summary>The angle <paramref name="far"/> px further along the outline.</summary>
		private static float Ahead(Vector2 half, float angle, float far) {
			(float sin, float cos) = MathF.SinCos(angle);
			return angle + far / Math.Max(4f, MathF.Sqrt(sin * sin * half.X * half.X + cos * cos * half.Y * half.Y));
		}

		private static ShockArc Make(Vector2 half, float angle, int age, uint shape, bool throws) {
			(float sin, float cos) = MathF.SinCos(angle);
			return new ShockArc { At = new Vector2(cos * half.X, sin * half.Y), Out = Vector2.Normalize(new Vector2(cos / half.X, sin / half.Y)), Age = age, Shape = (int)(shape % Shapes), Throws = throws };
		}

		/// <summary><paramref name="runners"/> sparks, evenly spread in time, each setting off every <paramref name="period"/> ticks from somewhere else along the outline. <paramref name="oneIn"/>: only one run
		/// in so many happens (the parts of a worm, who would all show the one charge they share).</summary>
		public static int Crawl(Span<ShockArc> into, Vector2 half, int who, int runners, int period, uint oneIn = 1) {
			int n = 0, clock = (int)(Main.GameUpdateCount & 0xFFFFFFF) + who * 37;
			for (int r = 0; r < runners; r++) {
				int t = clock + r * period / runners, run = t / period;
				t %= period;
				uint dice = Dice(who, r, run);
				if (t >= (Steps - 1) * StepTicks + Life || (dice >> 20) % oneIn != 0) {
					continue;
				}
				float angle = (dice & 1023) / 1023f * MathHelper.TwoPi, far = (dice >> 10 & 1) != 0 ? Reach(half) : -Reach(half);
				for (int s = 0; s < Steps && n < into.Length; s++) {
					int age = t - s * StepTicks;
					if (age >= 0 && age < Life) {
						into[n++] = Make(half, angle, age, dice >> 11 + s * 2, s == Steps - 1);
					}
					angle = Ahead(half, angle, far);
				}
			}
			return n;
		}

		/// <summary>The discharge, <paramref name="since"/> ticks after it: arc after arc from one point both ways round, until they meet. Bigger bodies get longer gaps, not more arcs.</summary>
		public static int Round(Span<ShockArc> into, Vector2 half, int who, int since) {
			if (since < 0 || since >= RoundTicks) {
				return 0;
			}
			float a = half.X, b = half.Y, way = MathHelper.PiOver2 * (3f * (a + b) - MathF.Sqrt((3f * a + b) * (a + 3f * b)));            // half of an ellipse's round (Ramanujan)
			int steps = Math.Clamp((int)MathF.Round(way / (Reach(half) * 1.15f)), 2, RoundSteps), n = 0;
			uint dice = Dice(who, 77, (int)(Main.GameUpdateCount - (uint)since & 0xFFFFFFF));
			for (int side = -1; side <= 1; side += 2) {
				float angle = (dice & 1023) / 1023f * MathHelper.TwoPi;
				for (int s = 0; s < steps && n < into.Length; s++) {
					angle = Ahead(half, angle, side * way / steps * (s == 0 ? 0.5f : 1f));
					int age = since - s * RoundStepTicks;
					if (age >= 0 && age < Life) {
						into[n++] = Make(half, angle, age, (dice >> 10 + s * 2) + (uint)(side + 1), true);
					}
				}
			}
			return n;
		}

		/// <summary>Clients, once a tick: the little light they give, and the sparks they throw off.</summary>
		public static void Live(Vector2 middle, ReadOnlySpan<ShockArc> arcs) {
			foreach (ref readonly ShockArc arc in arcs) {
				Vector2 at = middle + arc.At;
				float fresh = 1f - arc.Age / (float)Life;
				Lighting.AddLight(at, 0.10f * fresh, 0.12f * fresh, 0.32f * fresh);
				if (arc.Throws && arc.Age == 3 && CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(at - new Vector2(2f), 4, 4, DustID.Electric, out Dust d)) {
					d.velocity = arc.Out * Main.rand.NextFloat(0.8f, 2f) + Main.rand.NextVector2Circular(0.6f, 0.6f);
					d.scale = Main.rand.NextFloat(0.35f, 0.55f);
					d.noGravity = Main.rand.NextBool();
				}
			}
		}

		/// <summary>The sheet, the cell and the flips that show it: drawn for an outline whose outside is up and to the left.</summary>
		private static bool Look(in ShockArc arc, Vector2 half, out Texture2D sheet, out Rectangle source, out SpriteEffects flips) {
			bool big = Big(half);
			sheet = (big ? large : small)?.Value;
			int cell = big ? LargeCell : SmallCell, beat = arc.Age < 3 ? 0 : arc.Age < 6 ? 1 : 2;
			int turn = Math.Clamp((int)MathF.Round(MathF.Atan2(Math.Abs(arc.Out.X), Math.Abs(arc.Out.Y)) / MathHelper.PiOver2 * (Turns - 1)), 0, Turns - 1);
			source = new Rectangle((arc.Shape * Beats + beat) * (cell + 2), turn * (cell + 2), cell, cell);
			flips = (arc.Out.X > 0f ? SpriteEffects.FlipHorizontally : SpriteEffects.None) | (arc.Out.Y > 0f ? SpriteEffects.FlipVertically : SpriteEffects.None);
			return sheet != null && source.Right <= sheet.Width && source.Bottom <= sheet.Height;
		}

		private static bool Ready => small?.IsLoaded == true && large?.IsLoaded == true && halo?.IsLoaded == true;

		/// <summary>The bloom behind an arc, light only (no alpha): none for who wants no flashes.</summary>
		private static Color Bloom(in ShockArc arc) => CogpunkClientConfig.Instance?.ReduceFlashing == true ? default : new Color(120, 130, 255, 0) * (0.3f * (1f - arc.Age / (float)Life));

		public static void Draw(SpriteBatch spriteBatch, Vector2 middle, Vector2 half, ReadOnlySpan<ShockArc> arcs) {
			if (!Ready) {
				return;
			}
			foreach (ref readonly ShockArc arc in arcs) {
				if (!Look(arc, half, out Texture2D sheet, out Rectangle source, out SpriteEffects flips)) {
					return;
				}
				Vector2 at = new((int)(middle.X + arc.At.X), (int)(middle.Y + arc.At.Y));
				spriteBatch.Draw(halo.Value, at, null, Bloom(arc), 0f, halo.Size() * 0.5f, source.Width * 1.45f / halo.Width(), SpriteEffects.None, 0f);
				spriteBatch.Draw(sheet, at, source, Color.White, 0f, source.Size() * 0.5f, 1f, flips, 0f);
			}
		}

		/// <summary>The same over a player.</summary>
		public static void Draw(ref PlayerDrawSet drawInfo, Vector2 half, ReadOnlySpan<ShockArc> arcs) {
			if (!Ready) {
				return;
			}
			Vector2 middle = drawInfo.Position + drawInfo.drawPlayer.Size * 0.5f - Main.screenPosition;
			foreach (ref readonly ShockArc arc in arcs) {
				if (!Look(arc, half, out Texture2D sheet, out Rectangle source, out SpriteEffects flips)) {
					return;
				}
				Vector2 at = new((int)(middle.X + arc.At.X), (int)(middle.Y + arc.At.Y));
				drawInfo.DrawDataCache.Add(new DrawData(halo.Value, at, null, Bloom(arc), 0f, halo.Size() * 0.5f, source.Width * 1.45f / halo.Width(), SpriteEffects.None));
				drawInfo.DrawDataCache.Add(new DrawData(sheet, at, source, Color.White, 0f, source.Size() * 0.5f, 1f, flips));
			}
		}
	}
}
