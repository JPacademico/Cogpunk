using System;
using Cogpunk.Content.Mechanist;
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
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Secrets.Witch.MockingWitchRigData;

namespace Cogpunk.Content.Secrets.Witch
{
	/// <summary>
	/// A pumpkin the <see cref="MockingWitch"/> threw: it tumbles down in an arc, its carved face lit, and explodes (<see
	/// cref="WitchPumpkinBlast"/>) on the first ground or living player it touches. The touch is the server's (every side sees it land),
	/// its harm is all the blast's. Cut by a weapon skill it goes off where it was cut (<see cref="ICutDetonation"/>, D3 rule 12). No
	/// block is ever broken.
	/// </summary>
	public class WitchPumpkin : CogpunkProjectile, ICutDetonation
	{
		public const float Gravity = 0.2f, MaxFall = 13f;
		public const int LifeTicks = 300;
		public const float SpinStep = 0.11f;                           // radians a tick: 16 drawn headings, one every 3 to 4 ticks
		public const int TouchMargin = 4;

		private static Asset<Texture2D> glow;

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = R.PumpkinFrames;
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void Unload() {
			glow = null;
		}

		public override void SetDefaults() {
			Projectile.width = 24;
			Projectile.height = 24;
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
			Projectile.localAI[0] += Projectile.velocity.X >= 0f ? SpinStep : -SpinStep;
			int heading = (int)MathF.Round(Projectile.localAI[0] / MathHelper.TwoPi * R.PumpkinFrames) % R.PumpkinFrames;
			Projectile.frame = heading < 0 ? heading + R.PumpkinFrames : heading;
			if (Main.netMode != NetmodeID.MultiplayerClient && TouchesPlayer()) {
				Projectile.Kill();
				return;
			}
			if (Main.dedServ) {
				return;
			}
			Lighting.AddLight(Projectile.Center, 0.8f, 0.42f, 0.1f);
			if (Main.rand.NextBool(2) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(Projectile.Center - new Vector2(8f), 16, 16, DustID.Torch, out Dust d)) {
				d.noGravity = true;
				d.velocity = Projectile.velocity * -0.15f + Main.rand.NextVector2Circular(0.6f, 0.6f);
				d.scale = Main.rand.NextFloat(1f, 1.5f);
			}
		}

		private bool TouchesPlayer() {
			Rectangle box = Projectile.Hitbox;
			box.Inflate(TouchMargin, TouchMargin);
			foreach (Player player in Main.ActivePlayers) {
				if (!player.dead && !player.ghost && box.Intersects(player.Hitbox)) {
					return true;
				}
			}
			return false;
		}

		public override bool CanHitPlayer(Player target) => false;     // the blast does

		public override bool OnTileCollide(Vector2 oldVelocity) => true;

		public bool CanBeCut => true;

		public Rectangle CutBox => Projectile.Hitbox;

		/// <summary>Server or singleplayer: it goes off where it was cut, and reaches the one who cut it.</summary>
		public void DetonateWhenCut(Player cutter) {
			SkillCut.SpawnBlast(Projectile, Projectile.Center, Projectile.damage, WitchPumpkinBlast.Radius, cutter);
			Projectile.localAI[1] = 1f;                                // no second blast from its death
			Projectile.Kill();
		}

		public override void OnKill(int timeLeft) {
			if (Main.netMode == NetmodeID.MultiplayerClient || Projectile.localAI[1] != 0f) {
				return;
			}
			SafeSpawn.TryNewProjectile(Projectile.GetSource_FromThis(), Projectile.Center, Vector2.Zero, ModContent.ProjectileType<WitchPumpkinBlast>(),
				Projectile.damage, Projectile.knockBack, out _);
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			Rectangle source = new(0, Projectile.frame * (R.PumpkinCell + 2), R.PumpkinCell, R.PumpkinCell);
			Vector2 at = Projectile.Center - Main.screenPosition - new Vector2(R.PumpkinCell * 0.5f);
			at = new Vector2(DepthLayers.Snap(at.X), DepthLayers.Snap(at.Y));
			Main.EntitySpriteDraw(texture, at, source, Color.Lerp(lightColor, Color.White, 0.55f), 0f, Vector2.Zero, 1f, SpriteEffects.None);
			if (glow?.IsLoaded == true) {
				Main.EntitySpriteDraw(glow.Value, at, source, Color.White, 0f, Vector2.Zero, 1f, SpriteEffects.None);
			}
			return false;
		}
	}

	/// <summary>
	/// A witch's pumpkin going off: a hostile blast of <see cref="Radius"/> px that hurts every player it reaches in its first <see
	/// cref="HurtTicks"/> ticks (a circle, <see cref="Colliding"/>) and pushes them away, then <see cref="R.BlastFrames"/> frames of green
	/// and orange fire, seeds and smoke, faded in code. Caught somebody: she laughs (<see cref="MockingWitch.Gloat"/>).
	/// </summary>
	public class WitchPumpkinBlast : CogpunkProjectile, IBlastProjectile
	{
		public const float Radius = R.BlastReach;
		public const int HurtTicks = 3;
		public const int TicksPerFrame = 3;
		public const int LifeTicks = R.BlastFrames * TicksPerFrame;
		public const float VanillaKnockback = 4.5f;                    // hostile hits push 4.5 whatever the projectile's own

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = R.BlastFrames;
		}

		public override void SetDefaults() {
			Projectile.width = Projectile.height = (int)(Radius * 2f);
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
			if (Projectile.localAI[0] == 0f) {
				Projectile.localAI[0] = 1f;
				if (!Main.dedServ) {
					Effects();
				}
				if (Main.netMode != NetmodeID.MultiplayerClient) {
					foreach (Player player in Main.ActivePlayers) {
						if (!player.dead && !player.ghost && Reaches(player.Hitbox)) {
							MockingWitch.Gloat();
							break;
						}
					}
				}
			}
			int age = LifeTicks - Projectile.timeLeft;
			Projectile.frame = Math.Clamp(age / TicksPerFrame, 0, R.BlastFrames - 1);
			if (!Main.dedServ && age < 14) {
				float fade = 1f - age / 14f;
				Lighting.AddLight(Projectile.Center, 1.2f * fade, 0.7f * fade, 0.2f * fade);
			}
		}

		private bool Reaches(Rectangle box) {
			Vector2 c = Projectile.Center;
			float nx = MathHelper.Clamp(c.X, box.Left, box.Right);
			float ny = MathHelper.Clamp(c.Y, box.Top, box.Bottom);
			return Vector2.DistanceSquared(c, new Vector2(nx, ny)) <= Radius * Radius;
		}

		public override bool CanHitPlayer(Player target) => LifeTicks - Projectile.timeLeft < HurtTicks;

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) => Reaches(targetHitbox);

		public override void ModifyHitPlayer(Player target, ref Player.HurtModifiers modifiers) {
			modifiers.HitDirectionOverride = target.Center.X >= Projectile.Center.X ? 1 : -1;
			modifiers.Knockback *= MockingWitch.PumpkinKnockback / VanillaKnockback;
		}

		private void Effects() {
			SoundEngine.PlaySound(SoundID.Item14 with { Volume = 0.8f, Pitch = 0.15f, MaxInstances = 3 }, Projectile.Center);
			SoundEngine.PlaySound(SoundID.NPCDeath1 with { Volume = 0.5f, Pitch = -0.4f, MaxInstances = 3 }, Projectile.Center);   // the squash bursting
			for (int k = 0; k < 16; k++) {
				if (k >= 6 && !CogpunkClientConfig.RollEffect()) {
					continue;
				}
				if (SafeSpawn.TryNewDust(Projectile.Center - new Vector2(12f), 24, 24, k % 4 == 0 ? DustID.Smoke : DustID.Torch, out Dust d, 0f, 0f, 0, default,
					k % 4 == 0 ? 1.4f : 1.5f)) {
					d.velocity = Main.rand.NextVector2Circular(6f, 6f);
					d.noGravity = k % 4 != 0;
				}
			}
			if (Mod.TryFind("MockingWitch_GoreGourd", out ModGore shard)) {
				for (int k = 0; k < 2; k++) {
					SafeSpawn.TryNewGore(Projectile.GetSource_FromThis(), Projectile.Center - new Vector2(6f),
						Main.rand.NextVector2Circular(4f, 3f) - Vector2.UnitY * 2.5f, shard.Type, out _);
				}
			}
			if ((CogpunkClientConfig.Instance?.ScreenShake ?? true) && Vector2.DistanceSquared(Main.LocalPlayer.Center, Projectile.Center) < 500f * 500f) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(Projectile.Center, Vector2.UnitY, 2.5f, 8f, 10, 700f, "Cogpunk:WitchPumpkinBlast"));
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			Rectangle source = new(0, Projectile.frame * (R.BlastCell + 2), R.BlastCell, R.BlastCell);
			int age = LifeTicks - Projectile.timeLeft;
			float fade = age < LifeTicks - 8 ? 1f : Math.Max(0f, (LifeTicks - age) / 8f);
			Vector2 at = Projectile.Center - Main.screenPosition - new Vector2(R.BlastCell * 0.5f);
			Main.EntitySpriteDraw(texture, new Vector2(DepthLayers.Snap(at.X), DepthLayers.Snap(at.Y)), source, Color.White * fade, 0f, Vector2.Zero, 1f,
				SpriteEffects.None);
			return false;
		}
	}
}
