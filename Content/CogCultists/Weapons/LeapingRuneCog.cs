using System;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.CogCultists.Weapons
{
	/// <summary>
	/// A small Enchanted Cog that springs out of one enemy and leaps at another (0.85.0; the coghead arrows', <see cref="RunespringCog"/>, and the whip's, <see cref="RunespringTagCog"/>): thrown
	/// to one side and up, it turns round in the air and comes down on whom it was meant for (<c>ai[0]</c>, whom it came out of <c>ai[1]</c>, both +1), and breaks on them. With nobody else near
	/// it goes up and falls back on the same one. If they are gone before it gets there it looks for the next.
	/// <para>Walls don't stop it: who it leaps at could be seen from where it started. It is no arrow and no minion, so its own hit never throws another.</para>
	/// </summary>
	public abstract class LeapingRuneCog : CogpunkProjectile
	{
		public const int LifeTicks = 100, OutTicks = 7, BackTicks = 17, MostAnOwner = 40;
		public const float LeapSpeed = 15f, LeapRange = 24f * 16f;

		private ref float Mark => ref Projectile.ai[0];
		private ref float Host => ref Projectile.ai[1];
		private ref float Age => ref Projectile.localAI[0];
		private bool Back => Mark == Host;

		protected abstract DamageClass Kind { get; }

		public override string Texture => "Cogpunk/Content/CogCultists/Weapons/RuneCogSmall";

		public override void SetStaticDefaults() {
			CogpunkSets.RustedCog[Type] = true;                             // 0.85.0 (user: "all of the cogs shoot by them should aply tetanus")
			ProjectileID.Sets.TrailCacheLength[Type] = 9;
			ProjectileID.Sets.TrailingMode[Type] = 0;
			ProjectileID.Sets.CultistIsResistantTo[Type] = true;            // it seeks
		}

		public override void SetDefaults() {
			Projectile.width = Projectile.height = 22;
			Projectile.friendly = true;
			Projectile.DamageType = Kind;
			Projectile.penetrate = 1;
			Projectile.usesLocalNPCImmunity = true;                         // the arrow it came with doesn't stand in its way
			Projectile.localNPCHitCooldown = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = LifeTicks;
			Projectile.aiStyle = -1;
		}

		/// <summary>The owner's client: a cog of <paramref name="type"/> out of <paramref name="from"/>, at the nearest other enemy that can be seen from there, or back at the same one. False: nobody
		/// to leap at, or too many in the air already.</summary>
		public static bool Leap(IEntitySource source, NPC from, int type, int damage, float knockback, int owner) {
			if (owner != Main.myPlayer || damage <= 0 || Main.player[owner].ownedProjectileCounts[type] >= MostAnOwner) {
				return false;
			}
			int next = RuneCogs.NearestOther(from, LeapRange);
			Vector2 way;
			if (next >= 0) {
				Vector2 to = (Main.npc[next].Center - from.Center).SafeNormalize(-Vector2.UnitY);
				float side = to.X >= 0f ? -1f : 1f;                          // over the top of the straight line, as a leap goes
				way = to.RotatedBy(side * Main.rand.NextFloat(0.45f, 0.95f)) * LeapSpeed * 0.75f;
			}
			else if (from.active && from.life > 0 && !from.friendly && !from.dontTakeDamage) {
				next = from.whoAmI;
				way = new Vector2(Main.rand.NextFloat(-4.5f, 4.5f), -Main.rand.NextFloat(8.5f, 10.5f));
			}
			else {
				return false;
			}
			return SafeSpawn.TryNewProjectile(source, from.Center, way, type, damage, knockback, out _, owner, next + 1, from.whoAmI + 1);
		}

		private NPC Aim {
			get {
				int k = (int)Mark - 1;
				NPC npc = k >= 0 && k < Main.maxNPCs ? Main.npc[k] : null;
				return npc != null && npc.active && npc.life > 0 && !npc.friendly && !npc.dontTakeDamage ? npc : null;
			}
		}

		public override bool? CanHitNPC(NPC target) => target.whoAmI == (int)Mark - 1 && Age >= (Back ? BackTicks : OutTicks) ? null : false;

		public override bool CanHitPvp(Player target) => false;

		public override void AI() {
			Age++;
			Projectile.rotation += 0.44f * (Projectile.velocity.X >= 0f ? 1f : -1f);
			NPC aim = Aim;
			if (aim == null) {
				if (Projectile.owner == Main.myPlayer) {
					int next = RuneCogs.Nearest(Projectile.Center, LeapRange);
					if (next < 0) {
						Projectile.Kill();
						return;
					}
					Mark = next + 1;
					Projectile.netUpdate = true;
				}
			}
			else {
				int free = Back ? BackTicks : OutTicks;
				if (Age <= free) {
					Projectile.velocity.Y += Back ? 0.42f : 0.12f;
				}
				else {                                                         // it finds its way more surely the longer it looks, so it can't circle anybody
					float pull = Math.Min(0.60f, 0.12f + (Age - free) * 0.035f);
					Projectile.velocity = Vector2.Lerp(Projectile.velocity, (aim.Center - Projectile.Center).SafeNormalize(Vector2.UnitY) * LeapSpeed, pull);
				}
			}
			MathSafety.Sanitize(ref Projectile.velocity);
			if (!Main.dedServ) {
				Lighting.AddLight(Projectile.Center, 0.45f, 0.28f, 0.08f);
				if (Main.rand.NextBool(3)) {
					RuneCogs.Sparks(Projectile.Center, 1, 0.6f, Projectile.velocity * -0.1f, 0.8f);
				}
			}
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item27 with { Volume = 0.30f, Pitch = 0.6f, PitchVariance = 0.15f, MaxInstances = 4 }, Projectile.Center);
			RuneCogs.Sparks(Projectile.Center, 10, 3f, scale: 0.9f);
		}

		public override bool PreDraw(ref Color lightColor) {
			RuneCogs.Halo(Projectile.Center, 60f, 0.40f);
			RuneCogs.Trail(Projectile, RuneCogs.Size.Small, 9, 0.34f);
			RuneCogs.Draw(Projectile.Center, Projectile.rotation, RuneCogs.Size.Small);
			return false;
		}
	}
}
