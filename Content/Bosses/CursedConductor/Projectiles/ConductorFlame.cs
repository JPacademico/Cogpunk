using System;
using Cogpunk.Content.Bosses.CursedConductor.Buffs;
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
using R = Cogpunk.Content.Bosses.CursedConductor.CursedConductorRigData;

namespace Cogpunk.Content.Bosses.CursedConductor.Projectiles
{
	/// <summary>
	/// The Cursed Conductor's lantern bolt: a wailing ghost of ghost fire flung in a fan from his lantern, flying
	/// straight with a short trail of ghost fire behind it (redrawn 0.10.0, user 2026-12-02: "more ghostly, small
	/// trail"; art/bosses/cursedconductor/make_ghost_flame_art.py). A player it hits gets the <see
	/// cref="ConductorCurse"/>; where it lands on a block a <see cref="GhostRift"/> opens and a <see
	/// cref="NPCs.ConductorGhost"/> rises out of it <see cref="CursedConductor.RiftDelay"/> ticks later (none when the
	/// ghosts are at their cap). Four hand-drawn frames, never rotated: the face stays upright, the trail shows the way.
	/// <para>The landing rule (0.10.0, user 2026-12-02: the bolts "keep hitting the ceiling when he shoots close to
	/// it"): a bolt passes through blocks until it is clear of the ones it was thrown inside, and it only lands while
	/// it is going down. Bolts fly straight, so one thrown up or level never strikes a ceiling or a wall: it passes
	/// through, dimmed, and fades at the end of its life; one thrown down lands on the ground below it. Cheaper and
	/// surer than a timed pierce, which would let a bolt thrown down close to the floor sink through it.</para>
	/// <para>Only the first bolt of a fan to land opens a rift: <c>ai[1]</c> is the fan's token, claimed through
	/// <see cref="CursedConductor.ClaimVolleyGhost"/>. <c>ai[0]</c> = 1 when he was furious (out of town): its ghost
	/// is too.</para>
	/// </summary>
	public class ConductorFlame : CogpunkProjectile
	{
		public const int Lifetime = 150, FrameTicks = 5;
		/// <summary>The trail's puffs ride <c>oldPos[TrailFirst ..]</c>: the nearer positions are under the head.</summary>
		public const int TrailFirst = 2;
		/// <summary>Going down faster than this (px a tick) it lands on a block; level or up, it passes through.</summary>
		public const float LandingFall = 0.05f;
		public const float HeadOpacity = 0.88f, GlowOpacity = 0.3f, InBlockDim = 0.45f, SwayPixels = 2f;
		private static readonly float[] PuffOpacity = { 0.8f, 0.65f, 0.5f, 0.35f };   // R.FlameTrailFrames puffs

		private static Asset<Texture2D> trail;

		private bool landed, cleared, inBlock;

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = R.FlameFrames;
			ProjectileID.Sets.TrailCacheLength[Type] = TrailFirst + R.FlameTrailFrames;
			ProjectileID.Sets.TrailingMode[Type] = 0;          // positions only, every tick (decompiled Projectile.Update)
			if (!Main.dedServ) {
				trail = DepthLayers.RequestOptional("Cogpunk/Content/Bosses/CursedConductor/Projectiles/ConductorFlame_Trail");
			}
		}

		public override void Unload() {
			trail = null;
		}

		public override void SetDefaults() {
			Projectile.width = 16;
			Projectile.height = 16;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.tileCollide = false;                    // decided every tick in AI (the landing rule)
			Projectile.penetrate = 1;
			Projectile.timeLeft = Lifetime;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override void AI() {
			MathSafety.Sanitize(ref Projectile.velocity);
			// the landing rule; every side works it out from the same tiles and velocity (vanilla reads tileCollide after
			// AI, in Projectile.HandleMovement); SolidCollision clamps to the world's edges
			inBlock = Collision.SolidCollision(Projectile.position, Projectile.width, Projectile.height);
			cleared |= !inBlock;
			Projectile.tileCollide = cleared && Projectile.velocity.Y > LandingFall;
			if (++Projectile.frameCounter >= FrameTicks) {
				Projectile.frameCounter = 0;
				Projectile.frame = (Projectile.frame + 1) % R.FlameFrames;
			}
			if (!Main.dedServ) {
				float light = inBlock ? InBlockDim : 1f;
				Lighting.AddLight(Projectile.Center, 0.15f * light, 0.5f * light, 0.4f * light);
				if (!inBlock && Main.rand.NextBool(5) && CogpunkClientConfig.RollEffect()
					&& SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.CursedTorch, out Dust d)) {
					d.noGravity = true;
					d.scale *= 0.8f;
					d.velocity = -Projectile.velocity * 0.15f;
				}
			}
		}

		public override void OnHitPlayer(Player target, Player.HurtInfo info) {
			target.AddBuff(ModContent.BuffType<ConductorCurse>(), ConductorCurse.Ticks);
		}

		public override bool OnTileCollide(Vector2 oldVelocity) {
			landed = true;
			return true;
		}

		public override void OnKill(int timeLeft) {
			if (landed && Main.netMode != NetmodeID.MultiplayerClient && CursedConductor.ClaimVolleyGhost(Projectile)) {
				Vector2 back = Projectile.velocity.SafeNormalize(Vector2.UnitY) * 10f;
				CursedConductor.OpenRift(Projectile.GetSource_Death(), Projectile.Center - back, CursedConductor.RiftDelay, Projectile.ai[0] == 1f);
			}
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item10 with { Pitch = -0.3f, Volume = 0.5f, MaxInstances = 4 }, Projectile.Center);
			for (int i = 0; i < 8; i++) {
				if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.CursedTorch, out Dust d)) {
					d.noGravity = true;
					d.velocity *= 1.6f;
				}
			}
		}

		/// <summary>The trail's puffs, see-through and fading, swaying across the way it flies; then the head, a little
		/// see-through with its own light added over it (a ghost); all dimmer while it passes through blocks.</summary>
		public override bool PreDraw(ref Color lightColor) {
			float dim = inBlock ? InBlockDim : 1f;
			if (trail is { IsLoaded: true }) {
				Texture2D puffs = trail.Value;
				int cell = R.FlameTrailCell;
				Vector2 dir = Projectile.velocity.SafeNormalize(Vector2.UnitY);
				Vector2 across = new(-dir.Y, dir.X);
				Vector2 half = Projectile.Size * 0.5f - new Vector2(cell * 0.5f);
				int age = Lifetime - Projectile.timeLeft;
				for (int i = Math.Min(R.FlameTrailFrames, PuffOpacity.Length) - 1; i >= 0; i--) {
					int k = TrailFirst + i;
					if (k >= Projectile.oldPos.Length || Projectile.oldPos[k] == Vector2.Zero) {
						continue;                                  // not laid yet (its first ticks)
					}
					Vector2 sway = across * (MathF.Sin(age * 0.21f + i * 1.9f) * SwayPixels);
					Vector2 at = (Projectile.oldPos[k] + half + sway - Main.screenPosition).Floor();
					Rectangle puff = new(0, i * (cell + 2), cell, cell);
					Main.EntitySpriteDraw(puffs, at, puff, Color.White * (PuffOpacity[i] * dim), 0f, Vector2.Zero, 1f, SpriteEffects.None);
				}
			}
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			int size = R.FlameCell;
			Rectangle source = new(0, Math.Clamp(Projectile.frame, 0, R.FlameFrames - 1) * (size + 2), size, size);
			Vector2 head = (Projectile.Center - Main.screenPosition - new Vector2(size * 0.5f)).Floor();
			Main.EntitySpriteDraw(texture, head, source, Color.White * (HeadOpacity * dim), 0f, Vector2.Zero, 1f, SpriteEffects.None);
			Main.EntitySpriteDraw(texture, head, source, new Color(255, 255, 255, 0) * (GlowOpacity * dim), 0f, Vector2.Zero, 1f,
				SpriteEffects.None);                               // its light, added (alpha 0 in the premultiplied batch)
			return false;
		}
	}
}
