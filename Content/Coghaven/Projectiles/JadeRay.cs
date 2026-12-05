using System;
using Cogpunk.Core.Combat;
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

namespace Cogpunk.Content.Coghaven.Projectiles
{
	/// <summary>
	/// The Jade Golem's crystalline jade laser ray: an instant beam from the open palm along the locked
	/// line, up to <see cref="MaxLength"/> (50 tiles) or the first solid tile. It hurts for its first <see cref="HitTicks"/>
	/// ticks, then tapers and fades cleanly over the rest of its <see cref="Lifetime"/>, styled after the
	/// <c>JadeRefractor</c> beam with dynamic HLSL shader bloom and illumination (<see cref="LaserShaderSystem"/>).
	/// </summary>
	public class JadeRay : CogpunkProjectile
	{
		public const float MaxLength = 50f * 16f;
		public const int Lifetime = 24, HitTicks = 8;
		public const float Radius = 7f;
		private const float RayStep = 8f;
		private const int SegmentLength = 16, BeamHeight = 6, BeamFrames = 4, BeamStride = BeamHeight + 2, BeamFrameTicks = 2;
		private const int SparkSize = 14, SparkFrames = 4, SparkStride = SparkSize + 2, SparkFrameTicks = 2;
		private const int OrbFrames = 5, OrbSize = 24, Gap = 2;

		private static Asset<Texture2D> beamSheet, sparkSheet, orb;

		private float Length => MathHelper.Clamp(Projectile.ai[1], 0f, MaxLength);
		private Vector2 Direction => new((float)Math.Cos(Projectile.ai[0]), (float)Math.Sin(Projectile.ai[0]));
		protected Vector2 Start => Projectile.Center;
		private Vector2 End => Start + Direction * Length;
		protected int Age => Lifetime - Projectile.timeLeft;

		public override void SetStaticDefaults() {
			if (!Main.dedServ) {
				beamSheet = DepthLayers.RequestOptional("Cogpunk/Content/Research/Weapons/JadeRefractorBeam");
				sparkSheet = DepthLayers.RequestOptional("Cogpunk/Content/Research/Weapons/JadeRefractorSpark");
				orb = DepthLayers.RequestOptional(Texture + "_Orb");
			}
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = (int)MaxLength + 64;
		}

		public override void Unload() {
			beamSheet = sparkSheet = orb = null;
		}

		public override void SetDefaults() {
			Projectile.width = 8;
			Projectile.height = 8;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = Lifetime;
			Projectile.aiStyle = -1;
		}

		public override bool ShouldUpdatePosition() => false;

		public static float RayLength(Vector2 start, Vector2 dir, float max) {
			if (!float.IsFinite(start.X) || !float.IsFinite(start.Y) || !float.IsFinite(dir.X) || !float.IsFinite(dir.Y)) {
				return 0f;
			}
			int steps = (int)(Math.Min(max, MaxLength) / RayStep);
			for (int i = 1; i <= steps; i++) {
				Vector2 p = start + dir * (i * RayStep);
				if (!TileSafety.TryGetTile((int)(p.X / 16f), (int)(p.Y / 16f), out Tile tile)) {
					return i * RayStep;
				}
				if (tile.HasTile && !tile.IsActuated && Main.tileSolid[tile.TileType] && !Main.tileSolidTop[tile.TileType]) {
					return i * RayStep;
				}
			}
			return steps * RayStep;
		}

		public override void AI() {
			if (Main.dedServ) {
				return;
			}
			if (Projectile.localAI[0] == 0f) {
				Projectile.localAI[0] = 1f;
				Burst();
			}
			float fade = Projectile.timeLeft / (float)Lifetime;
			Vector2 dir = Direction;
			float length = Length;
			LaserShaderSystem.AddBeamLight(Start, dir, length, new Vector3(0.16f, 0.68f, 0.34f) * fade, 14);
			if (Age < HitTicks && Main.rand.NextBool(2) && CogpunkClientConfig.RollEffect()) {
				if (SafeSpawn.TryNewDust(End - new Vector2(5f), 10, 10, DustID.GemEmerald, out Dust d)) {
					d.noGravity = true;
					d.velocity = -dir.RotatedBy(Main.rand.NextFloat(-0.9f, 0.9f)) * Main.rand.NextFloat(1.4f, 3.4f);
					d.scale = 1.05f;
				}
			}
		}

		private void Burst() {
			float volume = Projectile.friendly ? 0.45f : 0.85f;
			SoundEngine.PlaySound(SoundID.Item72 with { Pitch = -0.25f, Volume = volume, MaxInstances = 3 }, Start);
			SoundEngine.PlaySound(SoundID.Item12 with { Pitch = 0.15f, Volume = volume * 0.65f, MaxInstances = 3 }, Start);
			int sparks = CogpunkClientConfig.RollEffect() ? 12 : 4;
			for (int i = 0; i < sparks; i++) {
				Vector2 at = i % 2 == 0 ? End : Start;
				if (SafeSpawn.TryNewDust(at - new Vector2(6f), 12, 12, i % 3 == 0 ? DustID.GemEmerald : DustID.GreenTorch, out Dust d)) {
					d.noGravity = true;
					d.velocity = Main.rand.NextVector2Circular(3.2f, 3.2f);
					d.scale = 1.2f;
				}
			}
		}

		public override bool CanHitPlayer(Player target) {
			return Age < HitTicks;
		}

		public override void OnHitPlayer(Player target, Player.HurtInfo info) {
			Gems.JadeCursePlayer.Hit(target);
			if (Projectile.ai[2] == JadeyLaserFlag && target.whoAmI == Main.myPlayer) {
				target.GetModPlayer<Gems.JadeCursePlayer>().ShortImmunity = true;
			}
		}

		public const float JadeyLaserFlag = 1f;

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			return Length > 1f && SwingPose.CapsuleHitsRect(Start, End, Radius, targetHitbox);
		}

		public override bool PreDraw(ref Color lightColor) {
			float len = Length;
			if (len <= 1f) {
				return false;
			}
			float fade = Projectile.timeLeft / (float)Lifetime;
			float beamWidth = Age < HitTicks ? Radius * 2f : MathHelper.Lerp(2f, Radius * 2f, Projectile.timeLeft / (float)(Lifetime - HitTicks));
			Vector2 dir = Direction;
			float rot = Projectile.ai[0];
			Vector2 startScreen = Start - Main.screenPosition;
			Color beamCol = new Color(255, 255, 255, 0) * fade;

			// A visible band marks the collision width, including when shader effects are disabled.
			Main.EntitySpriteDraw(TextureAssets.MagicPixel.Value, startScreen, new Rectangle(0, 0, 1, 1),
				new Color(45, 178, 108, 0) * fade, rot, new Vector2(0f, 0.5f), new Vector2(len, beamWidth), SpriteEffects.None);
			if (beamSheet?.IsLoaded == true && beamSheet.Value.Width >= SegmentLength && beamSheet.Value.Height >= BeamFrames * BeamStride - 2) {
				Texture2D tex = beamSheet.Value;
				Vector2 origin = new(0f, BeamHeight * 0.5f);
				Vector2 scale = new(1f, beamWidth / BeamHeight);
				int frame0 = (int)(Main.GameUpdateCount / BeamFrameTicks);
				int piece = 0;
				for (float t = 0f; t < len; t += SegmentLength, piece++) {
					int w = (int)Math.Min(SegmentLength, len - t);
					if (w <= 0) {
						break;
					}
					int f = ((frame0 - piece) % BeamFrames + BeamFrames) % BeamFrames;
					Rectangle source = new(0, f * BeamStride, w, BeamHeight);
					Main.EntitySpriteDraw(tex, startScreen + dir * t, source, beamCol, rot, origin, scale, SpriteEffects.None);
				}
			}

			// 2. Crystalline 4-point refractor stars & impact orb flare at palm and endpoint
			if (sparkSheet?.IsLoaded == true) {
				int sf = (int)(Main.GameUpdateCount / SparkFrameTicks) % SparkFrames;
				Rectangle source = new(0, sf * SparkStride, SparkSize, SparkSize);
				if (source.Bottom <= sparkSheet.Value.Height) {
					Vector2 o = new(SparkSize * 0.5f);
					float starScale = 1.2f * Math.Max(0.55f, fade);
					Main.EntitySpriteDraw(sparkSheet.Value, startScreen, source, beamCol, 0f, o, starScale, SpriteEffects.None);
					Main.EntitySpriteDraw(sparkSheet.Value, startScreen + dir * len, source, beamCol, 0f, o, starScale * 1.15f, SpriteEffects.None);
				}
			}
			if (orb?.IsLoaded == true && orb.Value.Height >= OrbFrames * OrbSize) {
				int orbFrame = Math.Clamp(OrbFrames - 1 - Age / 5, 1, OrbFrames - 1);
				Rectangle flare = new(0, orbFrame * (OrbSize + Gap), OrbSize, OrbSize);
				Vector2 endScreen = End - Main.screenPosition - new Vector2(OrbSize * 0.5f);
				Main.EntitySpriteDraw(orb.Value, endScreen.Floor(), flare, new Color(255, 255, 255, 0) * (fade * 0.75f), 0f,
					Vector2.Zero, 1f, SpriteEffects.None);
			}

			// 3. Batched dynamic HLSL laser bloom & plasma harmonics
			LaserShaderSystem.QueueBeam(Start, End, new Color(50, 238, 148), 38f * Math.Max(0.45f, fade), fade);
			return false;
		}
	}
}
