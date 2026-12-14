using System.Collections.Generic;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets
{
	/// <summary>
	/// The Fundamental Ruins' spawns: no natural spawn in the ruins' box. vanilla's (pool entry 0, decompiled
	/// <c>NPCLoader.ChooseSpawn</c>: "let vanilla choose") and Cogpunk's own enemies of other places (the
	/// Underground's) are removed; other mods' are left alone, as Coghaven's rule does. The ruins' own enemies are the
	/// Nagas (0.37.0, Hardmode: <see cref="Nagas.NagaSystem.IsNaga"/>): they ask <see cref="SpawnWeight"/> and are kept out
	/// of the removal below. Invasions and the lunar pillars are kept. O(1) box test on the spawn tile, on the server or
	/// in singleplayer.
	/// </summary>
	public sealed class FundamentalRuinsSpawnRules : GlobalNPC
	{
		private const int VanillaPoolEntry = 0;

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => false;   // a global hook only

		public override void EditSpawnPool(IDictionary<int, float> pool, NPCSpawnInfo spawnInfo) {
			if (spawnInfo.Invasion || InPillarZone(spawnInfo.Player)
				|| !FundamentalRuinsSystem.ContainsTile(new Point(spawnInfo.SpawnTileX, spawnInfo.SpawnTileY))) {
				return;
			}
			pool.Remove(VanillaPoolEntry);
			foreach (ModNPC npc in Mod.GetContent<ModNPC>()) {
				if (!IsNative(npc.Type)) {
					pool.Remove(npc.Type);                         // the ruins' own enemies (the Nagas, the Armored Beetle) stay
				}
			}
		}

		/// <summary>One of the ruins' own enemies, kept in their pool: the Nagas, and since 0.38.0 the Armored Beetle.</summary>
		public static bool IsNative(int type) => Nagas.NagaSystem.IsNaga(type) || type == ModContent.NPCType<Ruins.NPCs.ArmoredBeetle>();

		/// <summary><paramref name="weight"/> for a spawn on a tile in the ruins (no invasion or pillar zone); 0 elsewhere.</summary>
		public static float SpawnWeight(NPCSpawnInfo info, float weight) {
			if (info.Invasion || InPillarZone(info.Player)) {
				return 0f;
			}
			return FundamentalRuinsSystem.ContainsTile(new Point(info.SpawnTileX, info.SpawnTileY)) ? weight : 0f;
		}

		private static bool InPillarZone(Player player) {
			return player != null && (player.ZoneTowerSolar || player.ZoneTowerVortex || player.ZoneTowerNebula || player.ZoneTowerStardust);
		}
	}
}
