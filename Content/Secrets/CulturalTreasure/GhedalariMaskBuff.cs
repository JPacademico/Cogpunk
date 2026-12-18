using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.CulturalTreasure
{
	public sealed class GhedalariMaskBuff : CogpunkBuff
	{
		public override void SetStaticDefaults() {
			Main.buffNoTimeDisplay[Type] = true;
			Main.vanityPet[Type] = true;
		}

		public override void Update(Player player, ref int buffIndex) {
			bool isOwner = player.whoAmI == Main.myPlayer;
			// The owner's equipment is authoritative. Joining peers may receive buffs before the pet slot.
			if (isOwner && AncientGhedalarGoldBar.FindCarried(player, out _) == null) {
				player.DelBuff(buffIndex--);
				return;
			}
			player.buffTime[buffIndex] = 18000;
			int pet = ModContent.ProjectileType<GhedalariMaskPet>();
			if (isOwner && !player.dead && player.ownedProjectileCounts[pet] <= 0) {
				SafeSpawn.TryNewProjectile(player.GetSource_Buff(buffIndex), player.Center, Vector2.Zero, pet, 0, 0f, out _, player.whoAmI);
			}
		}

	}
}
