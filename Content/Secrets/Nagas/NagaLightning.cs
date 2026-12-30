using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Nagas
{
	/// <summary>
	/// A Naga Mage's lightning orb (0.37.0, user: "conjures lightning orbs that shoot a sequence of 3 lightning rays (use the same
	/// spear of the storm projectile as the lightning rays, but with way more damage since its a hardmode area) after a small
	/// delay").
	/// <para>It hangs where it was conjured and charges for <see cref="ChargeTicks"/>, then fires <see cref="Rays"/> rays (<see
	/// cref="NagaLightning"/>) at its target, <see cref="RayInterval"/> apart. Each ray's aim is locked <see cref="AimTicks"/> before
	/// it fires (the server's, in <c>ai[1]</c>, synced) and shown as a crackling line from the orb (the T5-T8 telegraph: 20 ticks),
	/// so a player who sees the line can step out of it. Through walls, as the Mage targets.</para>
	/// <para>A hostile projectile that deals nothing itself (its rays do); <c>ai[0]</c> its target, <c>ai[2]</c> the rays fired;
	/// its age counts on every side from its spawn (<c>localAI[0]</c>). Drawn through the storm shader's Orb technique
	/// (<c>Assets/Effects/NagaStorm</c>), the aim line as banded segments on the 2 px grid.</para>
	/// </summary>
	public sealed class NagaLightningOrb : CogpunkProjectile
	{
		public const int ChargeTicks = 45, RayInterval = 20, Rays = 3, AimTicks = 20, FadeTicks = 16;
		public const int Life = ChargeTicks + (Rays - 1) * RayInterval + FadeTicks;
		public const float RaySpeed = 14f;                     // px per update; two updates a tick
		public const float NoAim = 99f;                        // ai[1] before the first aim is locked
		public const int Size = 56;

		public override string Texture => "Terraria/Images/MagicPixel";

		private ref float TargetIndex => ref Projectile.ai[0];
		private ref float AimAngle => ref Projectile.ai[1];
		private ref float Fired => ref Projectile.ai[2];
		private ref float Age => ref Projectile.localAI[0];

		public override void SetStaticDefaults() {
			CogpunkSets.ElectricShot[Type] = true;
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = 1400;   // the aim line is drawn while any of it is on screen
		}

		public override void SetDefaults() {
			Projectile.width = Projectile.height = 32;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.penetrate = -1;
			Projectile.timeLeft = Life;
			Projectile.aiStyle = -1;
		}

		public override bool? CanDamage() => false;
		public override bool ShouldUpdatePosition() => false;

		/// <summary><c>ai[0]</c> for a target: a player's index, or an NPC's as -(index + 1) (0.38.0: the feud's rivals).</summary>
		public static float EncodeTarget(AimTarget target) => target.IsPlayer ? target.Index : -(target.Index + 1);

		/// <summary>Where its target stands and how it moves: a living player, or a living NPC (encoded negative); false when gone.</summary>
		private bool TryTarget(out Vector2 centre, out Vector2 velocity) {
			int i = (int)TargetIndex;
			centre = velocity = Vector2.Zero;
			if (i >= 0) {
				if (i >= Main.maxPlayers || !Main.player[i].active || Main.player[i].dead) {
					return false;
				}
				centre = Main.player[i].Center;
				velocity = Main.player[i].velocity;
				return true;
			}
			int n = -i - 1;
			if (n < 0 || n >= Main.maxNPCs || !Main.npc[n].active || Main.npc[n].life <= 0) {
				return false;
			}
			centre = Main.npc[n].Center;
			velocity = Main.npc[n].velocity;
			return true;
		}

		/// <summary>The tick (of its age) the k-th ray fires.</summary>
		private static int FireTick(int k) => ChargeTicks + k * RayInterval;

		public override void AI() {
			Age++;
			int age = (int)Age;
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				for (int k = 0; k < Rays; k++) {
					if (age == FireTick(k) - AimTicks && TryTarget(out Vector2 centre, out Vector2 velocity)) {
						Vector2 to = centre + velocity * 6f - Projectile.Center;   // a little ahead of a runner
						AimAngle = to.ToRotation();
						Projectile.netUpdate = true;
					}
					if (age == FireTick(k) && AimAngle != NoAim) {
						Vector2 dir = AimAngle.ToRotationVector2();
						SafeSpawn.TryNewProjectile(Projectile.GetSource_FromAI(), Projectile.Center + dir * 12f, dir * RaySpeed,
							ModContent.ProjectileType<NagaLightning>(), Projectile.damage, 1f, out _);
						Fired = k + 1;
						Projectile.netUpdate = true;
					}
				}
			}
			if (Main.dedServ) {
				return;
			}
			float charge = Math.Min(1f, Age / ChargeTicks);
			Lighting.AddLight(Projectile.Center, 0.3f * charge, 0.75f * charge, 0.7f * charge);
			for (int k = 0; k < Rays; k++) {
				if (age == FireTick(k)) {
					SoundEngine.PlaySound(SoundID.Item72 with { Pitch = 0.1f + k * 0.15f, Volume = 0.7f, MaxInstances = 6 }, Projectile.Center);
					NagaEffects.Sparks(Projectile.Center, 6, 3.5f);
				}
			}
			if (age == 1) {
				SoundEngine.PlaySound(SoundID.Item93 with { Pitch = -0.2f, Volume = 0.5f }, Projectile.Center);
			}
			if (Main.rand.NextBool(5) && CogpunkClientConfig.RollEffect()) {
				NagaEffects.Sparks(Projectile.Center, 1, 2f * charge);
			}
		}

		/// <summary>The aim line is up from its lock to its shot.</summary>
		private bool Aiming(out float strength) {
			int age = (int)Age;
			for (int k = 0; k < Rays; k++) {
				int fire = FireTick(k);
				if (age >= fire - AimTicks && age < fire) {
					strength = (age - (fire - AimTicks)) / (float)AimTicks;
					return AimAngle != NoAim;
				}
			}
			strength = 0f;
			return false;
		}

		public override bool PreDraw(ref Color lightColor) {
			Vector2 at = Projectile.Center - Main.screenPosition;
			float charge = Math.Min(1f, Age / ChargeTicks);
			float fade = Math.Min(1f, Projectile.timeLeft / (float)FadeTicks);
			bool calm = CogpunkClientConfig.Instance?.ReduceFlashing == true;
			if (Aiming(out float line)) {
				DrawAimLine(at, AimAngle, line, calm);
			}
			Effect fx = NagaSystem.Storm?.IsLoaded == true ? NagaSystem.Storm.Value : null;
			int size = Size;
			Rectangle dest = new(((int)MathF.Round(at.X) - size / 2) & ~1, ((int)MathF.Round(at.Y) - size / 2) & ~1, size, size);
			if (fx == null) {
				Main.spriteBatch.Draw(TextureAssets.MagicPixel.Value, dest, new Rectangle(0, 0, 1, 1), new Color(150, 240, 225, 0) * (0.6f * charge * fade));
				return false;
			}
			fx.CurrentTechnique = fx.Techniques["Orb"];
			fx.Parameters["uTime"]?.SetValue(calm ? 0f : Main.GlobalTimeWrappedHourly + Projectile.identity * 0.37f);
			fx.Parameters["uSize"]?.SetValue(new Vector2(size, size));
			fx.Parameters["uCharge"]?.SetValue(charge * fade);
			fx.Parameters["uFlash"]?.SetValue(Fired > 0f ? Math.Max(0f, 1f - ((int)Age - FireTick((int)Fired - 1)) / 8f) : 0f);
			SpriteBatch sb = Main.spriteBatch;
			sb.End();
			sb.Begin(SpriteSortMode.Immediate, BlendState.Additive, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, fx,
				Main.GameViewMatrix.TransformationMatrix);
			try {
				sb.Draw(TextureAssets.MagicPixel.Value, dest, NagaEffects.Storm);
			}
			finally {
				sb.End();
				sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, Main.DefaultSamplerState, DepthStencilState.None, Main.Rasterizer, null,
					Main.GameViewMatrix.TransformationMatrix);
			}
			return false;
		}

		/// <summary>The telegraph: dashes of storm light crawling along the locked aim, 2 px thick on the 2 px grid, brighter as the
		/// shot comes, out to <see cref="LineLength"/>.</summary>
		private static void DrawAimLine(Vector2 at, float angle, float t, bool calm) {
			Texture2D px = TextureAssets.MagicPixel.Value;
			Vector2 dir = angle.ToRotationVector2();
			float crawl = calm ? 0f : Main.GlobalTimeWrappedHourly * 90f % 16f;
			Color colour = new Color(150, 240, 225, 0) * (0.25f + 0.6f * t);
			for (float d = 20f + crawl; d < LineLength; d += 16f) {
				Vector2 p = at + dir * d;
				Main.EntitySpriteDraw(px, new Vector2(MathF.Round(p.X / 2f) * 2f, MathF.Round(p.Y / 2f) * 2f), new Rectangle(0, 0, 1, 1), colour,
					angle, new Vector2(0f, 0.5f), new Vector2(8f, 2f), SpriteEffects.None);
			}
		}

		public const float LineLength = 75f * 16f;
	}

	/// <summary>
	/// A Naga lightning ray: vanilla's Storm Spear bolt (projectile 732's own sheet, four frames) as a hostile shot (0.37.0, user:
	/// "use the same spear of the storm projectile as the lightning rays, but with way more damage"), straight and fast (two
	/// updates a tick), through walls; a fading wake of its earlier frames, its electric sparks (vanilla's dust 226), its light.
	/// Its damage is the orb's (<see cref="NagaMage.RayDamage"/>, Expert). It ends on the player it strikes.
	/// </summary>
	public sealed class NagaLightning : CogpunkProjectile
	{
		public override string Texture => "Terraria/Images/Projectile_" + ProjectileID.ThunderSpearShot;

		public override void SetStaticDefaults() {
			CogpunkSets.ElectricShot[Type] = true;
			Main.projFrames[Type] = 4;
			ProjectileID.Sets.TrailCacheLength[Type] = 8;
			ProjectileID.Sets.TrailingMode[Type] = 0;
		}

		public override void SetDefaults() {
			Projectile.width = Projectile.height = 15;              // the Storm Spear bolt's box
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.penetrate = -1;
			Projectile.extraUpdates = 1;
			Projectile.timeLeft = 130;                              // 65 ticks: ~110 tiles
			Projectile.aiStyle = -1;
		}

		public override void AI() {
			Projectile.rotation = Projectile.velocity.ToRotation();
			if (++Projectile.frameCounter >= 4) {
				Projectile.frameCounter = 0;
				Projectile.frame = (Projectile.frame + 1) % Main.projFrames[Type];
			}
			if (Main.dedServ) {
				return;
			}
			Lighting.AddLight(Projectile.Center, 0.3f, 0.6f, 0.8f);
			if (Main.rand.NextBool(5) && CogpunkClientConfig.RollEffect()) {
				if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.Electric, out Dust d)) {
					d.noGravity = true;
					d.velocity *= 1.2f;
					d.scale = 0.8f;
				}
			}
		}

		public override void OnHitPlayer(Player target, Player.HurtInfo info) {
			if (!Main.dedServ) {
				NagaEffects.Sparks(target.Center, 8, 3f);
			}
			Projectile.Kill();
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			int frames = Main.projFrames[Type];
			int fh = tex.Height / frames;
			Rectangle src = new(0, Projectile.frame * fh, tex.Width, fh);
			Vector2 origin = new(tex.Width * 0.5f, fh * 0.5f);
			for (int k = Projectile.oldPos.Length - 1; k >= 1; k--) {
				Vector2 old = Projectile.oldPos[k];
				if (old == Vector2.Zero) {
					continue;
				}
				float t = 1f - k / (float)Projectile.oldPos.Length;
				Color wake = Color.Lerp(new Color(120, 200, 255, 0), new Color(40, 80, 255, 0), 1f - t) * (0.7f * t);
				Main.EntitySpriteDraw(tex, old + Projectile.Size / 2f - Main.screenPosition, src, wake, Projectile.rotation, origin, 1f, SpriteEffects.None);
			}
			Main.EntitySpriteDraw(tex, Projectile.Center - Main.screenPosition, src, new Color(255, 255, 255, 0), Projectile.rotation, origin, 1f,
				SpriteEffects.None);
			return false;
		}
	}
}
