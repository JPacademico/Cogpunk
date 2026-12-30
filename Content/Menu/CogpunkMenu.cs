using System;
using System.Reflection;
using Cogpunk.Content.Secrets;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Menu
{
	/// <summary>
	/// Blank surface background style used exclusively while <see cref="CogpunkMenu"/> is active so vanilla does not render
	/// surface forest hills behind the subterranean Fundamental Ruins sanctum.
	/// </summary>
	public sealed class CogpunkMenuBackgroundStyle : ModSurfaceBackgroundStyle
	{
		public override void ModifyFarFades(float[] fades, float transitionSpeed) {
			for (int i = 0; i < fades.Length; i++) {
				if (i == Slot) {
					fades[i] = Math.Min(1f, fades[i] + transitionSpeed);
				}
				else {
					fades[i] = Math.Max(0f, fades[i] - transitionSpeed);
				}
			}
		}

		public override int ChooseFarTexture() => -1;
		public override int ChooseMiddleTexture() => -1;
		public override int ChooseCloseTexture(ref float scale, ref double parallax, ref float a, ref float b) => -1;
	}

	/// <summary>
	/// Cogpunk's custom main menu screen: an upgraded multi-plane subterranean Fundamental Ruins sanctum (sunken
	/// Ghedalari ziggurat &amp; broken celestial ring-gate, vaulted fluted colonnade &amp; bronze aether-braziers,
	/// flanking Fundamental Stone monoliths, and a reflective subterranean water pool) lit by
	/// <c>Assets/Effects/MenuRuinsLighting.fxc</c> with strong shadow-amplified rune illuminance/glow and real-time
	/// 3D normal-mapped dynamic cursor illumination, backed by the seamless
	/// <c>Assets/Music/fundamental_echos.ogg</c> soundtrack.
	/// <para>The logo is the user's own drawing (0.98.0, 2026-12-30: "chance the main menu logo to be the cogpunk logo i give on this prompt"; <c>art/ui/logo</c>). It is drawn here, not by the loader: on whole
	/// screen pixels and never turned or scaled by a fraction (vanilla sways and swells its logo, which would tear pixel art), with steam from its chimney and the light of its firebox on top (<see cref="DrawLogo"/>).</para>
	/// </summary>
	public sealed class CogpunkMenu : ModMenu
	{
		private const string MenuAssetPath = "Cogpunk/Content/Menu/";
		private const string FxAssetPath = "Cogpunk/Assets/Effects/";
		private const int MoteFrames = 3;
		private const int MaxMotes = 44;

		private struct MenuMote
		{
			public bool Active;
			public byte Layer;      // 0 = mid-sanctum spore, 1 = foreground water/monolith spore
			public Vector2 Pos;     // normalized [0..1] screen coords so resolution changes never orphan particles
			public Vector2 Vel;     // normalized velocity per tick
			public ushort Age;
			public ushort Life;
			public byte Seed;
		}

		/// <summary>In the logo's own pixels (240 x 75): the chimney's mouth and the middle of the firebox.</summary>
		private const int ChimneyX = 10, ChimneyY = 7, FireX = 7, FireY = 44;
		/// <summary>The steam: how many puffs there are at a time, what each lives (seconds), how far it rises (the logo's pixels), and its frames.</summary>
		private const int Puffs = 4, PuffRise = 17, PuffFrames = 6;
		private const double PuffLife = 2.8;

		private static Asset<Texture2D> sunTex, moonTex, moteTex, cursorHaloTex, logoTex, steamTex;
		private static Asset<Texture2D> farTex, farGlowTex, farNormTex, farLightTex;
		private static Asset<Texture2D> midTex, midGlowTex, midNormTex, midLightTex;
		private static Asset<Texture2D> closeTex, closeGlowTex, closeNormTex, closeLightTex;
		private static Asset<Effect> lightingShader;

		private static readonly MenuMote[] motes = new MenuMote[MaxMotes];
		private static uint menuTick;
		/// <summary>The planes' scroll runs on real time, read every drawn frame: the game's own clocks only move on its
		/// 60 updates a second, so on a faster screen a frame often repeated the last position, and the slow planes stepped a
		/// whole pixel at uneven intervals. Their speeds (px a second) are the old per-tick ones x 60.</summary>
		private static readonly System.Diagnostics.Stopwatch clock = System.Diagnostics.Stopwatch.StartNew();
		public const double FarSpeed = 3.0, MidSpeed = 6.0, CloseSpeed = 9.0, WaveSpeed = 0.51;
		private static Vector2 smoothParallax;
		private static Vector2 smoothCursorPx;
		private static bool cursorInitialized;
		private static bool seededMotes;

		public override string DisplayName => Language.GetTextValue("Mods.Cogpunk.Menu.DisplayName");

		public override Asset<Texture2D> SunTexture => sunTex ??= ModContent.Request<Texture2D>(MenuAssetPath + "MenuSun");

		public override Asset<Texture2D> Logo => logoTex ??= ModContent.Request<Texture2D>(MenuAssetPath + "CogpunkLogo");

		public override Asset<Texture2D> MoonTexture => moonTex ??= ModContent.Request<Texture2D>(MenuAssetPath + "MenuMoon");

		public override int Music => MusicLoader.GetMusicSlot(Mod, FundamentalRuinsBiome.RuinsMusicPath);

		public override ModSurfaceBackgroundStyle MenuBackgroundStyle => ModContent.GetInstance<CogpunkMenuBackgroundStyle>();

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			sunTex = ModContent.Request<Texture2D>(MenuAssetPath + "MenuSun");
			moonTex = ModContent.Request<Texture2D>(MenuAssetPath + "MenuMoon");
			moteTex = ModContent.Request<Texture2D>(MenuAssetPath + "MenuRuinsMote");
			logoTex = ModContent.Request<Texture2D>(MenuAssetPath + "CogpunkLogo");
			steamTex = ModContent.Request<Texture2D>(MenuAssetPath + "CogpunkLogo_Steam");

			farTex = ModContent.Request<Texture2D>(MenuAssetPath + "MenuRuinsFar");
			farGlowTex = ModContent.Request<Texture2D>(MenuAssetPath + "MenuRuinsFar_Glow");
			midTex = ModContent.Request<Texture2D>(MenuAssetPath + "MenuRuinsMid");
			midGlowTex = ModContent.Request<Texture2D>(MenuAssetPath + "MenuRuinsMid_Glow");
			closeTex = ModContent.Request<Texture2D>(MenuAssetPath + "MenuRuinsClose");
			closeGlowTex = ModContent.Request<Texture2D>(MenuAssetPath + "MenuRuinsClose_Glow");

			farNormTex = ModContent.Request<Texture2D>(FxAssetPath + "MenuRuinsFar_Normal");
			farLightTex = ModContent.Request<Texture2D>(FxAssetPath + "MenuRuinsFar_Light");
			midNormTex = ModContent.Request<Texture2D>(FxAssetPath + "MenuRuinsMid_Normal");
			midLightTex = ModContent.Request<Texture2D>(FxAssetPath + "MenuRuinsMid_Light");
			closeNormTex = ModContent.Request<Texture2D>(FxAssetPath + "MenuRuinsClose_Normal");
			closeLightTex = ModContent.Request<Texture2D>(FxAssetPath + "MenuRuinsClose_Light");
			cursorHaloTex = ModContent.Request<Texture2D>(FxAssetPath + "MenuCursorHalo");

			if (ModContent.HasAsset(FxAssetPath + "MenuRuinsLighting")) {
				lightingShader = ModContent.Request<Effect>(FxAssetPath + "MenuRuinsLighting");
			}
		}

		public override void Unload() {
			sunTex = moonTex = moteTex = cursorHaloTex = logoTex = steamTex = null;
			farTex = farGlowTex = farNormTex = farLightTex = null;
			midTex = midGlowTex = midNormTex = midLightTex = null;
			closeTex = closeGlowTex = closeNormTex = closeLightTex = null;
			lightingShader = null;
			Array.Clear(motes, 0, motes.Length);
			seededMotes = false;
			cursorInitialized = false;
		}

		public override void OnSelected() {
			seededMotes = false;
			cursorInitialized = false;
		}

		public override void Update(bool isOnTitleScreen) {
			menuTick++;
			if (!seededMotes) {
				SeedInitialMotes();
				seededMotes = true;
			}

			bool reduceFlash = CogpunkClientConfig.Instance?.ReduceFlashing ?? false;
			if (menuTick % (reduceFlash ? 14u : 8u) == 0) {
				SpawnMote();
			}

			for (int i = 0; i < MaxMotes; i++) {
				if (!motes[i].Active) {
					continue;
				}
				ref MenuMote m = ref motes[i];
				m.Age++;
				if (m.Age >= m.Life) {
					m.Active = false;
					continue;
				}
				float sway = MathF.Sin(m.Age * 0.038f + m.Seed * 0.3f) * 0.00028f;
				m.Pos.X = (m.Pos.X + m.Vel.X + sway + 1f) % 1f;
				m.Pos.Y += m.Vel.Y;
				if (m.Pos.Y < -0.05f) {
					m.Active = false;
				}
			}
		}

		private static void SeedInitialMotes() {
			Array.Clear(motes, 0, motes.Length);
			for (int k = 0; k < 26; k++) {
				SpawnMote();
				if (motes[k].Active) {
					motes[k].Pos.Y = Main.rand.NextFloat(0.14f, 0.90f);
					motes[k].Age = (ushort)Main.rand.Next(0, motes[k].Life / 2);
				}
			}
		}

		private static void SpawnMote() {
			for (int i = 0; i < MaxMotes; i++) {
				if (!motes[i].Active) {
					byte layer = (byte)(Main.rand.NextBool(3) ? 1 : 0);
					motes[i] = new MenuMote {
						Active = true,
						Layer = layer,
						Pos = new Vector2(Main.rand.NextFloat(0.03f, 0.97f), Main.rand.NextFloat(0.76f, 0.94f)),
						Vel = new Vector2(Main.rand.NextFloat(-0.00012f, 0.00018f), Main.rand.NextFloat(-0.00085f, -0.00038f)),
						Age = 0,
						Life = (ushort)Main.rand.Next(220, 380),
						Seed = (byte)Main.rand.Next(256),
					};
					return;
				}
			}
		}

		public override bool PreDrawLogo(SpriteBatch spriteBatch, ref Vector2 logoDrawCenter, ref float logoRotation, ref float logoScale, ref Color drawColor) {
			GraphicsDevice gd = Main.graphics.GraphicsDevice;
			Viewport vp = gd.Viewport;
			int bw = Math.Max(1, vp.Width);
			int bh = Math.Max(1, vp.Height);

			// Convert UI-scaled Main.MouseScreen into exact backbuffer pixel coordinates (matches Matrix.Identity)
			Vector2 targetCursorPx = Vector2.Transform(Main.MouseScreen, Main.UIScaleMatrix);
			targetCursorPx.X = MathHelper.Clamp(targetCursorPx.X, 0f, bw);
			targetCursorPx.Y = MathHelper.Clamp(targetCursorPx.Y, 0f, bh);
			if (!cursorInitialized || !MathSafety.IsFinite(smoothCursorPx)) {
				smoothCursorPx = targetCursorPx;
				cursorInitialized = true;
			}
			else {
				smoothCursorPx = Vector2.Lerp(smoothCursorPx, targetCursorPx, 0.28f);
			}

			Vector2 normMouse = new((targetCursorPx.X / bw) - 0.5f, (targetCursorPx.Y / bh) - 0.5f);
			smoothParallax = Vector2.Lerp(smoothParallax, normMouse, 0.045f);

			bool reduceFlash = CogpunkClientConfig.Instance?.ReduceFlashing ?? false;
			float pulse = reduceFlash
				? 0.90f
				: 0.84f + 0.16f * MathF.Sin(menuTick * 0.035f);
			float brazierFlicker = reduceFlash
				? 0.92f
				: 0.88f + 0.12f * MathF.Sin(menuTick * 0.09f + 1.1f);

			// Integer pixel-art scale that covers the entire backbuffer height cleanly (960x540 * 2 = 1920x1080)
			int artScale = Math.Max(1, (int)MathF.Ceiling(bh / 540f));
			float scaleRatio = artScale / 2f; // 1.0 at 1080p, 1.5 at 1440p, 2.0 at 4K
			double seconds = clock.Elapsed.TotalSeconds;
			float waveTime = (float)(seconds * WaveSpeed % 100.0);

			Effect fx = lightingShader != null && lightingShader.IsLoaded ? lightingShader.Value : null;
			bool own = false;

			try {
				if (fx != null
					&& farNormTex is { IsLoaded: true } && farLightTex is { IsLoaded: true }
					&& midNormTex is { IsLoaded: true } && midLightTex is { IsLoaded: true }
					&& closeNormTex is { IsLoaded: true } && closeLightTex is { IsLoaded: true }) {
					fx.Parameters["uCursorPos"]?.SetValue(smoothCursorPx);
					fx.Parameters["uCursorColor"]?.SetValue(new Vector3(1.00f, 0.86f, 0.62f));

					DrawLitPlane(spriteBatch, gd, fx, farTex, farNormTex, farLightTex, farGlowTex,
						bw, bh, artScale,
						scrollX: Scroll(seconds, FarSpeed) + smoothParallax.X * 14f * scaleRatio,
						offsetY: smoothParallax.Y * 6f * scaleRatio,
						ambientTint: new Vector3(0.14f, 0.19f, 0.29f),
						cursorRadiusPx: 540f * scaleRatio,
						cursorZPx: 220f * scaleRatio,
						cursorIntensity: 0.78f,
						glowStrength: 1.30f * pulse,
						shadowGlowBoost: 2.35f,
						waterSpecBoost: 0.30f,
						waveTime: waveTime);

					DrawLitPlane(spriteBatch, gd, fx, midTex, midNormTex, midLightTex, midGlowTex,
						bw, bh, artScale,
						scrollX: Scroll(seconds, MidSpeed) + smoothParallax.X * 28f * scaleRatio,
						offsetY: smoothParallax.Y * 11f * scaleRatio,
						ambientTint: new Vector3(0.10f, 0.14f, 0.22f),
						cursorRadiusPx: 440f * scaleRatio,
						cursorZPx: 135f * scaleRatio,
						cursorIntensity: 1.18f,
						glowStrength: 1.42f * brazierFlicker,
						shadowGlowBoost: 2.65f,
						waterSpecBoost: 0.40f,
						waveTime: waveTime);

					// Mid-depth drifting bioluminescent spores (alpha/additive pass)
					spriteBatch.End();
					ClearAuxTextureSlots(gd);
					spriteBatch.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.PointClamp,
						DepthStencilState.None, RasterizerState.CullNone, null, Matrix.Identity);
					DrawMotes(spriteBatch, layerFilter: 0, bw, bh, artScale, smoothCursorPx, 360f * scaleRatio);

					DrawLitPlane(spriteBatch, gd, fx, closeTex, closeNormTex, closeLightTex, closeGlowTex,
						bw, bh, artScale,
						scrollX: Scroll(seconds, CloseSpeed) + smoothParallax.X * 44f * scaleRatio,
						offsetY: smoothParallax.Y * 16f * scaleRatio,
						ambientTint: new Vector3(0.08f, 0.11f, 0.18f),
						cursorRadiusPx: 390f * scaleRatio,
						cursorZPx: 82f * scaleRatio,
						cursorIntensity: 1.45f,
						glowStrength: 1.50f * pulse,
						shadowGlowBoost: 2.85f,
						waterSpecBoost: 0.62f,
						waveTime: waveTime);
				}
				else {
					// Hardware/async-load fallback: dark tinted planes + additive _Glow
					spriteBatch.End();
					spriteBatch.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.PointClamp,
						DepthStencilState.None, RasterizerState.CullNone, null, Matrix.Identity);
					DrawFallbackPlane(spriteBatch, farTex, farGlowTex, bw, bh, artScale, Scroll(seconds, FarSpeed), new Color(45, 58, 82), pulse);
					DrawFallbackPlane(spriteBatch, midTex, midGlowTex, bw, bh, artScale, Scroll(seconds, MidSpeed), new Color(34, 46, 68), brazierFlicker);
					DrawMotes(spriteBatch, layerFilter: 0, bw, bh, artScale, smoothCursorPx, 360f * scaleRatio);
					DrawFallbackPlane(spriteBatch, closeTex, closeGlowTex, bw, bh, artScale, Scroll(seconds, CloseSpeed), new Color(26, 36, 56), pulse);
				}

				spriteBatch.End();
				ClearAuxTextureSlots(gd);
				spriteBatch.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.LinearClamp,
					DepthStencilState.None, RasterizerState.CullNone, null, Matrix.Identity);

				if (cursorHaloTex != null && cursorHaloTex.IsLoaded) {
					Texture2D halo = cursorHaloTex.Value;
					Vector2 haloOrigin = new(halo.Width * 0.5f, halo.Height * 0.5f);
					float haloScale = (420f * scaleRatio) / halo.Width;
					Color auraCol = new Color(255, 224, 168, 0) * (reduceFlash ? 0.22f : 0.26f);
					spriteBatch.Draw(halo, smoothCursorPx, null, auraCol, 0f, haloOrigin, haloScale, SpriteEffects.None, 0f);

					Color innerCol = new Color(255, 240, 200, 0) * 0.20f;
					spriteBatch.Draw(halo, smoothCursorPx, null, innerCol, 0f, haloOrigin, haloScale * 0.28f, SpriteEffects.None, 0f);
				}

				spriteBatch.End();
				spriteBatch.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.PointClamp,
					DepthStencilState.None, RasterizerState.CullNone, null, Matrix.Identity);
				DrawMotes(spriteBatch, layerFilter: 1, bw, bh, artScale, smoothCursorPx, 380f * scaleRatio);

				// Keep the logo and menu switcher label fully lit regardless of vanilla's background time-of-day
				drawColor = Color.White;
				// vanilla spins the logo away while a drunk world is made and turns it over for a remixed one: it draws ours itself then
				own = logoScale > 0.85f && MathF.Abs(logoRotation) < 0.1f && DrawLogo(spriteBatch, logoDrawCenter, seconds, reduceFlash);
			}
			finally {
				ClearAuxTextureSlots(gd);
				spriteBatch.End();
				spriteBatch.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.LinearClamp,
					DepthStencilState.None, RasterizerState.CullCounterClockwise, null, Main.UIScaleMatrix);
			}
			return !own;
		}

		/// <summary>
		/// The logo round <paramref name="centre"/> (where vanilla has its own, in the interface's units): each of its pixels the same whole number of the screen's at any interface scale. Behind it steam rises from the
		/// chimney, on its grid; over the firebox the fire's light breathes. The batch is a point-sampled one in screen pixels; false when the picture isn't there yet.
		/// </summary>
		private static bool DrawLogo(SpriteBatch sb, Vector2 centre, double seconds, bool calm) {
			if (logoTex is not { IsLoaded: true }) {
				return false;
			}
			Texture2D tex = logoTex.Value;
			int px = Math.Max(1, (int)MathF.Round(2f * Main.UIScale)), w = tex.Width / 2 * px, h = tex.Height / 2 * px;
			Vector2 at = Vector2.Transform(centre, Main.UIScaleMatrix);
			int left = (int)MathF.Round(at.X) - w / 2, top = (int)MathF.Round(at.Y) - h / 2;
			if (steamTex is { IsLoaded: true }) {
				Texture2D steam = steamTex.Value;
				int cell = steam.Width / 2, tall = steam.Height / PuffFrames;
				for (int k = 0; k < Puffs; k++) {
					double age = (seconds / PuffLife + k / (double)Puffs) % 1.0;
					float t = (float)age;
					int frame = Math.Clamp((int)(t * PuffFrames), 0, PuffFrames - 1);
					int rise = (int)MathF.Round(PuffRise * MathF.Pow(t, 0.8f)), drift = (int)MathF.Round(5f * t * t + 1.5f * MathF.Sin(t * 5f + k * 1.7f) * t);
					var dst = new Rectangle(left + (ChimneyX + drift - cell / 2) * px, top + (ChimneyY - rise - cell + 2) * px, cell * px, tall / 2 * px);
					sb.Draw(steam, dst, new Rectangle(0, frame * tall, steam.Width, tall), Color.White * (0.85f * Math.Min(1f, (1f - t) * 3f)));
				}
			}
			sb.Draw(tex, new Rectangle(left, top, w, h), Color.White);
			if (cursorHaloTex is { IsLoaded: true }) {
				float breath = calm ? 0.24f : 0.24f + 0.05f * MathF.Sin((float)(seconds * 7.3 % (Math.PI * 2))) + 0.04f * MathF.Sin((float)(seconds * 12.1 % (Math.PI * 2)));
				int glow = 30 * px;
				sb.Draw(cursorHaloTex.Value, new Rectangle(left + FireX * px - glow / 2, top + FireY * px - glow / 2, glow, glow), new Color(255, 132, 48, 0) * breath);
			}
			return true;
		}

		/// <summary>How far (px) a plane moving <paramref name="speed"/> px a second has scrolled; kept small (the planes wrap at
		/// their width, far under this) so the float keeps its sub-pixel precision.</summary>
		private static float Scroll(double seconds, double speed) => (float)(seconds * speed % 61440.0);

		private static void ClearAuxTextureSlots(GraphicsDevice gd) {
			gd.Textures[1] = null;
			gd.Textures[2] = null;
			gd.Textures[3] = null;
		}

		private static void DrawLitPlane(SpriteBatch sb, GraphicsDevice gd, Effect fx,
			Asset<Texture2D> albedoAsset, Asset<Texture2D> normalAsset, Asset<Texture2D> lightAsset, Asset<Texture2D> glowAsset,
			int bw, int bh, int scale, float scrollX, float offsetY,
			Vector3 ambientTint, float cursorRadiusPx, float cursorZPx, float cursorIntensity,
			float glowStrength, float shadowGlowBoost, float waterSpecBoost, float waveTime) {
			if (albedoAsset == null || !albedoAsset.IsLoaded) {
				return;
			}
			Texture2D tex = albedoAsset.Value;
			int tileW = tex.Width * scale;
			int tileH = tex.Height * scale;
			if (tileW <= 0 || tileH <= 0) {
				return;
			}

			// sub-pixel: the shader samples the plane sharp-bilinear, so a fractional position glides
			float wrap = float.IsFinite(scrollX) ? scrollX % tileW : 0f;
			if (wrap < 0f) {
				wrap += tileW;
			}
			float startX = -wrap;
			// Anchor plane bottom to the bottom of the screen (with subtle vertical parallax margin)
			int drawY = (int)MathF.Round((bh - tileH) * 0.5f + offsetY);
			drawY = Math.Clamp(drawY, bh - tileH, 0);

			float invRadSq = 1f / Math.Max(100f, cursorRadiusPx * cursorRadiusPx);
			fx.Parameters["uAmbientTint"]?.SetValue(ambientTint);
			fx.Parameters["uLightParams"]?.SetValue(new Vector4(invRadSq, cursorZPx, cursorIntensity, waveTime));
			fx.Parameters["uGlowParams"]?.SetValue(new Vector4(glowStrength, shadowGlowBoost, waterSpecBoost, 1f));
			fx.Parameters["uTexSize"]?.SetValue(new Vector2(tex.Width, tex.Height));
			fx.Parameters["uTexelPx"]?.SetValue((float)scale);

			// linear samplers: the shader keeps the texels crisp itself (SharpUV), blending only across a texel edge
			sb.End();
			sb.Begin(SpriteSortMode.Immediate, BlendState.AlphaBlend, SamplerState.LinearClamp,
				DepthStencilState.None, RasterizerState.CullNone, fx, Matrix.Identity);

			gd.Textures[1] = normalAsset.Value;
			gd.Textures[2] = lightAsset.Value;
			gd.Textures[3] = glowAsset != null && glowAsset.IsLoaded ? glowAsset.Value : null;
			gd.SamplerStates[1] = SamplerState.LinearClamp;
			gd.SamplerStates[2] = SamplerState.LinearClamp;
			gd.SamplerStates[3] = SamplerState.LinearClamp;

			for (float x = startX; x < bw + tileW; x += tileW) {
				if (x + tileW <= 0f || x >= bw) {
					continue;
				}
				fx.Parameters["uLayerRect"]?.SetValue(new Vector4(x, drawY, tileW, tileH));
				fx.CurrentTechnique.Passes[0].Apply();
				sb.Draw(tex, new Vector2(x, drawY), null, Color.White, 0f, Vector2.Zero, (float)scale, SpriteEffects.None, 0f);
			}
		}

		private static void DrawFallbackPlane(SpriteBatch sb, Asset<Texture2D> baseAsset, Asset<Texture2D> glowAsset,
			int bw, int bh, int scale, float scrollX, Color shadowTint, float pulse) {
			if (baseAsset == null || !baseAsset.IsLoaded) {
				return;
			}
			Texture2D tex = baseAsset.Value;
			int tileW = tex.Width * scale;
			int tileH = tex.Height * scale;
			if (tileW <= 0) {
				return;
			}
			int wrap = ((int)MathF.Floor(scrollX) % tileW + tileW) % tileW;
			int drawY = Math.Clamp((bh - tileH) / 2, bh - tileH, 0);
			Texture2D glow = glowAsset != null && glowAsset.IsLoaded ? glowAsset.Value : null;
			Color glowCol = new Color(160, 235, 255, 0) * pulse;

			for (int x = -wrap; x < bw + tileW; x += tileW) {
				Rectangle dst = new(x, drawY, tileW, tileH);
				sb.Draw(tex, dst, shadowTint);
				if (glow != null) {
					sb.Draw(glow, dst, glowCol);
				}
			}
		}

		private static void DrawMotes(SpriteBatch sb, byte layerFilter, int bw, int bh, int artScale, Vector2 cursorPx, float cursorRadius) {
			if (moteTex == null || !moteTex.IsLoaded) {
				return;
			}
			Texture2D tex = moteTex.Value;
			int cellH = tex.Height / MoteFrames;
			Vector2 origin = new(tex.Width * 0.5f, cellH * 0.5f);
			float moteScale = Math.Max(1f, artScale * 0.5f);
			float invRadSq = 1f / Math.Max(1f, cursorRadius * cursorRadius);

			for (int i = 0; i < MaxMotes; i++) {
				ref readonly MenuMote m = ref motes[i];
				if (!m.Active || m.Layer != layerFilter) {
					continue;
				}
				float t = m.Age / (float)Math.Max((ushort)1, m.Life);
				float env = MathF.Sin(t * MathF.PI);
				Vector2 pos = new(MathF.Round(m.Pos.X * bw), MathF.Round(m.Pos.Y * bh));

				float dSq = Vector2.DistanceSquared(pos, cursorPx);
				float cursorLit = MathHelper.Clamp(1f - dSq * invRadSq, 0f, 1f);
				float intensity = env * (0.42f + 0.58f * cursorLit);

				int frame = (m.Age / 10 + m.Seed) % MoteFrames;
				Rectangle src = new(0, frame * cellH, tex.Width, cellH);
				byte r = (byte)MathHelper.Lerp(110f, 255f, cursorLit);
				byte g = (byte)MathHelper.Lerp(235f, 245f, cursorLit);
				byte b = (byte)MathHelper.Lerp(255f, 205f, cursorLit);
				Color col = new Color(r, g, b, 0) * intensity;
				sb.Draw(tex, pos, src, col, 0f, origin, moteScale, SpriteEffects.None, 0f);
			}
		}
	}

	/// <summary>
	/// Automatically activates <see cref="CogpunkMenu"/> once when Cogpunk finishes loading on a client if the title screen is
	/// still on a default vanilla/tModLoader menu, while allowing the player to switch menus freely afterwards.
	/// </summary>
	public sealed class CogpunkMenuAutoSelectSystem : ModSystem
	{
		private static bool appliedThisLoad;

		public override void PostSetupContent() {
			if (Main.dedServ) {
				return;
			}
			appliedThisLoad = false;
			TrySelectCogpunkMenu(duringLoad: true);
		}

		public override void Unload() {
			appliedThisLoad = false;
		}

		internal static void TrySelectCogpunkMenu(bool duringLoad) {
			if (appliedThisLoad || Main.dedServ) {
				return;
			}
			appliedThisLoad = true;
			try {
				CogpunkMenu menu = ModContent.GetInstance<CogpunkMenu>();
				if (menu == null) {
					return;
				}
				Type loaderType = typeof(MenuLoader);
				FieldInfo lastField = loaderType.GetField("LastSelectedModMenu", BindingFlags.Static | BindingFlags.NonPublic);
				FieldInfo switchField = loaderType.GetField("switchToMenu", BindingFlags.Static | BindingFlags.NonPublic);
				if (lastField != null) {
					string currentSaved = lastField.GetValue(null) as string;
					if (string.IsNullOrEmpty(currentSaved) || currentSaved == "Terraria/MenutML" || duringLoad) {
						lastField.SetValue(null, menu.FullName);
					}
				}
				switchField?.SetValue(null, menu);
			}
			catch (Exception e) {
				SafeLog.Warn("Menu.AutoSelect", "Could not auto-select CogpunkModMenu: " + e.Message);
			}
		}
	}
}
