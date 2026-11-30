using Cogpunk.Content.Research.Tiles;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.UI;

namespace Cogpunk.Content.Research.UI
{
	/// <summary>
	/// Opens the local character's research from their book or a nearby table. The table is checked while its window is open.
	/// </summary>
	public sealed class ResearchUISystem : ModSystem
	{
		private static ResearchUIState state;
		private static Point? table;

		public static bool IsOpen => Main.inFancyUI && state != null && Main.InGameUI?.CurrentState == state;

		public override void Unload() {
			state = null;
			ResearchTreeView.UnloadAssets();
			ResearchWindow.UnloadAssets();
		}

		public override void ClearWorld() {
			if (IsOpen) {
				IngameFancyUI.Close();
			}
		}

		/// <summary>The table at <paramref name="topLeft"/> was right-clicked by the local player.</summary>
		public static void Open(Point topLeft) => OpenWindow(topLeft);

		public static void OpenBook() => OpenWindow(null);

		private static void OpenWindow(Point? topLeft) {
			if (Main.dedServ) {
				return;
			}
			table = topLeft;
			ResearchPlayer research = Main.LocalPlayer.GetModPlayer<ResearchPlayer>();
			research.DiscoverInventoryArtifacts();
			research.CheckRevealsNow();
			state ??= new ResearchUIState();
			IngameFancyUI.OpenUIState(state);
			SoundEngine.PlaySound(SoundID.MenuOpen);
		}

		public override void UpdateUI(GameTime gameTime) {
			if (!IsOpen) {
				return;
			}
			Player player = Main.LocalPlayer;
			bool keep = player.active && !player.dead && (table is not Point station || TableStands(station)
				&& StationReach.InReach(player, station, AncientResearchTableTile.Width, AncientResearchTableTile.Height));
			if (!keep) {
				IngameFancyUI.Close();
			}
		}

		private static bool TableStands(Point station) {
			return TileSafety.TryGetTile(station.X, station.Y, out Tile tile) && tile.HasTile && tile.TileType == ModContent.TileType<AncientResearchTableTile>();
		}
	}
}
