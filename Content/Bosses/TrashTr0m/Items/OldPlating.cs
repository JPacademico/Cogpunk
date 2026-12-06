using Cogpunk.Core.Combat;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.TrashTr0m.Items
{
	/// <summary>Trash-Tr0m's Expert trinket, guaranteed in his treasure bag.</summary>
	public sealed class OldPlating : CogpunkItem
	{
		public const int DamageReductionPercent = 10;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(DamageReductionPercent);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.width = 36;
			Item.height = 36;
			Item.accessory = true;
			Item.expert = true;
			Item.rare = ItemRarityID.Expert;
			Item.value = Item.sellPrice(gold: 2);
		}

		public override void UpdateAccessory(Player player, bool hideVisual) {
			player.GetModPlayer<OldPlatingPlayer>().Equipped = true;
		}
	}

	public sealed class OldPlatingPlayer : ModPlayer
	{
		internal bool Equipped;

		public override void ResetEffects() => Equipped = false;

		public override void ModifyHurt(ref Player.HurtModifiers modifiers) {
			if (!Equipped || Player.whoAmI != Main.myPlayer) {
				return;
			}
			if (Player.GetModPlayer<TrashTr0mPlayer>().IsSpitFall(modifiers.DamageSource)
				|| IsMechanicalAttack(modifiers.DamageSource)) {
				modifiers.FinalDamage *= 1f - OldPlating.DamageReductionPercent / 100f;
			}
		}

		private static bool IsMechanicalAttack(PlayerDeathReason source) {
			if (source == null) {
				return false;
			}
			if (source.SourceProjectileLocalIndex >= 0) {
				return FindHostileProjectile(source) is Projectile projectile && MechanicalProjectileSource.IsMechanicalAttack(projectile);
			}
			int npcIndex = source.SourceNPCIndex;
			return (uint)npcIndex < Main.maxNPCs && Main.npc[npcIndex] is { active: true, friendly: false } npc
				&& CogpunkSets.IsMechanical(npc);
		}

		private static Projectile FindHostileProjectile(PlayerDeathReason source) {
			// A hostile projectile can still carry any owner slot, including the server's. Use the local projectile ID
			// from this client's hurt calculation, since TryGetCausingEntity can substitute the owner for the projectile.
			int index = source.SourceProjectileLocalIndex;
			return (uint)index < Main.maxProjectiles && Main.projectile[index] is { active: true, hostile: true } projectile
				&& projectile.type == source.SourceProjectileType ? projectile : null;
		}
	}
}
