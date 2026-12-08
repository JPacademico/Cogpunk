using System;
using Cogpunk.Content.Research;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Desert.Weapons
{
	/// <summary>The <see cref="Cakti"/>'s cactus needle:</summary>
	public class CaktiSpike : CogpunkProjectile
	{
		public const float Flying = 0f, Stuck = 1f, Flung = 2f;
		public const int BurstCount = 7;
		public const int BurstDamageMultiplier = 4;
		public const int StuckRefreshTicks = 3600;           // refreshed every tick while host lives (never vanishes after 5s)
		public const float FlingSpeed = 9.5f;
		public const int FlingTicks = 50;
		public const float Embed = 0.7f;
		public const int Headings = 16, Cell = 18, Gap = 2;

		private ref float State => ref Projectile.ai[0];
		private ref float Victim => ref Projectile.ai[1];
		private ref float Heading => ref Projectile.ai[2];
		private ref float VictimType => ref Projectile.localAI[0];
		private int weaponDamage = Cakti.Damage;
		private bool flungPierced;

		public override void SetDefaults() {
			Projectile.width = 8;
			Projectile.height = 8;
			Projectile.friendly = true;
			Projectile.DamageType = DamageClass.Ranged;
			Projectile.penetrate = -1;
			Projectile.tileCollide = true;
			Projectile.timeLeft = 180;
			Projectile.extraUpdates = 1;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;
		}

		public override bool ShouldUpdatePosition() => State != Stuck;

		public override void OnSpawn(IEntitySource source) {
			if (source is EntitySource_ItemUse itemUse) {
				weaponDamage = itemUse.Player.GetWeaponDamage(itemUse.Item);
			}
			else if (source is EntitySource_Parent { Entity: Projectile { ModProjectile: CaktiSpike earlier } }) {
				weaponDamage = earlier.weaponDamage;
			}
		}

		public override void AI() {
			Projectile.extraUpdates = State == Flying ? 1 : 0;
			if (State == Stuck) {
				int v = (int)Victim;
				NPC npc = v >= 0 && v < Main.maxNPCs ? Main.npc[v] : null;
				bool sameNpc = npc != null && (VictimType == 0f || npc.type == (int)VictimType);
				if (!sameNpc || !npc.active || npc.life <= 0) {
					// Quietly clean up if the NPC merely despawned far off-screen with positive life; burst on kill!
					if (npc != null && sameNpc && !npc.active && npc.life > 0) {
						Projectile.Kill();
						return;
					}
					if (Projectile.owner == Main.myPlayer) {
						Fling(v);
					}
					return;
				}

				Projectile.timeLeft = StuckRefreshTicks;
				Projectile.Center = npc.Center + Projectile.velocity;
				Projectile.gfxOffY = npc.gfxOffY;
				return;
			}

			float angle = Projectile.velocity.ToRotation();
			if (float.IsFinite(angle)) {
				Heading = ((int)MathF.Round(angle / MathHelper.TwoPi * Headings) % Headings + Headings) % Headings;
			}
		}

		private void Fling(int hostWhoAmI, float? customAngle = null) {
			State = Flung;
			float a = customAngle ?? Main.rand.NextFloat(MathHelper.TwoPi);
			Projectile.velocity = new Vector2(MathF.Cos(a), MathF.Sin(a)) * FlingSpeed;
			Projectile.timeLeft = FlingTicks;
			Projectile.tileCollide = true;
			Array.Clear(Projectile.localNPCImmunity);
			if (hostWhoAmI >= 0 && hostWhoAmI < Projectile.localNPCImmunity.Length) {
				Projectile.localNPCImmunity[hostWhoAmI] = -1; // burst outward cleanly without dying inside a living host's hitbox
			}
			Projectile.netUpdate = true;
		}

		public override bool? CanHitNPC(NPC target) => State == Stuck
			|| (State == Flying && Victim < 0 && RootEnemyIndex(target.whoAmI) == -(int)Victim - 1) ? false : null;

		public override bool? CanDamage() => State == Stuck ? false : null;

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			if (Projectile.owner != Main.myPlayer || (uint)Projectile.owner >= Main.maxPlayers) {
				return;
			}
			ResearchPlayer research = CactusResearch.OwnerResearch(Projectile);
			bool extraPierce = research?.Has(ResearchNodes.PenetratingThorns) == true;
			if (State == Flung) {
				if (extraPierce && !flungPierced) {
					flungPierced = true;
				}
				else {
					Projectile.Kill();
				}
				return;
			}
			if (State != Flying) {
				return;
			}
			int root = RootEnemyIndex(target.whoAmI);
			if (extraPierce && Victim >= 0 && root >= 0
				&& SafeSpawn.TryNewProjectile(Projectile.GetSource_FromThis(), Projectile.Center, Projectile.velocity, Type,
					Projectile.damage, Projectile.knockBack, out Projectile continuation, Projectile.owner, ai1: -root - 1)) {
				// The first needle can still embed even against a lone target. The continuation ignores that enemy
				// and has only the original flight's remaining time.
				continuation.timeLeft = Projectile.timeLeft;
			}
			if (!target.active || target.life <= 0) {
				Projectile.Kill();
				return;
			}

			State = Stuck;
			Victim = target.whoAmI;
			VictimType = target.type;
			Projectile.velocity = (Projectile.Center - target.Center) * Embed;
			Projectile.timeLeft = StuckRefreshTicks;
			Projectile.tileCollide = false;
			Projectile.netUpdate = true;

			int stuckCount = CountStuckOnEnemy(root);
			if (stuckCount >= BurstCount) {
				BurstAllOnEnemy(root, stuckCount, target.Center);
				double bonus = research?.Has(ResearchNodes.CactusHandling) == true ? CactusResearch.DamageMultiplier : 1d;
				int burstDamage = (int)Math.Min(Math.Round((double)weaponDamage * BurstDamageMultiplier * bonus), int.MaxValue);
				Main.player[Projectile.owner].ApplyDamageToNPC(target, burstDamage, 0f, hit.HitDirection, false, DamageClass.Ranged);
			}
		}

		private static int RootEnemyIndex(int who) {
			if (who < 0 || who >= Main.maxNPCs) {
				return -1;
			}
			NPC n = Main.npc[who];
			if (n == null) {
				return -1;
			}
			return n.realLife >= 0 && n.realLife < Main.maxNPCs ? n.realLife : who;
		}

		private int CountStuckOnEnemy(int root) {
			if (root < 0) {
				return 0;
			}
			int count = 0;
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (p.type == Type && p.owner == Projectile.owner && p.ai[0] == Stuck && RootEnemyIndex((int)p.ai[1]) == root) {
					count++;
				}
			}
			return count;
		}

		private void BurstAllOnEnemy(int root, int total, Vector2 burstCenter) {
			int idx = 0;
			float baseAngle = Main.rand.NextFloat(MathHelper.TwoPi);
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (p.type == Type && p.owner == Projectile.owner && p.ai[0] == Stuck && RootEnemyIndex((int)p.ai[1]) == root
					&& p.ModProjectile is CaktiSpike spike) {
					float angle = baseAngle + (idx / (float)Math.Max(1, total)) * MathHelper.TwoPi + Main.rand.NextFloat(-0.22f, 0.22f);
					spike.Fling((int)p.ai[1], angle);
					idx++;
				}
			}

			if (!Main.dedServ && CogpunkClientConfig.RollEffect()) {
				SoundEngine.PlaySound(SoundID.Item17 with { Pitch = 0.25f, Volume = 0.7f, MaxInstances = 4 }, burstCenter);
				for (int i = 0; i < 7; i++) {
					if (SafeSpawn.TryNewDust(burstCenter - new Vector2(8f), 16, 16, DustID.JunglePlants, out Dust d)) {
						d.velocity = Main.rand.NextVector2Circular(3.2f, 3.2f);
						d.scale = 0.85f;
					}
				}
			}
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ || State == Stuck || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Dig with { Pitch = 0.6f, Volume = 0.35f, MaxInstances = 3 }, Projectile.Center);
			for (int i = 0; i < 2; i++) {
				if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.JunglePlants, out Dust d)) {
					d.velocity *= 0.4f;
					d.scale = 0.7f;
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			int h = Math.Clamp((int)Heading, 0, Headings - 1);
			Rectangle frame = new(0, h * (Cell + Gap), Cell, Cell);
			if (frame.Bottom > tex.Height) {
				return false;
			}
			Vector2 at = Projectile.Center - Main.screenPosition + new Vector2(0f, Projectile.gfxOffY);
			Main.EntitySpriteDraw(tex, new Vector2(MathF.Round(at.X), MathF.Round(at.Y)), frame, lightColor, 0f, new Vector2(Cell / 2f), 1f,
				SpriteEffects.None);
			return false;
		}
	}
}
