using System;
using Cogpunk.Content.DisposalFacility.Sludge;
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

namespace Cogpunk.Content.DisposalFacility.Boss.Projectiles
{
	/// <summary>What the Salamancer's own shots share: they are the hall's (they fall through its catwalks), they count as one boss's hits, they glow.</summary>
	public abstract class SalamancerShot : CogpunkProjectile
	{
		protected virtual int Frames => 1;
		protected virtual int FrameTicks => 5;
		protected virtual Vector3 Light => new(0.16f, 0.55f, 0.08f);

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = Frames;
		}

		protected void Defaults(int width, int height, int ticks, bool collide) {
			Projectile.width = width;
			Projectile.height = height;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = -1;
			Projectile.timeLeft = ticks;
			Projectile.tileCollide = collide;
			Projectile.ignoreWater = true;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override bool TileCollideStyle(ref int width, ref int height, ref bool fallThrough, ref Vector2 hitboxCenterFrac) {
			fallThrough = true;
			return true;
		}

		protected void Animate() {
			MathSafety.Sanitize(ref Projectile.velocity);
			if (++Projectile.frameCounter >= FrameTicks) {
				Projectile.frameCounter = 0;
				Projectile.frame = (Projectile.frame + 1) % Frames;
			}
			if (!Main.dedServ) {
				Lighting.AddLight(Projectile.Center, Light);
			}
		}

		/// <summary>The frame of its sheet (a 2 px gutter under each), its middle on <paramref name="at"/>, in its own light.</summary>
		protected void Show(Vector2 at, float turn, float scale, Color colour, SpriteEffects effects = SpriteEffects.None) {
			Texture2D sheet = TextureAssets.Projectile[Type].Value;
			int high = sheet.Height / Frames;
			Rectangle source = new(0, Projectile.frame * high, sheet.Width, high - 2);
			Main.EntitySpriteDraw(sheet, at - Main.screenPosition, source, colour, turn, source.Size() * 0.5f, scale, effects);
		}
	}

	/// <summary>A mouthful of sludge: it falls, stains whom it hits, and lies where it lands (<see cref="SludgePuddle"/>).</summary>
	public class SludgeGlob : SalamancerShot
	{
		public const float Fall = 0.24f;
		protected override int Frames => 4;

		public override void SetDefaults() => Defaults(20, 20, 300, true);

		public override void AI() {
			Projectile.velocity.Y = Math.Min(Projectile.velocity.Y + Fall, 14f);
			Animate();
			if (!Main.dedServ && Main.rand.NextBool(3) && CogpunkClientConfig.RollEffect()) {
				SludgeSystem.Mote(Projectile.Center + Main.rand.NextVector2Circular(7f, 7f), Projectile.velocity * 0.2f);
			}
		}

		public override void OnHitPlayer(Player target, Player.HurtInfo info) => CorrosiveStain.Give(target);

		public override bool OnTileCollide(Vector2 oldVelocity) {
			if (Main.netMode != NetmodeID.MultiplayerClient && oldVelocity.Y > 0f && Projectile.velocity.Y != oldVelocity.Y) {
				SafeSpawn.TryNewProjectile(Projectile.GetSource_FromThis(), new Vector2(Projectile.Center.X, Projectile.Bottom.Y - 4f), Vector2.Zero, ModContent.ProjectileType<SludgePuddle>(), 0, 0f, out _);
			}
			return true;
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.NPCDeath9 with { Pitch = -0.3f, Volume = 0.4f, MaxInstances = 4 }, Projectile.Center);
			for (int k = 0; k < 9 && CogpunkClientConfig.RollEffect(); k++) {
				SludgeSystem.Mote(Projectile.Center, Main.rand.NextVector2Circular(3f, 2.2f) + new Vector2(0f, -1.2f));
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Show(Projectile.Center, Projectile.velocity.ToRotation() + MathHelper.Pi, 1f, Color.White);
			return false;
		}
	}

	/// <summary>Sludge on the hall's floor: it hurts nobody by itself, but whoever stands in it is stained. It dries up.</summary>
	public class SludgePuddle : SalamancerShot
	{
		public const int Ticks = 270;
		protected override int Frames => 4;
		protected override int FrameTicks => 9;
		protected override Vector3 Light => new(0.08f, 0.30f, 0.04f);

		public override void SetDefaults() {
			Defaults(60, 10, Ticks, false);
			Projectile.hostile = false;                            // no hit of its own: only the stain
		}

		public override void AI() {
			Animate();
			Player me = Main.LocalPlayer;
			if (!Main.dedServ && Projectile.timeLeft > 30 && me.active && !me.dead && me.Hitbox.Intersects(Projectile.Hitbox)) {
				CorrosiveStain.Give(me);
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			float dry = Math.Min(1f, Projectile.timeLeft / 40f), come = Math.Min(1f, (Ticks - Projectile.timeLeft) / 8f);
			Texture2D sheet = TextureAssets.Projectile[Type].Value;
			Rectangle source = new(0, Projectile.frame * 16, sheet.Width, 14);
			Main.EntitySpriteDraw(sheet, new Vector2(Projectile.Center.X, Projectile.Bottom.Y + 2f) - Main.screenPosition, source, Color.White * dry, 0f, new Vector2(source.Width / 2f, source.Height), new Vector2(come, 1f), SpriteEffects.None);
			return false;
		}
	}

	/// <summary>
	/// The breath: a beam from the Salamancer's mouth to the first wall, along the line its fight gives it (<see cref="Salamancer.BreathLine"/>), so every side sees
	/// and is hurt by the same one. <c>ai[0]</c>: whose it is. It goes through the catwalks, never through a wall.
	/// </summary>
	public class AtomicBreath : SalamancerShot
	{
		public const float MaxReach = 130f * 16f, HalfWide = 20f;         // the solid of it as drawn (0.76.0: 12 before)
		public const int Piece = 64, High = 76, Stride = 78;
		private static Asset<Texture2D> muzzle, burst, halo;
		private float reach;
		private Vector2 from, way = Vector2.UnitX;
		private int fire = -1;

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = 8;
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = 2600;
			muzzle = DepthLayers.RequestOptional(Texture + "_Muzzle");
			burst = DepthLayers.RequestOptional(Texture + "_Burst");
			halo = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SoftHalo");
		}

		public override void Unload() => muzzle = burst = halo = null;

		public override void SetDefaults() => Defaults(24, 24, Salamancer.BreathBack + 20, false);

		public override bool ShouldUpdatePosition() => false;

		/// <summary>How far a beam from <paramref name="from"/> goes before a wall stops it (px).</summary>
		public static float Reach(Vector2 from, Vector2 way) {
			for (float d = 0f; d < MaxReach; d += 8f) {
				Point t = (from + way * d).ToTileCoordinates();
				if (!TileSafety.InWorld(t.X, t.Y) || WorldGen.SolidTile(t.X, t.Y)) {
					return d;
				}
			}
			return MaxReach;
		}

		public override void AI() {
			int k = (int)Projectile.ai[0];
			Salamancer boss = k >= 0 && k < Main.maxNPCs && Main.npc[k].active ? Main.npc[k].ModNPC as Salamancer : null;
			fire = boss?.Firing ?? -1;
			if (fire < 0) {
				reach = 0f;
				if (Main.netMode != NetmodeID.MultiplayerClient) {
					Projectile.Kill();
				}
				return;
			}
			boss.BreathLine(fire, out from, out way);
			Projectile.Center = from;
			Projectile.velocity = way;
			reach = Reach(from, way);
			if (Main.dedServ) {
				return;
			}
			for (float d = 0f; d < reach; d += 56f) {
				Lighting.AddLight(from + way * d, 0.42f, 0.95f, 0.22f);
			}
			Vector2 end = from + way * reach;
			for (int n = 0; n < 6 && CogpunkClientConfig.RollEffect(); n++) {
				SludgeSystem.Mote(end + Main.rand.NextVector2Circular(26f, 26f), -way * Main.rand.NextFloat(1f, 5f) + Main.rand.NextVector2Circular(4f, 4f));
			}
			if (CogpunkClientConfig.RollEffect()) {
				SludgeSystem.Mote(from + way * Main.rand.NextFloat(reach) + Main.rand.NextVector2Circular(32f, 32f), way * 3f);
			}
		}

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			if (fire < 5 || reach < 16f) {
				return false;
			}
			float point = 0f;
			return Collision.CheckAABBvLineCollision(targetHitbox.TopLeft(), targetHitbox.Size(), from, from + way * reach, HalfWide * 2f, ref point);
		}

		public override bool PreDraw(ref Color lightColor) {
			if (fire < 0 || reach < 8f) {
				return false;
			}
			float wide = Math.Min(1f, (fire + 1) / 6f);
			DrawBeam(TextureAssets.Projectile[Type].Value, from, way, reach, wide, fire);
			return false;
		}

		/// <summary>A beam of it: the pieces end to end, the fire at its mouth, the burst where it ends. Used by its last cry too.</summary>
		public static void DrawBeam(Texture2D sheet, Vector2 from, Vector2 way, float reach, float wide, int clock) {
			float turn = way.ToRotation();
			int frame = clock / 2 % 8;
			if (halo?.IsLoaded == true) {                            // its light on the air
				Vector2 middle = from + way * reach * 0.5f - Main.screenPosition;
				Main.EntitySpriteDraw(halo.Value, middle, null, new Color(60, 214, 20, 0) * 0.30f, turn, halo.Size() * 0.5f, new Vector2((reach + 240f) / halo.Width(), 330f * wide / halo.Height()), SpriteEffects.None);
			}
			for (float d = 0f; d < reach; d += Piece) {
				int length = (int)Math.Min(Piece, reach - d + 6f);
				Rectangle source = new(0, frame * Stride, Math.Min(Piece, length), High);
				Main.EntitySpriteDraw(sheet, from + way * d - Main.screenPosition, source, Color.White, turn, new Vector2(0f, High / 2f), new Vector2(1f, wide), SpriteEffects.None);
			}
			Blaze(muzzle, 4, from, clock, wide);
			Blaze(burst, 5, from + way * reach, clock, wide);
		}

		private static void Blaze(Asset<Texture2D> sheet, int frames, Vector2 at, int clock, float scale) {
			if (sheet?.IsLoaded != true) {
				return;
			}
			int high = sheet.Height() / frames;
			Rectangle source = new(0, clock / 3 % frames * high, sheet.Width(), high - 2);      // each frame is thrown afresh: it needs no turning
			Main.EntitySpriteDraw(sheet.Value, at - Main.screenPosition, source, Color.White, 0f, source.Size() * 0.5f, scale, SpriteEffects.None);
		}
	}

	/// <summary>What the breath leaves on the floor where it swept it: a flame that stands a while.</summary>
	public class Fallout : SalamancerShot
	{
		public const int High = 44, Ticks = 150;
		protected override int Frames => 6;

		public override void SetDefaults() => Defaults(22, High - 8, Ticks, false);

		public override bool CanHitPlayer(Player target) => Projectile.timeLeft < Ticks - 10 && Projectile.timeLeft > 16;

		public override void AI() => Animate();

		public override bool PreDraw(ref Color lightColor) {
			Texture2D sheet = TextureAssets.Projectile[Type].Value;
			Rectangle source = new(0, Projectile.frame * 46, sheet.Width, 44);
			float grow = Math.Min(1f, Math.Min((Ticks - Projectile.timeLeft) / 10f, Projectile.timeLeft / 20f));
			Main.EntitySpriteDraw(sheet, new Vector2(Projectile.Center.X, Projectile.Bottom.Y + 4f) - Main.screenPosition, source, Color.White, 0f, new Vector2(source.Width / 2f, source.Height), new Vector2(1f, grow), SpriteEffects.None);
			return false;
		}
	}

	/// <summary>
	/// A shard off the Salamancer's plates, burning: straight on until something stops it. Six of them fan out from her tail (<c>Salamancer.FanLine</c>), and her
	/// shout weaves them. Drawn for <see cref="Ways"/> ways of flying, never turned (D4), with its light behind it.
	/// </summary>
	public class PlateShard : SalamancerShot
	{
		public const int Ways = 24, Cell = 44;
		private const int Trail = 6;

		protected override int Frames => 1;
		protected override Vector3 Light => new(0.24f, 0.62f, 0.08f);

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			ProjectileID.Sets.TrailCacheLength[Type] = Trail;
			ProjectileID.Sets.TrailingMode[Type] = 0;
		}

		public override void SetDefaults() => Defaults(16, 16, 300, true);

		public override void AI() {
			MathSafety.Sanitize(ref Projectile.velocity);
			if (Main.dedServ) {
				return;
			}
			Lighting.AddLight(Projectile.Center, Light);
			if (Main.rand.NextBool(5) && CogpunkClientConfig.RollEffect()) {
				SludgeSystem.Mote(Projectile.Center, Projectile.velocity * 0.15f);
			}
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item27 with { Pitch = 0.4f, Volume = 0.25f, MaxInstances = 4 }, Projectile.Center);
			for (int k = 0; k < 5 && CogpunkClientConfig.RollEffect(); k++) {
				SludgeSystem.Mote(Projectile.Center, Main.rand.NextVector2Circular(3f, 3f) - Projectile.velocity * 0.1f);
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D sheet = TextureAssets.Projectile[Type].Value;
			int way = HeadingSprite.RowOf(Projectile.velocity, Ways);
			for (int k = Projectile.oldPos.Length - 1; k >= 0; k--) {
				if (Projectile.oldPos[k] != Vector2.Zero) {
					HeadingSprite.Draw(sheet, Projectile.oldPos[k] + Projectile.Size * 0.5f - Main.screenPosition, way, Cell, 2, new Color(70, 170, 10, 0) * (0.55f * (1f - k / (float)Projectile.oldPos.Length)));
				}
			}
			HeadingSprite.Draw(sheet, Projectile.Center - Main.screenPosition, way, Cell, 2, Color.White);
			return false;
		}
	}

	/// <summary>
	/// One light of a wreath (<c>Salamancer.ThrowBlooms</c>): thrown out, slower and slower, for <see cref="Out"/> ticks; it hangs there for <see cref="Hang"/>, trembling
	/// and brightening; then it leaves the way it was told (<c>ai[0]</c>, radians), all of its wreath at once. By its own clock: the same on every side.
	/// </summary>
	public class BloomOrb : SalamancerShot
	{
		public const int Life = 300, Out = 30, Hang = 24;
		public const float Drag = 0.90f, Bend = 74f, Speed = 7f;
		private static Asset<Texture2D> halo;

		/// <summary>The same light as the rest of her shout (0.82.0: it had no picture of its own, and the placeholder stood in for it).</summary>
		public override string Texture => "Cogpunk/Content/DisposalFacility/Boss/Projectiles/FissionOrb";
		protected override int Frames => 6;
		protected override int FrameTicks => 4;
		private int Age => Life - Projectile.timeLeft;
		private bool Hanging => Age >= Out && Age < Out + Hang;

		/// <summary>How hard the wreath thrown <paramref name="k"/>th is: each lands further out than the last.</summary>
		public static float Push(int k) => 12f + 5f * k;

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			halo = DepthLayers.RequestOptional("Cogpunk/Assets/Effects/SoftHalo");
		}

		public override void Unload() => halo = null;

		public override void SetDefaults() => Defaults(20, 20, Life, true);

		public override void AI() {
			int age = Age;
			if (age < Out) {
				Projectile.velocity *= Drag;
			}
			else if (age < Out + Hang) {
				Projectile.velocity = Vector2.Zero;
			}
			else if (age == Out + Hang) {
				float a = MathSafety.IsFinite(new Vector2(Projectile.ai[0], 0f)) ? Projectile.ai[0] : 0f;
				Projectile.velocity = new Vector2(MathF.Cos(a), -MathF.Sin(a)) * Speed;
				if (!Main.dedServ && Main.rand.NextBool(6)) {
					SoundEngine.PlaySound(SoundID.Item9 with { Pitch = 0.5f, Volume = 0.35f, MaxInstances = 3 }, Projectile.Center);
				}
			}
			Animate();
		}

		public override void OnKill(int timeLeft) {
			for (int k = 0; k < 5 && CogpunkClientConfig.RollEffect(); k++) {
				SludgeSystem.Mote(Projectile.Center, Main.rand.NextVector2Circular(2.6f, 2.6f));
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Vector2 at = Projectile.Center;
			if (Hanging) {
				float k = (Age - Out) / (float)Hang;
				at.X += Age / 2 % 2 == 0 ? 0f : 2f;                   // it can hardly wait
				if (halo?.IsLoaded == true) {
					Main.EntitySpriteDraw(halo.Value, at - Main.screenPosition, null, new Color(120, 230, 10, 0) * (0.65f * k), 0f, halo.Size() * 0.5f, (34f + 40f * k) / halo.Width(), SpriteEffects.None);
				}
			}
			Show(at, 0f, 1f, Color.White);
			return false;
		}
	}

	/// <summary>One of the lights the Salamancer's shout is made of, or of a bubble that has burst.</summary>
	public class FissionOrb : SalamancerShot
	{
		protected override int Frames => 6;
		protected override int FrameTicks => 4;

		public override void SetDefaults() => Defaults(20, 20, 300, true);

		public override void AI() => Animate();

		public override void OnKill(int timeLeft) {
			for (int k = 0; k < 6 && CogpunkClientConfig.RollEffect(); k++) {
				SludgeSystem.Mote(Projectile.Center, Main.rand.NextVector2Circular(2.6f, 2.6f));
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Show(Projectile.Center, 0f, 1f, Color.White);
			return false;
		}
	}

	/// <summary>The wave a landing sends along the floor: her sludge as a breaker, torn concrete, grating and striped plates going round in it (0.80.0). It ends at a wall or at
	/// the edge of the floor.</summary>
	public class StompWave : SlamWave
	{
		public const int High = 48, Ticks = 130;

		private static readonly SlamWaveLook look = new() {
			Fire = true, High = 58f, Back = 42f, Lean = 16f, Bite = 14f, Torn = 7f, Spin = 0.95f, Glow = 0.85f, Heave = 8f,
			Ramp = SlamWaveLook.Colours(0x082216, 0x044e10, 0x066c0e, 0x1ea006, 0x3ed602, 0x76e400, 0xb2f000, 0xe4f20a, 0xfffade),
			Hot = SlamWaveLook.Colours(0x066c0e, 0x3ed602, 0x76e400, 0xe4f20a),
			Sheet = "SlamSlab", Kinds = 5, Pieces = 8, Light = new Vector3(0.20f, 0.62f, 0.08f), Spark = new Color(170, 240, 20),
		};

		public override SlamWaveLook Look => look;
		protected override int StepUp => 1;
		protected override int Drop => 0;

		public override void SetDefaults() {
			WaveDefaults(36, High - 10, Ticks);
			Projectile.hostile = true;
			Projectile.friendly = false;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}
	}

	/// <summary>A piece of the ceiling: dust runs from where it hangs for <see cref="WarnTicks"/> ticks or more (<c>ai[0]</c> counts them), then it falls.</summary>
	public class CeilingChunk : SalamancerShot
	{
		public const int WarnTicks = 44;
		protected override int Frames => 3;

		public override void SetDefaults() => Defaults(26, 26, 420, true);

		public override bool CanHitPlayer(Player target) => Projectile.ai[0] <= 0f;

		public override void AI() {
			Projectile.frame = Math.Clamp((int)Projectile.ai[1], 0, 2);
			if (Projectile.ai[0] > 0f) {
				Projectile.ai[0]--;
				Projectile.velocity = Vector2.Zero;
				if (!Main.dedServ && Main.rand.NextBool(2) && SafeSpawn.TryNewDust(Projectile.TopLeft - new Vector2(4f, 6f), 34, 6, DustID.Stone, out Dust d)) {
					d.velocity = new Vector2(Main.rand.NextFloat(-0.4f, 0.4f), Main.rand.NextFloat(1.5f, 4f));
				}
				return;
			}
			Projectile.velocity.Y = Math.Min(Projectile.velocity.Y + 0.36f, 13f);
			Projectile.rotation += 0.05f * (Projectile.whoAmI % 2 == 0 ? 1 : -1);
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Tink with { Pitch = -0.6f, Volume = 0.9f, MaxInstances = 4 }, Projectile.Center);
			for (int k = 0; k < 14 && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(Projectile.position, 26, 26, DustID.Stone, out Dust d)) {
					d.velocity = new Vector2(Main.rand.NextFloat(-3f, 3f), Main.rand.NextFloat(-3.5f, 0f));
					d.scale = 1.2f;
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Vector2 shake = Projectile.ai[0] > 0f ? new Vector2((int)Projectile.ai[0] % 4 < 2 ? 1f : -1f, 0f) : Vector2.Zero;
			Show(Projectile.Center + shake, Projectile.rotation, 1f, Color.Lerp(lightColor, Color.White, 0.25f));
			return false;
		}
	}
}
