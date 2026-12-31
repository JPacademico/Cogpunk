using Cogpunk.Content.Ascension.Items;
using Cogpunk.Content.Bosses.Bezorro;
using Cogpunk.Content.Bosses.Fungimancer;
using Cogpunk.Content.DisposalFacility.Boss;
using Cogpunk.Content.Elites;
using Cogpunk.Content.Research;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Ascension
{
	/// <summary>
	/// The orbs elite enemies alone carry: the Fel Orb (user, 2026-12-31: "new rare drop exclusive to elite enemies being the fel orb (the higher the elite tier higher the chance)"), and since 0.102.0 the Enchanted and the Exalted Cog Orb
	/// (user, same day: "add a enchanted cog orb and a exalted cog orb, rare drops from elite enemies (higher tier higher chance, an elite enemy can only drop a single orb type at once)"). One roll as an elite dies, on the server, says which
	/// of the three it leaves, if any: never two. Not among its loot rules, whose stacks a rank makes bigger (<see cref="EliteLoot"/>).
	/// </summary>
	public sealed class EliteOrbDrop : GlobalNPC
	{
		/// <summary>In a hundred. The Fel Orb's are those of 0.101.0 (one in 25, 12, 6 and 2); the others' are mine: the Enchanted about as often, the Exalted a third to a quarter as often.</summary>
		public static (float Fel, float Enchanted, float Exalted) OddsOf(EliteTier tier) => tier switch {
			EliteTier.Bronze => (4f, 4f, 1f),
			EliteTier.Silver => (8.33f, 7f, 2f),
			EliteTier.Gold => (16.67f, 14f, 5f),
			EliteTier.Infernal => (50f, 28f, 14f),
			_ => (0f, 0f, 0f),
		};

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => lateInstantiation && EliteNPC.IsHostileBody(entity);

		public override void OnKill(NPC npc) {
			if (Main.netMode == NetmodeID.MultiplayerClient) {
				return;
			}
			(float fel, float enchanted, float exalted) = OddsOf(EliteNPC.GetTier(npc));
			if (fel <= 0f) {
				return;
			}
			fel = RareFind.Chance(npc, fel / 100f);                                    // Knowledge Lost in Time counts here, too
			enchanted = RareFind.Chance(npc, enchanted / 100f);
			exalted = RareFind.Chance(npc, exalted / 100f);
			float roll = Main.rand.NextFloat();
			int type = roll < fel ? ModContent.ItemType<FelOrb>() : roll < fel + enchanted ? ModContent.ItemType<EnchantedCogOrb>() : roll < fel + enchanted + exalted ? ModContent.ItemType<ExaltedCogOrb>() : ItemID.None;
			if (type != ItemID.None) {
				SafeSpawn.TryNewItem(npc.GetSource_Loot(), npc.getRect(), type, 1, out _);
			}
		}
	}

	/// <summary>
	/// The Divination Orbs (0.102.0, user, 2026-12-31: "Make so bezorro, salamancer, fungimancer, and moonlord drops a single divination orb on first kill"): one from each of the four, once a world. The world remembers which has given his; in a
	/// world where one of them had fallen before there was such a thing, his next death gives it (mine).
	/// </summary>
	public sealed class DivinationDrop : GlobalNPC
	{
		private static readonly int[] flags = { -1, -1, -1, -1 };

		public override void Load() {
			string[] names = { "Bezorro", "Salamancer", "Fungimancer", "MoonLord" };
			for (int k = 0; k < flags.Length; k++) {
				flags[k] = WorldFlagSystem.Register("DivinationOrb." + names[k]);
			}
		}

		private static int Which(int type) => type == NPCID.MoonLordCore ? 3 : type < NPCID.Count ? -1 : type == ModContent.NPCType<Bezorro>() ? 0 : type == ModContent.NPCType<Salamancer>() ? 1 : type == ModContent.NPCType<Fungimancer>() ? 2 : -1;

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => lateInstantiation && Which(entity.type) >= 0;

		public override void OnKill(NPC npc) {
			int k = Which(npc.type);
			if (Main.netMode != NetmodeID.MultiplayerClient && k >= 0 && !WorldFlagSystem.Get(flags[k]) && SafeSpawn.TryNewItem(npc.GetSource_Loot(), npc.getRect(), ModContent.ItemType<DivinationOrb>(), 1, out _)) {
				WorldFlagSystem.Flag(flags[k]) = true;
			}
		}
	}
}
