using System;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Secrets.RatFever.NPCs.RabiesRonnieRigData;

namespace Cogpunk.Content.Secrets.RatFever.NPCs
{
	/// <summary>
	/// Rabies Ronnie, the horde's runner (0.68.0, user: "rabies ronnie (taking the place of fever rat) that should look like a sewer rat with
	/// rabies"): a brown sewer rat bigger than a dog, sewage down its back, eyes bloodshot, foam pouring off its jaws, a tin can stuck on its
	/// tail. It gallops at its target and past it before it can turn, and in reach (<see cref="LeapMin"/> to <see cref="LeapMax"/> across) it
	/// cowers for <see cref="CrouchTicks"/> ticks, jaws open, then leaps to come down on where the target stood.
	/// <para><c>ai[0]</c>/<c>ai[1]</c> state and timer, <c>ai[2]</c> the leap's cooldown; the server targets, decides and launches.</para>
	/// </summary>
	[LegacyName("FeverRat")]
	public class RabiesRonnie : RatFeverRat
	{
		private enum Phase { Run, Crouch, Leap }

		public const int Life = 420, ContactDamage = 64, Defense = 14;   // Expert (the Pirate Deckhand: 600 / 70 / 17)
		public const int Width = 42, Height = 24;                        // 0.69.0 (user: "a bit smaller"); 48 x 28 before
		public const float KnockbackResist = 0.6f;
		public const float RunSpeed = 5f, RunAccel = 0.15f, JumpSpeed = 7.5f;
		public const float LeapMin = 4f * 16f, LeapMax = 14f * 16f, LeapRise = 6f * 16f;
		public const float LeapLift = 5.4f, LeapSpeedMin = 5f, LeapSpeedMax = 9.5f, Overshoot = 24f;
		public const int LeapAirTicks = 36;                              // 2 x LeapLift / 0.3 (vanilla's NPC gravity)
		public const int CrouchTicks = 20, LeapCooldown = 110, MaxLeapTicks = 70;

		private static Asset<Texture2D> far, near, glow;
		private static readonly string[] GorePieces = { "RabiesRonnie_GoreHead", "RabiesRonnie_GoreBody" };

		private Phase CurrentPhase => (Phase)State;
		private ref float Cooldown => ref NPC.ai[2];

		protected override int CellWidth => R.CellWidth;
		protected override int CellHeight => R.CellHeight;
		protected override int OriginX => R.OriginX;
		protected override int OriginY => R.OriginY;
		protected override int FrameCount => R.Frames;
		protected override int Columns => R.Columns;
		protected override Asset<Texture2D> FarSheet => far;
		protected override Asset<Texture2D> NearSheet => near;
		protected override Asset<Texture2D> GlowSheet => glow;
		protected override string[] Pieces => GorePieces;
		protected override (int, int, int) Gait => (R.Run, R.RunFrames, R.Cycle);
		protected override (int, int) IdleFrames => (R.Idle, R.IdleFrames);

		protected override void LoadSheets() {
			far = Sheet("_Far");
			near = Sheet("_Near");
			glow = Sheet("_Glow");
		}

		public override void Unload() {
			far = near = glow = null;
		}

		public override void SetDefaults() {
			NPC.width = Width;
			NPC.height = Height;
			BaseDefaults(Life, ContactDamage, Defense, KnockbackResist, 700f);
			NPC.npcSlots = 0.75f;
		}

		protected override void UpdateRat(Player target, float dx, int dir) {
			if (Cooldown > 0f) {
				Cooldown--;
			}
			switch (CurrentPhase) {
				case Phase.Crouch:
					Run(0, 0f, RunAccel * 3f, JumpSpeed);
					NPC.direction = NPC.spriteDirection = dir;
					if (Timer == 1f && !Main.dedServ) {
						SoundEngine.PlaySound(SoundID.NPCHit1 with { Pitch = -0.2f, Volume = 0.8f, MaxInstances = 4 }, NPC.Center);   // a wet growl
					}
					if (IsAuthority && Timer >= CrouchTicks) {
						float speed = Math.Clamp((Math.Abs(dx) + Overshoot) / LeapAirTicks, LeapSpeedMin, LeapSpeedMax);
						float dy = target != null ? target.Center.Y - NPC.Center.Y : 0f;
						NPC.velocity = new Vector2(dir * speed, -LeapLift + Math.Clamp(dy / 40f, -3f, 1.5f));
						ChangeState((int)Phase.Leap);
					}
					break;
				case Phase.Leap:
					if (Timer == 1f && !Main.dedServ) {
						SoundEngine.PlaySound(Squeak with { Pitch = 0.3f, Volume = 0.8f }, NPC.Center);
					}
					if (IsAuthority && ((Timer > 6f && Grounded) || Timer >= MaxLeapTicks)) {
						Cooldown = LeapCooldown;
						ChangeState((int)Phase.Run);
					}
					break;
				default:
					Run(target != null ? dir : 0, RunSpeed, RunAccel, JumpSpeed);
					MirrorJump(target);
					FaceMotion(dir);
					if (IsAuthority && Grounded && Cooldown <= 0f && Timer > 10f && InReach(target, LeapMin, LeapMax, LeapRise)) {
						ChangeState((int)Phase.Crouch);
					}
					break;
			}
			if (!Main.dedServ && Main.rand.NextBool(7)) {
				Foam();
			}
		}

		/// <summary>Clients: foam flying off its jaws, and now and then a drop of what it has been swimming in.</summary>
		private void Foam() {
			Vector2 mouth = NPC.Bottom + new Vector2(NPC.spriteDirection == 1 ? -R.MouthX : R.MouthX, R.MouthY);
			if (SafeSpawn.TryNewDust(mouth - new Vector2(3f), 6, 4, DustID.Cloud, out Dust d, 0f, 0.5f, 60, default, 0.8f)) {
				d.velocity = new Vector2(NPC.velocity.X * 0.3f, 0.8f);
			}
			if (Main.rand.NextBool(3) && SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height / 2, DustID.GreenBlood, out Dust drop, 0f, 1f, 90, default, 0.9f)) {
				drop.velocity *= 0.3f;
			}
		}

		protected override int PickRatFrame() {
			switch (CurrentPhase) {
				case Phase.Crouch:
					return R.Crouch + (Timer < CrouchTicks / 2 ? 0 : 1);
				case Phase.Leap:
					return R.Leap + (NPC.velocity.Y < 1f ? 0 : 1);
			}
			return GaitFrame();
		}
	}
}
