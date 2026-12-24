using System;
using Cogpunk.Content.Secrets.RatFever.Projectiles;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Secrets.RatFever.NPCs.PlagueRatRigData;

namespace Cogpunk.Content.Secrets.RatFever.NPCs
{
	/// <summary>
	/// Plague Rat (the 0.67.0 Rat Doctor; user, 0.68.0: "plague rat (in the place of rat doctor, just a name change) it can still throw flasks
	/// but now the gas cloud should also heal other rat enemies"): a rat in a plague doctor's mask and coat. He keeps <see cref="Near"/> to
	/// <see cref="Far"/> px from his target (closer, he backs away) and every <see cref="ThrowCooldown"/> ticks swings a flask up behind his
	/// hat for <see cref="WindupTicks"/> ticks and lobs it at where the target is heading (<see cref="RatFlask"/>): it bursts into a cloud
	/// of gas that gives players the fever and does his own kind good (<see cref="RatGas"/>).
	/// <para><c>ai[0]</c>/<c>ai[1]</c> state and timer, <c>ai[2]</c> the cooldown; the server decides and throws.</para>
	/// </summary>
	[LegacyName("RatDoctor")]
	public class PlagueRat : RatFeverRat
	{
		private enum Phase { Walk, Windup, Throw }

		public const int Life = 640, ContactDamage = 56, Defense = 16;   // Expert (the Pirate Crossbower: 700 / 70 / 20)
		public const int Width = 26, Height = 50;                        // 0.69.0 (user: "a bit smaller"); 30 x 58 before
		public const float KnockbackResist = 0.35f;
		public const float WalkSpeed = 2f, WalkAccel = 0.09f, JumpSpeed = 7.5f;
		public const float Near = 11f * 16f, Far = 24f * 16f, ThrowRange = 34f * 16f, ThrowRise = 22f * 16f;
		public const int WindupTicks = 26, ThrowTicks = 20, ReleaseTick = 4, ThrowCooldown = 130;
		public const float Pace = 8.5f;                                  // px a tick across, about: the flask's time in the air
		public const int AirMin = 28, AirMax = 66;

		private static Asset<Texture2D> far, near, glow;
		private static readonly string[] GorePieces = { "PlagueRat_GoreMask", "PlagueRat_GoreHat" };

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
		protected override (int, int, int) Gait => (R.Walk, R.WalkFrames, R.Cycle);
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
			BaseDefaults(Life, ContactDamage, Defense, KnockbackResist, 1200f);
		}

		protected override void UpdateRat(Player target, float dx, int dir) {
			if (Cooldown > 0f) {
				Cooldown--;
			}
			switch (CurrentPhase) {
				case Phase.Windup:
					Run(0, 0f, WalkAccel * 4f, JumpSpeed);
					NPC.direction = NPC.spriteDirection = dir;
					if (Timer == 1f && !Main.dedServ) {
						SoundEngine.PlaySound(SoundID.Item107 with { Pitch = 0.4f, Volume = 0.35f, MaxInstances = 3 }, NPC.Center);   // glass, uncorked
					}
					if (IsAuthority && Timer >= WindupTicks) {
						ChangeState((int)Phase.Throw);
					}
					break;
				case Phase.Throw:
					Run(0, 0f, WalkAccel * 4f, JumpSpeed);
					if (Timer == 1f && !Main.dedServ) {
						SoundEngine.PlaySound(SoundID.Item1 with { Pitch = -0.1f, Volume = 0.8f, MaxInstances = 4 }, NPC.Center);
					}
					if (IsAuthority && Timer == ReleaseTick) {
						ThrowFlask(target);
					}
					if (IsAuthority && Timer >= ThrowTicks) {
						Cooldown = ThrowCooldown;
						ChangeState((int)Phase.Walk);
					}
					break;
				default:
					float away = Math.Abs(dx);
					int go = target == null ? 0 : away > Far ? dir : away < Near ? -dir : 0;
					Run(go, WalkSpeed, WalkAccel, JumpSpeed);
					NPC.direction = NPC.spriteDirection = dir;                // he backs off facing you
					if (IsAuthority && Grounded && Cooldown <= 0f && Timer > 20f && InReach(target, 0f, ThrowRange, ThrowRise)) {
						ChangeState((int)Phase.Windup);
					}
					break;
			}
		}

		/// <summary>Server: a lob that comes down on where the target will be if it keeps going (a third of its lead), whatever the
		/// distance: the time in the air from the distance, then the speed that covers it under the flask's own gravity.</summary>
		private void ThrowFlask(Player target) {
			int side = NPC.direction == 0 ? -1 : NPC.direction;
			Vector2 from = NPC.Bottom + new Vector2(side == 1 ? -R.ReleaseX : R.ReleaseX, R.ReleaseY);
			Vector2 to = target != null ? target.Center : from + new Vector2(side * 200f, 40f);
			float air = Math.Clamp(Math.Abs(to.X - from.X) / Pace, AirMin, AirMax);
			if (target != null) {
				to.X += MathHelper.Clamp(target.velocity.X * air * 0.35f, -120f, 120f);
			}
			Vector2 velocity = new((to.X - from.X) / air, (to.Y - from.Y) / air - RatFlask.Gravity * (air + 1f) * 0.5f);
			SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), from, velocity, ModContent.ProjectileType<RatFlask>(),
				ExpertStats.HostileProjectile(NPC, RatFlask.HitDamage), 0f, out _, Main.myPlayer);
		}

		protected override int PickRatFrame() {
			int t = (int)Timer;
			switch (CurrentPhase) {
				case Phase.Windup:
					return R.Windup + (t <= 6 ? 0 : t <= 13 ? 1 : 2);
				case Phase.Throw:
					return R.Throw + (t < ReleaseTick ? 0 : t <= 10 ? 1 : 2);
			}
			return Grounded ? GaitFrame() : R.Air;
		}
	}
}
