using System;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.ObjectData;

namespace Cogpunk.Content.Secrets.WellPreserved
{
	/// <summary>
	/// The Ancient Amber (0.62.0, user: "a "Ancient Amber" a background object ... it should spawn only once and never despawn
	/// (stays in the place that it first spawned, kinda like wanted posters). this amber should emit a brief (0.4s) shine glow every
	/// 3-6 seconds"): a slab of amber with a dinosaur skull sealed in it, half sunk in a mound of rubble; a 5 x 3 tile object that
	/// players walk past (not solid). art/artifacts/amber_hammer/make_amber_hammer_art.py.
	/// <para>Nothing takes it away: no pickaxe breaks it (vanilla's pickaxe still strikes it, decompiled <c>Player.PickTile</c>: no
	/// damage when <c>CanKillTile</c> is false, then <c>WorldGen.KillTile(fail: true)</c>, which runs <see cref="KillTile"/>; a
	/// non-solid tile is never refused before it, <c>CheckTileBreakability</c> returns 0), no explosion, no hammer or actuator; it
	/// has no anchor and keeps its frames (<see cref="TileFrame"/>), so mining the floor under it changes nothing. Only <see
	/// cref="WellPreservedSystem"/> breaks it, when the quest is done.</para>
	/// <para>Every strike reaches the server (the striker's tile message, MessageID 17) or the single player's world, where <see
	/// cref="KillTile"/> hands it to <see cref="WellPreservedSystem.OnStruck"/>. Its glow is a full-bright pass of its bright cells
	/// (an alpha-0 colour adds light), brighter through each shine.</para>
	/// </summary>
	public class AncientAmberTile : CogpunkTile
	{
		public const int Width = 5, Height = 3;

		private static Asset<Texture2D> glow;

		public override void Load() {
			if (!Main.dedServ) {
				glow = ModContent.Request<Texture2D>(Texture + "_Glow");
			}
		}

		public override void Unload() {
			glow = null;
		}

		public override void SetStaticDefaults() {
			Main.tileFrameImportant[Type] = true;
			Main.tileNoAttach[Type] = true;
			Main.tileLavaDeath[Type] = false;
			Main.tileWaterDeath[Type] = false;
			Main.tileSolid[Type] = false;
			TileID.Sets.CanBeClearedDuringGeneration[Type] = false;
			TileID.Sets.DisableSmartCursor[Type] = true;
			TileID.Sets.HasOutlines[Type] = false;
			UnbreakableGround.Register(Type);                          // the block it stands on stays
			DustType = DustID.AmberBolt;
			HitSound = SoundID.Tink;
			MineResist = 1f;
			MinPick = 0;

			TileObjectData.newTile.Width = Width;
			TileObjectData.newTile.Height = Height;
			TileObjectData.newTile.Origin = new Point16(0, 0);
			TileObjectData.newTile.CoordinateHeights = new[] { 16, 16, 16 };
			TileObjectData.newTile.CoordinateWidth = 16;
			TileObjectData.newTile.CoordinatePadding = 2;
			TileObjectData.newTile.AnchorBottom = AnchorData.Empty;
			TileObjectData.newTile.LavaDeath = false;
			TileObjectData.addTile(Type);

			AddMapEntry(new Color(247, 107, 32), CreateMapEntryName());
		}

		/// <summary>No damage from any tool: the strike itself still lands (see the class notes).</summary>
		public override bool CanKillTile(int i, int j, ref bool blockDamaged) {
			blockDamaged = false;
			return false;
		}

		public override bool CanExplode(int i, int j) => false;

		public override bool CanReplace(int i, int j, int tileTypeBeingPlaced) => false;

		public override bool Slope(int i, int j) => false;

		public override bool CanDrop(int i, int j) => false;

		public override bool TileFrame(int i, int j, ref bool resetFrame, ref bool noBreak) {
			noBreak = true;
			return false;
		}

		/// <summary>Every side: the strike never breaks it unless the quest itself is breaking it (<see
		/// cref="WellPreservedSystem.Breaking"/>). The server (or a single player) counts the strike.</summary>
		public override void KillTile(int i, int j, ref bool fail, ref bool effectOnly, ref bool noItem) {
			noItem = true;
			if (WellPreservedSystem.Breaking) {
				return;
			}
			fail = true;
			if (!effectOnly && Main.netMode != NetmodeID.MultiplayerClient) {
				WellPreservedSystem.OnStruck(i, j);                    // a strike (not an effect-only call)
			}
		}

		/// <summary>Its top-left tile from any of its tiles.</summary>
		public static bool TopLeft(int i, int j, out int left, out int top) {
			left = i;
			top = j;
			if (!TileSafety.TryGetTile(i, j, out Tile tile) || !tile.HasTile || tile.TileType != ModContent.TileType<AncientAmberTile>()) {
				return false;
			}
			left = i - Math.Clamp(tile.TileFrameX / 18, 0, Width - 1);
			top = j - Math.Clamp(tile.TileFrameY / 18, 0, Height - 1);
			return true;
		}

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			Tile tile = Main.tile[i, j];
			if (tile.TileFrameX != 2 * 18 || tile.TileFrameY != 18) {
				return;                                                   // the middle tile alone gives the light
			}
			float k = 0.3f + 0.9f * WellPreservedSystem.ShineStrength();
			r = 0.55f * k;
			g = 0.32f * k;
			b = 0.06f * k;
		}

		/// <summary>The amber's own light over its cells: a faint glow, flaring through each shine (clients).</summary>
		public override void PostDraw(int i, int j, SpriteBatch spriteBatch) {
			if (glow?.IsLoaded != true) {
				return;
			}
			Tile tile = Main.tile[i, j];
			float k = 0.22f + 0.78f * WellPreservedSystem.ShineStrength();
			Vector2 zero = Main.drawToScreen ? Vector2.Zero : new Vector2(Main.offScreenRange, Main.offScreenRange);
			Vector2 at = new Vector2(i * 16f, j * 16f) - Main.screenPosition + zero;
			Rectangle src = new(tile.TileFrameX, tile.TileFrameY, 16, 16);
			spriteBatch.Draw(glow.Value, at, src, new Color(255, 236, 170, 0) * k, 0f, Vector2.Zero, 1f, SpriteEffects.None, 0f);
		}
	}
}
