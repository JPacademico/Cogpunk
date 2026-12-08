using System;
using Cogpunk.Content.Bosses.Fungimancer.Polymorph;
using Cogpunk.Content.Mechanist;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Bosses.Fungimancer.Projectiles
{
	/// <summary>The fight's rainbow, in the palette, for drawn effects.</summary>
	public static class Spectrum
	{
		public static readonly Color[] Colors = {
			new(206, 74, 56), new(236, 113, 40), new(255, 199, 90), new(196, 246, 48), new(78, 212, 106), new(67, 221, 248),
			new(124, 107, 224), new(228, 112, 230),
		};

		public static Color At(int i) => Colors[((i % Colors.Length) + Colors.Length) % Colors.Length];
	}

	/// <summary>
	/// A rainbow spore, the Fungimancer's delayed spells: and. It hangs where it was conjured (harmless) until its
	/// age reaches <c>ai[0]</c>, then flies at its target (<c>ai[1]</c>, a player) turned by <c>ai[2]</c> radians (0
	/// for the aimed volley, the fan's spread for the fan) at <see cref="Speed"/>; it hurts and confuses only in
	/// flight, and a block stops it.
	/// </summary>
	public class RainbowSpore : CogpunkProjectile
	{
		public const int Life = 420, Frames = 6, ConfusionTicks = 120;
		public const float Speed = 13f;

		private int Age => Life - Projectile.timeLeft;
		private bool Fired => Age >= Projectile.ai[0];

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = Frames;
			ProjectileID.Sets.TrailCacheLength[Type] = 6;
			ProjectileID.Sets.TrailingMode[Type] = 0;
		}

		public override void SetDefaults() {
			Projectile.width = 14;
			Projectile.height = 14;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = 1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = Life;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override void AI() {
			if (!Fired) {
				Projectile.velocity *= 0.88f;
				Projectile.position.Y += MathF.Sin((Age + Projectile.whoAmI * 13) * 0.12f) * 0.25f;   // it bobs while it waits
			}
			else if (Age == (int)Projectile.ai[0]) {
				int t = (int)Projectile.ai[1];
				Vector2 aim = t >= 0 && t < Main.maxPlayers && Main.player[t].active && !Main.player[t].dead
					? (Main.player[t].Center - Projectile.Center).SafeNormalize(Vector2.UnitY) : Projectile.velocity.SafeNormalize(Vector2.UnitY);
				Projectile.velocity = aim.RotatedBy(Projectile.ai[2]) * Speed;
				Projectile.tileCollide = true;
				if (Main.netMode == NetmodeID.Server) {
					Projectile.netUpdate = true;
				}
				if (!Main.dedServ) {
					SoundEngine.PlaySound(SoundID.Item9 with { Pitch = 0.5f, Volume = 0.6f, MaxInstances = 6 }, Projectile.Center);
				}
			}
			if (Fired) {
				Projectile.tileCollide = true;
			}
			Projectile.frame = (int)(Main.GameUpdateCount / 4 + (uint)Projectile.whoAmI) % Frames;
			if (!Main.dedServ) {
				Color c = Spectrum.At((int)(Main.GameUpdateCount / 4) + Projectile.whoAmI);
				Lighting.AddLight(Projectile.Center, c.ToVector3() * 0.4f);
				if (Main.rand.NextBool(Fired ? 2 : 6) && CogpunkClientConfig.RollEffect()
					&& SafeSpawn.TryNewDust(Projectile.Center - new Vector2(3f), 6, 6, DustID.RainbowMk2, out Dust d, 0f, 0f, 0, c, 0.8f)) {
					d.noGravity = true;
					d.velocity = -Projectile.velocity * 0.15f;
				}
			}
		}

		public override bool CanHitPlayer(Player target) => Fired;

		public override void OnHitPlayer(Player target, Player.HurtInfo info) {
			target.AddBuff(BuffID.Confused, ConfusionTicks);
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			int fh = tex.Height / Frames;
			Rectangle src = new(0, Projectile.frame * fh, tex.Width, fh - 2);
			Vector2 origin = new(tex.Width * 0.5f, (fh - 2) * 0.5f);
			if (Fired) {
				for (int k = Projectile.oldPos.Length - 1; k > 0; k--) {   // a fading trail of itself (alpha-0: added light)
					Vector2 at = Projectile.oldPos[k] + Projectile.Size * 0.5f - Main.screenPosition;
					Color c = Spectrum.At(k + (int)(Main.GameUpdateCount / 4)) * (0.5f * (1f - k / (float)Projectile.oldPos.Length));
					Main.EntitySpriteDraw(tex, at.Floor(), src, c with { A = 0 }, 0f, origin, 1f, SpriteEffects.None);
				}
			}
			Main.EntitySpriteDraw(tex, (Projectile.Center - Main.screenPosition).Floor(), src, Color.White, 0f, origin, 1f, SpriteEffects.None);
			return false;
		}
	}

	/// <summary>
	/// The mushroom missile: it hangs at the hand turning to follow its target (<c>ai[1]</c>: the telegraph of where
	/// it will go) until its age reaches <c>ai[0]</c>, then shoots at <see cref="Speed"/> and bounces off blocks <see
	/// cref="MaxBounces"/> times (<c>ai[2]</c> counts them). Drawn from 16 pre-rendered headings.
	/// <para><b>It explodes</b> (0.16.0, user: "the pink missile mushroom attack should explode (dont break blocks) in a
	/// huge area (dynamite size) once it expires or hits a player"): its touch no longer hurts by itself; the moment it
	/// meets a player (judged by the server from its own copy, <see cref="HitSlack"/> px of slack: a hostile hit is only
	/// seen on the hit player's client), the next block after its last bounce, or its fuse running out, it bursts into a
	/// <see cref="MushroomBlast"/> of its own damage. The fuse is its last <see cref="FuseTicks"/> ticks: it slows to a
	/// hover, flashes and shows the blast's reach (a dashed ring in the hostile ember colours) before it goes.</para>
	/// </summary>
	public class MushroomMissile : CogpunkProjectile, ICutDetonation
	{
		public const int Life = 360, MaxBounces = 3, Headings = 16, Cell = 32, Stride = 34;
		public const float Speed = 12f;
		public const int FuseTicks = 36;                                  // the expiry's telegraph (T8 bosses: at least 20)
		public const float HitSlack = 6f;

		private int Age => Life - Projectile.timeLeft;
		private bool Fired => Age >= Projectile.ai[0];

		public override void SetDefaults() {
			Projectile.width = 20;
			Projectile.height = 20;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = Life;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		private Player Target {
			get {
				int t = (int)Projectile.ai[1];
				return t >= 0 && t < Main.maxPlayers && Main.player[t].active && !Main.player[t].dead ? Main.player[t] : null;
			}
		}

		public override void AI() {
			if (!Fired) {
				Projectile.velocity *= 0.85f;
				Player t = Target;
				if (t != null) {
					Projectile.localAI[1] = (t.Center - Projectile.Center).ToRotation();   // where it points while it waits
				}
				if (!Main.dedServ && Main.rand.NextBool(3) && CogpunkClientConfig.RollEffect()
					&& SafeSpawn.TryNewDust(Projectile.Center - new Vector2(8f), 16, 16, DustID.PurpleTorch, out Dust d)) {
					d.noGravity = true;
					d.velocity = Main.rand.NextVector2Circular(1.2f, 1.2f);
				}
				return;
			}
			if (Age == (int)Projectile.ai[0]) {
				Player t = Target;
				Vector2 aim = t != null ? (t.Center - Projectile.Center).SafeNormalize(Vector2.UnitX) : Projectile.localAI[1].ToRotationVector2();
				Projectile.velocity = aim * Speed;
				Projectile.tileCollide = true;
				if (Main.netMode == NetmodeID.Server) {
					Projectile.netUpdate = true;
				}
				if (!Main.dedServ) {
					SoundEngine.PlaySound(SoundID.Item61 with { Pitch = 0.3f, Volume = 0.8f }, Projectile.Center);
				}
			}
			Projectile.tileCollide = true;
			bool fuse = Projectile.timeLeft <= FuseTicks;
			if (fuse) {
				Projectile.velocity *= 0.86f;                            // it slows to a hover as the fuse burns
			}
			if (Projectile.velocity.LengthSquared() > 0.04f) {
				Projectile.localAI[1] = Projectile.velocity.ToRotation();
			}
			if (Main.netMode != NetmodeID.MultiplayerClient && TouchesPlayer()) {
				Projectile.Kill();                                       // the server's view of the hit: it bursts (OnKill)
				return;
			}
			if (Main.dedServ) {
				return;
			}
			if (Projectile.timeLeft == FuseTicks) {
				SoundEngine.PlaySound(SoundID.Item13 with { Pitch = 0.4f, Volume = 0.7f }, Projectile.Center);   // the fuse's hiss
			}
			if (CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(Projectile.Center - new Vector2(4f), 8, 8, fuse ? DustID.PinkTorch : DustID.PurpleTorch, out Dust trail)) {
				trail.noGravity = true;
				trail.velocity = fuse ? Main.rand.NextVector2Circular(2.5f, 2.5f) : -Projectile.velocity * 0.2f;
			}
		}

		/// <summary>The server (or singleplayer): a living player's hitbox within <see cref="HitSlack"/> px of its own.</summary>
		private bool TouchesPlayer() {
			Rectangle me = Projectile.Hitbox;
			me.Inflate((int)HitSlack, (int)HitSlack);
			foreach (Player p in Main.ActivePlayers) {
				if (!p.dead && !p.ghost && me.Intersects(p.Hitbox)) {
					return true;
				}
			}
			return false;
		}

		/// <summary>Its touch is the blast's (it bursts on contact): never a hit of its own.</summary>
		public override bool CanHitPlayer(Player target) => false;

		/// <summary>0.27.0 (user, 2026-12-08: "if a projectile is explosive than destroying with any weapon skill still explodes it
		/// and deals damage"): a weapon skill that cuts it (<see cref="SkillCut"/>) sets it off where it is, fired or still at her
		/// hand: it counts as fired, so its death's blast goes off (<see cref="OnKill"/>).</summary>
		public bool CanBeCut => true;

		public Rectangle CutBox => Projectile.Hitbox;

		public void DetonateWhenCut(Player cutter) {                     // its blast's 125 px take in any cutter
			Projectile.ai[0] = 0f;
			Projectile.Kill();
		}

		public override bool OnTileCollide(Vector2 oldVelocity) {
			Projectile.ai[2]++;
			if (Projectile.ai[2] > MaxBounces) {
				return true;                                         // the fourth wall it meets breaks it
			}
			if (Projectile.velocity.X != oldVelocity.X) {
				Projectile.velocity.X = -oldVelocity.X;
			}
			if (Projectile.velocity.Y != oldVelocity.Y) {
				Projectile.velocity.Y = -oldVelocity.Y;
			}
			if (Main.netMode == NetmodeID.Server) {
				Projectile.netUpdate = true;
			}
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item56 with { Pitch = 0.4f, Volume = 0.7f }, Projectile.Center);
			}
			return false;
		}

		/// <summary>However it ends (a player met, the last wall, the fuse out), the server spawns its blast with the missile's own
		/// damage (already the mode's number); the blast plays the bang on every client.</summary>
		public override void OnKill(int timeLeft) {
			if (Main.netMode == NetmodeID.MultiplayerClient || !Fired) {
				return;
			}
			SafeSpawn.TryNewProjectile(Projectile.GetSource_FromThis(), Projectile.Center, Vector2.Zero, ModContent.ProjectileType<MushroomBlast>(),
				Projectile.damage, 0f, out _);
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			float angle = Projectile.localAI[1];
			int heading = (int)MathF.Round(angle / MathHelper.TwoPi * Headings);
			heading = ((heading % Headings) + Headings) % Headings;
			Rectangle src = new(heading * Stride, 0, Cell, Cell);
			Vector2 at = Projectile.Center - Main.screenPosition - new Vector2(Cell * 0.5f);
			at = new Vector2(MathF.Round(at.X / 2f) * 2f, MathF.Round(at.Y / 2f) * 2f);
			Main.EntitySpriteDraw(tex, at, src, Color.Lerp(lightColor, Color.White, 0.6f), 0f, Vector2.Zero, 1f, SpriteEffects.None);
			int left = Projectile.timeLeft;
			if (Fired && left <= FuseTicks) {
				int beat = left > FuseTicks / 2 ? 6 : 3;                // it flashes faster as the fuse runs out
				if (left / beat % 2 == 0) {
					Main.EntitySpriteDraw(tex, at, src, new Color(255, 236, 246, 0), 0f, Vector2.Zero, 1f, SpriteEffects.None);
				}
				DrawReach(Projectile.Center, MushroomBlast.Radius, 1f - left / (float)FuseTicks);
			}
			return false;
		}

		/// <summary>The blast's reach: a dashed ring of 2 px squares on the 2 px grid in the hostile ember colours (D3: hostile
		/// effects use Ember and Steam), its dashes running round as it brightens. Clients only; about 130 squares.</summary>
		public static void DrawReach(Vector2 center, float radius, float progress) {
			Texture2D px = TextureAssets.MagicPixel.Value;
			Vector2 c = center - Main.screenPosition;
			float strength = 0.35f + 0.65f * progress;
			if (CogpunkClientConfig.Instance?.ReduceFlashing == true) {
				strength *= 0.6f;
			}
			Color hot = new Color(255, 132, 64, 0) * strength, dim = new Color(206, 74, 56, 0) * (strength * 0.7f);
			int count = (int)(MathHelper.TwoPi * radius / 6f);
			float turn = Main.GlobalTimeWrappedHourly * 1.6f;
			for (int i = 0; i < count; i++) {
				if (i % 4 == 3) {
					continue;                                             // the gaps between the dashes
				}
				float a = i * MathHelper.TwoPi / count + turn;
				Vector2 p = c + new Vector2(MathF.Cos(a), MathF.Sin(a)) * radius;
				int x = (int)p.X & ~1, y = (int)p.Y & ~1;
				Main.spriteBatch.Draw(px, new Rectangle(x, y, 2, 2), i % 4 == 0 ? hot : dim);
			}
		}
	}

	/// <summary>
	/// The mushroom missile's explosion (0.16.0): vanilla Dynamite's reach, 250 x 250 px (decompiled
	/// <c>Projectile.PrepareBombToBlow</c>: <c>Resize(250, 250)</c> for type 29), as a circle of <see cref="Radius"/> that
	/// hurts for its first <see cref="HurtTicks"/> ticks and breaks no block (it never touches a tile: hostile projectiles
	/// only explode tiles through vanilla's bomb code, which this isn't). A violet spore burst
	/// (<c>MushroomBlast.png</c>, <see cref="Frames"/> frames of <see cref="FrameTicks"/> ticks, 2 columns), the bang,
	/// a shake for whoever is near and a flash of light. Spawned by the server with the missile's damage.
	/// </summary>
	public class MushroomBlast : CogpunkProjectile, IBlastProjectile
	{
		public const float Radius = 125f;
		public const int Frames = 6, FrameTicks = 3, Life = Frames * FrameTicks + 2, HurtTicks = 5;
		public const int Cell = 256, Columns = 2;                       // game px; 2 px right of and under each frame
		public const float ShakeRange = 1200f;

		private int Age => Life - Projectile.timeLeft;

		public override void SetDefaults() {
			Projectile.width = (int)(Radius * 2f);
			Projectile.height = (int)(Radius * 2f);
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = Life;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override bool ShouldUpdatePosition() => false;

		public override void AI() {
			Projectile.velocity = Vector2.Zero;
			if (Main.dedServ) {
				return;
			}
			float glow = 1f - Age / (float)Life;
			Lighting.AddLight(Projectile.Center, 1.1f * glow, 0.45f * glow, 1.0f * glow);
			if (Projectile.localAI[0] != 0f) {
				return;
			}
			Projectile.localAI[0] = 1f;
			SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.2f, Volume = 1f }, Projectile.Center);
			SoundEngine.PlaySound(SoundID.Item62 with { Pitch = 0.2f, Volume = 0.7f }, Projectile.Center);
			Player me = Main.LocalPlayer;
			if (me != null && me.active && Vector2.DistanceSquared(me.Center, Projectile.Center) < ShakeRange * ShakeRange
				&& CogpunkClientConfig.Instance?.ScreenShake != false) {
				Main.instance.CameraModifiers.Add(new Terraria.Graphics.CameraModifiers.PunchCameraModifier(Projectile.Center, Vector2.UnitY, 6f, 6f, 18,
					1000f, "Cogpunk:MushroomBlast"));
			}
			for (int i = 0; i < 48; i++) {
				if (i > 16 && !CogpunkClientConfig.RollEffect()) {
					continue;
				}
				int dust = i % 3 == 0 ? DustID.PinkTorch : i % 3 == 1 ? DustID.PurpleTorch : DustID.GlowingMushroom;
				if (SafeSpawn.TryNewDust(Projectile.Center - new Vector2(20f), 40, 40, dust, out Dust d, 0f, 0f, 0, default, 1.5f)) {
					d.noGravity = true;
					d.velocity = Main.rand.NextVector2CircularEdge(1f, 1f) * Main.rand.NextFloat(4f, 11f);
				}
			}
		}

		public override bool CanHitPlayer(Player target) => Age < HurtTicks;

		/// <summary>A circle, not the square hitbox: the nearest point of the player's box within <see cref="Radius"/>.</summary>
		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			Vector2 c = Projectile.Center;
			float nx = MathHelper.Clamp(c.X, targetHitbox.Left, targetHitbox.Right);
			float ny = MathHelper.Clamp(c.Y, targetHitbox.Top, targetHitbox.Bottom);
			return Vector2.DistanceSquared(c, new Vector2(nx, ny)) <= Radius * Radius;
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			int frame = Math.Clamp(Age / FrameTicks, 0, Frames - 1);
			Rectangle src = new(frame % Columns * (Cell + 2), frame / Columns * (Cell + 2), Cell, Cell);
			if (src.Right > tex.Width || src.Bottom > tex.Height) {
				return false;                                            // a missing sheet (the fallback texture): only the dust and light
			}
			Vector2 at = Projectile.Center - Main.screenPosition - new Vector2(Cell * 0.5f);
			at = new Vector2(MathF.Round(at.X / 2f) * 2f, MathF.Round(at.Y / 2f) * 2f);
			float fade = Age >= Life - 4 ? (Life - Age) / 4f : 1f;
			Main.EntitySpriteDraw(tex, at, src, Color.White * fade, 0f, Vector2.Zero, 1f, SpriteEffects.None);
			return false;
		}
	}

	/// <summary>
	/// The burp: it leaves slowly (<see cref="StartSpeed"/>) and speeds up to <see cref="MaxSpeed"/>, turning
	/// towards its target (<c>ai[0]</c>) at most <see cref="Turn"/> a tick (a dash or a sharp turn beats it),
	/// through blocks; its hit polymorphs (<see cref="Polymorphed"/>, <see cref="PolymorphTicks"/>).
	/// </summary>
	public class PolymorphBolt : CogpunkProjectile
	{
		public const int Life = 240, Frames = 4, PolymorphTicks = 150;
		public const float StartSpeed = 3.5f, Accel = 0.18f, MaxSpeed = 13f, Turn = 0.028f;

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = Frames;
			ProjectileID.Sets.TrailCacheLength[Type] = 8;
			ProjectileID.Sets.TrailingMode[Type] = 0;
		}

		public override void SetDefaults() {
			Projectile.width = 18;
			Projectile.height = 18;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = 1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = Life;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override void AI() {
			int t = (int)Projectile.ai[0];
			Vector2 dir = Projectile.velocity.SafeNormalize(Vector2.UnitX);
			if (t >= 0 && t < Main.maxPlayers && Main.player[t].active && !Main.player[t].dead) {
				Vector2 want = (Main.player[t].Center - Projectile.Center).SafeNormalize(dir);
				float turn = MathHelper.WrapAngle(want.ToRotation() - dir.ToRotation());
				dir = dir.RotatedBy(MathHelper.Clamp(turn, -Turn, Turn));
			}
			float speed = Math.Min(MaxSpeed, Math.Max(StartSpeed, Projectile.velocity.Length()) + Accel);
			Projectile.velocity = dir * speed;
			Projectile.frame = (int)(Main.GameUpdateCount / 5) % Frames;
			if (!Main.dedServ) {
				Lighting.AddLight(Projectile.Center, 0.5f, 0.15f, 0.45f);
				if (Main.rand.NextBool(2) && CogpunkClientConfig.RollEffect()
					&& SafeSpawn.TryNewDust(Projectile.Center - new Vector2(5f), 10, 10, DustID.PinkTorch, out Dust d)) {
					d.noGravity = true;
					d.velocity = -Projectile.velocity * 0.2f;
				}
			}
		}

		public override void OnHitPlayer(Player target, Player.HurtInfo info) {
			target.AddBuff(ModContent.BuffType<Polymorphed>(), PolymorphTicks);
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			int fh = tex.Height / Frames;
			Rectangle src = new(0, Projectile.frame * fh, tex.Width, fh - 2);
			Vector2 origin = new(tex.Width * 0.5f, (fh - 2) * 0.5f);
			for (int k = Projectile.oldPos.Length - 1; k > 0; k--) {
				Vector2 at = Projectile.oldPos[k] + Projectile.Size * 0.5f - Main.screenPosition;
				Main.EntitySpriteDraw(tex, at.Floor(), src, new Color(255, 120, 230, 0) * (0.45f * (1f - k / (float)Projectile.oldPos.Length)),
					0f, origin, 1f, SpriteEffects.None);
			}
			Main.EntitySpriteDraw(tex, (Projectile.Center - Main.screenPosition).Floor(), src, Color.White, 0f, origin, 1f, SpriteEffects.None);
			return false;
		}
	}

	/// <summary>
	/// The rainbow laser: a line through the spot its target stood on when it was cast (the projectile's position),
	/// at the angle in <c>ai[0]</c> (diagonal), across the screen. For <see cref="Telegraph"/> ticks it is a thin
	/// dotted rainbow line growing brighter (harmless; step off it), then a beam for <see cref="BeamTicks"/> that
	/// hurts whoever is on it (vanilla's line test, <c>Collision.CheckAABBvLineCollision</c>, <see cref="Width"/>
	/// wide).
	/// </summary>
	public class RainbowLaser : CogpunkProjectile
	{
		public const int Telegraph = 36, BeamTicks = 12, Life = Telegraph + BeamTicks;
		public const float HalfLength = 1500f, Width = 14f;

		public override string Texture => "Cogpunk/Content/Bosses/Fungimancer/Projectiles/RainbowSpore";

		private int Age => Life - Projectile.timeLeft;

		public override void SetStaticDefaults() {
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = (int)HalfLength + 64;
		}

		public override void SetDefaults() {
			Projectile.width = 8;
			Projectile.height = 8;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = Life;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		private void Ends(out Vector2 a, out Vector2 b) {
			Vector2 dir = Projectile.ai[0].ToRotationVector2();
			a = Projectile.Center - dir * HalfLength;
			b = Projectile.Center + dir * HalfLength;
		}

		public override void AI() {
			Projectile.velocity = Vector2.Zero;
			if (Main.dedServ) {
				return;
			}
			if (Age == 1) {
				SoundEngine.PlaySound(SoundID.Item8 with { Pitch = 0.6f, Volume = 0.45f, MaxInstances = 4 }, Projectile.Center);
			}
			if (Age == Telegraph) {
				SoundEngine.PlaySound(SoundID.Item12 with { Pitch = 0.4f, Volume = 0.7f, MaxInstances = 4 }, Projectile.Center);
			}
			if (Age >= Telegraph) {
				Vector2 dir = Projectile.ai[0].ToRotationVector2();
				float fade = 1f - (Age - Telegraph) / (float)BeamTicks * 0.6f;
				LaserShaderSystem.AddBeamLight(Projectile.Center - dir * HalfLength, dir, HalfLength * 2f, new Vector3(0.42f, 0.23f, 0.48f) * fade);
			}
		}

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			if (Age < Telegraph) {
				return false;
			}
			Ends(out Vector2 a, out Vector2 b);
			float point = 0f;
			return Collision.CheckAABBvLineCollision(targetHitbox.TopLeft(), targetHitbox.Size(), a, b, Width, ref point);
		}

		public override bool PreDraw(ref Color lightColor) {
			Ends(out Vector2 a, out Vector2 b);
			if (!LaserShaderSystem.ClipSegmentToView(a, b, 32f, out Vector2 first, out Vector2 last)) {
				return false;
			}
			Vector2 dir = (b - a).SafeNormalize(Vector2.UnitX);
			bool beam = Age >= Telegraph;
			float strength = beam ? 1f - (Age - Telegraph) / (float)BeamTicks * 0.6f : 0.25f + 0.55f * Age / Telegraph;
			LaserShaderSystem.QueueRainbowBeam(a, b, beam ? 36f : 12f, strength, !beam);

			Texture2D pixel = TextureAssets.MagicPixel.Value;
			Rectangle source = new(0, 0, 1, 1);
			Vector2 origin = new(0f, 0.5f);
			float rotation = Projectile.ai[0];
			bool reduceFlashing = CogpunkClientConfig.Instance?.ReduceFlashing == true;
			int shift = reduceFlashing ? 0 : (int)(Main.GameUpdateCount / 6);
			strength *= reduceFlashing ? 0.6f : 1f;
			int step = beam ? 32 : 20;
			float start = Vector2.Distance(a, first), end = Vector2.Distance(a, last);
			int startIndex = (int)(start / step);
			for (int i = startIndex; i * step < end; i++) {
				float from = Math.Max(i * step, start);
				float to = Math.Min(i * step + (beam ? step : 8), end);
				if (to > from) {
					Color color = Spectrum.At(i + shift) * (strength * 0.7f);
					Main.EntitySpriteDraw(pixel, a + dir * from - Main.screenPosition, source, color with { A = 0 }, rotation, origin,
						new Vector2(to - from, beam ? Width : 2f), SpriteEffects.None);
				}
			}
			if (beam) {
				Main.EntitySpriteDraw(pixel, first - Main.screenPosition, source, new Color(255, 255, 255, 0) * strength, rotation, origin,
					new Vector2(end - start, 2f), SpriteEffects.None);
			}
			return false;
		}
	}

	/// <summary>
	/// The channel's blast: for its few ticks it hits every player within a screen of it (<see cref="HalfWidth"/> x
	/// <see cref="HalfHeight"/>, vanilla's 1920 x 1200 largest view and a little more), Shell-Shocked for <see
	/// cref="StunTicks"/>. Each client near it sees the white flash (<see cref="ScreenFlash"/>) and hears the
	/// ringing over muffled sound (<see cref="SoundMuffle"/>).
	/// </summary>
	public class ChannelBlast : CogpunkProjectile, IBlastProjectile
	{
		public const int Life = 8, StunTicks = 90;
		public const float HalfWidth = 1000f, HalfHeight = 640f;

		public override string Texture => "Cogpunk/Content/Bosses/Fungimancer/Projectiles/RainbowSpore";

		public override void SetDefaults() {
			Projectile.width = 16;
			Projectile.height = 16;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = Life;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override void AI() {
			Projectile.velocity = Vector2.Zero;
			if (Projectile.localAI[0] != 0f) {
				return;
			}
			Projectile.localAI[0] = 1f;
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.5f, Volume = 1f }, Projectile.Center);
			SoundEngine.PlaySound(SoundID.Item62 with { Pitch = -0.3f, Volume = 0.9f }, Projectile.Center);
			Player me = Main.LocalPlayer;
			if (me != null && me.active && Near(me.Center)) {
				ScreenFlash.Flash(36);
				SoundMuffle.Muffle(120);
				SoundEngine.PlaySound(SoundMuffle.Tinnitus);
			}
			for (int i = 0; i < 60; i++) {
				if (i > 12 && !CogpunkClientConfig.RollEffect()) {
					continue;
				}
				if (SafeSpawn.TryNewDust(Projectile.Center - new Vector2(16f), 32, 32, DustID.RainbowMk2, out Dust d, 0f, 0f, 0, Spectrum.At(i), 1.6f)) {
					d.noGravity = true;
					d.velocity = Main.rand.NextVector2CircularEdge(1f, 1f) * Main.rand.NextFloat(6f, 18f);
				}
			}
		}

		private bool Near(Vector2 p) => Math.Abs(p.X - Projectile.Center.X) <= HalfWidth && Math.Abs(p.Y - Projectile.Center.Y) <= HalfHeight;

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) => Near(targetHitbox.Center.ToVector2());

		public override void OnHitPlayer(Player target, Player.HurtInfo info) {
			target.AddBuff(ModContent.BuffType<ShellShocked>(), StunTicks);
		}

		public override bool PreDraw(ref Color lightColor) => false;
	}
}
