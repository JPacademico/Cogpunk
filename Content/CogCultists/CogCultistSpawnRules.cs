using Cogpunk.Content.CogCultists.NPCs;
using Cogpunk.Content.Coghaven;
using Cogpunk.Content.Junkyard;
using Cogpunk.Content.OldBrassTown;
using Cogpunk.Content.Secrets;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.GameContent.Events;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.CogCultists
{
	/// <summary>
	/// Where the Cog Cultists spawn (0.50.0, user: "make so they start to spawn on hardmode on surface and underground and
	/// allways spawn in 2"): in Hardmode, on the surface and in the underground and cavern layers, day or night, any biome
	/// there except the places with a pool of their own (the Dungeon, the Lihzahrd Temple, the ocean, the glowing
	/// mushroom fields, the Aether, a Lunar Pillar's zone, Coghaven, the Junkyard, Westworld and the Fundamental Ruins),
	/// never in water, in a town, in an invasion, or on the surface during a Pumpkin Moon, a Frost Moon or a Solar
	/// Eclipse. Each variant weighs <see cref="VariantWeight"/>, so a pair comes with about 1 in 14 natural spawns where
	/// vanilla's own pool weighs 1; the partner comes from <see cref="CogCultistVariant.SpawnNPC"/>.
	/// <para>The prototype <see cref="CogCultist"/> (the design the variants wear) never spawns, so it is kept out of the
	/// bestiary, where its entry could never be filled.</para>
	/// </summary>
	public sealed class CogCultistSpawnRules : ModSystem
	{
		public const float VariantWeight = 0.025f;

		/// <summary><see cref="VariantWeight"/> where a Cog Cultist may spawn, else 0. O(1).</summary>
		public static float SpawnWeight(NPCSpawnInfo info) {
			Player player = info.Player;
			if (!Main.hardMode || player == null || info.Water || info.PlayerInTown || info.Invasion || info.Sky) {
				return 0f;
			}
			bool surface = player.ZoneOverworldHeight;
			if (!surface && !player.ZoneDirtLayerHeight && !player.ZoneRockLayerHeight) {
				return 0f;
			}
			if (player.ZoneDungeon || player.ZoneLihzhardTemple || player.ZoneBeach || player.ZoneGlowshroom || player.ZoneShimmer
				|| player.ZoneTowerSolar || player.ZoneTowerVortex || player.ZoneTowerNebula || player.ZoneTowerStardust
				|| (DD2Event.Ongoing && player.ZoneOldOneArmy)
				|| (surface && (Main.pumpkinMoon || Main.snowMoon || Main.eclipse))) {
				return 0f;
			}
			Point tile = new(info.SpawnTileX, info.SpawnTileY);
			if (CoghavenSystem.ContainsTile(tile) || JunkyardSystem.ContainsTile(tile) || OldBrassTownSystem.ContainsTile(tile)
				|| FundamentalRuinsSystem.ContainsTile(tile)) {
				return 0f;
			}
			return VariantWeight;
		}

		public override void PostSetupContent() {
			// Runs before tModLoader builds the bestiary (decompiled ModContent.Load: PostSetupContent, then SetupBestiary).
			NPCID.Sets.NPCBestiaryDrawOffset[ModContent.NPCType<CogCultist>()] = new NPCID.Sets.NPCBestiaryDrawModifiers() { Hide = true };
		}
	}
}
