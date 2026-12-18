using System;
using System.IO;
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
	public sealed class GhedalariMaskPet : FloatingVanityPet
	{
		public const int CellWidth = 96, CellHeight = 112, FaceCenterY = 74;
		public const int Angles = 5, FlameFrames = 4, FlameTicks = 6, TurnTicks = 4;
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

		protected override int PetBuffType => ModContent.BuffType<GhedalariMaskBuff>();
		protected override int WakeDuration => FlameFrames * FlameTicks;

		public override void SetStaticDefaults() {
			Main.projPet[Type] = true;
			Main.projFrames[Type] = FlameFrames * 2;
			ProjectileID.Sets.CharacterPreviewAnimations[Type] = ProjectileID.Sets.SimpleLoop(0, FlameFrames, FlameTicks)
				.WithOffset(-8f, -6f);
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
			runes = DepthLayers.RequestOptional(GhedalariScript.Sheet);
		}

		public override void Unload() => glow = runes = null;

		protected override void UpdatePet(Player owner, bool isOwner, bool catchingUp) {
			bool sleeping = State == PetState.Sleep;
			bool moving = !sleeping && (catchingUp || owner.velocity.LengthSquared() > 0.25f || Math.Abs(Projectile.velocity.X) > 1f);
			// A signed turn goes through the front pose before changing which side is visible.
			int wantedAngle = moving ? Math.Sign(Projectile.spriteDirection) * (Angles - 1) : 0;
			if (++turnTimer >= TurnTicks) {
				turnTimer = 0;
				angle += Math.Sign(wantedAngle - angle);
			}
			Projectile.frame = (int)(Main.GameUpdateCount / FlameTicks % FlameFrames) + (sleeping ? FlameFrames : 0);

			if (sleeping) {
				speechRemaining = 0;
				playedMurmur = false;
				return;
			}
			GhedalariMaskEffects.UpdateLight(Projectile, owner);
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
			Rectangle frame = new(Math.Abs(angle) * CellWidth, Projectile.frame * CellHeight, CellWidth, CellHeight);
			if (frame.Right > sheet.Width || frame.Bottom > sheet.Height) {
				return false;
			}
			Vector2 position = (Projectile.Center - Main.screenPosition).Floor();
			Vector2 origin = new(CellWidth / 2f, FaceCenterY);
			SpriteEffects flip = angle < 0 ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
			Color bodyColor = Color.Lerp(lightColor, Color.White, 0.28f);
			Main.EntitySpriteDraw(sheet, position, frame, Projectile.GetAlpha(bodyColor), 0f, origin, 1f, flip);
			if (glow?.IsLoaded == true && glow.Value.Width == sheet.Width && glow.Value.Height == sheet.Height) {
				float strength = State == PetState.Sleep ? 0.35f : 0.70f;
				Main.EntitySpriteDraw(glow.Value, position, frame, new Color(255, 255, 255, 0) * strength, 0f, origin, 1f, flip);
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
