using System;
using System.IO;
using Cogpunk.Content.Bosses.CursedConductor.Weapons;
using Cogpunk.Content.Gems.Projectiles;
using Cogpunk.Content.Junkyard.Weapons;
using Cogpunk.Content.Mechanist.Weapons;
using Cogpunk.Content.OldBrassTown.Weapons;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;

namespace Cogpunk.Content.OldBrassTown.Accessories
{
	/// <summary>
	/// Star Platinum's homing: half the homing shots (<see cref="RollAtSpawn"/>, rolled once by the shooter and synced) aim at a mark
	/// lodged in their target instead of its centre.
	/// <list type="bullet">
	/// <item>Cogpunk's homing shots ask <see cref="AimPoint"/> for their aim point.</item>
	/// <item><b>Every vanilla homing shot</b> (0.40.0, user: "make so star platinum works with all vanilla homing projectiles too, not
	/// just chlorophyte bullets and book of skulls. keep the 50% chance per shot"; 0.39.0 steered those two): vanilla's own list,
	/// <c>ProjectileID.Sets.CultistIsResistantTo</c> ("All projectiles in this set are homing projectiles", decompiled), less what
	/// isn't a shot (minions, sentries, pets, whips, held weapons, cursor-guided missiles, the Baby Spider's walker). Each homes in
	/// its own way, so their AIs are left whole: before the AI (<see cref="PreAI"/>) the shot's velocity is turned back by the angle
	/// between its target's centre and the mark, and after it (<see cref="PostAI"/>) forward again. Vanilla's homing, which steers
	/// the velocity at the centre, then steers it at the mark (its turn rate and speed unchanged, whatever its curve); a shot whose
	/// AI points its sprite along its velocity keeps its sprite on its heading. The target is the one the AI keeps (the Chlorophyte
	/// Bullet and the Book of Skulls: <c>ai[1]</c>), else the nearest enemy it can chase within <see cref="TargetRange"/> (vanilla's
	/// homing AIs pick the nearest); nothing is turned while the shot flies away from it, overlaps it, or crawls (beams, latched
	/// or stuck shots), and never by more than <see cref="MaxSteer"/>.</item>
	/// </list>
	/// Every side runs it from synced state (the roll, the marks, the target), as vanilla runs homing; the owner's updates correct
	/// the rest.
	/// </summary>
	internal sealed class StarPlatinumHoming : GlobalProjectile
	{
		public const float MaxSteer = 0.5f;                    // radians (about 29 degrees): the most a shot's aim moves off the centre
		public const float MinSpeed = 2f;                      // px a tick: slower shots (beams, latched or stuck ones) are left alone
		public const float TargetRange = 1000f;                // px: the farthest target taken for a vanilla homing shot

		// Vanilla AI styles that home on something else or aren't shots (decompiled Projectile.SetDefaults / AI).
		private const int CursorGuidedAI = 9;                  // Magic Missile, Flamelash, Rainbow Rod: they chase the cursor
		private const int BabySpiderAI = 63;                   // a walker
		private const int HeldAI = 75;                         // held weapons
		private const int MedusaHeadAI = 100, MedusaRayAI = 101;

		private bool rolledWeakSpot;
		private float steer;                                   // the turn made before this update's AI, undone after it
		private float rotationLead;                            // the sprite's angle off the heading before the AI

		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(Projectile entity, bool lateInstantiation) => lateInstantiation && entity.friendly && (
			IsVanillaHoming(entity) || entity.ModProjectile is BarrelGunFish or JadeBolt or SoulFire or TyrantSkullBolt or SheriffsBullet);

		internal static bool RollAtSpawn(Projectile shot) => shot.owner == Main.myPlayer && (uint)shot.owner < Main.maxPlayers
			&& shot.friendly && !shot.hostile && Main.rand.NextBool();

		public override void OnSpawn(Projectile projectile, IEntitySource source) => rolledWeakSpot = RollAtSpawn(projectile);

		public override void SendExtraAI(Projectile projectile, BitWriter bits, BinaryWriter writer) => bits.WriteBit(rolledWeakSpot);

		public override void ReceiveExtraAI(Projectile projectile, BitReader bits, BinaryReader reader) => rolledWeakSpot = bits.ReadBit();

		internal static Vector2 AimPoint(Projectile shot, NPC target, bool combinationRoll = false) {
			bool seekWeakSpot = shot.TryGetGlobalProjectile(out StarPlatinumHoming state) ? state.rolledWeakSpot : combinationRoll;
			return seekWeakSpot && TryWeakSpot(shot, target, out Vector2 spot) ? spot : target.Center;
		}

		private static bool TryWeakSpot(Projectile shot, NPC target, out Vector2 spot) {
			spot = default;
			return (uint)shot.owner < Main.maxPlayers && Main.player[shot.owner].active && shot.friendly && !shot.hostile
				&& StarOfHonorWeakSpot.TryGetHomingWeakSpot(Main.player[shot.owner], target, shot.Center, out spot)
				&& MathSafety.IsFinite(spot);
		}

		/// <summary>A vanilla shot that homes on enemies (see the class summary for what is left out).</summary>
		internal static bool IsVanillaHoming(Projectile shot) {
			int type = shot.type;
			return type > ProjectileID.None && type < ProjectileID.Count && ProjectileID.Sets.CultistIsResistantTo[type]
				&& !shot.minion && !shot.sentry && !Main.projPet[type] && !ProjectileID.Sets.IsAWhip[type]
				&& shot.aiStyle is not (CursorGuidedAI or BabySpiderAI or HeldAI or MedusaHeadAI or MedusaRayAI);
		}

		public override bool PreAI(Projectile projectile) {
			steer = 0f;
			if (!rolledWeakSpot || !projectile.friendly || projectile.hostile || !IsVanillaHoming(projectile)
				|| (uint)projectile.owner >= Main.maxPlayers) {
				return true;
			}
			Player shooter = Main.player[projectile.owner];
			if (!shooter.active || !(projectile.velocity.LengthSquared() >= MinSpeed * MinSpeed)
				|| !StarOfHonorWeakSpot.AnyHomingMark(shooter) || !TryTarget(projectile, out NPC target)
				|| !TryWeakSpot(projectile, target, out Vector2 spot) || projectile.Hitbox.Intersects(target.Hitbox)) {
				return true;
			}
			Vector2 toCentre = target.Center - projectile.Center;
			Vector2 toSpot = spot - projectile.Center;
			if (toCentre.LengthSquared() < 1f || toSpot.LengthSquared() < 1f || Vector2.Dot(projectile.velocity, toCentre) <= 0f) {
				return true;                                       // on it, or flying away from it (a boomerang's return)
			}
			float turn = MathHelper.Clamp(MathHelper.WrapAngle(toSpot.ToRotation() - toCentre.ToRotation()), -MaxSteer, MaxSteer);
			if (Math.Abs(turn) < 0.0005f) {
				return true;
			}
			rotationLead = MathHelper.WrapAngle(projectile.rotation - projectile.velocity.ToRotation());
			steer = turn;
			projectile.velocity = projectile.velocity.RotatedBy(-turn);
			return true;
		}

		public override void PostAI(Projectile projectile) {
			if (steer == 0f) {
				return;
			}
			float turn = steer;
			steer = 0f;
			Vector2 velocity = projectile.velocity;
			if (!(velocity.LengthSquared() > 0.0001f)) {
				return;
			}
			// A sprite the AI points along the velocity (same angle off it as before the AI) turns back with it.
			bool tracksHeading = Math.Abs(MathHelper.WrapAngle(projectile.rotation - velocity.ToRotation() - rotationLead)) < 0.01f;
			Vector2 back = velocity.RotatedBy(turn);
			if (MathSafety.IsFinite(back)) {
				projectile.velocity = back;
				if (tracksHeading) {
					projectile.rotation += turn;
				}
			}
		}

		/// <summary>The enemy <paramref name="shot"/>'s AI chases: the one it keeps (the arrow-style homing of the Chlorophyte Bullet
		/// and the Book of Skulls: <c>ai[1]</c> - 1), else the nearest chaseable enemy within <see cref="TargetRange"/>.</summary>
		private static bool TryTarget(Projectile shot, out NPC target) {
			target = null;
			if (shot.type is ProjectileID.ChlorophyteBullet or ProjectileID.BookOfSkullsSkull && shot.aiStyle == ProjAIStyleID.Arrow) {
				int kept = (int)shot.ai[1] - 1;
				if ((uint)kept < Main.maxNPCs && Main.npc[kept].CanBeChasedBy(shot)) {
					target = Main.npc[kept];
					return true;
				}
				return false;
			}
			float best = TargetRange * TargetRange;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (!npc.CanBeChasedBy(shot)) {
					continue;
				}
				float distance = Vector2.DistanceSquared(npc.Center, shot.Center);
				if (distance < best) {
					best = distance;
					target = npc;
				}
			}
			return target != null;
		}
	}
}
