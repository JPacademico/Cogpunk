using System;
using System.IO;
using Cogpunk.Core.Configs;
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

namespace Cogpunk.Content.Secrets.CulturalTreasure
{
	/// <summary>
	/// The Ancient Ghedalari Gold Bar's masked spirit follows its owner across 5 perspective yaw steps and murmurs
	/// periodic runic phrases. Its cyan-blue spirit fire flows behind movement like the Jade Spirit's ectoplasm body,
	/// gutters out completely into the golden crown when settling to sleep (zero flame, zero glow), and sparks back
	/// to life when waking. Art: art/secrets/cultural_treasure/make_ghedalari_mask_art.py.
	/// </summary>
	public sealed class GhedalariMaskPet : FloatingVanityPet
	{
		public const int CellWidth = 120, CellHeight = 112, FaceCenterY = 74;
		public const int Angles = 5, FramesPerRow = 2, TurnTicks = 4;

		public const int FrameCount = 32;
		public const int FrameIdle = 0, IdleFrames = 6, IdleTicksPerFrame = 6;
		public const int FrameGlide = 6, GlideFrames = 6, GlideTicksPerFrame = 4;
		public const int FrameFloat = 12, FloatFrames = 6, FloatTicksPerFrame = 3;
		public const int FrameSettle = 18, SettleFrames = 4, SettleTicksPerFrame = 7, SettleTicks = SettleFrames * SettleTicksPerFrame;
		public const int FrameSleep = 22, SleepFrames = 2, SleepTicksPerFrame = 36;
		public const int FrameWake = 24, WakeFrames = 4, WakeTicksPerFrame = 6, WakeTicks = WakeFrames * WakeTicksPerFrame;
		public const int FrameVertical = 28, VerticalFramesPerDirection = 2, VerticalTicksPerFrame = 5;

		public const int SpeakInterval = 3 * 60 * 60, SpeechTicks = 180;

		private static readonly GhedalariScript.Word[][] Murmurs = {
			new[] { GhedalariScript.Word.Arrow, GhedalariScript.Word.Dot, GhedalariScript.Word.Gold, GhedalariScript.Word.Lake },
			new[] { GhedalariScript.Word.Sun, GhedalariScript.Word.Rod, GhedalariScript.Word.You, GhedalariScript.Word.Bee },
			new[] { GhedalariScript.Word.Lake, GhedalariScript.Word.Many, GhedalariScript.Word.Arrow, GhedalariScript.Word.Dot },
			new[] { GhedalariScript.Word.Gold, GhedalariScript.Word.Happy, GhedalariScript.Word.Bee, GhedalariScript.Word.Stone },
		};

		private static Asset<Texture2D> glow, runes;
		private static readonly SoundStyle MurmurSound = new("Cogpunk/Assets/Sounds/GhedalariMaskMurmur") {
			Volume = 0.3f, PitchVariance = 0.12f, MaxInstances = 2,
		};
		private int angle, turnTimer, awakeTicks, speechRemaining;
		private byte phrase;
		private bool playedMurmur;
		private PetState lastState;
		private float lastFlameStrength, wakeStart;

		protected override int PetBuffType => ModContent.BuffType<GhedalariMaskBuff>();
		protected override int WakeDuration => WakeTicks;

		private float FlameStrength => State switch {
			PetState.Sleep => MathHelper.SmoothStep(1f, 0f, StateTimer / SettleTicks),
			PetState.Wake => MathHelper.SmoothStep(wakeStart, 1f, StateTimer / WakeTicks),
			_ => 1f,
		};

		private float GlowStrength {
			get {
				float pulse = CogpunkClientConfig.Instance?.ReduceFlashing == true
					? 0.9f
					: 0.88f + 0.12f * MathF.Sin(Main.GlobalTimeWrappedHourly * 2.8f + Projectile.identity * 0.8f);
				return pulse * FlameStrength * Projectile.Opacity;
			}
		}

		public override void SetStaticDefaults() {
			Main.projPet[Type] = true;
			Main.projFrames[Type] = FrameCount;
			ProjectileID.Sets.CharacterPreviewAnimations[Type] = ProjectileID.Sets.SimpleLoop(FrameGlide, GlideFrames, GlideTicksPerFrame)
				.WhenNotSelected(FrameIdle, IdleFrames, IdleTicksPerFrame)
				.WithOffset(-8f, -6f);
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
			runes = DepthLayers.RequestOptional(GhedalariScript.Sheet);
		}

		public override void Unload() => glow = runes = null;

		protected override void UpdatePet(Player owner, bool isOwner, bool catchingUp) {
			if (State == PetState.Wake && lastState != PetState.Wake) {
				// Movement can wake the pet while it is still settling. Continue from the flame it still had.
				wakeStart = lastState == PetState.Sleep ? lastFlameStrength : 0f;
			}
			lastState = State;
			bool sleeping = State == PetState.Sleep;
			bool moving = !sleeping && (catchingUp || owner.velocity.LengthSquared() > 0.25f || Math.Abs(Projectile.velocity.X) > 1f);
			// A signed turn goes through the front pose before changing which side is visible.
			int wantedAngle = moving ? Math.Sign(Projectile.spriteDirection) * (Angles - 1) : 0;
			if (++turnTimer >= TurnTicks) {
				turnTimer = 0;
				angle += Math.Sign(wantedAngle - angle);
			}

			UpdateFrame(catchingUp);

			lastFlameStrength = FlameStrength;
			GhedalariMaskEffects.UpdateLight(Projectile, owner, lastFlameStrength);

			if (sleeping) {
				speechRemaining = 0;
				playedMurmur = false;
				return;
			}
			if (isOwner && ++awakeTicks >= SpeakInterval) {
				awakeTicks = 0;
				phrase = (byte)((phrase + 1) % Murmurs.Length);
				speechRemaining = SpeechTicks;
				Projectile.netUpdate = true;
			}
			if (speechRemaining > 0) {
				if (!playedMurmur && !Main.dedServ && speechRemaining > SpeechTicks - 30) {
					SoundEngine.PlaySound(MurmurSound, Projectile.Center);
				}
				playedMurmur = true;
				speechRemaining--;
			}
			else {
				playedMurmur = false;
			}
		}

		private void UpdateFrame(bool catchingUp) {
			int t = Math.Max(0, (int)StateTimer);
			switch (State) {
				case PetState.Sleep:
					Projectile.frame = t < SettleTicks
						? FrameSettle + t / SettleTicksPerFrame
						: FrameSleep + (t - SettleTicks) / SleepTicksPerFrame % SleepFrames;
					break;
				case PetState.Wake:
					float wakeProgress = MathHelper.Lerp(wakeStart, 1f, t / (float)WakeTicks);
					Projectile.frame = FrameWake + Math.Clamp((int)(wakeProgress * WakeFrames), 0, WakeFrames - 1);
					break;
				default:
					float speedSq = Projectile.velocity.LengthSquared();
					bool pivotingAcrossFront = (angle >= 0 && Projectile.velocity.X < -0.5f)
						|| (angle <= 0 && Projectile.velocity.X > 0.5f);
					if (pivotingAcrossFront) {
						Projectile.frame = FrameIdle + (int)(Main.GameUpdateCount / IdleTicksPerFrame % IdleFrames);
					}
					else if (catchingUp || speedSq > 30f) {
						Projectile.frame = FrameFloat + (int)(Main.GameUpdateCount / FloatTicksPerFrame % FloatFrames);
					}
					else if (Math.Abs(Projectile.velocity.Y) > 1.25f && Math.Abs(Projectile.velocity.Y) > Math.Abs(Projectile.velocity.X)) {
						int vertBase = Projectile.velocity.Y < 0f ? FrameVertical : FrameVertical + VerticalFramesPerDirection;
						Projectile.frame = vertBase + (int)(Main.GameUpdateCount / VerticalTicksPerFrame % VerticalFramesPerDirection);
					}
					else if (speedSq > 1f) {
						Projectile.frame = FrameGlide + (int)(Main.GameUpdateCount / GlideTicksPerFrame % GlideFrames);
					}
					else {
						Projectile.frame = FrameIdle + (int)(Main.GameUpdateCount / IdleTicksPerFrame % IdleFrames);
					}
					break;
			}
		}

		public override void SendExtraAI(BinaryWriter writer) {
			writer.Write(phrase);
			writer.Write((byte)speechRemaining);
		}

		public override void ReceiveExtraAI(BinaryReader reader) {
			phrase = (byte)(reader.ReadByte() % Murmurs.Length);
			speechRemaining = Math.Min((int)reader.ReadByte(), SpeechTicks);
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D sheet = TextureAssets.Projectile[Type].Value;
			int f = Math.Clamp(Projectile.frame, 0, FrameCount - 1);
			bool preview = Projectile.isAPreviewDummy;
			int yaw = preview && f >= FrameGlide && f < FrameFloat ? Angles - 1 : Math.Clamp(Math.Abs(angle), 0, Angles - 1);
			int col = (f % FramesPerRow) * Angles + yaw;
			int row = f / FramesPerRow;
			Rectangle frame = new(col * CellWidth, row * CellHeight, CellWidth, CellHeight);
			if (frame.Right > sheet.Width || frame.Bottom > sheet.Height) {
				return false;
			}
			Vector2 position = (Projectile.Center - Main.screenPosition).Floor();
			Vector2 origin = new(CellWidth / 2f, FaceCenterY);
			SpriteEffects flip = angle < 0 ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
			Color bodyColor = preview ? Color.White : Color.Lerp(lightColor, Color.White, 0.28f);
			Main.EntitySpriteDraw(sheet, position, frame, Projectile.GetAlpha(bodyColor), 0f, origin, 1f, flip);

			float strength = GlowStrength;
			if (strength > 0.01f && glow?.IsLoaded == true && glow.Value.Width == sheet.Width && glow.Value.Height == sheet.Height) {
				Main.EntitySpriteDraw(glow.Value, position, frame, new Color(255, 255, 255, 0) * (0.72f * strength), 0f, origin, 1f, flip);
			}
			if (State != PetState.Sleep && speechRemaining > 0) {
				DrawBalloon(position);
			}
			return false;
		}

		private void DrawBalloon(Vector2 position) {
			if (runes?.IsLoaded != true) {
				return;
			}
			const int pad = 6;
			GhedalariScript.Word[] words = Murmurs[phrase];
			int width = pad * 2 + words.Length * GhedalariScript.StrideX - 2;
			int height = pad * 2 + GhedalariScript.CellH;
			int tailX = (int)position.X;
			Rectangle bubble = new(tailX - width / 2, (int)position.Y - FaceCenterY - height - 8, width, height);
			Texture2D pixel = TextureAssets.MagicPixel.Value;
			Color rim = new(145, 109, 60), fill = new(22, 31, 43);
			Main.spriteBatch.Draw(pixel, bubble, rim);
			Main.spriteBatch.Draw(pixel, new Rectangle(bubble.X + 2, bubble.Y + 2, width - 4, height - 4), fill);
			Main.spriteBatch.Draw(pixel, new Rectangle(tailX - 4, bubble.Bottom - 2, 8, 6), rim);
			Main.spriteBatch.Draw(pixel, new Rectangle(tailX - 2, bubble.Bottom - 2, 4, 4), fill);
			for (int k = 0; k < words.Length; k++) {
				Rectangle source = new((int)words[k] * GhedalariScript.StrideX, 0, GhedalariScript.CellW, GhedalariScript.CellH);
				if (source.Right <= runes.Value.Width && source.Bottom <= runes.Value.Height) {
					Main.spriteBatch.Draw(runes.Value, new Vector2(bubble.X + pad + k * GhedalariScript.StrideX, bubble.Y + pad),
						source, new Color(228, 245, 230));
				}
			}
		}
	}
}
