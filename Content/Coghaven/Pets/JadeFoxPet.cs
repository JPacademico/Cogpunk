using System;
using Cogpunk.Core.Configs;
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
	public class JadeFoxPet : FloatingVanityPet
	{
		public const int FrameCount = 36;
		public const int FrameIdle = 0, IdleFrames = 8, IdleTicksPerFrame = 6;
		public const int FrameGlide = 8, GlideFrames = 8, GlideTicksPerFrame = 4;
		public const int FrameFloat = 16, FloatFrames = 6, FloatTicksPerFrame = 4;
		public const int FrameSettle = 22, SettleFrames = 4, SettleTicksPerFrame = 8, SettleTicks = SettleFrames * SettleTicksPerFrame;
		public const int FrameSleep = 26, SleepFrames = 2, SleepTicksPerFrame = 36;
		public const int FrameWake = 28, WakeFrames = 4, WakeTicksPerFrame = 6, WakeTicks = WakeFrames * WakeTicksPerFrame;
		public const int FrameVertical = 32;

		private static readonly Vector3 Light = new(0.06f, 0.28f, 0.22f);
		private const int BottomPadding = 2;
		private static Asset<Texture2D> glowSheet;

		protected override int PetBuffType => ModContent.BuffType<JadeFoxBuff>();
		protected override int WakeDuration => WakeTicks;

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

		protected override void UpdatePet(Player owner, bool isOwner, bool catchingUp) {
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
