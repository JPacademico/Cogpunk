using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Summons
{
	/// <summary>
	/// A Builder's summons are mechanist summons (0.41.0; user, 2026-12-15: "the player summons deal mechanist damage instead of summon
	/// damage" ... "mechanist summons should consume 1 steam every attack and stop attacking when overheated"):
	/// <list type="bullet">
	/// <item><b>Damage class.</b> Minions, sentries, their shots (vanilla's <c>MinionShot</c>/<c>SentryShot</c> sets, or anything
	/// they spawn) that deal summon damage are switched to <see cref="MechanistDamage"/> as they spawn and on every update (minions
	/// out before the node). Vanilla rebuilds a minion's damage every tick from its own class (decompiled <c>Projectile.Update</c>:
	/// <c>GetTotalDamage(DamageType).ApplyTo(originalDamage)</c>, crit likewise), so Mechanist bonuses and crits now count and summon
	/// bonuses don't. Whips stay summon weapons.</item>
	/// <item><b>Steam.</b> An attack is a damaging shot a minion or sentry fires (paid as it spawns; one the tank can't pay is put out
	/// on its first update, after vanilla has sent it) or a strike of its own body (paid on the hit, one payment per
	/// <see cref="ContactAttackTicks"/>, so a strike through a crowd is one attack; the Stardust Dragon's body pays through its
	/// head). <see cref="SteamPlayer.SummonAttackSteam"/> each, from the tank only (<see cref="SteamPlayer.TrySpendSummonAttack"/>).
	/// Judged on the owner's client, where vanilla spawns its projectiles and works out their hits.</item>
	/// <item><b>Overheated</b> (<see cref="BuilderPlayer.SummonsHeld"/>): minions and sentries seize up, their AI skipped on every
	/// side (synced: the owner's buff), standing where they are, kept alive (a minion's AI keeps its own <c>timeLeft</c> at 2), unable
	/// to hit, venting steam, until the tank is full again. Shots already flying land.</item>
	/// </list>
	/// A summon's shot that isn't summon damage and isn't flagged by vanilla gets no instance here and keeps its own class.
	/// </summary>
	public sealed class MechanistSummons : GlobalProjectile
	{
		public const int ContactAttackTicks = 20;        // my call: a body's strikes within a third of a second are one attack
		public const int HeldPuffChance = 14;            // a frozen summon vents a puff every ~14 updates

		private static DamageClass mechanist;

		private bool fromSummon;                         // spawned by a summon: one of its attacks, never a weapon's
		private bool dud;                                // a shot the tank couldn't pay (the owner's client)
		private uint nextContactPay;                     // the owner's client: the first tick another body strike pays
		internal uint spawnTick;                         // the owner's client: oldest first in the exact slot trim

		public override bool InstancePerEntity => true;

		public override void SetStaticDefaults() {
			mechanist = ModContent.GetInstance<MechanistDamage>();
		}

		public override void Unload() {
			mechanist = null;
		}

		public override bool AppliesToEntity(Projectile entity, bool lateInstantiation) {
			if (!lateInstantiation || IsWhip(entity.type)) {
				return false;
			}
			return entity.minion || entity.sentry || InSet(ProjectileID.Sets.MinionShot, entity.type) || InSet(ProjectileID.Sets.SentryShot, entity.type)
				|| (entity.DamageType != null && entity.DamageType.CountsAsClass(DamageClass.Summon));
		}

		/// <summary>A summon's attack: a minion, a sentry, a shot vanilla flags as theirs, or anything a summon (or its shot) spawned.</summary>
		public static bool IsSummonAttack(Projectile p) {
			if (p.minion || p.sentry || InSet(ProjectileID.Sets.MinionShot, p.type) || InSet(ProjectileID.Sets.SentryShot, p.type)) {
				return true;
			}
			return p.TryGetGlobalProjectile(out MechanistSummons g) && g.fromSummon;
		}

		private static bool InSet(bool[] set, int type) => type > ProjectileID.None && type < set.Length && set[type];

		private static bool IsWhip(int type) => InSet(ProjectileID.Sets.IsAWhip, type);

		/// <summary>The owner's <see cref="BuilderPlayer"/>, or null for a projectile with no player owner.</summary>
		private static BuilderPlayer OwnerOf(Projectile p) {
			return p.owner >= 0 && p.owner < Main.maxPlayers ? Main.player[p.owner].GetModPlayer<BuilderPlayer>() : null;
		}

		public override void OnSpawn(Projectile projectile, IEntitySource source) {
			spawnTick = Main.GameUpdateCount;
			// the parent is not tested for active: a projectile spawned from a dying one's OnKill is mid-Kill
			if (source is EntitySource_Parent { Entity: Projectile parent } && parent.owner == projectile.owner && IsSummonAttack(parent)) {
				fromSummon = true;
				if ((parent.minion || parent.sentry) && projectile.friendly && projectile.damage > 0 && projectile.owner == Main.myPlayer) {
					BuilderPlayer owner = OwnerOf(projectile);
					if (owner != null && owner.Builder && !owner.Player.GetModPlayer<SteamPlayer>().TrySpendSummonAttack()) {
						dud = true;                              // can't be put out here: vanilla sends the spawn after this hook
					}
				}
			}
			Convert(projectile, OwnerOf(projectile));
		}

		/// <summary>A Builder's summon attack dealing summon damage is switched to Mechanist damage.</summary>
		private static void Convert(Projectile p, BuilderPlayer owner) {
			if (owner == null || !owner.Builder || mechanist == null || p.DamageType == mechanist || p.DamageType == null
				|| !p.DamageType.CountsAsClass(DamageClass.Summon) || !IsSummonAttack(p)) {
				return;
			}
			p.DamageType = mechanist;
		}

		public override bool PreAI(Projectile projectile) {
			if (dud) {
				if (projectile.owner == Main.myPlayer) {
					projectile.Kill();                           // the kill reaches the others (vanilla's message 29)
				}
				return false;
			}
			BuilderPlayer owner = OwnerOf(projectile);
			if (owner == null || !owner.Builder) {
				return true;
			}
			Convert(projectile, owner);
			if (owner.SummonsHeld && (projectile.minion || projectile.sentry)) {
				Hold(projectile);
				return false;
			}
			return true;
		}

		/// <summary>Seized: no AI, no drift; a minion kept alive the way its own AI does; steam venting on clients.</summary>
		private static void Hold(Projectile p) {
			p.velocity = Vector2.Zero;
			if (p.minion && p.timeLeft < 2) {
				p.timeLeft = 2;
			}
			if (Main.dedServ || !Main.rand.NextBool(HeldPuffChance) || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			if (SafeSpawn.TryNewDust(p.position, p.width, p.height, DustID.Smoke, out Dust d, 0f, -1.2f, 100, new Color(238, 241, 243), 1.1f)) {
				d.velocity = new Vector2(Main.rand.NextFloat(-0.5f, 0.5f), -1.2f - Main.rand.NextFloat(0.6f));
				d.noGravity = true;
			}
		}

		public override bool? CanHitNPC(Projectile projectile, NPC target) {
			if (!projectile.minion && !projectile.sentry) {
				return null;
			}
			BuilderPlayer owner = OwnerOf(projectile);
			if (owner == null || !owner.Builder) {
				return null;
			}
			if (owner.SummonsHeld) {
				return false;
			}
			if (projectile.owner == Main.myPlayer && PaysForStrikes(projectile.type) && Main.GameUpdateCount >= nextContactPay
				&& !owner.Player.GetModPlayer<SteamPlayer>().CanPaySummonAttack()) {
				return false;                                    // its next strike is an attack the tank can't pay
			}
			return null;
		}

		public override void OnHitNPC(Projectile projectile, NPC target, NPC.HitInfo hit, int damageDone) {
			if (projectile.owner != Main.myPlayer || (!projectile.minion && !projectile.sentry) || !PaysForStrikes(projectile.type)
				|| Main.GameUpdateCount < nextContactPay) {
				return;
			}
			BuilderPlayer owner = OwnerOf(projectile);
			if (owner != null && owner.Builder) {
				owner.Player.GetModPlayer<SteamPlayer>().TrySpendSummonAttack();
				nextContactPay = Main.GameUpdateCount + ContactAttackTicks;
			}
		}

		/// <summary>The Stardust Dragon's body and tail strike for free: its head pays for the dragon.</summary>
		private static bool PaysForStrikes(int type) {
			return type is not (ProjectileID.StardustDragon2 or ProjectileID.StardustDragon3 or ProjectileID.StardustDragon4);
		}
	}
}
