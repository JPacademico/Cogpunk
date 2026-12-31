using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.PuzzlingAltar
{
	/// <summary>
	/// "Once completed the table turns into runic dust" (user, 2026-12-31): clients only. The altar's tiles are gone from the world at once; its picture stays where it stood while its runes flare up (as long as the window shows the whole drawing),
	/// then it comes apart from its left end to its right, and what comes off it drifts away as runes.
	/// </summary>
	internal static class AltarFinale
	{
		private const int Hold = 96, Crumble = 104, Ticks = Hold + Crumble;
		private const int W = PuzzlingAltarTile.Wide * 16, H = PuzzlingAltarTile.Tall * 16, Column = 2, Row = 4, Ragged = 18, Glowing = 10;
		private static int age = Ticks;
		private static Vector2 middle;

		public static void Clear() => age = Ticks;

		public static void Begin(Vector2 at) {
			if (Main.dedServ) {
				return;
			}
			(middle, age) = (at, 0);
			AltarUISystem.Finish();
			SoundEngine.PlaySound(SoundID.Item29 with { Pitch = -0.6f }, at);
		}

		/// <summary>How far it has come apart, px from its left end: from before the first of it to past the last.</summary>
		private static float Edge {
			get {
				float t = Math.Clamp((age - Hold) / (float)Crumble, 0f, 1f);
				return MathHelper.Lerp(-Ragged - Glowing, W, t * (0.55f + 0.45f * t));
			}
		}

		public static void Tick() {
			if (age >= Ticks) {
				return;
			}
			age++;
			float up = Math.Min(1f, age / (float)Hold), left = Math.Min(1f, (Ticks - age) / 40f), light = (0.35f + 0.65f * up) * left;
			Lighting.AddLight(middle, 0.62f * light, 0.54f * light, 1.12f * light);
			if (age < Hold) {
				if (age % 6 == 0 && CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(middle + new Vector2(Main.rand.NextFloat(-W, W) * 0.45f, -H * 0.4f), 2, 2, ModContent.DustType<RunicDust>(), out Dust first)) {
					first.velocity = new Vector2(0f, -Main.rand.NextFloat(0.3f, 0.9f));
				}
				return;
			}
			if (age == Hold) {
				SoundEngine.PlaySound(SoundID.Item119 with { Pitch = 0.3f, Volume = 0.6f }, middle);
				if ((CogpunkClientConfig.Instance?.ScreenShake ?? true) && Vector2.DistanceSquared(Main.LocalPlayer.Center, middle) < 60f * 16f * 60f * 16f) {
					Main.instance.CameraModifiers.Add(new PunchCameraModifier(middle, Vector2.UnitY, 3f, 5f, 40, 60f * 16f, "Cogpunk:PuzzlingAltar"));
				}
			}
			float edge = Edge;
			for (int k = 0; k < 3 && CogpunkClientConfig.RollEffect(); k++) {                 // off its edge: a rune now and then, motes with it
				float x = edge + Main.rand.NextFloat(-4f, Ragged);
				if (x < 0f || x > W || k == 0 && age % 2 == 0) {
					continue;
				}
				Vector2 at = middle + new Vector2(x - W * 0.5f, Main.rand.NextFloat(-0.42f, 0.5f) * H);
				if (SafeSpawn.TryNewDust(at, 0, 0, ModContent.DustType<RunicDust>(), out Dust d)) {
					RunicDust.As(d, rune: k == 0);
					d.velocity = new Vector2(Main.rand.NextFloat(-1.7f, 0.3f), -Main.rand.NextFloat(0.5f, 2.7f));
				}
			}
			if (age % 9 == 0) {
				SoundEngine.PlaySound(SoundID.Item30 with { Pitch = -0.2f + (age - Hold) / (float)Crumble, Volume = 0.35f, MaxInstances = 4 }, middle);
			}
		}

		/// <summary>What is left of it, in pieces of one art pixel by two: whole, then white hot as its edge comes to them, then gone.</summary>
		public static void Draw(SpriteBatch sb) {
			int type = ModContent.TileType<PuzzlingAltarTile>();
			if (age >= Ticks || Vector2.DistanceSquared(middle, Main.screenPosition + new Vector2(Main.screenWidth, Main.screenHeight) * 0.5f) > 2200f * 2200f) {
				return;
			}
			Main.instance.LoadTiles(type);
			Texture2D art = TextureAssets.Tile[type].Value, lights = ModContent.GetInstance<PuzzlingAltarTile>().Lights is { IsLoaded: true } glow ? glow.Value : null;
			Color own = Lighting.GetColor(middle.ToTileCoordinates());
			Vector2 corner = middle - new Vector2(W * 0.5f, H * 0.5f - PuzzlingAltarTile.Sunk) - Main.screenPosition;
			corner = new Vector2((int)corner.X, (int)corner.Y);
			float edge = Edge, hot = Math.Min(1f, age / (float)Hold);
			hot *= hot;
			sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.PointClamp, DepthStencilState.None, Main.Rasterizer, null, Main.GameViewMatrix.TransformationMatrix);
			try {
				for (int c = 0; c < W; c += Column) {
					for (int r = 0; r < H; r += Row) {
						float from = edge - (c + ((c * 7 + r * 13 ^ c * r) & 15) * Ragged / 16f);             // px since its edge came to this piece
						if (from >= Glowing) {
							continue;
						}
						float burn = Math.Clamp(from / Glowing, 0f, 1f);
						Rectangle part = new(c / 16 * 18 + c % 16, r / 16 * 18 + r % 16, Column, Row);
						Vector2 at = corner + new Vector2(c, r - 2 * (int)(burn * 3f));
						sb.Draw(art, at, part, Color.Lerp(own, new Color(214, 200, 255), Math.Max(burn, 0.25f * hot)));
						if (lights != null) {
							sb.Draw(lights, at, part, new Color(255, 255, 255, 255 - (int)(160f * hot)) * Math.Max(hot, 0.35f));
						}
					}
				}
			}
			finally {
				sb.End();
			}
		}
	}

	/// <summary>Runic dust: a rune of the Ghedalari's, small, or a mote of the stone's light, that sways as it rises and goes out.</summary>
	public class RunicDust : ModDust
	{
		private const int Runes = 4, Motes = 2, Size = 10;

		/// <summary>A rune, or a mote.</summary>
		internal static void As(Dust dust, bool rune) => dust.frame = new Rectangle(0, (rune ? Main.rand.Next(Runes) : Runes + Main.rand.Next(Motes)) * (Size + 2), Size, Size);

		public override void OnSpawn(Dust dust) {
			dust.noGravity = true;
			dust.noLight = true;
			As(dust, rune: true);
			dust.rotation = 0f;
			dust.alpha = 0;
			dust.fadeIn = Main.rand.Next(44, 84);                     // ticks it has
		}

		public override bool Update(Dust dust) {
			dust.position += dust.velocity;
			dust.velocity *= 0.965f;
			dust.velocity.Y -= 0.014f;
			dust.velocity.X += 0.035f * MathF.Sin(dust.fadeIn * 0.11f + dust.dustIndex);
			dust.fadeIn -= 1f;
			if (dust.fadeIn <= 0f) {
				dust.active = false;
			}
			else if (dust.fadeIn < 20f) {
				dust.alpha = (int)(255f * (1f - dust.fadeIn / 20f));
			}
			if (dust.fadeIn % 4f < 1f) {
				Lighting.AddLight(dust.position, 0.10f, 0.09f, 0.18f);
			}
			return false;
		}

		public override Color? GetAlpha(Dust dust, Color lightColor) => new Color(255, 255, 255, 120) * (1f - dust.alpha / 255f);
	}
}
