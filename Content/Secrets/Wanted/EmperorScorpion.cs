using Cogpunk.Content.Coghaven.NPCs;
using Cogpunk.Content.Elites;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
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
	/// <para>It wears black chitin with a teal sheen, a real emperor scorpion's (0.47.0, user, 2026-12-16: "the infernal elite
	/// scorpion should have a darker color (so it looks like a emperor scorpion)"): its own sheets, gores and dust, the
	/// Cogscorpion's frames recoloured (<c>art/coghaven/make_cogscorpion_art.py --emperor</c>; same cells:
	/// CogscorpionRigData).</para>
	/// </summary>
	public class EmperorScorpion : Cogscorpion
	{
		private static int trackedIndex = -1;
		private static uint trackedSeen;
		private static Asset<Texture2D> emperorFar, emperorNear, emperorGlow;
		private static readonly string[] EmperorGores = { "EmperorScorpion_GoreTail", "EmperorScorpion_GoreClaw", "EmperorScorpion_GoreBody" };
		private bool crowned;                                              // the server's own: made Infernal

		public override string Texture => "Cogpunk/Content/Secrets/Wanted/EmperorScorpion";   // its own black sheets, CogscorpionRigData's cells

		protected override Asset<Texture2D> FarSheet => emperorFar;
		protected override Asset<Texture2D> NearSheet => emperorNear;
		protected override Asset<Texture2D> GlowSheet => emperorGlow;
		protected override string[] DeathGores => EmperorGores;
		protected override int PlateDust => DustID.Obsidian;

		/// <summary>Its own sheets into its own fields (the Cogscorpion's stay the Cogscorpion's).</summary>
		protected override void LoadSheets() {
			emperorFar = DepthLayers.RequestOptional(Texture + "_Far");
			emperorNear = DepthLayers.RequestOptional(Texture + "_Near");
			emperorGlow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			NPCID.Sets.NPCBestiaryDrawOffset[Type] = new NPCID.Sets.NPCBestiaryDrawModifiers() { Hide = true };
		}

		public override void Unload() {
			trackedIndex = -1;
			emperorFar = emperorNear = emperorGlow = null;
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
