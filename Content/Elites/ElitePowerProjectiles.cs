using System;
using System.IO;
using Cogpunk.Content.Scrap.Armor;
using Cogpunk.Content.Underground.Projectiles;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Elites
{
	internal sealed class EliteDeathBlast : BoombatBlast
	{
		internal const float RadiusPixels = 96f;
		internal const int MinimumDamageField = 20;
		public override string Texture => "Cogpunk/Content/Underground/Projectiles/BoombatBlast";
		protected override float BlastRadius => RadiusPixels;
		protected override bool ShedGears => false;
	}

	internal sealed class EliteBouncingCog : ScrapCogProjectile
	{
		public override void SetDefaults() {
			base.SetDefaults();
			Projectile.friendly = false;
			Projectile.hostile = true;
		}
	}

	internal sealed class EliteImp : CogpunkProjectile
	{
		internal const int OrbitTicks = 180;
		internal const int FireInterval = 150;
		internal const float OrbitWidth = 40f, OrbitHeight = 16f;
		internal const float Follow = 0.22f;
		internal const float Range = 480f;
		internal const int FrameCount = 8, FlightFrames = 4, FrameTicks = 4;
		private const int FireAnimationTicks = FlightFrames * FrameTicks;
		private int phase;
		private int fireTicks;
		private byte fireAnimation;

		public override string Texture => $"Terraria/Images/Projectile_{ProjectileID.FlyingImp}";
		public override void SetStaticDefaults() => Main.projFrames[Type] = FrameCount;

		public override void SetDefaults() {
			Projectile.width = 34;
			Projectile.height = 26;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.netImportant = true;
			Projectile.penetrate = -1;
			Projectile.timeLeft = 120;
		}

		public override bool? CanDamage() => false;

		public override void AI() {
			NPC npc = EliteNPC.LinkedElite((int)Projectile.ai[0], (int)Projectile.ai[2], ElitePower.Imps);
			if (npc == null) {
				if (Main.netMode != NetmodeID.MultiplayerClient) {
					Projectile.Kill();
				}
				return;
			}
			Projectile.timeLeft = 120;
			int index = (int)Projectile.ai[1];
			int count = Math.Min((int)EliteNPC.GetTier(npc), EliteSummons.MaxImps);
			phase = (phase + 1) % OrbitTicks;
			Vector2 destination = npc.Center + OrbitOffset(npc, index, count, phase);
			Projectile.velocity = (destination - Projectile.Center) * Follow;
			if (Vector2.DistanceSquared(Projectile.Center, destination) > Range * Range) {
				Projectile.Center = destination;
				Projectile.velocity = Vector2.Zero;
			}
			Projectile.spriteDirection = -npc.direction;
			Projectile.frame = fireAnimation > 0
				? FlightFrames + (FireAnimationTicks - fireAnimation) / FrameTicks
				: phase / FrameTicks % FlightFrames;
			if (fireAnimation > 0) {
				fireAnimation--;
			}
			if (!Main.dedServ) {
				Lighting.AddLight(Projectile.Center, 0.28f, 0.1f, 0.05f);
			}
			if (Main.netMode != NetmodeID.MultiplayerClient && ++fireTicks >= FireInterval + index * 16) {
				TryShoot(npc);
			}
		}

		internal static Vector2 OrbitOffset(NPC npc, int index, int count, int orbitPhase = 0) {
			float angle = (orbitPhase / (float)OrbitTicks + index / (float)count) * MathHelper.TwoPi;
			return new Vector2(MathF.Cos(angle) * (npc.width / 2f + OrbitWidth),
				MathF.Sin(angle) * OrbitHeight - npc.height / 2f - 24f);
		}

		private void TryShoot(NPC npc) {
			// Retry periodically when the nearest player is out of sight.
			fireTicks -= 15;
			Player target = Main.player[Player.FindClosest(Projectile.position, Projectile.width, Projectile.height)];
			Vector2 aim = target.Center - Projectile.Center;
			if (!target.active || target.dead || aim.LengthSquared() > Range * Range
				|| !Collision.CanHitLine(Projectile.position, Projectile.width, Projectile.height, target.position, target.width, target.height)) {
				return;
			}
			if (SafeSpawn.TryNewProjectile(npc.GetSource_FromAI(), Projectile.Center, aim.SafeNormalize(Vector2.UnitY) * EliteImpFireball.Speed,
				ModContent.ProjectileType<EliteImpFireball>(), Math.Max(4, npc.defDamage / 4), 0f, out _)) {
				fireTicks = 0;
				fireAnimation = FireAnimationTicks;
				Projectile.netUpdate = true;
			}
		}

		public override void SendExtraAI(BinaryWriter writer) {
			writer.Write((byte)phase);
			writer.Write(fireAnimation);
		}

		public override void ReceiveExtraAI(BinaryReader reader) {
			phase = reader.ReadByte() % OrbitTicks;
			fireAnimation = Math.Min(reader.ReadByte(), (byte)FireAnimationTicks);
		}
	}

	internal sealed class EliteImpFireball : CogpunkProjectile
	{
		internal const float Speed = 11f;
		public override string Texture => $"Terraria/Images/Projectile_{ProjectileID.ImpFireball}";

		public override void SetDefaults() {
			Projectile.width = Projectile.height = 12;
			Projectile.hostile = true;
			Projectile.penetrate = 1;
			Projectile.tileCollide = true;
			Projectile.timeLeft = 75;
			Projectile.light = 0.35f;
		}

		public override Color? GetAlpha(Color lightColor) => new Color(255, 183, 115);

		public override void AI() {
			Projectile.rotation = Projectile.velocity.ToRotation() + MathHelper.PiOver2;
			if (!Main.dedServ && Projectile.timeLeft % 3 == 0 && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.Torch, out Dust dust)) {
				dust.noGravity = true;
				dust.velocity = Projectile.velocity * 0.15f;
			}
		}
	}
}
