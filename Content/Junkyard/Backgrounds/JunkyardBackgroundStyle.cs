using System;
using Cogpunk.Core.Configs;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent;
using Terraria.ModLoader;

namespace Cogpunk.Content.Junkyard.Backgrounds
{
	/// <summary>
	/// Ocean-biome-styled parallax surface background for the Junkyard (0.6.1 update):
	/// open coastal sky above a calm distant ocean horizon dotted with separated islands of scrap, static floating salvage,
	/// and dynamic scraps that periodically emerge, bob on the swell, and submerge back into the sea (D1: fixed struct pool,
	/// zero per-frame allocations).
	/// </summary>
	public sealed class JunkyardBackgroundStyle : ModSurfaceBackgroundStyle
	{
		private const string BasePath = "Cogpunk/Content/Junkyard/Backgrounds/";
		private const int MaxBobbers = 8;
		private const int ScrapVariants = 3;
		private const int ScrapCell = 32;

		private struct FloatingScrap
		{
			public bool Active;
			public float WorldX;        // parallax-anchored X coordinate
			public byte Layer;          // 0 = mid-sea lane, 1 = close-sea lane
			public byte Variant;        // 0 = gear, 1 = oil drum, 2 = periscope pipes
			public bool FlipH;
			public ushort Age;
			public ushort MaxLife;
		}

		private static Asset<Texture2D> farTex, midTex, closeTex, closeGlowTex, floatingScrapTex;
		private static readonly FloatingScrap[] bobbers = new FloatingScrap[MaxBobbers];
		private static uint lastUpdateTick;
		private static int nextSpawnCountdown = 45;

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			farTex = ModContent.Request<Texture2D>(BasePath + "JunkyardFar");
			midTex = ModContent.Request<Texture2D>(BasePath + "JunkyardMid");
			closeTex = ModContent.Request<Texture2D>(BasePath + "JunkyardClose");
			closeGlowTex = ModContent.Request<Texture2D>(BasePath + "JunkyardClose_Glow");
			floatingScrapTex = ModContent.Request<Texture2D>(BasePath + "JunkyardFloatingScrap");
		}

		public override void Unload() {
			farTex = midTex = closeTex = closeGlowTex = floatingScrapTex = null;
			Array.Clear(bobbers, 0, bobbers.Length);
		}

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

		public override bool PreDrawCloseBackground(SpriteBatch spriteBatch) {
			if (Main.gameMenu || Slot < 0 || Slot >= Main.bgAlphaFrontLayer.Length) {
				return false;
			}
			float alpha = Main.bgAlphaFrontLayer[Slot];
			if (alpha <= 0.001f) {
				return false;
			}

			UpdateFloatingScraps();

			Color skyTint = Main.ColorOfTheSkies * alpha;
			float anchorWorldY = JunkyardSystem.Exists
				? (JunkyardSystem.SurfaceArea.Bottom - 26) * 16f
				: (float)(Main.worldSurface * 16.0);
			float camDeltaY = anchorWorldY - (Main.screenPosition.Y + Main.screenHeight * 0.5f);

			// Ocean-style low horizon (~58% down the screen) so the sky stays open and airy
			float horizonBaseY = Main.screenHeight * 0.58f;
			bool reduceFlash = CogpunkClientConfig.Instance?.ReduceFlashing ?? false;
			float beaconPulse = reduceFlash ? 0.85f : 0.68f + 0.32f * MathF.Sin(Main.GlobalTimeWrappedHourly * 3.4f);

			Color seaSkirt = new(
				(byte)(31 * (skyTint.R / 255f)),
				(byte)(38 * (skyTint.G / 255f)),
				(byte)(68 * (skyTint.B / 255f)),
				skyTint.A);

			float farAnchor = horizonBaseY + camDeltaY * 0.09f - 18f;
			float midAnchor = horizonBaseY + camDeltaY * 0.16f + 22f;
			float closeAnchor = horizonBaseY + camDeltaY * 0.24f + 62f;

			DrawLayer(spriteBatch, farTex, null, 1f, parallaxX: 0.10f, parallaxY: 0f, farAnchor, skyTint, 0f, seaSkirt);
			DrawLayer(spriteBatch, midTex, null, 1f, parallaxX: 0.20f, parallaxY: 0f, midAnchor, skyTint, 0f, seaSkirt);
			DrawBobbersOnLane(spriteBatch, lane: 0, parallaxX: 0.20f, waterSurfaceY: midAnchor + 12f, skyTint);

			DrawLayer(spriteBatch, closeTex, closeGlowTex, 1f, parallaxX: 0.32f, parallaxY: 0f, closeAnchor, skyTint, alpha * beaconPulse, seaSkirt);
			DrawBobbersOnLane(spriteBatch, lane: 1, parallaxX: 0.32f, waterSurfaceY: closeAnchor + 14f, skyTint);
			return false;
		}

		private static void UpdateFloatingScraps() {
			if (Main.gamePaused || lastUpdateTick == Main.GameUpdateCount) {
				return;
			}
			lastUpdateTick = Main.GameUpdateCount;

			for (int i = 0; i < MaxBobbers; i++) {
				if (!bobbers[i].Active) {
					continue;
				}
				ref FloatingScrap b = ref bobbers[i];
				b.Age++;
				b.WorldX += Main.windSpeedCurrent * (b.Layer == 0 ? 0.12f : 0.20f);
				if (b.Age >= b.MaxLife) {
					b.Active = false;
				}
			}

			if (--nextSpawnCountdown <= 0) {
				nextSpawnCountdown = Main.rand.Next(85, 165);
				TrySpawnFloatingScrap();
			}
		}

		private static void TrySpawnFloatingScrap() {
			int slot = -1;
			int activeCount = 0;
			for (int i = 0; i < MaxBobbers; i++) {
				if (bobbers[i].Active) {
					activeCount++;
				}
				else if (slot < 0) {
					slot = i;
				}
			}
			if (slot < 0 || activeCount >= 5) {
				return;
			}

			byte lane = (byte)(Main.rand.NextBool(3) ? 1 : 0);
			float parallax = lane == 0 ? 0.20f : 0.32f;
			float screenX = Main.rand.NextFloat(80f, Math.Max(160f, Main.screenWidth - 80f));
			bobbers[slot] = new FloatingScrap {
				Active = true,
				WorldX = Main.screenPosition.X * parallax + screenX,
				Layer = lane,
				Variant = (byte)Main.rand.Next(ScrapVariants),
				FlipH = Main.rand.NextBool(),
				Age = 0,
				MaxLife = (ushort)Main.rand.Next(240, 360),
			};
		}

		private static void DrawBobbersOnLane(SpriteBatch sb, byte lane, float parallaxX, float waterSurfaceY, Color tint) {
			if (floatingScrapTex == null || !floatingScrapTex.IsLoaded) {
				return;
			}
			Texture2D tex = floatingScrapTex.Value;
			Vector2 origin = new(ScrapCell * 0.5f, 22f); // waterline sits at y = 22 inside the 32x32 2x cell

			for (int i = 0; i < MaxBobbers; i++) {
				ref readonly FloatingScrap b = ref bobbers[i];
				if (!b.Active || b.Layer != lane) {
					continue;
				}
				float sx = b.WorldX - Main.screenPosition.X * parallaxX;
				if (sx < -48f || sx > Main.screenWidth + 48f) {
					continue;
				}

				float u = b.Age / (float)Math.Max((ushort)1, b.MaxLife);
				// Smoothly step through emerge (0->1->2->3), gentle surface bobbing (3<->4), and submerge (5->6)
				int row;
				if (u < 0.08f) {
					row = 0;
				}
				else if (u < 0.16f) {
					row = 1;
				}
				else if (u < 0.26f) {
					row = 2;
				}
				else if (u < 0.74f) {
					row = ((b.Age / 24) % 2 == 0) ? 3 : 4;
				}
				else if (u < 0.88f) {
					row = 5;
				}
				else {
					row = 6;
				}

				float fade = u < 0.06f ? (u / 0.06f) : (u > 0.94f ? (1f - u) / 0.06f : 1f);
				Rectangle src = new(b.Variant * ScrapCell, row * ScrapCell, ScrapCell, ScrapCell);
				Vector2 pos = new(MathF.Round(sx), MathF.Round(waterSurfaceY + (lane == 1 ? 6f : 2f)));
				sb.Draw(tex, pos, src, tint * fade, 0f, origin, 1f,
					b.FlipH ? SpriteEffects.FlipHorizontally : SpriteEffects.None, 0f);
			}
		}

		internal static void DrawLayer(SpriteBatch sb, Asset<Texture2D> texAsset, Asset<Texture2D> glowAsset,
			float scale, float parallaxX, float parallaxY, float anchorY, Color color, float glowAlpha, Color? fillBelowColor = null) {
			if (texAsset == null || !texAsset.IsLoaded) {
				return;
			}
			Texture2D tex = texAsset.Value;
			int tileW = (int)(tex.Width * scale);
			int tileH = (int)(tex.Height * scale);
			if (tileW <= 0) {
				return;
			}
			int sw = Main.screenWidth;
			int sh = Main.screenHeight;
			int scroll = (int)MathF.Floor(Main.screenPosition.X * parallaxX);
			int wrap = ((scroll % tileW) + tileW) % tileW;
			int startX = -wrap - tileW;
			int topY = (int)MathF.Round(anchorY - tileH * 0.55f);

			Color skirts = fillBelowColor ?? new Color(
				(byte)(21 * (color.R / 255f)),
				(byte)(22 * (color.G / 255f)),
				(byte)(28 * (color.B / 255f)),
				color.A);
			if (topY + tileH < sh + 64) {
				sb.Draw(TextureAssets.MagicPixel.Value, new Rectangle(-64, topY + tileH - 2, sw + 128, sh - (topY + tileH) + 96), skirts);
			}

			Texture2D glow = glowAsset != null && glowAsset.IsLoaded && glowAlpha > 0.001f ? glowAsset.Value : null;
			Color glowCol = new Color(255, 200, 115, 0) * glowAlpha;
			for (int x = startX; x < sw + tileW; x += tileW) {
				Vector2 pos = new(x, topY);
				sb.Draw(tex, pos, null, color, 0f, Vector2.Zero, scale, SpriteEffects.None, 0f);
				if (glow != null) {
					sb.Draw(glow, pos, null, glowCol, 0f, Vector2.Zero, scale, SpriteEffects.None, 0f);
				}
			}
		}
	}
}
