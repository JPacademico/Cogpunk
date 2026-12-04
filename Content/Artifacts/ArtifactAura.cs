using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent;
using Terraria.Graphics.Effects;
using Terraria.Graphics.Shaders;
using Terraria.ModLoader;

namespace Cogpunk.Content.Artifacts
{
	/// <summary>
	/// The aura of an artifact lying on the ground (0.16.0, user: "artifact itens should drop floaty (like the manuals) and with
	/// a shadder heavy light distorting aura glow effect"). Two shaders, clients only:
	/// <list type="bullet">
	/// <item><b>The bend</b> (<c>Assets/Effects/ArtifactAura</c>, a vanilla scene filter, <see cref="FilterName"/>): the
	/// finished world image is pulled in towards each artifact on screen and twisted round it, shimmering like heat, its colours
	/// parting a little, with a breathing ring and slow rays of light; the item itself stays sharp, every bend whole 2 px
	/// steps (a scene filter samples the captured screen: vanilla's own filter pipeline, decompiled
	/// <c>FilterManager.EndCapture</c>). Vanilla runs scene filters only with the Color or White lighting modes (decompiled <c>Main.DoDraw</c>: <c>Lighting.NotRetro</c>, not <c>drawToScreen</c>); with
	/// Retro or Trippy lighting the glow below is all there is.</item>
	/// <item><b>The glow</b> (<c>Assets/Effects/ArtifactBloom</c>): a banded halo, core, rays and ring added under the item
	/// before the items are drawn (<see cref="PostDrawTiles"/>), all artifacts in one batch.</item>
	/// </list>
	/// At most <see cref="MaxAuras"/> artifacts on screen are lit (there are two artifacts in all, one of each per world). The
	/// item scan is one pass over <c>Main.item</c> a tick into fixed arrays (no allocation); the filter is switched on and off
	/// only when an artifact comes into or leaves the view (it fades in and out over a second, vanilla's filter fade).
	/// Missing shaders: the item still floats, glows and sparkles (<see cref="ArtifactGlobalItem"/>).
	/// </summary>
	public sealed class ArtifactAura : ModSystem
	{
		public const string FilterName = "Cogpunk:ArtifactAura";
		public const int MaxAuras = 2;
		public const float AuraRadius = 120f, BloomSize = 192f, ViewMargin = 160f;
		public const int BobTicks = 120;
		public const float BobPixels = 2f;

		private static Asset<Effect> screenShader, bloomShader;
		private static Filter filter;
		private static readonly Vector4[] auras = new Vector4[MaxAuras];
		private static readonly Vector2[] centres = new Vector2[MaxAuras];
		private static int count;

		internal static Vector4[] Auras => auras;

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			if (ModContent.HasAsset("Cogpunk/Assets/Effects/ArtifactAura")) {
				screenShader = ModContent.Request<Effect>("Cogpunk/Assets/Effects/ArtifactAura");
				filter = new Filter(new ArtifactAuraShaderData(screenShader, "ArtifactAuraPass")
					.UseColor(new Color(126, 230, 160)).UseSecondaryColor(new Color(255, 211, 92)).UseIntensity(1f), EffectPriority.High);
				Filters.Scene[FilterName] = filter;
			}
			if (ModContent.HasAsset("Cogpunk/Assets/Effects/ArtifactBloom")) {
				bloomShader = ModContent.Request<Effect>("Cogpunk/Assets/Effects/ArtifactBloom");
			}
		}

		public override void Unload() {
			if (filter != null && filter.IsActive()) {
				filter.Deactivate();
			}
			filter = null;
			screenShader = bloomShader = null;
			count = 0;
		}

		public override void ClearWorld() {
			count = 0;
			Array.Clear(auras);
		}

		/// <summary>The bob both the item and its aura share: a whole art pixel up and down.</summary>
		public static float Bob(int whoAmI) {
			uint tick = Main.GameUpdateCount + (uint)(whoAmI * 37);
			return MathF.Round(MathF.Sin(tick * MathHelper.TwoPi / BobTicks) * (BobPixels / 2f)) * 2f;
		}

		/// <summary>Clients, every tick: the artifacts on the ground in view (and a margin), and the filter switched to match.</summary>
		public override void PostUpdateItems() {
			if (Main.dedServ) {
				return;
			}
			count = 0;
			Vector2 view = new Vector2(Main.screenWidth, Main.screenHeight) / Math.Max(0.1f, Main.GameViewMatrix.Zoom.X);
			Vector2 mid = Main.screenPosition + new Vector2(Main.screenWidth, Main.screenHeight) * 0.5f;
			float hx = view.X * 0.5f + ViewMargin, hy = view.Y * 0.5f + ViewMargin;
			for (int i = 0; i < Main.maxItems && count < MaxAuras; i++) {
				Item item = Main.item[i];
				if (!item.active || item.IsAir || !ArtifactSystem.IsArtifact(item.type)) {
					continue;
				}
				Vector2 c = item.Center + new Vector2(0f, Bob(i));
				if (!MathSafety.IsFinite(c) || MathF.Abs(c.X - mid.X) > hx || MathF.Abs(c.Y - mid.Y) > hy) {
					continue;
				}
				centres[count] = c;
				float strength = CogpunkClientConfig.Instance?.ReduceFlashing == true ? 0.6f : 1f;
				auras[count] = new Vector4(c.X, c.Y, AuraRadius, strength);
				count++;
			}
			for (int k = count; k < MaxAuras; k++) {
				auras[k] = Vector4.Zero;
			}
			if (filter == null || screenShader?.IsLoaded != true) {
				return;
			}
			bool want = count > 0;
			if (want && !filter.IsActive()) {
				Filters.Scene.Activate(FilterName, centres[0]);
			}
			else if (!want && filter.IsActive()) {
				Filters.Scene.Deactivate(FilterName);
			}
		}

		/// <summary>The glows, under the items (vanilla draws the items after this hook), in one additive batch through the bloom
		/// shader; restored as nothing was begun (the hook runs between vanilla's batches).</summary>
		public override void PostDrawTiles() {
			if (count == 0 || bloomShader?.IsLoaded != true) {
				return;
			}
			Effect fx = bloomShader.Value;
			fx.Parameters["uTime"]?.SetValue(Main.GlobalTimeWrappedHourly);
			fx.Parameters["uCells"]?.SetValue(BloomSize * 0.25f);
			SpriteBatch sb = Main.spriteBatch;
			sb.Begin(SpriteSortMode.Deferred, BlendState.Additive, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx,
				Main.GameViewMatrix.TransformationMatrix);
			try {
				Texture2D px = TextureAssets.MagicPixel.Value;
				float pulse = 0.8f + 0.2f * MathF.Sin(Main.GlobalTimeWrappedHourly * 2.2f);
				for (int k = 0; k < count; k++) {
					Vector2 topLeft = centres[k] - new Vector2(BloomSize * 0.5f) - Main.screenPosition;
					topLeft = new Vector2(MathF.Round(topLeft.X / 2f) * 2f, MathF.Round(topLeft.Y / 2f) * 2f);
					Color hue = ArtifactRarity.Tint;
					hue.A = (byte)(130 * pulse * auras[k].W);
					sb.Draw(px, new Rectangle((int)topLeft.X, (int)topLeft.Y, (int)BloomSize, (int)BloomSize), hue);   // texture coords 0..1 across
				}
			}
			finally {
				sb.End();
			}
		}
	}

	/// <summary>The scene filter's shader data: vanilla's uniforms (<see cref="ScreenShaderData.Apply"/>) plus the artifacts on
	/// screen (<c>uArtifacts</c>: centre, radius, strength) and the view in world px (<see cref="Core.Visuals.SceneFilterView"/>:
	/// vanilla's own <c>uScreenPosition</c> is shifted by <c>Main.offScreenRange</c>, which put the bend 192 px right of and
	/// below the item until 0.17.0), set before vanilla applies the pass.</summary>
	public sealed class ArtifactAuraShaderData : ScreenShaderData
	{
		public ArtifactAuraShaderData(Asset<Effect> shader, string passName) : base(shader, passName) {
		}

		public override void Apply() {
			Effect fx = Shader;
			if (fx != null) {
				fx.Parameters["uArtifacts"]?.SetValue(ArtifactAura.Auras);
				Core.Visuals.SceneFilterView.Set(fx);
			}
			base.Apply();
		}
	}
}
