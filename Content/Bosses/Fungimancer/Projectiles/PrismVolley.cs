using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Fungimancer.Projectiles
{
	/// <summary>
	/// One volley of the Fungimancer's prism (0.16.0, user: "rows/colums of rainbow lasers shoot every 2 seconds. The
	/// rows/colums of lasers should have space beetween the lasers (safezones) so the player can dodge (the space should
	/// be 2x of player whidth). The lasers can come from top or bottom, linear or diagonaly, they should also cover a big
	/// area so all players on the fight have to dodge it (2x screen size)").
	/// <para>A comb of parallel beams over a box of twice vanilla's largest view (<see cref="HalfWidth"/> x <see
	/// cref="HalfHeight"/> each way) round the projectile, which sits where the boss stood. <c>ai[0]</c> the pattern (<see
	/// cref="Geometry"/>: columns or 30-degree diagonals, cast from the top or the bottom), <c>ai[1]</c> where the comb
	/// starts across (so the safe lanes move every volley), both rolled by the server. Beams are <see cref="BeamWidth"/>
	/// px wide; the lane between two is the player's own width across the beams plus one more player width (<see
	/// cref="LaneWidth"/>): exactly 2x a player's width for columns, wider for diagonals, where a 20 x 42 player leans into
	/// the slant and a 40 px lane couldn't hold one.</para>
	/// <para>Timeline: <see cref="Telegraph"/> ticks of dashed lines flowing from the side the beams come from, then the
	/// beams sweep across the box from that side in <see cref="Sweep"/> ticks, burn for <see cref="BeamTicks"/>, and fade
	/// (<see cref="Fade"/>, harmless). A player is hit where a beam has reached (<see cref="Colliding"/>: the comb's math,
	/// no per-beam objects); one projectile a volley, so at most one at a time.</para>
	/// <para>Drawn by one shader quad over the part of the box on screen (<c>Assets/Effects/PrismBeams</c>: every beam
	/// from the same math, snapped to the 2 px grid, in the fight's palette rainbow <see cref="Spectrum"/>), added onto the
	/// scene; without the shader, by stretched bars.</para>
	/// </summary>
	public class PrismVolley : CogpunkProjectile
	{
		public const int Telegraph = 45, Sweep = 8, BeamTicks = 14, Fade = 10, Life = Telegraph + Sweep + BeamTicks + Fade;
		public const float HalfWidth = 1920f, HalfHeight = 1200f;           // "2x screen size": vanilla's largest view is 1920 x 1200
		public const float BeamWidth = 32f;
		public const float PlayerWidth = 20f, PlayerHeight = 42f;           // vanilla's player hitbox
		public const float DiagonalAngle = MathHelper.Pi / 6f;              // 30 degrees from upright
		public const int Patterns = 6;
		public const int MaxFallbackBeams = 96;

		private static Asset<Effect> shader;

		private int Age => Life - Projectile.timeLeft;
		private int Pattern => Math.Clamp((int)Projectile.ai[0], 0, Patterns - 1);

		public override string Texture => "Cogpunk/Content/Bosses/Fungimancer/Projectiles/RainbowSpore";

		public override void SetStaticDefaults() {
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = (int)(HalfWidth + HalfHeight);   // drawn while any of its box is in view
			if (!Main.dedServ && ModContent.HasAsset("Cogpunk/Assets/Effects/PrismBeams")) {
				shader = ModContent.Request<Effect>("Cogpunk/Assets/Effects/PrismBeams");
			}
		}

		public override void Unload() {
			shader = null;
		}

		public override void SetDefaults() {
			Projectile.width = 8;
			Projectile.height = 8;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = Life;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override bool ShouldUpdatePosition() => false;

		/// <summary>
		/// A pattern's beams: <paramref name="dir"/> the way they run from the side they come from (down from the top, up from
		/// the bottom), <paramref name="normal"/> across them, <paramref name="lane"/> the safe lane's width and <paramref
		/// name="period"/> a beam plus a lane. 0/1 columns from the top/bottom, 2/3 diagonals from the top leaning left/right,
		/// 4/5 the same from the bottom.
		/// </summary>
		public static void Geometry(int pattern, out Vector2 dir, out Vector2 normal, out float lane, out float period) {
			float slant = pattern < 2 ? 0f : (pattern % 2 == 0 ? -DiagonalAngle : DiagonalAngle);
			float down = pattern == 0 || pattern == 2 || pattern == 3 ? 1f : -1f;
			dir = new Vector2(MathF.Sin(slant), MathF.Cos(slant) * down);
			normal = new Vector2(MathF.Abs(dir.Y), -MathF.Sign(dir.Y) * dir.X);    // across, pointing right-ish
			lane = LaneWidth(normal);
			period = BeamWidth + lane;
		}

		/// <summary>The safe lane across beams whose normal is <paramref name="normal"/>: a standing player's own width across
		/// them plus one more player width (40 px across columns: "2x of player width").</summary>
		public static float LaneWidth(Vector2 normal) => MathF.Abs(normal.X) * PlayerWidth + MathF.Abs(normal.Y) * PlayerHeight + PlayerWidth;

		/// <summary>Where along the beams the box starts on their own side, and how long they run through it.</summary>
		public static void Span(Vector2 dir, out float alongMin, out float length) {
			float reach = MathF.Abs(dir.X) * HalfWidth + MathF.Abs(dir.Y) * HalfHeight;
			alongMin = -reach;
			length = reach * 2f;
		}

		public override void AI() {
			Projectile.velocity = Vector2.Zero;
			if (Main.dedServ) {
				return;
			}
			int age = Age;
			if (age == 1) {
				SoundEngine.PlaySound(SoundID.Item8 with { Pitch = 0.7f, Volume = 0.5f, MaxInstances = 2 }, Main.LocalPlayer.Center);
			}
			if (age == Telegraph) {
				SoundEngine.PlaySound(SoundID.Item12 with { Pitch = -0.2f, Volume = 0.9f, MaxInstances = 2 }, Main.LocalPlayer.Center);
				SoundEngine.PlaySound(SoundID.Item122 with { Pitch = 0.3f, Volume = 0.6f, MaxInstances = 2 }, Main.LocalPlayer.Center);
			}
		}

		public override bool CanHitPlayer(Player target) {
			int age = Age;
			return age >= Telegraph && age < Telegraph + Sweep + BeamTicks;
		}

		/// <summary>
		/// The comb's own math (every client judges its own player, as vanilla does hostile projectiles): inside the box, where
		/// the sweep has reached, and the player's box (projected across the beams) overlapping a beam. O(1).
		/// </summary>
		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			int age = Age;
			if (age < Telegraph || age >= Telegraph + Sweep + BeamTicks) {
				return false;
			}
			return HitsBox(Pattern, Projectile.ai[1], Projectile.Center, targetHitbox, Math.Min(1f, (age - Telegraph + 1) / (float)Sweep));
		}

		/// <summary>True when <paramref name="box"/> touches a beam of the comb centred on <paramref name="center"/> whose sweep
		/// has covered <paramref name="sweep"/> (0..1) of the box (shared with the simulation's replay).</summary>
		public static bool HitsBox(int pattern, float offset, Vector2 center, Rectangle box, float sweep) {
			Geometry(pattern, out Vector2 dir, out Vector2 normal, out _, out float period);
			Vector2 rel = box.Center.ToVector2() - center;
			if (MathF.Abs(rel.X) > HalfWidth + box.Width * 0.5f || MathF.Abs(rel.Y) > HalfHeight + box.Height * 0.5f) {
				return false;
			}
			Span(dir, out float alongMin, out float length);
			float halfAlong = 0.5f * (MathF.Abs(dir.X) * box.Width + MathF.Abs(dir.Y) * box.Height);
			if (Vector2.Dot(rel, dir) - halfAlong - alongMin > length * sweep) {
				return false;                                            // the beams haven't swept this far yet
			}
			float half = 0.5f * (MathF.Abs(normal.X) * box.Width + MathF.Abs(normal.Y) * box.Height);
			float lo = Vector2.Dot(rel, normal) - offset - half;
			float r = lo - MathF.Floor(lo / period) * period;                // 0..period from the last beam's start
			return r < BeamWidth || r + 2f * half > period;
		}

		public override bool PreDraw(ref Color lightColor) {
			int age = Age;
			Geometry(Pattern, out Vector2 dir, out Vector2 normal, out _, out float period);
			Span(dir, out float alongMin, out float length);
			bool beam = age >= Telegraph;
			float strength = beam
				? (age < Telegraph + Sweep + BeamTicks ? 1f : 1f - (age - Telegraph - Sweep - BeamTicks) / (float)Fade)
				: 0.25f + 0.6f * age / Telegraph;
			if (CogpunkClientConfig.Instance?.ReduceFlashing == true) {
				strength *= 0.6f;
			}
			float front = beam ? length * Math.Min(1f, (age - Telegraph + 1) / (float)Sweep) : length;
			// the box's part on screen, in world px
			Vector2 view = new Vector2(Main.screenWidth, Main.screenHeight) / Main.GameViewMatrix.Zoom;
			Vector2 viewTopLeft = Main.screenPosition + new Vector2(Main.screenWidth, Main.screenHeight) * 0.5f * (Vector2.One - Vector2.One / Main.GameViewMatrix.Zoom);
			float x0 = Math.Max(Projectile.Center.X - HalfWidth, viewTopLeft.X - 4f), x1 = Math.Min(Projectile.Center.X + HalfWidth, viewTopLeft.X + view.X + 4f);
			float y0 = Math.Max(Projectile.Center.Y - HalfHeight, viewTopLeft.Y - 4f), y1 = Math.Min(Projectile.Center.Y + HalfHeight, viewTopLeft.Y + view.Y + 4f);
			if (x1 <= x0 || y1 <= y0) {
				return false;
			}
			if (shader?.IsLoaded == true) {
				DrawShaded(shader.Value, new Vector2(x0, y0), new Vector2(x1 - x0, y1 - y0), dir, normal, period, alongMin, front, beam, strength);
			}
			else {
				DrawFallback(new Vector2(x0, y0), new Vector2(x1, y1), dir, normal, period, alongMin, front, beam, strength);
			}
			return false;
		}

		private void DrawShaded(Effect fx, Vector2 topLeft, Vector2 size, Vector2 dir, Vector2 normal, float period, float alongMin, float front,
			bool beam, float strength) {
			float length = -2f * alongMin;
			SpriteBatch sb = Main.spriteBatch;
			fx.Parameters["uQuadTopLeft"]?.SetValue(topLeft);
			fx.Parameters["uQuadSize"]?.SetValue(size);
			fx.Parameters["uScreenPosition"]?.SetValue(Main.screenPosition);
			fx.Parameters["uCenter"]?.SetValue(Projectile.Center);
			fx.Parameters["uHalf"]?.SetValue(new Vector2(HalfWidth, HalfHeight));
			fx.Parameters["uDir"]?.SetValue(dir);
			fx.Parameters["uNormal"]?.SetValue(normal);
			fx.Parameters["uPeriod"]?.SetValue(period);
			fx.Parameters["uWidth"]?.SetValue(BeamWidth);
			fx.Parameters["uOffset"]?.SetValue(Projectile.ai[1]);
			fx.Parameters["uAlongMin"]?.SetValue(alongMin);
			fx.Parameters["uFront"]?.SetValue(front);
			fx.Parameters["uHead"]?.SetValue(beam && front < length ? 1f : 0f);
			fx.Parameters["uMode"]?.SetValue(beam ? 1f : 0f);
			fx.Parameters["uStrength"]?.SetValue(strength);
			fx.Parameters["uTime"]?.SetValue(Main.GlobalTimeWrappedHourly);
			fx.Parameters["uColors"]?.SetValue(SpectrumVectors);
			sb.End();
			sb.Begin(SpriteSortMode.Immediate, BlendState.Additive, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx,
				Main.GameViewMatrix.TransformationMatrix);
			try {
				// the whole texture over a destination rectangle: its texture coordinates run 0..1 across the quad, whatever the
				// pixel texture's size (the shader maps them back to world px with uQuadTopLeft / uQuadSize)
				Vector2 at = topLeft - Main.screenPosition;
				sb.Draw(TextureAssets.MagicPixel.Value, new Rectangle((int)at.X, (int)at.Y, (int)MathF.Ceiling(size.X), (int)MathF.Ceiling(size.Y)),
					Color.White);
			}
			finally {
				sb.End();
				sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null,
					Main.GameViewMatrix.TransformationMatrix);
			}
		}

		private static Vector3[] spectrumVectors;

		/// <summary>The fight's rainbow (<see cref="Spectrum"/>) as shader colours, built once.</summary>
		private static Vector3[] SpectrumVectors {
			get {
				if (spectrumVectors == null) {
					spectrumVectors = new Vector3[Spectrum.Colors.Length];
					for (int k = 0; k < spectrumVectors.Length; k++) {
						spectrumVectors[k] = Spectrum.Colors[k].ToVector3();
					}
				}
				return spectrumVectors;
			}
		}

		/// <summary>No shader: each beam a bar of the rainbow (columns upright, diagonals turned), the telegraph a thin one; at
		/// most <see cref="MaxFallbackBeams"/>, only those that cross the view.</summary>
		private void DrawFallback(Vector2 min, Vector2 max, Vector2 dir, Vector2 normal, float period, float alongMin, float front, bool beam,
			float strength) {
			Texture2D px = TextureAssets.MagicPixel.Value;
			Vector2 c = Projectile.Center;
			// the range of beams whose lines cross the view (the view's corners projected across)
			float sMin = float.MaxValue, sMax = float.MinValue;
			for (int k = 0; k < 4; k++) {
				Vector2 corner = new(k % 2 == 0 ? min.X : max.X, k < 2 ? min.Y : max.Y);
				float s = Vector2.Dot(corner - c, normal) - Projectile.ai[1];
				sMin = Math.Min(sMin, s);
				sMax = Math.Max(sMax, s);
			}
			int first = (int)MathF.Floor(sMin / period) - 1, last = (int)MathF.Ceiling(sMax / period) + 1;
			last = Math.Min(last, first + MaxFallbackBeams);
			float rotation = MathF.Atan2(dir.Y, dir.X) - MathHelper.PiOver2;
			float width = beam ? BeamWidth : 2f;
			float drawn = Math.Min(front, (MathF.Abs(dir.X) * HalfWidth + MathF.Abs(dir.Y) * HalfHeight) * 2f);
			int shift = (int)(Main.GameUpdateCount / 4);
			for (int k = first; k <= last; k++) {
				float s = k * period + Projectile.ai[1] + BeamWidth * 0.5f;
				Vector2 start = c + normal * s + dir * alongMin;
				Color col = Spectrum.At(k + shift) * strength;
				Main.EntitySpriteDraw(px, start - Main.screenPosition, new Rectangle(0, 0, 1, 1), col with { A = 0 }, rotation, new Vector2(0.5f, 0f),
					new Vector2(width, drawn), SpriteEffects.None);
			}
		}
	}
}
