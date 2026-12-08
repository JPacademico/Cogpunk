using System;
using System.IO;
using Cogpunk.Content.Mechanist;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Mechactus.Projectiles
{
	/// <summary>
	/// Cactus spike needle fired by Mechactus's rotary cactus miniguns, rolling cacti, and missile dome bursts.
	/// </summary>
	public class MechactusSpike : CogpunkProjectile
	{
		public const int Lifetime = 180;

		public override void SetDefaults() {
			Projectile.width = 12;
			Projectile.height = 12;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.tileCollide = true;
			Projectile.ignoreWater = true;
			Projectile.penetrate = 1;
			Projectile.timeLeft = Lifetime;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override void AI() {
			if (Projectile.velocity.LengthSquared() > 0.001f) {
				Projectile.rotation = Projectile.velocity.ToRotation();
			}
			if (!Main.dedServ && Projectile.timeLeft % 5 == 0 && CogpunkClientConfig.RollEffect()) {
				if (SafeSpawn.TryNewDust(Projectile.Center - new Vector2(2f), 4, 4, DustID.OasisCactus, out Dust d)) {
					d.noGravity = true;
					d.velocity = -Projectile.velocity * 0.15f;
					d.scale = 0.75f;
				}
			}
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			for (int i = 0; i < 4; i++) {
				if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.OasisCactus, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(2f, 2f);
					d.scale = 0.85f;
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			Vector2 pos = Projectile.Center - Main.screenPosition;
			pos = new Vector2(MathF.Round(pos.X), MathF.Round(pos.Y));
			Main.EntitySpriteDraw(tex, pos, null, Projectile.GetAlpha(lightColor), Projectile.rotation, tex.Size() * 0.5f, 1f, SpriteEffects.None);
			return false;
		}
	}

	/// <summary>
	/// Attack 1 (Idle / Passive Back Cactus Nuke; 0.24.0: the saguaro nuke from the back rack, Mechactus_Nuke's look in
	/// flight): launches from Mechactus's back rack onto an 8-tile (128 px) target
	/// zone marked with a bold "!" warning cue, impacts after 1.5 seconds (90 ticks) for massive area damage, triggers a
	/// short slow-motion pulse so players can read the gaps, and bursts into 6 spikes across the upper dome.
	/// <para><c>ai[0]</c>, <c>ai[1]</c>: target ground X, Y. <c>ai[2]</c>: synced dome angle offset (-0.14..+0.14 rad).</para>
	/// </summary>
	public class MechactusMissile : CogpunkProjectile, ICutDetonation
	{
		public const int BlastWidth = 8 * 16;          // 8 tiles = 128 px
		public const int BlastHeight = 6 * 16;         // 96 px above ground
		public const int FlightTicks = 90;             // 1.5 seconds telegraph + arc
		public const int BlastTicks = 6;
		public const int Lifetime = FlightTicks + BlastTicks;
		public const int SlowMoTicks = 24;             // brief slowmo on explosion to read the 6-spike dome gaps
		public const int DomeSpikes = 6;
		public const float DomeSpikeSpeed = 9.2f;
		public const float ArcPeakHeight = 360f;
		public const float SignHeight = 76f;
		public const int CutHalf = 12;                   // the drawn nuke's half size, for a blade (SkillCut)

		// 6 upward dome angles (degrees, strictly in [-164, -16], never into the ground, with ~30-deg dodge gaps).
		private static readonly float[] DomeAnglesDeg = { -162f, -131f, -102f, -78f, -49f, -18f };

		private static Asset<Texture2D> warningTexture;
		private Vector2 launchOrigin;
		private bool launchInitialized;

		private int Age => Lifetime - Projectile.timeLeft;
		private Vector2 TargetGround => new(Projectile.ai[0], Projectile.ai[1]);

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = 2;
			warningTexture = DepthLayers.RequestOptional("Cogpunk/Content/Bosses/Mechactus/Projectiles/MechactusMissile_Warning");
		}

		public override void Unload() {
			warningTexture = null;
		}

		public override void SetDefaults() {
			Projectile.width = 16;
			Projectile.height = 16;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.penetrate = -1;
			Projectile.timeLeft = Lifetime;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override void ModifyDamageHitbox(ref Rectangle hitbox) {
			Vector2 ground = TargetGround;
			hitbox = new Rectangle((int)(ground.X - BlastWidth * 0.5f), (int)(ground.Y - BlastHeight), BlastWidth, BlastHeight);
		}

		public override void OnSpawn(IEntitySource source) {
			launchOrigin = Projectile.Center;
			launchInitialized = true;
		}

		public override void SendExtraAI(BinaryWriter writer) {
			writer.Write(launchOrigin.X);
			writer.Write(launchOrigin.Y);
		}

		public override void ReceiveExtraAI(BinaryReader reader) {
			float lx = reader.ReadSingle();
			float ly = reader.ReadSingle();
			if (float.IsFinite(lx) && float.IsFinite(ly)) {
				launchOrigin = new Vector2(lx, ly);
				launchInitialized = true;
			}
		}

		public override bool CanHitPlayer(Player target) => Age >= FlightTicks;

		private int DomeSpikeDamage() => MechactusSystem.TryGetBoss(out Mechactus b)
			? ExpertStats.HostileProjectile(b.NPC, Mechactus.SpikeDamage)
			: Math.Max(1, (int)Math.Round(Projectile.damage * (Mechactus.SpikeDamage / (float)Mechactus.MissileBlastDamage)));

		/// <summary>0.27.0 (user, 2026-12-08: "if a projectile is explosive than destroying with any weapon skill still explodes it
		/// and deals damage (so the skill isnt too strong)"): a weapon skill may cut the nuke in flight (<see cref="SkillCut"/>);
		/// its box is the drawn nuke, not the blast zone its hitbox marks on the ground. Landed, it is the blast.</summary>
		public bool CanBeCut => Age < FlightTicks;

		public Rectangle CutBox {
			get {
				Vector2 at = MissileWorldPos(Math.Clamp(Age, 0, FlightTicks), out _);
				return new Rectangle((int)at.X - CutHalf, (int)at.Y - CutHalf, CutHalf * 2, CutHalf * 2);
			}
		}

		/// <summary>Server or singleplayer, cut in flight: the nuke goes off where it is, its full blast (<see cref="BlastWidth"/>
		/// across, its own damage, reaching the cutter) and its <see cref="DomeSpikes"/> spikes thrown all round (in the air there
		/// is no ground to shield the lower half).</summary>
		public void DetonateWhenCut(Player cutter) {
			Vector2 at = MissileWorldPos(Math.Clamp(Age, 0, FlightTicks), out _);
			SkillCut.SpawnBlast(Projectile, at, Projectile.damage, BlastWidth * 0.5f, cutter);
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				int spikeType = ModContent.ProjectileType<MechactusSpike>();
				int spikeDamage = DomeSpikeDamage();
				float offsetRad = MathHelper.Clamp(Projectile.ai[2], -0.14f, 0.14f);
				for (int i = 0; i < DomeSpikes; i++) {
					Vector2 vel = (offsetRad + MathHelper.TwoPi * i / DomeSpikes).ToRotationVector2() * DomeSpikeSpeed;
					SafeSpawn.TryNewProjectile(Projectile.GetSource_FromAI(), at, vel, spikeType, spikeDamage, 1.5f, out _);
				}
			}
			Projectile.Kill();
		}

		private Vector2 MissileWorldPos(int age, out float rotation) {
			Vector2 dest = TargetGround;
			Vector2 start = launchInitialized ? launchOrigin : dest - new Vector2(0f, ArcPeakHeight);
			float u = MathHelper.Clamp(age / (float)FlightTicks, 0f, 1f);
			float nextU = MathHelper.Clamp((age + 1) / (float)FlightTicks, 0f, 1f);
			Vector2 p0 = EvalArc(start, dest, u);
			Vector2 p1 = EvalArc(start, dest, nextU);
			Vector2 tangent = p1 - p0;
			// Sprite nose points UP (-Y), so add PiOver2 to velocity angle.
			rotation = tangent.LengthSquared() > 0.001f ? tangent.ToRotation() + MathHelper.PiOver2 : MathHelper.Pi;
			return p0;
		}

		private static Vector2 EvalArc(Vector2 start, Vector2 dest, float u) {
			float x = MathHelper.Lerp(start.X, dest.X, u);
			float baseY = MathHelper.Lerp(start.Y, dest.Y, u * u);
			float lift = MathF.Sin(u * MathHelper.Pi) * ArcPeakHeight;
			return new Vector2(x, baseY - lift);
		}

		public override void AI() {
			Projectile.velocity = Vector2.Zero;
			Vector2 ground = TargetGround;
			// Keep the 8-tile blast hurtbox anchored squarely on the marked target ground.
			Projectile.Bottom = ground;

			int age = Age;
			if (!launchInitialized) {
				launchOrigin = ground - new Vector2(0f, ArcPeakHeight);
				launchInitialized = true;
			}

			if (!Main.dedServ) {
				if (age == 0) {
					SoundEngine.PlaySound(SoundID.Item61 with { Pitch = -0.25f, Volume = 0.85f }, launchOrigin);
					SoundEngine.PlaySound(SoundID.MaxMana with { Pitch = -0.55f, Volume = 0.65f }, ground);
				}
				if (age < FlightTicks) {
					Vector2 mPos = MissileWorldPos(age, out _);
					Lighting.AddLight(mPos, 0.7f, 0.35f, 0.1f);
					Lighting.AddLight(ground - new Vector2(0f, 16f), 0.65f, 0.2f, 0.1f);
					if (age % 2 == 0 && CogpunkClientConfig.RollEffect()) {
						if (SafeSpawn.TryNewDust(mPos - new Vector2(4f), 8, 8, age % 4 == 0 ? DustID.Torch : DustID.Smoke, out Dust trail)) {
							trail.noGravity = true;
							trail.velocity = Main.rand.NextVector2Circular(1.2f, 1.2f);
							trail.scale = 1.15f;
						}
					}
				}
			}

			// Detonation at 1.5 seconds (tick 90): slow-motion window + 8-tile explosion + 6 upper-dome spikes!
			if (age == FlightTicks) {
				SlowMotion.ForceZone(ground, CritKillSlowMotion.ZoneHalf, SlowMoTicks);

				if (Main.netMode != NetmodeID.MultiplayerClient) {
					int spikeType = ModContent.ProjectileType<MechactusSpike>();
					int spikeDamage = DomeSpikeDamage();
					float offsetRad = MathHelper.Clamp(Projectile.ai[2], -0.14f, 0.14f);
					Vector2 spawnAt = ground - new Vector2(0f, 14f);
					for (int i = 0; i < DomeSpikes; i++) {
						float rad = MathHelper.ToRadians(DomeAnglesDeg[i]) + offsetRad;
						rad = MathHelper.Clamp(rad, MathHelper.ToRadians(-170f), MathHelper.ToRadians(-10f));
						Vector2 vel = rad.ToRotationVector2() * DomeSpikeSpeed;
						SafeSpawn.TryNewProjectile(Projectile.GetSource_FromAI(), spawnAt, vel, spikeType, spikeDamage, 1.5f, out _);
					}
				}

				if (!Main.dedServ) {
					SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.2f, Volume = 1f }, ground);
					if (CogpunkClientConfig.Instance?.ScreenShake != false) {
						Main.instance.CameraModifiers.Add(new PunchCameraModifier(ground, Vector2.UnitY, 5.5f, 7f, 18, 1200f, "Cogpunk:MechactusMissile"));
					}
					int sparks = CogpunkClientConfig.RollEffect() ? 32 : 12;
					for (int i = 0; i < sparks; i++) {
						int dustType = i % 3 == 0 ? DustID.OasisCactus : (i % 2 == 0 ? DustID.Torch : DustID.Smoke);
						if (SafeSpawn.TryNewDust(ground - new Vector2(BlastWidth * 0.5f, 24f), BlastWidth, 28, dustType, out Dust d)) {
							d.velocity = new Vector2(Main.rand.NextFloat(-5.5f, 5.5f), Main.rand.NextFloat(-6.5f, -0.8f));
							d.noGravity = dustType == DustID.Torch;
							d.scale = 1.3f;
						}
					}
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			int age = Age;
			if (age >= FlightTicks) {
				return false;
			}

			Vector2 groundScreen = TargetGround - Main.screenPosition;
			groundScreen = new Vector2(MathF.Round(groundScreen.X), MathF.Round(groundScreen.Y));
			Texture2D pixel = TextureAssets.MagicPixel.Value;

			// 1. 8-tile (128 px) hazard zone bar + bracket edges on the ground.
			float urgency = age / (float)FlightTicks;
			float pulse = 0.55f + 0.45f * MathF.Sin(age * (0.22f + urgency * 0.35f));
			Color barCol = new Color(255, 85, 35, 0) * (0.35f + 0.45f * pulse);
			Color edgeCol = new Color(255, 210, 75, 0) * (0.65f + 0.35f * pulse);
			int halfW = BlastWidth / 2;
			Main.EntitySpriteDraw(pixel, groundScreen + new Vector2(-halfW, -4f), new Rectangle(0, 0, BlastWidth, 4), barCol, 0f, Vector2.Zero, 1f, SpriteEffects.None);
			Main.EntitySpriteDraw(pixel, groundScreen + new Vector2(-halfW, -14f), new Rectangle(0, 0, 4, 14), edgeCol, 0f, Vector2.Zero, 1f, SpriteEffects.None);
			Main.EntitySpriteDraw(pixel, groundScreen + new Vector2(halfW - 4, -14f), new Rectangle(0, 0, 4, 14), edgeCol, 0f, Vector2.Zero, 1f, SpriteEffects.None);

			// 2. Pulsing "!" exclamation sign centered over the 8-tile impact zone.
			if (warningTexture?.IsLoaded == true) {
				Texture2D sign = warningTexture.Value;
				int frame = (age / 6) % 2;
				int fh = (sign.Height - 2) / 2;
				Rectangle src = new(0, frame * (fh + 2), sign.Width, fh);
				float bob = MathF.Sin(age * 0.25f) * 4f;
				Vector2 signPos = groundScreen + new Vector2(0f, -SignHeight + bob);
				Main.EntitySpriteDraw(sign, signPos, src, Color.White, 0f, new Vector2(src.Width * 0.5f, src.Height * 0.5f), 1f, SpriteEffects.None);
			}

			// 3. The arcing Cactus Missile itself.
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			int mFrame = (age / 4) % 2;
			int mfh = tex.Height / 2 - 2;                    // two frames, a 2 px gap under each (the generator's pack)
			Rectangle mSrc = new(0, mFrame * (mfh + 2), tex.Width, mfh);
			Vector2 mPos = MissileWorldPos(age, out float rot) - Main.screenPosition;
			mPos = new Vector2(MathF.Round(mPos.X), MathF.Round(mPos.Y));
			Color mLight = Lighting.GetColor(MissileWorldPos(age, out _).ToTileCoordinates());
			Main.EntitySpriteDraw(tex, mPos, mSrc, Color.Lerp(mLight, Color.White, 0.35f), rot, new Vector2(mSrc.Width * 0.5f, mSrc.Height * 0.5f), 1f, SpriteEffects.None);
			return false;
		}
	}

	/// <summary>
	/// Attack 3: High-damage Rolling Cactus dropped while Mechactus leaps around a player. Rolls and bounces across the
	/// terrain (hostile-only so it never damages Mechactus), then bursts into 8 radial <see cref="MechactusSpike"/>s.
	/// </summary>
	public class MechactusRollingCactus : CogpunkProjectile
	{
		public const int Lifetime = 145;
		public const int MaxBounces = 4;
		public const int BurstSpikes = 8;
		public const float BurstSpikeSpeed = 9.0f;
		public const float Gravity = 0.34f;

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = 4;
		}

		public override void SetDefaults() {
			Projectile.width = 28;
			Projectile.height = 28;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.tileCollide = true;
			Projectile.ignoreWater = false;
			Projectile.penetrate = -1;
			Projectile.timeLeft = Lifetime;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override void AI() {
			Projectile.velocity.Y = Math.Min(13f, Projectile.velocity.Y + Gravity);
			// Step through 4 pre-rendered 45-degree cactus roll frames (no runtime sprite rotation, D4 rule 14).
			Projectile.frameCounter++;
			int stepTicks = Math.Abs(Projectile.velocity.X) > 2.5f ? 3 : 5;
			if (Projectile.frameCounter >= stepTicks) {
				Projectile.frameCounter = 0;
				int dir = Projectile.velocity.X >= 0f ? 1 : -1;
				Projectile.frame = (Projectile.frame + dir + 4) % 4;
			}

			if (!Main.dedServ && Projectile.timeLeft % 4 == 0 && CogpunkClientConfig.RollEffect()) {
				if (SafeSpawn.TryNewDust(Projectile.Bottom - new Vector2(6f, 4f), 12, 4, DustID.Sand, out Dust d)) {
					d.velocity = new Vector2(-Projectile.velocity.X * 0.25f, -0.8f);
					d.scale = 0.9f;
				}
			}
		}

		public override bool OnTileCollide(Vector2 oldVelocity) {
			Projectile.ai[0] += 1f;
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Dig with { Pitch = 0.15f, Volume = 0.6f }, Projectile.Center);
			}
			if (Projectile.ai[0] >= MaxBounces) {
				return true;
			}
			if (Math.Abs(Projectile.velocity.X - oldVelocity.X) > 0.01f) {
				Projectile.velocity.X = -oldVelocity.X * 0.85f;
			}
			if (Math.Abs(Projectile.velocity.Y - oldVelocity.Y) > 0.01f && oldVelocity.Y > 0f) {
				Projectile.velocity.Y = -Math.Max(4.2f, oldVelocity.Y * 0.62f);
			}
			return false;
		}

		public override void OnKill(int timeLeft) {
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				int spikeType = ModContent.ProjectileType<MechactusSpike>();
				int spikeDamage = MechactusSystem.TryGetBoss(out Mechactus b)
					? ExpertStats.HostileProjectile(b.NPC, Mechactus.SpikeDamage)
					: Math.Max(1, (int)Math.Round(Projectile.damage * (Mechactus.SpikeDamage / (float)Mechactus.RollingCactusDamage)));
				float spinOffset = Projectile.ai[1];
				for (int i = 0; i < BurstSpikes; i++) {
					float ang = spinOffset + MathHelper.TwoPi * i / BurstSpikes;
					Vector2 vel = ang.ToRotationVector2() * BurstSpikeSpeed;
					SafeSpawn.TryNewProjectile(Projectile.GetSource_FromAI(), Projectile.Center, vel, spikeType, spikeDamage, 1.5f, out _);
				}
			}

			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item14 with { Pitch = 0.35f, Volume = 0.75f }, Projectile.Center);
				int dustCount = CogpunkClientConfig.RollEffect() ? 18 : 8;
				for (int i = 0; i < dustCount; i++) {
					if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.OasisCactus, out Dust d)) {
						d.velocity = Main.rand.NextVector2Circular(4f, 4f);
						d.scale = 1.1f;
					}
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			int fh = (tex.Height - 6) / 4;
			Rectangle src = new(0, Projectile.frame * (fh + 2), tex.Width, fh);
			Vector2 pos = Projectile.Center - Main.screenPosition;
			pos = new Vector2(MathF.Round(pos.X), MathF.Round(pos.Y));
			Main.EntitySpriteDraw(tex, pos, src, Projectile.GetAlpha(lightColor), 0f, new Vector2(src.Width * 0.5f, src.Height * 0.5f), 1f, SpriteEffects.None);
			return false;
		}
	}

	/// <summary>
	/// Attack 6: Hyper-velocity piercing pressurized rail-spike fired from Mechactus's pop-up shoulder gun after
	/// 1.2 s of perfect tracking + 0.3 s of locked aim. Deals hitkill if it connects (respecting dodges &amp; death-saves).
	/// </summary>
	public class MechactusPressurizedSpike : CogpunkProjectile
	{
		public const int KillDamage = 999999;
		public const int Lifetime = 120;

		public override void SetDefaults() {
			Projectile.width = 16;
			Projectile.height = 16;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.penetrate = -1;
			Projectile.extraUpdates = 2;      // 3 updates/tick at speed 22 = 66 px/tick rail shot!
			Projectile.timeLeft = Lifetime;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override void AI() {
			if (Projectile.velocity.LengthSquared() > 0.001f) {
				Projectile.rotation = Projectile.velocity.ToRotation();
			}
			if (!Main.dedServ) {
				Lighting.AddLight(Projectile.Center, 0.9f, 0.25f, 0.15f);
				if (CogpunkClientConfig.RollEffect()) {
					if (SafeSpawn.TryNewDust(Projectile.Center - new Vector2(3f), 6, 6, DustID.CrimtaneWeapons, out Dust d)) {
						d.noGravity = true;
						d.velocity = -Projectile.velocity * 0.1f;
						d.scale = 1.15f;
					}
				}
			}
		}

		public override void ModifyHitPlayer(Player target, ref Player.HurtModifiers modifiers) {
			modifiers.FinalDamage.Flat += KillDamage;
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			Vector2 pos = Projectile.Center - Main.screenPosition;
			pos = new Vector2(MathF.Round(pos.X), MathF.Round(pos.Y));
			// Crisp glowing streak behind the pressurized spike
			Texture2D pixel = TextureAssets.MagicPixel.Value;
			Vector2 dir = Projectile.velocity.SafeNormalize(Vector2.UnitX);
			for (int k = 1; k <= 3; k++) {
				Vector2 trailPos = pos - dir * (k * 16f);
				Main.EntitySpriteDraw(tex, trailPos, null, new Color(255, 90, 40, 0) * (0.45f - k * 0.1f), Projectile.rotation, tex.Size() * 0.5f, 1f, SpriteEffects.None);
			}
			Main.EntitySpriteDraw(tex, pos, null, Color.White, Projectile.rotation, tex.Size() * 0.5f, 1f, SpriteEffects.None);
			return false;
		}
	}
}
