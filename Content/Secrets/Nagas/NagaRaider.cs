using System;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Secrets.Nagas.NagaRigData;

namespace Cogpunk.Content.Secrets.Nagas
{
	/// <summary>
	/// Naga Raider (0.37.0, user: "a quicker melee version that deals contact damage and perform lunge attacks aplying "infused
	/// poison" (a more damaging poison version that also drains mana and restore health to the naga that aplyed)").
	/// <para>It runs at its target (jumping when the target jumps, hopping walls). In reach (<see cref="LungeMin"/> to <see
	/// cref="LungeMax"/> across, within <see cref="LungeRise"/> up or down, in sight, on the ground, <see cref="LungeCooldown"/>
	/// after the last) it crouches and coils with a hiss for <see cref="WindupTicks"/> (the telegraph, the T5-T8 floor of 20),
	/// then leaps claws first, fast enough to come down <see cref="LungeOvershoot"/> past where its target stands (<see
	/// cref="LungeSpeedMin"/> to <see cref="LungeSpeed"/> across, <see cref="LungeLift"/> up: <see cref="LungeAirTicks"/> in the
	/// air under vanilla's NPC gravity); the leap's touch poisons (<see cref="InfusedPoison"/>, which heals it back), and it lands
	/// in a skid (<see cref="LandingSkid"/> of its speed kept) and recovers for <see cref="RecoverTicks"/>.</para>
	/// <para><c>ai[0]</c>/<c>ai[1]</c> state and timer, <c>ai[3]</c> the rival enemy it fights while no player is near (0.38.0,
	/// <see cref="NagaFeud"/>: it runs and lunges at it the same way, its touch hurting it); the server targets, decides and
	/// launches (the velocity synced with the state change); every side runs the movement. The poison is laid on the hit player's
	/// own client (<see cref="OnHitPlayer"/>).</para>
	/// </summary>
	public class NagaRaider : NagaBase
	{
		private enum Phase { Walk, Windup, Leap, Recover }

		public const int Life = 1900, ContactDamage = 184, Defense = 44;  // Expert (0.94.0, anchors: NagaMage.Life's; 1480 / 160 / 40 until then)
		public const float KnockbackResist = 0.35f;
		public const float RunSpeed = 2.9f, RunAccel = 0.16f, JumpSpeed = 8.5f;
		public const float LungeMin = 3f * 16f, LungeMax = 15f * 16f, LungeRise = 5f * 16f;
		public const int WindupTicks = 24, RecoverTicks = 24, LungeCooldown = 80, MaxLeapTicks = 50;
		public const float LungeSpeed = 12.5f, LungeSpeedMin = 6f, LungeLift = 4.5f, LungeOvershoot = 32f, LandingSkid = 0.35f;
		public const int LungeAirTicks = 30;                              // 2 x LungeLift / 0.3 (vanilla's NPC gravity): ground to ground
		public const int PoisonTicks = 10 * 60;                           // Expert (a modded debuff's written time); 0.69.0 (user: "to 10 seconds"), 6 before
		public const float SpawnWeightRuins = 1f;

		private static Asset<Texture2D> far, near, glow;
		private int cooldown = 40;                                        // the server's clock

		protected override ref Asset<Texture2D> FarField => ref far;
		protected override ref Asset<Texture2D> NearField => ref near;
		protected override ref Asset<Texture2D> GlowField => ref glow;
		protected override float SpawnWeight => SpawnWeightRuins;

		private Phase CurrentPhase => (Phase)State;

		public override void SetDefaults() {
			BaseDefaults(Life, ContactDamage, Defense, KnockbackResist);
			NPC.value = 1600f;
		}

		protected override void UpdateState() {
			TickAge();
			Retarget();
			AimTarget aim = ChooseAim();                                  // a player near, else a rival enemy (the feud), else its player
			float dx = aim.Valid ? aim.Center.X - NPC.Center.X : 0f;
			int dir = aim.Valid ? (dx >= 0f ? 1 : -1) : (NPC.direction == 0 ? -1 : NPC.direction);
			if (IsAuthority && cooldown > 0) {
				cooldown--;
			}
			switch (CurrentPhase) {
				case Phase.Windup:
					Run(0, 0f, RunAccel * 2f, JumpSpeed);
					Face(dir);
					if (Timer == 1f && !Main.dedServ) {
						SoundEngine.PlaySound(SoundID.Item13 with { Pitch = -0.6f, Volume = 0.7f, MaxInstances = 3 }, NPC.Center);   // the hiss
					}
					if (IsAuthority && Timer >= WindupTicks) {
						float dy = aim.Valid ? aim.Center.Y - NPC.Center.Y : 0f;
						float speed = Math.Clamp((Math.Abs(dx) + LungeOvershoot) / LungeAirTicks, LungeSpeedMin, LungeSpeed);
						NPC.velocity = new Vector2(dir * speed, -LungeLift + Math.Clamp(dy / 40f, -3f, 2f));
						ChangeState((int)Phase.Leap);
					}
					break;
				case Phase.Leap:
					if (!Main.dedServ && Timer % 3f == 0f) {
						NagaEffects.Sparks(NPC.Center, 1, 1.5f);
					}
					if (IsAuthority && ((Timer > 6f && Grounded) || NPC.collideX || Timer >= MaxLeapTicks)) {
						NPC.velocity.X *= LandingSkid;                        // it lands in a skid, not a slide
						ChangeState((int)Phase.Recover);
					}
					break;
				case Phase.Recover:
					Run(0, 0f, RunAccel * 2f, JumpSpeed);
					if (IsAuthority && Timer >= RecoverTicks) {
						cooldown = LungeCooldown;
						ChangeState((int)Phase.Walk);
					}
					break;
				default:
					Run(aim.Valid ? dir : 0, RunSpeed, RunAccel, JumpSpeed);
					if (aim.IsPlayer) {
						MirrorJump(aim.Player);                                // a player's jumps only: an enemy doesn't jump to dodge
					}
					FaceMotion(dir);
					if (IsAuthority && aim.Valid && Grounded && cooldown <= 0 && Timer > 10f) {
						float ax = Math.Abs(dx), ay = Math.Abs(aim.Center.Y - NPC.Center.Y);
						if (ax >= LungeMin && ax <= LungeMax && ay <= LungeRise
							&& Collision.CanHitLine(NPC.position, NPC.width, NPC.height, aim.Position, aim.Width, aim.Height)) {
							Face(dir);
							ChangeState((int)Phase.Windup);
						}
					}
					break;
			}
		}

		/// <summary>The leap's touch lays the Infused Poison (on the hit player's own client; the hook also runs elsewhere for the
		/// synced hurt) and tells the server who did it (<see cref="InfusedPoisonPlayer.Infect"/>).</summary>
		public override void OnHitPlayer(Player target, Player.HurtInfo hurtInfo) {
			if (CurrentPhase == Phase.Leap && target.whoAmI == Main.myPlayer) {
				InfusedPoisonPlayer.Infect(target, NPC, PoisonTicks);
			}
		}

		public override void ModifyHitPlayer(Player target, ref Player.HurtModifiers modifiers) {
			if (CurrentPhase == Phase.Leap) {
				modifiers.Knockback *= 1.3f;
			}
		}

		protected override int PickFrame() {
			switch (CurrentPhase) {
				case Phase.Windup:
					return R.Action + (Timer < WindupTicks / 2 ? 0 : 1);
				case Phase.Leap:
					return R.Action + (NPC.velocity.Y < 0f ? 2 : 3);
				case Phase.Recover:
					return R.Action + (Timer < RecoverTicks / 2 ? 4 : 5);
			}
			return WalkFrame();
		}
	}
}
