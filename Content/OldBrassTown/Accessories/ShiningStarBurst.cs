using System;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.OldBrassTown.Accessories
{
	/// <summary>An immediate eight-tile burst and its synchronized visual. Linked enemies are struck once per body.</summary>
	public sealed class ShiningStarBurst : CogpunkProjectile
	{
		public const int Radius = 8 * 16;
		public const int Lifetime = 26;
		internal const int RingPoints = 48;
		internal const int SparkCount = 8;

		private static readonly Color Gold = new(223, 185, 78);
		private static readonly Color Pale = new(255, 250, 222);

		public override string Texture => "Cogpunk/Content/OldBrassTown/Accessories/StarOfHonor";

		internal static void Spawn(Player owner, NPC defeated, int killingDamage) {
			if (owner.whoAmI != Main.myPlayer || !owner.active || owner.dead || killingDamage <= 0
				|| (uint)defeated.whoAmI >= Main.maxNPCs || !MathSafety.IsFinite(defeated.Center)) {
				return;
			}

			Vector2 center = defeated.Center;
			Span<bool> struck = stackalloc bool[Main.maxNPCs];
			struck.Clear();
			struck[defeated.whoAmI] = true;
			struck[BodyIndex(defeated)] = true;
			foreach (NPC npc in Main.ActiveNPCs) {
				int body = BodyIndex(npc);
				if (struck[body] || !Main.npc[body].active || npc.life <= 0 || npc.friendly || npc.townNPC
					|| npc.CountsAsACritter || npc.dontTakeDamage || npc.immortal) {
					continue;
				}
				Vector2 nearest = Vector2.Clamp(center, npc.TopLeft, npc.BottomRight);
				if (Vector2.DistanceSquared(center, nearest) > Radius * Radius) {
					continue;
				}
				struck[body] = true;
				HolyDamageClass.Strike(npc, killingDamage, npc.Center.X < center.X ? -1 : 1);
			}

			// The damage is already resolved, including when SafeSpawn must refuse the optional visual.
			SafeSpawn.TryNewProjectile(owner.GetSource_Misc("Cogpunk:ShiningStar"), center, Vector2.Zero,
				ModContent.ProjectileType<ShiningStarBurst>(), 0, 0f, out _, owner.whoAmI);
		}

		private static int BodyIndex(NPC npc) => (uint)npc.realLife < Main.maxNPCs ? npc.realLife : npc.whoAmI;

		public override void SetStaticDefaults() => ProjectileID.Sets.DrawScreenCheckFluff[Type] = Radius + 16;

		public override void SetDefaults() {
			Projectile.width = 2;
			Projectile.height = 2;
			Projectile.timeLeft = Lifetime;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.DamageType = ModContent.GetInstance<HolyDamageClass>();
		}

		public override bool ShouldUpdatePosition() => false;

		public override bool? CanDamage() => false;

		public override bool? CanCutTiles() => false;

		public override void AI() {
			if (Main.dedServ) {
				return;
			}
			if (Projectile.localAI[0] == 0f) {
				Projectile.localAI[0] = 1f;
				SoundEngine.PlaySound(SoundID.Item29 with { Pitch = 0.25f, Volume = 0.62f, MaxInstances = 3 }, Projectile.Center);
			}
			float fade = Projectile.timeLeft / (float)Lifetime;
			Lighting.AddLight(Projectile.Center, 0.72f * fade, 0.54f * fade, 0.22f * fade);
		}

		internal static float RingRadius(float progress) {
			float fade = 1f - progress;
			return Radius * (1f - 0.72f * fade * fade * fade);
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D pixel = TextureAssets.MagicPixel.Value;
			float fade = MathHelper.Clamp(Projectile.timeLeft / (float)Lifetime, 0f, 1f);
			float progress = 1f - fade;
			float front = RingRadius(progress);
			float opacity = fade * fade * (CogpunkClientConfig.Instance?.ReduceFlashing == true ? 0.62f : 1f);
			Vector2 center = Projectile.Center - Main.screenPosition;

			for (int k = 0; k < RingPoints; k++) {
				float angle = MathHelper.TwoPi * k / RingPoints;
				Vector2 edge = angle.ToRotationVector2();
				DrawDot(pixel, center + edge * front, Gold * opacity, k % 3 == 0 ? 4 : 2);
				if (k % (RingPoints / SparkCount) == 0) {
					Vector2 spark = center + edge * (front - 7f * fade);
					DrawCross(pixel, spark, progress < 0.35f ? 4 : 2, Pale * opacity);
				}
			}
			if (progress < 0.5f) {
				DrawCross(pixel, center, 4 + 2 * (int)(10f * progress), Pale * ((1f - progress * 2f) * opacity));
			}
			return false;
		}

		private static void DrawDot(Texture2D pixel, Vector2 at, Color color, int size) {
			Vector2 pos = new(MathF.Round(at.X / 2f) * 2f - size / 2f, MathF.Round(at.Y / 2f) * 2f - size / 2f);
			Main.EntitySpriteDraw(pixel, pos, new Rectangle(0, 0, 1, 1), color, 0f, Vector2.Zero, size, SpriteEffects.None);
		}

		private static void DrawCross(Texture2D pixel, Vector2 at, int arm, Color color) {
			DrawDot(pixel, at, color, 4);
			for (int k = 2; k <= arm; k += 2) {
				DrawDot(pixel, at + new Vector2(k, 0f), color, 2);
				DrawDot(pixel, at + new Vector2(-k, 0f), color, 2);
				DrawDot(pixel, at + new Vector2(0f, k), color, 2);
				DrawDot(pixel, at + new Vector2(0f, -k), color, 2);
			}
		}
	}
}
