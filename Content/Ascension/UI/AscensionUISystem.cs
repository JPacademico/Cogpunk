using System.Collections.Generic;
using Cogpunk.Content.Ascension.Tiles;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.UI;

namespace Cogpunk.Content.Ascension.UI
{
	/// <summary>
	/// Opens and closes the Ascension Table's window and lays it on the screen right after vanilla's inventory, as the Combinator's is: a right click on the table opens it with the bag (an open chest or a talk ends); another one, the bag
	/// closing, walking out of reach, a chest, a talk, death or the loss of the table close it, and what lies on it goes back into the bag (<see cref="AscensionPlayer.ReturnAll"/>).
	/// </summary>
	public sealed class AscensionUISystem : ModSystem
	{
		public static bool IsOpen { get; private set; }
		private static Point table;
		private static GameInterfaceLayer layer;

		public override void Load() {
			if (!Main.dedServ) {
				AscensionArt.Load();
			}
		}

		public override void Unload() {
			IsOpen = false;
			layer = null;
			AscensionArt.Unload();
			AscensionUI.Unload();
		}

		public override void ClearWorld() => IsOpen = false;

		/// <summary>The local player right-clicked the table at <paramref name="topLeft"/>.</summary>
		public static void Toggle(Point topLeft) {
			if (IsOpen && table == topLeft) {
				Close();
				return;
			}
			Player player = Main.LocalPlayer;
			if (player.chest != -1) {
				player.chest = -1;
				Recipe.FindRecipes();
			}
			if (player.talkNPC != -1) {
				player.SetTalkNPC(-1);
				Main.npcChatText = "";
			}
			Main.editSign = false;
			Main.playerInventory = true;
			table = topLeft;
			IsOpen = true;
			AscensionUI.OnOpen();
			SoundEngine.PlaySound(SoundID.MenuOpen);
		}

		public static void Close() {
			if (!IsOpen) {
				return;
			}
			IsOpen = false;
			AscensionUI.OnClose();
			Main.LocalPlayer.GetModPlayer<AscensionPlayer>().ReturnAll();
			SoundEngine.PlaySound(SoundID.MenuClose);
		}

		public override void UpdateUI(GameTime gameTime) {
			if (!IsOpen || Main.gameMenu) {
				return;
			}
			Player player = Main.LocalPlayer;
			if (Main.playerInventory && !player.dead && player.chest == -1 && player.talkNPC == -1 && !Main.editSign && Stands() && StationReach.InReach(player, table, AscensionTableTile.Width, AscensionTableTile.Height)) {
				AscensionUI.Tick();
			}
			else {
				Close();
			}
		}

		private static bool Stands() => TileSafety.TryGetTile(table.X, table.Y, out Tile tile) && tile.HasTile && tile.TileType == ModContent.TileType<AscensionTableTile>();

		public override void ModifyInterfaceLayers(List<GameInterfaceLayer> layers) {
			int inventory = layers.FindIndex(static l => l.Name == "Vanilla: Inventory");
			if (inventory < 0) {
				return;
			}
			layer ??= new LegacyGameInterfaceLayer("Cogpunk: Ascension Table", static () => {
				if (IsOpen && Main.playerInventory) {
					AscensionUI.Draw(Main.spriteBatch);
				}
				return true;
			}, InterfaceScaleType.UI);
			layers.Insert(inventory + 1, layer);
		}
	}
}
