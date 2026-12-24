using System;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using R = Cogpunk.Content.Secrets.RatFever.NPCs.RatTunnelerRigData;

namespace Cogpunk.Content.Secrets.RatFever.NPCs
{
	/// <summary>
	/// Rat Tunneler: a rat in a miner's helmet with a drill for a spear. He walks behind it; every <see cref="DigCooldown"/> ticks, on
	/// ground he can bite into, he turns the drill down and is gone (<see cref="DigTicks"/>), runs under the floor in a trail of thrown
	/// earth to under where his target stood, rumbles there for <see cref="RumbleTicks"/> ticks (the warning: the ground shakes and
	/// spits), and comes up through it drill first (<see cref="BurstDamage"/>, and it throws you).
	/// <para><c>ai[0]</c>/<c>ai[1]</c> state and timer, <c>ai[2]</c> the cooldown on foot, and under the ground <c>ai[2]</c>/<c>ai[3]</c>
	/// the point he comes up at (px, his feet). The server picks it (<see cref="PickExit"/>); every side moves him there. Nothing hits
	/// him while he is under.</para>
	/// </summary>
	public class RatTunneler : RatFeverRat
	{
		private enum Phase { Walk, Dig, Under, Rumble, Burst }

		public const int Life = 780, ContactDamage = 72, Defense = 28;   // Expert (between the Corsair, 900 / 100 / 22, and the Possessed Armor, 520 / 110 / 28)
		public const int BurstDamage = 108;
		public const int Width = 30, Height = 52;                        // 0.69.0 (user: "a bit smaller"); 34 x 60 before
		public const float KnockbackResist = 0.2f;
		public const float WalkSpeed = 2f, WalkAccel = 0.09f, JumpSpeed = 7.5f;
		public const int DigTicks = 26, RumbleTicks = 34, DigCooldown = 200, FirstDig = 70, BurstMax = 90;
		public const float DigRangeMin = 7f * 16f, DigRange = 60f * 16f, DigRise = 24f * 16f;
		public const float TunnelSpeed = 11f, BurstSpeed = 8.6f;
		public const int TunnelMin = 14, TunnelMax = 80;
		public const int ExitTiles = 5;

		private static Asset<Texture2D> far, near, glow;
		private static readonly string[] GorePieces = { "RatTunneler_GoreHead", "RatTunneler_GoreDrill" };
		private static readonly SoundStyle Drill = SoundID.Item22 with { Volume = 0.7f, PitchVariance = 0.1f, MaxInstances = 4 };

		private Phase CurrentPhase => (Phase)State;
		private ref float Cooldown => ref NPC.ai[2];
		private Vector2 Exit => new(NPC.ai[2], NPC.ai[3]);
		private Vector2 tunnelFrom;                                      // every side: his feet when he went under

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

		private bool Hidden => CurrentPhase is Phase.Under or Phase.Rumble && !Fleeing;

		protected override bool Underground => Hidden;

		protected override void UpdateRat(Player target, float dx, int dir) {
			bool under = Hidden;
			NPC.noGravity = NPC.noTileCollide = NPC.dontTakeDamage = under;
			switch (CurrentPhase) {
				case Phase.Dig:
					NPC.velocity.X *= 0.6f;
					if (!Main.dedServ) {
						if (Timer % 9f == 1f) {
							SoundEngine.PlaySound(Drill, NPC.Center);
						}
						RatGround.Dirt(NPC.Bottom + new Vector2(NPC.spriteDirection * 14f, 0f), 2, 14f, 4.5f);
					}
					if (IsAuthority && Timer >= DigTicks) {
						Vector2 exit = PickExit(target);
						ChangeState((int)Phase.Under);
						NPC.ai[2] = exit.X;
						NPC.ai[3] = exit.Y;
					}
					break;
				case Phase.Under:
					if (Timer <= 1f || tunnelFrom == Vector2.Zero) {
						tunnelFrom = NPC.Bottom;
					}
					NPC.velocity = Vector2.Zero;
					float length = Math.Clamp(Vector2.Distance(tunnelFrom, Exit) / TunnelSpeed, TunnelMin, TunnelMax);
					Vector2 feet = Vector2.Lerp(tunnelFrom, Exit, MathHelper.Clamp(Timer / length, 0f, 1f));
					NPC.Bottom = feet;
					NPC.direction = NPC.spriteDirection = Exit.X >= tunnelFrom.X ? 1 : -1;
					if (!Main.dedServ && Timer % 2f == 0f && RatGround.TryFloor(feet - new Vector2(0f, 96f), 2, 2, out Vector2 above)) {
						RatGround.Dirt(above, 2, 8f, 3f);
					}
					if (IsAuthority && Timer >= length) {
						Vector2 keep = Exit;
						ChangeState((int)Phase.Rumble);
						NPC.ai[2] = keep.X;
						NPC.ai[3] = keep.Y;
					}
					break;
				case Phase.Rumble:
					NPC.velocity = Vector2.Zero;
					NPC.Bottom = Exit;
					if (!Main.dedServ) {
						if (Timer % 10f == 1f) {
							SoundEngine.PlaySound(Drill with { Pitch = Timer / RumbleTicks * 0.4f }, NPC.Center);
						}
						RatGround.Dirt(Exit, 1 + (int)(Timer / 14f), 10f + Timer * 0.35f, 3f + Timer * 0.08f);
					}
					if (IsAuthority && Timer >= RumbleTicks) {
						NPC.velocity = new Vector2(0f, -BurstSpeed);
						ChangeState((int)Phase.Burst);
						Cooldown = DigCooldown;
						NPC.ai[3] = 0f;
					}
					break;
				case Phase.Burst:
					if (Timer == 1f && !Main.dedServ) {
						SoundEngine.PlaySound(SoundID.Item14 with { Volume = 0.5f, Pitch = 0.3f, MaxInstances = 3 }, NPC.Center);
						RatGround.Dirt(NPC.Bottom, 14, 20f, 7f);
					}
					if (IsAuthority && ((Timer > 6f && Grounded) || Timer >= BurstMax)) {
						ChangeState((int)Phase.Walk);
						Cooldown = DigCooldown;
					}
					break;
				default:
					if (Cooldown > 0f) {
						Cooldown--;
					}
					Run(target != null ? dir : 0, WalkSpeed, WalkAccel, JumpSpeed);
					FaceMotion(dir);
					if (!Main.dedServ) {
						Lighting.AddLight(NPC.Bottom + new Vector2(NPC.spriteDirection == 1 ? -R.LampX : R.LampX, R.LampY), 0.7f, 0.55f, 0.25f);
					}
					if (IsAuthority && Grounded && Cooldown <= 0f && Timer > FirstDig && CanDig(target, dx)) {
						NPC.direction = NPC.spriteDirection = dir;
						ChangeState((int)Phase.Dig);
					}
					break;
			}
		}

		/// <summary>Server: a target worth the trip, and solid ground (no platform) under his feet.</summary>
		private bool CanDig(Player target, float dx) {
			if (target == null || Math.Abs(dx) < DigRangeMin && Math.Abs(target.Center.Y - NPC.Center.Y) < 80f || Math.Abs(dx) > DigRange
				|| Math.Abs(target.Center.Y - NPC.Center.Y) > DigRise) {
				return false;
			}
			return SpawnSpots.IsSolid((int)(NPC.Center.X / 16f), (int)((NPC.Bottom.Y + 4f) / 16f));
		}

		/// <summary>Server: the floor under his target with room for him over it, at most <see cref="ExitTiles"/> columns to a side; none:
		/// where he went in.</summary>
		private Vector2 PickExit(Player target) {
			if (target != null) {
				for (int k = 0; k <= ExitTiles * 2; k++) {
					int column = k % 2 == 0 ? k / 2 : -(k / 2 + 1);
					if (RatGround.TryFloor(target.Bottom + new Vector2(column * 16f, -40f), Width, Height, out Vector2 floor)) {
						return floor;
					}
				}
			}
			return NPC.Bottom;
		}

		public override bool CanHitPlayer(Player target, ref int cooldownSlot) => !Hidden && base.CanHitPlayer(target, ref cooldownSlot);

		public override bool? CanBeHitByItem(Player player, Item item) => Hidden ? false : null;

		public override bool? CanBeHitByProjectile(Projectile projectile) => Hidden ? false : null;

		/// <summary>Coming up drill first he hits much harder, and throws whoever stood on him.</summary>
		public override void ModifyHitPlayer(Player target, ref Player.HurtModifiers modifiers) {
			if (CurrentPhase == Phase.Burst) {
				modifiers.SourceDamage *= BurstDamage / (float)ContactDamage;
				modifiers.Knockback *= 1.6f;
			}
		}

		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			return !Hidden || NPC.IsABestiaryIconDummy ? base.PreDraw(spriteBatch, screenPos, drawColor) : false;
		}

		public override bool? DrawHealthBar(byte hbPosition, ref float scale, ref Vector2 position) => Hidden ? false : null;

		protected override int Buried => CurrentPhase == Phase.Dig && !Fleeing
			? (int)(MathHelper.Clamp((Timer - DigTicks * 0.4f) / (DigTicks * 0.6f), 0f, 1f) * CellHeight) & ~1 : base.Buried;

		protected override int PickRatFrame() {
			int t = (int)Timer;
			switch (CurrentPhase) {
				case Phase.Dig:
					return R.Dig + (t <= 5 ? 0 : t <= 9 ? 1 : 2 + t / 3 % 2);
				case Phase.Burst:
					return R.Burst + (NPC.velocity.Y < -1.5f ? t / 3 % 2 : NPC.velocity.Y < 2.5f ? 2 : 3);
			}
			return Grounded ? GaitFrame() : R.Burst + 3;
		}
	}
}
