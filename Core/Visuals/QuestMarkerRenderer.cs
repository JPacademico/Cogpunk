using System;
using Cogpunk.Content.Bosses.TarTyrant;
using Cogpunk.Content.Coghaven;
using Cogpunk.Content.Coghaven.Generation;
using Cogpunk.Content.Coghaven.Tiles;
using Cogpunk.Content.Junkyard;
using Cogpunk.Content.Research;
using Cogpunk.Content.Secrets.MetalCactus;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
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
		private const uint PondRetryTicks = 15;
		private const float ViewPadding = MarkerH + MarkerGap + BobPixels;

		private static Asset<Texture2D> marker;
		private MetalCactusSystem cactus;
		private int pondRimRow;
		private uint pondLastScan = uint.MaxValue;

		public override void Load() {
			if (!Main.dedServ) {
				marker = DepthLayers.RequestOptional(MarkerAsset);
			}
		}

		public override void Unload() {
			marker = null;
			cactus = null;
		}

		public override void ClearWorld() {
			pondRimRow = 0;
			pondLastScan = uint.MaxValue;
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
			if (source.Right > marker.Value.Width || source.Bottom > marker.Value.Height) {
				return;
			}
			int phase = ((int)(Main.GameUpdateCount % BobTicks) + (bobSeed % BobTicks) * 7) % BobTicks;
			float wave = MathF.Sin(phase * MathHelper.TwoPi / BobTicks);
			int bob = (int)MathF.Round(wave * BobPixels * 0.5f) * 2;
			Vector2 at = new(centerWorldX - MarkerW * 0.5f, topWorldY - MarkerGap - MarkerH + bob);
			// Snap in world space so panning the camera cannot move the marker relative to the structure.
			at = new Vector2(DepthLayers.Snap(at.X), DepthLayers.Snap(at.Y));
			spriteBatch.Draw(marker.Value, at - Main.screenPosition, source, Color.White);
		}

		private bool TryGetPondAnchor(Vector2 viewStart, Vector2 viewEnd, out Vector2 anchor, out int seedTileX) {
			anchor = Vector2.Zero;
			seedTileX = 0;
			if (!CoghavenSystem.Exists || MakeAWishSystem.Done) {
				return false;
			}
			Rectangle area = CoghavenSystem.Area;
			int midX = area.Left + (CoghavenBlueprints.PondLeft + CoghavenBlueprints.PondRight + 1) / 2;
			float worldX = area.Left * 16f + (CoghavenBlueprints.PondLeft + CoghavenBlueprints.PondRight + 1) * 8f;
			if (worldX < viewStart.X || worldX > viewEnd.X || area.Top * 16f > viewEnd.Y || area.Bottom * 16f < viewStart.Y) {
				return false;
			}
			uint now = Main.GameUpdateCount;
			if (pondRimRow == 0 && (pondLastScan == uint.MaxValue || now - pondLastScan >= PondRetryTicks)) {
				pondLastScan = now;
				CoghavenPond.TryGetRimRow(area, midX, ModContent.TileType<PalaceFlagstoneTile>(), out pondRimRow);
			}
			anchor = new Vector2(worldX, pondRimRow * 16f);
			seedTileX = midX;
			return pondRimRow > 0 && InView(anchor, viewStart, viewEnd);
		}

		private bool TryGetCactusAnchor(Vector2 viewStart, Vector2 viewEnd, out Vector2 anchor, out int seedTileX) {
			anchor = Vector2.Zero;
			seedTileX = 0;
			cactus ??= ModContent.GetInstance<MetalCactusSystem>();
			if (IsQuestCompleted(ResearchNodes.ThatsPunk) || cactus == null || !cactus.TryGetCrown(out Point crown)) {
				return false;
			}
			anchor = new Vector2(crown.X * 16f + 8f, crown.Y * 16f);
			seedTileX = crown.X;
			return InView(anchor, viewStart, viewEnd);
		}

		private static bool InView(Vector2 anchor, Vector2 viewStart, Vector2 viewEnd) =>
			anchor.X >= viewStart.X && anchor.X <= viewEnd.X && anchor.Y >= viewStart.Y && anchor.Y <= viewEnd.Y;

		private static bool TryGetTarPoolAnchor(Vector2 viewStart, Vector2 viewEnd, out Vector2 anchor) {
			Rectangle pool = JunkyardSystem.PoolArea;
			anchor = new Vector2(pool.Center.X * 16f + 8f, pool.Top * 16f);
			return !pool.IsEmpty && !TarTyrantSystem.Downed && InView(anchor, viewStart, viewEnd);
		}

		public override void PostUpdateEverything() {
			if (Main.dedServ || Main.gameMenu) {
				return;
			}
			Vector2 start = SceneFilterView.TopLeft;
			Vector2 padding = new(160f);
			if (TryGetPondAnchor(start - padding, start + SceneFilterView.Size + padding, out Vector2 pond, out _)) {
				Lighting.AddLight(pond - new Vector2(0f, 24f), MarkerLight);
			}
			if (TryGetTarPoolAnchor(start - padding, start + SceneFilterView.Size + padding, out Vector2 tar)) {
				Lighting.AddLight(tar - new Vector2(0f, 24f), MarkerLight);
			}
		}

		public override void PostDrawTiles() {
			if (Main.dedServ || Main.gameMenu || marker?.IsLoaded != true) {
				return;
			}
			Vector2 start = SceneFilterView.TopLeft;
			Vector2 padding = new(ViewPadding);
			Vector2 end = start + SceneFilterView.Size + padding;
			start -= padding;
			bool drawCactus = TryGetCactusAnchor(start, end, out Vector2 cactusAnchor, out int cactusSeed);
			bool drawPond = TryGetPondAnchor(start, end, out Vector2 pond, out int pondSeed);
			bool drawTar = TryGetTarPoolAnchor(start, end, out Vector2 tar);
			if (!drawCactus && !drawPond && !drawTar) {
				return;
			}
			SpriteBatch sb = Main.spriteBatch;
			sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.PointClamp, DepthStencilState.None,
				Main.Rasterizer, null, Main.Transform);
			try {
				if (drawCactus) {
					Draw(sb, cactusAnchor.X, cactusAnchor.Y, cactusSeed);
				}
				if (drawPond) {
					Draw(sb, pond.X, pond.Y, pondSeed);
				}
				if (drawTar) {
					Draw(sb, tar.X, tar.Y, (int)(tar.X / 16f));
				}
			}
			finally {
				sb.End();
			}
		}
	}
}
