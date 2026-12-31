using System;
using Cogpunk.Content.HellDataCenter.Vault;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.HellDataCenter.Coils
{
	/// <summary>
	/// A Tesla coil's stroke (<see cref="TeslaCoilEntity"/>): from its torus to one player or enemy (<c>ai[0]</c>: a player's number, or -(an enemy's + 1)), whom alone it hurts, in its first instants. A trap's (<c>Projectile.trap</c>:
	/// nobody's luck, nobody's kill), electric (<see cref="CogpunkSets.ElectricShot"/>: it shocks, and hurts machines and the wet more), a beam, so nothing bounces it. It lasts a little longer than it hurts: light, electric blue, or
	/// (0.102.0, user, 2026-12-31: "the electric effect turns green (they should be blue on default now)") the green of a coil that has fed. Whoever it kills feeds the coil it came from (<c>ai[2]</c>: that one's id).
	/// </summary>
	public class TeslaBolt : CogpunkProjectile
	{
		/// <summary>What it takes from a player in Expert, before armor (Classic half, Master one and a half: as the Lihzahrd Temple's traps, whose darts take 160 and whose spears 240), and from an enemy (the user's, 2026-12-30: "reduce the damage on
		/// enemies to 500"; 800 in 0.99.0).</summary>
		public const int PlayerHit = 200, EnemyHit = 500;
		/// <summary>The damage field that gives <see cref="PlayerHit"/>: twice for a hostile hit, twice again for Expert (<see cref="ExpertStats"/>).</summary>
		public const int Field = PlayerHit / 4;
		public const int LiveTicks = 5, Life = 26;

		private static readonly Color blue = new(34, 132, 255), pale = new(214, 238, 255), green = new(118, 228, 0), yellow = new(246, 255, 214);

		internal static Color Hue(bool fed) => fed ? green : blue;

		internal static Color Core(bool fed) => fed ? yellow : pale;

		/// <summary>The small lights that go with it.</summary>
		internal static int Speck(bool fed) => fed ? DustID.CursedTorch : DustID.BlueTorch;

		private Vector2 end;                                    // where it ends (each side follows its target)

		public override string Texture => "Terraria/Images/MagicPixel";

		private ref float Age => ref Projectile.localAI[0];

		private bool TryCoil(out TeslaCoilEntity coil) {
			coil = TileEntity.ByID.TryGetValue((int)Projectile.ai[2], out TileEntity it) ? it as TeslaCoilEntity : null;
			return coil != null;
		}

		private bool Fed => TryCoil(out TeslaCoilEntity coil) && coil.Fed;

		public override void SetStaticDefaults() {
			CogpunkSets.ElectricShot[Type] = true;
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = 400;
		}

		public override void SetDefaults() {
			Projectile.width = Projectile.height = 16;
			Projectile.hostile = Projectile.friendly = Projectile.trap = true;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.penetrate = -1;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;
			Projectile.timeLeft = Life;
			Projectile.aiStyle = -1;
		}

		public override bool ShouldUpdatePosition() => false;

		private bool Live => Age <= LiveTicks;

		public override bool? CanDamage() => Live ? null : false;

		public override bool CanHitPlayer(Player target) => target.whoAmI == (int)Projectile.ai[0];

		public override bool? CanHitNPC(NPC target) => TeslaCoilEntity.Encode(target) == (int)Projectile.ai[0];

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) => Live;

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) => modifiers.SourceDamage *= EnemyHit / (float)Field;

		/// <summary>The server or a single player: whoever dies of it has fed the coil.</summary>
		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			NPC whole = target.realLife >= 0 && target.realLife < Main.maxNPCs ? Main.npc[target.realLife] : target;
			if (Main.netMode != NetmodeID.MultiplayerClient && (whole.life <= 0 || !whole.active) && TryCoil(out TeslaCoilEntity coil)) {
				CoilVault.Feed(coil.Position.X, coil.Position.Y);
			}
		}

		private bool TryTarget(out Vector2 middle, out Vector2 size) {
			int who = (int)Projectile.ai[0];
			middle = size = Vector2.Zero;
			if (who >= 0 && who < Main.maxPlayers && Main.player[who].active) {
				(middle, size) = (Main.player[who].Center, Main.player[who].Size);
				return true;
			}
			if (who < 0 && -who - 1 < Main.maxNPCs && Main.npc[-who - 1].active) {
				(middle, size) = (Main.npc[-who - 1].Center, Main.npc[-who - 1].Size);
				return true;
			}
			return false;
		}

		public override void AI() {
			Age++;
			if (TryTarget(out Vector2 middle, out Vector2 size) && Vector2.DistanceSquared(middle, Projectile.Center) < 900f * 900f) {
				end = middle;
			}
			else if (end == Vector2.Zero) {
				end = Projectile.Center;
			}
			if (Main.dedServ) {
				return;
			}
			float left = Projectile.timeLeft / (float)Life;
			for (int k = 0; k <= 4; k++) {
				Lighting.AddLight(Vector2.Lerp(Projectile.Center, end, k / 4f), Hue(Fed).ToVector3() * (1.35f * left));
			}
			if (Age != 1f) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Thunder with { Pitch = 0.55f, Volume = 0.55f, Type = SoundType.Sound, MaxInstances = 2 }, Projectile.Center);
			SoundEngine.PlaySound(SoundID.DD2_LightningAuraZap with { Pitch = -0.2f, Volume = 0.9f, MaxInstances = 2 }, end);
			for (int k = 0; k < 24 && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(end - size * 0.5f, (int)size.X, (int)size.Y, k % 3 == 0 ? DustID.Electric : Speck(Fed), out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(5f, 5f) - Vector2.UnitY;
					d.noGravity = k % 2 == 0;
					d.scale = Main.rand.NextFloat(0.7f, 1.4f);
				}
			}
			if ((CogpunkClientConfig.Instance?.ScreenShake ?? true) && Vector2.DistanceSquared(Main.LocalPlayer.Center, end) < 40f * 16f * 40f * 16f) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(end, (end - Projectile.Center).SafeNormalize(Vector2.UnitY), 5f, 9f, 14, 40f * 16f, "Cogpunk:TeslaBolt"));
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			if (Age < 1f || end == Vector2.Zero) {
				return false;
			}
			SpriteBatch sb = Main.spriteBatch;
			Vector2 a = Projectile.Center - Main.screenPosition, b = end - Main.screenPosition;
			float fade = Projectile.timeLeft / (float)Life, seed = Projectile.ai[1] % 97f;
			bool calm = CogpunkClientConfig.Instance?.ReduceFlashing == true, fed = Fed;
			Color hue = Hue(fed), core = Core(fed);
			TeslaCoilArt.Halo(sb, a, 170f, hue, (calm ? 0.35f : 0.7f) * fade);
			TeslaCoilArt.Halo(sb, b, 150f, hue, (calm ? 0.35f : 0.8f) * fade);
			if (!LightningFx.Open(sb)) {
				Vector2 way = b - a;                                   // no shader: a plain line of light
				sb.Draw(TextureAssets.MagicPixel.Value, a, new Rectangle(0, 0, 1, 1), new Color(hue.R, hue.G, hue.B, 0) * fade, way.ToRotation(), new Vector2(0f, 0.5f), new Vector2(way.Length(), 4f), SpriteEffects.None, 0f);
				return false;
			}
			ArcLook look = ArcLook.Of(hue, 1.7f * fade, seed);
			look.Core = core;
			look.Front = Math.Min(1f, Age / 2f);
			look.Strands = Age < 9f ? 3 : 2;
			look.Sway = 24f;
			look.Wide = Age < 7f ? 3f : 1.6f;
			look.Glow = 24f;
			look.Forks = 1f;
			LightningFx.Arc(sb, a, b, look);
			if (Age >= 2f) {                                         // what jumps on from whoever it struck
				for (int k = 0; k < 3; k++) {
					float turn = seed + k * 2.1f + (int)(Age / 4f) * 1.7f;
					ArcLook spark = ArcLook.Of(hue, 1.1f * fade, seed + 11f * k + (int)(Age / 4f));
					(spark.Core, spark.Strands, spark.Sway, spark.Wide, spark.Glow, spark.Forks) = (core, 1, 9f, 1f, 9f, 0.4f);
					LightningFx.Arc(sb, b, b + new Vector2(MathF.Cos(turn), MathF.Sin(turn)) * (34f + 12f * k), spark);
				}
			}
			LightningFx.Shut(sb);
			return false;
		}
	}
}
