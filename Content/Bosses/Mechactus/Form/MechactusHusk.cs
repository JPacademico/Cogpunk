using System;
using Cogpunk.Content.Bosses.Mechactus.Items;
using Cogpunk.Content.Desert.Weapons;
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
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.ModLoader;
using F = Cogpunk.Content.Bosses.Mechactus.Form.MechactusFormRigData;

namespace Cogpunk.Content.Bosses.Mechactus.Form
{
	/// <summary>
	/// Self Destruction (0.65.0, user: "once the mech expires (timer or health reaches 0) it ejects the player and explodes dealing
	/// 500 damage on a 20 block area (ensure good effects)"): the mech without its pilot. It stands or falls where it was left for
	/// <see cref="FuseTicks"/>, beeping and flashing faster and faster, then blows: every enemy within <see cref="Radius"/> is hit
	/// once in the blast's first <see cref="BlastTicks"/>. Everything seen and heard runs on each client's own clock: the fireball
	/// (<see cref="MechBlast"/>), a ring of its needles, the mech's parts, a flash and a shake for whoever is near.
	/// <para><c>ai[0]</c>: the way it faced, <c>ai[1]</c>: gravity's (the owner spawns it with both).</para>
	/// </summary>
	public class MechactusHusk : CogpunkProjectile
	{
		public const int FuseTicks = 36;
		public const int BlastTicks = 4;
		public const int BoomTicks = 50;
		public const int NeedleTicks = 26;
		public const float SeenFrom = 90f * 16f;

		private const string Hat = "MechForm_GoreHat";
		private static readonly string[] Parts = {
			"MechForm_GoreHead", "MechForm_GoreChest", "MechForm_GoreShoulder", "MechForm_GoreShoulder", "MechForm_GoreGun", "MechForm_GoreRifle",
			"MechForm_GoreLeg", "MechForm_GoreLeg",
		};
		private static Asset<Texture2D> needles;

		public static float Radius => MechactusCore.SelfDestructRadiusTiles * 16f;

		public override string Texture => "Cogpunk/Content/Bosses/Mechactus/Form/MechactusForm_Husk";

		private ref float Age => ref Projectile.localAI[0];
		private bool Blown => Age >= FuseTicks;
		private int Facing => Projectile.ai[0] < 0f ? -1 : 1;
		private float Gravity => Projectile.ai[1] < 0f ? -1f : 1f;

		public override void SetStaticDefaults() {
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = 720;            // its blast is far wider than its body
			needles = DepthLayers.RequestOptional(CaktiSpike.NeedleTexture);
		}

		public override void Unload() {
			needles = null;
		}

		public override void SetDefaults() {
			Projectile.width = 20;                                         // a player's own size: it fits wherever its pilot was
			Projectile.height = 42;
			Projectile.friendly = true;
			Projectile.hostile = false;
			Projectile.DamageType = DamageClass.Generic;
			Projectile.penetrate = -1;
			Projectile.timeLeft = FuseTicks + BoomTicks;
			Projectile.tileCollide = true;
			Projectile.ignoreWater = true;
			Projectile.aiStyle = -1;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;                           // each enemy once
		}

		public override bool? CanCutTiles() => false;

		public override bool TileCollideStyle(ref int width, ref int height, ref bool fallThrough, ref Vector2 hitboxCenterFrac) {
			fallThrough = false;
			return true;
		}

		public override bool OnTileCollide(Vector2 oldVelocity) {
			Projectile.velocity.X *= 0.6f;
			return false;
		}

		public override bool? CanDamage() => Blown && Age < FuseTicks + BlastTicks ? null : false;

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) => MechBlast.Reaches(Projectile.Center, Radius, targetHitbox);

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			modifiers.HitDirectionOverride = target.Center.X >= Projectile.Center.X ? 1 : -1;
		}

		public override void AI() {
			Age++;
			if (Blown) {
				Projectile.velocity = Vector2.Zero;
				Projectile.tileCollide = false;
				if (Age == FuseTicks) {
					Blow();
				}
				float left = 1f - (Age - FuseTicks) / BoomTicks;
				if (!Main.dedServ && left > 0f) {
					Shine(left);
				}
				return;
			}
			Projectile.velocity.Y = MathHelper.Clamp(Projectile.velocity.Y + 0.4f * Gravity, -12f, 12f);
			Projectile.velocity.X *= 0.97f;
			if (!Main.dedServ) {
				Fuse();
			}
		}

		/// <summary>Clients: how far the fuse has burnt, and whether the mech flashes now (faster and faster; steady with reduced
		/// flashing).</summary>
		private float Burnt => MathHelper.Clamp(Age / FuseTicks, 0f, 1f);

		private bool Flashing => Age > FuseTicks - 4 || (Age * (0.10f + 0.007f * Age)) % 1f < 0.5f;

		private int HuskFrame() {
			if (CogpunkClientConfig.Instance?.ReduceFlashing == true) {
				return Math.Clamp((int)(Burnt * F.HuskFrames), 0, F.HuskFrames - 1);
			}
			return !Flashing ? 0 : Math.Min(1 + (int)(Burnt * (F.HuskFrames - 1)), F.HuskFrames - 1);
		}

		private void Fuse() {
			int beepEvery = Math.Max(3, 9 - (int)(Burnt * 6f));
			if ((int)Age % beepEvery == 1) {
				SoundEngine.PlaySound(SoundID.MenuTick with { Volume = 1f, Pitch = Burnt * 0.9f, MaxInstances = 3 }, Projectile.Center);
			}
			if (Age == 1f) {
				SoundEngine.PlaySound(SoundID.Item34 with { Volume = 0.6f, Pitch = -0.3f }, Projectile.Center);   // the hatch: steam let go
				ThrowPart(Projectile, Hat, new Vector2(-Facing * 1.6f, -7f * Gravity));                           // and the hat with its pilot
			}
			float glow = 0.4f + Burnt;
			Lighting.AddLight(Projectile.Center, 0.7f * glow, 0.8f * glow, 0.25f * glow);
			if (!CogpunkClientConfig.RollEffect()) {
				return;
			}
			if (SafeSpawn.TryNewDust(Projectile.position - new Vector2(8f, 30f * Gravity), 36, 52, Main.rand.NextBool(3) ? DustID.GreenTorch : DustID.Smoke, out Dust d)) {
				d.velocity = new Vector2(Main.rand.NextFloat(-1f, 1f), -Main.rand.NextFloat(1f, 2.6f) * Gravity);
				d.noGravity = true;
				d.scale = 1.2f;
			}
		}

		private void Blow() {
			if (Main.dedServ) {
				return;
			}
			Vector2 at = Projectile.Center;
			SoundEngine.PlaySound(SoundID.DD2_ExplosiveTrapExplode with { Pitch = -0.5f, Volume = 1.3f }, at);
			SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.6f, Volume = 1f }, at);
			SoundEngine.PlaySound(SoundID.Item62 with { Pitch = -0.3f, Volume = 0.9f }, at);
			MechBlast.Sparks(at, Radius, 66);
			ThrowParts(Projectile, 9f);
			ThrowSmoke(at);
			Player me = Main.LocalPlayer;
			if (me != null && me.active && Vector2.DistanceSquared(me.Center, at) < SeenFrom * SeenFrom) {
				ScreenFlash.Flash(14);
				if (CogpunkClientConfig.Instance?.ScreenShake ?? true) {
					Main.instance.CameraModifiers.Add(new PunchCameraModifier(at, Vector2.UnitY, 15f, 7f, 40, 2400f, "Cogpunk:MechactusHusk"));
				}
			}
		}

		/// <summary>Clients: the smoke left where the fire was, vanilla's own puffs drifting up and out.</summary>
		private void ThrowSmoke(Vector2 at) {
			int count = CogpunkClientConfig.RollEffect() ? 14 : 5;
			for (int i = 0; i < count; i++) {
				Vector2 way = (i * MathHelper.TwoPi / count + Main.rand.NextFloat(-0.2f, 0.2f)).ToRotationVector2();
				SafeSpawn.TryNewGore(Projectile.GetSource_FromThis(), at + way * Radius * Main.rand.NextFloat(0.15f, 0.6f) - new Vector2(16f),
					way * Main.rand.NextFloat(0.8f, 2.4f) - new Vector2(0f, 0.8f), Main.rand.Next(GoreID.Smoke1, GoreID.Smoke3 + 1), out _);
			}
		}

		/// <summary>The light of the fireball: its middle and a ring of points, so the whole area is lit and not only its heart.</summary>
		private void Shine(float left) {
			Vector2 at = Projectile.Center;
			float k = left * left;
			Lighting.AddLight(at, 2f * k, 2.1f * k, 0.9f * k);
			for (int i = 0; i < 8; i++) {
				Vector2 spot = at + (i * MathHelper.PiOver4).ToRotationVector2() * Radius * 0.55f;
				Lighting.AddLight(spot, 1.3f * k, 1.4f * k, 0.5f * k);
			}
		}

		/// <summary>Clients: the mech's parts fly off (its own gores), its hat too if it still wears it.</summary>
		internal static void ThrowParts(Projectile from, float force, bool hat = false) {
			for (int i = 0; i < Parts.Length; i++) {
				float side = i % 2 == 0 ? -1f : 1f;
				ThrowPart(from, Parts[i], new Vector2(side * Main.rand.NextFloat(0.3f, 1f) * force, -Main.rand.NextFloat(0.5f, 1.1f) * force));
			}
			if (hat) {
				ThrowPart(from, Hat, new Vector2(Main.rand.NextFloat(-1f, 1f), -force));
			}
		}

		private static void ThrowPart(Projectile from, string name, Vector2 velocity) {
			if (CogpunkMod.Instance.TryFind(name, out ModGore gore)) {
				SafeSpawn.TryNewGore(from.GetSource_FromThis(), from.Center + Main.rand.NextVector2Circular(8f, 16f), velocity, gore.Type, out _);
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			if (Blown) {
				float after = Age - FuseTicks;
				DrawNeedles(after);
				MechBlast.Draw(Projectile.Center, Radius, after / BoomTicks, Projectile.identity * 0.37f);
				return false;
			}
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			Rectangle src = new(HuskFrame() * (F.HuskCellW + 2), 0, F.HuskCellW, F.HuskCellH);
			if (src.Right > tex.Width || src.Bottom > tex.Height) {
				return false;
			}
			bool flip = Facing == 1, upsideDown = Gravity < 0f;
			Vector2 feet = new Vector2(Projectile.Center.X, upsideDown ? Projectile.Top.Y : Projectile.Bottom.Y) - Main.screenPosition;
			float shake = Burnt > 0.4f && (int)Age / 2 % 2 == 0 ? 2f : 0f;
			Vector2 at = new(DepthLayers.Snap(feet.X) - (flip ? F.HuskCellW - F.HuskOriginX : F.HuskOriginX) + shake,
				DepthLayers.Snap(feet.Y) - (upsideDown ? F.HuskCellH - F.HuskOriginY : F.HuskOriginY));
			SpriteEffects fx = (flip ? SpriteEffects.FlipHorizontally : SpriteEffects.None) | (upsideDown ? SpriteEffects.FlipVertically : SpriteEffects.None);
			Main.EntitySpriteDraw(tex, at, src, Color.Lerp(lightColor, Color.White, 0.25f + 0.75f * Burnt), 0f, Vector2.Zero, 1f, fx);
			return false;
		}

		/// <summary>Its needles fly out ahead of the fire, one for each heading the strip has: drawn only, they hurt nothing.</summary>
		private void DrawNeedles(float after) {
			if (after >= NeedleTicks || needles?.IsLoaded != true) {
				return;
			}
			float k = 1f - after / NeedleTicks;
			float reach = Radius * 1.06f * (1f - k * k);
			Vector2 at = Projectile.Center - Main.screenPosition;
			for (int i = 0; i < StickingNeedle.Headings; i++) {
				Vector2 way = (i * MathHelper.TwoPi / StickingNeedle.Headings).ToRotationVector2();
				for (int copy = 2; copy >= 0; copy--) {
					HeadingSprite.Draw(needles.Value, at + way * (reach - copy * 14f), i, StickingNeedle.Cell, StickingNeedle.Gap,
						copy == 0 ? Color.White : new Color(140, 255, 90, 0) * (0.7f - copy * 0.2f));
				}
			}
		}
	}
}
