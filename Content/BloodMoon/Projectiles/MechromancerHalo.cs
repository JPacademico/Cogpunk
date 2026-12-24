using System;
using Cogpunk.Content.BloodMoon.NPCs;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.BloodMoon.NPCs.MechromancerRigData;

namespace Cogpunk.Content.BloodMoon.Projectiles
{
	/// <summary>
	/// The Mechromancer's halo, thrown (0.72.0): the broken gear that turns behind it leaves its claw as a saw, slows to a stop past
	/// its prey, hangs there a moment and flies back to its master's shoulders. <c>ai[0]</c> its master's index, <c>ai[1]</c> its age;
	/// both ride its syncs and every side runs the same flight. It goes through walls and players; it hurts within its teeth's circle
	/// (<see cref="HitRadius"/>), not its box's corners.
	/// <para>It tells its master it is out every tick (<see cref="Mechromancer.HaloAway"/>), so nothing has to search for it. Back
	/// home it is worn again; destroyed on the way (a weapon's skill cuts it like any other projectile) it shatters, and its master
	/// goes without one until it has burnt itself together (<see cref="Mechromancer.HaloRegrow"/>). No master left: it shatters.</para>
	/// </summary>
	public class MechromancerHalo : CogpunkProjectile
	{
		public const int OutTicks = 50, HangTicks = 18, LifeTicks = 360;
		public const float Speed = 15f;                          // as it leaves, slowing evenly to a stop: 24 tiles out
		public const float BackAccel = 0.6f, BackSpeed = 14f;
		public const int HitRadius = 42;                         // its teeth reach 48
		public const float CatchRange = 30f, CatchSlack = 80f;
		private const int Columns = 6, Pad = 2;

		private static Asset<Texture2D> brass, glow;

		public override void SetStaticDefaults() {
			ProjectileID.Sets.TrailCacheLength[Type] = 8;
			ProjectileID.Sets.TrailingMode[Type] = 0;
			brass = DepthLayers.RequestOptional(Texture);
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void Unload() {
			brass = glow = null;
		}

		public override void SetDefaults() {
			Projectile.width = HitRadius * 2;
			Projectile.height = HitRadius * 2;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.tileCollide = false;
			Projectile.penetrate = -1;
			Projectile.timeLeft = LifeTicks;
			Projectile.aiStyle = -1;
		}

		private Mechromancer Master {
			get {
				int i = (int)Projectile.ai[0];
				return i >= 0 && i < Main.maxNPCs && Main.npc[i].active && Main.npc[i].ModNPC is Mechromancer m ? m : null;
			}
		}

		public override void AI() {
			MathSafety.Sanitize(ref Projectile.velocity);
			Mechromancer master = Master;
			if (master == null) {
				Projectile.Kill();
				return;
			}
			master.HaloAway = 3;
			if (Projectile.localAI[0] == 0f) {
				Projectile.localAI[0] = Projectile.velocity.X > 0f ? 1f : -1f;      // drawn as it was thrown, out and back
			}
			float t = Projectile.ai[1]++;
			if (t < OutTicks) {
				Projectile.velocity *= (OutTicks - t - 1f) / (OutTicks - t);
			}
			else if (t < OutTicks + HangTicks) {
				Projectile.velocity = Vector2.Zero;
			}
			else {
				Vector2 home = master.HaloHome - Projectile.Center;
				if (home.LengthSquared() < CatchRange * CatchRange) {
					Projectile.Kill();
					return;
				}
				Projectile.velocity = home.SafeNormalize(Vector2.Zero) * Math.Min(BackSpeed, (t - OutTicks - HangTicks + 1f) * BackAccel);
			}
			if ((t == OutTicks || t == OutTicks + HangTicks) && Projectile.owner == Main.myPlayer) {
				Projectile.netUpdate = true;                       // where it stopped, as the server has it
			}
			if (!Main.dedServ) {
				Effects((int)t);
			}
		}

		private void Effects(int t) {
			Lighting.AddLight(Projectile.Center, 0.18f, 0.65f, 0.5f);
			if (t % 9 == 0) {
				SoundEngine.PlaySound(SoundID.Item22 with { Pitch = 0.35f, Volume = 0.28f, MaxInstances = 3 }, Projectile.Center);
			}
			if (t == OutTicks + HangTicks) {
				SoundEngine.PlaySound(SoundID.Item71 with { Pitch = -0.1f, Volume = 0.6f }, Projectile.Center);      // here it comes again
			}
			if (Main.rand.NextBool(2) && CogpunkClientConfig.RollEffect()) {
				RimSpark(Projectile.Center, Projectile.velocity * 0.2f, 3.2f);
			}
		}

		/// <summary>A spark of soul fire thrown off its teeth along its turn.</summary>
		internal static void RimSpark(Vector2 centre, Vector2 drift, float speed) {
			Vector2 out_ = Main.rand.NextFloat(MathHelper.TwoPi).ToRotationVector2();
			if (SafeSpawn.TryNewDust(centre + out_ * R.HaloRadius - new Vector2(4f), 8, 8, Mechromancer.SoulDust, out Dust d)) {
				d.noGravity = true;
				d.velocity = new Vector2(-out_.Y, out_.X) * speed + drift;
				d.scale = 1.1f;
			}
		}

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			Vector2 c = Projectile.Center;
			float dx = c.X - MathHelper.Clamp(c.X, targetHitbox.Left, targetHitbox.Right);
			float dy = c.Y - MathHelper.Clamp(c.Y, targetHitbox.Top, targetHitbox.Bottom);
			return dx * dx + dy * dy < HitRadius * HitRadius;
		}

		public override void OnKill(int timeLeft) {
			Mechromancer master = Master;
			bool caught = master != null && Projectile.ai[1] > OutTicks + HangTicks
				&& Vector2.DistanceSquared(master.HaloHome, Projectile.Center) < CatchSlack * CatchSlack;
			if (master != null) {
				master.HaloBack(caught);
			}
			if (Main.dedServ) {
				return;
			}
			if (caught) {
				SoundEngine.PlaySound(SoundID.Item37 with { Pitch = -0.4f, Volume = 0.45f }, Projectile.Center);
				return;
			}
			Shatter(Projectile.GetSource_Death(), Projectile.Center, Projectile.velocity * 0.4f);
		}

		/// <summary>Clients: the ring in four pieces and its fire going out.</summary>
		internal static void Shatter(Terraria.DataStructures.IEntitySource source, Vector2 centre, Vector2 drift) {
			SoundEngine.PlaySound(SoundID.NPCDeath14 with { Pitch = 0.4f, Volume = 0.6f }, centre);
			ModGore piece = null;
			bool has = ModContent.GetInstance<CogpunkMod>()?.TryFind("Mechromancer_GoreHalo", out piece) == true;
			for (int k = 0; k < 4; k++) {
				Vector2 away = (k * MathHelper.PiOver2 + MathHelper.PiOver4).ToRotationVector2();
				if (has && SafeSpawn.TryNewGore(source, centre + away * 30f - new Vector2(26f, 15f), away * 3f + drift, piece.Type, out Gore g)) {
					g.rotation = k * MathHelper.PiOver2 + MathHelper.PiOver4 * 3f;
				}
			}
			for (int k = 0; k < 24; k++) {
				Vector2 away = (k * MathHelper.TwoPi / 24f).ToRotationVector2();
				if (SafeSpawn.TryNewDust(centre + away * R.HaloRadius * 0.8f - new Vector2(4f), 8, 8, k % 3 == 0 ? DustID.Copper : Mechromancer.SoulDust, out Dust d)) {
					d.noGravity = k % 3 != 0;
					d.velocity = away * Main.rand.NextFloat(1f, 4f) + drift;
					d.scale = 1.2f;
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			int frame = (int)Projectile.ai[1] % R.HaloFrames;
			bool flip = Projectile.localAI[0] > 0f;
			for (int k = 6; k >= 2; k -= 2) {                      // its fire, left behind in the air
				if (k < Projectile.oldPos.Length && Projectile.oldPos[k] != Vector2.Zero) {
					Draw(Main.spriteBatch, Projectile.oldPos[k] + Projectile.Size * 0.5f - Main.screenPosition, frame - k, true, Color.Transparent,
						new Color(255, 255, 255, 0) * (0.5f - k * 0.06f), flip, 1f);
				}
			}
			Draw(Main.spriteBatch, Projectile.Center - Main.screenPosition, frame, true, Color.Lerp(lightColor, Color.White, 0.4f), Color.White, flip, 1f);
			return false;
		}

		/// <summary>The halo round <paramref name="centre"/> (screen px): its brass in <paramref name="light"/>, its fire in <paramref
		/// name="fire"/>; <paramref name="hot"/> its frames with the fire blown long. The sheet: a quarter turn cold, the same hot.</summary>
		internal static void Draw(SpriteBatch spriteBatch, Vector2 centre, int frame, bool hot, Color light, Color fire, bool flip, float scale) {
			if (brass?.IsLoaded != true) {
				return;
			}
			frame = (frame % R.HaloFrames + R.HaloFrames) % R.HaloFrames + (hot ? R.HaloFrames : 0);
			Rectangle source = new(frame % Columns * (R.HaloCell + Pad), frame / Columns * (R.HaloCell + Pad), R.HaloCell, R.HaloCell);
			if (source.Bottom > brass.Value.Height || source.Right > brass.Value.Width) {
				return;                                          // the fallback texture: nothing rather than garbage
			}
			Vector2 at = new(MathF.Round(centre.X), MathF.Round(centre.Y));
			SpriteEffects effects = flip ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
			Vector2 origin = new(R.HaloCell * 0.5f);
			if (light.A > 0) {
				spriteBatch.Draw(brass.Value, at, source, light, 0f, origin, scale, effects, 0f);
			}
			if (glow?.IsLoaded == true && source.Bottom <= glow.Value.Height) {
				spriteBatch.Draw(glow.Value, at, source, fire, 0f, origin, scale, effects, 0f);
			}
		}
	}
}
