using Cogpunk.Content.Elites;
using Cogpunk.Content.Secrets.Nagas;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Wanted
{
	/// <summary>An albino Naga Raider with the existing Infernal rank and a regular Naga Mage escort.</summary>
	public sealed class WhiteFang : NagaRaider
	{
		internal const int CrownOffset = NagaRigData.OriginY - Height;
		private const int EscortOffset = 5 * 16;
		private static int trackedIndex = -1;
		private static Asset<Texture2D> far, near, glow;

		protected override ref Asset<Texture2D> FarField => ref far;
		protected override ref Asset<Texture2D> NearField => ref near;
		protected override ref Asset<Texture2D> GlowField => ref glow;

		private static bool Alive => (uint)trackedIndex < Main.maxNPCs && Main.npc[trackedIndex].active
			&& Main.npc[trackedIndex].life > 0 && Main.npc[trackedIndex].ModNPC is WhiteFang;

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			NPCID.Sets.NPCBestiaryDrawOffset[Type] = new NPCID.Sets.NPCBestiaryDrawModifiers { Hide = true };
		}

		public override void SetDefaults() {
			base.SetDefaults();
			NPC.value = 0;
		}

		public override void Unload() {
			base.Unload();
			trackedIndex = -1;
		}

		public override float SpawnChance(NPCSpawnInfo spawnInfo) => Main.hardMode
			? WantedPosterSystem.WhiteFang.TargetSpawnChance(spawnInfo, Alive) : 0f;

		public override int SpawnNPC(int tileX, int tileY) {
			if (Main.netMode == NetmodeID.MultiplayerClient || !Main.hardMode || !WantedPosterSystem.WhiteFang.Active || Alive
				|| SpawnBudgetSystem.FreeNPCSlots < SafeSpawn.NPCReserve + 2) {
				return Main.maxNPCs;
			}
			bool inRuins = FundamentalRuinsSystem.ContainsTile(new Point(tileX, tileY));
			if (!TryFindSpawnGround(tileX, tileY, inRuins, out Point floor)
				|| (!TryFindEscort(floor, EscortOffset, inRuins, out Vector2 escort) && !TryFindEscort(floor, -EscortOffset, inRuins, out escort))
				|| !SafeSpawn.TryNewNPC(Terraria.Entity.GetSource_NaturalSpawn(), floor.X, floor.Y, Type, out NPC target)) {
				return Main.maxNPCs;
			}
			if (!SafeSpawn.TryNewNPC(new EliteEscortSource(target), (int)escort.X, (int)escort.Y, ModContent.NPCType<NagaMage>(), out _)) {
				target.active = false;
				if (Main.netMode == NetmodeID.Server) {
					NetMessage.SendData(MessageID.SyncNPC, number: target.whoAmI);
				}
				return Main.maxNPCs;
			}
			trackedIndex = target.whoAmI;
			EliteNPC.TryMakeInfernal(target);
			return target.whoAmI;
		}

		private static bool TryFindEscort(Point floor, int offset, bool inRuins, out Vector2 escort) =>
			SpawnSpots.TryFindClear(new Vector2(floor.X + offset, floor.Y), Width, Height, 2, out escort)
			&& FundamentalRuinsSystem.Contains(escort - new Vector2(0f, 1f)) == inRuins;

		public override void OnKill() {
			if (WantedPosterSystem.WhiteFang.Active) {
				WantedPosterSystem.WhiteFang.Complete();
			}
		}
	}
}
