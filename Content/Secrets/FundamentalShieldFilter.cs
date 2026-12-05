using System;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Graphics.Effects;
using Terraria.Graphics.Shaders;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets
{
	/// <summary>
	/// The Fundamental Stones' shields as lit bubbles that mirror the world round them (0.18.0, user: "remove the internal lines
	/// grid from the shield of the fundamental stones, so they look more like a bubble visualy pleasing shield. Also improve the
	/// shield visuals adding shadder light effects and reflection to it (like a mirror reflection, but weaker like water
	/// reflection)"). A vanilla scene filter (<c>Assets/Effects/BubbleShield</c>): inside each bubble what's behind it,
	/// shimmering; the world round it mirrored through its centre (a convex mirror), weak; a soap film's rim and the light's
	/// highlights. The stones on screen tell it where they are as vanilla draws them (<see cref="FundamentalStoneTile.SpecialDraw"/>
	/// calls <see cref="Saw"/>, the stone's top-left tile); it runs while one was seen in the last <see cref="SeenTicks"/>
	/// ticks and filters can run (Color or White lighting, not <c>drawToScreen</c>: decompiled <c>Main.DoDraw</c>), fading in
	/// and out with vanilla's filter fade, the stone's own additive bubble sprite fading the other way (<see
	/// cref="SpriteShare"/>): with Retro or Trippy lighting, or a missing shader, the sprite is all there is. Clients only.
	/// </summary>
	public sealed class FundamentalShieldFilter : ModSystem
	{
		public const string FilterName = "Cogpunk:FundamentalShield";
		public const int MaxBubbles = 4, SeenTicks = 20;
		public const float RadiusX = 66f, RadiusY = 74f, Sink = 0.84f;    // game px: the sprite's ellipse (make_fundamental_ruins_art.py) x2

		private static Asset<Effect> shader;
		private static Filter filter;
		private static readonly Vector4[] bubbles = new Vector4[MaxBubbles];
		private static readonly Vector4[] shown = new Vector4[MaxBubbles];
		private static readonly Point[] stones = new Point[MaxBubbles];
		private static readonly uint[] seen = new uint[MaxBubbles];

		internal static Vector4[] Shown => shown;

		public override void Load() {
			if (Main.dedServ || !ModContent.HasAsset("Cogpunk/Assets/Effects/BubbleShield")) {
				return;
			}
			shader = ModContent.Request<Effect>("Cogpunk/Assets/Effects/BubbleShield");
			filter = new Filter(new BubbleShieldShaderData(shader, "BubbleShieldPass"), EffectPriority.Medium);
			Filters.Scene[FilterName] = filter;
		}

		public override void Unload() {
			if (filter != null && filter.IsActive()) {
				filter.Deactivate();
			}
			filter = null;
			shader = null;
		}

		public override void ClearWorld() {
			Array.Clear(bubbles);
			Array.Clear(seen);
		}

		/// <summary>Can the filter draw at all this frame (vanilla captures only then)?</summary>
		private static bool CanRun => filter != null && shader?.IsLoaded == true && !Main.gameMenu && !Main.drawToScreen && Lighting.NotRetro;

		/// <summary>How much of the stone's own bubble sprite to draw: the share the filter isn't drawing (1 when it can't).</summary>
		public static float SpriteShare => CanRun && filter.IsInUse() ? 1f - MathHelper.Clamp(filter.Opacity, 0f, 1f) : 1f;

		/// <summary>A sealed stone drawn this frame, its top-left tile at (<paramref name="i"/>, <paramref name="j"/>): its bubble
		/// stands on its floor, round its middle. Kept in the slot it had, else the stalest.</summary>
		public static void Saw(int i, int j) {
			int slot = -1;
			uint oldest = uint.MaxValue;
			for (int k = 0; k < MaxBubbles; k++) {
				if (stones[k].X == i && stones[k].Y == j && bubbles[k].Z > 0f) {
					slot = k;
					break;
				}
				if (seen[k] < oldest) {
					oldest = seen[k];
					slot = k;
				}
			}
			float floor = (j + FundamentalStoneTile.Height) * 16f;
			stones[slot] = new Point(i, j);
			bubbles[slot] = new Vector4(i * 16f + FundamentalStoneTile.Width * 8f, floor - Sink * RadiusY, RadiusX, RadiusY);
			seen[slot] = Main.GameUpdateCount;
		}

		/// <summary>Clients, every tick: the bubbles still in view, and the filter switched to match.</summary>
		public override void PostUpdateEverything() {
			if (Main.dedServ || filter == null) {
				return;
			}
			bool any = false;
			for (int k = 0; k < MaxBubbles; k++) {
				bool live = bubbles[k].Z > 0f && Main.GameUpdateCount - seen[k] <= SeenTicks;
				shown[k] = live ? bubbles[k] : Vector4.Zero;
				any |= live;
			}
			bool want = any && CanRun;
			if (want && !filter.IsActive()) {
				Filters.Scene.Activate(FilterName, Main.LocalPlayer?.Center ?? Vector2.Zero);
			}
			else if (!want && filter.IsActive()) {
				Filters.Scene.Deactivate(FilterName);
			}
		}
	}

	/// <summary>The bubble filter's shader data: vanilla's uniforms plus the bubbles, the view (<see cref="SceneFilterView"/>)
	/// and the film's colours, set before vanilla applies the pass.</summary>
	public sealed class BubbleShieldShaderData : ScreenShaderData
	{
		private static readonly Vector3 Film = new(198 / 255f, 189 / 255f, 1f), Film2 = new(0.55f, 0.9f, 1f);

		public BubbleShieldShaderData(Asset<Effect> shader, string passName) : base(shader, passName) {
		}

		public override void Apply() {
			Effect fx = Shader;
			if (fx != null) {
				SceneFilterView.Set(fx);
				fx.Parameters["uBubbles"]?.SetValue(FundamentalShieldFilter.Shown);
				fx.Parameters["uSink"]?.SetValue(FundamentalShieldFilter.Sink);
				fx.Parameters["uStrength"]?.SetValue(0.85f + 0.15f * MathF.Sin(Main.GlobalTimeWrappedHourly * 2.4f));
				fx.Parameters["uFilm"]?.SetValue(Film);
				fx.Parameters["uFilm2"]?.SetValue(Film2);
			}
			base.Apply();
		}
	}
}
