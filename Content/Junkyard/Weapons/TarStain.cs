using System;
using Cogpunk.Content.Junkyard.Tar;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Hooks;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.GameContent;
using Terraria.ModLoader;

namespace Cogpunk.Content.Junkyard.Weapons
{
	/// <summary>
	/// The stain a full-charge <see cref="TarShowerBigGlob"/> leaves: <see cref="WidthTiles"/> tiles of glossy tar
	/// on the ground for <see cref="Lifetime"/> ticks. Every enemy touching it gets the Tar Plague (10 every half
	/// second and half speed, <see cref="TarPlagueNPC"/>), topped up while it stands in it. It deals no damage of
	/// its own.
	/// </summary>
	public class TarStain : CogpunkProjectile
	{
		public const int WidthTiles = 6;
		public const int HitboxWidth = WidthTiles * 16, HitboxHeight = 12;
		public const int Lifetime = 300;
		public const int FadeTicks = 30;
		public const int PlagueTicks = 120;
		public const int CheckInterval = 10;
		public const int RefreshBelow = 60;
		public const int MaxPerPlayer = 4;
		public const int Frames = 4, TicksPerFrame = 9;
		private const int FrameWidth = 96, FrameHeight = 12, FrameStride = 14;

		/// <summary>Owner: lays a stain with its bottom on <paramref name="ground"/>, the oldest of this player's going first
		/// once <see cref="MaxPerPlayer"/> are down (a fixed loop over the projectiles, once per landing).</summary>
		public static void Spawn(Projectile glob, Vector2 ground) {
			int type = ModContent.ProjectileType<TarStain>();
			int count = 0;
			Projectile oldest = null;
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (p.type == type && p.owner == glob.owner) {
					count++;
					if (oldest == null || p.timeLeft < oldest.timeLeft) {
						oldest = p;
					}
				}
			}
			if (count >= MaxPerPlayer) {
				oldest?.Kill();
			}
			SafeSpawn.TryNewProjectile(glob.GetSource_FromThis(), new Vector2(ground.X, ground.Y - HitboxHeight * 0.5f), Vector2.Zero, type, 0, 0f,
				out _, glob.owner);
		}

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = Frames;
		}

		public override void SetDefaults() {
			Projectile.width = HitboxWidth;
			Projectile.height = HitboxHeight;
			Projectile.friendly = false;
			Projectile.hostile = false;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.penetrate = -1;
			Projectile.timeLeft = Lifetime;
			Projectile.aiStyle = -1;
		}

		public override bool? CanDamage() => false;

		public override void AI() {
			Projectile.velocity = Vector2.Zero;
			if (++Projectile.frameCounter >= TicksPerFrame) {
				Projectile.frameCounter = 0;
				Projectile.frame = (Projectile.frame + 1) % Frames;
			}
			Projectile.Opacity = Projectile.timeLeft < FadeTicks ? Projectile.timeLeft / (float)FadeTicks : 1f;
			if ((uint)Projectile.owner >= Main.maxPlayers || Projectile.owner != Main.myPlayer
				|| Projectile.timeLeft % CheckInterval != 0 || Projectile.timeLeft < FadeTicks / 2) {
				return;
			}
			int plague = ModContent.BuffType<TarPlague>();
			Rectangle area = Projectile.Hitbox;
			foreach (NPC npc in Main.ActiveNPCs) {
				if (npc.friendly || npc.townNPC || npc.dontTakeDamage || npc.lifeMax <= 5 || !npc.Hitbox.Intersects(area)) {
					continue;
				}
				int index = PoisonDose.ActiveBuffIndex(npc, plague);
				if (index < 0 || npc.buffTime[index] < RefreshBelow) {
					PoisonImmunityHooks.ApplyPlayerPoison(Main.player[Projectile.owner], npc, plague, PlagueTicks);
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			Rectangle source = new(0, Math.Clamp(Projectile.frame, 0, Frames - 1) * FrameStride, FrameWidth, FrameHeight);
			Vector2 bottom = Projectile.Bottom - Main.screenPosition + new Vector2(0f, Projectile.gfxOffY + 2f);
			Vector2 position = new((int)(bottom.X - FrameWidth * 0.5f), (int)(bottom.Y - FrameHeight));
			Main.EntitySpriteDraw(texture, position, source, lightColor * Projectile.Opacity, 0f, Vector2.Zero, 1f, SpriteEffects.None);
			return false;
		}
	}
}
