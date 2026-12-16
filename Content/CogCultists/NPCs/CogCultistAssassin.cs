using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using R = Cogpunk.Content.CogCultists.NPCs.CogCultistAssassinRigData;

namespace Cogpunk.Content.CogCultists.NPCs
{
	/// <summary>
	/// Cog Cultist Assassin (0.50.0, user: "a melee that is a bit faster and deals contact damage (small dagger)"), the
	/// dagger in its hand on every frame (art/cogcultists/make_cog_cultist_variants.py). It runs at its target at <see
	/// cref="RunSpeed"/> (the others walk at <see cref="CogCultistVariant.WalkSpeed"/>) and hurts by touch (<see
	/// cref="ContactDamage"/>). Within <see cref="LungeRangeX"/> x <see cref="LungeRangeY"/>, in sight, it crouches with the
	/// blade drawn back and lit (<see cref="CrouchTicks"/>: the telegraph), then lunges along the ground at <see
	/// cref="LungeSpeed"/> for <see cref="LungeTicks"/> (about 7 tiles, stopped by a wall) and recovers. A worshipping
	/// Assassin keeps its blade to itself: no touch damage until it fights.
	/// </summary>
	public class CogCultistAssassin : CogCultistVariant
	{
		private const int CrouchState = 2, LungeState = 3, RecoverState = 4;

		public const int Life = 460, ContactDamage = 100, Defense = 20;  // Expert
		public const float RunSpeed = 2.0f, RunAccel = 0.12f;             // "a bit faster": the others walk 1.35 px/tick
		public const float LungeRangeX = 10f * 16f, LungeRangeY = 3f * 16f;
		public const int CrouchTicks = 24, LungeTicks = 14, RecoverTicks = 20;
		public const float LungeSpeed = 8.5f;
		public const int CooldownMin = 70, CooldownRandom = 30;

		private static Asset<Texture2D> far, near, glow;

		private ref float LungeDir => ref NPC.ai[3];

		protected override int CellWidth => R.CellWidth;
		protected override int CellHeight => R.CellHeight;
		protected override int OriginX => R.OriginX;
		protected override int OriginY => R.OriginY;
		protected override int FrameCount => R.Frames;
		protected override int IdleStart => R.Idle;
		protected override int IdleCount => R.IdleFrames;
		protected override int WorshipStart => R.Worship;
		protected override int WorshipCount => R.WorshipFrames;
		protected override int WalkStart => R.Walk;
		protected override int WalkCount => R.WalkFrames;
		protected override int AirStart => R.Air;
		protected override int WalkStep => R.WalkStep;
		protected override Asset<Texture2D> FarSheet => far;
		protected override Asset<Texture2D> NearSheet => near;
		protected override Asset<Texture2D> GlowSheet => glow;
		protected override int ExpertLife => Life;
		protected override int ExpertContact => ContactDamage;
		protected override int ExpertDefense => Defense;
		protected override float KnockbackResist => 0.4f;

		protected override void LoadSheets() {
			far = DepthLayers.RequestOptional(Texture + "_Far");
			near = DepthLayers.RequestOptional(Texture + "_Near");
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void Unload() {
			base.Unload();
			far = near = glow = null;
		}

		public override bool CanHitPlayer(Player target, ref int cooldownSlot) => State != WorshipState;

		protected override void Fight(Player target) {
			if (target == null) {
				Run(0, 0f, RunAccel, JumpSpeed);
				return;
			}
			float dx = target.Center.X - NPC.Center.X;
			int dir = dx >= 0f ? 1 : -1;
			Run(Math.Abs(dx) > 8f ? dir : 0, RunSpeed, RunAccel, JumpSpeed);
			MirrorJump(target, JumpSpeed);
			FaceMotion(dir);
			if (IsAuthority && Cooldown <= 0f && Grounded && Math.Abs(dx) <= LungeRangeX
				&& Math.Abs(target.Center.Y - NPC.Center.Y) <= LungeRangeY
				&& Collision.CanHitLine(NPC.position, NPC.width, NPC.height, target.position, target.width, target.height)) {
				LungeDir = dir;
				ChangeState(CrouchState);
			}
		}

		protected override void Attack(int state, Player target) {
			int dir = LungeDir >= 0f ? 1 : -1;
			NPC.direction = NPC.spriteDirection = dir;
			switch (state) {
				case CrouchState:
					Run(0, 0f, 0.35f, JumpSpeed);
					if (Timer == 1f && !Main.dedServ) {
						SoundEngine.PlaySound(SoundID.Item1 with { Pitch = 0.5f, Volume = 0.5f, MaxInstances = 4 }, NPC.Center);   // the blade drawn
					}
					if (IsAuthority && Timer >= CrouchTicks) {
						ChangeState(LungeState);
					}
					break;
				case LungeState:
					NPC.velocity.X = dir * LungeSpeed;
					if (!Main.dedServ) {
						LungeEffects(dir);
					}
					if (IsAuthority && (Timer >= LungeTicks || (Timer > 2f && NPC.collideX))) {
						ChangeState(RecoverState);
					}
					break;
				default:
					Run(0, 0f, 0.4f, JumpSpeed);
					if (IsAuthority && Timer >= RecoverTicks) {
						EndAttack(CooldownMin + Main.rand.Next(CooldownRandom));
					}
					break;
			}
		}

		/// <summary>Client: the swish as it leaves, a streak of steam and sparks behind it.</summary>
		private void LungeEffects(int dir) {
			if (Timer == 1f) {
				SoundEngine.PlaySound(SoundID.Item1 with { Pitch = 0.2f, Volume = 0.7f, MaxInstances = 4 }, NPC.Center);
			}
			if (CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(NPC.position + new Vector2(0f, NPC.height * 0.4f), NPC.width,
				NPC.height / 2, Timer % 2f == 0f ? DustID.Smoke : DustID.Torch, out Dust d)) {
				d.noGravity = true;
				d.velocity = new Vector2(-dir * 1.5f, -0.3f);
				d.scale = 0.9f;
			}
		}

		protected override int PickFrame() {
			switch (State) {
				case CrouchState:
					return Timer < 6f ? R.Crouch : R.Crouch + 1;
				case LungeState:
					return Timer < 3f ? R.Lunge : R.Lunge + 1;
				case RecoverState:
					if (Timer < 8f) {
						return R.Recover;
					}
					break;
			}
			return BaseFrame();
		}
	}
}
