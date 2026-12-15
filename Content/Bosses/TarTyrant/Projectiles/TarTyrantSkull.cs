using System;
using Cogpunk.Content.Junkyard.Tar;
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

namespace Cogpunk.Content.Bosses.TarTyrant.Projectiles
{
	/// <summary>
	/// The Tar Tyrant's flung skull (0.44.0, user: "tar tyrant should shoot a slightly homing dodgeable skull (like the weapon he
	/// drops) instead of a bone volley now (same frequency)"): the Tar Bone Staff's tyrant skull (its own sprite and burst, the
	/// staff being made of his bones and tar), thrown out of the vent on his back every 3.5 s as the bones were. It rises off his
	/// back, then turns towards its target at <see cref="Turn"/> a tick at most at a constant <see cref="Speed"/>: it follows a
	/// player who stands still, and a player who runs across its line or doubles back gets past it (its turning circle is about
	/// fourteen tiles across). It bites once and bursts, on a player (the server sees it reach them) or a wall; it gives the Tar
	/// Plague as every hit of his does. <c>ai[0]</c> = the target, <c>ai[1]</c> = burst (1); the server resends it now and then
	/// (its path depends on the target's position).
	/// </summary>
	public class TarTyrantSkull : CogpunkProjectile
	{
		public const float Speed = 6f;
		public const float Turn = 0.026f;                         // rad a tick: about 1.5 degrees ("slightly homing")
		public const int Lifetime = 210;
		public const int ArmTicks = 18;                           // out of his body before walls stop it
		public const int ResyncTicks = 15;
		public const int JawFrames = 3, JawFrameTicks = 5;
		public const int FrameWidth = 32, FrameHeight = 22, FrameStride = 24;
		public const int BlastFrames = 6, BlastFrameTicks = 3, BlastTicks = BlastFrames * BlastFrameTicks;
		public const int BlastFrameSize = 80, BlastFrameStride = 82;

		private static Asset<Texture2D> blast;

		public override string Texture => "Cogpunk/Content/Junkyard/Weapons/TyrantSkullBolt";

		private ref float TargetIndex => ref Projectile.ai[0];
		private ref float Burst => ref Projectile.ai[1];
		private ref float Age => ref Projectile.localAI[0];
		private ref float BurstAge => ref Projectile.localAI[1];

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = JawFrames;
			if (!Main.dedServ) {
				blast = Core.Visuals.DepthLayers.RequestOptional("Cogpunk/Content/Junkyard/Weapons/TyrantSkullBlast");
			}
		}

		public override void Unload() {
			blast = null;
		}

		public override void SetDefaults() {
			Projectile.width = 20;
			Projectile.height = 20;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.timeLeft = Lifetime;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override void AI() {
			MathSafety.Sanitize(ref Projectile.velocity);
			if (Burst >= 1f) {
				UpdateBurst();
				return;
			}
			Age++;
			Projectile.tileCollide = Age >= ArmTicks;
			Player target = Target();
			if (target != null && Age > 8f) {
				float want = (target.Center - Projectile.Center).ToRotation();
				float now = Projectile.velocity.ToRotation();
				float turn = MathHelper.Clamp(MathHelper.WrapAngle(want - now), -Turn, Turn);
				Projectile.velocity = (now + turn).ToRotationVector2() * Speed;
			}
			Projectile.direction = Projectile.velocity.X >= 0f ? 1 : -1;
			Projectile.spriteDirection = Projectile.direction;
			Projectile.rotation = Projectile.direction > 0 ? Projectile.velocity.ToRotation() : (-Projectile.velocity).ToRotation();
			if (++Projectile.frameCounter >= JawFrameTicks) {
				Projectile.frameCounter = 0;
				Projectile.frame = (Projectile.frame + 1) % JawFrames;
			}
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				if (Age % ResyncTicks == 0f) {
					Projectile.netUpdate = true;
				}
				foreach (Player p in Main.ActivePlayers) {
					if (!p.dead && p.Hitbox.Intersects(Projectile.Hitbox)) {
						StartBurst();                              // it bit (the hit itself is the player's own client's)
						Projectile.netUpdate = true;
						break;
					}
				}
			}
			if (Main.dedServ) {
				return;
			}
			Lighting.AddLight(Projectile.Center, 0.3f, 0.22f, 0.55f);
			if (Main.rand.NextBool(3) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, ModContent.DustType<TarSplash>(), out Dust drip)) {
				drip.velocity = -Projectile.velocity * 0.2f;
			}
		}

		/// <summary>The target in <c>ai[0]</c>, else the nearest living player within 60 tiles (each side alike).</summary>
		private Player Target() {
			int i = (int)TargetIndex;
			if (i >= 0 && i < Main.maxPlayers && Main.player[i].active && !Main.player[i].dead) {
				return Main.player[i];
			}
			Player best = null;
			float bestD = 960f * 960f;
			foreach (Player p in Main.ActivePlayers) {
				if (p.dead) {
					continue;
				}
				float d = Vector2.DistanceSquared(p.Center, Projectile.Center);
				if (d < bestD) {
					bestD = d;
					best = p;
				}
			}
			return best;
		}

		private void StartBurst() {
			Burst = 1f;
			Projectile.velocity = Vector2.Zero;
			Projectile.tileCollide = false;
			Projectile.timeLeft = BlastTicks + 2;
		}

		private void UpdateBurst() {
			Projectile.velocity = Vector2.Zero;
			if (BurstAge == 0f && !Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item14 with { Volume = 0.5f, Pitch = 0.1f, MaxInstances = 4 }, Projectile.Center);
				SoundEngine.PlaySound(SoundID.NPCHit2 with { Volume = 0.6f, Pitch = -0.3f, MaxInstances = 4 }, Projectile.Center);
				for (int i = 0; i < 12 && CogpunkClientConfig.RollEffect(); i++) {
					Vector2 v = Main.rand.NextVector2CircularEdge(1f, 1f) * Main.rand.NextFloat(2f, 5f);
					if (SafeSpawn.TryNewDust(Projectile.Center - new Vector2(8f), 16, 16, i % 3 == 0 ? DustID.Bone : ModContent.DustType<TarSplash>(),
						out Dust d, v.X, v.Y)) {
						d.velocity = v;
					}
				}
			}
			BurstAge++;
			if (Projectile.timeLeft > BlastTicks + 2) {
				Projectile.timeLeft = BlastTicks + 2;
			}
		}

		public override bool? CanDamage() => Burst >= 1f ? false : null;

		public override bool OnTileCollide(Vector2 oldVelocity) {
			StartBurst();                                          // every side: the wall is the same wall
			return false;
		}

		public override void OnHitPlayer(Player target, Player.HurtInfo info) {
			target.AddBuff(ModContent.BuffType<TarPlague>(), TarTyrant.PlagueTicks);
		}

		public override bool PreDraw(ref Color lightColor) {
			if (Burst >= 1f) {
				if (blast?.IsLoaded == true) {
					int f = Math.Clamp((int)BurstAge / BlastFrameTicks, 0, BlastFrames - 1);
					Rectangle frame = new(0, f * BlastFrameStride, BlastFrameSize, BlastFrameSize);
					if (frame.Bottom <= blast.Value.Height) {
						Vector2 at = (Projectile.Center - Main.screenPosition - new Vector2(BlastFrameSize * 0.5f)).Floor();
						Main.EntitySpriteDraw(blast.Value, at, frame, Color.White, 0f, Vector2.Zero, 1f, SpriteEffects.None);
					}
				}
				return false;
			}
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			Rectangle source = new(0, Math.Clamp(Projectile.frame, 0, JawFrames - 1) * FrameStride, FrameWidth, FrameHeight);
			if (source.Bottom > texture.Height) {
				return false;
			}
			Vector2 position = Projectile.Center - Main.screenPosition + new Vector2(0f, Projectile.gfxOffY);
			SpriteEffects effects = Projectile.spriteDirection < 0 ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
			Main.EntitySpriteDraw(texture, position, source, Projectile.GetAlpha(lightColor), Projectile.rotation,
				new Vector2(FrameWidth, FrameHeight) * 0.5f, 1f, effects);
			Main.EntitySpriteDraw(texture, position, source, new Color(150, 110, 255, 0) * 0.35f, Projectile.rotation,
				new Vector2(FrameWidth, FrameHeight) * 0.5f, 1f, effects);
			return false;
		}
	}
}
