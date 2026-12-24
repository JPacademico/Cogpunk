using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.GameContent.ObjectInteractions;
using Terraria.ID;
using Terraria.ObjectData;

namespace Cogpunk.Content.Secrets.Umbuzeiro
{
	/// <summary>
	/// The Brazilian plum tree, the umbuzeiro (0.63.0, user: "a new small unbreakable tree from our mod"; the art is the user's
	/// own, art/secrets/umbuzeiro/make_umbuzeiro_art.py): 8 x 7 tiles, the bottom row 18 px so the roots sink into the ground.
	/// World generation plants one at the evil biome's edge (<see cref="UmbuzeiroSystem"/>), the quest's; the Muda do Umbuzeiro
	/// plants more, the same tree without the quest. Each one stops the evil spreading from its column to the world's spawn
	/// (<see cref="UmbuzeiroSystem.RebuildBarrier"/>).
	/// <para>Unbreakable, without a loop (D0): pickaxes are refused (<c>CanKillTile</c>; decompiled <c>Player.PickTile</c> then
	/// strikes with no damage), explosions too, and <see cref="KillTile"/> refuses every other path. Its pieces keep their frames
	/// (<see cref="TileFrame"/>: decompiled <c>WorldGen.TileFrame</c> returns before tModLoader's <c>TileLoader.CheckModTile</c>),
	/// so the multi-tile check never tears it down: that check frames the area again after its kills, and a piece refusing there
	/// would start it over (an endless recursion); should anything still start it, <see cref="KillTile"/> lets that tear-down
	/// through (<c>WorldGen.destroyObject</c>), which ends it. No anchor (the sapling asks for ground in <see cref="CanPlace"/>);
	/// the ground under the tree can't be mined (<c>PreventsTileRemovalIfOnTopOfIt</c>: decompiled
	/// <c>WorldGen.CheckTileBreakability</c>, which <c>KillTile</c> and the pickaxe both ask).</para>
	/// </summary>
	public class BrazilianPlumTreeTile : CogpunkTile
	{
		public const int Width = 8, Height = 7, OriginX = 3, OriginY = 6;
		public const int CrownRows = 4;                         // the rows with gold branches: a faint warm light

		public override void SetStaticDefaults() {
			Main.tileFrameImportant[Type] = true;
			Main.tileSolid[Type] = false;
			Main.tileNoAttach[Type] = true;
			Main.tileLighted[Type] = true;
			Main.tileLavaDeath[Type] = false;
			Main.tileWaterDeath[Type] = false;
			UnbreakableGround.Register(Type);                          // the block it stands on stays
			TileObjectData.newTile.CopyFrom(TileObjectData.Style3x3);
			TileObjectData.newTile.Width = Width;
			TileObjectData.newTile.Height = Height;
			TileObjectData.newTile.Origin = new Point16(OriginX, OriginY);
			TileObjectData.newTile.CoordinateHeights = new[] { 16, 16, 16, 16, 16, 16, 18 };
			TileObjectData.newTile.CoordinateWidth = 16;
			TileObjectData.newTile.CoordinatePadding = 2;
			TileObjectData.newTile.AnchorBottom = AnchorData.Empty;
			TileObjectData.newTile.LavaDeath = false;
			TileObjectData.addTile(Type);
			AddMapEntry(new Color(212, 163, 119), CreateMapEntryName());
			DustType = DustID.WoodFurniture;
			HitSound = SoundID.Dig;
		}

		/// <summary>The top-left tile of the tree that holds tile (i, j) (one style: a piece's frame is its place in the tree).</summary>
		public static Point16 TopLeft(int i, int j) {
			if (!TileSafety.TryGetTile(i, j, out Tile t)) {
				return new Point16(-1, -1);
			}
			return new Point16(i - t.TileFrameX / 18, j - t.TileFrameY / 18);
		}

		/// <summary>The sapling needs ground under the trunk: the four middle columns on full solid blocks.</summary>
		public override bool CanPlace(int i, int j) {
			int y = j + 1;
			for (int x = i - OriginX + 2; x <= i - OriginX + 5; x++) {
				if (!TileSafety.TryGetTile(x, y, out Tile t) || !t.HasTile || t.IsActuated || !Main.tileSolid[t.TileType]
					|| Main.tileSolidTop[t.TileType] || t.IsHalfBlock || t.Slope != SlopeType.Solid) {
					return false;
				}
			}
			return true;
		}

		/// <summary>The placing client: a planted tree guards its columns too (the server is told; it checks the tree is there).</summary>
		public override void PlaceInWorld(int i, int j, Item item) {
			Point16 topLeft = new(i - OriginX, j - OriginY);
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				Terraria.ModLoader.ModContent.GetInstance<UmbuPlantedPacket>().Send(topLeft);
			}
			else {
				UmbuzeiroSystem.AddTree(topLeft);
			}
		}

		public override bool CanKillTile(int i, int j, ref bool blockDamaged) => false;

		public override bool CanExplode(int i, int j) => false;

		public override bool CanDrop(int i, int j) => false;

		public override void KillTile(int i, int j, ref bool fail, ref bool effectOnly, ref bool noItem) {
			noItem = true;
			if (!WorldGen.destroyObject) {
				fail = true;
			}
		}

		public override bool Slope(int i, int j) => false;

		/// <summary>Keeps its frames: vanilla's framing, and the multi-tile check after it, never run on it.</summary>
		public override bool TileFrame(int i, int j, ref bool resetFrame, ref bool noBreak) {
			noBreak = true;
			return false;
		}

		private static bool Interactable(int i, int j) => !UmbuzeiroSystem.Done && UmbuzeiroSystem.IsWild(TopLeft(i, j));

		public override bool HasSmartInteract(int i, int j, SmartInteractScanSettings settings) => Interactable(i, j);

		public override bool RightClick(int i, int j) {
			if (!Interactable(i, j)) {
				return false;
			}
			UmbuzeiroUISystem.Open();
			return true;
		}

		public override void MouseOver(int i, int j) {
			if (!Interactable(i, j)) {
				return;
			}
			Player player = Main.LocalPlayer;
			player.noThrow = 2;
			player.cursorItemIconEnabled = true;
			player.cursorItemIconID = ItemID.PurificationPowder;
		}

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			if (TileSafety.TryGetTile(i, j, out Tile t) && t.TileFrameY < CrownRows * 18) {
				r = 0.2f;
				g = 0.15f;
				b = 0.04f;
			}
		}

		/// <summary>Now and then a golden mote drifts off the crown (clients, the effects setting).</summary>
		public override void NearbyEffects(int i, int j, bool closer) {
			if (Main.dedServ || !closer || !Main.rand.NextBool(700) || !TileSafety.TryGetTile(i, j, out Tile t)
				|| t.TileFrameY >= CrownRows * 18 || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			if (SafeSpawn.TryNewDust(new Vector2(i * 16, j * 16), 16, 16, DustID.GoldFlame, out Dust d)) {
				d.noGravity = true;
				d.velocity = new Vector2(Main.rand.NextFloat(-0.3f, 0.3f), -0.5f);
				d.scale = 0.7f;
			}
		}
	}
}
