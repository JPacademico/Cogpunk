using System;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.TarTyrant.Armor
{
	/// <summary>
	/// The Tyrant armor's set-bonus claw. Every <see cref="ClawInterval"/> ticks (4 s) a tar claw like Tar Tyrant's
	/// own (<see cref="TyrantClaw"/>, 5 tiles wide) erupts from the ground under the closest enemy within <see
	/// cref="ClawRange"/> that the wearer can see and that stands within <see cref="GroundReach"/> tiles of the
	/// ground (the claw comes out of it, so a bird high overhead is passed over for the next enemy). It deals <see
	/// cref="ClawDamage"/> base magic damage to every enemy in it, scaled by both magic and summon damage. It rolls magic
	/// crit. With no such enemy it waits, charged, and erupts as soon as one comes; taking the set off empties
	/// the charge.
	/// </summary>
	public sealed class TyrantArmorPlayer : ModPlayer
	{
		public const int ClawInterval = 240;
		public const int ClawDamage = 100;
		public const float ClawKnockback = 7f;
		public const float ClawRange = 40f * 16f;
		public const int GroundReach = 6;               // tiles between an enemy's feet and the ground under it, at most

		public bool ClawSet;
		private int clawTimer;

		public override void ResetEffects() {
			ClawSet = false;
		}

		public override void PostUpdate() {
			if (Player.whoAmI != Main.myPlayer) {
				return;
			}
			if (!ClawSet || Player.dead) {
				clawTimer = 0;
				return;
			}
			if (clawTimer < ClawInterval) {
				clawTimer++;
				return;
			}
			if (Player.CCed || !FindTarget(out Vector2 ground)) {
				return;                                     // charged: it waits for an enemy
			}
			// Magic already inherits generic damage, so combine only the summon-specific modifiers with it.
			StatModifier damageModifier = Player.GetTotalDamage(DamageClass.Magic).CombineWith(Player.GetDamage(DamageClass.Summon));
			int damage = (int)MathF.Round(damageModifier.ApplyTo(ClawDamage), MidpointRounding.AwayFromZero);
			float knockback = Player.GetTotalKnockback(DamageClass.Magic).ApplyTo(ClawKnockback);
			// a projectile parented to the player takes the player's crit for its class (decompiled Projectile.ApplyStatsFromSource)
			if (SafeSpawn.TryNewProjectile(Player.GetSource_FromThis("SetBonus_TyrantArmor"), ground - new Vector2(0f, TyrantClaw.HitboxHeight * 0.5f),
					Vector2.Zero, ModContent.ProjectileType<TyrantClaw>(), damage, knockback, out _, Player.whoAmI)) {
				clawTimer = 0;                              // a refused spawn (array nearly full) retries next tick
			}
		}

		/// <summary>The closest enemy in range and in sight with ground under it within <see cref="GroundReach"/> tiles; the
		/// ground point under its middle. The line and ground checks only run for enemies closer than the best so far.</summary>
		private bool FindTarget(out Vector2 ground) {
			ground = Vector2.Zero;
			float best = ClawRange * ClawRange;
			bool found = false;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (!npc.CanBeChasedBy()) {
					continue;
				}
				float distance = Vector2.DistanceSquared(Player.Center, npc.Center);
				if (distance >= best || !Collision.CanHitLine(Player.Center, 1, 1, npc.position, npc.width, npc.height)) {
					continue;
				}
				float y = TarTyrant.FindSurface(npc.Center.X, npc.Bottom.Y, 1, GroundReach, out _);
				if (y == float.MaxValue) {
					continue;
				}
				best = distance;
				ground = new Vector2(npc.Center.X, y);
				found = true;
			}
			return found;
		}
	}
}
