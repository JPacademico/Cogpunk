using System;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.MechArmy.Armor
{
	/// <summary>
	/// Jaeger armor effects that need per-player state:
	/// <para>The wearer's client calculates the ram and uses <see cref="Player.StrikeNPCDirect"/> to apply and sync it.</para>
	/// </summary>
	public sealed class JaegerArmorPlayer : ModPlayer
	{
		public const int RamDamage = 70;
		public const float RamKnockback = 7f;
		public const int RamCooldown = 30;

		public bool Ram;
		public float ContactDamageTaken = 1f;

		private uint[] lastRam;

		public override void Initialize() {
			lastRam = new uint[Main.maxNPCs];
		}

		public override void ResetEffects() {
			Ram = false;
			ContactDamageTaken = 1f;
		}

		public override void ModifyHitByNPC(NPC npc, ref Player.HurtModifiers modifiers) {
			if (ContactDamageTaken != 1f) {
				modifiers.FinalDamage *= MathHelper.Max(0f, ContactDamageTaken);
			}
		}

		public override void PostUpdate() {
			if (!Ram || Player.whoAmI != Main.myPlayer || Player.dead || lastRam == null) {
				return;
			}
			Rectangle body = Player.Hitbox;
			uint now = Main.GameUpdateCount;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.whoAmI >= lastRam.Length || !CanRam(npc) || !body.Intersects(npc.Hitbox)) {
					continue;
				}
				if (lastRam[npc.whoAmI] != 0 && now - lastRam[npc.whoAmI] < RamCooldown) {
					continue;
				}
				lastRam[npc.whoAmI] = now == 0 ? 1u : now;
				int damage = (int)Player.GetTotalDamage(DamageClass.Melee).ApplyTo(RamDamage);
				float knockback = Player.GetTotalKnockback(DamageClass.Melee).ApplyTo(RamKnockback);
				int criticalChance = (int)MathF.Ceiling(Player.GetTotalCritChance(DamageClass.Melee));
				bool crit = Main.rand.Next(100) < criticalChance;
				int direction = npc.Center.X >= Player.Center.X ? 1 : -1;
				Strike(npc, damage, knockback, direction, crit, criticalChance);
				if (!Main.dedServ) {
					SoundEngine.PlaySound(SoundID.Item52 with { Pitch = -0.5f, Volume = 0.7f }, npc.Center);
					for (int i = 0; i < 5; i++) {
						SafeSpawn.TryNewDust(Vector2.Lerp(Player.Center, npc.Center, 0.5f) - new Vector2(6f), 12, 12, DustID.Iron, out _);
					}
				}
			}
		}

		private void Strike(NPC npc, int damage, float knockback, int direction, bool crit, int criticalChance) {
			if (!PlayerLoader.CanHitNPC(Player, npc)) {
				return;
			}
			// Mirrors ApplyDamageToNPC so the overflow modifier runs before the engine finalizes the hit.
			NPC.HitModifiers modifiers = npc.GetIncomingStrikeModifiers(DamageClass.Melee, direction);
			PlayerLoader.ModifyHitNPC(Player, npc, ref modifiers);
			Player.ApplyBannerOffenseBuff(npc, ref modifiers);
			modifiers.ArmorPenetration += Player.GetTotalArmorPenetration(DamageClass.Melee);
			Hypercritical.ModifyHit(npc, criticalChance, 0, ref modifiers);
			Player.StrikeNPCDirect(npc, modifiers.ToHitInfo(damage, crit, knockback, luck: Player.luck));
		}

		private bool CanRam(NPC npc) {
			return !npc.friendly && !npc.townNPC && !npc.dontTakeDamage && npc.lifeMax > 5 && !NPCID.Sets.CountsAsCritter[npc.type]
				&& Player.CanNPCBeHitByPlayerOrPlayerProjectile(npc);
		}
	}
}
