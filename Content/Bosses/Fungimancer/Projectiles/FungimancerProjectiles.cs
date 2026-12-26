using System;
using System.Collections.Generic;
using Cogpunk.Content.Bosses.Fungimancer.Polymorph;
using Cogpunk.Content.Mechanist;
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
		public const int Life = 420, ConfusionTicks = 120;
		public const float Speed = 13f;

		private int Age => Life - Projectile.timeLeft;
		private bool Fired => Age >= Projectile.ai[0];

		public override void SetStaticDefaults() {
			ProjectileID.Sets.TrailCacheLength[Type] = 9;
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
			if (!Main.dedServ) {
				Color c = Spectrum.At(Age / 5 + Projectile.whoAmI);
				Lighting.AddLight(Projectile.Center, c.ToVector3() * 0.4f);
				if (Main.rand.NextBool(Fired ? 2 : 7)) {
					SporeArt.Spore(Projectile.Center + Main.rand.NextVector2Circular(6f, 6f), -Projectile.velocity * 0.12f + Main.rand.NextVector2Circular(0.6f, 0.6f), Main.rand.Next(18, 34), c);
				}
			}
		}

		public override bool CanHitPlayer(Player target) => Fired;

		public override void OnHitPlayer(Player target, Player.HurtInfo info) {
			target.AddBuff(BuffID.Confused, ConfusionTicks);
		}

		public override bool PreDraw(ref Color lightColor) {
			SporeArt.DrawAll(Main.spriteBatch);
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			int cell = MushroomArtData.SporeCell, hue = Age / 5 + Projectile.whoAmI;
			if (Fired) {
				for (int k = Projectile.oldPos.Length - 1; k > 0; k--) {   // light left on its way, a colour a step
					float t = 1f - k / (float)Projectile.oldPos.Length;
					SporeArt.Glow(Main.spriteBatch, Projectile.oldPos[k] + Projectile.Size * 0.5f, 10f + 22f * t, Spectrum.At(hue + k), 0.55f * t);
				}
			}
			SporeArt.Glow(Main.spriteBatch, Projectile.Center, 46f + 4f * MathF.Sin(Age * 0.2f), Spectrum.At(hue), Fired ? 0.55f : 0.30f);
			Rectangle src = new((Age / 3 + Projectile.whoAmI * 5) % MushroomArtData.SporeTurns * (cell + 2), 0, cell, cell);
			Vector2 at = Projectile.Center - Main.screenPosition - new Vector2(cell * 0.5f);
			Main.EntitySpriteDraw(tex, new Vector2(MathF.Round(at.X / 2f) * 2f, MathF.Round(at.Y / 2f) * 2f), src, Color.White, 0f, Vector2.Zero, 1f, SpriteEffects.None);
			return false;
		}
	}

	/// <summary>
	/// The mushroom missile: it hangs at the hand turning to follow its target (<c>ai[1]</c>: the telegraph of where
	/// it will go) until its age reaches <c>ai[0]</c>, then shoots at <see cref="Speed"/> and bounces off blocks <see
	/// cref="MaxBounces"/> times (<c>ai[2]</c> counts them). 0.82.0: a toadstool with a shark's mouth on its nose, 25 headings, mirrored.
	/// <para><b>It explodes</b> (0.16.0, user: "the pink missile mushroom attack should explode (dont break blocks) in a
	/// huge area (dynamite size) once it expires or hits a player"): its touch no longer hurts by itself; the moment it
	/// meets a player (judged by the server from its own copy, <see cref="HitSlack"/> px of slack: a hostile hit is only
	/// seen on the hit player's client), the next block after its last bounce, or its fuse running out, it bursts into a
	/// <see cref="MushroomBlast"/> of its own damage. The fuse is its last <see cref="FuseTicks"/> ticks: it slows to a
	/// hover, flashes and shows the blast's reach (a dashed ring in the hostile ember colours) before it goes.</para>
	/// </summary>
	public class MushroomMissile : CogpunkProjectile, ICutDetonation
	{
		public const int Life = 360, MaxBounces = 3;
		public const float Speed = 12f;
		public const int FuseTicks = 36;                                  // the expiry's telegraph (T8 bosses: at least 20)
		public const float HitSlack = 6f;

		private int Age => Life - Projectile.timeLeft;
		private bool Fired => Age >= Projectile.ai[0];

		/// <summary>How far its fuse has burnt (0: not lit .. 1: it goes off).</summary>
		public float Fuse => Fired && Projectile.timeLeft <= FuseTicks ? 1f - Projectile.timeLeft / (float)FuseTicks + 0.001f : 0f;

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
				if (!Main.dedServ && Main.rand.NextBool(4)) {                 // its stalk splutters
					Vector2 way = Projectile.localAI[1].ToRotationVector2();
					SporeArt.Spore(Projectile.Center - way * 20f, -way * Main.rand.NextFloat(0.4f, 1.6f) + Main.rand.NextVector2Circular(0.5f, 0.5f), Main.rand.Next(16, 30), SporeArt.Orchid);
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
			Vector2 heading = Projectile.localAI[1].ToRotationVector2();
			Lighting.AddLight(Projectile.Center - heading * 18f, 0.55f, 0.22f, 0.55f);
			for (int k = 0; k < 2; k++) {
				SporeArt.Spore(Projectile.Center - heading * 24f + Main.rand.NextVector2Circular(4f, 4f), Main.rand.NextVector2Circular(fuse ? 2.6f : 0.9f, fuse ? 2.6f : 0.9f) - heading * 0.8f,
					Main.rand.Next(20, 44), k == 0 ? SporeArt.Pink : SporeArt.Orchid);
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

		private static Asset<Texture2D> glow;

		public override void SetStaticDefaults() {
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void Unload() {
			glow = null;
		}

		public override bool PreDraw(ref Color lightColor) {
			SporeArt.DrawAll(Main.spriteBatch);                               // its danger circle with everything else of his
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			// it faces right, straight up to straight down; mirrored, so its face is never on its head
			Vector2 way = Projectile.localAI[1].ToRotationVector2();
			bool flip = way.X < 0f;
			float down = MathF.Asin(MathHelper.Clamp(way.Y, -1f, 1f));
			int heading = Math.Clamp((int)MathF.Round((down / MathHelper.Pi + 0.5f) * (MushroomArtData.MissileHeadings - 1)), 0, MushroomArtData.MissileHeadings - 1);
			int row = Fired ? 1 + Age / 3 % MushroomArtData.MissileFlames : 0, cell = MushroomArtData.MissileCell;
			Rectangle src = new(heading * (cell + 2), row * (cell + 2), cell, cell);
			if (src.Right > tex.Width || src.Bottom > tex.Height) {
				return false;
			}
			Vector2 at = Projectile.Center - Main.screenPosition - new Vector2(cell * 0.5f);
			if (!Fired) {
				at.Y += MathF.Sin(Age * 0.16f) * 2f;                         // it bobs in his hand
			}
			at = new Vector2(MathF.Round(at.X / 2f) * 2f, MathF.Round(at.Y / 2f) * 2f);
			SpriteEffects side = flip ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
			if (Fired) {
				SporeArt.Glow(Main.spriteBatch, Projectile.Center - way * 26f, 54f, SporeArt.Orchid, 0.55f);
			}
			Main.EntitySpriteDraw(tex, at, src, Color.Lerp(lightColor, Color.White, 0.6f), 0f, Vector2.Zero, 1f, side);
			if (glow?.IsLoaded == true) {
				Main.EntitySpriteDraw(glow.Value, at, src, Color.White, 0f, Vector2.Zero, 1f, side);
			}
			int left = Projectile.timeLeft;
			if (Fired && left <= FuseTicks) {
				int beat = left > FuseTicks / 2 ? 6 : 3;                    // it flashes faster as the fuse runs out
				if (left / beat % 2 == 0) {
					Main.EntitySpriteDraw(tex, at, src, new Color(255, 236, 246, 0), 0f, Vector2.Zero, 1f, side);
				}
			}
			return false;
		}
	}

	/// <summary>
	/// The mushroom missile's explosion (0.16.0): vanilla Dynamite's reach, 250 x 250 px (decompiled
	/// <c>Projectile.PrepareBombToBlow</c>: <c>Resize(250, 250)</c> for type 29), as a circle of <see cref="Radius"/> that
	/// hurts for its first <see cref="HurtTicks"/> ticks and breaks no block (it never touches a tile: hostile projectiles
	/// only explode tiles through vanilla's bomb code, which this isn't). 0.82.0: it goes up as a toadstool (<see cref="SporeArt"/>, <c>SporeBlast.fxc</c>):
	/// a flash, a ring that runs out to the edge of what it hits, a cloud with a spotted cap that rolls over its gills and
	/// comes apart (harmless; without the shader the violet burst it was, <see cref="Frames"/> frames of <see cref="FrameTicks"/> ticks).
	/// The bang, a shake for whoever is near, light. Spawned by the server with the missile's damage.
	/// </summary>
	public class MushroomBlast : CogpunkProjectile, IBlastProjectile
	{
		public const float Radius = 125f;
		public const int Life = 54, HurtTicks = 5;
		public const int Frames = 6, FrameTicks = 3, OldLife = Frames * FrameTicks + 2;     // without the shader
		public const int Cell = 256, Columns = 2;                       // game px; 2 px right of and under each frame
		public const float ShakeRange = 1200f;

		public int Age => Life - Projectile.timeLeft;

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
			float glow = MathF.Exp(-Age / 9f);
			Lighting.AddLight(Projectile.Center, 1.3f * glow, 0.60f * glow, 1.25f * glow);
			Lighting.AddLight(Projectile.Center - new Vector2(0f, 0.8f * Radius * (1f - glow)), 0.75f * glow, 0.30f * glow, 0.75f * glow);
			if (Projectile.localAI[0] != 0f) {
				if (Age < 30 && Age % 2 == 0) {                               // spores rain out of its cap
					Vector2 cap = Projectile.Center + new Vector2(Main.rand.NextFloat(-0.7f, 0.7f) * Radius, -Radius * (0.05f + 0.9f * (1f - MathF.Exp(-Age / 14f))));
					SporeArt.Spore(cap, new Vector2(Main.rand.NextFloat(-0.8f, 0.8f), Main.rand.NextFloat(0.4f, 1.6f)), Main.rand.Next(36, 70), Main.rand.NextBool(3) ? SporeArt.Cyan : SporeArt.Pink);
				}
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
			SporeArt.Burst(Projectile.Center, 26, 7f, 20f);
			for (int k = 0; k < 14; k++) {
				SporeArt.Spark(Projectile.Center, Main.rand.NextVector2CircularEdge(1f, 1f) * Main.rand.NextFloat(6f, 15f), Main.rand.Next(14, 26), SporeArt.Pink);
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
			SporeArt.DrawAll(Main.spriteBatch);
			if (SporeArt.BlastsReady || Age >= OldLife) {
				return false;
			}
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			int frame = Math.Clamp(Age / FrameTicks, 0, Frames - 1);
			Rectangle src = new(frame % Columns * (Cell + 2), frame / Columns * (Cell + 2), Cell, Cell);
			if (src.Right > tex.Width || src.Bottom > tex.Height) {
				return false;                                            // a missing sheet (the fallback texture): only the dust and light
			}
			Vector2 at = Projectile.Center - Main.screenPosition - new Vector2(Cell * 0.5f);
			at = new Vector2(MathF.Round(at.X / 2f) * 2f, MathF.Round(at.Y / 2f) * 2f);
			float fade = Age >= OldLife - 4 ? (OldLife - Age) / 4f : 1f;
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
		public const int Life = 240, PolymorphTicks = 150;
		public const float StartSpeed = 3.5f, Accel = 0.18f, MaxSpeed = 13f, Turn = 0.028f;

		public override void SetStaticDefaults() {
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
			if (!Main.dedServ) {
				Lighting.AddLight(Projectile.Center, 0.5f, 0.15f, 0.45f);
				if (Main.rand.NextBool(3)) {
					SporeArt.Spore(Projectile.Center + Main.rand.NextVector2Circular(9f, 9f), -Projectile.velocity * 0.15f, Main.rand.Next(18, 36), Main.rand.NextBool(3) ? new Color(140, 228, 88) : SporeArt.Pink);
				}
			}
		}

		public override void OnHitPlayer(Player target, Player.HurtInfo info) {
			target.AddBuff(ModContent.BuffType<Polymorphed>(), PolymorphTicks);
		}

		public override bool PreDraw(ref Color lightColor) {
			SporeArt.DrawAll(Main.spriteBatch);
			Texture2D tex = TextureAssets.Projectile[Type].Value;
			for (int k = Projectile.oldPos.Length - 1; k > 0; k--) {
				float t = 1f - k / (float)Projectile.oldPos.Length;
				SporeArt.Glow(Main.spriteBatch, Projectile.oldPos[k] + Projectile.Size * 0.5f, 12f + 26f * t, SporeArt.Orchid, 0.42f * t);
			}
			int age = Life - Projectile.timeLeft, cell = MushroomArtData.BubbleCell;
			SporeArt.Glow(Main.spriteBatch, Projectile.Center, 60f, SporeArt.Orchid, 0.35f);
			Rectangle src = new(age / 4 % MushroomArtData.Bubbles * (cell + 2), 0, cell, cell);
			Vector2 at = Projectile.Center - Main.screenPosition - new Vector2(cell * 0.5f);
			Main.EntitySpriteDraw(tex, new Vector2(MathF.Round(at.X / 2f) * 2f, MathF.Round(at.Y / 2f) * 2f), src, Color.White, 0f, Vector2.Zero, 1f, SpriteEffects.None);
			return false;
		}
	}

	/// <summary>
	/// The rainbow laser: a line through the spot its target stood on when it was cast (the projectile's position), at the angle in <c>ai[0]</c> (diagonal), across the
	/// screen. For <see cref="Telegraph"/> ticks it only shows where it will burn (harmless; step off it): since 0.82.0 a thin line, and eight strands of the spectrum that
	/// close in on it. Where they meet it burns for <see cref="BeamTicks"/> and hurts whoever is on it (vanilla's line test, <c>Collision.CheckAABBvLineCollision</c>, <see
	/// cref="Width"/> wide); then the strands part again and go out (<see cref="Fade"/> ticks, harmless). Drawn by <see cref="SporeArt"/> (<c>PrismBeams.fxc</c>).
	/// </summary>
	public class RainbowLaser : CogpunkProjectile
	{
		public const int Telegraph = 36, BeamTicks = 12, Fade = 14, Life = Telegraph + BeamTicks + Fade;
		public const float HalfLength = 1500f, Width = 14f;

		public override string Texture => "Cogpunk/Content/Bosses/Fungimancer/Projectiles/RainbowSpore";

		public int Age => Life - Projectile.timeLeft;

		private bool Burning => Age >= Telegraph && Age < Telegraph + BeamTicks;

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

		public void Ends(out Vector2 a, out Vector2 b) {
			Vector2 dir = Projectile.ai[0].ToRotationVector2();
			a = Projectile.Center - dir * HalfLength;
			b = Projectile.Center + dir * HalfLength;
		}

		/// <summary>How it looks now: how near its strands are (0 .. 1), how open the beam is (over 1 as it bursts open), how far it has gone out.</summary>
		public void Look(out float close, out float open, out float gone) {
			int age = Age, burning = age - Telegraph, after = burning - BeamTicks;
			close = MathHelper.Clamp(age / (float)Telegraph, 0f, 1f);
			open = burning < 0 || after >= 0 ? 0f : 1f + 0.55f * Math.Max(0f, 1f - burning / 4f);
			if (after is >= -3 and < 0) {
				open *= 0.7f;                                            // it narrows before it goes
			}
			gone = after < 0 ? 0f : MathHelper.Clamp((after + 1f) / Fade, 0.01f, 1f);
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
				float fade = Burning ? 1f : 1f - (Age - Telegraph - BeamTicks) / (float)Fade;
				LaserShaderSystem.AddBeamLight(Projectile.Center - dir * HalfLength, dir, HalfLength * 2f, new Vector3(0.62f, 0.44f, 0.66f) * fade);
				if (Age == Telegraph || Age == Telegraph + BeamTicks - 2) {     // what it burns out of the air, along the part of it on the screen
					Ends(out Vector2 a, out Vector2 b);
					if (LaserShaderSystem.ClipSegmentToView(a, b, 0f, out Vector2 first, out Vector2 last)) {
						int count = Math.Min(34, (int)(Vector2.Distance(first, last) / 34f));
						for (int k = 0; k < count; k++) {
							SporeArt.Spore(Vector2.Lerp(first, last, Main.rand.NextFloat()), dir * Main.rand.NextFloat(-1.2f, 1.2f) + Main.rand.NextVector2Circular(1.3f, 1.3f), Main.rand.Next(18, 46), Spectrum.At(k));
						}
					}
				}
			}
		}

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			if (!Burning) {
				return false;
			}
			Ends(out Vector2 a, out Vector2 b);
			float point = 0f;
			return Collision.CheckAABBvLineCollision(targetHitbox.TopLeft(), targetHitbox.Size(), a, b, Width, ref point);
		}

		public override bool PreDraw(ref Color lightColor) {
			SporeArt.DrawAll(Main.spriteBatch);
			if (!SporeArt.LasersReady && Age < Telegraph + BeamTicks) {
				DrawPlain();
			}
			return false;
		}

		/// <summary>Without the shader: the dotted line and the bars of colour it was until 0.82.0.</summary>
		private void DrawPlain() {
			Ends(out Vector2 a, out Vector2 b);
			if (!LaserShaderSystem.ClipSegmentToView(a, b, 32f, out Vector2 first, out Vector2 last)) {
				return;
			}
			Vector2 dir = (b - a).SafeNormalize(Vector2.UnitX);
			bool beam = Age >= Telegraph;
			float strength = beam ? 1f - (Age - Telegraph) / (float)BeamTicks * 0.6f : 0.25f + 0.55f * Age / Telegraph;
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
		}
	}

	/// <summary>
	/// The channel's blast: for its few ticks it hits every player within a screen of it (<see cref="HalfWidth"/> x
	/// <see cref="HalfHeight"/>, vanilla's 1920 x 1200 largest view and a little more), Shell-Shocked for <see
	/// cref="StunTicks"/>. Each client near it sees the white flash (<see cref="ScreenFlash"/>) and hears the
	/// ringing over muffled sound (<see cref="SoundMuffle"/>).
	/// <para>0.82.0: as the white fades a toadstool of a cloud stands there, all the rainbow rolling over its cap, and a ring of it runs out over
	/// the screen (<see cref="SporeArt.DrawNova"/>). By then it hurts nobody (<see cref="HurtTicks"/>), and it is drawn behind everybody, so the fight
	/// stays in sight.</para>
	/// </summary>
	public class ChannelBlast : CogpunkProjectile, IBlastProjectile
	{
		public const int HurtTicks = 8, Life = 86, StunTicks = 90;
		public const float CloudSize = 250f;
		public const float HalfWidth = 1000f, HalfHeight = 640f;

		public override string Texture => "Cogpunk/Content/Bosses/Fungimancer/Projectiles/RainbowSpore";

		public override void SetStaticDefaults() {
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = SporeArt.NovaWide / 2;     // seen while its middle is off the screen
		}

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
			Projectile.hide = true;                                      // drawn behind everybody (DrawBehind)
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		private int Age => Life - Projectile.timeLeft;

		public override bool CanHitPlayer(Player target) => Age < HurtTicks;

		public override void AI() {
			Projectile.velocity = Vector2.Zero;
			if (!Main.dedServ) {
				int age = Age;
				float glow = MathF.Exp(-age / 26f);
				Vector3 hue = Vector3.Lerp(Vector3.One, Spectrum.At(age / 9).ToVector3(), MathHelper.Clamp(age / 14f, 0f, 0.7f));
				Lighting.AddLight(Projectile.Center, hue * (1.6f * glow));
				Lighting.AddLight(Projectile.Center - new Vector2(0f, CloudSize * 0.9f * (1f - MathF.Exp(-age / 23f))), hue * (1.3f * glow));
				if (age > 4 && age < 60) {                                 // spores of every colour rain out of its cap
					Vector2 cap = Projectile.Center + new Vector2(Main.rand.NextFloat(-0.75f, 0.75f) * CloudSize, -CloudSize * (0.1f + 0.9f * (1f - MathF.Exp(-age / 23f))));
					SporeArt.Spore(cap, new Vector2(Main.rand.NextFloat(-1.2f, 1.2f), Main.rand.NextFloat(0.6f, 2.4f)), Main.rand.Next(50, 100), Spectrum.At(age));
				}
			}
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
			if (me != null && me.active && Near(me.Center) && CogpunkClientConfig.Instance?.ScreenShake != false) {
				Main.instance.CameraModifiers.Add(new Terraria.Graphics.CameraModifiers.PunchCameraModifier(Projectile.Center, Vector2.UnitY, 11f, 7f, 34, 1600f, "Cogpunk:ChannelBlast"));
			}
			for (int k = 0; k < 60; k++) {
				SporeArt.Spark(Projectile.Center, Main.rand.NextVector2CircularEdge(1f, 1f) * Main.rand.NextFloat(8f, 26f), Main.rand.Next(24, 50), Spectrum.At(k));
			}
		}

		private bool Near(Vector2 p) => Math.Abs(p.X - Projectile.Center.X) <= HalfWidth && Math.Abs(p.Y - Projectile.Center.Y) <= HalfHeight;

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) => Near(targetHitbox.Center.ToVector2());

		public override void OnHitPlayer(Player target, Player.HurtInfo info) {
			target.AddBuff(ModContent.BuffType<ShellShocked>(), StunTicks);
		}

		public override void DrawBehind(int index, List<int> behindNPCsAndTiles, List<int> behindNPCs, List<int> behindProjectiles, List<int> overPlayers, List<int> overWiresUI) {
			behindNPCs.Add(index);
		}

		public override bool PreDraw(ref Color lightColor) {
			SporeArt.DrawNova(Main.spriteBatch, Projectile.Center, Age, Life, CloudSize, Projectile.identity * 0.3819660f % 1f);
			return false;
		}
	}
}
