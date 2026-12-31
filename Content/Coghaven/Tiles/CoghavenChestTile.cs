using System;
using Cogpunk.Content.Bosses.Jadey;
using Cogpunk.Content.Coghaven.Items;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.Enums;
using Terraria.GameContent.ObjectInteractions;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ObjectData;

namespace Cogpunk.Content.Coghaven.Tiles
{
	/// <summary>
	/// Coghaven's chests, drawn anew in 0.99.0 (user, 2026-12-30: "improve the design of pagoda and coghaven chests so they look cooler"). Three styles:
	/// <list type="number">
	/// <item><b>Pagoda Chest</b> (style 0): a little pagoda of red lacquer; its roof goes up when it is opened. The craftable one (<see cref="PagodaChest"/>), and what the locked one becomes once opened.</item>
	/// <item><b>Locked Pagoda Chest</b> (style 1): Coghaven's biome chest (0.99.0), at the top of the pagoda: only the <see cref="PagodaKey"/> opens it, which it uses up, and only once Plantera has fallen, as vanilla's (decompiled
	/// <c>Chest.Unlock</c>, styles 23 to 27). The chest then becomes a plain Pagoda Chest with its loot (vanilla's <c>Chest.Unlock</c> moves a modded chest one style back, and <c>MessageID.LockAndUnlock</c> syncs it). Locked (<see
	/// cref="IsLockedChest"/>), so quick-stacking skips it (decompiled <c>Chest.PutItemInNearbyChest</c>).</item>
	/// <item><b>Jade Vault</b> (style 2): the chest in the middle of the Jade Vault: while Jadey has never been defeated in this world (<see cref="JadeySystem.Downed"/>) it is sealed, her mask on it awake and her tails over it, and a
	/// touch wakes her (<see cref="JadeySummon.Request"/>; it says so if she is already awake); from then on it opens like any chest. It can't be broken while sealed.</item>
	/// </list>
	/// <para>They reach over their 2 x 2 tiles: vanilla draws the box (lid, paint and highlight as with any chest), and once its last tile is drawn the rest is laid round it (<see cref="PostDraw"/>).</para>
	/// </summary>
	public class CoghavenChestTile : CogpunkTile
	{
		public const int PagodaStyle = 0, LockedPagodaStyle = 1, VaultStyle = 2;

		// the sheets of what lies outside of the box (art/coghaven/make_coghaven_chests_art.py): a cell a style and a lid, the chest's own corner at (BoxX, BoxY) in it
		private const int CellW = 44, CellH = 68, Gap = 2, BoxX = 6, BoxY = 34, TailsW = 88, TailsH = 60, TailFrames = 8, TailTicks = 8;

		private static Asset<Texture2D> over, overHighlight, lights, tails;
		private static int lid;                                  // of the tile being drawn: 0 shut, 1 opening, 2 open

		public override void Load() {
			const string Sheet = "Cogpunk/Content/Coghaven/Tiles/CoghavenChestTile";
			over = DepthLayers.RequestOptional(Sheet + "_Over");
			overHighlight = DepthLayers.RequestOptional(Sheet + "_OverHighlight");
			lights = DepthLayers.RequestOptional(Sheet + "_Lights");
			tails = DepthLayers.RequestOptional(Sheet + "_Tails");
		}

		public override void Unload() => over = overHighlight = lights = tails = null;

		public override void SetStaticDefaults() {
			Main.tileSpelunker[Type] = true;
			Main.tileContainer[Type] = true;
			Main.tileShine2[Type] = true;
			Main.tileShine[Type] = 1200;
			Main.tileFrameImportant[Type] = true;
			Main.tileNoAttach[Type] = true;
			Main.tileOreFinderPriority[Type] = 500;
			TileID.Sets.HasOutlines[Type] = true;
			TileID.Sets.BasicChest[Type] = true;
			TileID.Sets.DisableSmartCursor[Type] = true;
			TileID.Sets.AvoidedByNPCs[Type] = true;
			TileID.Sets.InteractibleByNPCs[Type] = true;
			TileID.Sets.IsAContainer[Type] = true;
			TileID.Sets.FriendlyFairyCanLureTo[Type] = true;
			TileID.Sets.GeneralPlacementTiles[Type] = false;

			DustType = DustID.GemEmerald;
			AdjTiles = new int[] { TileID.Containers };

			AddMapEntry(new Color(168, 44, 42), this.GetLocalization("MapEntry0"), MapChestName);
			AddMapEntry(new Color(126, 30, 36), this.GetLocalization("MapEntry1"), MapChestName);
			AddMapEntry(new Color(58, 166, 118), this.GetLocalization("MapEntry2"), MapChestName);
			RegisterItemDrop(ModContent.ItemType<PagodaChest>(), PagodaStyle, LockedPagodaStyle, VaultStyle);

			TileObjectData.newTile.CopyFrom(TileObjectData.Style2x2);
			TileObjectData.newTile.Origin = new Point16(0, 1);
			TileObjectData.newTile.CoordinateHeights = new[] { 16, 18 };
			TileObjectData.newTile.HookCheckIfCanPlace = new PlacementHook(Chest.FindEmptyChest, -1, 0, true);
			TileObjectData.newTile.HookPostPlaceMyPlayer = new PlacementHook(Chest.AfterPlacement_Hook, -1, 0, false);
			TileObjectData.newTile.AnchorInvalidTiles = new int[] {
				TileID.MagicalIceBlock, TileID.Boulder, TileID.BouncyBoulder, TileID.LifeCrystalBoulder, TileID.RollingCactus
			};
			TileObjectData.newTile.StyleHorizontal = true;
			TileObjectData.newTile.LavaDeath = false;
			TileObjectData.newTile.AnchorBottom = new AnchorData(AnchorType.SolidTile | AnchorType.SolidWithTop | AnchorType.SolidSide,
				TileObjectData.newTile.Width, 0);
			TileObjectData.addTile(Type);
		}

		public static int StyleOf(Tile tile) => tile.TileFrameX / 36;

		/// <summary>Shut to anyone without its key (style 1), or sealed until Jadey's first defeat (style 2).</summary>
		public static bool IsLocked(Tile tile) {
			int style = StyleOf(tile);
			return style == LockedPagodaStyle || (style == VaultStyle && !JadeySystem.Downed);
		}

		public override ushort GetMapOption(int i, int j) => (ushort)Math.Clamp(StyleOf(Main.tile[i, j]), 0, 2);

		public override LocalizedText DefaultContainerName(int frameX, int frameY) => this.GetLocalization("MapEntry" + Math.Clamp(frameX / 36, 0, 2));

		public override bool HasSmartInteract(int i, int j, SmartInteractScanSettings settings) => true;

		public override bool IsLockedChest(int i, int j) => IsLocked(Main.tile[i, j]);

		/// <summary>Only the locked pagoda chest is ever unlocked (the key is checked and used up in <see cref="RightClick"/>), and not before Plantera; runs on the client that used it and on the server
		/// (<c>MessageID.LockAndUnlock</c>); the default adjustment turns style 1 into style 0. The vault is never "unlocked": its seal is the world flag.</summary>
		public override bool UnlockChest(int i, int j, ref short frameXAdjustment, ref int dustType, ref bool manual) {
			if (StyleOf(Main.tile[i, j]) != LockedPagodaStyle) {
				return false;
			}
			dustType = DustType;
			return NPC.downedPlantBoss;
		}

		/// <summary>Nothing locks it again: the only key is used up opening it.</summary>
		public override bool LockChest(int i, int j, ref short frameXAdjustment, ref bool manual) => false;

		/// <summary>The sealed vault can't be broken (its loot is Jadey's to guard); the others follow vanilla's chest rule.</summary>
		public override bool CanKillTile(int i, int j, ref bool blockDamaged) {
			return !(StyleOf(Main.tile[i, j]) == VaultStyle && !JadeySystem.Downed);
		}

		public override bool CanExplode(int i, int j) => !IsLocked(Main.tile[i, j]);

		public override void NumDust(int i, int j, bool fail, ref int num) {
			num = 1;
		}

		public override void KillMultiTile(int i, int j, int frameX, int frameY) {
			Chest.DestroyChest(i, j);
		}

		/// <summary>Clients: the light of the locked one's lanterns, and of her eyes and tails over the sealed vault.</summary>
		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			Tile tile = Main.tile[i, j];
			int style = StyleOf(tile);
			if (style == LockedPagodaStyle) {
				float beat = 0.92f + 0.08f * MathF.Sin(Main.GameUpdateCount * 0.09f + i);
				(r, g, b) = (Math.Max(r, 0.72f * beat), Math.Max(g, 0.40f * beat), Math.Max(b, 0.16f * beat));
			}
			else if (style == VaultStyle && !JadeySystem.Downed) {
				float pulse = 0.40f + 0.16f * MathF.Sin(Main.GameUpdateCount * 0.05f);
				(r, g, b) = (Math.Max(r, pulse * 0.45f), Math.Max(g, pulse * 1.1f), Math.Max(b, pulse * 0.8f));
			}
		}

		// ---- drawing: what reaches over its tiles ------------------------------------------------------------------------------------------------------------------

		private static bool Awake(int style) => style == LockedPagodaStyle || style == VaultStyle && !JadeySystem.Downed;

		private static Vector2 OnScreen(int i, int j) => new Vector2(i * 16 - (int)Main.screenPosition.X, j * 16 - (int)Main.screenPosition.Y) + (Main.drawToScreen ? Vector2.Zero : new Vector2(Main.offScreenRange));

		/// <summary>Before its first tile: her tails, behind the sealed vault, light only.</summary>
		public override bool PreDraw(int i, int j, SpriteBatch spriteBatch) {
			Tile tile = Main.tile[i, j];
			if (tile.TileFrameX == VaultStyle * 36 && tile.TileFrameY == 0 && !JadeySystem.Downed && tails?.IsLoaded == true) {
				int frame = (int)(Main.GameUpdateCount / TailTicks % TailFrames);
				float k = 0.62f + 0.10f * MathF.Sin(Main.GameUpdateCount * 0.05f);
				spriteBatch.Draw(tails.Value, OnScreen(i, j) + new Vector2(16f - TailsW / 2, 12f - TailsH), new Rectangle(0, frame * (TailsH + Gap), TailsW, TailsH), new Color(255, 255, 255, 70) * k);
			}
			return true;
		}

		/// <summary>After its last tile (vanilla draws them row by row): its roof, eaves and lanterns, and what shines on it.</summary>
		public override void PostDraw(int i, int j, SpriteBatch spriteBatch) {
			Tile tile = Main.tile[i, j];
			if (tile.TileFrameX % 36 != 18 || tile.TileFrameY != 18 || over?.IsLoaded != true) {
				return;
			}
			int style = Math.Clamp(StyleOf(tile), 0, 2), left = i - 1, top = j - 1;
			Vector2 at = OnScreen(left, top) - new Vector2(BoxX, BoxY);
			Rectangle cell = new(style * (CellW + Gap), Math.Clamp(lid, 0, 2) * (CellH + Gap), CellW, CellH);
			Color light = Lighting.GetColor(left, top);
			spriteBatch.Draw(over.Value, at, cell, light);
			if (overHighlight?.IsLoaded == true && Main.InSmartCursorHighlightArea(i, j, out bool selected)) {
				int bright = (light.R + light.G + light.B) / 3;
				if (bright > 10) {
					spriteBatch.Draw(overHighlight.Value, at, cell, Colors.GetSelectionGlowColor(selected, bright));
				}
			}
			if (lid == 0 && Awake(style) && lights?.IsLoaded == true) {
				spriteBatch.Draw(lights.Value, at, cell, Color.White * (0.86f + 0.14f * MathF.Sin(Main.GameUpdateCount * 0.07f + left)));
			}
		}

		public override void DrawEffects(int i, int j, SpriteBatch spriteBatch, ref TileDrawInfo drawData) {
			lid = drawData.addFrY / 38;                              // vanilla's own reading of how far this chest is open (decompiled TileDrawing.GetTileDrawData)
			Tile tile = Main.tile[i, j];
			if (StyleOf(tile) != VaultStyle || JadeySystem.Downed || tile.TileFrameX % 36 != 0 || tile.TileFrameY != 0 || Main.gamePaused
				|| !Main.rand.NextBool(30) || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			if (SafeSpawn.TryNewDust(new Vector2(i * 16 + 6, j * 16 + 8), 20, 16, DustID.GemEmerald, out Dust d)) {
				d.noGravity = true;
				d.velocity = new Vector2(0f, -0.8f);
				d.scale = 0.8f;
			}
		}

		// chest UI (ExampleMod ExampleChest; a locked or sealed chest never reaches the opening code)

		public static string MapChestName(string name, int i, int j) {
			int left = i;
			int top = j;
			Tile tile = Main.tile[i, j];
			if (tile.TileFrameX % 36 != 0) {
				left--;
			}
			if (tile.TileFrameY != 0) {
				top--;
			}
			int chest = Chest.FindChest(left, top);
			if (chest < 0) {
				return Language.GetTextValue("LegacyChestType.0");
			}
			return Main.chest[chest].name == "" ? name : name + ": " + Main.chest[chest].name;
		}

		public override bool RightClick(int i, int j) {
			Player player = Main.LocalPlayer;
			Tile tile = Main.tile[i, j];
			Main.mouseRightRelease = false;
			int left = i;
			int top = j;
			if (tile.TileFrameX % 36 != 0) {
				left--;
			}
			if (tile.TileFrameY != 0) {
				top--;
			}
			int style = StyleOf(tile);
			if (style == LockedPagodaStyle) {
				int key = ModContent.ItemType<PagodaKey>();
				if (player.HasItemInInventoryOrOpenVoidBag(key)) {
					if (Chest.Unlock(left, top) && player.ConsumeItem(key, includeVoidBag: true)) {
						if (Main.netMode == NetmodeID.MultiplayerClient) {
							NetMessage.SendData(MessageID.LockAndUnlock, number2: 1f, number3: left, number4: top);   // 1 = unlock
						}
					}
				}
				else {
					SoundEngine.PlaySound(SoundID.Unlock with { Pitch = -0.9f, Volume = 0.5f }, new Vector2(left * 16 + 16, top * 16 + 16));
					Main.NewText(Language.GetTextValue("Mods.Cogpunk.Tiles.CoghavenChestTile.PagodaLocked"), 140, 201, 176);
				}
				return true;
			}
			if (style == VaultStyle && !JadeySystem.Downed) {
				JadeySummon.Request(player, left, top);
				return true;
			}

			player.CloseSign();
			player.SetTalkNPC(-1);
			Main.npcChatCornerItem = 0;
			Main.npcChatText = "";
			if (Main.editChest) {
				SoundEngine.PlaySound(SoundID.MenuTick);
				Main.editChest = false;
				Main.npcChatText = string.Empty;
			}
			if (player.editedChestName) {
				NetMessage.SendData(MessageID.SyncPlayerChest, text: NetworkText.FromLiteral(Main.chest[player.chest].name), number: player.chest, number2: 1f);
				player.editedChestName = false;
			}

			if (Main.netMode == NetmodeID.MultiplayerClient) {
				if (left == player.chestX && top == player.chestY && player.chest != -1) {
					player.chest = -1;
					Recipe.FindRecipes();
					SoundEngine.PlaySound(SoundID.MenuClose);
				}
				else {
					NetMessage.SendData(MessageID.RequestChestOpen, number: left, number2: top);
					Main.stackSplit = 600;
				}
			}
			else {
				int chest = Chest.FindChest(left, top);
				if (chest != -1) {
					Main.stackSplit = 600;
					if (chest == player.chest) {
						player.chest = -1;
						SoundEngine.PlaySound(SoundID.MenuClose);
					}
					else {
						SoundEngine.PlaySound(player.chest < 0 ? SoundID.MenuOpen : SoundID.MenuTick);
						player.OpenChest(left, top, chest);
					}
					Recipe.FindRecipes();
				}
			}
			return true;
		}

		public override void MouseOver(int i, int j) {
			Player player = Main.LocalPlayer;
			Tile tile = Main.tile[i, j];
			int left = i;
			int top = j;
			if (tile.TileFrameX % 36 != 0) {
				left--;
			}
			if (tile.TileFrameY != 0) {
				top--;
			}
			int chest = Chest.FindChest(left, top);
			int style = StyleOf(tile);
			player.cursorItemIconID = -1;
			if (style == LockedPagodaStyle && player.HasItemInInventoryOrOpenVoidBag(ModContent.ItemType<PagodaKey>())) {
				player.cursorItemIconID = ModContent.ItemType<PagodaKey>();   // like vanilla's key icon over a locked chest
				player.cursorItemIconText = "";
			}
			else if (style == VaultStyle && !JadeySystem.Downed) {
				player.cursorItemIconText = Language.GetTextValue("Mods.Cogpunk.Tiles.CoghavenChestTile.VaultSealed");
			}
			else if (chest < 0) {
				player.cursorItemIconText = Language.GetTextValue("LegacyChestType.0");
			}
			else {
				string defaultName = TileLoader.DefaultContainerName(tile.TileType, tile.TileFrameX, tile.TileFrameY);
				player.cursorItemIconText = Main.chest[chest].name.Length > 0 ? Main.chest[chest].name : defaultName;
				if (player.cursorItemIconText == defaultName) {
					player.cursorItemIconID = ModContent.ItemType<PagodaChest>();
					player.cursorItemIconText = "";
				}
			}
			player.noThrow = 2;
			player.cursorItemIconEnabled = true;
		}

		public override void MouseOverFar(int i, int j) {
			MouseOver(i, j);
			Player player = Main.LocalPlayer;
			if (player.cursorItemIconText == "") {
				player.cursorItemIconEnabled = false;
				player.cursorItemIconID = ItemID.None;
			}
		}
	}
}
