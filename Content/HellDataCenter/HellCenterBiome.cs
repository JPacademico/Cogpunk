using System.Collections.Generic;
using Cogpunk.Core.UI;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.HellDataCenter
{
	/// <summary>The Hellish Data Center as a biome: active in its box (O(1)), the causeway before it included, over the Underworld it lies in. Entering it shows its name.</summary>
	public class HellCenterBiome : ModBiome
	{
		public override int Music => MusicID.OtherworldlyUnderworld;

		public override SceneEffectPriority Priority => SceneEffectPriority.BiomeHigh;

		public override bool IsBiomeActive(Player player) => CenterSystem.Contains(player.Center);

		public override void OnEnter(Player player) {
			if (!Main.dedServ && player.whoAmI == Main.myPlayer) {
				BiomeTitleSystem.Show(DisplayName);
			}
		}
	}

	/// <summary>Nothing comes at anyone inside the building: its enemies are the user's to give (2026-12-30: "I will give enemies and boss on future updates"). Before its front the Underworld's go on as everywhere. The spawn
	/// tile decides, on the server or in singleplayer.</summary>
	public sealed class CenterSpawnRules : GlobalNPC
	{
		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => false;     // a global hook only

		public override void EditSpawnPool(IDictionary<int, float> pool, NPCSpawnInfo spawnInfo) {
			if (CenterSystem.InBuilding(spawnInfo.SpawnTileX, spawnInfo.SpawnTileY) || spawnInfo.Player != null && CenterSystem.InBuilding(spawnInfo.Player.Center)) {
				pool.Clear();
			}
		}
	}

	/// <summary>The Rod of Discord and the Rod of Harmony can't land in it while the seal holds: its walls refuse them (<see cref="Walls.CenterWall.CanBeTeleportedTo"/>), and this whatever stands without one.</summary>
	public sealed class CenterRods : GlobalItem
	{
		public override bool AppliesToEntity(Item entity, bool lateInstantiation) => entity.type is ItemID.RodofDiscord or ItemID.RodOfHarmony;

		public override bool CanUseItem(Item item, Player player) =>
			player.whoAmI != Main.myPlayer || !Vault.CoilVault.Within(Main.MouseWorld) && (CenterSystem.Unlocked || !CenterSystem.InBuilding(Main.MouseWorld) || CenterSystem.Within(player.Center));
	}
}
