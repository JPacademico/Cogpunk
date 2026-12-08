using System;
using Cogpunk.Core.Events;
using Cogpunk.Core.Systems;
using Terraria;
using Terraria.DataStructures;
using Terraria.GameContent.Events;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Research
{
	public sealed class ResearchRespawnPlayer : ModPlayer
	{
		public const int RequiredLife = 400, SafeRespawnTicks = 5 * 60;
		private const float BossRange = 4000f;
		private bool refillAfterEquipUpdate;

		public override void Kill(double damage, int hitDirection, bool pvp, PlayerDeathReason damageSource) {
			if (Player.respawnTimer > SafeRespawnTicks && !EncounterInProgress(Player)) {
				Player.respawnTimer = SafeRespawnTicks;
			}
		}

		internal static bool EncounterInProgress(Player player) {
			if (Main.invasionType > 0 || CogpunkInvasion.AnyActive || DD2Event.Ongoing || Main.pumpkinMoon || Main.snowMoon
				|| NPC.LunarApocalypseIsUp) {
				return true;
			}
			var center = player.Center;
			foreach (NPC npc in Main.ActiveNPCs) {
				// Clients can see the towers even when the server's Lunar Apocalypse flag isn't set locally.
				if (npc.type is NPCID.LunarTowerSolar or NPCID.LunarTowerVortex or NPCID.LunarTowerNebula or NPCID.LunarTowerStardust) {
					return true;
				}
				var offset = npc.Center - center;
				if (MathF.Abs(offset.X) + MathF.Abs(offset.Y) < BossRange && CogpunkSets.IsBossOrMiniboss(npc)) {
					return true;
				}
			}
			return false;
		}

		public override void OnRespawn() {
			refillAfterEquipUpdate = Player.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.SecondWind);
			if (refillAfterEquipUpdate) {
				Refill();
			}
		}

		public override void PostUpdate() {
			if (refillAfterEquipUpdate && !Player.dead) {
				refillAfterEquipUpdate = false;
				// The first living tick restores max-stat effects from equipment and persisted buffs.
				Refill();
			}
		}

		private void Refill() {
			Player.statLife = Player.statLifeMax2;
			Player.statMana = Player.statManaMax2;
		}
	}
}
