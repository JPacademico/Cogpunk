using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism
{
	/// <summary>
	/// Whatever flies off the Lethal Learning Mechanism and what he does (0.88.0, clients): square bits of light on the 2 px grid of his art. Sparks fall and leave a short tail; bits of data go where they are
	/// sent (from where he was to where he is), and are gone there. One pool of <see cref="Most"/> for all of him, the oldest first to go; drawn over the shots.
	/// </summary>
	public sealed class MindSparks : ModSystem
	{
		public const int Most = 700;

		private struct Bit
		{
			public Vector2 At, Speed, To;
			public Color Color;
			public float Life, Span, Size;
			public bool Homes, Falls;
		}

		private static readonly Bit[] bits = new Bit[Most];
		private static int next, alive;
		private static uint ticked;

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			try {
				On_Main.DrawProjectiles += OverTheShots;
			}
			catch (Exception e) {
				SafeLog.Error("MindSparks.Hook", e);                          // no sparks then; the fight goes on
			}
		}

		public override void Unload() {
			if (!Main.dedServ) {
				On_Main.DrawProjectiles -= OverTheShots;
			}
			Clear();
		}

		public override void ClearWorld() => Clear();

		internal static void Clear() {
			Array.Clear(bits);
			next = alive = 0;
		}

		private static ref Bit New() {
			ref Bit b = ref bits[next];
			next = (next + 1) % Most;
			alive = Most;                                                      // looked at again as they are ticked
			b = default;
			return ref b;
		}

		/// <summary>Some sparks from one place, up to <paramref name="speed"/> px a tick any way, and all of them <paramref name="along"/> on top.</summary>
		public static void Burst(Vector2 at, int count, float speed, Color color, Vector2 along = default, bool falls = true, float size = 2f) {
			if (Main.dedServ) {
				return;
			}
			for (int k = 0; k < count && CogpunkClientConfig.RollEffect(); k++) {
				ref Bit b = ref New();
				b.At = at + Main.rand.NextVector2Circular(5f, 5f);
				b.Speed = Main.rand.NextVector2Circular(speed, speed) + along;
				b.Color = Main.rand.NextBool(4) ? Color.Lerp(color, Color.White, 0.7f) : color;
				b.Span = b.Life = Main.rand.Next(14, 34);
				b.Size = Main.rand.NextBool(4) ? size + 2f : size;
				b.Falls = falls;
			}
		}

		/// <summary>Bits of him on their way from round one place to round another: <paramref name="ticks"/> until they are there.</summary>
		public static void Send(Vector2 from, Vector2 to, int count, int ticks, Color color, float spread = 80f) {
			if (Main.dedServ) {
				return;
			}
			for (int k = 0; k < count && CogpunkClientConfig.RollEffect(); k++) {
				ref Bit b = ref New();
				Vector2 off = Main.rand.NextVector2Circular(spread, spread * 0.8f);
				b.At = from + off;
				b.To = to + off * new Vector2(Main.rand.NextBool() ? 1f : -1f, 1f);
				b.Span = b.Life = ticks + Main.rand.Next(-3, 9);
				b.Speed = new Vector2(Main.rand.NextFloat(-9f, 9f), Main.rand.NextFloat(-9f, 9f));
				b.Color = Main.rand.NextBool(3) ? Color.Lerp(color, Color.White, 0.6f) : color;
				b.Size = 2f * Main.rand.Next(1, 4);
				b.Homes = true;
			}
		}

		/// <summary>Once a tick, whoever asks first.</summary>
		internal static void Tick() {
			if (alive == 0 || ticked == Main.GameUpdateCount) {
				return;
			}
			ticked = Main.GameUpdateCount;
			int left = 0;
			for (int k = 0; k < Most; k++) {
				ref Bit b = ref bits[k];
				if (b.Life <= 0f) {
					continue;
				}
				b.Life--;
				if (b.Homes) {
					b.Speed *= 0.88f;
					b.At += b.Speed + (b.To - b.At) / Math.Max(1f, b.Life + 1f);
				}
				else {
					b.Speed *= 0.95f;
					if (b.Falls) {
						b.Speed.Y += 0.20f;
					}
					b.At += b.Speed;
				}
				if (!float.IsFinite(b.At.X) || !float.IsFinite(b.At.Y)) {
					b.Life = 0f;
				}
				left++;
			}
			alive = left;
		}

		public override void PostUpdateEverything() {
			if (!Main.dedServ) {
				Tick();
			}
		}

		private static void OverTheShots(On_Main.orig_DrawProjectiles orig, Main self) {
			orig(self);
			if (alive == 0 || Main.gameMenu || !MindArt.Ready) {
				return;
			}
			SpriteBatch sb = Main.spriteBatch;
			sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, null, Main.GameViewMatrix.TransformationMatrix);
			try {
				Draw(sb, Main.screenPosition);
			}
			finally {
				sb.End();
			}
		}

		public static void Draw(SpriteBatch sb, Vector2 screen) {
			for (int k = 0; k < Most; k++) {
				ref Bit b = ref bits[k];
				if (b.Life <= 0f) {
					continue;
				}
				Vector2 p = MindArt.Snap(b.At - screen);
				if (p.X < -20f || p.Y < -20f || p.X > Main.screenWidth + 20f || p.Y > Main.screenHeight + 20f) {
					continue;
				}
				float k1 = b.Life / b.Span, strength = Math.Min(1f, k1 * 2.2f);
				MindArt.Fill(sb, p.X, p.Y, b.Size, b.Size, MindArt.Added(b.Color, strength));
				if (!b.Homes && b.Speed.LengthSquared() > 3f) {
					Vector2 q = MindArt.Snap(b.At - b.Speed * 1.4f - screen);
					MindArt.Fill(sb, q.X, q.Y, 2f, 2f, MindArt.Added(b.Color, strength * 0.5f));
				}
			}
		}
	}
}
