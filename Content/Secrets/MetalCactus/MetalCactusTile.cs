using Cogpunk.Content.Research;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameContent.Drawing;
using Terraria.ID;
using Terraria.ObjectData;

namespace Cogpunk.Content.Secrets.MetalCactus
{
	public sealed class MetalCactusTile : CogpunkTile
	{
		internal const int Columns = 3;
		internal const int Rows = 5;
		internal const int FrameStride = 18;

		public override void Load() {
			On_Player.ItemCheck_UseMiningTools_ActuallyUseMiningTool += Strike;
		}

		public override void SetStaticDefaults() {
			Main.tileFrameImportant[Type] = true;
			Main.tileAxe[Type] = true;
			Main.tileNoAttach[Type] = true;
			Main.tileLavaDeath[Type] = false;
			Main.tileWaterDeath[Type] = false;
			Main.tileLighted[Type] = true;
			TileID.Sets.CanBeClearedDuringGeneration[Type] = false;
			TileID.Sets.AvoidedByMeteorLanding[Type] = true;
			TileID.Sets.PreventsSandfall[Type] = true;
			TileID.Sets.PreventsTileRemovalIfOnTopOfIt[Type] = true;
			TileID.Sets.PreventsTileReplaceIfOnTopOfIt[Type] = true;
			TileID.Sets.PreventsTileHammeringIfOnTopOfIt[Type] = true;

			TileObjectData.newTile.Width = Columns;
			TileObjectData.newTile.Height = Rows;
			TileObjectData.newTile.Origin = new Point16(1, Rows - 1);
			TileObjectData.newTile.CoordinateHeights = new[] { 16, 16, 16, 16, 16 };
			TileObjectData.newTile.CoordinateWidth = 16;
			TileObjectData.newTile.CoordinatePadding = 2;
			TileObjectData.newTile.AnchorBottom = AnchorData.Empty;
			TileObjectData.newTile.LavaDeath = false;
			TileObjectData.newTile.WaterDeath = false;
			TileObjectData.addTile(Type);

			AddMapEntry(new Color(140, 148, 162), CreateMapEntryName());
		}

		internal static bool Occupies(int column, int row) =>
			column == 1 || (column == 0 && row is 2 or 3) || (column == 2 && row is 1 or 2 or 3);

		// Preserve the worldgen frames and prevent indirect removal before the guardian encounter exists.
		public override bool TileFrame(int i, int j, ref bool resetFrame, ref bool noBreak) => false;
		public override bool CanExplode(int i, int j) => false;
		public override bool CanReplace(int i, int j, int tileTypeBeingPlaced) => false;
		public override bool Slope(int i, int j) => false;

		public override bool CanKillTile(int i, int j, ref bool blockDamaged) {
			blockDamaged = false;
			return false;
		}

		private static bool IsCrown(int i, int j) {
			Tile tile = Main.tile[i, j];
			return tile.TileFrameX == FrameStride && tile.TileFrameY == 0;
		}

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			if (IsCrown(i, j) && !QuestMarkerRenderer.IsQuestCompleted(ResearchNodes.ThatsPunk)) {
				r = QuestMarkerRenderer.MarkerLight.X;
				g = QuestMarkerRenderer.MarkerLight.Y;
				b = QuestMarkerRenderer.MarkerLight.Z;
			}
		}

		public override void DrawEffects(int i, int j, SpriteBatch spriteBatch, ref TileDrawInfo drawData) {
			if (IsCrown(i, j) && !QuestMarkerRenderer.IsQuestCompleted(ResearchNodes.ThatsPunk)) {
				Main.instance.TilesRenderer.AddSpecialPoint(i, j, TileDrawing.TileCounterType.CustomSolid);
			}
		}

		public override void SpecialDraw(int i, int j, SpriteBatch spriteBatch) {
			if (!QuestMarkerRenderer.IsQuestCompleted(ResearchNodes.ThatsPunk)) {
				QuestMarkerRenderer.Draw(spriteBatch, i * 16f + 8f, j * 16f, i);
			}
		}

		private void Strike(On_Player.orig_ItemCheck_UseMiningTools_ActuallyUseMiningTool orig, Player player,
			Item tool, out bool canHitWalls, int x, int y) {
			if (tool.type != ItemID.MeteorHamaxe || tool.axe <= 0 || !TileSafety.TryGetTile(x, y, out Tile tile)
				|| !tile.HasUnactuatedTile || tile.TileType != Type) {
				orig(player, tool, out canHitWalls, x, y);
				return;
			}

			canHitWalls = false;
			player.ApplyItemTime(tool);
			if (!Main.dedServ && player.whoAmI == Main.myPlayer) {
				// This strike is the trigger point for the future guardian encounter.
				Vector2 impact = new(x * 16f + 8f, y * 16f + 8f);
				SoundEngine.PlaySound(SoundID.Tink with { Pitch = -0.4f }, impact);
				for (int k = 0; k < 4; k++) {
					Dust.NewDust(impact - new Vector2(4f), 8, 8, DustID.Meteorite, 0f, -1.5f);
				}
			}
		}
	}
}
