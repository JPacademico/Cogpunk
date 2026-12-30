using System;
using Cogpunk.Content.Electric;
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
using Terraria.GameContent;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.DisposalFacility.Boss.Projectiles
{
	/// <summary>
	/// The containment hall's current (0.76.0, user: "make so the plataforms on the arena eletrocute at random, one plataform every 5 seconds, dealing heavy damage
	/// and stun to player on it"): while the Salamancer is out, every <see cref="Every"/> ticks the server picks one of the hall's platforms and lets it into it
	/// (<see cref="CatwalkShock"/>). What counts as one is any run of platform tiles, so those the players put up are no way round it; a long run is taken in
	/// pieces of <see cref="MaxWide"/>.
	/// </summary>
	public static class HallCurrent
	{
		public const int Every = 5 * 60, MinWide = 3, MaxWide = 20;

		/// <summary>Server: into one of them, any of them. False when the hall has none, or she is somewhere else.</summary>
		public static bool Strike(NPC boss) {
			if (Main.netMode == NetmodeID.MultiplayerClient || !FacilitySystem.Exists || !FacilitySystem.InHall(boss.Center, 12) || !TryPick(out int left, out int row, out int wide)) {
				return false;
			}
			return SafeSpawn.TryNewProjectile(boss.GetSource_FromAI(), new Vector2(left * 16f + wide * 8f, row * 16f), Vector2.Zero, ModContent.ProjectileType<CatwalkShock>(),
				ExpertStats.HostileProjectile(boss, Salamancer.ShockDamage), 0f, out _, ai0: wide, ai1: Main.rand.Next(1000));
		}

		/// <summary>One of the hall's runs of platforms, each as likely as the next (one pass over it, nothing kept: about 3,700 tiles every five seconds).</summary>
		public static bool TryPick(out int left, out int row, out int wide) {
			left = row = wide = 0;
			Rectangle hall = FacilitySystem.Hall;
			int found = 0;
			for (int y = hall.Top; y < hall.Bottom; y++) {
				int run = 0;
				for (int x = hall.Left; x <= hall.Right; x++) {
					bool on = x < hall.Right && TileSafety.TryGetTile(x, y, out Tile t) && t.HasUnactuatedTile && TileID.Sets.Platforms[t.TileType];
					if (on) {
						run++;
					}
					if (run > 0 && (!on || run == MaxWide)) {
						if (run >= MinWide && Main.rand.NextBool(++found)) {
							left = on ? x - run + 1 : x - run;
							row = y;
							wide = run;
						}
						run = 0;
					}
				}
			}
			return found > 0;
		}
	}

	/// <summary>
	/// The current in one platform (<c>ai[0]</c>: how many tiles wide; its centre is the middle of the grating's top). For <see cref="WarnTicks"/> two sparks run in
	/// along it from its ends, what they leave behind them crackling; when they meet it is live for <see cref="LiveTicks"/>, and whoever stands on it, or touches
	/// it, is hurt and stunned (<see cref="Electrocuted"/>). What is drawn of it that is solid is what hurts: <see cref="Above"/> px over the grating.
	/// </summary>
	public class CatwalkShock : SalamancerShot
	{
		public const int WarnTicks = 75, LiveTicks = 34, FadeTicks = 24, Life = WarnTicks + LiveTicks + FadeTicks;
		public const int Above = 24, Under = 8;
		private const int Piece = 64;
		private static readonly Color Air = new(96, 110, 255, 0);
		private static Asset<Texture2D> creep, spark, burst, halo;

		protected override int Frames => 8;

		/// <summary>Ticks since it began (every side counts its own).</summary>
		public int Age => Life - Projectile.timeLeft;
		public bool Live => Age >= WarnTicks && Age < WarnTicks + LiveTicks;
		private float Half => MathHelper.Clamp(Projectile.ai[0], 1f, HallCurrent.MaxWide) * 8f;
		private Vector2 Left => Projectile.Center - new Vector2(Half, 0f);

		/// <summary>Where it hurts.</summary>
		public Rectangle Reach => new((int)(Projectile.Center.X - Half), (int)Projectile.Center.Y - Above, (int)(Half * 2f), Above + Under);

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			CogpunkSets.ElectricShot[Type] = true;
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = 700;
			creep = DepthLayers.RequestOptional(Texture + "_Creep");
			spark = DepthLayers.RequestOptional(Texture + "_Spark");
			burst = DepthLayers.RequestOptional(Texture + "_Burst");
			halo = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SoftHalo");
		}

		public override void Unload() => creep = spark = burst = halo = null;

		public override void SetDefaults() => Defaults(16, 16, Life, false);

		public override bool ShouldUpdatePosition() => false;

		public override bool? CanDamage() => Live ? null : false;

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) => Live && Reach.Intersects(targetHitbox);

		public override void ModifyHitPlayer(Player target, ref Player.HurtModifiers modifiers) => modifiers.Knockback *= 0f;      // it holds whoever it catches

		public override void OnHitPlayer(Player target, Player.HurtInfo info) => Electrocuted.Give(target);

		public override void AI() {
			if (Main.dedServ) {
				return;
			}
			int age = Age;
			Vector2 mid = Projectile.Center;
			if (age <= WarnTicks) {
				float p = age / (float)WarnTicks, run = Half * p;
				if (age == 1) {
					SoundEngine.PlaySound(SoundID.Item37 with { Pitch = -0.5f, Volume = 0.6f }, mid);                 // a relay falls in
				}
				if (age % 9 == 2) {
					SoundEngine.PlaySound(SoundID.Item93 with { Pitch = -0.4f + 1.1f * p, Volume = 0.25f + 0.45f * p, MaxInstances = 4 }, mid);
				}
				for (int side = -1; side <= 1; side += 2) {
					Vector2 at = mid + new Vector2(side * (Half - run), -2f);
					Lighting.AddLight(at, 0.35f + 0.3f * p, 0.38f + 0.3f * p, 0.9f);
					if (Main.rand.NextBool(3)) {
						Fleck(at, 1.6f, 0.8f);
					}
				}
				if (age == WarnTicks) {
					Clap(mid);
				}
				return;
			}
			if (Live) {
				float flick = Main.rand.NextFloat(0.65f, 1f);
				for (float x = -Half + 8f; x < Half; x += 32f) {
					Lighting.AddLight(mid + new Vector2(x, -10f), 0.75f * flick, 0.8f * flick, 1.35f * flick);
				}
				if ((age - WarnTicks) % 10 == 5) {
					SoundEngine.PlaySound(SoundID.Item93 with { Pitch = 0.5f, Volume = 0.6f, MaxInstances = 4 }, mid);
				}
				for (int k = 0; k < 2; k++) {
					Fleck(mid + new Vector2(Main.rand.NextFloat(-Half, Half), Main.rand.NextFloat(-6f, 6f)), 3.4f, 1f);
				}
				return;
			}
			if (Main.rand.NextBool(3) && CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(Left - new Vector2(0f, 8f), (int)(Half * 2f), 6, DustID.Smoke, out Dust smoke)) {
				smoke.velocity = new Vector2(Main.rand.NextFloat(-0.3f, 0.3f), -Main.rand.NextFloat(0.4f, 1.2f));
				smoke.scale = 1.1f;
			}
		}

		private static void Fleck(Vector2 at, float speed, float scale) {
			if (CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(at - new Vector2(4f), 8, 8, DustID.Electric, out Dust d)) {
				d.velocity = Main.rand.NextVector2Circular(speed, speed) - new Vector2(0f, speed * 0.4f);
				d.scale = scale * Main.rand.NextFloat(0.5f, 0.9f);
				d.noGravity = Main.rand.NextBool(3);                 // most of them rain off it
			}
		}

		/// <summary>The sparks have met.</summary>
		private void Clap(Vector2 mid) {
			SoundEngine.PlaySound(SoundID.Thunder with { Pitch = 0.45f, Volume = 0.6f, Type = SoundType.Sound, MaxInstances = 2 }, mid);
			SoundEngine.PlaySound(SoundID.Item122 with { Pitch = 0.3f, Volume = 0.8f }, mid);
			for (int k = 0; k < 26; k++) {
				Fleck(mid + new Vector2(Main.rand.NextFloat(-Half, Half), 0f), 5f, 1.2f);
			}
			if ((CogpunkClientConfig.Instance?.ScreenShake ?? true) && Vector2.DistanceSquared(Main.LocalPlayer.Center, mid) < 50f * 16f * 50f * 16f) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(mid, Vector2.UnitY, 5f, 9f, 14, 50f * 16f, "Cogpunk:CatwalkShock"));
			}
		}

		/// <summary>A strip of pieces that join end to end, from <paramref name="from"/> for <paramref name="length"/> px; `top`: the row of the grating's top in it.</summary>
		private static void Strip(Texture2D sheet, int frames, int clock, int seed, Vector2 from, float length, int top, Color colour) {
			int high = sheet.Height / frames, n = 0;
			for (float x = 0f; x < length; x += Piece, n++) {
				int frame = (clock + seed + n * 5) % frames;
				Rectangle source = new(0, frame * high, (int)Math.Min(Piece, length - x), high - 2);
				Main.EntitySpriteDraw(sheet, new Vector2((int)(from.X + x), (int)from.Y) - Main.screenPosition, source, colour, 0f, new Vector2(0f, top), 1f, SpriteEffects.None);
			}
		}

		private static void Cell(Asset<Texture2D> sheet, int frames, int frame, Vector2 at, Color colour) {
			if (sheet?.IsLoaded == true) {
				int high = sheet.Height() / frames;
				Rectangle source = new(0, Math.Clamp(frame, 0, frames - 1) * high, sheet.Width(), high - 2);
				Main.EntitySpriteDraw(sheet.Value, new Vector2((int)at.X, (int)at.Y) - Main.screenPosition, source, colour, 0f, source.Size() * 0.5f, 1f, SpriteEffects.None);
			}
		}

		private void Glow(Vector2 at, float wide, float high, float strength) {
			if (halo?.IsLoaded == true) {
				Main.EntitySpriteDraw(halo.Value, at - Main.screenPosition, null, Air * strength, 0f, halo.Size() * 0.5f, new Vector2(wide / halo.Width(), high / halo.Height()), SpriteEffects.None);
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			int age = Age, seed = (int)Projectile.ai[1];
			Vector2 mid = Projectile.Center;
			bool calm = CogpunkClientConfig.Instance?.ReduceFlashing == true;
			if (age <= WarnTicks) {
				float p = age / (float)WarnTicks, run = Half * p;
				Glow(mid, Half * 2f + 60f, 40f + 40f * p, 0.18f + 0.30f * p);
				if (creep?.IsLoaded == true && run >= 2f) {
					int wide = (int)run / 2 * 2;
					Strip(creep.Value, 4, age / 3, seed, Left, wide, 10, Color.White);
					Strip(creep.Value, 4, age / 3 + 2, seed, mid + new Vector2(Half - wide, 0f), wide, 10, Color.White);
				}
				for (int side = -1; side <= 1; side += 2) {
					Vector2 at = mid + new Vector2(side * (Half - run), -2f);
					Glow(at, 74f, 74f, 0.55f);
					Cell(spark, 4, (age / 3 + side + 1) % 4, at, Color.White);
				}
				return false;
			}
			int live = age - WarnTicks;
			if (Live) {
				float left = LiveTicks - live, power = calm ? 0.75f : left < 10f && live / 2 % 2 == 1 ? 0.35f : 1f;      // it gutters before it goes
				Glow(mid - new Vector2(0f, 8f), Half * 2f + 150f, 130f, 0.62f * power);
				Strip(TextureAssets.Projectile[Type].Value, Frames, live / 2, seed, Left, Half * 2f, 42, Color.White * power);
				if (live < 15) {
					Cell(burst, 5, live / 3, mid - new Vector2(0f, 4f), Color.White);
					Cell(burst, 5, live / 3, Left - new Vector2(0f, 2f), Color.White);
					Cell(burst, 5, live / 3, mid + new Vector2(Half, -2f), Color.White);
				}
				return false;
			}
			float cool = MathHelper.Clamp(1f - (live - LiveTicks) / (float)FadeTicks, 0f, 1f);
			Glow(mid, Half * 2f + 60f, 40f, 0.28f * cool);
			if (creep?.IsLoaded == true && (calm || live / 3 % 2 == 0)) {
				Strip(creep.Value, 4, live / 3, seed, Left, Half * 2f, 10, Color.White * (0.8f * cool));
			}
			return false;
		}
	}
}
