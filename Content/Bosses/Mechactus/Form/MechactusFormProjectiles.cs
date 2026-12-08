using System;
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

namespace Cogpunk.Content.Bosses.Mechactus.Form
{
	/// <summary>The form's minigun spike: Mechactus's own cactus spike, friendly, generic damage.</summary>
	public class MechactusCoreSpike : CogpunkProjectile
	{
		public override string Texture => "Cogpunk/Content/Bosses/Mechactus/Projectiles/MechactusSpike";

		public override void SetDefaults() {
			Projectile.width = 10;
			Projectile.height = 10;
			Projectile.friendly = true;
			Projectile.hostile = false;
			Projectile.DamageType = DamageClass.Generic;
			Projectile.penetrate = 1;
			Projectile.timeLeft = 90;
			Projectile.tileCollide = true;
			Projectile.ignoreWater = true;
			Projectile.aiStyle = -1;
		}

		public override void AI() {
			if (Projectile.velocity.LengthSquared() > 0.001f) {
				Projectile.rotation = Projectile.velocity.ToRotation();
			}
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			for (int i = 0; i < 3; i++) {
				if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.OasisCactus, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(1.8f, 1.8f);
					d.scale = 0.8f;
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			Vector2 pos = Projectile.Center - Main.screenPosition;
			pos = new Vector2(MathF.Round(pos.X), MathF.Round(pos.Y));
			Main.EntitySpriteDraw(tex, pos, null, Projectile.GetAlpha(lightColor), Projectile.rotation, tex.Size() * 0.5f, 1f, SpriteEffects.None);
			return false;
		}
	}

	/// <summary>
	/// The form's cactus nuke: launched from its back, it arcs to the point the owner clicked (<c>ai[0]</c>, <c>ai[1]</c>)
	/// in <c>ai[2]</c> ticks from where it left (its <c>velocity</c> holds the start minus the target: synced with the spawn,
	/// never integrated, so every side follows the same arc), then blows up (<see cref="BlastRadius"/>,
	/// hurting each enemy once during <see cref="BlastTicks"/>) and throws <see cref="Spikes"/> spikes upwards. Tiles cut
	/// the flight short.
	/// </summary>
	public class MechactusCoreNuke : CogpunkProjectile
	{
		public const float BlastRadius = 4.5f * 16f;
		public const int BlastTicks = 4;
		public const int Spikes = 6;
		public const float ArcHeight = 90f;

		private Vector2 Target => new(Projectile.ai[0], Projectile.ai[1]);
		private float Flight => Math.Max(1f, Projectile.ai[2]);
		private ref float Age => ref Projectile.localAI[0];
		private ref float Blast => ref Projectile.localAI[1];            // ticks into the blast (0 = flying)
		private Vector2 Start => Target + Projectile.velocity;

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = 2;
		}

		public override void SetDefaults() {
			Projectile.width = 14;
			Projectile.height = 14;
			Projectile.friendly = true;
			Projectile.hostile = false;
			Projectile.DamageType = DamageClass.Generic;
			Projectile.penetrate = -1;
			Projectile.timeLeft = 140;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.aiStyle = -1;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;                           // each enemy once
		}

		public override bool ShouldUpdatePosition() => false;

		public override bool? CanDamage() => Blast > 0f ? null : false;

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			Vector2 c = Projectile.Center;
			float nx = MathHelper.Clamp(c.X, targetHitbox.Left, targetHitbox.Right);
			float ny = MathHelper.Clamp(c.Y, targetHitbox.Top, targetHitbox.Bottom);
			return Vector2.DistanceSquared(c, new Vector2(nx, ny)) <= BlastRadius * BlastRadius;
		}

		public override void AI() {
			if (Blast > 0f) {
				Blast++;
				if (Blast > BlastTicks + 1) {
					Projectile.Kill();
				}
				return;
			}
			Age++;
			float u = MathHelper.Clamp(Age / Flight, 0f, 1f);
			Vector2 before = Projectile.Center;
			Vector2 pos = Vector2.Lerp(Start, Target, u) - new Vector2(0f, MathF.Sin(u * MathHelper.Pi) * ArcHeight);
			if (!MathSafety.IsFinite(pos)) {
				Projectile.Kill();
				return;
			}
			Projectile.Center = pos;
			Vector2 step = pos - before;
			if (step.LengthSquared() > 0.01f) {
				Projectile.rotation = step.ToRotation() + MathHelper.PiOver2;   // the sprite's nose points up
			}
			if (!Main.dedServ && Age % 2 == 0 && CogpunkClientConfig.RollEffect()) {
				if (SafeSpawn.TryNewDust(Projectile.Center - new Vector2(3f), 6, 6, Age % 4 == 0 ? DustID.Torch : DustID.Smoke, out Dust d)) {
					d.velocity = -step * 0.2f;
					d.noGravity = true;
				}
			}
			bool hitGround = u > 0.25f && Collision.SolidCollision(Projectile.Center - new Vector2(4f), 8, 8);
			if (u >= 1f || hitGround) {
				Detonate();
			}
		}

		private void Detonate() {
			Blast = 1f;
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item14 with { Pitch = 0.1f, Volume = 0.8f }, Projectile.Center);
				int count = CogpunkClientConfig.RollEffect() ? 22 : 8;
				for (int i = 0; i < count; i++) {
					int type = i % 3 == 0 ? DustID.OasisCactus : (i % 2 == 0 ? DustID.PinkTorch : DustID.Smoke);
					if (SafeSpawn.TryNewDust(Projectile.Center - new Vector2(BlastRadius * 0.6f), (int)(BlastRadius * 1.2f), (int)(BlastRadius * 1.2f), type, out Dust d)) {
						d.velocity = Main.rand.NextVector2Circular(5f, 5f);
						d.noGravity = type != DustID.OasisCactus;
					}
				}
			}
			if (Projectile.owner == Main.myPlayer) {
				int spike = ModContent.ProjectileType<MechactusCoreSpike>();
				int damage = Math.Max(1, Projectile.damage * Items.MechactusCore.SpikeDamage / Items.MechactusCore.NukeDamage);
				for (int i = 0; i < Spikes; i++) {
					float deg = -160f + i * (140f / (Spikes - 1));
					Vector2 v = MathHelper.ToRadians(deg).ToRotationVector2() * 9f;
					if (SafeSpawn.TryNewProjectile(Projectile.GetSource_FromThis(), Projectile.Center - new Vector2(0f, 8f), v, spike, damage, 1f,
						out Projectile s, Projectile.owner)) {
						s.CritChance = Projectile.CritChance;
					}
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			if (Blast > 0f) {
				return false;
			}
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			int fh = tex.Height / 2 - 2;
			int frame = (int)(Age / 4) % 2;
			Rectangle src = new(0, frame * (fh + 2), tex.Width, fh);
			Vector2 pos = Projectile.Center - Main.screenPosition;
			pos = new Vector2(MathF.Round(pos.X), MathF.Round(pos.Y));
			Main.EntitySpriteDraw(tex, pos, src, Color.Lerp(lightColor, Color.White, 0.35f), Projectile.rotation, new Vector2(tex.Width * 0.5f, fh * 0.5f), 1f, SpriteEffects.None);
			return false;
		}
	}

	/// <summary>The form's plating breaking, shown on every client: the owner spawns it (harmless, it lives two ticks) and
	/// its first update throws the parts, the sparks and the bang wherever it runs.</summary>
	public class MechactusFormBurst : CogpunkProjectile
	{
		private static readonly string[] Gores = { "Mechactus_GoreHead", "Mechactus_GoreMinigun" };

		public override string Texture => "Cogpunk/Content/Bosses/Mechactus/Projectiles/MechactusSpike";

		public override void SetDefaults() {
			Projectile.width = 8;
			Projectile.height = 8;
			Projectile.friendly = false;
			Projectile.hostile = false;
			Projectile.penetrate = -1;
			Projectile.timeLeft = 3;
			Projectile.tileCollide = false;
			Projectile.aiStyle = -1;
		}

		public override bool? CanDamage() => false;

		public override void AI() {
			Projectile.velocity = Vector2.Zero;
			if (Projectile.localAI[0] != 0f) {
				return;
			}
			Projectile.localAI[0] = 1f;
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.2f, Volume = 0.9f }, Projectile.Center);
			SoundEngine.PlaySound(SoundID.NPCDeath14 with { Pitch = 0.3f, Volume = 0.6f }, Projectile.Center);
			int count = CogpunkClientConfig.RollEffect() ? 30 : 10;
			for (int i = 0; i < count; i++) {
				int type = i % 3 == 0 ? DustID.PinkTorch : (i % 3 == 1 ? DustID.Electric : DustID.Smoke);
				if (SafeSpawn.TryNewDust(Projectile.Center - new Vector2(18f), 36, 36, type, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(5f, 5f);
					d.noGravity = true;
				}
			}
			foreach (string name in Gores) {
				if (Mod.TryFind(name, out ModGore gore)) {
					SafeSpawn.TryNewGore(Projectile.GetSource_FromThis(), Projectile.Center, Main.rand.NextVector2Circular(4f, 4f) - new Vector2(0f, 3f), gore.Type, out _);
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) => false;
	}
}
