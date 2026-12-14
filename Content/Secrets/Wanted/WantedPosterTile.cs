using System;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.DataStructures;
using Terraria.GameContent.Drawing;
using Terraria.GameContent.ObjectInteractions;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ObjectData;

namespace Cogpunk.Content.Secrets.Wanted
{
	/// <summary>
	/// The wanted poster (0.16.0, user: "this "wanted poster" should be a background (like a wall) unbreakable interactable
	/// that spawns at random (after skeletrom) on a town npc house wall, it should look like a small wanted poster (no need
	/// for detailed writing on it) nailed to the wall and should vanish (the wall keeps intect only the poster should
	/// vanish) when interacted ... Add a small cogpunk stylized floaty exclamation mark above it for visual queue").
	/// <para>A 2x2 sheet of yellowed paper nailed at its top corners (a header bar, a bandit's portrait, a reward line, no
	/// lettering), hung flat on a house wall: players walk in front of it (not solid). Nothing takes it away but a right
	/// click: it can't be mined, hammered, blown up, swapped or washed away, it has no anchors and refuses vanilla's framing
	/// (the Fundamental Stones' rules), and the wall behind it can't be knocked out (<see cref="WantedPosterWallGuard"/>).
	/// Placed whole by <see cref="WantedPosterSystem"/>, never by a player (no item).</para>
	/// <para>An oxidised copper exclamation mark (<c>QuestMarker.png</c>; 0.18.0, user: "rework the design for the exclamation
	/// mark for the wanted posters. It is not good quality and it clips under blocks while floating. it should look like a
	/// exidated exclamation mark") bobs over it, glinting now and then, drawn after the solid tiles (<see cref="SpecialDraw"/>,
	/// a custom solid point: a non-solid one is drawn before the blocks, which hid it when it bobbed into a ceiling). A right
	/// click (within reach) takes it down: <see
	/// cref="WantedPosterSystem.RequestTake"/>.</para>
	/// <para>One style a quest (0.38.0, the Wanted pattern: <see cref="WantedQuest.Style"/>, its portrait; <see cref="StyleWidth"/>
	/// px apart in the sheet: the bandit, the Emperor Scorpion).</para>
	/// </summary>
	public class WantedPosterTile : CogpunkTile
	{
		public const int Size = 2;
		public const int StyleWidth = Size * 18;                                  // a style's frames, side by side
		public const int MarkerFrames = 4, MarkerFrameTicks = 9, MarkerW = 20, MarkerH = 40;   // QuestMarker.png (game px, 2 px under each)
		public const int MarkerGap = 6, BobTicks = 96;
		public const float BobPixels = 2f;

		public override void SetStaticDefaults() {
			Main.tileFrameImportant[Type] = true;
			Main.tileNoAttach[Type] = true;
			Main.tileLavaDeath[Type] = false;
			Main.tileWaterDeath[Type] = false;
			TileID.Sets.CanBeClearedDuringGeneration[Type] = false;
			TileID.Sets.DisableSmartCursor[Type] = true;
			TileID.Sets.HasOutlines[Type] = false;
			DustType = DustID.Sand;

			TileObjectData.newTile.Width = Size;
			TileObjectData.newTile.Height = Size;
			TileObjectData.newTile.Origin = new Point16(0, 0);
			TileObjectData.newTile.CoordinateHeights = new[] { 16, 16 };
			TileObjectData.newTile.CoordinateWidth = 16;
			TileObjectData.newTile.CoordinatePadding = 2;
			TileObjectData.newTile.AnchorBottom = AnchorData.Empty;
			TileObjectData.newTile.LavaDeath = false;
			TileObjectData.newTile.StyleHorizontal = true;
			TileObjectData.addTile(Type);

			AddMapEntry(new Color(214, 178, 112), CreateMapEntryName());
		}

		// nothing takes it away but the click

		public override bool CanKillTile(int i, int j, ref bool blockDamaged) {
			blockDamaged = false;
			return false;
		}

		public override bool CanExplode(int i, int j) => false;

		public override bool CanReplace(int i, int j, int tileTypeBeingPlaced) => false;

		public override bool Slope(int i, int j) => false;

		public override bool CanDrop(int i, int j) => false;

		/// <summary>Never reframed or checked against its neighbours (placed whole, no anchors).</summary>
		public override bool TileFrame(int i, int j, ref bool resetFrame, ref bool noBreak) => false;

		/// <summary>The poster's top-left tile from any of its four; false when (<paramref name="i"/>, <paramref name="j"/>) isn't one.</summary>
		public static bool TopLeft(int i, int j, out int left, out int top) {
			left = i;
			top = j;
			if (!TileSafety.TryGetTile(i, j, out Tile tile) || !tile.HasTile || tile.TileType != ModContent.TileType<WantedPosterTile>()) {
				return false;
			}
			left = i - Math.Clamp(tile.TileFrameX % StyleWidth / 18, 0, Size - 1);
			top = j - Math.Clamp(tile.TileFrameY / 18, 0, Size - 1);
			return true;
		}

		/// <summary>A whole poster of <paramref name="style"/> has its top-left at (<paramref name="left"/>, <paramref name="top"/>).</summary>
		public static bool IsPosterAt(int left, int top, int style) {
			int type = ModContent.TileType<WantedPosterTile>();
			for (int dy = 0; dy < Size; dy++) {
				for (int dx = 0; dx < Size; dx++) {
					if (!TileSafety.TryGetTile(left + dx, top + dy, out Tile t) || !t.HasTile || t.TileType != type
						|| t.TileFrameX != style * StyleWidth + dx * 18 || t.TileFrameY != dy * 18) {
						return false;
					}
				}
			}
			return true;
		}

		/// <summary>The style of the whole poster whose top-left is (<paramref name="left"/>, <paramref name="top"/>); false when none.</summary>
		public static bool StyleAt(int left, int top, out int style) {
			style = TileSafety.TryGetTile(left, top, out Tile t) && t.HasTile && t.TileType == ModContent.TileType<WantedPosterTile>()
				? t.TileFrameX / StyleWidth : -1;
			return style >= 0 && IsPosterAt(left, top, style);
		}

		public override bool HasSmartInteract(int i, int j, SmartInteractScanSettings settings) => true;

		public override void MouseOver(int i, int j) {
			Player player = Main.LocalPlayer;
			player.noThrow = 2;
			player.cursorItemIconEnabled = true;
			player.cursorItemIconID = -1;
			player.cursorItemIconText = Language.GetTextValue("Mods.Cogpunk.Secrets.Wanted.TakeDown");
		}

		/// <summary>The clicker's client: the poster comes down (the server decides; <see cref="WantedPosterSystem.RequestTake"/>).</summary>
		public override bool RightClick(int i, int j) {
			WantedPosterSystem.RequestTake(i, j);
			return true;
		}

		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			Tile tile = Main.tile[i, j];
			if (tile.TileFrameX % StyleWidth == 0 && tile.TileFrameY == 0) {
				r = 0.20f;                                                // the marker's faint brass glow: findable in a dark room
				g = 0.15f;
				b = 0.06f;
			}
		}

		/// <summary>The top-left tile, every frame: the marker is drawn after the solid tiles (<see cref="SpecialDraw"/>; vanilla's
		/// solid custom points are drawn in a batch of their own after the solid layer, decompiled <c>TileDrawing.DrawCustom</c>),
		/// so no block it floats into can hide it.</summary>
		public override void DrawEffects(int i, int j, SpriteBatch spriteBatch, ref TileDrawInfo drawData) {
			Tile tile = Main.tile[i, j];
			if (tile.TileFrameX % StyleWidth == 0 && tile.TileFrameY == 0) {
				Main.instance.TilesRenderer.AddSpecialPoint(i, j, TileDrawing.TileCounterType.CustomSolid);
			}
		}

		/// <summary>The exclamation mark over the poster whose top-left is (<paramref name="i"/>, <paramref name="j"/>): it bobs a whole
		/// art pixel up and down (<see cref="BobTicks"/>), its frames a glint running down it, at full brightness, on the 2 px grid.
		/// Drawn on the screen (a custom solid point: no off-screen range to add).</summary>
		public override void SpecialDraw(int i, int j, SpriteBatch spriteBatch) {
			QuestMarkerRenderer.Draw(spriteBatch, i * 16f + Size * 8f, j * 16f, i);
		}
	}

	/// <summary>The wall behind a wanted poster can't be hammered or blown away (the poster has no anchors, but a poster hanging
	/// on nothing would look wrong). One tile-type check per hit.</summary>
	public sealed class WantedPosterWallGuard : GlobalWall
	{
		private static bool UnderPoster(int i, int j) => TileSafety.TryGetTile(i, j, out Tile tile) && tile.HasTile
			&& tile.TileType == ModContent.TileType<WantedPosterTile>();

		public override void KillWall(int i, int j, int type, ref bool fail) {
			if (!fail && UnderPoster(i, j)) {
				fail = true;
			}
		}

		public override bool CanExplode(int i, int j, int type) => !UnderPoster(i, j);
	}
}
