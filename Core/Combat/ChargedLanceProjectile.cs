using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// A held lance with the Tetanus's moveset (ExampleMod 1.4.4 <c>ExampleSpearProjectile</c>; moved out of the Tetanus in 0.38.0
	/// so the Stingspear shares it: user, "same moveset as "tetanus" spear (also the charged attack)"). A left click thrusts out
	/// and back (a hit each way), aimed at the cursor in any direction; holding the right button draws it back and charges in
	/// <see cref="ChargeStepTicks"/> steps of +<see cref="ChargeStepPercent"/>% up to <see cref="MaxChargeSteps"/>, released as a
	/// lunge that also hits out and back. The owner keeps the lance on the cursor, synced only when the aim has moved more than
	/// <see cref="AimResync"/> radians.
	/// <para><c>ai[0]</c> = mode, <c>ai[1]</c> = charge ticks, <c>ai[2]</c> = time in the current mode; every side counts them,
	/// the owner decides the aim and the release and syncs only then (and when the aim moves).</para>
	/// <para>A lance says which item holds it (<see cref="LanceItemType"/>), its reach, its look (the sprite points right, the needle
	/// point at its right end; an optional glow sheet of <see cref="GlowFrames"/> and the lunge's flash ring) and what its hits do
	/// (<see cref="ModifyLanceHit"/>, <see cref="OnLanceHit"/>). <see cref="TipHit"/> tells whether a target is touched by the
	/// lance's last <see cref="TipLength"/> px.</para>
	/// </summary>
	public abstract class ChargedLanceProjectile : CogpunkProjectile
	{
		public const float Quick = 0f, Charging = 1f, Thrust = 2f;
		public const float ReachMin = 72f;               // tip distance from the player's centre at rest (the hand on the grip)
		public const float DrawBack = 14f;               // how far the charge pulls the lance back
		public const float QuickOut = 0.38f;             // fraction of the use spent punching out
		public const float QuickHold = 0.1f;
		public const int ThrustTicks = 22;
		public const float ThrustOut = 0.27f, ThrustHold = 0.33f;
		public const float AimResync = 0.03f;            // radians the aim must move before the owner syncs it
		public const int GlowFrames = 6;

		// what a lance defines
		/// <summary>The item that holds it: the lance is put away when another is held.</summary>
		protected abstract int LanceItemType { get; }
		protected abstract float ReachTiles { get; }
		/// <summary>How far a lunge goes, by what was stored; as far as a thrust, unless a lance says otherwise.</summary>
		protected virtual float LungeTiles => ReachTiles;
		/// <summary>Where the point is at rest, px from the player's middle.</summary>
		protected virtual float RestReach => ReachMin;
		protected abstract int ChargeStepTicks { get; }
		protected abstract int ChargeStepPercent { get; }
		protected abstract int MaxChargeSteps { get; }
		/// <summary>Its glow sheet (<see cref="GlowFrames"/> frames, 2 px apart) and the lunge's flash ring (5 square frames); null: none.</summary>
		protected abstract Asset<Texture2D> Glow { get; }
		protected abstract Asset<Texture2D> Flash { get; }
		/// <summary>Sprite length (2x art), the needle point at the right end. A lance that slides out of itself says how long it is now, by <see cref="TipDistance"/>.</summary>
		protected virtual float Length => 112f;
		protected virtual float ShaftWidth => 10f;
		/// <summary>The hand covers the butt: it doesn't hit.</summary>
		protected virtual float GripInset => 14f;
		/// <summary>How much of the lance, from its point, counts as the tip (<see cref="TipHit"/>).</summary>
		protected virtual float TipLength => 24f;
		/// <summary>The effects' dusts: the charge's motes, its steps' sparks, the full charge's sparks, a hit's two dusts.</summary>
		protected virtual int MoteDust => DustID.Copper;
		protected virtual int StepDust => DustID.Enchanted_Gold;
		protected virtual int FullDust => DustID.PurpleTorch;
		protected virtual int HitDustA => DustID.Copper;
		protected virtual int HitDustB => DustID.Iron;

		/// <summary>Anything a lance adds to a hit's numbers (the owner's client, where the hit is worked out).</summary>
		protected virtual void ModifyLanceHit(NPC target, ref NPC.HitModifiers modifiers) {
		}

		/// <summary>What a lance's hit does (a debuff; the owner's client).</summary>
		protected virtual void OnLanceHit(NPC target, NPC.HitInfo hit, int damageDone) {
		}

		private ref float Mode => ref Projectile.ai[0];
		private ref float ChargeTicks => ref Projectile.ai[1];
		private ref float ModeTimer => ref Projectile.ai[2];

		// localAI (not synced): [0] returning (immunity cleared); [1] quick: duration; [2] last step announced (client effects).
		private ref float Returning => ref Projectile.localAI[0];
		private ref float Duration => ref Projectile.localAI[1];
		private ref float StepShown => ref Projectile.localAI[2];

		private float lastSyncedAim;
		private float tipDistance;

		private float ReachMax => ReachTiles * 16f;

		/// <summary>How far the point is from the player's middle now; whether it is held back and charged, whether this is a lunge, and for how long; whether it is on its way back.</summary>
		protected float TipDistance => tipDistance;
		protected bool Charges => Mode == Charging;
		protected bool Lunges => Mode == Thrust;
		protected int ModeTicks => (int)ModeTimer;
		protected bool ComesBack => Returning != 0f;

		public int ChargeSteps => Math.Min(MaxChargeSteps, (int)ChargeTicks / Math.Max(1, ChargeStepTicks));

		public float DamageMultiplier => Mode == Thrust ? 1f + ChargeSteps * ChargeStepPercent / 100f : 1f;

		/// <summary>Missing art never blocks loading: the effect is simply not drawn.</summary>
		public static Asset<Texture2D> TryRequest(string path) {
			return !Main.dedServ && ModContent.HasAsset(path) ? ModContent.Request<Texture2D>(path) : null;
		}

		public override void SetDefaults() {
			Projectile.width = 16;
			Projectile.height = 16;
			Projectile.aiStyle = -1;
			Projectile.friendly = true;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.DamageType = DamageClass.Melee;
			Projectile.ownerHitCheck = true;             // no hits through walls
			Projectile.hide = true;                      // drawn by the player as heldProj
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;         // once per NPC (until the quick thrust turns around)
			Projectile.timeLeft = 60;                    // refreshed every tick while it lives
		}

		public override void AI() {
			if (Projectile.owner < 0 || Projectile.owner >= Main.maxPlayers) {
				Projectile.Kill();
				return;
			}
			Player player = Main.player[Projectile.owner];
			if (!player.active || player.dead || player.CCed || player.noItems || player.HeldItem.type != LanceItemType) {
				Projectile.Kill();
				return;
			}
			Projectile.timeLeft = 60;
			player.heldProj = Projectile.whoAmI;
			ModeTimer++;
			if (Mode == Charging) {
				UpdateCharge(player);
			}
			else {
				FollowAim(player);
			}
			Projectile.velocity = Projectile.velocity.SafeNormalize(Vector2.UnitX * player.direction);
			float progress;
			if (Mode == Quick) {
				if (Duration == 0f) {
					Duration = Math.Max(2, player.itemAnimationMax);
					if (!Main.dedServ) {
						SoundEngine.PlaySound(SoundID.Item1 with { Pitch = 0.3f }, player.Center);
					}
				}
				progress = ModeTimer / Duration;
				if (progress >= 1f) {
					Projectile.Kill();
					return;
				}
				if (progress >= QuickOut + QuickHold && Returning == 0f) {
					Returning = 1f;
					Array.Clear(Projectile.localNPCImmunity);   // second hit on the way back
				}
				tipDistance = MathHelper.Lerp(RestReach, ReachMax, Extension(progress, QuickOut, QuickHold));
			}
			else if (Mode == Thrust) {
				progress = ModeTimer / ThrustTicks;
				if (progress >= 1f) {
					Projectile.Kill();
					return;
				}
				if (ModeTimer == 1f && !Main.dedServ) {
					ReleaseEffects(player);
				}
				if (progress >= ThrustOut + ThrustHold && Returning == 0f) {
					Returning = 1f;
					Array.Clear(Projectile.localNPCImmunity);   // the lunge hits again on the way back
				}
				tipDistance = MathHelper.Lerp(RestReach - DrawBack, LungeTiles * 16f, Extension(progress, ThrustOut, ThrustHold));
			}
			else {
				tipDistance = RestReach - DrawBack * MathHelper.Clamp(ModeTimer / 12f, 0f, 1f);
			}
			if (Mode != Quick) {
				player.itemAnimation = player.itemTime = 2;   // keep holding the lance while charging and lunging
			}
			Projectile.Center = player.MountedCenter + Projectile.velocity * (tipDistance - Length * 0.5f);
			Projectile.rotation = Projectile.velocity.ToRotation();
			Projectile.direction = Projectile.velocity.X >= 0f ? 1 : -1;
			player.ChangeDir(Projectile.direction);
			player.itemRotation = (Projectile.velocity * player.direction).ToRotation();
			if (!Main.dedServ) {
				Effects(player);
			}
		}

		/// <summary>0 at rest, 1 fully out: a sharp punch out (cubic ease-out) over <paramref name="outPart"/> of the use, a
		/// hold of <paramref name="hold"/>, then a smooth return.</summary>
		private static float Extension(float progress, float outPart, float hold) {
			if (progress < outPart) {
				float u = 1f - progress / outPart;
				return 1f - u * u * u;
			}
			if (progress < outPart + hold) {
				return 1f;
			}
			float back = (progress - outPart - hold) / (1f - outPart - hold);
			return 1f - MathHelper.SmoothStep(0f, 1f, back);
		}

		/// <summary>Every side counts the charge; the owner aims and decides the release (synced on change only).</summary>
		private void UpdateCharge(Player player) {
			int cap = MaxChargeSteps * ChargeStepTicks;
			if (ChargeTicks < cap) {
				ChargeTicks++;
			}
			if (Projectile.owner != Main.myPlayer) {
				return;
			}
			FollowAim(player);
			if (!player.controlUseTile) {
				Mode = Thrust;                             // let go: lunge with what was stored
				ModeTimer = 0f;
				Projectile.netUpdate = true;
			}
		}

		/// <summary>Owner: the lance points at the cursor, whatever the direction (synced only when it has moved).</summary>
		private void FollowAim(Player player) {
			if (Projectile.owner != Main.myPlayer) {
				return;
			}
			Vector2 fallback = Projectile.velocity.SafeNormalize(Vector2.UnitX * player.direction);
			Vector2 aim = (Main.MouseWorld - player.MountedCenter).SafeNormalize(fallback);
			Projectile.velocity = aim;
			float angle = aim.ToRotation();
			if (Math.Abs(MathHelper.WrapAngle(angle - lastSyncedAim)) > AimResync) {
				lastSyncedAim = angle;
				Projectile.netUpdate = true;
			}
		}

		public override bool? CanDamage() => Mode != Charging ? null : false;

		protected Vector2 TipWorld => Projectile.Center + Projectile.velocity * (Length * 0.5f);

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			Vector2 tip = TipWorld;
			Vector2 grip = Projectile.Center - Projectile.velocity * (Length * 0.5f - GripInset);
			float collisionPoint = 0f;
			return Collision.CheckAABBvLineCollision(targetHitbox.TopLeft(), targetHitbox.Size(), grip, tip, ShaftWidth, ref collisionPoint);
		}

		/// <summary>The target's box is touched by the lance's last <see cref="TipLength"/> px (its point).</summary>
		protected bool TipHit(NPC target) {
			Vector2 tip = TipWorld;
			Vector2 from = tip - Projectile.velocity * TipLength;
			float collisionPoint = 0f;
			return Collision.CheckAABBvLineCollision(target.Hitbox.TopLeft(), target.Hitbox.Size(), from, tip, ShaftWidth, ref collisionPoint);
		}

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			modifiers.SourceDamage *= DamageMultiplier;
			modifiers.Knockback *= Mode == Thrust ? 1f + 0.2f * ChargeSteps : 1f;
			ModifyLanceHit(target, ref modifiers);
		}

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			OnLanceHit(target, hit, damageDone);
			if (!Main.dedServ) {
				Vector2 tip = TipWorld;
				for (int i = 0; i < 5; i++) {
					if (SafeSpawn.TryNewDust(tip - new Vector2(6f), 12, 12, i % 2 == 0 ? HitDustA : HitDustB, out Dust d,
						Projectile.velocity.X * 3f, Projectile.velocity.Y * 3f)) {
						d.noGravity = i % 2 == 0;
					}
				}
			}
		}

		// Effects (clients)

		private void Effects(Player player) {
			if (Mode != Charging) {
				return;
			}
			int steps = ChargeSteps;
			if (steps > StepShown) {
				StepShown = steps;                         // a ping per stored step, rising in pitch; a flash of sparks
				bool full = steps >= MaxChargeSteps;
				SoundEngine.PlaySound((full ? SoundID.Item29 : SoundID.MaxMana) with { Pitch = -0.4f + steps * 0.15f, Volume = 0.7f }, TipWorld);
				for (int i = 0; i < (full ? 14 : 6); i++) {
					if (SafeSpawn.TryNewDust(TipWorld - new Vector2(4f), 8, 8, full ? FullDust : StepDust, out Dust d)) {
						d.velocity = Main.rand.NextVector2CircularEdge(2.5f, 2.5f);
						d.noGravity = true;
					}
				}
			}
			if (!CogpunkClientConfig.RollEffect()) {
				return;
			}
			// motes spiral in along the needle towards the tip, faster as the charge builds
			float charge = MathHelper.Clamp(ChargeTicks / (MaxChargeSteps * ChargeStepTicks), 0f, 1f);
			if (Main.rand.NextFloat() < 0.35f + 0.5f * charge) {
				float along = Main.rand.NextFloat(10f, Length * 0.9f);
				Vector2 normal = Projectile.velocity.RotatedBy(MathHelper.PiOver2);
				float side = Main.rand.NextBool() ? 1f : -1f;
				Vector2 at = TipWorld - Projectile.velocity * along + normal * side * Main.rand.NextFloat(6f, 16f);
				int type = charge >= 1f && Main.rand.NextBool(3) ? FullDust : (Main.rand.NextBool(3) ? StepDust : MoteDust);
				if (SafeSpawn.TryNewDust(at, 2, 2, type, out Dust mote, 0f, 0f, 0, default, 0.9f + 0.5f * charge)) {
					mote.noGravity = true;
					mote.velocity = (TipWorld - at) * (0.06f + 0.06f * charge) - normal * side * 0.8f;
				}
			}
		}

		private void ReleaseEffects(Player player) {
			int steps = ChargeSteps;
			bool full = steps >= MaxChargeSteps;
			SoundEngine.PlaySound(SoundID.Item1 with { Pitch = -0.2f }, player.Center);
			if (steps > 0) {
				SoundEngine.PlaySound(SoundID.DD2_MonkStaffSwing with { Pitch = 0.2f + steps * 0.08f }, player.Center);
			}
			if (full) {
				SoundEngine.PlaySound(SoundID.Item74 with { Pitch = 0.5f, Volume = 0.6f }, player.Center);
				if (CogpunkClientConfig.Instance?.ScreenShake ?? true) {
					Main.instance.CameraModifiers.Add(new PunchCameraModifier(player.Center, Projectile.velocity, 4f, 10f, 10, 800f, "Cogpunk:Lance"));
				}
			}
			for (int i = 0; i < 4 + steps * 4; i++) {
				Vector2 v = Projectile.velocity.RotatedByRandom(0.35f) * Main.rand.NextFloat(3f, 9f + steps);
				if (SafeSpawn.TryNewDust(player.MountedCenter + Projectile.velocity * 40f, 4, 4, i % 3 == 0 ? MoteDust : StepDust, out Dust d, v.X, v.Y)) {
					d.noGravity = true;
				}
			}
		}

		// Drawing: rotated to the aim like vanilla's spears; flipped vertically when pointing left so the lit edge stays on top.
		// The glow brightens with the charge; the thrust leaves after-images and a flash ring at the tip. Fades happen in code.

		public override bool PreDraw(ref Color lightColor) {
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			SpriteEffects effects = Projectile.direction < 0 ? SpriteEffects.FlipVertically : SpriteEffects.None;
			Vector2 origin = texture.Size() * 0.5f;
			Vector2 centre = Projectile.Center - Main.screenPosition + new Vector2(0f, Projectile.gfxOffY);
			Color color = Projectile.GetAlpha(lightColor);
			float charge = MathHelper.Clamp(ChargeTicks / (MaxChargeSteps * ChargeStepTicks), 0f, 1f);
			if (Mode == Thrust && ModeTimer < ThrustTicks * (ThrustOut + ThrustHold)) {
				for (int k = 3; k >= 1; k--) {             // after-images trailing the lunge
					Vector2 behind = centre - Projectile.velocity * (k * (10f + 4f * ChargeSteps));
					Main.EntitySpriteDraw(texture, behind, null, color * (0.18f * (4 - k)), Projectile.rotation, origin, 1f, effects);
				}
			}
			Vector2 shake = Vector2.Zero;
			if (Mode == Charging && charge > 0.5f && !Main.gamePaused) {
				shake = new Vector2(0f, Main.rand.Next(-1, 2) * (charge >= 1f ? 2f : 1f)).RotatedBy(Projectile.rotation);
			}
			Main.EntitySpriteDraw(texture, centre + shake, null, color, Projectile.rotation, origin, 1f, effects);
			float glowAmount = Mode == Charging ? charge : (Mode == Thrust ? 0.4f + 0.6f * ChargeSteps / MaxChargeSteps : 0f);
			Asset<Texture2D> glow = Glow;
			if (glow?.IsLoaded == true && glowAmount > 0f) {
				Texture2D g = glow.Value;
				int frameHeight = g.Height / GlowFrames;
				int frame = (int)(Main.GameUpdateCount / 4 % GlowFrames);
				Rectangle source = new(0, frame * frameHeight, g.Width, frameHeight - 2);
				Main.EntitySpriteDraw(g, centre + shake, source, Color.White * glowAmount, Projectile.rotation, new Vector2(g.Width * 0.5f, (frameHeight - 2) * 0.5f), 1f, effects);
			}
			Asset<Texture2D> flash = Flash;
			if (Mode == Thrust && flash?.IsLoaded == true && ChargeSteps > 0) {
				DrawFlash(flash.Value, centre);
			}
			return false;
		}

		/// <summary>The ring that bursts from the needle point as the lunge lands (unrotated frames, radially symmetric).</summary>
		protected void DrawFlash(Texture2D texture, Vector2 centre) {
			const int Frames = 5;
			int start = (int)(ThrustTicks * ThrustOut) - 2;
			int frame = ((int)ModeTimer - start) / 2;
			if (frame < 0 || frame >= Frames) {
				return;
			}
			int size = texture.Width;
			Rectangle source = new(0, frame * (size + 2), size, size);
			Vector2 tip = centre + Projectile.velocity * (Length * 0.5f);
			Vector2 position = new(MathF.Round(tip.X - size * 0.5f), MathF.Round(tip.Y - size * 0.5f));
			float strength = 0.55f + 0.45f * ChargeSteps / MaxChargeSteps;
			Main.EntitySpriteDraw(texture, position, source, Color.White * strength, 0f, Vector2.Zero, 1f, SpriteEffects.None);
		}
	}
}
