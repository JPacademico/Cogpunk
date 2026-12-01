using Cogpunk.Content.Coghaven;
using Cogpunk.Content.OldBrassTown;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Enums;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Town
{
	/// <summary>Town housing excludes Coghaven and Old Brass Town.</summary>
	internal sealed class BiomeHousingSystem : ModSystem
	{
		public override void Load() {
			On_WorldGen.StartRoomCheck += CheckRoom;
		}

		private static bool CheckRoom(On_WorldGen.orig_StartRoomCheck orig, int x, int y) {
			Point start = new(x, y);
			if (IsExcluded(start)) {
				return RejectRoom();
			}
			if (!orig(x, y)) {
				return false;
			}

			// An inspection can begin outside a biome while the connected room extends into it.
			Rectangle room = new(WorldGen.roomX1, WorldGen.roomY1,
				WorldGen.roomX2 - WorldGen.roomX1 + 1, WorldGen.roomY2 - WorldGen.roomY1 + 1);
			Rectangle island = CoghavenSystem.Area;
			if (CoghavenSystem.Exists) {
				island.Inflate(CoghavenSystem.BiomeMargin, CoghavenSystem.BiomeMargin);
			}
			bool nearIsland = CoghavenSystem.Exists && room.Intersects(island);
			bool nearTown = OldBrassTownSystem.Exists && room.Intersects(OldBrassTownSystem.Area);
			if (!nearIsland && !nearTown) {
				return true;
			}
			for (int i = 0; i < WorldGen.numRoomTiles; i++) {
				Point tile = new(WorldGen.roomX[i], WorldGen.roomY[i]);
				if ((nearIsland && island.Contains(tile)) || (nearTown && OldBrassTownSystem.ContainsTile(tile))) {
					return RejectRoom();
				}
			}
			return true;
		}

		private static bool RejectRoom() {
			// QuickFindHome checks canSpawn as well as the method's return value.
			WorldGen.canSpawn = false;
			WorldGen.roomCheckFailureReason = TownNPCRoomCheckFailureReason.None;
			return false;
		}

		public override void PostWorldLoad() {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.townNPC && !npc.homeless && IsExcluded(new Point(npc.homeTileX, npc.homeTileY))) {
					WorldGen.kickOut(npc.whoAmI);
				}
			}
		}

		private static bool IsExcluded(Point tile) => CoghavenSystem.ContainsTile(tile) || OldBrassTownSystem.ContainsTile(tile);
	}
}
