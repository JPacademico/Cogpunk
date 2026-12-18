using System;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;

namespace Cogpunk.Core.Templates
{
	/// <summary>Follow, doze and wake behavior shared by the Jade Spirit and the Ghedalari mask.</summary>
	public abstract class FloatingVanityPet : CogpunkProjectile
	{
		protected enum PetState { Hover, Sleep, Wake }

		public const int SleepDelay = 300;
		private const float HoverBehind = 46f, HoverAbove = 32f, TeleportDistance = 2000f;
		private const float CruiseSpeed = 8f, CatchUpSpeed = 15f, CatchUpDistance = 120f;

		protected abstract int PetBuffType { get; }
		protected abstract int WakeDuration { get; }
		protected PetState State => (PetState)(int)Projectile.ai[0];
		protected ref float StateTimer => ref Projectile.ai[1];
		private ref float StillTicks => ref Projectile.localAI[0];

		public override void SetDefaults() {
			Projectile.width = 18;
			Projectile.height = 24;
			Projectile.aiStyle = -1;
			Projectile.friendly = false;
			Projectile.hostile = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.netImportant = true;
			Projectile.timeLeft = 2;
		}

		public sealed override void AI() {
			if ((uint)Projectile.owner >= Main.maxPlayers || !Main.player[Projectile.owner].active) {
				Projectile.Kill();
				return;
			}
			Player owner = Main.player[Projectile.owner];
			if (!owner.dead && owner.HasBuff(PetBuffType)) {
				Projectile.timeLeft = 2;
			}
			bool isOwner = Projectile.owner == Main.myPlayer;
			float bob = MathF.Sin(Main.GlobalTimeWrappedHourly * 3f + Projectile.identity * 0.8f) * 3f;
			Vector2 spot = owner.Center + new Vector2(-owner.direction * HoverBehind, -HoverAbove * owner.gravDir + bob);
			Vector2 offset = spot - Projectile.Center;
			float distance = offset.Length();
			if (!float.IsFinite(distance) || (isOwner && distance > TeleportDistance)) {
				Projectile.Center = spot;
				Projectile.velocity = Vector2.Zero;
				offset = Vector2.Zero;
				distance = 0f;
				if (isOwner) {
					ChangeState(PetState.Hover);
				}
			}
			bool catchingUp = distance > CatchUpDistance;
			float speed = Math.Min(distance * 0.15f, catchingUp ? CatchUpSpeed : CruiseSpeed);
			Vector2 wanted = offset.SafeNormalize(Vector2.Zero) * speed;
			Projectile.velocity = Vector2.Lerp(Projectile.velocity, wanted, 0.14f);
			MathSafety.Sanitize(ref Projectile.velocity);
			Projectile.spriteDirection = Math.Abs(Projectile.velocity.X) > 0.75f ? Math.Sign(Projectile.velocity.X) : owner.direction;

			StateTimer++;
			if (isOwner) {
				UpdateRest(owner, distance);
			}
			UpdatePet(owner, isOwner, catchingUp);
		}

		protected abstract void UpdatePet(Player owner, bool isOwner, bool catchingUp);

		private void UpdateRest(Player owner, float distance) {
			float ownerSpeedSq = owner.velocity.LengthSquared();
			switch (State) {
				case PetState.Sleep:
					if (ownerSpeedSq > 0.25f || distance > 36f) {
						ChangeState(PetState.Wake);
					}
					break;
				case PetState.Wake:
					if (StateTimer >= WakeDuration) {
						ChangeState(PetState.Hover);
					}
					break;
				default:
					StillTicks = ownerSpeedSq < 0.01f && distance < 12f ? StillTicks + 1f : 0f;
					if (StillTicks >= SleepDelay) {
						ChangeState(PetState.Sleep);
					}
					break;
			}
		}

		private void ChangeState(PetState next) {
			Projectile.ai[0] = (float)next;
			StateTimer = 0f;
			StillTicks = 0f;
			Projectile.netUpdate = true;
		}
	}
}
