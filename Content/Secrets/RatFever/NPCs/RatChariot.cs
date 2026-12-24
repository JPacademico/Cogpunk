using System;
using Cogpunk.Content.Secrets.RatFever.Projectiles;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Secrets.RatFever.NPCs.RatChariotRigData;

namespace Cogpunk.Content.Secrets.RatFever.NPCs
{
	/// <summary>
	/// Rat Chariot, the strongest of the horde (0.68.0, user: "rat chariot (taking the place of rat thug) that should be a carriage with a rat
	/// and a gatling gun (low acuracy) being dragged by a big rat instead of a horse (it should be the strongest basic enemy of the event, and
	/// it does not need to stop to shoot)"; redrawn in 0.69.0: "his legs are high and looking more like a horse than a rat, also the rat on the
	/// machinegun is visualy confusing and does not look like a rat"). A grey war rat pulls it at its target and <see cref="Overshoot"/> px past, brakes, rears round and
	/// comes back; all the while the gunner behind it turns his gatling gun on the target, spins it up for <see cref="SpinUpTicks"/> ticks (the
	/// warning) and fires for <see cref="BurstTicks"/>, a round every <see cref="ShotEvery"/> ticks, each up to <see cref="Spread"/> radians
	/// off. He shoots backwards as well.
	/// <para>The puller, the cart and the gunner are drawn apart, each on its own ground (<see cref="RatGround.SurfaceAt"/>), a shaft between
	/// them. <c>ai[2]</c> is the gun's clock (under 0 it cools, over 0 it spins up, then fires), <c>ai[3]</c> the turn (1 braking, under 0
	/// rearing); the server decides, every side runs them.</para>
	/// </summary>
	[LegacyName("RatThug")]
	public class RatChariot : RatFeverRat
	{
		public const int Life = 1400, ContactDamage = 92, Defense = 24;   // Expert (between the Pirate Corsair, 900 / 100 / 22, and the Pirate Captain, 6000 / 140 / 30)
		public const int Width = 90, Height = 54;                        // 0.69.0 (user: "a bit smaller"); 104 x 58 before
		public const float Speed = 5.6f, Accel = 0.12f, Brake = 0.24f, JumpSpeed = 8.6f;
		public const float Overshoot = 17f * 16f;
		public const int RearTicks = 16, BlockedTicks = 80;
		public const int SpinUpTicks = 28, BurstTicks = 84, ShotEvery = 6, CoolTicks = 80, FirstCool = 50;
		public const float Range = 46f * 16f, Spread = 0.19f, AimTurn = 4f;      // 11 degrees either way
		public new const float FleeSpeed = 7.4f;
		public const float FleeRange = 90f * 16f;

		private static Asset<Texture2D> far, near, cartBack, cartFront, gunner;
		private static readonly string[] GorePieces = { "RatChariot_GoreHead", "RatChariot_GoreWheel", "RatChariot_GoreGun", "RatChariot_GoreGunner" };

		private ref float GunClock => ref NPC.ai[2];
		private ref float Turning => ref NPC.ai[3];
		private int blocked;                                             // server: ticks it has got nowhere

		// every side
		private int gunSide = -1;                                        // the way the gun points
		private float aim = -5f;                                         // degrees down from level
		private float pullerDrop, cartDrop;                              // px each stands under (over) the hitbox's bottom
		// clients
		private float rolled, spin, spinSpeed;

		protected override int CellWidth => R.CellWidth;
		protected override int CellHeight => R.CellHeight;
		protected override int OriginX => R.OriginX;
		protected override int OriginY => R.OriginY;
		protected override int FrameCount => R.Frames;
		protected override int Columns => R.Columns;
		protected override Asset<Texture2D> FarSheet => far;
		protected override Asset<Texture2D> NearSheet => near;
		protected override Asset<Texture2D> GlowSheet => null;
		protected override string[] Pieces => GorePieces;
		protected override (int, int, int) Gait => (R.Run, R.RunFrames, R.Cycle);
		protected override (int, int) IdleFrames => (R.Idle, R.IdleFrames);

		protected override void LoadSheets() {
			far = Sheet("_Far");
			near = Sheet("_Near");
			cartBack = Sheet("_CartBack");
			cartFront = Sheet("_CartFront");
			gunner = Sheet("_Gunner");
		}

		public override void Unload() {
			far = near = cartBack = cartFront = gunner = null;
		}

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			NPCID.Sets.NPCBestiaryDrawOffset[Type] = new NPCID.Sets.NPCBestiaryDrawModifiers() {
				Scale = 0.55f,
				PortraitScale = 0.75f,
				Position = new Vector2(2f, 10f),
				PortraitPositionYOverride = 6f,
				Velocity = 1f,
			};
		}

		public override void SetDefaults() {
			NPC.width = Width;
			NPC.height = Height;
			BaseDefaults(Life, ContactDamage, Defense, 0f, 2500f);
			NPC.npcSlots = 2f;
			NPC.HitSound = SoundID.NPCHit4 with { Pitch = 0.2f, Volume = 0.7f, PitchVariance = 0.2f };
			GunClock = -FirstCool;
		}

		// ---- driving -----------------------------------------------------------------------------------------------------------------

		protected override void UpdateRat(Player target, float dx, int dir) {
			if (NPC.direction == 0) {
				NPC.direction = dir;
			}
			if (IsAuthority) {
				Drive(dx);
			}
			if (Turning > 0f) {
				Run(0, 0f, Brake, JumpSpeed);
			}
			else if (Turning < 0f) {
				Turning++;
				Run(0, 0f, Brake, JumpSpeed);
			}
			else {
				Run(NPC.direction, Speed, Accel, JumpSpeed);
			}
			NPC.spriteDirection = NPC.direction;
			Settle();
			Shoot(target);
		}

		/// <summary>Server: far enough past its target, or stopped by something it can't jump: brakes, and once it stands, swings round.</summary>
		private void Drive(float dx) {
			float speed = Math.Abs(NPC.velocity.X);
			if (Turning > 0f) {
				if (speed < 0.6f && Grounded) {
					NPC.direction = -NPC.direction;
					Turning = -RearTicks;
					NPC.netUpdate = true;
				}
				return;
			}
			if (Turning < 0f || !Grounded) {
				return;
			}
			blocked = speed < 0.5f ? blocked + 1 : 0;
			float ahead = dx * NPC.direction;
			if (ahead < -Overshoot || ahead < 0f && NPC.collideX || blocked > BlockedTicks) {
				blocked = 0;
				Turning = 1f;
				NPC.netUpdate = true;
			}
		}

		/// <summary>Every side: the war rat's feet and the wheel each find their own ground.</summary>
		private void Settle() {
			float y = NPC.Bottom.Y;
			int m = -NPC.direction;
			float a = Grounded ? RatGround.SurfaceAt(NPC.Center.X + R.PullerX * m, y) - y : 0f, b = Grounded ? RatGround.SurfaceAt(NPC.Center.X + R.CartX * m, y) - y : 0f;
			pullerDrop += (MathHelper.Clamp(a, -28f, 36f) - pullerDrop) * 0.3f;
			cartDrop += (MathHelper.Clamp(b, -28f, 36f) - cartDrop) * 0.3f;
			if (Main.dedServ) {
				return;
			}
			rolled += NPC.velocity.X * NPC.direction;
			if (Grounded && Math.Abs(NPC.velocity.X) > 2.5f && Main.rand.NextBool(3)) {
				RatGround.Dirt(NPC.Bottom + new Vector2(R.CartX * m, cartDrop), 1, 8f, 1.8f);
			}
			if (Turning > 0f && Main.rand.NextBool(2)) {
				RatGround.Dirt(NPC.Bottom + new Vector2((R.PullerX - 16f) * m, pullerDrop), 2, 12f, 2.4f);
			}
			if (Main.GameUpdateCount % 7 == 0 && CogpunkClientConfig.RollEffect()) {                     // the boiler's stack
				Vector2 stack = NPC.Bottom + new Vector2((R.CartX + R.StackX) * m, cartDrop + R.StackY);
				if (SafeSpawn.TryNewDust(stack - new Vector2(4f, 6f), 8, 6, DustID.Smoke, out Dust d, 0f, -1f, 110, default, 1.1f)) {
					d.velocity = new Vector2(NPC.velocity.X * 0.2f, -Main.rand.NextFloat(0.6f, 1.4f));
				}
			}
		}

		/// <summary>The gun's pivot in the world.</summary>
		private Vector2 Pivot => NPC.Bottom + new Vector2((R.CartX + R.PivotX) * -NPC.direction, cartDrop + R.PivotY);

		private int AimCell => Math.Clamp((int)MathF.Round((aim - R.AimMin) / R.AimStep), 0, R.Aims - 1);

		/// <summary>The muzzle, for the cell drawn.</summary>
		private Vector2 Muzzle => Pivot + new Vector2(R.MuzzleX[AimCell] * -gunSide, R.MuzzleY[AimCell]);

		/// <summary>Every side follows the target with the gun and runs its clock; the server starts a burst and fires it.</summary>
		private void Shoot(Player target) {
			Vector2 pivot = Pivot;
			if (target != null) {
				Vector2 to = target.Center - pivot;
				if (Math.Abs(to.X) > 24f) {
					gunSide = to.X > 0f ? 1 : -1;
				}
				float want = MathHelper.ToDegrees(MathF.Atan2(to.Y, Math.Max(12f, Math.Abs(to.X))));
				if (float.IsFinite(want)) {
					aim += MathHelper.Clamp(MathHelper.Clamp(want, R.AimMin, R.AimMax) - aim, -AimTurn, AimTurn);
				}
			}
			if (GunClock < 0f) {
				GunClock++;
			}
			else if (GunClock > 0f) {
				GunClock++;
			}
			else if (IsAuthority && target != null && Vector2.DistanceSquared(target.Center, pivot) < Range * Range
				&& Collision.CanHitLine(pivot - new Vector2(4f), 8, 8, target.position, target.width, target.height)) {
				GunClock = 1f;
				NPC.netUpdate = true;
			}
			int fired = (int)GunClock - SpinUpTicks;
			bool firing = fired >= 0 && GunClock > 0f, shot = firing && fired % ShotEvery == 0;
			if (IsAuthority && shot) {
				float angle = MathHelper.ToRadians(aim) + Main.rand.NextFloat(-Spread, Spread);
				Vector2 way = new(MathF.Cos(angle) * gunSide, MathF.Sin(angle));
				SafeSpawn.TryNewProjectile(NPC.GetSource_FromAI(), Muzzle, way * RatBullet.Speed, ModContent.ProjectileType<RatBullet>(),
					ExpertStats.HostileProjectile(NPC, RatBullet.HitDamage), 0f, out _, Main.myPlayer);
			}
			if (GunClock >= SpinUpTicks + BurstTicks) {
				GunClock = -CoolTicks;
			}
			if (Main.dedServ) {
				return;
			}
			spinSpeed = MathHelper.Clamp(spinSpeed + (GunClock > 0f ? 1f / SpinUpTicks : -0.02f), 0f, 1f);
			spin += spinSpeed * 0.7f;
			if (GunClock is > 0f and <= SpinUpTicks && (int)GunClock % 7 == 1) {
				SoundEngine.PlaySound(SoundID.Item22 with { Pitch = -0.4f + GunClock / SpinUpTicks * 0.9f, Volume = 0.55f, MaxInstances = 4 }, pivot);
			}
			if (shot) {
				SoundEngine.PlaySound(SoundID.Item11 with { Pitch = 0.15f, PitchVariance = 0.15f, Volume = 0.55f, MaxInstances = 6 }, pivot);
				Lighting.AddLight(Muzzle, 0.9f, 0.6f, 0.2f);
				for (int k = 0; k < 2 && CogpunkClientConfig.RollEffect(); k++) {
					if (SafeSpawn.TryNewDust(Muzzle - new Vector2(4f), 8, 8, DustID.Torch, out Dust d)) {
						d.velocity = new Vector2(gunSide * Main.rand.NextFloat(1f, 3f), Main.rand.NextFloat(-1f, 1f)) + NPC.velocity * 0.5f;
						d.noGravity = true;
					}
				}
			}
		}

		// ---- running for it -------------------------------------------------------------------------------------------------------------

		/// <summary>It doesn't dig: it drives off, and is gone once nobody can see it (or in a cloud of its own dust, if somebody keeps up).</summary>
		protected override void Flee() {
			GunClock = -CoolTicks;
			Turning = 0f;
			int nearest = Player.FindClosest(NPC.position, NPC.width, NPC.height);
			Player player = nearest >= 0 && nearest < Main.maxPlayers && Main.player[nearest].active ? Main.player[nearest] : null;
			if (Timer <= 1f && player != null) {
				NPC.direction = player.Center.X > NPC.Center.X ? -1 : 1;
			}
			Run(NPC.direction, FleeSpeed, Accel * 1.6f, JumpSpeed);
			NPC.spriteDirection = NPC.direction;
			Settle();
			bool late = Timer >= FleeLimit - 8f;
			if (late && !Main.dedServ) {
				for (int k = 0; k < 4; k++) {
					SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, DustID.Smoke, out _, 0f, -1f, 100, default, 1.8f);
				}
			}
			if (IsAuthority && (Timer >= FleeLimit || Timer > 60f && (player == null || Vector2.DistanceSquared(player.Center, NPC.Center) > FleeRange * FleeRange))) {
				Vanish();
			}
		}

		protected override int PickRatFrame() {
			if (Turning != 0f) {
				return R.Turn + (Turning > 0f ? 0 : 1);
			}
			return Grounded ? GaitFrame() : R.Air + (NPC.velocity.Y < 0f ? 0 : 1);
		}

		public override void HitEffect(NPC.HitInfo hit) {
			base.HitEffect(hit);
			if (Main.dedServ || NPC.life > 0) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item14 with { Volume = 0.8f }, NPC.Center);                      // the boiler goes
			for (int k = 0; k < 22; k++) {
				if (SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, k % 3 == 0 ? DustID.Torch : k % 3 == 1 ? DustID.Smoke : DustID.WoodFurniture, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(4f, 4f) - Vector2.UnitY;
					d.scale = 1.4f;
				}
			}
		}

		// ---- drawing --------------------------------------------------------------------------------------------------------------------

		private static Vector2 Snap(Vector2 v, bool whole) => whole ? new Vector2(DepthLayers.Snap(v.X), DepthLayers.Snap(v.Y)) : new Vector2(MathF.Round(v.X), MathF.Round(v.Y));

		private static readonly Color ShaftLit = new(180, 116, 60), ShaftDark = new(110, 60, 30), ShaftLine = new(40, 21, 14);

		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			bool dummy = NPC.IsABestiaryIconDummy;
			float s = dummy ? NPC.scale : 1f;
			int frame = dummy ? 0 : Frame, sink = GroundContact.Sink(Type, frame), m = NPC.spriteDirection == 1 ? -1 : 1;
			bool flip = m < 0;
			Color light = NPC.GetAlpha(drawColor);
			Vector2 foot = NPC.Bottom - screenPos + new Vector2(0f, NPC.gfxOffY);
			int bounce = !dummy && Grounded && Math.Abs(NPC.velocity.X) > 3f && (int)(rolled / 30f) % 2 != 0 ? -2 : 0;
			Vector2 puller = Snap(foot + new Vector2(R.PullerX * m, pullerDrop + sink) * s, !dummy);
			Vector2 cart = Snap(foot + new Vector2(R.CartX * m, cartDrop + CartSink + bounce) * s, !dummy);
			int wheel = ((-(int)MathF.Floor(rolled / R.WheelStep)) % R.CartFrames + R.CartFrames) % R.CartFrames;
			int flame = (int)(Main.GameUpdateCount / 6 % R.CartFrames);                       // the engine's fire, on the cart's back sheet
			void Cart(Asset<Texture2D> sheet, int cell) {
				if (sheet?.IsLoaded == true) {
					DepthLayers.DrawCell(spriteBatch, sheet.Value, cell, R.CartColumns, R.CartCellWidth, R.CartCellHeight, 2, R.CartOriginX, R.CartOriginY, cart, 0, light, flip, s, whole: true);
				}
			}
			void Rat(Texture2D sheet, Color tint) {
				if (sheet != null) {
					DepthLayers.DrawCell(spriteBatch, sheet, frame, R.Columns, R.CellWidth, R.CellHeight, 2, R.OriginX, R.OriginY, puller, 0, tint, flip, s, sink);
				}
			}
			Cart(cartBack, flame);
			if (gunner?.IsLoaded == true) {
				int side = dummy ? NPC.spriteDirection : gunSide, row = (int)spin % R.Spins;
				DepthLayers.DrawCell(spriteBatch, gunner.Value, row * R.Aims + AimCell, R.Aims, R.GunnerCellWidth, R.GunnerCellHeight, 2, R.GunnerOriginX, R.GunnerOriginY,
					cart + new Vector2(R.PivotX * m, R.PivotY) * s, 0, light, side == 1, s, whole: true);
			}
			Rat(far?.Value, DepthLayers.Tint(light, DepthLayers.Far));
			Rat(TextureAssets.Npc[Type].Value, light);
			Shaft(spriteBatch, puller + new Vector2(R.ShaftRatX * m, R.ShaftRatY) * s, cart + new Vector2(R.ShaftCartX * m, R.ShaftCartY) * s, light, s);
			Cart(cartFront, wheel);
			Rat(near?.Value, light);
			return false;
		}

		public const int CartSink = 2;                                    // px: the wheel bites into the ground as feet do

		/// <summary>The shaft from the war rat's girth to the cart, in steps of whole art pixels whatever the slope between them.</summary>
		private static void Shaft(SpriteBatch sb, Vector2 a, Vector2 b, Color light, float s) {
			if (a.X > b.X) {
				(a, b) = (b, a);
			}
			Texture2D px = TextureAssets.MagicPixel.Value;
			float length = Math.Max(1f, b.X - a.X), step = 4f * s;
			for (float x = 0f; x < length && x < 120f; x += step) {
				float y = MathF.Round(MathHelper.Lerp(a.Y, b.Y, x / length) / (2f * s)) * 2f * s;
				int left = (int)(a.X + x), top = (int)y, wide = (int)Math.Ceiling(step), one = Math.Max(1, (int)(2f * s));
				sb.Draw(px, new Rectangle(left, top - one, wide, one), light.MultiplyRGB(ShaftLine));
				sb.Draw(px, new Rectangle(left, top, wide, one), light.MultiplyRGB(ShaftLit));
				sb.Draw(px, new Rectangle(left, top + one, wide, one), light.MultiplyRGB(ShaftDark));
				sb.Draw(px, new Rectangle(left, top + one * 2, wide, one), light.MultiplyRGB(ShaftLine));
			}
		}
	}
}
