using System;
using Cogpunk.Content.BloodMoon.NPCs;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.BloodMoon.Projectiles
{
	/// <summary>
	/// The Mechromancer's summon telegraph (0.72.0's drawing): a cog's ring burns itself into the ground, soul fire stands up round
	/// it, a dead hand comes through; when the telegraph ends the zombie climbs out, and the hole stays open round it until it is
	/// out, then closes. Harmless (neither friendly nor hostile). <c>ai[0]</c> is the Mechromancer's index: no master left, no zombie.
	/// </summary>
	public class MechromancerGrave : CogpunkProjectile
	{
		public const int Width = 56, Height = 34, Pad = 2, Frames = 10, FrameTicks = Mechromancer.SummonTelegraph / Frames;
		/// <summary>Px of it under the ground's line, so its ring lies round it.</summary>
		public const int Sunk = 8;
		public const int LifeTicks = Mechromancer.SummonTelegraph + MechromancerThrall.RiseTicks;
		private const int ClosingTicks = 12, OpenFrame = 4;

		private static Asset<Texture2D> glow;

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = Frames;
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void Unload() {
			glow = null;
		}

		public override void SetDefaults() {
			Projectile.width = Width;
			Projectile.height = Height;
			Projectile.friendly = false;
			Projectile.hostile = false;
			Projectile.tileCollide = false;
			Projectile.penetrate = -1;
			Projectile.timeLeft = LifeTicks;
			Projectile.aiStyle = -1;
		}

		public override bool? CanDamage() => false;

		/// <summary>Whether the dead man is still to come out of this grave.</summary>
		public static bool StillToRaise(Projectile grave) => grave.timeLeft >= MechromancerThrall.RiseTicks;

		public override void AI() {
			Projectile.velocity = Vector2.Zero;
			int age = LifeTicks - Projectile.timeLeft;
			Projectile.frame = age < Mechromancer.SummonTelegraph ? Math.Min(Frames - 1, age / FrameTicks)
				: Projectile.timeLeft <= ClosingTicks ? Math.Clamp(Projectile.timeLeft * OpenFrame / ClosingTicks, 0, OpenFrame - 1)
				: OpenFrame + age / 6 % 2;
			if (age == Mechromancer.SummonTelegraph) {
				Raise();
			}
			if (Main.dedServ) {
				return;
			}
			if (age == 1) {
				SoundEngine.PlaySound(SoundID.Item45 with { Pitch = -0.7f, Volume = 0.6f, MaxInstances = 4 }, Projectile.Center);
			}
			Lighting.AddLight(Projectile.Center, 0.1f, 0.4f, 0.3f);
			if (Main.rand.NextBool(2) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(Projectile.position + new Vector2(6f, 18f), Projectile.width - 12, 6, Mechromancer.SoulDust, out Dust d)) {
				d.noGravity = true;
				d.velocity = new Vector2(Main.rand.NextFloat(-0.4f, 0.4f), Main.rand.NextFloat(-2.4f, -0.8f));
			}
		}

		/// <summary>The telegraph is over: the server raises the dead man, the clients throw the dirt up.</summary>
		private void Raise() {
			int m = (int)Projectile.ai[0];
			bool master = m >= 0 && m < Main.maxNPCs && Main.npc[m].active && Main.npc[m].type == ModContent.NPCType<Mechromancer>();
			if (master && Main.netMode != NetmodeID.MultiplayerClient) {
				// the source makes it a bronze elite and the master's own, and starts its climb (MechromancerThrall.OnSpawn)
				SafeSpawn.TryNewNPC(new MechromancerGraveSource(Main.npc[m]), (int)Projectile.Center.X, (int)Projectile.Bottom.Y - Sunk, MechromancerThrall.Body, out _);
			}
			if (Main.dedServ) {
				return;
			}
			for (int i = 0; i < 10; i++) {
				if (SafeSpawn.TryNewDust(Projectile.position + new Vector2(8f, 16f), Projectile.width - 16, 10, i % 2 == 0 ? DustID.Dirt : Mechromancer.SoulDust,
					out Dust d)) {
					d.velocity = new Vector2(Main.rand.NextFloat(-2f, 2f), Main.rand.NextFloat(-3f, -1f));
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			Rectangle source = new(0, Math.Clamp(Projectile.frame, 0, Frames - 1) * (Height + Pad), Width, Height);
			if (source.Bottom > texture.Height) {
				return false;
			}
			Vector2 at = (Projectile.Center - Main.screenPosition - new Vector2(Width * 0.5f, Height * 0.5f)).Floor();
			Main.EntitySpriteDraw(texture, at, source, lightColor, 0f, Vector2.Zero, 1f, SpriteEffects.None);
			if (glow?.IsLoaded == true) {
				Main.EntitySpriteDraw(glow.Value, at, source, Color.White, 0f, Vector2.Zero, 1f, SpriteEffects.None);
			}
			return false;
		}
	}
}
