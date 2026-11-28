using System;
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

namespace Cogpunk.Content.Desert.Weapons
{
	/// <summary>
	/// The <see cref="Cakti"/>'s cactus needle (reworked 0.6.1, 2026-11-28, user:
	/// "the spikes dont vanish after 5 seconds but after 7 spikes on the same enemy they burst out even when the enemy isnt
	/// killed. they should keep bursting out if the enemy is killed before 7 stacks still"):
	/// <list type="bullet">
	/// <item>Flies straight and embeds (<see cref="Stuck"/>) in the first enemy hit, refreshing <c>timeLeft</c> every tick while
	/// the host lives so embedded spikes never time out after 5 seconds.</item>
	/// <item>Once <see cref="BurstCount"/> (7) spikes accumulate on the same enemy (counting multi-segment worms/bosses via
	/// <c>realLife</c>), all stuck spikes on that enemy immediately erupt outward in a radial burst (<see cref="Flung"/>) while
	/// keeping local immunity against the host segment so they visibly burst out into surrounding targets.</item>
	/// <item>If the enemy dies with fewer than 7 spikes, all embedded spikes still burst outward on death.</item>
	/// </list>
	/// </summary>
	public class CaktiSpike : CogpunkProjectile
	{
		public const float Flying = 0f, Stuck = 1f, Flung = 2f;
		public const int BurstCount = 7;                     // user-set 0.6.1: burst out at 7 spikes on the same enemy
		public const int StuckRefreshTicks = 3600;           // refreshed every tick while host lives (never vanishes after 5s)
		public const float FlingSpeed = 9.5f;
		public const int FlingTicks = 50;
		public const float Embed = 0.7f;
		public const int Headings = 16, Cell = 18, Gap = 2;

		private ref float State => ref Projectile.ai[0];
		private ref float Victim => ref Projectile.ai[1];
		private ref float Heading => ref Projectile.ai[2];
		private ref float VictimType => ref Projectile.localAI[0];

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

		public override bool? CanHitNPC(NPC target) => State == Stuck ? false : null;

		public override bool? CanDamage() => State == Stuck ? false : null;

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			if (State == Flung) {
				Projectile.Kill();
				return;
			}
			if (State != Flying || Projectile.owner != Main.myPlayer) {
				return;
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

			int root = RootEnemyIndex(target.whoAmI);
			int stuckCount = CountStuckOnEnemy(root);
			if (stuckCount >= BurstCount) {
				BurstAllOnEnemy(root, stuckCount, target.Center);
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
