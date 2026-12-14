using Cogpunk.Content.Coghaven.NPCs;
using Cogpunk.Content.Elites;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Wanted
{
	/// <summary>
	/// The Emperor Scorpion, the target of "Wanted: Emperor Scorpion" (0.38.0, user, 2026-12-14: "an emperor scorpion can spawn (an
	/// infernal elite scorpion that changes spawn location every day), once killed it should reveal a secret node called "the dose
	/// makes the poison"").
	/// <para>A Cogscorpion in every way (its AI, sheets and loot: it is one), with the quest's spawn rule (<see
	/// cref="EmperorScorpionQuest"/>: <see cref="WantedQuest.TargetSpawnWeight"/> in the day's place while the quest runs and it
	/// isn't about, never two at once), made Infernal on its first update on the server (<see cref="EliteNPC.TryMakeInfernal"/>: the
	/// quest-only rank, its crown, rings and five powers). Its death ends the quest for the world (<see cref="WantedQuest.Complete"/>),
	/// which reveals The Dose Makes the Poison in every character's research. Hidden from the bestiary (the Cogscorpion's entry is
	/// its).</para>
	/// </summary>
	public class EmperorScorpion : Cogscorpion
	{
		private static int trackedIndex = -1;
		private static uint trackedSeen;
		private bool crowned;                                              // the server's own: made Infernal

		public override string Texture => "Cogpunk/Content/Coghaven/NPCs/Cogscorpion";   // its sheets and cells: CogscorpionRigData

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			NPCID.Sets.NPCBestiaryDrawOffset[Type] = new NPCID.Sets.NPCBestiaryDrawModifiers() { Hide = true };
		}

		public override void Unload() {
			trackedIndex = -1;
		}

		/// <summary>It is about: updated this tick or the last (no search: the spawn rule asks this often).</summary>
		public static bool Alive => trackedIndex >= 0 && trackedIndex < Main.maxNPCs && Main.GameUpdateCount - trackedSeen <= 2
			&& Main.npc[trackedIndex].active && Main.npc[trackedIndex].ModNPC is EmperorScorpion;

		public override float SpawnChance(NPCSpawnInfo spawnInfo) => WantedPosterSystem.EmperorScorpion.TargetSpawnChance(spawnInfo, Alive);

		protected override void UpdateState() {
			trackedIndex = NPC.whoAmI;
			trackedSeen = Main.GameUpdateCount;
			if (IsAuthority && !crowned) {
				crowned = true;
				EliteNPC.TryMakeInfernal(NPC);
			}
			base.UpdateState();
		}

		public override void OnKill() {
			WantedPosterSystem.EmperorScorpion.Complete();
		}
	}
}
