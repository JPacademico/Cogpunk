using System;
using Cogpunk.Content.Bosses.Mechactus.Form;
using Cogpunk.Content.Desert.Weapons;
using Cogpunk.Content.Gems;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Research
{
	public static class CactusResearch
	{
		public const float DamageMultiplier = 1.1f;
		public const float DefenseBonus = 0.1f;
		public const int ArmorPenetration = 5;
		public const int PoisonTicks = 2 * 60;

		public static void ApplyArmorDefense(Player player) {
			int defense = 0;
			for (int slot = 0; slot < 3; slot++) {
				Item item = player.armor[slot];
				if (item.type is ItemID.CactusHelmet or ItemID.CactusBreastplate or ItemID.CactusLeggings) {
					defense += item.defense;
				}
			}
			// Terraria displays and applies whole defense points. Round once for all worn cactus pieces.
			player.statDefense += (int)MathF.Ceiling(defense * DefenseBonus);
		}

		internal static ResearchPlayer OwnerResearch(Projectile projectile) {
			int owner = projectile.owner;
			return (uint)owner < Main.maxPlayers && Main.player[owner] is { active: true } player
				? player.GetModPlayer<ResearchPlayer>() : null;
		}

		/// <summary>Cactus Handling's share of a needle burst: the burst strikes the enemy directly, not through the projectile's
		/// own hit, so <see cref="CactusResearchProjectile"/> never sees it.</summary>
		internal static double BurstBonus(Projectile needle) =>
			OwnerResearch(needle)?.Has(ResearchNodes.CactusHandling) == true ? DamageMultiplier : 1d;
	}

	/// <summary>Applies cactus research to player projectiles. The sticking needles handle their own embedding and piercing.</summary>
	public sealed class CactusResearchProjectile : GlobalProjectile
	{
		public override bool AppliesToEntity(Projectile entity, bool lateInstantiation) => lateInstantiation
			&& entity.friendly && !entity.hostile
			&& entity.ModProjectile is CaktiSpike or MechactusCoreSpike or MechactusCoreRail or MechactusCoreNuke or WhipNeedle;

		public override void OnSpawn(Projectile projectile, IEntitySource source) {
			if (projectile.owner == Main.myPlayer && projectile.penetrate > 0 && projectile.penetrate < int.MaxValue
				&& CactusResearch.OwnerResearch(projectile)?.Has(ResearchNodes.PenetratingThorns) == true) {
				projectile.maxPenetrate = ++projectile.penetrate;
			}
		}

		public override void ModifyHitNPC(Projectile projectile, NPC target, ref NPC.HitModifiers modifiers) {
			ResearchPlayer research = CactusResearch.OwnerResearch(projectile);
			if (research == null) {
				return;
			}
			if (research.Has(ResearchNodes.CactusHandling)) {
				modifiers.SourceDamage *= CactusResearch.DamageMultiplier;
			}
			if (research.Has(ResearchNodes.PenetratingThorns)) {
				modifiers.ArmorPenetration += CactusResearch.ArmorPenetration;
			}
		}

		public override void OnHitNPC(Projectile projectile, NPC target, NPC.HitInfo hit, int damageDone) {
			if (projectile.owner != Main.myPlayer || damageDone <= 0
				|| projectile.ModProjectile is not (CaktiSpike or MechactusCoreSpike or MechactusCoreRail or WhipNeedle)) {
				return;
			}
			ResearchPlayer research = CactusResearch.OwnerResearch(projectile);
			if (research?.Has(ResearchNodes.ToxicSpikes) == true) {
				target.AddBuff(BuffID.Poisoned, CactusResearch.PoisonTicks);
			}
			if (research?.Has(ResearchNodes.JadeInfusedThorns) == true) {
				JadeCurseNPC.HalfHit(target, fromThorns: true);
			}
		}
	}
}
