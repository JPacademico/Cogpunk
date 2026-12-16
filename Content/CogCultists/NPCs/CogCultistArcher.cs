using System;
using Cogpunk.Content.CogCultists.Projectiles;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.CogCultists.NPCs.CogCultistArcherRigData;

namespace Cogpunk.Content.CogCultists.NPCs
{
	/// <summary>
	/// Cog Cultist Archer (0.50.0, user: "a archer that shoots arrows"), the bow in its hand on every frame
	/// (art/cogcultists/make_cog_cultist_variants.py). It keeps <see cref="KeepNear"/> to <see cref="KeepFar"/> from its
	/// target; with the target in sight within <see cref="ShootRange"/> and no steeper than <see cref="MaxShotAngle"/> it
	/// stops, raises the bow (<see cref="RaiseTicks"/>) and holds a full draw aimed level, up or down, the arrow's ember
	/// tip lit (to <see cref="DrawTicks"/>: the telegraph), then looses one <see cref="CultistArrow"/> straight at the
	/// target as it is then and lowers the bow. No contact damage.
	/// </summary>
	public class CogCultistArcher : CogCultistVariant
	{
		private const int DrawState = 2, ReleaseState = 3;

		public const int Life = 420, Defense = 14;                        // Expert: the Skeleton Archer's
		public const int ArrowDamage = 120;                                // Expert (ExpertStats.HostileProjectile)
		public const float KeepNear = 7f * 16f, KeepFar = 20f * 16f;
		public const float ShootRange = 32f * 16f;
		public const float MaxShotAngle = 1.05f;                           // radians from level (60 degrees)
		public const float LevelBand = 0.26f;                              // radians: the level draw frame within 15 degrees
		public const int RaiseTicks = 6, DrawTicks = 36, ReleaseTicks = 12; // the arrow flies DrawTicks in (the telegraph)
		public const int CooldownMin = 45, CooldownRandom = 20;
		public const float ArrowSpeed = 11f;
		public const float ArrowHalf = 14f;                                // the arrow's centre sits this far behind its point

		private static Asset<Texture2D> far, near, glow;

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
		protected override int ExpertContact => 0;
		protected override int ExpertDefense => Defense;
		protected override float KnockbackResist => 0.45f;

		protected override void LoadSheets() {
			far = DepthLayers.RequestOptional(Texture + "_Far");
			near = DepthLayers.RequestOptional(Texture + "_Near");
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void Unload() {
			base.Unload();
			far = near = glow = null;
		}

		public override bool CanHitPlayer(Player target, ref int cooldownSlot) => false;

		protected override void Fight(Player target) {
			KeepBand(target, KeepNear, KeepFar, WalkSpeed, WalkAccel);
			if (IsAuthority && Cooldown <= 0f && Grounded && target != null && Math.Abs(AngleTo(target)) <= MaxShotAngle
				&& InSight(target, Head(0), ShootRange)) {
				Face(target);
				ChangeState(DrawState);
			}
		}

		protected override void Attack(int state, Player target) {
			Run(0, 0f, WalkAccel * 3f, JumpSpeed);
			Face(target);
			if (state == DrawState) {
				if (Timer == RaiseTicks + 1 && !Main.dedServ) {
					SoundEngine.PlaySound(SoundID.Item1 with { Pitch = -0.6f, Volume = 0.45f, MaxInstances = 4 }, NPC.Center);   // the draw
				}
				if (Timer == DrawTicks) {
					Fire(target);                                          // once, on every side (a client may run past it)
				}
				if (IsAuthority && Timer >= DrawTicks) {
					ChangeState(ReleaseState);
				}
				return;
			}
			if (IsAuthority && Timer >= ReleaseTicks) {
				EndAttack(CooldownMin + Main.rand.Next(CooldownRandom));
			}
		}

		/// <summary>The target's angle from the level arrow point, from the facing: negative above, positive below.</summary>
		private float AngleTo(Player target) {
			Vector2 to = target.Center - Head(0);
			return (float)Math.Atan2(to.Y, Math.Abs(to.X) + 0.01f);
		}

		/// <summary>Which draw frame points at the target: 0 level, 1 up, 2 down.</summary>
		private int AimIndex() {
			Player target = Target;
			if (target == null) {
				return 0;
			}
			float angle = AngleTo(target);
			return angle < -LevelBand ? 1 : (angle > LevelBand ? 2 : 0);
		}

		/// <summary>The arrow's point at full draw in aim frame <paramref name="aim"/>, in world space (rig data, mirrored
		/// facing right).</summary>
		private Vector2 Head(int aim) {
			int dir = NPC.direction == 0 ? -1 : NPC.direction;
			int x = aim == 1 ? R.HeadUpX : aim == 2 ? R.HeadDownX : R.HeadLevelX;
			int y = aim == 1 ? R.HeadUpY : aim == 2 ? R.HeadDownY : R.HeadLevelY;
			return NPC.Bottom + new Vector2(x * -dir, y);
		}

		/// <summary>The loose: the twang on every side, the arrow from the server, straight at the target within <see
		/// cref="MaxShotAngle"/> of level, starting where the drawn arrow lay.</summary>
		private void Fire(Player target) {
			int dir = NPC.direction == 0 ? -1 : NPC.direction;
			Vector2 head = Head(AimIndex());
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item5 with { Pitch = -0.2f, Volume = 0.8f, MaxInstances = 4 }, head);
			}
			if (!IsAuthority || target == null || !Collision.CanHitLine(head - new Vector2(1f), 2, 2, target.position, target.width, target.height)) {
				return;
			}
			float angle = MathHelper.Clamp(AngleTo(target), -MaxShotAngle, MaxShotAngle);
			Vector2 unit = new(dir * (float)Math.Cos(angle), (float)Math.Sin(angle));
			SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), head - unit * ArrowHalf, unit * ArrowSpeed, ModContent.ProjectileType<CultistArrow>(),
				ExpertStats.HostileProjectile(NPC, ArrowDamage), 2f, out _);
		}

		protected override int PickFrame() {
			if (State == DrawState) {
				return Timer <= RaiseTicks ? R.Raise : R.Draw + AimIndex();
			}
			if (State == ReleaseState) {
				return R.Release + AimIndex();
			}
			return BaseFrame();
		}
	}
}
