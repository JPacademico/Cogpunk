using System;
using Cogpunk.Content.Junkyard.Tar;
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
using R = Cogpunk.Content.Bosses.TarTyrant.TarTyrantRigData;

namespace Cogpunk.Content.Bosses.TarTyrant.Projectiles
{
	/// <summary>
	/// One stretch of Tar Tyrant's summoned bone row: <see cref="Bones"/> bones, one per tile column
	/// (<see cref="BoneSpacing"/> px apart), so the stretches side by side leave no gap on the ground (0.22.0, user:
	/// "the pike row attack now should cover all the ground (no free spaces) to force the player to dodge by jumping").
	/// <para>Each bone boils as a tar patch first (the warning: <see cref="TarTyrant.SummonEruptTick"/> -
	/// <see cref="TarTyrant.SummonFieldTick"/> ticks or more), then bursts up when the wave from the boss reaches its
	/// column (<see cref="TarTyrant.SpikeWaveSpeed"/> px a tick), stands <see cref="HoldTicks"/> and sinks: a ripple of
	/// bones running out along the ground. A spot is dangerous for 18 ticks, which a vanilla jump clears when it starts
	/// 7 to 18 ticks before the bone under the player breaks out (decompiled <c>Player.JumpMovement</c>: 5.01 px a tick
	/// for 16 ticks, then 0.4 px/tick of gravity, a 98 px apex; the bone's hitbox is <see cref="HitboxHeight"/>, its thin
	/// tip left out): 12 ticks of slack standing, 14 jumping towards the wave, almost none running away from it
	/// (<c>tools/sim/tartyrant_bone_row_sim.py</c>).</para>
	/// <para>D2: the server spawns the stretch with <c>ai[0]</c> the warning (ticks), <c>ai[1]</c> the height the
	/// ground is looked for from (the target's feet) and <c>ai[2]</c> the wave's origin (the boss's x); every side finds
	/// each bone's ground itself on its first tick (the same bounded search as the boss's,
	/// <see cref="TarTyrant.FindSurface(float, float, int, int, out bool)"/>) and counts its own age
	/// (<c>localAI[0]</c>), so every client shows the same row and judges its own player's hits. Its own hitbox is one
	/// bone's (the middle of the stretch, for tooling and culling); <see cref="Colliding"/> tests every bone.</para>
	/// </summary>
	public class TarTyrantBoneSpike : CogpunkProjectile
	{
		public const int Bones = 6;
		public const float BoneSpacing = 16f;
		public const int HitboxWidth = 16, HitboxHeight = 64;
		public const int MinWarnTicks = 30, MaxDelayTicks = 240;
		public const int WarnFrameTicks = 6, RiseFrameTicks = 3, HoldFrameTicks = 8, SinkFrameTicks = 3;
		public const int RiseTicks = R.SpikeRiseFrames * RiseFrameTicks;
		public const int HoldTicks = 9;
		public const int SinkTicks = R.SpikeSinkFrames * SinkFrameTicks;
		public const int SearchUp = 14, SearchDown = 30;
		private static readonly float[] RiseReach = { 0.32f, 0.78f, 1f, 1f };

		private ref float Warn => ref Projectile.ai[0];
		private ref float GroundFrom => ref Projectile.ai[1];
		private ref float WaveOrigin => ref Projectile.ai[2];
		private ref float Age => ref Projectile.localAI[0];

		private float[] ground;                        // per bone: the ground's top (world px), NaN: no bone in that column
		private int[] delay;                           // per bone: ticks from spawn to its eruption
		private bool laidOut;

		public override void SetDefaults() {
			Projectile.width = HitboxWidth;
			Projectile.height = HitboxHeight;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.penetrate = -1;
			Projectile.timeLeft = MaxDelayTicks + RiseTicks + HoldTicks + SinkTicks;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
			ground = new float[Bones];                 // per instance (SetDefaults runs on each projectile's own copy)
			delay = new int[Bones];
		}

		/// <summary>The x of bone <paramref name="k"/> (world px): a tile column's centre when the stretch's centre sits on a tile edge.</summary>
		private float BoneX(int k) => Projectile.Center.X + (k - (Bones - 1) * 0.5f) * BoneSpacing;

		/// <summary>Every side, once: each bone's ground and eruption tick, and the stretch's lifetime.</summary>
		private void LayOut() {
			laidOut = true;
			int warn = (int)Math.Clamp(Warn, MinWarnTicks, MaxDelayTicks);
			int last = 0;
			for (int k = 0; k < Bones; k++) {
				float x = BoneX(k);
				float y = TarTyrant.FindSurface(x, GroundFrom, SearchUp, SearchDown, out _);
				ground[k] = y == float.MaxValue ? float.NaN : y;
				float distance = Math.Abs(x - WaveOrigin);
				int lag = float.IsFinite(distance) ? (int)Math.Min(distance / TarTyrant.SpikeWaveSpeed, MaxDelayTicks) : 0;
				delay[k] = Math.Clamp(warn + lag, MinWarnTicks, MaxDelayTicks);
				last = Math.Max(last, delay[k]);
			}
			Projectile.timeLeft = last + RiseTicks + HoldTicks + SinkTicks + 1;
		}

		/// <summary>Ticks since bone <paramref name="k"/> broke the surface (negative while its patch still boils).</summary>
		private int Out(int k) => (int)Age - delay[k];

		public override void AI() {
			Projectile.velocity = Vector2.Zero;
			if (!laidOut) {
				LayOut();
			}
			Age++;
			if (Main.dedServ) {
				return;
			}
			bool boiling = false;
			int erupting = -1;
			for (int k = 0; k < Bones; k++) {
				if (float.IsNaN(ground[k])) {
					continue;
				}
				int e = Out(k);
				if (e < 0) {
					boiling = true;
				}
				else if (e == 0) {
					erupting = k;
					if (k % 2 == 0 && CogpunkClientConfig.RollEffect()) {
						Vector2 at = new(BoneX(k), ground[k]);
						for (int i = 0; i < 2; i++) {
							if (SafeSpawn.TryNewDust(at - new Vector2(8f, 8f), 16, 8, i == 0 ? DustID.Bone : ModContent.DustType<TarSplash>(), out Dust d)) {
								d.velocity = new Vector2(Main.rand.NextFloat(-2f, 2f), -Main.rand.NextFloat(2f, 5f));
							}
						}
					}
				}
			}
			if (erupting >= 0 && (erupting == 0 || erupting == Bones - 1)) {
				Vector2 at = new(BoneX(erupting), ground[erupting]);
				SoundEngine.PlaySound(SoundID.NPCDeath2 with { Pitch = -0.2f, Volume = 0.45f, MaxInstances = 6, PitchVariance = 0.25f }, at);
			}
			if (boiling) {
				int k = (int)Age / 3 % Bones;                                         // one column a tick, round the stretch
				if (!float.IsNaN(ground[k]) && Out(k) < 0) {
					Vector2 at = new(BoneX(k), ground[k]);
					Lighting.AddLight(at - new Vector2(0f, 6f), 0.22f, 0.1f, 0.03f);
					if ((int)Age % 10 == 0 && CogpunkClientConfig.RollEffect()
						&& SafeSpawn.TryNewDust(at - new Vector2(8f, 6f), 16, 6, ModContent.DustType<TarSplash>(), out Dust d)) {
						d.velocity = new Vector2(Main.rand.NextFloat(-0.6f, 0.6f), -Main.rand.NextFloat(1f, 2.4f));
					}
				}
			}
		}

		/// <summary>How much of bone <paramref name="k"/> is out of the ground (0..1), from the drawn frames.</summary>
		private float Reach(int k) {
			int e = Out(k);
			if (e < 0) {
				return 0f;
			}
			if (e < RiseTicks) {
				return RiseReach[Math.Clamp(e / RiseFrameTicks, 0, RiseReach.Length - 1)];
			}
			return e < RiseTicks + HoldTicks ? 1f : 0f;
		}

		private bool Hurts(int k) {
			int e = Out(k);
			return e >= RiseFrameTicks && e < RiseTicks + HoldTicks;
		}

		public override bool CanHitPlayer(Player target) {
			if (!laidOut) {
				return false;
			}
			for (int k = 0; k < Bones; k++) {
				if (!float.IsNaN(ground[k]) && Hurts(k)) {
					return true;
				}
			}
			return false;
		}

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			if (!laidOut) {
				return false;
			}
			for (int k = 0; k < Bones; k++) {
				if (float.IsNaN(ground[k]) || !Hurts(k)) {
					continue;
				}
				int h = (int)(HitboxHeight * Reach(k));
				if (h <= 0) {
					continue;
				}
				Rectangle bone = new((int)(BoneX(k) - HitboxWidth * 0.5f), (int)ground[k] - h, HitboxWidth, h);
				if (bone.Intersects(targetHitbox)) {
					return true;
				}
			}
			return false;
		}

		public override void OnHitPlayer(Player target, Player.HurtInfo info) {
			target.AddBuff(ModContent.BuffType<TarPlague>(), TarTyrant.PlagueTicks);
		}

		private int Frame(int k) {
			int e = Out(k);
			if (e < 0) {
				return R.SpikeWarn0 + ((int)Age / WarnFrameTicks + k) % R.SpikeWarnFrames;   // neighbours bubble out of step
			}
			if (e < RiseTicks) {
				return R.SpikeRise0 + Math.Min(R.SpikeRiseFrames - 1, e / RiseFrameTicks);
			}
			if (e < RiseTicks + HoldTicks) {
				return R.SpikeHold0 + ((e - RiseTicks) / HoldFrameTicks + k) % R.SpikeHoldFrames;
			}
			return R.SpikeSink0 + Math.Min(R.SpikeSinkFrames - 1, (e - RiseTicks - HoldTicks) / SinkFrameTicks);
		}

		public override bool PreDraw(ref Color lightColor) {
			if (!laidOut) {
				return false;
			}
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			for (int k = 0; k < Bones; k++) {
				if (float.IsNaN(ground[k]) || Out(k) >= RiseTicks + HoldTicks + SinkTicks) {
					continue;
				}
				Rectangle source = new(0, Frame(k) * (R.SpikeHeight + 2), R.SpikeWidth, R.SpikeHeight);
				if (source.Bottom > texture.Height) {
					continue;
				}
				Vector2 bottom = new Vector2(BoneX(k), ground[k]) - Main.screenPosition + new Vector2(0f, Projectile.gfxOffY + 2f);
				Vector2 position = new((int)(bottom.X - R.SpikeWidth * 0.5f), (int)(bottom.Y - R.SpikeHeight));
				Point tile = new((int)(BoneX(k) / 16f), (int)((ground[k] - 8f) / 16f));
				Color light = TileSafety.InWorld(tile.X, tile.Y) ? Lighting.GetColor(tile.X, tile.Y) : lightColor;
				Main.EntitySpriteDraw(texture, position, source, light, 0f, Vector2.Zero, 1f, SpriteEffects.None);
			}
			return false;
		}
	}
}
