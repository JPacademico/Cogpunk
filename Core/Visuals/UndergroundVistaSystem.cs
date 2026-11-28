using System;
using Cogpunk.Content.OldBrassTown;
using Cogpunk.Content.Secrets;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Hooks;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Graphics.Effects;
using Terraria.ModLoader;

namespace Cogpunk.Core.Visuals
{
	/// <summary>
	/// Renders subterranean parallax vistas in Westworld (<see cref="OldBrassTownBiome"/>: timber mine gallery, elevated
	/// railway trestle, and a periodically passing ore minecart) and the Fundamental Ruins (<see cref="FundamentalRuinsBiome"/>).
	/// <para>Why registered as a <see cref="RenderLayers.Background"/> <see cref="Overlay"/> via <see cref="SceneOverlayRegistry"/>
	/// (fixing the 0.6.0 Westworld visibility bug):
	/// <c>Main.DrawBackground</c> renders into Terraria's cached <c>backgroundTarget</c> (updated only on 16-px camera steps),
	/// where unlit full-screen sprites overwrote <c>Lighting.GetColor</c> across surrounding pitch-black caves and left black
	/// foreground blocks silhouetted against a bright unlit backdrop. Drawing here at <c>RenderLayers.Background</c> runs every
	/// frame at 60 FPS before <c>DoDraw_WallsTilesNPCs</c>, clips strictly inside each biome's world <c>Area</c> with a smooth
	/// border fade (zero bleed into surrounding caves), skips cells occluded by solid tiles/walls, and modulates every cell by
	/// <c>Lighting.GetColor(tx, ty)</c> so blocks, walls, and caves remain 100% readable.</para>
	/// </summary>
	public sealed class UndergroundVistaSystem : ModSystem
	{
		private const string OverlayKey = "Cogpunk:UndergroundVistas";
		private const string WestPath = "Cogpunk/Content/OldBrassTown/Backgrounds/";
		private const string RuinsPath = "Cogpunk/Content/Secrets/Backgrounds/";

		private const int MinecartFrames = 4;
		private const int MinecartW = 48;
		private const int MinecartH = 32;
		// In WestworldVistaMid.png (256x144 1x -> 512x288 2x, drawn at scale 1f -> 512x288), the steel rail head sits at y = 164!
		private const int VistaTexW = 512;
		private const int VistaTexH = 288;
		private const int RailLocalY = 164;

		internal static Asset<Texture2D> westFar, westMid, westClose, westGlow, minecartTex, minecartGlowTex;
		internal static Asset<Texture2D> ruinsFar, ruinsMid, ruinsClose, ruinsGlow;
		internal static float westAlpha, ruinsAlpha;

		// Passing background minecart state (client-only, zero allocations)
		private static bool cartActive;
		private static float cartParallaxX;     // X in WestworldVistaMid parallax space
		private static int cartRailBandIndex;   // which vertical repeat band of VistaMid the cart rides
		private static sbyte cartDir;
		private static ushort cartAge;
		private static ushort cartMaxLife;
		private static int nextCartCooldown = 180;

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			westFar = ModContent.Request<Texture2D>(WestPath + "WestworldVistaFar");
			westMid = ModContent.Request<Texture2D>(WestPath + "WestworldVistaMid");
			westClose = ModContent.Request<Texture2D>(WestPath + "WestworldVistaClose");
			westGlow = ModContent.Request<Texture2D>(WestPath + "WestworldVista_Glow");
			minecartTex = ModContent.Request<Texture2D>(WestPath + "WestworldMinecart");
			minecartGlowTex = ModContent.Request<Texture2D>(WestPath + "WestworldMinecart_Glow");

			ruinsFar = ModContent.Request<Texture2D>(RuinsPath + "RuinsVistaFar");
			ruinsMid = ModContent.Request<Texture2D>(RuinsPath + "RuinsVistaMid");
			ruinsClose = ModContent.Request<Texture2D>(RuinsPath + "RuinsVistaClose");
			ruinsGlow = ModContent.Request<Texture2D>(RuinsPath + "RuinsVista_Glow");

			SceneOverlayRegistry.Register(OverlayKey, new SubterraneanVistaOverlay());
		}

		public override void Unload() {
			SceneOverlayRegistry.Unregister(OverlayKey);
			westFar = westMid = westClose = westGlow = minecartTex = minecartGlowTex = null;
			ruinsFar = ruinsMid = ruinsClose = ruinsGlow = null;
			westAlpha = ruinsAlpha = 0f;
			cartActive = false;
		}

		public override void ClearWorld() {
			westAlpha = ruinsAlpha = 0f;
			cartActive = false;
			nextCartCooldown = 150;
		}

		public override void PostUpdateEverything() {
			if (Main.dedServ || Main.gameMenu) {
				return;
			}
			Player me = Main.LocalPlayer;
			bool inWest = me != null && me.active && OldBrassTownSystem.Exists && me.InModBiome<OldBrassTownBiome>();
			bool inRuins = me != null && me.active && FundamentalRuinsSystem.Exists && me.InModBiome<FundamentalRuinsBiome>();

			westAlpha = MathHelper.Clamp(westAlpha + (inWest ? 0.05f : -0.05f), 0f, 1f);
			ruinsAlpha = MathHelper.Clamp(ruinsAlpha + (inRuins ? 0.05f : -0.05f), 0f, 1f);

			bool wantOverlay = westAlpha > 0.001f || ruinsAlpha > 0.001f;
			if (wantOverlay && Overlays.Scene[OverlayKey] is { Mode: OverlayMode.Inactive }) {
				Overlays.Scene.Activate(OverlayKey);
			}
			else if (!wantOverlay && Overlays.Scene[OverlayKey] is { Mode: not OverlayMode.Inactive }) {
				Overlays.Scene.Deactivate(OverlayKey);
			}

			if (!Main.gamePaused && westAlpha > 0.1f && OldBrassTownSystem.Exists) {
				UpdateMinecart();
			}
		}

		private static void UpdateMinecart() {
			if (cartActive) {
				cartAge++;
				cartParallaxX += cartDir * 5.2f;
				if (cartAge >= cartMaxLife) {
					cartActive = false;
					nextCartCooldown = Main.rand.Next(360, 720); // 6 to 12 seconds between passing minecarts
				}
				return;
			}

			if (--nextCartCooldown <= 0) {
				cartDir = Main.rand.NextBool() ? (sbyte)1 : (sbyte)-1;
				float midScrollX = Main.screenPosition.X * 0.34f;
				cartParallaxX = cartDir > 0 ? (midScrollX - 80f) : (midScrollX + Main.screenWidth + 80f);
				cartRailBandIndex = 0;
				cartAge = 0;
				cartMaxLife = (ushort)((Main.screenWidth + 240) / 5 + 20);
				cartActive = true;
			}
		}

		internal static void DrawAll(SpriteBatch sb) {
			if (Main.gameMenu) {
				return;
			}
			bool reduceFlash = CogpunkClientConfig.Instance?.ReduceFlashing ?? false;
			float pulse = reduceFlash ? 0.85f : 0.74f + 0.26f * MathF.Sin(Main.GlobalTimeWrappedHourly * 3.0f);

			if (westAlpha > 0.001f && OldBrassTownSystem.Exists) {
				DrawBiomeVista(sb, OldBrassTownSystem.Area, westAlpha,
					westFar, westMid, westClose, westGlow,
					new Color(255, 200, 120, 0) * (westAlpha * pulse),
					drawMinecart: true, pulse: pulse);
			}

			if (ruinsAlpha > 0.001f && FundamentalRuinsSystem.Exists) {
				DrawBiomeVista(sb, FundamentalRuinsSystem.Area, ruinsAlpha,
					ruinsFar, ruinsMid, ruinsClose, ruinsGlow,
					new Color(165, 225, 255, 0) * (ruinsAlpha * pulse),
					drawMinecart: false, pulse: pulse);
			}
		}

		private static void DrawBiomeVista(SpriteBatch sb, Rectangle biomeTiles, float alpha,
			Asset<Texture2D> farAsset, Asset<Texture2D> midAsset, Asset<Texture2D> closeAsset, Asset<Texture2D> glowAsset,
			Color glowTint, bool drawMinecart, float pulse) {
			if (farAsset == null || !farAsset.IsLoaded || midAsset == null || !midAsset.IsLoaded || closeAsset == null || !closeAsset.IsLoaded) {
				return;
			}

			// Intersect visible screen tile bounds with the biome's own world Area (inset by 2 tiles so rock shell hides edges)
			int minTx = Math.Max(biomeTiles.Left + 2, (int)(Main.screenPosition.X / 16f) - 2);
			int maxTx = Math.Min(biomeTiles.Right - 3, (int)((Main.screenPosition.X + Main.screenWidth) / 16f) + 2);
			int minTy = Math.Max(biomeTiles.Top + 2, (int)(Main.screenPosition.Y / 16f) - 2);
			int maxTy = Math.Min(biomeTiles.Bottom - 3, (int)((Main.screenPosition.Y + Main.screenHeight) / 16f) + 2);
			if (minTx > maxTx || minTy > maxTy) {
				return;
			}

			// Align to 2x2-tile (32x32 px) world grid for fast, allocation-free lit cell rendering
			minTx &= ~1;
			minTy &= ~1;

			Texture2D far = farAsset.Value;
			Texture2D mid = midAsset.Value;
			Texture2D close = closeAsset.Value;
			Texture2D glow = glowAsset != null && glowAsset.IsLoaded ? glowAsset.Value : null;

			float worldCenterY = biomeTiles.Center.Y * 16f;
			int scrollFarX = (int)MathF.Floor(Main.screenPosition.X * 0.16f);
			int scrollMidX = (int)MathF.Floor(Main.screenPosition.X * 0.34f);
			int scrollCloseX = (int)MathF.Floor(Main.screenPosition.X * 0.52f);

			int scrollFarY = (int)MathF.Floor((Main.screenPosition.Y + Main.screenHeight * 0.5f - worldCenterY) * 0.12f);
			int scrollMidY = (int)MathF.Floor((Main.screenPosition.Y + Main.screenHeight * 0.5f - worldCenterY) * 0.22f);
			int scrollCloseY = (int)MathF.Floor((Main.screenPosition.Y + Main.screenHeight * 0.5f - worldCenterY) * 0.34f);

			const int CellPx = 32;
			const float BorderTiles = 8f;

			for (int ty = minTy; ty <= maxTy; ty += 2) {
				float distY = Math.Min(ty - biomeTiles.Top, biomeTiles.Bottom - (ty + 2));
				float fadeY = MathHelper.Clamp(distY / BorderTiles, 0f, 1f);
				if (fadeY <= 0.005f) {
					continue;
				}

				for (int tx = minTx; tx <= maxTx; tx += 2) {
					// Skip 2x2 cells completely occluded by solid blocks or opaque walls (D1 optimization + zero overdraw)
					if (IsCellFullyOccluded(tx, ty)) {
						continue;
					}

					float distX = Math.Min(tx - biomeTiles.Left, biomeTiles.Right - (tx + 2));
					float borderFade = Math.Min(fadeY, MathHelper.Clamp(distX / BorderTiles, 0f, 1f));
					if (borderFade <= 0.005f) {
						continue;
					}

					// Sample local Terraria tile lighting so dark caves stay dark and torches/lanterns light the mine!
					Color light = Lighting.GetColor(tx + 1, ty + 1);
					if (light.R <= 2 && light.G <= 2 && light.B <= 2) {
						continue;
					}

					float cellAlpha = alpha * borderFade;
					Vector2 screenPos = new(MathF.Round(tx * 16f - Main.screenPosition.X), MathF.Round(ty * 16f - Main.screenPosition.Y));
					int sxInt = (int)screenPos.X;
					int syInt = (int)screenPos.Y;

					Color cFar = light * (cellAlpha * 0.85f);
					Color cMid = light * (cellAlpha * 0.94f);
					Color cClose = light * cellAlpha;

					DrawWrappedPatch(sb, far, screenPos, sxInt + scrollFarX, syInt + scrollFarY, CellPx, CellPx, cFar);
					DrawWrappedPatch(sb, mid, screenPos, sxInt + scrollMidX, syInt + scrollMidY, CellPx, CellPx, cMid);
					DrawWrappedPatch(sb, close, screenPos, sxInt + scrollCloseX, syInt + scrollCloseY, CellPx, CellPx, cClose);
					if (glow != null) {
						DrawWrappedPatch(sb, glow, screenPos, sxInt + scrollCloseX, syInt + scrollCloseY, CellPx, CellPx, glowTint * borderFade);
					}
				}
			}

			if (drawMinecart && cartActive && minecartTex != null && minecartTex.IsLoaded) {
				DrawPassingMinecart(sb, biomeTiles, alpha, scrollMidX, scrollMidY, pulse);
			}
		}

		private static bool IsCellFullyOccluded(int tx, int ty) {
			for (int dy = 0; dy < 2; dy++) {
				for (int dx = 0; dx < 2; dx++) {
					if (!TileSafety.TryGetTile(tx + dx, ty + dy, out Tile t, 2)) {
						continue;
					}
					bool opaqueWall = t.WallType > 0 && Main.wallLargeFrames[t.WallType] >= 0 && !Main.wallLight[t.WallType];
					bool solidFullBlock = t.HasTile && !t.IsActuated && Main.tileSolid[t.TileType] && !Main.tileSolidTop[t.TileType]
						&& t.BlockType == Terraria.ID.BlockType.Solid;
					if (!opaqueWall && !solidFullBlock) {
						return false;
					}
				}
			}
			return true;
		}

		private static void DrawWrappedPatch(SpriteBatch sb, Texture2D tex, Vector2 screenPos, int u, int v, int w, int h, Color color) {
			int tw = tex.Width;
			int th = tex.Height;
			int ux = ((u % tw) + tw) % tw;
			int vy = ((v % th) + th) % th;

			int w1 = Math.Min(w, tw - ux);
			int h1 = Math.Min(h, th - vy);
			sb.Draw(tex, screenPos, new Rectangle(ux, vy, w1, h1), color);

			if (w1 < w) {
				sb.Draw(tex, screenPos + new Vector2(w1, 0f), new Rectangle(0, vy, w - w1, h1), color);
			}
			if (h1 < h) {
				sb.Draw(tex, screenPos + new Vector2(0f, h1), new Rectangle(ux, 0, w1, h - h1), color);
				if (w1 < w) {
					sb.Draw(tex, screenPos + new Vector2(w1, h1), new Rectangle(0, 0, w - w1, h - h1), color);
				}
			}
		}

		private static void DrawPassingMinecart(SpriteBatch sb, Rectangle biomeTiles, float alpha, int scrollMidX, int scrollMidY, float pulse) {
			float screenX = cartParallaxX - scrollMidX;
			if (screenX < -MinecartW || screenX > Main.screenWidth + MinecartW) {
				return;
			}

			// Find the rail Y closest to the vertical center of the screen so the cart rides right on WestworldVistaMid's rail!
			int wrapMidY = ((scrollMidY % VistaTexH) + VistaTexH) % VistaTexH;
			float firstRailScreenY = RailLocalY - wrapMidY;
			if (firstRailScreenY < 40f) {
				firstRailScreenY += VistaTexH;
			}
			float railScreenY = firstRailScreenY + cartRailBandIndex * VistaTexH;
			if (railScreenY < -32f || railScreenY > Main.screenHeight + 32f) {
				return;
			}

			Vector2 worldPos = Main.screenPosition + new Vector2(screenX, railScreenY - 12f);
			int tx = (int)(worldPos.X / 16f);
			int ty = (int)(worldPos.Y / 16f);
			if (!biomeTiles.Contains(tx, ty)) {
				return;
			}

			// Do not draw the background minecart on top of indoor building walls or solid blocks
			if (TileSafety.TryGetTile(tx, ty, out Tile centerTile, 2)) {
				if (centerTile.WallType > 0 || (centerTile.HasTile && !centerTile.IsActuated && Main.tileSolid[centerTile.TileType])) {
					return;
				}
			}

			float distX = Math.Min(tx - biomeTiles.Left, biomeTiles.Right - tx);
			float distY = Math.Min(ty - biomeTiles.Top, biomeTiles.Bottom - ty);
			float borderFade = MathHelper.Clamp(Math.Min(distX, distY) / 8f, 0f, 1f);
			if (borderFade <= 0.01f) {
				return;
			}

			Color light = Color.Lerp(Lighting.GetColor(tx, ty), new Color(185, 145, 95), 0.25f) * (alpha * borderFade);
			int frame = (cartAge / 3) % MinecartFrames;
			Rectangle src = new(0, frame * MinecartH, MinecartW, MinecartH);
			Vector2 drawPos = new(MathF.Round(screenX - MinecartW * 0.5f), MathF.Round(railScreenY - MinecartH + 2f));
			SpriteEffects fx = cartDir < 0 ? SpriteEffects.FlipHorizontally : SpriteEffects.None;

			sb.Draw(minecartTex.Value, drawPos, src, light, 0f, Vector2.Zero, 1f, fx, 0f);
			if (minecartGlowTex != null && minecartGlowTex.IsLoaded) {
				Color gCol = new Color(255, 205, 120, 0) * (alpha * borderFade * pulse);
				sb.Draw(minecartGlowTex.Value, drawPos, src, gCol, 0f, Vector2.Zero, 1f, fx, 0f);
			}
		}

		private sealed class SubterraneanVistaOverlay : Overlay
		{
			public SubterraneanVistaOverlay() : base(EffectPriority.Medium, RenderLayers.Background) { }

			public override void Update(GameTime gameTime) { }

			public override void Draw(SpriteBatch spriteBatch) {
				DrawAll(spriteBatch);
			}

			public override void Activate(Vector2 position, params object[] args) {
				Mode = OverlayMode.FadeIn;
			}

			public override void Deactivate(params object[] args) {
				Mode = OverlayMode.FadeOut;
			}

			public override bool IsVisible() => westAlpha > 0.001f || ruinsAlpha > 0.001f;
		}
	}
}
