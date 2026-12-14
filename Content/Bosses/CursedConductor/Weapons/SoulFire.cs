using System;
using Cogpunk.Content.OldBrassTown.Accessories;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.CursedConductor.Weapons
{
	/// <summary>
	/// A lost soul let go by the <see cref="CursedLantern"/>: a slow violet wisp. While an enemy is within <see
	/// cref="HomingRange"/> of it it bends towards the closest one at <see cref="ChaseSpeed"/>; with none that close
	/// it coasts on (about 14 tiles, <see cref="Slow"/>), slows to a drift (<see cref="DriftSpeed"/>) and floats
	/// there, bobbing, until one comes or its <see cref="Lifetime"/> runs out. It bursts on the first enemy it
	/// touches.
	/// <para>0.10.0 (user, 2026-12-02: "make so the projectiles can go through walls. also make so projectiles that are
	/// currently hoaming on an enemy cant vanish during it"): a soul passes through blocks (a ghost), and while it chases
	/// an enemy its life holds at <see cref="ChaseHold"/> ticks, so it never runs out mid-chase, and the cap of <see
	/// cref="MaxSouls"/> counts and fades drifting souls only. Lost its enemy, it fades out over <see
	/// cref="FadeTicks"/> unless it finds another.</para>
	/// <para>Finite all the same: a soul still chasing after <see cref="MaxChaseAge"/> ticks (an enemy it can't catch)
	/// stops being held. How many live at once is bounded by the lantern's use time and mana. The target index is
	/// bounds-checked.</para>
	/// </summary>
	public class SoulFire : CogpunkProjectile
	{
		public const float HomingRange = 10f * 16f;
		public const float ChaseSpeed = 3.5f;
		public const float DriftSpeed = 0.35f;
		public const float Turn = 0.08f;                     // how fast it bends towards its target (a lerp a tick)
		public const float Slow = 0.985f;                    // its speed's decay a tick with no enemy near: it coasts ~14 tiles, then floats
		public const int Lifetime = 300;
		public const int MaxSouls = 4;
		public const int FadeTicks = 30;                     // the oldest soul's fade when a new one goes over the limit
		public const int ChaseHold = FadeTicks + 2;          // its life while it chases: never under this
		public const int MaxChaseAge = 900;                  // ticks of age after which a chase no longer holds it
		public const int SeekInterval = 6;
		public const int Frames = 4, FrameTicks = 5;
		private const int FrameW = 20, FrameH = 28;

		private static Asset<Texture2D> glow;

		/// <summary>ai[1] = 1: fading out, pushed over the limit by a newer soul (synced).</summary>
		public bool Fading {
			get => Projectile.ai[1] == 1f;
			private set => Projectile.ai[1] = value ? 1f : 0f;
		}

		/// <summary>Ticks since it was let go (localAI[0]: counted the same on every side; its life is held while it
		/// chases, so this is its clock).</summary>
		private int Age => (int)Projectile.localAI[0];

		/// <summary>Chasing an enemy now: the cap passes it over and its life holds.</summary>
		public bool Chasing => !Fading && ValidTarget(Target);

		/// <summary>ai[0] = target + 1, so 0 is "none" (synced).</summary>
		private int Target {
			get => (int)Projectile.ai[0] - 1;
			set => Projectile.ai[0] = value + 1;
		}

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = Frames;
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void Unload() {
			glow = null;
		}

		public override void SetDefaults() {
			Projectile.width = 14;
			Projectile.height = 14;
			Projectile.friendly = true;
			Projectile.hostile = false;
			Projectile.DamageType = DamageClass.Magic;
			Projectile.penetrate = 1;
			Projectile.tileCollide = false;                // a ghost: through blocks (0.10.0)
			Projectile.ignoreWater = true;
			Projectile.timeLeft = Lifetime;
			Projectile.aiStyle = -1;
		}

		public override void OnSpawn(IEntitySource source) {
			if (Projectile.owner != Main.myPlayer) {
				return;
			}
			int count = 0, oldest = -1, oldestAge = -1;
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (p.type == Type && p.owner == Projectile.owner && p.whoAmI != Projectile.whoAmI && p.ModProjectile is SoulFire soul
					&& !soul.Fading && !soul.Chasing) {             // the cap is the drifting souls': a chasing one never fades
					count++;
					if (soul.Age > oldestAge) {
						oldestAge = soul.Age;
						oldest = p.whoAmI;
					}
				}
			}
			if (count >= MaxSouls && oldest >= 0 && Main.projectile[oldest].ModProjectile is SoulFire old) {
				old.Fading = true;                             // the oldest soul fades out (every side: ai[1] is synced)
				Main.projectile[oldest].timeLeft = Math.Min(Main.projectile[oldest].timeLeft, FadeTicks);
				Main.projectile[oldest].netUpdate = true;
			}
		}

		private bool ValidTarget(int index) {
			if (index < 0 || index >= Main.maxNPCs) {
				return false;
			}
			NPC npc = Main.npc[index];
			return npc.CanBeChasedBy(Projectile) && Vector2.DistanceSquared(npc.Center, Projectile.Center) < HomingRange * HomingRange;
		}

		/// <summary>The closest enemy within <see cref="HomingRange"/> of the soul, or -1.</summary>
		private int Seek() {
			int best = -1;
			float bestDistance = HomingRange * HomingRange;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (!npc.CanBeChasedBy(Projectile)) {
					continue;
				}
				float d = Vector2.DistanceSquared(npc.Center, Projectile.Center);
				if (d < bestDistance) {
					bestDistance = d;
					best = npc.whoAmI;
				}
			}
			return best;
		}

		/// <summary>A fading soul hurts nothing.</summary>
		public override bool? CanDamage() => Fading ? false : null;

		public override void AI() {
			if (Fading) {
				if (Projectile.timeLeft > FadeTicks) {
					Projectile.timeLeft = FadeTicks;           // other sides learn of the fade from ai[1]
				}
				Projectile.velocity *= 0.9f;                   // it stops and gutters out where it is
				MathSafety.Sanitize(ref Projectile.velocity);
				if (!Main.dedServ) {
					float glow = Projectile.timeLeft / (float)FadeTicks;
					Lighting.AddLight(Projectile.Center, 0.32f * glow, 0.26f * glow, 0.62f * glow);
				}
				return;
			}
			int age = (int)++Projectile.localAI[0];
			if (age % SeekInterval == 0 || !ValidTarget(Target)) {
				int next = Seek();
				if (next != Target) {
					Target = next;
					if (Projectile.owner == Main.myPlayer) {
						Projectile.netUpdate = true;        // only when it changes
					}
				}
			}
			if (ValidTarget(Target)) {
				Vector2 want = (StarPlatinumHoming.AimPoint(Projectile, Main.npc[Target]) - Projectile.Center).SafeNormalize(Vector2.UnitY) * ChaseSpeed;
				Projectile.velocity = Vector2.Lerp(Projectile.velocity, want, Turn);
				if (age < MaxChaseAge && Projectile.timeLeft < ChaseHold) {
					Projectile.timeLeft = ChaseHold;          // it never runs out mid-chase (every side: the target is synced)
				}
			}
			else if (Projectile.velocity.LengthSquared() > DriftSpeed * DriftSpeed) {
				Projectile.velocity *= Slow;                // no enemy close: it slows to a drift and floats there
			}
			MathSafety.Sanitize(ref Projectile.velocity);
			if (++Projectile.frameCounter >= FrameTicks) {
				Projectile.frameCounter = 0;
				Projectile.frame = (Projectile.frame + 1) % Frames;
			}
			if (!Main.dedServ) {
				Lighting.AddLight(Projectile.Center, 0.32f, 0.26f, 0.62f);
				if (Main.rand.NextBool(6) && CogpunkClientConfig.RollEffect()
					&& SafeSpawn.TryNewDust(Projectile.Center - new Vector2(4f), 8, 8, DustID.PurpleTorch, out Dust d)) {
					d.noGravity = true;
					d.velocity = d.velocity * 0.3f - Projectile.velocity * 0.2f;
					d.scale = 0.9f;
				}
			}
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ) {
				return;
			}
			if (Fading) {                                      // faded out: a last wisp, no burst
				if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.PurpleTorch, out Dust wisp)) {
					wisp.noGravity = true;
					wisp.velocity *= 0.4f;
				}
				return;
			}
			SoundEngine.PlaySound(SoundID.NPCDeath6 with { Pitch = 0.4f, Volume = 0.35f, MaxInstances = 4 }, Projectile.Center);
			for (int i = 0; i < 8; i++) {
				if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.PurpleTorch, out Dust d)) {
					d.noGravity = true;
					d.velocity *= 1.6f;
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			int frame = Math.Clamp(Projectile.frame, 0, Frames - 1);
			Rectangle source = new(0, frame * (FrameH + 2), FrameW, FrameH);
			if (source.Bottom > texture.Height) {
				return false;                               // the fallback texture: draw nothing rather than garbage
			}
			float bob = Age / 20 % 2 * 2f;                      // a 0/2 px bob (one art pixel; never -1/+1)
			Vector2 at = (Projectile.Center - Main.screenPosition - new Vector2(FrameW * 0.5f, FrameH * 0.5f + 4f)).Floor();
			at.Y += bob;
			float fade = Projectile.timeLeft < FadeTicks ? Projectile.timeLeft / (float)FadeTicks : 1f;
			Main.EntitySpriteDraw(texture, at, source, Color.Lerp(lightColor, Color.White, 0.6f) * fade, 0f, Vector2.Zero, 1f, SpriteEffects.None);
			if (glow?.IsLoaded == true) {
				Main.EntitySpriteDraw(glow.Value, at, source, Color.White * fade, 0f, Vector2.Zero, 1f, SpriteEffects.None);
			}
			return false;
		}
	}
}
