using System.Collections.Generic;
using Cogpunk.Content.DisposalFacility.Sludge;
using Cogpunk.Core.UI;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.DisposalFacility
{
	/// <summary>The Ancient Disposal Facility as a biome: active in its box (O(1)), over the ice it lies in. Entering it shows its name; its water is
	/// sludge (<see cref="SludgeWaterStyle"/>).</summary>
	public class FacilityBiome : ModBiome
	{
		public override int Music => MusicID.OtherworldlyEerie;

		public override SceneEffectPriority Priority => SceneEffectPriority.BiomeHigh;

		public override ModWaterStyle WaterStyle => ModContent.GetInstance<SludgeWaterStyle>();

		public override bool IsBiomeActive(Player player) => FacilitySystem.Contains(player.Center);

		public override void OnEnter(Player player) {
			if (!Main.dedServ && player.whoAmI == Main.myPlayer) {
				BiomeTitleSystem.Show(DisplayName);
			}
		}
	}

	/// <summary>
	/// What comes at a player in the facility: its own enemies and nothing else (they ask <see cref="Weight"/>), once Plantera is dead; before that nobody
	/// is in it. Invasions and the pillars go on as everywhere. The spawn tile decides, on the server or in singleplayer.
	/// </summary>
	public sealed class FacilitySpawnRules : GlobalNPC
	{
		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => false;     // a global hook only

		private static bool Elsewhere(NPCSpawnInfo info) {
			Player p = info.Player;
			return info.Invasion || p != null && (p.ZoneTowerSolar || p.ZoneTowerVortex || p.ZoneTowerNebula || p.ZoneTowerStardust) || !FacilitySystem.ContainsTile(info.SpawnTileX, info.SpawnTileY);
		}

		public override void EditSpawnPool(IDictionary<int, float> pool, NPCSpawnInfo spawnInfo) {
			if (Elsewhere(spawnInfo)) {
				return;
			}
			pool.Remove(0);                                        // vanilla's
			foreach (ModNPC npc in Mod.GetContent<ModNPC>()) {
				if (npc is not IFacilityNative) {
					pool.Remove(npc.Type);
				}
			}
		}

		/// <summary>A native's weight for this spawn: <paramref name="weight"/> in one of the facility's rooms, on dry ground, away from the containment hall.</summary>
		public static float Weight(NPCSpawnInfo info, float weight) {
			if (Elsewhere(info) || !FacilitySystem.Unlocked || info.Water) {
				return 0f;
			}
			Vector2 at = new(info.SpawnTileX * 16f + 8f, info.SpawnTileY * 16f - 24f);
			return FacilitySystem.Within(at) && !FacilitySystem.InHall(at) ? weight : 0f;
		}
	}

	/// <summary>An enemy of the facility: it stays in its spawns, and its sludge does nothing to it.</summary>
	public interface IFacilityNative { }
}
