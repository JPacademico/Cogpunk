using System;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Combat
{
	/// <summary>Holy hits use source damage directly, including against super armor and damage reduction.</summary>
	public sealed class HolyDamageClass : DamageClass
	{
		public override StatInheritanceData GetModifierInheritance(DamageClass damageClass) => StatInheritanceData.None;

		public override bool GetEffectInheritance(DamageClass damageClass) => false;

		public override bool UseStandardCritCalcs => false;

		/// <summary>A fixed holy strike on the attacking client. Unlike a projectile hit, it runs no on-contact hooks.</summary>
		internal static void Strike(NPC target, int damage, int direction) {
			if (damage <= 0 || !target.active || target.life <= 0 || target.dontTakeDamage || target.immortal) {
				return;
			}
			NPC.HitInfo hit = new() {
				Damage = damage,
				SourceDamage = damage,
				DamageType = ModContent.GetInstance<HolyDamageClass>(),
				HitDirection = direction,
			};
			target.StrikeNPC(hit);
			if (Main.netMode != NetmodeID.SinglePlayer) {
				NetMessage.SendStrikeNPC(target, in hit);
			}
		}
	}

	/// <summary>Finalizes ordinary Holy projectiles and other Holy attacks that use the engine's hit calculation.</summary>
	internal sealed class HolyIncomingHits : GlobalNPC
	{
		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => lateInstantiation && !entity.friendly;

		public override void ModifyIncomingHit(NPC npc, ref NPC.HitModifiers modifiers) {
			if (modifiers.DamageType is HolyDamageClass) {
				modifiers.DisableCrit();
				modifiers.ModifyHitInfo += FinalizeHolyHit;
			}
		}

		private static void FinalizeHolyHit(ref NPC.HitInfo hit) {
			if (!hit.InstantKill) {
				hit.Damage = hit.SourceDamage;
				hit.Crit = false;
			}
		}
	}

	[Autoload(Side = ModSide.Client)]
	internal sealed class HolyCombatText : ModSystem
	{
		internal static readonly Color DamageColor = new(198, 189, 255);

		public override void Load() {
			try {
				On_NPC.StrikeNPC_HitInfo_bool_bool += DrawHolyDamage;
			}
			catch (Exception e) {
				SafeLog.Error("HolyDamage.CombatText", e);
			}
		}

		private static int DrawHolyDamage(On_NPC.orig_StrikeNPC_HitInfo_bool_bool orig, NPC npc, NPC.HitInfo hit,
			bool fromNet, bool noPlayerInteraction) {
			if (hit.DamageType is not HolyDamageClass || hit.HideCombatText || hit.InstantKill || npc.lifeMax <= 1 || npc.HideStrikeDamage) {
				return orig(npc, hit, fromNet, noPlayerInteraction);
			}

			Rectangle area = npc.Hitbox;
			hit.HideCombatText = true;
			int dealt = orig(npc, hit, fromNet, noPlayerInteraction);
			if (dealt > 0) {
				CombatText.NewText(area, DamageColor, hit.Damage, dramatic: false);
			}
			return dealt;
		}
	}
}
