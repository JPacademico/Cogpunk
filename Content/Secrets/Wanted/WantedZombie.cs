using Cogpunk.Content.Elites;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using Microsoft.Xna.Framework;

namespace Cogpunk.Content.Secrets.Wanted
{
	/// <summary>Vanilla Zombie behavior with the Infernal rank and two regular Zombie escorts.</summary>
	public sealed class WantedZombie : ModNPC
	{
		private const int EscortSpacing = 3 * 16;
		private const int ZombieWidth = 18, ZombieHeight = 40;
		private static int trackedIndex = -1;

		public override string Texture => "Terraria/Images/NPC_" + NPCID.Zombie;

		private static bool Alive => (uint)trackedIndex < Main.maxNPCs && Main.npc[trackedIndex].active
			&& Main.npc[trackedIndex].life > 0 && Main.npc[trackedIndex].ModNPC is WantedZombie;

		public override void SetStaticDefaults() {
			Main.npcFrameCount[Type] = Main.npcFrameCount[NPCID.Zombie];
			NPCID.Sets.NPCBestiaryDrawOffset[Type] = new NPCID.Sets.NPCBestiaryDrawModifiers { Hide = true };
			CogpunkSets.Undead[Type] = true;
		}

		public override void SetDefaults() {
			NPC.CloneDefaults(NPCID.Zombie);
			AIType = NPCID.Zombie;
			AnimationType = NPCID.Zombie;
		}

		public override void Unload() => trackedIndex = -1;

		public override float SpawnChance(NPCSpawnInfo spawnInfo) => spawnInfo.SpawnTileY <= Main.worldSurface
			? WantedPosterSystem.DeadManWalking.TargetSpawnChance(spawnInfo, Alive) : 0f;

		public override int SpawnNPC(int tileX, int tileY) {
			if (Main.netMode == NetmodeID.MultiplayerClient || !WantedPosterSystem.DeadManWalking.Active || Alive
				|| tileY > Main.worldSurface || SpawnBudgetSystem.FreeNPCSlots < SafeSpawn.NPCReserve + 3) {
				return Main.maxNPCs;
			}
			Vector2 bottom = new(tileX * 16f + 8f, tileY * 16f);
			if (!SpawnSpots.TryFindClear(bottom, ZombieWidth, ZombieHeight, 2, out Vector2 targetSpot)
				|| !SpawnSpots.TryFindClear(targetSpot - new Vector2(EscortSpacing, 0f), ZombieWidth, ZombieHeight, 1, out Vector2 leftSpot)
				|| !SpawnSpots.TryFindClear(targetSpot + new Vector2(EscortSpacing, 0f), ZombieWidth, ZombieHeight, 1, out Vector2 rightSpot)
				|| !SafeSpawn.TryNewNPC(Terraria.Entity.GetSource_NaturalSpawn(), (int)targetSpot.X, (int)targetSpot.Y, Type, out NPC target)) {
				return Main.maxNPCs;
			}
			var source = new EliteEscortSource(target);
			if (!SafeSpawn.TryNewNPC(source, (int)leftSpot.X, (int)leftSpot.Y, NPCID.Zombie, out NPC left)) {
				CancelSpawn(target);
				return Main.maxNPCs;
			}
			if (!SafeSpawn.TryNewNPC(source, (int)rightSpot.X, (int)rightSpot.Y, NPCID.Zombie, out _)) {
				CancelSpawn(left);
				CancelSpawn(target);
				return Main.maxNPCs;
			}
			trackedIndex = target.whoAmI;
			EliteNPC.TryMakeInfernal(target);
			return target.whoAmI;
		}

		private static void CancelSpawn(NPC npc) {
			npc.active = false;
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.SyncNPC, number: npc.whoAmI);
			}
		}

		public override void OnKill() {
			if (WantedPosterSystem.DeadManWalking.Active) {
				WantedPosterSystem.DeadManWalking.Complete();
			}
		}
	}
}
