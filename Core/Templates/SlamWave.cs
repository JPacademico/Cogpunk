using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ModLoader;

namespace Cogpunk.Core.Templates
{
	/// <summary>
	/// A wave a slam sends along the ground (0.80.0; Trash-Tr0m's, Horacio's, the Salamancer's and the Scrapmancer's each had a sprite and a copy of the walk of their
	/// own): it follows the terrain, and looks like <see cref="Look"/> (<see cref="SlamWaveArt"/>). Its hitbox is the projectile's own, its leading edge the foot of the
	/// wave.
	/// <para><b>The ground</b>: every tick it finds the surface under its leading edge, up a step of at most <see cref="StepUp"/> tiles (up through the solid column from
	/// the row it stands on, so never onto a ceiling above a gap) or down a drop of at most <see cref="Drop"/>; a taller wall or a deeper pit breaks it. Deterministic on
	/// synced tiles, so every side moves it the same way; at most StepUp + Drop + 2 bounds-checked reads a tick.</para>
	/// </summary>
	public abstract class SlamWave : CogpunkProjectile
	{
		public const int RiseTicks = 9, FadeTicks = 14;

		public abstract SlamWaveLook Look { get; }

		/// <summary>Tiles it climbs and drops.</summary>
		protected virtual int StepUp => 3;
		protected virtual int Drop => 8;

		public override void Load() {
			if (!Main.dedServ && Look.Pictures == null && Look.Sheet != null) {
				Look.Pictures = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/" + Look.Sheet);
			}
		}

		public override void Unload() {
			Look.Pictures = null;
		}

		/// <summary>Nobody sees it: the wave is drawn by <see cref="SlamWaveArt"/>.</summary>
		public override string Texture => "Cogpunk/Assets/Effects/SlamSoul";

		/// <summary>Ticks since it rose, on this side.</summary>
		public int Age { get; private set; }

		public int Way => Projectile.velocity.X >= 0f ? 1 : -1;

		/// <summary>Where the foot of its front is, on the ground.</summary>
		public Vector2 Foot => new(Projectile.Center.X + Way * Projectile.width * 0.5f, Projectile.Bottom.Y);

		public float Seed => Projectile.identity * 0.3819660f % 1f;

		/// <summary>0 flat, 1 up; it shoots up a little too far and settles.</summary>
		public float Rise {
			get {
				float t = Age / (float)RiseTicks;
				return t < 1f ? 1.12f * t * (2f - t) : 1f + 0.12f * MathF.Exp(-(t - 1f) * 2.4f);
			}
		}

		/// <summary>Clients: how much higher (px) the ground is at each of <see cref="Marks"/> behind its foot: its back lies on it, over a step as on the level.</summary>
		public Vector4 Behind { get; private set; }

		private static readonly float[] Marks = { 24f, 56f, 92f, 132f };

		/// <summary>The same at any distance behind the foot (the shader's own line).</summary>
		public float Under(float past) {
			float g = MathHelper.Lerp(0f, Behind.X, MathHelper.Clamp((past - 6f) / 18f, 0f, 1f));
			g = MathHelper.Lerp(g, Behind.Y, MathHelper.Clamp((past - 24f) / 32f, 0f, 1f));
			g = MathHelper.Lerp(g, Behind.Z, MathHelper.Clamp((past - 56f) / 36f, 0f, 1f));
			return MathHelper.Lerp(g, Behind.W, MathHelper.Clamp((past - 92f) / 40f, 0f, 1f));
		}

		private float Higher(int way, int mark, float ground) {
			int x = (int)((Foot.X - way * Marks[mark]) / 16f);
			return Surface(x, ground, 5, 3, out int row) ? MathHelper.Clamp(ground - row * 16f, -48f, 80f) : 0f;
		}

		/// <summary>0 whole, 1 gone: its last ticks.</summary>
		public float Fade => MathHelper.Clamp(1f - (Projectile.timeLeft - 1) / (float)FadeTicks, 0f, 1f);

		protected void WaveDefaults(int width, int height, int ticks) {
			Projectile.width = width;
			Projectile.height = height;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.penetrate = -1;
			Projectile.timeLeft = ticks;
			Projectile.aiStyle = -1;
		}

		public override void AI() {
			MathSafety.Sanitize(ref Projectile.velocity);
			int way = Way;
			Projectile.direction = Projectile.spriteDirection = way;
			if (!Surface((int)(Foot.X / 16f), Projectile.Bottom.Y, StepUp, Drop, out int row)) {
				Projectile.Kill();                                 // a wall or a pit: it breaks
				return;
			}
			Projectile.velocity.Y = row * 16f - Projectile.Bottom.Y;
			if (Age++ == 0) {
				OnRise();
			}
			if (!Main.dedServ) {
				Shed(way, row);
			}
		}

		/// <summary>Its first tick, on every side.</summary>
		protected virtual void OnRise() {
		}

		/// <summary>The row of the nearest surface in column <paramref name="x"/>, for something that stands at <paramref name="bottom"/>.</summary>
		public static bool Surface(int x, float bottom, int up, int down, out int row) {
			row = (int)((bottom - 1f) / 16f) + 1;                  // the row it stands on
			if (Solid(x, row)) {
				for (int y = row; y >= row - up; y--) {             // up the column to the air over it
					if (!Solid(x, y - 1)) {
						row = y;
						return true;
					}
				}
				return false;                                      // a wall
			}
			for (int y = row + 1; y <= row + down; y++) {
				if (Solid(x, y)) {
					row = y;
					return true;
				}
			}
			return false;                                          // a pit
		}

		public static bool Solid(int x, int y) => TileSafety.TryGetTile(x, y, out Tile tile, 1) && tile.HasTile && !tile.IsActuated
			&& (Main.tileSolid[tile.TileType] || Main.tileSolidTop[tile.TileType]);

		/// <summary>Clients: the ground's own dust, sparks off its lip and its foot, the souls that leave it, the light it leaves behind it.</summary>
		private void Shed(int way, int row) {
			SlamWaveLook look = Look;
			Vector2 foot = new(Foot.X, row * 16f);
			float share = Math.Min(1f, Rise) * (1f - Fade);
			Vector4 lies = new(Higher(way, 0, foot.Y), Higher(way, 1, foot.Y), Higher(way, 2, foot.Y), Higher(way, 3, foot.Y));
			Behind = Age <= 1 ? lies : Vector4.Lerp(Behind, lies, 0.4f);
			Lighting.AddLight(foot - new Vector2(way * look.Bite, look.High * 0.45f), look.Light * share);
			Lighting.AddLight(foot + new Vector2(way * 24f, -12f), look.Light * (0.55f * share));
			if (Age % 2 == 0) {
				SlamWaveArt.AddScar(foot - new Vector2(way * (look.Bite + 12f), 0f), new Color(look.Light));
			}
			if (Fade > 0.4f || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			int x = (int)(foot.X / 16f);
			SafeSpawn.TryTileDust(x, row);
			SafeSpawn.TryTileDust(x - way, row);
			Vector2 speed = Projectile.velocity;
			if (Main.rand.NextBool(2)) {                             // off the crest, left behind
				SlamWaveArt.AddSpark(look, foot + new Vector2(-way * look.Bite * Main.rand.NextFloat(0.4f, 1.8f), -look.High * Main.rand.NextFloat(0.55f, 1f)),
					new Vector2(speed.X * Main.rand.NextFloat(0.2f, 0.7f), -Main.rand.NextFloat(0.6f, 3.4f)), Main.rand.Next(16, 34));
			}
			if (Main.rand.NextBool(2)) {                             // from under its foot, ahead
				SlamWaveArt.AddSpark(look, foot + new Vector2(way * Main.rand.NextFloat(-6f, 8f), -3f), new Vector2(speed.X * Main.rand.NextFloat(0.9f, 1.35f), -Main.rand.NextFloat(1f, 4.4f)), Main.rand.Next(12, 24));
			}
			if (look.Souls && Age % 9 == 4) {
				SlamWaveArt.AddSoul(look, foot + new Vector2(-way * (look.Bite * 1.4f + Main.rand.NextFloat(0f, 22f)), -look.High * Main.rand.NextFloat(0.55f, 0.95f)),
					new Vector2(speed.X * Main.rand.NextFloat(0.10f, 0.35f), -Main.rand.NextFloat(1.2f, 2.8f)), Main.rand.Next(34, 50));
			}
		}

		/// <summary>It breaks on a wall, or just ends: what it carried goes on without it.</summary>
		public override void OnKill(int timeLeft) {
			if (Main.dedServ) {
				return;
			}
			SlamWaveLook look = Look;
			bool broke = timeLeft > 2;
			int way = Way;
			for (int k = 0; k < (broke ? 9 : 4); k++) {
				if (look.Kinds > 0 && CogpunkClientConfig.RollEffect()) {
					SlamWaveArt.AddPiece(look, Foot + new Vector2(-way * Main.rand.NextFloat(0f, look.Back), -Main.rand.NextFloat(6f, look.High * 0.8f)),
						new Vector2(way * Main.rand.NextFloat(broke ? -4f : 1f, broke ? 2.5f : 5f), -Main.rand.NextFloat(2f, broke ? 8f : 4f)), Main.rand.Next(38, 60), Main.rand.Next(look.Kinds));
				}
			}
			for (int k = 0; k < (broke ? 26 : 10) && CogpunkClientConfig.RollEffect(); k++) {
				SlamWaveArt.AddSpark(look, Foot + new Vector2(-way * Main.rand.NextFloat(0f, 30f), -Main.rand.NextFloat(2f, look.High)), new Vector2(way * Main.rand.NextFloat(-5f, 3f), -Main.rand.NextFloat(1f, 7f)), Main.rand.Next(18, 40));
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			SlamWaveArt.DrawAll(Main.spriteBatch);
			return false;
		}
	}
}
