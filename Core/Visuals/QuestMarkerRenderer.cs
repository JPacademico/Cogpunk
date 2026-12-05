using System;
using Cogpunk.Content.Coghaven;
using Cogpunk.Content.Coghaven.Generation;
using Cogpunk.Content.Research;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Visuals
{
	/// <summary>
	/// Draws the shared oxidized quest marker (<c>Content/Secrets/Wanted/QuestMarker.png</c>) floating over every secret
	/// quest-giving structure in the world until that quest is completed (Wanted Posters vanish on interaction; Metal Cactus
	/// and Coghaven's Koi Pond keep the marker until their secret quest is completed).
	/// </summary>
	public sealed class QuestMarkerRenderer : ModSystem
	{
		public const string MarkerAsset = "Cogpunk/Content/Secrets/Wanted/QuestMarker";
		public const int MarkerW = 20, MarkerH = 40, MarkerFrames = 4, MarkerFrameTicks = 9;
		public const int MarkerGap = 6, BobTicks = 96, BobPixels = 2;
		public static readonly Vector3 MarkerLight = new(0.20f, 0.15f, 0.06f);

		private static Asset<Texture2D> marker;

		public override void Load() {
			if (!Main.dedServ) {
				marker = DepthLayers.RequestOptional(MarkerAsset);
			}
		}

		public override void Unload() {
			marker = null;
		}

		public static bool IsQuestCompleted(string questNodeName) {
			ResearchNode node = ResearchNodes.Get(questNodeName);
			return node?.Completed != null && node.Completed();
		}

		public static void Draw(SpriteBatch spriteBatch, float centerWorldX, float topWorldY, int bobSeed) {
			if (marker?.IsLoaded != true) {
				return;
			}
			int frame = (int)(Main.GameUpdateCount / MarkerFrameTicks % (MarkerFrames * 3));
			frame = frame < MarkerFrames ? frame : 0;
			Rectangle source = new(0, frame * (MarkerH + 2), MarkerW, MarkerH);
			if (source.Bottom > marker.Value.Height) {
				return;
			}
			float wave = MathF.Sin((Main.GameUpdateCount + bobSeed * 7) * MathHelper.TwoPi / BobTicks);
			int bob = (int)MathF.Round(wave * BobPixels * 0.5f) * 2;
			Vector2 at = new(centerWorldX - MarkerW * 0.5f, topWorldY - MarkerGap - MarkerH + bob);
			at -= Main.screenPosition;
			at = new Vector2(MathF.Round(at.X / 2f) * 2f, MathF.Round(at.Y / 2f) * 2f);
			spriteBatch.Draw(marker.Value, at, source, Color.White);
		}

		/// <summary>Finds the center and water-surface world coordinates of Coghaven's Koi Pond when near the screen.</summary>
		public static bool TryGetKoiPondAnchor(out float centerWorldX, out float surfaceWorldY, out int seedTileX) {
			centerWorldX = 0f;
			surfaceWorldY = 0f;
			seedTileX = 0;
			if (!CoghavenSystem.Exists || MakeAWishSystem.Done) {
				return false;
			}
			Rectangle area = CoghavenSystem.Area;
			int midX = area.Left + (CoghavenBlueprints.PondLeft + CoghavenBlueprints.PondRight) / 2;
			float worldX = area.Left * 16f + (CoghavenBlueprints.PondLeft + CoghavenBlueprints.PondRight + 1) * 8f;
			if (worldX < Main.screenPosition.X - 160f || worldX > Main.screenPosition.X + Main.screenWidth + 160f) {
				return false;
			}
			float minWorldY = area.Top * 16f - 160f;
			float maxWorldY = area.Bottom * 16f + 160f;
			if (Main.screenPosition.Y + Main.screenHeight < minWorldY || Main.screenPosition.Y > maxWorldY) {
				return false;
			}

			int topRow = Math.Max(TileSafety.EditMargin, area.Top);
			int bottomRow = Math.Min(Main.maxTilesY - TileSafety.EditMargin, area.Bottom);
			for (int dx = 0; dx <= 3; dx++) {
				for (int sign = -1; sign <= 1; sign += 2) {
					int x = midX + dx * sign;
					if (dx == 0 && sign == 1) {
						continue;
					}
					for (int y = topRow; y <= bottomRow; y++) {
						if (!TileSafety.TryGetTile(x, y, out Tile tile) || tile.LiquidAmount <= 0 || tile.LiquidType != LiquidID.Water) {
							continue;
						}
						float surface = y * 16f + (255 - tile.LiquidAmount) / 255f * 16f;
						centerWorldX = worldX;
						surfaceWorldY = surface;
						seedTileX = midX;
						return true;
					}
				}
			}
			return false;
		}

		public override void PostUpdateEverything() {
			if (Main.dedServ || Main.gameMenu) {
				return;
			}
			if (TryGetKoiPondAnchor(out float cx, out float sy, out _)) {
				Lighting.AddLight(new Vector2(cx, sy - 24f), MarkerLight);
			}
		}

		public override void PostDrawTiles() {
			if (Main.dedServ || Main.gameMenu || marker?.IsLoaded != true) {
				return;
			}
			if (!TryGetKoiPondAnchor(out float cx, out float sy, out int seed)) {
				return;
			}
			SpriteBatch sb = Main.spriteBatch;
			sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.PointClamp, DepthStencilState.None,
				Main.Rasterizer, null, Main.GameViewMatrix.TransformationMatrix);
			try {
				Draw(sb, cx, sy, seed);
			}
			finally {
				sb.End();
			}
		}
	}
}
