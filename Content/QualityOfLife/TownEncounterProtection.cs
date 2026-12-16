using Cogpunk.Core.Events;
using Cogpunk.Core.Systems;
using Terraria;
using Terraria.GameContent.Events;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.QualityOfLife
{
	/// <summary>Protects town NPCs during boss fights and hostile world events.</summary>
	public sealed class TownEncounterProtection : GlobalNPC
	{
		public override bool CanBeHitByNPC(NPC npc, NPC attacker) => !Protected(npc);

		public override bool? CanBeHitByProjectile(NPC npc, Projectile projectile) => Protected(npc) ? false : null;

		public override bool? CanBeHitByItem(NPC npc, Player player, Item item) => Protected(npc) ? false : null;

		public override void UpdateLifeRegen(NPC npc, ref int damage) {
			if (npc.lifeRegen < 0 && Protected(npc)) {
				npc.lifeRegen = 0;
				if (npc.lifeRegenCount < 0) {
					npc.lifeRegenCount = 0;
				}
			}
		}

		public override bool CheckDead(NPC npc) {
			if (!Protected(npc)) {
				return true;
			}
			// Covers direct strikes and hazards that bypass the hit hooks. The server syncs the surviving NPC.
			npc.life = 1;
			if (Main.netMode == NetmodeID.Server) {
				npc.netUpdate = true;
			}
			return false;
		}

		private static bool Protected(NPC npc) => npc.townNPC && EncounterActive();

		private static bool EncounterActive() {
			if (Main.invasionType > 0 || CogpunkInvasion.AnyActive || DD2Event.Ongoing
				|| Main.bloodMoon || Main.eclipse || Main.pumpkinMoon || Main.snowMoon || Main.slimeRain
				|| NPC.LunarApocalypseIsUp || NPC.MoonLordCountdown > 0 || Sandstorm.Happening) {
				return true;
			}

			foreach (NPC enemy in Main.ActiveNPCs) {
				if (enemy.life > 0 && (CogpunkSets.IsBossOrMiniboss(enemy) || NPCID.Sets.DangerThatPreventsOtherDangers[enemy.type])) {
					return true;
				}
			}
			return false;
		}
	}
}
