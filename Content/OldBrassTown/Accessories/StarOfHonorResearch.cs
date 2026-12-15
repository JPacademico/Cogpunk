using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;
using Cogpunk.Content.Junkyard.Weapons;
using Cogpunk.Content.Mechanist;
using Cogpunk.Content.Research;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Mono.Cecil.Cil;
using MonoMod.Cil;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.OldBrassTown.Accessories
{
	internal readonly record struct HonorContact(
		Projectile Shot, NPC Target, Projectile Star, Vector2 At, bool BlindSpot, bool Restore, bool BadCop,
		bool ShiningStar, bool Platinum, int Procs);

	/// <summary>Resolves one eligible mark per projectile hit on the shooter's client.</summary>
	public sealed class StarOfHonorWeakSpot : GlobalNPC
	{
		internal const float ArmorBypass = 0.25f;
		internal const int Recovery = 3;
		internal const int PlatinumInterval = 3;

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) =>
			lateInstantiation && !entity.friendly && !entity.townNPC;

		internal static StarOfHonorPlayer LocalShooter(Projectile shot) {
			if (shot.owner != Main.myPlayer || (uint)shot.owner >= Main.maxPlayers || !shot.friendly || shot.hostile
				|| shot.ModProjectile is StarOfHonorStar || shot.DamageType is HolyDamageClass) {
				return null;
			}
			Player shooter = Main.player[shot.owner];
			return shooter.active && !shooter.dead ? shooter.GetModPlayer<StarOfHonorPlayer>() : null;
		}

		public override void ModifyHitByProjectile(NPC npc, Projectile projectile, ref NPC.HitModifiers modifiers) {
			StarOfHonorPlayer shooter = LocalShooter(projectile);
			if (shooter == null) {
				return;
			}
			shooter.PendingContact = default;
			if (!TryFindMark(shooter.Player, npc, projectile.Center, projectile.Hitbox, false, out Projectile star, out Vector2 at)) {
				return;
			}

			ResearchPlayer research = Main.player[star.owner].GetModPlayer<ResearchPlayer>();
			bool platinum = research.Has(ResearchNodes.StarPlatinum);
			int procs = platinum && shooter.PlatinumHits == PlatinumInterval - 1 ? 2 : 1;
			bool blindSpot = research.Has(ResearchNodes.BlindSpot);
			modifiers.FinalDamage *= 1f + StarOfHonor.WeakSpotBonus * procs;
			HitEffects.Arm(projectile, npc, procs);              // Star Platinum: the doubled hit applies every on-hit effect twice (0.44.0: not its debuffs)
			if (blindSpot) {
				modifiers.ScalingArmorPenetration += ArmorBypass * procs;
			}
			shooter.PendingContact = new HonorContact(projectile, npc, star, at, blindSpot, research.Has(ResearchNodes.ThatHitTheSpot),
				research.Has(ResearchNodes.BadCop), research.Has(ResearchNodes.ShiningStar), platinum, procs);
		}

		public override void OnHitByProjectile(NPC npc, Projectile projectile, NPC.HitInfo hit, int damageDone) {
			StarOfHonorPlayer shooter = LocalShooter(projectile);
			if (shooter == null || shooter.PendingContact.Shot != projectile || shooter.PendingContact.Target != npc) {
				return;
			}
			HonorContact contact = shooter.PendingContact;
			shooter.PendingContact = default;
			if (damageDone <= 0) {
				return;
			}
			StarOfHonorStar.OnWeakSpotHit(contact.Star, contact.At);
			if (contact.Platinum) {
				shooter.PlatinumHits = (shooter.PlatinumHits + 1) % PlatinumInterval;
			}
			int procs = contact.BadCop && hit.Crit ? contact.Procs * 2 : contact.Procs;
			Player player = shooter.Player;
			if (contact.Restore) {
				int life = Math.Min(Recovery * procs, player.statLifeMax2 - player.statLife);
				if (life > 0) {
					player.Heal(life);
				}
				int mana = Math.Min(Recovery * procs, player.statManaMax2 - player.statMana);
				if (mana > 0) {
					player.statMana += mana;
					player.ManaEffect(mana);
				}
			}
			// Scripted boss deaths leave life at 1 on the client until the server starts the final animation.
			bool killed = !npc.active || npc.life <= 0 || npc.life == 1 && npc.dontTakeDamage && npc.ModNPC is BossNPC;
			if (contact.ShiningStar && killed) {
				Honored.Grant(player);
				ShiningStarBurst.Spawn(player, npc, (int)Math.Min(int.MaxValue, (long)damageDone * procs));
			}
		}

		internal static bool TryGetHomingWeakSpot(Player shooter, NPC target, Vector2 from, out Vector2 center) =>
			TryFindMark(shooter, target, from, default, true, out _, out center);

		/// <summary>Whether a mark <paramref name="shooter"/>'s homing shots may seek is lodged anywhere (the rules of <see
		/// cref="FindOwnedMark"/> without a target: active players x their three stars, no allocation).</summary>
		internal static bool AnyHomingMark(Player shooter) {
			foreach (Player owner in Main.ActivePlayers) {
				if (owner.dead || owner != shooter && !AreAllies(owner, shooter)) {
					continue;
				}
				StarOfHonorPlayer wearer = owner.GetModPlayer<StarOfHonorPlayer>();
				if (owner == shooter && !wearer.Worn) {
					continue;
				}
				ResearchPlayer research = owner.GetModPlayer<ResearchPlayer>();
				if (!research.Has(ResearchNodes.StarPlatinum) || owner != shooter && !research.Has(ResearchNodes.SharedHonor)) {
					continue;
				}
				for (int slot = 0; slot < StarOfHonorPlayer.MaxStars; slot++) {
					if (wearer.FindStar(slot)?.IsLodged == true) {
						return true;
					}
				}
			}
			return false;
		}

		private static bool TryFindMark(Player shooter, NPC npc, Vector2 from, Rectangle box, bool homing,
			out Projectile star, out Vector2 at) {
			if (FindOwnedMark(shooter, shooter, npc, from, box, homing, out star, out at)) {
				return true;
			}
			foreach (Player ally in Main.ActivePlayers) {
				if (ally != shooter && FindOwnedMark(ally, shooter, npc, from, box, homing, out star, out at)) {
					return true;
				}
			}
			star = null;
			at = default;
			return false;
		}

		private static bool FindOwnedMark(Player owner, Player shooter, NPC npc, Vector2 from, Rectangle box, bool homing,
			out Projectile star, out Vector2 at) {
			star = null;
			at = default;
			if (!owner.active || owner.dead || owner != shooter && !AreAllies(owner, shooter)) {
				return false;
			}
			StarOfHonorPlayer wearer = owner.GetModPlayer<StarOfHonorPlayer>();
			if (owner == shooter && !wearer.Worn) {
				return false;
			}
			float best = homing ? float.PositiveInfinity : StarOfHonor.WeakSpotRadius * StarOfHonor.WeakSpotRadius;
			for (int slot = 0; slot < StarOfHonorPlayer.MaxStars; slot++) {
				StarOfHonorStar candidate = wearer.FindStar(slot);
				if (candidate == null || !candidate.IsLodgedIn(npc)) {
					continue;
				}
				Vector2 center = candidate.Projectile.Center;
				Vector2 point = homing ? from : Vector2.Clamp(center, box.TopLeft(), box.BottomRight());
				float distance = Vector2.DistanceSquared(point, center);
				if (distance <= best && (star == null || distance < best)) {
					best = distance;
					star = candidate.Projectile;
					at = homing ? center : point;
				}
			}
			if (star != null) {
				ResearchPlayer research = owner.GetModPlayer<ResearchPlayer>();
				if ((owner == shooter || research.Has(ResearchNodes.SharedHonor))
					&& (!homing || research.Has(ResearchNodes.StarPlatinum))) {
					return true;
				}
				star = null;
			}
			return false;
		}

		private static bool AreAllies(Player owner, Player shooter) =>
			owner.team == shooter.team && (owner.team != 0 || !owner.hostile && !shooter.hostile);
	}

	/// <summary>Applies Bad Cop's additional damage and armor bypass after Terraria determines whether the hit crits.</summary>
	internal sealed class HonorHitCalculation : ModSystem
	{
		private delegate NPC.HitInfo ResolveHit(ref NPC.HitModifiers modifiers, float baseDamage, bool crit,
			float knockback, bool variation, float luck, Projectile projectile);

		public override void Load() {
			try {
				IL_Projectile.Damage += PatchHitCalculation;
			}
			catch (Exception e) {
				SafeLog.Error("StarOfHonor.BadCop.HitCalculation", e);
			}
		}

		private static void PatchHitCalculation(ILContext il) {
			var cursor = new ILCursor(il);
			if (!cursor.TryGotoNext(MoveType.AfterLabel, i => i.MatchCall<NPC.HitModifiers>(nameof(NPC.HitModifiers.ToHitInfo)))) {
				SafeLog.Warn("StarOfHonor.BadCop.HitCalculation", "Could not find the projectile hit calculation for Bad Cop.");
				return;
			}
			cursor.Emit(OpCodes.Ldarg_0);
			cursor.EmitDelegate<ResolveHit>(Resolve);
			cursor.Remove();                          // the original ToHitInfo call runs inside Resolve
		}

		// HitModifiers resolves this nullable override before applying either crit or non-crit modifiers.
		[UnsafeAccessor(UnsafeAccessorKind.Field, Name = "_critOverride")]
		private static extern ref bool? CritOverride(ref NPC.HitModifiers modifiers);

		private static NPC.HitInfo Resolve(ref NPC.HitModifiers modifiers, float baseDamage, bool crit,
			float knockback, bool variation, float luck, Projectile projectile) {
			StarOfHonorPlayer shooter = StarOfHonorWeakSpot.LocalShooter(projectile);
			if (shooter != null) {
				HonorContact contact = shooter.PendingContact;
				if (contact.Shot == projectile && contact.BadCop && (CritOverride(ref modifiers) ?? crit)) {
					float bonus = StarOfHonor.WeakSpotBonus * contact.Procs;
					modifiers.FinalDamage *= (1f + 2f * bonus) / (1f + bonus);
					if (contact.BlindSpot) {
						modifiers.ScalingArmorPenetration += StarOfHonorWeakSpot.ArmorBypass * contact.Procs;
					}
				}
			}
			return modifiers.ToHitInfo(baseDamage, crit, knockback, variation, luck);
		}
	}

	/// <summary>Shining Star's protection. Combat debuffs are cleared while resource and ability timers keep counting down.</summary>
	public sealed class Honored : CogpunkBuff
	{
		public const int Duration = 5 * 60;
		public const float DamageResistance = 0.10f;
		private static bool[] protectedEffects = Array.Empty<bool>();
		private static int[] debuffs = Array.Empty<int>();

		public override string Texture => "Cogpunk/Content/OldBrassTown/Accessories/StarOfHonor";

		public override void SetStaticDefaults() => Main.buffNoSave[Type] = true;

		public override void Update(Player player, ref int buffIndex) {
			player.endurance += DamageResistance;
			GrantImmunity(player);
		}

		internal static void Grant(Player player) {
			for (int slot = Player.MaxBuffs - 1; slot >= 0; slot--) {
				int type = player.buffType[slot];
				if ((uint)type < protectedEffects.Length && protectedEffects[type]) {
					player.DelBuff(slot);
				}
			}
			GrantImmunity(player);
			player.AddBuff(ModContent.BuffType<Honored>(), Duration);
		}

		private static void GrantImmunity(Player player) {
			foreach (int type in debuffs) {
				player.buffImmune[type] = true;
			}
		}

		internal static void LoadDebuffs() {
			var types = new List<int>();
			protectedEffects = new bool[BuffLoader.BuffCount];
			for (int type = 1; type < protectedEffects.Length; type++) {
				if (!Main.debuff[type] || Main.persistentBuff[type]
					|| type is BuffID.PotionSickness or BuffID.ManaSickness or BuffID.ChaosState
					|| type == ModContent.BuffType<Overheat>() || type == ModContent.BuffType<WrenchParryCooldown>()
					|| type == ModContent.BuffType<RedClothCooldown>()) {
					continue;
				}
				protectedEffects[type] = true;
				types.Add(type);
			}
			debuffs = types.ToArray();
		}

		internal static void UnloadDebuffs() {
			protectedEffects = Array.Empty<bool>();
			debuffs = Array.Empty<int>();
		}
	}

	internal sealed class HonorBuffSystem : ModSystem
	{
		public override void PostSetupContent() => Honored.LoadDebuffs();

		public override void Unload() => Honored.UnloadDebuffs();
	}
}
