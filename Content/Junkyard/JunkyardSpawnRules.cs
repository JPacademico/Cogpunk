using System.Collections.Generic;
using Cogpunk.Core.Events;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.Junkyard
{
	/// <summary>
	/// No vanilla enemies or critters spawn in the Junkyard: it is reserved for Cogpunk's own creatures (the Rust
	/// Collector and the Living Tar), which add themselves to the pool through <c>ModNPC.SpawnChance</c> with <see
	/// cref="SurfaceSpawnWeight"/>, with the rate and population capped by <see cref="EditSpawnRate"/>.
	/// <para>Decompiled <c>NPCLoader.ChooseSpawn</c>: entry 0 of the pool is "let vanilla choose"; every vanilla
	/// natural spawn (surface, ocean, water, Blood Moon, Eclipse, Pumpkin and Frost Moon.) goes through it, and an
	/// empty pool simply skips that spawn attempt. Only entry 0 is removed, so other mods' spawns are untouched.
	/// Invasions and the lunar pillars also go through entry 0 and are kept: without their enemies they could never
	/// progress.</para>
	/// <para>Tested against the spawn tile, not the player, so a player standing just outside still gets no vanilla
	/// spawns inside the Junkyard, and one inside it still gets them outside. O(1) rectangle test; runs on the
	/// server or in singleplayer, where vanilla spawns NPCs.</para>
	/// <para>The local rate and population limit are reduced after vanilla's own modifiers. Invasions and lunar
	/// pillars retain their own spawn rates.</para>
	/// </summary>
	public sealed class JunkyardSpawnRules : GlobalNPC
	{
		private const int VanillaPoolEntry = 0;
		/// <summary>Living Tar weight at the pool's edge and at the far (beach) end of the yard; the Rust Collector is 1.</summary>
		public const float TarWeightAtPool = 1.2f, TarWeightFar = 0.15f;

		// EditSpawnPool is a global hook (decompiled ChooseSpawn enumerates every override, not per entity), so this
		// global never needs to attach to an NPC instance.
		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) {
			return false;
		}

		public override void EditSpawnPool(IDictionary<int, float> pool, NPCSpawnInfo spawnInfo) {
			if (spawnInfo.Invasion || InPillarZone(spawnInfo.Player)) {
				return;
			}
			if (JunkyardSystem.ContainsTile(new Point(spawnInfo.SpawnTileX, spawnInfo.SpawnTileY))) {
				pool.Remove(VanillaPoolEntry);
			}
		}

		public override void EditSpawnRate(Player player, ref int spawnRate, ref int maxSpawns) {
			if (player == null || !JunkyardSystem.Contains(player.Center) || InPillarZone(player)
				|| (Main.invasionType > 0 && Main.invasionDelay == 0 && Main.invasionSize > 0)
				|| CogpunkInvasion.ZoneOf(player) != null) {
				return;
			}
			spawnRate = (int)System.Math.Clamp(spawnRate * 1.25, 1, int.MaxValue);
			maxSpawns = (int)System.Math.Ceiling(maxSpawns * 0.8);
		}

		/// <summary>
		/// <paramref name="weight"/> for a spawn on solid ground in the Junkyard's surface strip (not in the tar pool,
		/// not in water); 0 anywhere else. O(1) rectangle tests.
		/// </summary>
		public static float SurfaceSpawnWeight(NPCSpawnInfo info, float weight) {
			if (info.Water || info.Invasion || InPillarZone(info.Player)) {
				return 0f;
			}
			Point tile = new(info.SpawnTileX, info.SpawnTileY);
			return JunkyardSystem.SurfaceArea.Contains(tile) && !JunkyardSystem.PoolArea.Contains(tile) ? weight : 0f;
		}

		/// <summary>Living Tar's weight: <see cref="TarWeightAtPool"/> next to the tar pool, falling linearly to
		/// <see cref="TarWeightFar"/> at the beach end of the yard.</summary>
		public static float TarSideWeight(NPCSpawnInfo info) {
			Rectangle pool = JunkyardSystem.PoolArea;
			Rectangle surface = JunkyardSystem.SurfaceArea;
			float span = System.Math.Max(1, surface.Right - pool.Right);
			float t = MathHelper.Clamp((info.SpawnTileX - pool.Right) / span, 0f, 1f);
			return MathHelper.Lerp(TarWeightAtPool, TarWeightFar, t);
		}

		private static bool InPillarZone(Player player) {
			return player != null && (player.ZoneTowerSolar || player.ZoneTowerVortex || player.ZoneTowerNebula || player.ZoneTowerStardust);
		}
	}
}
