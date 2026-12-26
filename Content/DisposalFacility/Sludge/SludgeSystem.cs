using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.DisposalFacility.Sludge
{
	/// <summary>
	/// What rises off the sludge (user: "a faint green glow with some radioactive particle cool effects"): specks of light that drift up out of it, bubbles
	/// that swell and burst on it, and now and then an atom, its electrons still going round. Clients, only for a player in the facility: <see
	/// cref="Samples"/> cells of the screen are looked at a tick, and a particle comes only where one is the top of a pool.
	/// </summary>
	public sealed class SludgeSystem : ModSystem
	{
		public const int Samples = 90;

		public override void PostUpdateDusts() {
			if (Main.dedServ || Main.gamePaused || !FacilitySystem.Contains(Main.LocalPlayer.Center)) {
				return;
			}
			int x0 = (int)(Main.screenPosition.X / 16f) - 2, y0 = (int)(Main.screenPosition.Y / 16f) - 2, w = Main.screenWidth / 16 + 4, h = Main.screenHeight / 16 + 4;
			for (int k = 0; k < Samples; k++) {
				int x = x0 + Main.rand.Next(w), y = y0 + Main.rand.Next(h);
				if (!FacilitySystem.ContainsTile(x, y) || !TileSafety.TryGetTile(x, y, out Tile t, 5) || t.LiquidAmount < 100 || Main.tile[x, y - 1].LiquidAmount > 0 || WorldGen.SolidTile(x, y - 1)
					|| !CogpunkClientConfig.RollEffect()) {
					continue;
				}
				Vector2 top = new(x * 16f + Main.rand.Next(16), y * 16f + 16f - t.LiquidAmount / 16f);
				int roll = Main.rand.Next(60);
				if (roll == 0) {
					Dust.NewDustPerfect(top - new Vector2(0f, 6f), ModContent.DustType<SludgeAtom>(), new Vector2(Main.rand.NextFloat(-0.2f, 0.2f), -0.45f));
				}
				else if (roll < 24) {
					Dust.NewDustPerfect(top, ModContent.DustType<SludgeBubble>(), Vector2.Zero);
				}
				else {
					Mote(top, new Vector2(Main.rand.NextFloat(-0.25f, 0.25f), Main.rand.NextFloat(-0.9f, -0.3f)));
				}
			}
		}

		/// <summary>Clients: a speck of its light.</summary>
		public static void Mote(Vector2 at, Vector2 velocity) => Dust.NewDustPerfect(at, ModContent.DustType<SludgeMote>(), velocity);
	}

	/// <summary>A speck of light that rises, sways and goes out.</summary>
	public class SludgeMote : ModDust
	{
		public override void OnSpawn(Dust dust) {
			dust.noGravity = true;
			dust.noLight = true;
			dust.scale = 1f;
			dust.frame = new Rectangle(0, Main.rand.Next(3) * 12, 10, 10);
			dust.fadeIn = Main.rand.Next(40, 110);                  // the ticks it has left
			dust.customData = null;
		}

		public override bool Update(Dust dust) {
			dust.position += dust.velocity;
			dust.velocity.X += MathF.Sin(dust.fadeIn * 0.13f + dust.dustIndex) * 0.012f;
			dust.velocity *= 0.992f;
			if (--dust.fadeIn <= 0f) {
				dust.active = false;
			}
			dust.frame.Y = (dust.fadeIn > 30f ? (int)(dust.fadeIn / 9f + dust.dustIndex) % 2 : 2) * 12;
			Lighting.AddLight(dust.position, 0.03f, 0.13f, 0.01f);
			return false;
		}

		public override Color? GetAlpha(Dust dust, Color lightColor) => Color.White * Math.Min(1f, dust.fadeIn / 24f);
	}

	/// <summary>A bubble on it: it swells, stays a moment, and is three drops.</summary>
	public class SludgeBubble : ModDust
	{
		public override void OnSpawn(Dust dust) {
			dust.noGravity = true;
			dust.noLight = true;
			dust.scale = 1f;
			dust.frame = new Rectangle(0, 0, 12, 12);
			dust.fadeIn = 0f;
			dust.alpha = Main.rand.Next(26, 60);                    // when it bursts
		}

		public override bool Update(Dust dust) {
			dust.fadeIn++;
			dust.frame.Y = (dust.fadeIn < dust.alpha * 0.4f ? 0 : dust.fadeIn < dust.alpha ? 1 : 2) * 14;
			if (dust.fadeIn > dust.alpha + 7) {
				dust.active = false;
			}
			return false;
		}

		public override Color? GetAlpha(Dust dust, Color lightColor) => Color.White;
	}

	/// <summary>An atom that floats up, its electrons going round.</summary>
	public class SludgeAtom : ModDust
	{
		public override void OnSpawn(Dust dust) {
			dust.noGravity = true;
			dust.noLight = true;
			dust.scale = 1f;
			dust.frame = new Rectangle(0, 0, 34, 34);
			dust.fadeIn = 150f;
		}

		public override bool Update(Dust dust) {
			dust.position += dust.velocity;
			dust.velocity.X = MathF.Sin(dust.fadeIn * 0.05f) * 0.25f;
			dust.frame.Y = (int)(dust.fadeIn / 5f) % 8 * 36;
			if (--dust.fadeIn <= 0f) {
				dust.active = false;
			}
			Lighting.AddLight(dust.position, 0.08f, 0.30f, 0.04f);
			return false;
		}

		public override Color? GetAlpha(Dust dust, Color lightColor) {
			float k = Math.Min(1f, Math.Min(dust.fadeIn, 150f - dust.fadeIn) / 30f);
			return new Color(255, 255, 255, 60) * (0.85f * k);
		}
	}
}
