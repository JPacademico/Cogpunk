using System;
using Cogpunk.Content.Mechanist;
using Cogpunk.Content.Secrets.RatFever.Buffs;
using Cogpunk.Content.Secrets.RatFever.NPCs;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.RatFever.Projectiles
{
	/// <summary>
	/// A <see cref="PlagueRat"/>'s flask: it tumbles through the air in an arc and breaks on the first ground or player it touches,
	/// letting out a <see cref="RatGas"/> cloud. A weapon skill that cuts it lets the gas out where it was cut (<see
	/// cref="ICutDetonation"/>, D3 rule 12).
	/// </summary>
	public class RatFlask : CogpunkProjectile, ICutDetonation
	{
		public const int HitDamage = 76;                                // Expert
		public const float Gravity = 0.22f, MaxFall = 14f;
		public const int LifeTicks = 240;
		public const int Cell = 28, Headings = 8, Gap = 2, TurnTicks = 5;

		public override void SetDefaults() {
			Projectile.width = 16;
			Projectile.height = 16;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = true;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = LifeTicks;
			Projectile.aiStyle = -1;
		}

		public override void AI() {
			Projectile.velocity.Y = Math.Min(Projectile.velocity.Y + Gravity, MaxFall);
			Projectile.localAI[0]++;
			if (Main.netMode != NetmodeID.MultiplayerClient && TouchesPlayer()) {
				Projectile.Kill();                                         // the server sees the touch; the cloud does the rest
				return;
			}
			if (Main.dedServ) {
				return;
			}
			Lighting.AddLight(Projectile.Center, 0.18f, 0.42f, 0.08f);
			if (Main.rand.NextBool(3) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(Projectile.Center - new Vector2(5f), 10, 10, DustID.Poisoned, out Dust d)) {
				d.noGravity = true;
				d.velocity = Projectile.velocity * -0.1f;
				d.scale = Main.rand.NextFloat(0.8f, 1.2f);
			}
		}

		private bool TouchesPlayer() {
			Rectangle box = Projectile.Hitbox;
			foreach (Player player in Main.ActivePlayers) {
				if (!player.dead && !player.ghost && box.Intersects(player.Hitbox)) {
					return true;
				}
			}
			return false;
		}

		public override bool CanHitPlayer(Player target) => false;        // the cloud's first breath does

		public override bool OnTileCollide(Vector2 oldVelocity) => true;

		public bool CanBeCut => true;

		public Rectangle CutBox => Projectile.Hitbox;

		public void DetonateWhenCut(Player cutter) => Projectile.Kill();

		public override void OnKill(int timeLeft) {
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				SafeSpawn.TryNewProjectile(Projectile.GetSource_FromThis(), Projectile.Center, Vector2.Zero, ModContent.ProjectileType<RatGas>(),
					Projectile.damage, 0f, out _, Main.myPlayer);
			}
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Shatter with { Volume = 0.6f, Pitch = 0.2f, MaxInstances = 4 }, Projectile.Center);
			SoundEngine.PlaySound(SoundID.Item16 with { Volume = 0.45f, Pitch = -0.3f, MaxInstances = 3 }, Projectile.Center);
			for (int k = 0; k < 10; k++) {
				if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, k % 2 == 0 ? DustID.Glass : DustID.Poisoned, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(3.5f, 3f) - Vector2.UnitY;
					d.noGravity = k % 2 == 1;
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			int turn = (int)(Projectile.localAI[0] / TurnTicks) % Headings;
			int row = Projectile.velocity.X >= 0f ? turn : (Headings - turn) % Headings;
			HeadingSprite.Draw(TextureAssets.Projectile[Type].Value, Projectile.Center - Main.screenPosition, row, Cell, Gap,
				Color.Lerp(lightColor, Color.White, 0.4f));
			return false;
		}
	}

	/// <summary>
	/// The gas out of a broken <see cref="RatFlask"/>: it swells for <see cref="SwellTicks"/> ticks, hangs, then tears apart
	/// (<see cref="LifeTicks"/> in all). Its first breath hits as hard as the flask; after that it hurts for <see cref="GasDamage"/>
	/// and every touch gives the plague. The rats of the fever thrive on it (0.68.0, user: "now the gas cloud
	/// should also heal other rat enemies"): <see cref="HealAmount"/> life every <see cref="HealEvery"/> ticks for each of them inside it (not
	/// their king). Drawn translucent (a gas), its frames at <see cref="Opacity"/>.
	/// </summary>
	public class RatGas : CogpunkProjectile
	{
		public const int CellWidth = 88, CellHeight = 60, Frames = 9;
		public const int SwellTicks = 18, HangFrom = 3, HangFrames = 4, HangFrameTicks = 9, TearTicks = 24, LifeTicks = 240;
		public const int GasDamage = 44;                                 // Expert
		public const float Opacity = 0.62f;
		public const int HealAmount = 36, HealEvery = 30;                 // Expert (half in Classic, 1.5x in Master): about 7 times over its life

		private int Age => LifeTicks - Projectile.timeLeft;

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = Frames;
		}

		public override void SetDefaults() {
			Projectile.width = 72;
			Projectile.height = 44;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = LifeTicks;
			Projectile.aiStyle = -1;
		}

		public override void AI() {
			Projectile.velocity = Vector2.Zero;
			if (Main.netMode != NetmodeID.MultiplayerClient && Age > SwellTicks && Projectile.timeLeft > TearTicks && Age % HealEvery == 0) {
				HealRats();
			}
			if (Main.dedServ) {
				return;
			}
			float strength = Age < LifeTicks - TearTicks ? 1f : (LifeTicks - Age) / (float)TearTicks;
			Lighting.AddLight(Projectile.Center, 0.12f * strength, 0.32f * strength, 0.06f * strength);
			if (Main.rand.NextBool(6) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.Poisoned, out Dust d)) {
				d.noGravity = true;
				d.velocity = new Vector2(Main.rand.NextFloat(-0.3f, 0.3f), -Main.rand.NextFloat(0.3f, 0.9f));
			}
		}

		/// <summary>Server: every hurt rat of the horde standing in it gets some of its life back.</summary>
		private void HealRats() {
			int amount = Math.Max(1, (int)Math.Round(HealAmount * Main.GameModeInfo.EnemyMaxLifeMultiplier * 0.5f));
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.life <= 0 || npc.life >= npc.lifeMax || npc.ModNPC is not RatFeverRat || Colliding(Projectile.Hitbox, npc.Hitbox) != true) {
					continue;
				}
				int given = Math.Min(amount, npc.lifeMax - npc.life);
				npc.life += given;
				npc.HealEffect(given);
				npc.netUpdate = true;
			}
		}

		public override bool CanHitPlayer(Player target) => Age >= 2 && Projectile.timeLeft > TearTicks;

		/// <summary>An ellipse, as the cloud is drawn; it reaches less far while it swells.</summary>
		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			float size = MathHelper.Clamp((Age + 6f) / SwellTicks, 0.4f, 1f);
			Vector2 c = Projectile.Center;
			float nx = (MathHelper.Clamp(c.X, targetHitbox.Left, targetHitbox.Right) - c.X) / (Projectile.width * 0.5f * size);
			float ny = (MathHelper.Clamp(c.Y, targetHitbox.Top, targetHitbox.Bottom) - c.Y) / (Projectile.height * 0.5f * size);
			return nx * nx + ny * ny <= 1f;
		}

		public override void ModifyHitPlayer(Player target, ref Player.HurtModifiers modifiers) {
			if (Age > SwellTicks) {
				modifiers.SourceDamage *= GasDamage / (float)RatFlask.HitDamage;
				modifiers.Knockback *= 0f;
			}
		}

		public override void OnHitPlayer(Player target, Player.HurtInfo info) {
			BubonicPlague.Infect(target);
		}

		public override bool PreDraw(ref Color lightColor) {
			int age = Age;
			int frame = age < SwellTicks ? age * HangFrom / SwellTicks
				: Projectile.timeLeft > TearTicks ? HangFrom + (age - SwellTicks) / HangFrameTicks % HangFrames
				: Projectile.timeLeft > TearTicks / 2 ? Frames - 2 : Frames - 1;
			Rectangle source = new(0, Math.Clamp(frame, 0, Frames - 1) * (CellHeight + 2), CellWidth, CellHeight);
			Vector2 at = Projectile.Center - Main.screenPosition - new Vector2(CellWidth * 0.5f, CellHeight * 0.5f);
			Main.EntitySpriteDraw(TextureAssets.Projectile[Type].Value, new Vector2(DepthLayers.Snap(at.X), DepthLayers.Snap(at.Y)), source,
				Color.Lerp(lightColor, Color.White, 0.35f) * Opacity, 0f, Vector2.Zero, 1f, Projectile.whoAmI % 2 == 0 ? SpriteEffects.None : SpriteEffects.FlipHorizontally);
			return false;
		}
	}
}
