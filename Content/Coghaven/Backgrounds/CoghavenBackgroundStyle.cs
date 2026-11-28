using System;
using Cogpunk.Content.Junkyard.Backgrounds;
using Cogpunk.Core.Configs;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.Coghaven.Backgrounds
{
	/// <summary>
	/// Multi-layer parallax sky-palace background for Coghaven (0.6.1 update):
	/// anchored to Coghaven's sky-island elevation with a Terraria-style billowy cloud sea and detailed floating
	/// pagoda/sakura cloud islands that slowly drift left or right and smoothly fade out at Coghaven's area borders
	/// (D1: fixed struct array, zero allocations).
	/// </summary>
	public sealed class CoghavenBackgroundStyle : ModSurfaceBackgroundStyle
	{
		private const string BasePath = "Cogpunk/Content/Coghaven/Backgrounds/";
		private const int IslandCount = 7;
		private const int IslandW = 192;
		private const int IslandH = 96;

		private struct DriftingIsland
		{
			public float OffsetX;       // offset relative to CoghavenSystem.Area.Center.X * 16f
			public float RelY;          // screen-relative vertical offset above cloud horizon
			public float SpeedX;        // slow horizontal drift in px/tick (left or right)
			public byte Depth;          // 0 = far sky band, 1 = mid sky band
			public byte Variant;        // 0..3 into CoghavenIslands.png
			public float BobPhase;
		}

		private static Asset<Texture2D> farTex, midTex, closeTex, closeGlowTex, islandsTex, islandsGlowTex;
		private static readonly DriftingIsland[] islands = new DriftingIsland[IslandCount];
		private static bool seededIslands;
		private static uint lastUpdateTick;

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			farTex = ModContent.Request<Texture2D>(BasePath + "CoghavenFar");
			midTex = ModContent.Request<Texture2D>(BasePath + "CoghavenMid");
			closeTex = ModContent.Request<Texture2D>(BasePath + "CoghavenClose");
			closeGlowTex = ModContent.Request<Texture2D>(BasePath + "CoghavenClose_Glow");
			islandsTex = ModContent.Request<Texture2D>(BasePath + "CoghavenIslands");
			islandsGlowTex = ModContent.Request<Texture2D>(BasePath + "CoghavenIslands_Glow");
		}

		public override void Unload() {
			farTex = midTex = closeTex = closeGlowTex = islandsTex = islandsGlowTex = null;
			seededIslands = false;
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

			float halfSpanPx = CoghavenSystem.Exists
				? Math.Max(900f, CoghavenSystem.Area.Width * 8f + 220f)
				: 1600f;
			UpdateDriftingIslands(halfSpanPx);

			Color skyTint = Main.ColorOfTheSkies * alpha;
			float islandMidY = CoghavenSystem.Exists
				? (CoghavenSystem.Area.Y + CoghavenSystem.Area.Height * 0.55f) * 16f
				: (Main.screenPosition.Y + Main.screenHeight * 0.5f);
			float camDeltaY = islandMidY - (Main.screenPosition.Y + Main.screenHeight * 0.5f);

			float baseY = Main.screenHeight * 0.66f;
			bool reduceFlash = CogpunkClientConfig.Instance?.ReduceFlashing ?? false;
			float lanternPulse = reduceFlash ? 0.85f : 0.74f + 0.26f * MathF.Sin(Main.GlobalTimeWrappedHourly * 2.6f);

			Color cloudSkirt = new(
				(byte)(155 * (skyTint.R / 255f)),
				(byte)(165 * (skyTint.G / 255f)),
				(byte)(185 * (skyTint.B / 255f)),
				skyTint.A);

			JunkyardBackgroundStyle.DrawLayer(spriteBatch, farTex, null, 1f, parallaxX: 0.08f, parallaxY: 0.10f,
				baseY + camDeltaY * 0.10f - 42f, skyTint, 0f, cloudSkirt);
			DrawDriftingIslands(spriteBatch, depth: 0, baseY + camDeltaY * 0.12f - 118f, halfSpanPx, skyTint * 0.88f, alpha * lanternPulse * 0.7f);

			JunkyardBackgroundStyle.DrawLayer(spriteBatch, midTex, null, 1f, parallaxX: 0.17f, parallaxY: 0.18f,
				baseY + camDeltaY * 0.18f - 8f, skyTint, 0f, cloudSkirt);
			DrawDriftingIslands(spriteBatch, depth: 1, baseY + camDeltaY * 0.20f - 82f, halfSpanPx, skyTint, alpha * lanternPulse);

			JunkyardBackgroundStyle.DrawLayer(spriteBatch, closeTex, closeGlowTex, 1f, parallaxX: 0.28f, parallaxY: 0.28f,
				baseY + camDeltaY * 0.28f + 26f, skyTint, alpha * lanternPulse, cloudSkirt);
			return false;
		}

		private static void SeedIslands(float halfSpanPx) {
			seededIslands = true;
			ReadOnlySpan<byte> variants = stackalloc byte[IslandCount] { 3, 2, 3, 0, 1, 2, 0 };
			ReadOnlySpan<byte> depths = stackalloc byte[IslandCount] { 0, 0, 0, 1, 1, 1, 1 };
			ReadOnlySpan<float> speeds = stackalloc float[IslandCount] { 0.18f, -0.21f, 0.15f, -0.32f, 0.28f, -0.25f, 0.34f };
			ReadOnlySpan<float> relYs = stackalloc float[IslandCount] { -34f, -8f, -48f, -24f, 6f, -42f, -10f };

			for (int i = 0; i < IslandCount; i++) {
				float frac = (i + 0.5f) / IslandCount * 2f - 1f;
				islands[i] = new DriftingIsland {
					OffsetX = frac * halfSpanPx * 0.9f,
					RelY = relYs[i],
					SpeedX = speeds[i],
					Depth = depths[i],
					Variant = variants[i],
					BobPhase = i * 1.15f,
				};
			}
		}

		private static void UpdateDriftingIslands(float halfSpanPx) {
			if (!seededIslands) {
				SeedIslands(halfSpanPx);
			}
			if (Main.gamePaused || lastUpdateTick == Main.GameUpdateCount) {
				return;
			}
			lastUpdateTick = Main.GameUpdateCount;

			for (int i = 0; i < IslandCount; i++) {
				ref DriftingIsland isl = ref islands[i];
				isl.OffsetX += isl.SpeedX;
				if (isl.OffsetX > halfSpanPx) {
					isl.OffsetX = -halfSpanPx;
				}
				else if (isl.OffsetX < -halfSpanPx) {
					isl.OffsetX = halfSpanPx;
				}
			}
		}

		private static void DrawDriftingIslands(SpriteBatch sb, byte depth, float anchorY, float halfSpanPx, Color tint, float glowAlpha) {
			if (islandsTex == null || !islandsTex.IsLoaded) {
				return;
			}
			Texture2D tex = islandsTex.Value;
			Texture2D glow = islandsGlowTex != null && islandsGlowTex.IsLoaded && glowAlpha > 0.001f ? islandsGlowTex.Value : null;

			float centerWorldX = CoghavenSystem.Exists
				? CoghavenSystem.Area.Center.X * 16f
				: (Main.screenPosition.X + Main.screenWidth * 0.5f);
			float camCenterX = Main.screenPosition.X + Main.screenWidth * 0.5f;
			float parallax = depth == 0 ? 0.14f : 0.24f;

			// Also fade smoothly as the player themselves walks out past Coghaven's area border
			float playerEdgeFade = 1f;
			if (CoghavenSystem.Exists) {
				float distFromCenter = MathF.Abs(camCenterX - centerWorldX);
				float areaHalfW = CoghavenSystem.Area.Width * 8f;
				playerEdgeFade = MathHelper.Clamp(1f - (distFromCenter - areaHalfW * 0.82f) / 420f, 0f, 1f);
				playerEdgeFade = playerEdgeFade * playerEdgeFade * (3f - 2f * playerEdgeFade);
			}
			if (playerEdgeFade <= 0.002f) {
				return;
			}

			Vector2 origin = new(IslandW * 0.5f, IslandH * 0.5f);
			for (int i = 0; i < IslandCount; i++) {
				ref readonly DriftingIsland isl = ref islands[i];
				if (isl.Depth != depth) {
					continue;
				}

				// Smooth border fade as each drifting island nears the left/right edges of Coghaven's sky span
				float edgeFrac = MathF.Abs(isl.OffsetX) / Math.Max(1f, halfSpanPx);
				float borderFade = MathHelper.Clamp((1f - edgeFrac) / 0.24f, 0f, 1f);
				borderFade = borderFade * borderFade * (3f - 2f * borderFade);
				float finalFade = borderFade * playerEdgeFade;
				if (finalFade <= 0.004f) {
					continue;
				}

				float sx = Main.screenWidth * 0.5f + (centerWorldX - camCenterX) * parallax + isl.OffsetX * 0.55f;
				if (sx < -IslandW || sx > Main.screenWidth + IslandW) {
					continue;
				}
				float bob = MathF.Sin(Main.GlobalTimeWrappedHourly * 1.1f + isl.BobPhase) * 3f;
				Vector2 pos = new(MathF.Round(sx), MathF.Round(anchorY + isl.RelY + bob));
				Rectangle src = new(0, isl.Variant * IslandH, IslandW, IslandH);

				sb.Draw(tex, pos, src, tint * finalFade, 0f, origin, 1f, SpriteEffects.None, 0f);
				if (glow != null) {
					Color gCol = new Color(255, 205, 125, 0) * (glowAlpha * finalFade);
					sb.Draw(glow, pos, src, gCol, 0f, origin, 1f, SpriteEffects.None, 0f);
				}
			}
		}
	}
}
