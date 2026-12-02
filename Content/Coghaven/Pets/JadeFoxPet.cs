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
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Coghaven.Pets
{
	/// <summary>
	/// The Jade Token's masked spirit follows its owner in the air and dozes in place when they stand still.
	/// <para>Asleep: as it settles its mist body draws up into the mask (<see cref="SettleFrames"/> frames); asleep, the
	/// mask hangs alone with its eyes shut and its brow gem dark, and it gives no light at all (<see cref="GlowStrength"/> falls
	/// to 0 with the body: the light, the glow sheet and the halo, <see cref="JadeSpiritGlow"/>); waking lets the body back
	/// out of the chin. Art: art/coghaven/make_jade_fox_art.py.</para>
	/// </summary>
	public class JadeFoxPet : CogpunkProjectile
	{
		private enum PetState { Hover, Sleep, Wake }

		public const int FrameCount = 36;
		public const int FrameIdle = 0, IdleFrames = 8, IdleTicksPerFrame = 6;
		public const int FrameGlide = 8, GlideFrames = 8, GlideTicksPerFrame = 4;
		public const int FrameFloat = 16, FloatFrames = 6, FloatTicksPerFrame = 4;
		public const int FrameSettle = 22, SettleFrames = 4, SettleTicksPerFrame = 8, SettleTicks = SettleFrames * SettleTicksPerFrame;
		public const int FrameSleep = 26, SleepFrames = 2, SleepTicksPerFrame = 36;
		public const int FrameWake = 28, WakeFrames = 4, WakeTicksPerFrame = 6, WakeTicks = WakeFrames * WakeTicksPerFrame;
		public const int FrameVertical = 32;

		private static readonly Vector3 Light = new(0.06f, 0.28f, 0.22f);
		private const int BottomPadding = 2, SleepDelay = 300;
		private const float HoverBehind = 46f, HoverAbove = 32f, TeleportDistance = 2000f;
		private const float CruiseSpeed = 8f, CatchUpSpeed = 15f, CatchUpDistance = 120f;

		private static Asset<Texture2D> glowSheet;

		private PetState State {
			get => (PetState)(int)Projectile.ai[0];
			set => Projectile.ai[0] = (float)value;
		}

		private ref float StateTimer => ref Projectile.ai[1];
		private ref float StillTicks => ref Projectile.localAI[0];

		internal Vector2 GlowPosition => Projectile.Bottom - new Vector2(0f, 26f);

		internal float GlowStrength {
			get {
				float pulse = CogpunkClientConfig.Instance?.ReduceFlashing == true
					? 0.9f
					: 0.88f + 0.12f * MathF.Sin(Main.GlobalTimeWrappedHourly * 2.8f + Projectile.identity * 0.8f);
				float rest = State switch {
					PetState.Sleep => MathHelper.Clamp(StateTimer / SettleTicks, 0f, 1f),
					PetState.Wake => 1f - MathHelper.Clamp(StateTimer / WakeTicks, 0f, 1f),
					_ => 0f,
				};
				return pulse * (1f - rest) * Projectile.Opacity;            // asleep: no light at all
			}
		}

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = FrameCount;
			Main.projPet[Type] = true;
			ProjectileID.Sets.CharacterPreviewAnimations[Type] = ProjectileID.Sets.SimpleLoop(FrameGlide, GlideFrames, GlideTicksPerFrame)
				.WhenNotSelected(FrameIdle, IdleFrames, IdleTicksPerFrame)
				.WithOffset(-8f, -6f);
			if (!Main.dedServ) {
				const string path = "Cogpunk/Content/Coghaven/Pets/JadeFoxPet_Glow";
				glowSheet = ModContent.HasAsset(path) ? ModContent.Request<Texture2D>(path) : null;
			}
		}

		public override void Unload() {
			glowSheet = null;
		}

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

		public override void AI() {
			if (Projectile.owner < 0 || Projectile.owner >= Main.maxPlayers) {
				Projectile.Kill();
				return;
			}
			Player owner = Main.player[Projectile.owner];
			if (!owner.active) {
				Projectile.Kill();
				return;
			}
			if (!owner.dead && owner.HasBuff<JadeFoxBuff>()) {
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
			if (State == PetState.Wake && StateTimer == 1f && !Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item25 with { Volume = 0.25f, Pitch = 0.6f }, Projectile.Center);
			}
			UpdateFrame(catchingUp);
			if (!Main.dedServ) {
				float strength = GlowStrength;
				if (strength > 0.01f) {
					Lighting.AddLight(GlowPosition, Light * strength);
				}
			}
		}

		private void UpdateRest(Player owner, float distance) {
			float ownerSpeedSq = owner.velocity.LengthSquared();
			switch (State) {
				case PetState.Sleep:
					if (ownerSpeedSq > 0.25f || distance > 36f) {
						ChangeState(PetState.Wake);
					}
					break;
				case PetState.Wake:
					if (StateTimer >= WakeTicks) {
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
			State = next;
			StateTimer = 0f;
			StillTicks = 0f;
			Projectile.netUpdate = true;
		}

		private void UpdateFrame(bool catchingUp) {
			int t = (int)StateTimer;
			switch (State) {
				case PetState.Sleep:
					Projectile.frame = t < SettleTicks
						? FrameSettle + t / SettleTicksPerFrame
						: FrameSleep + (t - SettleTicks) / SleepTicksPerFrame % SleepFrames;
					break;
				case PetState.Wake:
					Projectile.frame = FrameWake + Math.Min(WakeFrames - 1, t / WakeTicksPerFrame);
					break;
				default:
					if (catchingUp) {
						Projectile.frame = FrameFloat + t / FloatTicksPerFrame % FloatFrames;
					}
					else if (Math.Abs(Projectile.velocity.Y) > 1.25f && Math.Abs(Projectile.velocity.Y) > Math.Abs(Projectile.velocity.X)) {
						int vertBase = Projectile.velocity.Y < 0f ? FrameVertical : FrameVertical + 2;
						Projectile.frame = vertBase + (t / 5 % 2);
					}
					else if (Projectile.velocity.LengthSquared() > 1f) {
						Projectile.frame = FrameGlide + t / GlideTicksPerFrame % GlideFrames;
					}
					else {
						Projectile.frame = FrameIdle + (int)(Main.GameUpdateCount / IdleTicksPerFrame % IdleFrames);
					}
					break;
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			int frameHeight = texture.Height / FrameCount;
			int frame = Math.Clamp(Projectile.frame, 0, FrameCount - 1);
			Rectangle source = new(0, frame * frameHeight, texture.Width, frameHeight);
			bool flip = Projectile.spriteDirection == -1;
			Vector2 origin = new(texture.Width * 0.5f, frameHeight - BottomPadding);
			Vector2 position = (Projectile.Bottom - Main.screenPosition).Floor();
			SpriteEffects effects = flip ? SpriteEffects.FlipHorizontally : SpriteEffects.None;

			Main.EntitySpriteDraw(texture, position, source, Projectile.GetAlpha(lightColor), 0f, origin, 1f, effects);
			float glow = GlowStrength;
			if (glow > 0.01f && glowSheet?.IsLoaded == true && glowSheet.Value.Height == texture.Height && glowSheet.Value.Width == texture.Width) {
				Color additiveGlow = new Color(255, 255, 255, 0) * (0.62f * glow);
				Main.EntitySpriteDraw(glowSheet.Value, position, source, additiveGlow, 0f, origin, 1f, effects);
			}
			return false;
		}
	}
}
