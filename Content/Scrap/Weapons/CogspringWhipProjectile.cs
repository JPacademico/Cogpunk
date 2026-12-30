using System;
using Cogpunk.Content.Dungeon.Weapons;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Scrap.Weapons
{
	public sealed class CogspringWhipProjectile : CogwhipProjectile
	{
		public const float Reach = 0.95f, DamageRetention = 0.75f;
		public const float CogDamageShare = 0.30f, CogSpeed = 7f, CogLift = 1.2f;
		public const float CogSpawnGap = 22f;

		protected override float Range => Reach;
		protected override float LashFalloff => DamageRetention;
		// Share and refresh the Spinal Tap's tag when switching between them.
		protected override int TagBuff => BuffID.BoneWhipNPCDebuff;
		protected override Color Sheen => new(190, 208, 232);
		protected override float TipLong => 18f;
		protected override int SparkDust => DustID.Iron;

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			if (!Main.dedServ && Projectile.owner == Main.myPlayer && damageDone > 0 && !target.friendly) {
				int size = Main.rand.Next(BagOfCogsCog.Sizes);
				int damage = Math.Max(1, (int)MathF.Round(Projectile.damage * CogDamageShare * BagOfCogsCog.DamageFor(size)));
				Player owner = Main.player[Projectile.owner];
				int direction = target.Center.X < owner.Center.X ? -1 : target.Center.X > owner.Center.X ? 1 : owner.direction;
				Vector2 spawn = target.Center - Vector2.UnitX * direction * (target.width * 0.5f + CogSpawnGap);
				if (!Collision.CanHitLine(spawn, 1, 1, target.Center, 1, 1)) {
					spawn = target.Center;
				}
				Vector2 velocity = new Vector2(CogSpeed * direction, -CogLift) * BagOfCogsCog.SpeedFor(size);
				SafeSpawn.TryNewProjectile(Projectile.GetSource_OnHit(target), spawn, velocity, ModContent.ProjectileType<CogspringWhipCog>(),
					damage, Projectile.knockBack, out _, Projectile.owner, 0f, size);
			}
			// Use the current lash damage for its cog before applying falloff to the next target.
			base.OnHitNPC(target, hit, damageDone);
		}
	}

	/// <summary>Reuses the Bag of Cogs' size, bounce and Tetanus behavior as a summon projectile.</summary>
	public sealed class CogspringWhipCog : BagOfCogsCog
	{
		public override string Texture => TextureFallback.Resolve("Cogpunk/Content/Dungeon/Weapons/BagOfCogsCog");

		public override void SetDefaults() {
			base.SetDefaults();
			Projectile.DamageType = DamageClass.Summon;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;
		}
	}
}
