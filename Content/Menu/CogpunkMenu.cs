using System;
using System.Reflection;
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
	/// forest hills behind the custom steampunk city skyline.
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
	/// Cogpunk's custom stylized main menu screen and musical theme (0.6.1 update).
	/// Renders a smooth atmospheric twilight sky, drifting dusk cloud banks, distant airship &amp; aqueduct horizon,
	/// a detailed distant steampunk clocktower/observatory skyline, subtle chimney steam &amp; ember motes, and the
	/// official Cogpunk logo with a softly breathing furnace firebox, backed by <c>Assets/Music/CogpunkTheme.wav</c>.
	/// </summary>
	public sealed class CogpunkMenu : ModMenu
	{
		private const string AssetPath = "Cogpunk/Content/Menu/";
		private const int SteamFrames = 4;
		private const int SparkFrames = 3;
		private const int MaxMotes = 48;

		private struct MenuMote
		{
			public bool Active;
			public byte Kind;       // 0 = distant chimney steam wisp, 1 = subtle rising ember
			public Vector2 Pos;
			public Vector2 Vel;
			public ushort Age;
			public ushort Life;
			public byte Seed;
		}

		private static Asset<Texture2D> logoTex, logoGlowTex;
		private static Asset<Texture2D> skyTex, cloudsTex, farHorizonTex, farCityTex, farCityGlowTex;
		private static Asset<Texture2D> steamPuffTex, sparkTex, sunTex, moonTex;

		private static readonly MenuMote[] motes = new MenuMote[MaxMotes];
		private static uint menuTick;
		private static Vector2 smoothMouse;
		private static bool seededMotes;

		public override string DisplayName => Language.GetTextValue("Mods.Cogpunk.Menu.DisplayName");

		public override Asset<Texture2D> Logo => logoTex ??= ModContent.Request<Texture2D>(AssetPath + "CogpunkLogo");

		public override Asset<Texture2D> SunTexture => sunTex ??= ModContent.Request<Texture2D>(AssetPath + "MenuSun");

		public override Asset<Texture2D> MoonTexture => moonTex ??= ModContent.Request<Texture2D>(AssetPath + "MenuMoon");

		public override int Music => MusicLoader.GetMusicSlot(Mod, "Assets/Music/CogpunkTheme");

		public override ModSurfaceBackgroundStyle MenuBackgroundStyle => ModContent.GetInstance<CogpunkMenuBackgroundStyle>();

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			logoTex = ModContent.Request<Texture2D>(AssetPath + "CogpunkLogo");
			logoGlowTex = ModContent.Request<Texture2D>(AssetPath + "CogpunkLogo_Glow");
			skyTex = ModContent.Request<Texture2D>(AssetPath + "MenuSky");
			cloudsTex = ModContent.Request<Texture2D>(AssetPath + "MenuClouds");
			farHorizonTex = ModContent.Request<Texture2D>(AssetPath + "MenuFarHorizon");
			farCityTex = ModContent.Request<Texture2D>(AssetPath + "MenuFarCity");
			farCityGlowTex = ModContent.Request<Texture2D>(AssetPath + "MenuFarCity_Glow");
			steamPuffTex = ModContent.Request<Texture2D>(AssetPath + "MenuSteamPuff");
			sparkTex = ModContent.Request<Texture2D>(AssetPath + "MenuSpark");
			sunTex = ModContent.Request<Texture2D>(AssetPath + "MenuSun");
			moonTex = ModContent.Request<Texture2D>(AssetPath + "MenuMoon");
		}

		public override void Unload() {
			logoTex = logoGlowTex = null;
			skyTex = cloudsTex = farHorizonTex = farCityTex = farCityGlowTex = null;
			steamPuffTex = sparkTex = sunTex = moonTex = null;
			Array.Clear(motes, 0, motes.Length);
			seededMotes = false;
		}

		public override void OnSelected() {
			seededMotes = false;
		}

		public override void Update(bool isOnTitleScreen) {
			Main.dayTime = false;
			Main.time = 16200.0;
			menuTick++;

			int sw = Math.Max(800, Main.screenWidth);
			int sh = Math.Max(600, Main.screenHeight);
			if (!seededMotes) {
				SeedInitialMotes(sw, sh);
				seededMotes = true;
			}

			bool reduceFlash = CogpunkClientConfig.Instance?.ReduceFlashing ?? false;
			if (menuTick % 12 == 0) {
				SpawnSteam(sw, sh);
			}
			if (menuTick % (reduceFlash ? 10u : 6u) == 0) {
				SpawnSpark(sw, sh);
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
				float sway = MathF.Sin(m.Age * 0.05f + m.Seed * 0.4f) * (m.Kind == 0 ? 0.18f : 0.35f);
				m.Pos.X += m.Vel.X + sway;
				m.Pos.Y += m.Vel.Y;
				if (m.Kind == 0) {
					m.Vel.Y *= 0.996f;
				}
			}
		}

		private static void SeedInitialMotes(int sw, int sh) {
			Array.Clear(motes, 0, motes.Length);
			for (int k = 0; k < 20; k++) {
				if (k % 2 == 0) {
					SpawnSteam(sw, sh);
				}
				else {
					SpawnSpark(sw, sh);
				}
				if (motes[k].Active) {
					motes[k].Pos.Y -= Main.rand.NextFloat(20f, sh * 0.35f);
					motes[k].Age = (ushort)Main.rand.Next(0, motes[k].Life / 2);
				}
			}
		}

		private static void SpawnSteam(int sw, int sh) {
			int slot = FindFreeSlot();
			if (slot < 0) {
				return;
			}
			motes[slot] = new MenuMote {
				Active = true,
				Kind = 0,
				Pos = new Vector2(Main.rand.NextFloat(40f, sw - 40f), sh - Main.rand.NextFloat(140f, 230f)),
				Vel = new Vector2(Main.rand.NextFloat(0.12f, 0.38f), Main.rand.NextFloat(-0.72f, -0.35f)),
				Age = 0,
				Life = (ushort)Main.rand.Next(150, 240),
				Seed = (byte)Main.rand.Next(256),
			};
		}

		private static void SpawnSpark(int sw, int sh) {
			int slot = FindFreeSlot();
			if (slot < 0) {
				return;
			}
			motes[slot] = new MenuMote {
				Active = true,
				Kind = 1,
				Pos = new Vector2(Main.rand.NextFloat(20f, sw - 20f), sh - Main.rand.NextFloat(24f, 140f)),
				Vel = new Vector2(Main.rand.NextFloat(0.18f, 0.65f), Main.rand.NextFloat(-1.35f, -0.65f)),
				Age = 0,
				Life = (ushort)Main.rand.Next(120, 220),
				Seed = (byte)Main.rand.Next(256),
			};
		}

		private static int FindFreeSlot() {
			for (int i = 0; i < MaxMotes; i++) {
				if (!motes[i].Active) {
					return i;
				}
			}
			return -1;
		}

		public override bool PreDrawLogo(SpriteBatch spriteBatch, ref Vector2 logoDrawCenter, ref float logoRotation, ref float logoScale, ref Color drawColor) {
			int sw = Math.Max(1, Main.screenWidth);
			int sh = Math.Max(1, Main.screenHeight);
			Vector2 screenCenter = new(sw * 0.5f, sh * 0.5f);
			Vector2 targetOffset = (Main.MouseScreen - screenCenter) / new Vector2(sw, sh);
			targetOffset.X = MathHelper.Clamp(targetOffset.X, -0.5f, 0.5f);
			targetOffset.Y = MathHelper.Clamp(targetOffset.Y, -0.5f, 0.5f);
			smoothMouse = Vector2.Lerp(smoothMouse, targetOffset, 0.05f);

			bool reduceFlash = CogpunkClientConfig.Instance?.ReduceFlashing ?? false;
			float pulse = reduceFlash
				? 0.85f
				: 0.78f + 0.22f * MathF.Sin(menuTick * 0.04f);

			// 1. Screen-space PointClamp for crisp pixel-art twilight sky, clouds, aqueduct/airship horizon, and distant city
			spriteBatch.End();
			spriteBatch.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.PointClamp,
				DepthStencilState.None, RasterizerState.CullNone, null, Matrix.Identity);

			DrawSky(spriteBatch, sw, sh);

			// Upper drifting twilight clouds
			DrawTiledBand(spriteBatch, cloudsTex, null, sw, sh,
				yBottomOffset: (int)(sh * 0.42f), scale: 2f, scroll: menuTick * 0.14f + smoothMouse.X * 10f,
				mouseY: smoothMouse.Y * 4f, tint: Color.White * 0.72f, glowPulse: 0f, fillSkirt: false);

			// Distant aqueduct & cruising steampunk airships
			DrawTiledBand(spriteBatch, farHorizonTex, null, sw, sh,
				yBottomOffset: (int)(sh * 0.12f), scale: 2f, scroll: menuTick * 0.10f + smoothMouse.X * 14f,
				mouseY: smoothMouse.Y * 6f, tint: new Color(215, 205, 220), glowPulse: 0f, fillSkirt: true);

			// Lower warm-lit clouds drifting between horizon and city spires
			DrawTiledBand(spriteBatch, cloudsTex, null, sw, sh,
				yBottomOffset: (int)(sh * 0.24f), scale: 1f, scroll: menuTick * 0.26f + 220f + smoothMouse.X * 18f,
				mouseY: smoothMouse.Y * 8f, tint: Color.White * 0.85f, glowPulse: 0f, fillSkirt: false);

			// Chimney steam rising behind/among the distant city spires
			DrawMotes(spriteBatch, kindFilter: 0);

			// Distant steampunk city skyline (clocktowers, copper observatories, suspension bridges)
			DrawTiledBand(spriteBatch, farCityTex, farCityGlowTex, sw, sh,
				yBottomOffset: 0, scale: 2f, scroll: menuTick * 0.22f + smoothMouse.X * 24f,
				mouseY: smoothMouse.Y * 10f, tint: Color.White, glowPulse: pulse * 0.9f, fillSkirt: true);

			DrawMotes(spriteBatch, kindFilter: 1);

			// 2. Main.UIScaleMatrix with PointClamp to draw the official Cogpunk logo cleanly at crisp pixel resolution
			spriteBatch.End();
			spriteBatch.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.PointClamp,
				DepthStencilState.None, RasterizerState.CullNone, null, Main.UIScaleMatrix);

			if (logoTex != null && logoTex.IsLoaded) {
				Texture2D logo = logoTex.Value;
				int bobPx = (int)MathF.Round(MathF.Sin(menuTick * 0.032f) * 1.5f) * 2;
				Vector2 center = new(MathF.Round(Main.screenWidth * 0.5f), 114f + bobPx);
				Vector2 origin = new(logo.Width * 0.5f, logo.Height * 0.5f);
				spriteBatch.Draw(logo, center, null, Color.White, 0f, origin, 1f, SpriteEffects.None, 0f);

				if (logoGlowTex != null && logoGlowTex.IsLoaded) {
					Texture2D glow = logoGlowTex.Value;
					Color glowCol = new Color(255, 205, 130, 0) * (0.6f + 0.4f * pulse);
					spriteBatch.Draw(glow, center, null, glowCol, 0f, origin, 1f, SpriteEffects.None, 0f);
				}
			}

			// 3. Restore vanilla menu SpriteBatch state for PostDrawLogo, theme switcher, and menu buttons
			spriteBatch.End();
			spriteBatch.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.LinearClamp,
				DepthStencilState.None, RasterizerState.CullCounterClockwise, null, Main.UIScaleMatrix);
			return false;
		}

		private static void DrawSky(SpriteBatch sb, int sw, int sh) {
			if (skyTex == null || !skyTex.IsLoaded) {
				return;
			}
			Texture2D tex = skyTex.Value;
			int scale = Math.Max(2, (int)MathF.Ceiling(sh / (float)tex.Height));
			int drawW = tex.Width * scale;
			int drawH = tex.Height * scale;
			int y = sh - drawH;
			for (int x = -drawW; x < sw + drawW; x += drawW) {
				sb.Draw(tex, new Rectangle(x, y, drawW, drawH), Color.White);
			}
		}

		private static void DrawTiledBand(SpriteBatch sb, Asset<Texture2D> baseAsset, Asset<Texture2D> glowAsset,
			int sw, int sh, int yBottomOffset, float scale, float scroll, float mouseY, Color tint, float glowPulse, bool fillSkirt) {
			if (baseAsset == null || !baseAsset.IsLoaded) {
				return;
			}
			Texture2D tex = baseAsset.Value;
			int tileW = (int)(tex.Width * scale);
			int tileH = (int)(tex.Height * scale);
			if (tileW <= 0) {
				return;
			}
			int wrap = ((int)MathF.Floor(scroll) % tileW + tileW) % tileW;
			int startX = -wrap;
			int drawY = (int)MathF.Round(sh - tileH - yBottomOffset + mouseY);

			if (fillSkirt && drawY + tileH < sh) {
				sb.Draw(Terraria.GameContent.TextureAssets.MagicPixel.Value,
					new Rectangle(0, drawY + tileH, sw, sh - (drawY + tileH) + 4), new Color(21, 22, 28));
			}

			Texture2D glow = glowAsset != null && glowAsset.IsLoaded && glowPulse > 0.001f ? glowAsset.Value : null;
			Color glowCol = new Color(255, 200, 120, 0) * glowPulse;
			for (int x = startX; x < sw + tileW; x += tileW) {
				Vector2 pos = new(x, drawY);
				sb.Draw(tex, pos, null, tint, 0f, Vector2.Zero, scale, SpriteEffects.None, 0f);
				if (glow != null) {
					sb.Draw(glow, pos, null, glowCol, 0f, Vector2.Zero, scale, SpriteEffects.None, 0f);
				}
			}
		}

		private static void DrawMotes(SpriteBatch sb, byte kindFilter) {
			Texture2D tex = kindFilter == 0
				? (steamPuffTex != null && steamPuffTex.IsLoaded ? steamPuffTex.Value : null)
				: (sparkTex != null && sparkTex.IsLoaded ? sparkTex.Value : null);
			if (tex == null) {
				return;
			}
			int frames = kindFilter == 0 ? SteamFrames : SparkFrames;
			int cellH = tex.Height / frames;
			Vector2 origin = new(tex.Width * 0.5f, cellH * 0.5f);

			for (int i = 0; i < MaxMotes; i++) {
				ref readonly MenuMote m = ref motes[i];
				if (!m.Active || m.Kind != kindFilter) {
					continue;
				}
				float t = m.Age / (float)Math.Max((ushort)1, m.Life);
				Vector2 snapped = new(MathF.Round(m.Pos.X), MathF.Round(m.Pos.Y));

				if (kindFilter == 0) {
					int frame = Math.Min(frames - 1, (int)(t * frames));
					float alpha = MathF.Sin(t * MathF.PI) * 0.34f;
					Rectangle src = new(0, frame * cellH, tex.Width, cellH);
					sb.Draw(tex, snapped, src, Color.White * alpha, 0f, origin, 1f, SpriteEffects.None, 0f);
				}
				else {
					int frame = (m.Age / 6 + m.Seed) % frames;
					float fade = t < 0.15f ? t / 0.15f : 1f - (t - 0.15f) / 0.85f;
					Color glowCol = new Color(255, 215, 145, 0) * MathHelper.Clamp(fade * 0.85f, 0f, 1f);
					Rectangle src = new(0, frame * cellH, tex.Width, cellH);
					sb.Draw(tex, snapped, src, glowCol, 0f, origin, 1f, SpriteEffects.None, 0f);
				}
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
