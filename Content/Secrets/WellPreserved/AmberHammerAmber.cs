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

namespace Cogpunk.Content.Secrets.WellPreserved
{
	/// <summary>
	/// The Amber Hammer's thrown amber (the right click; user: "it should shoot the amber from the hammer dealing a bit more damage
	/// when hitting a enemy and then returning (like a mace)"): the slab and its fossil fly off the hammer at the cursor, spinning,
	/// for up to <see cref="OutTicks"/> ticks or <see cref="RangeTiles"/> tiles; the first enemy or wall it strikes turns it back,
	/// and it flies home to the hammer through everything, striking enemies on the way (each enemy once a throw: no repeated hits).
	/// It deals the hammer's damage x <see cref="AmberHammer.ThrowDamageMult"/>. The owner decides the turn (synced: <c>ai[0]</c> 0
	/// out, 1 back; <c>ai[1]</c> its timer); it is caught (gone) within <see cref="CatchRange"/> px of its thrower.
	/// </summary>
	public class AmberHammerAmber : CogpunkProjectile
	{
		public const int OutTicks = 26, RangeTiles = 22, Life = 600, Trail = 4;
		public const float ReturnSpeed = 18f, ReturnEase = 0.16f, CatchRange = 30f, Spin = 0.32f;

		private static Asset<Texture2D> glow;
		private readonly Vector2[] trail = new Vector2[Trail];
		private readonly float[] trailRot = new float[Trail];
		private int trailCount;

		private bool Returning => Projectile.ai[0] >= 1f;

		public override void Load() {
			if (!Main.dedServ) {
				glow = ModContent.Request<Texture2D>(Texture + "_Glow");
			}
		}

		public override void Unload() {
			glow = null;
		}

		public override void SetDefaults() {
			Projectile.width = 46;
			Projectile.height = 30;
			Projectile.friendly = true;
			Projectile.hostile = false;
			Projectile.DamageType = DamageClass.Melee;
			Projectile.penetrate = -1;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;                    // each enemy once a throw
			Projectile.tileCollide = true;
			Projectile.timeLeft = Life;
			Projectile.aiStyle = -1;
			Projectile.manualDirectionChange = true;
		}

		public override void AI() {
			Player owner = Main.player[Projectile.owner];
			if (!owner.active || owner.dead) {
				Projectile.Kill();
				return;
			}
			Projectile.ai[1]++;
			if (!Returning) {
				float range = RangeTiles * 16f;
				if (Projectile.owner == Main.myPlayer && (Projectile.ai[1] >= OutTicks || Vector2.DistanceSquared(Projectile.Center, owner.Center) > range * range)) {
					TurnBack();
				}
			}
			else {
				Projectile.tileCollide = false;
				Vector2 home = owner.MountedCenter;
				Vector2 want = (home - Projectile.Center).SafeNormalize(Vector2.Zero) * ReturnSpeed;
				Projectile.velocity = Vector2.Lerp(Projectile.velocity, want, ReturnEase);
				if (Projectile.owner == Main.myPlayer && Vector2.DistanceSquared(Projectile.Center, home) < CatchRange * CatchRange) {
					Projectile.Kill();                                     // caught: the hammer has its head again
					return;
				}
			}
			if (Projectile.velocity.X != 0f) {
				Projectile.direction = Projectile.velocity.X > 0f ? 1 : -1;
			}
			Projectile.rotation += Spin * Projectile.direction;
			if (!Main.dedServ) {
				Lighting.AddLight(Projectile.Center, 0.75f, 0.45f, 0.1f);
				for (int k = Trail - 1; k > 0; k--) {
					trail[k] = trail[k - 1];
					trailRot[k] = trailRot[k - 1];
				}
				trail[0] = Projectile.Center;
				trailRot[0] = Projectile.rotation;
				trailCount = Math.Min(Trail, trailCount + 1);
				if (CogpunkClientConfig.RollEffect() && Main.rand.NextBool(3)
					&& SafeSpawn.TryNewDust(Projectile.Center + Main.rand.NextVector2Circular(16f, 10f), 0, 0, DustID.AmberBolt, out Dust d)) {
					d.velocity *= 0.3f;
					d.noGravity = true;
				}
			}
		}

		/// <summary>The owner: back to the hammer (a sync).</summary>
		private void TurnBack() {
			if (Returning) {
				return;
			}
			Projectile.ai[0] = 1f;
			Projectile.ai[1] = 0f;
			Projectile.netUpdate = true;
		}

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			if (Projectile.owner == Main.myPlayer) {
				TurnBack();
			}
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item70 with { Pitch = -0.2f, Volume = 0.7f }, Projectile.Center);
			}
		}

		public override bool OnTileCollide(Vector2 oldVelocity) {
			if (!Main.dedServ) {
				Collision.HitTiles(Projectile.position, oldVelocity, Projectile.width, Projectile.height);
				SoundEngine.PlaySound(SoundID.Tink with { Pitch = -0.3f }, Projectile.Center);
			}
			Projectile.velocity = -oldVelocity * 0.4f;
			if (Projectile.owner == Main.myPlayer) {
				TurnBack();
			}
			return false;
		}

		public override void OnKill(int timeLeft) {
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item37 with { Pitch = -0.4f, Volume = 0.6f }, Projectile.Center);
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			Vector2 origin = tex.Size() * 0.5f;
			for (int k = trailCount - 1; k >= 1; k--) {
				Main.EntitySpriteDraw(tex, trail[k] - Main.screenPosition, null, new Color(255, 200, 120, 0) * (0.35f * (1f - k / (float)Trail)),
					trailRot[k], origin, 1f, SpriteEffects.None);
			}
			Main.EntitySpriteDraw(tex, Projectile.Center - Main.screenPosition, null, Projectile.GetAlpha(lightColor), Projectile.rotation, origin, 1f,
				SpriteEffects.None);
			if (glow?.IsLoaded == true) {
				Main.EntitySpriteDraw(glow.Value, Projectile.Center - Main.screenPosition, null, new Color(255, 232, 170, 0) * 0.7f, Projectile.rotation,
					origin, 1f, SpriteEffects.None);
			}
			return false;
		}
	}
}
