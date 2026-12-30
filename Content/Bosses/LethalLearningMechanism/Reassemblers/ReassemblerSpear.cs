using System;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.LethalLearningMechanism.Reassemblers
{
	/// <summary>
	/// One of the Reassemblers' claws at an enemy (user: "attack enemies spearing them"), as the boss's own do it (<see cref="Projectiles.WireGrab"/>): shut, drawn back a moment, then straight through them and
	/// back. <c>ai[0]</c> whom it is after, <c>ai[1]</c> which arm, <c>ai[2]</c> how far its owner places a block (<see cref="Pack"/>): the claw goes no further than that. Every side works out where it is from
	/// where that arm rests and where the enemy is now, so it does not miss who dodges; whatever its claw passes on its way out is speared, too, each once. Never critical. The arm is drawn to it (<see
	/// cref="ReassemblerArms"/>).
	/// </summary>
	public sealed class ReassemblerSpear : CogpunkProjectile
	{
		public const int Cock = 6, Out = 6, Stay = 3, Back = 10, Life = Cock + Out + Stay + Back;
		private const float DrawnBack = 16f, Through = 26f, Tip = 22f, Width = 11f;

		public override string Texture => "Cogpunk/Content/Bosses/LethalLearningMechanism/Reassemblers/ReassemblerClaw";

		private bool aimed;
		private Vector2 goal, heading = Vector2.UnitX, last;

		/// <summary>A reach in tiles as one number, and the px round its owner it stands for.</summary>
		public static float Pack(Point reach) => reach.X * 64 + reach.Y;
		private Rectangle Bounds(Player owner) => ReassemblersPlayer.Around(owner, Math.Clamp((int)Projectile.ai[2] / 64, 1, 60), Math.Clamp((int)Projectile.ai[2] % 64, 1, 60));

		public int Arm => (int)Projectile.ai[1] & 1;
		public int Clock => Life - Projectile.timeLeft;
		/// <summary>Which way the claw points.</summary>
		public Vector2 Heading => heading;
		public bool Comes => Clock <= Cock + Out + Stay;

		public override void SetDefaults() {
			Projectile.width = Projectile.height = 16;
			Projectile.friendly = true;
			Projectile.DamageType = DamageClass.Generic;                 // its damage has every class's bonus in it already
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = Life;
			Projectile.aiStyle = -1;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;
			Projectile.ownerHitCheck = true;                             // not through walls
		}

		public override bool ShouldUpdatePosition() => false;

		public override bool? CanCutTiles() => false;

		public override bool? CanDamage() => Clock > Cock && Clock <= Cock + Out + Stay ? null : false;

		/// <summary>How far on its way it is at a tick: under 0 drawn back, 1 all the way.</summary>
		public static float Far(int t) {
			if (t <= Cock) {
				return 0f;
			}
			if (t < Cock + Out) {
				float u = 1f - (t - Cock) / (float)Out;
				return 1f - u * u * u;
			}
			return t <= Cock + Out + Stay ? 1f : MathHelper.SmoothStep(1f, 0f, (t - Cock - Out - Stay) / (float)Back);
		}

		public override void AI() {
			Player owner = Main.player[Projectile.owner];
			if (!owner.active || owner.dead) {
				Projectile.Kill();
				return;
			}
			int who = (int)Projectile.ai[0], t = Clock;
			Vector2 from = ReassemblerArms.Resting(owner, Arm);
			NPC npc = who >= 0 && who < Main.maxNPCs && Main.npc[who].active ? Main.npc[who] : null;
			Rectangle bounds = Bounds(owner);
			if (npc != null && t <= Cock + Out) {                          // once it is through them it stays where it is
				Rectangle part = Rectangle.Intersect(bounds, npc.Hitbox);         // as much of them as is within reach
				goal = part.IsEmpty ? npc.Center : Vector2.Clamp(npc.Center, part.TopLeft(), part.BottomRight());
				aimed = true;
			}
			if (!aimed || !float.IsFinite(goal.X + goal.Y)) {
				Projectile.Kill();
				return;
			}
			goal = Vector2.Clamp(goal, bounds.TopLeft(), bounds.BottomRight());
			Vector2 way = goal - from;
			float far = way.Length();
			if (far > 1f) {
				heading = way / far;
			}
			Vector2 end = Vector2.Clamp(goal + heading * Through, bounds.TopLeft(), bounds.BottomRight());
			far += Math.Max(0f, Vector2.Dot(end - goal, heading));
			last = Projectile.Center;
			float back = t <= Cock ? MathF.Sin(t / (float)Cock * MathHelper.PiOver2) * DrawnBack : t < Cock + 2 ? DrawnBack * 0.4f : 0f;
			Projectile.Center = from + heading * (far * Far(t) - back);
			Projectile.direction = heading.X < 0f ? -1 : 1;
			if (Main.dedServ) {
				return;
			}
			owner.GetModPlayer<ReassemblersPlayer>().Arms.Send(Arm, Projectile.Center, heading, Comes);
			if (t == Cock + 1) {
				SoundEngine.PlaySound(SoundID.Item153 with { Pitch = 0.2f, PitchVariance = 0.15f, Volume = 0.32f, MaxInstances = 3 }, Projectile.Center);
			}
			if (t > Cock && Comes) {
				Lighting.AddLight(Projectile.Center, 0.45f, 0.28f, 0.08f);
			}
		}

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) =>
			SwingPose.CapsuleHitsRect(last, Projectile.Center + heading * Tip, Width, targetHitbox);

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			modifiers.HitDirectionOverride = heading.X < 0f ? -1 : 1;
			modifiers.DisableCrit();
		}

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			if (Main.dedServ) {
				return;
			}
			Vector2 at = Vector2.Clamp(Projectile.Center, target.TopLeft, target.BottomRight);
			MindSparks.Burst(at, 7, 3.4f, new Color(236, 150, 60), heading * 2.4f);
			SoundEngine.PlaySound(SoundID.Item50 with { Pitch = 0.35f, Volume = 0.3f, MaxInstances = 3 }, at);
		}

		public override bool PreDraw(ref Color lightColor) => false;     // its arm is drawn with its owner
	}
}
