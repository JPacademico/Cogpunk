using System;
using Cogpunk.Content.Research;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Desert.Weapons
{
	/// <summary>
	/// The <see cref="CactiWhip"/>'s lash (<see cref="LashProjectile"/>): a ribbed vine with thorns to both sides and a flower at its end. Every enemy it hits is tagged (<see cref="CactiWhipDebuff"/>, the minions' target
	/// too) and keeps <see cref="Spikes"/> of its spikes (<see cref="WhipNeedle"/>, 0.97.0, user: "cactus and quimera whip should stick 2 spikes on the enemy (like the cak-ti spike mechanic) per hit instead of launching
	/// spikes"). Each further enemy takes <see cref="MultihitFactor"/> of the last one's damage.
	/// </summary>
	public class CactiWhipProjectile : LashProjectile
	{
		public const float RangeMultiplier = 1f, MultihitFactor = 0.9f;
		public const int Spikes = 2;

		private ref float SpikedEnemies => ref Projectile.localAI[0];   // the owner's count this lash

		protected override float Range => RangeMultiplier;
		protected override Color Sheen => new(150, 224, 84);
		protected override float GripLong => 14f;
		protected override float TipLong => 18f;
		protected override int SparkDust => DustID.JunglePlants;

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			Player owner = Main.player[Projectile.owner];
			target.AddBuff(ModContent.BuffType<CactiWhipDebuff>(), CactiWhipDebuff.TagTicks);
			owner.MinionAttackTargetNPC = target.whoAmI;
			WhipNeedle.Stick(Projectile, target, HitEffects.Times(Projectile, target, Spikes), hit.HitDirection, ref SpikedEnemies);   // a doubled hit sticks them twice (0.40.0)
			Projectile.damage = (int)(Projectile.damage * MultihitFactor);
		}
	}

	/// <summary>
	/// A spike a cactus whip leaves in whom it strikes (the Cacti Whip's and the Chimera Whip's): the Cak-ti's needle and rules (<see cref="StickingNeedle"/>). It rides the enemy; <see cref="BurstCount"/> of one owner's in the
	/// same enemy burst, for <see cref="BurstDamageMultiplier"/> times a spike's damage, and fly off in every direction. A spike does <see cref="Percent"/>% of the lash's damage. The cactus research counts for them as well.
	/// <para>One left alone works loose after <see cref="HoldTicks"/> ticks: a lash goes through a crowd, and they would pile up.</para>
	/// </summary>
	public class WhipNeedle : StickingNeedle
	{
		public const int BurstCount = CaktiSpike.BurstCount, BurstDamageMultiplier = CaktiSpike.BurstDamageMultiplier, Percent = 15, HoldTicks = 10 * 60, MostEnemies = 8;

		public override string Texture => CaktiSpike.NeedleTexture;

		protected override int NeedlesToBurst => BurstCount;
		protected override double BurstMultiplier => BurstDamageMultiplier * CactusResearch.BurstBonus(Projectile);
		protected override bool HoldsOn => false;

		public override void SetDefaults() {
			Projectile.width = Projectile.height = 8;
			Projectile.friendly = true;
			Projectile.DamageType = DamageClass.SummonMeleeSpeed;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.timeLeft = HoldTicks;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;
		}

		/// <summary>A lash's owner: it has struck <paramref name="target"/>, one of the first <see cref="MostEnemies"/> this time (<paramref name="struck"/>).</summary>
		internal static void Stick(Projectile lash, NPC target, int count, int hitDirection, ref float struck) {
			if (lash.owner != Main.myPlayer || struck >= MostEnemies) {
				return;
			}
			struck++;
			Plant(lash, target, ModContent.ProjectileType<WhipNeedle>(), Math.Max(1, (int)MathF.Round(lash.damage * Percent / 100f)), count, Main.player[lash.owner].Center, hitDirection);
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item17 with { Pitch = 0.3f, Volume = 0.5f, MaxInstances = 4 }, target.Center);
			for (int i = 0; i < 4 && CogpunkClientConfig.RollEffect(); i++) {
				if (SafeSpawn.TryNewDust(target.Center - new Vector2(6f), 12, 12, DustID.JunglePlants, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(3f, 3f);
					d.scale = 0.8f;
				}
			}
		}
	}
}
