using Cogpunk.Content.Artifacts;
using Cogpunk.Content.Elites;
using Cogpunk.Content.OldBrassTown.Accessories;
using Cogpunk.Content.OldBrassTown.NPCs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Wanted
{
	/// <summary>
	/// The Wanted Bandit, the leader of "Procurado: Trio Parada Dura" (0.16.0, user: "the player has to track down and kill
	/// a infernal elite bandit that changes spawn biome every terraria day ... the biome of the day should have a 10% chance
	/// to spawn him (there cant be more than one at the same time). Once killed the quest is finished (globally) and he
	/// cannot spawn anymore"; "infernal tier bandit should spawn alongside 2 normal bandits and allways drops a "star of
	/// honor"").
	/// <para>A Brass Bandit in every way (its AI, its sheets, its loot: it is one), with its own spawn rule (<see
	/// cref="QuestSpawnWeight"/> in the day's place while the quest runs and he isn't about: <see cref="TrioParadaDuraQuest"/>,
	/// <see cref="WantedQuest.TargetSpawnChance"/>),
	/// made Infernal on his first update on the server (<see cref="EliteNPC.TryMakeInfernal"/>: the quest-only rank, its
	/// crown, rings and five powers) with two plain Brass Bandits beside him (<see cref="EliteEscortSource"/>: never
	/// elites), set down in open air (<see cref="SpawnSpots"/>). His death ends the quest for the world (<see
	/// cref="WantedQuest.Complete"/>) and always leaves the Star of Honor (an artifact: <see
	/// cref="ArtifactDropRule"/>). Hidden from the bestiary (the Brass Bandit's entry is his).</para>
	/// </summary>
	public class WantedBandit : BrassBandit
	{
		public const float QuestSpawnWeight = 0.1f;                        // "a 10% chance" (TrioParadaDuraQuest's TargetSpawnWeight)
		public const int Escorts = 2;
		public const int EscortSpread = 3;                                 // tiles each side

		private static Sighting<WantedBandit> sighting;
		private bool rallied;                                              // the server's own: made Infernal, escorts called

		public override string Texture => "Cogpunk/Content/OldBrassTown/NPCs/BrassBandit";

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			NPCID.Sets.NPCBestiaryDrawOffset[Type] = new NPCID.Sets.NPCBestiaryDrawModifiers() { Hide = true };
		}

		public override void Unload() {
			sighting.Forget();
		}

		/// <summary>He is about (no search: the spawn rule asks this often).</summary>
		public static bool Alive => sighting.Any;

		public override float SpawnChance(NPCSpawnInfo spawnInfo) => WantedPosterSystem.TrioParadaDura.TargetSpawnChance(spawnInfo, Alive);

		protected override void UpdateState() {
			sighting.Note(NPC);
			if (IsAuthority && !rallied) {
				rallied = true;
				EliteNPC.TryMakeInfernal(NPC);
				CallEscorts();
			}
			base.UpdateState();
		}

		/// <summary>Server: two plain Brass Bandits a few tiles either side of him, in open air (a side with no room gets none).</summary>
		private void CallEscorts() {
			int type = ModContent.NPCType<BrassBandit>();
			for (int k = 0; k < Escorts; k++) {
				Vector2 want = NPC.Bottom + new Vector2((k == 0 ? -1 : 1) * EscortSpread * 16f, 0f);
				if (SpawnSpots.TryFindClear(want, Width, Height, EscortSpread, out Vector2 at)) {
					SafeSpawn.TryNewNPC(new EliteEscortSource(NPC), (int)at.X, (int)at.Y, type, out _);
				}
			}
		}

		public override void ModifyNPCLoot(NPCLoot npcLoot) {
			npcLoot.Add(new ArtifactDropRule(ModContent.ItemType<StarOfHonor>(), 1));
		}

		public override void OnKill() {
			WantedPosterSystem.TrioParadaDura.Complete();
		}
	}
}
