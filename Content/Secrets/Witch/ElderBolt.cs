using System;
using Cogpunk.Core.Combat;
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

namespace Cogpunk.Content.Secrets.Witch
{
	/// <summary>
	/// The <see cref="ElderWand"/>'s spell: a jolt of white and silver light, <see cref="StepLength"/> px a step and two steps a tick, that
	/// jumps from side to side of the line it was aimed along (<see cref="Offset"/>) and strikes one enemy, or a block, hard.
	/// <para><b>The path</b> is worked out alike on every side from what is synced: the aim (ai[0]), a seed its owner rolled (ai[1]) and its
	/// age in steps (ai[2]). It strays at most <see cref="Sway"/> + <see cref="Wander"/> px a side and crosses the line every few steps, so
	/// what stands on the line is struck. Only a block on the line stops it: along a floor, a wall or a ceiling its jumps shrink to what
	/// fits (<see cref="Fit"/>), or half the shots along flat ground would end in it.</para>
	/// <para><b>Landed</b> (ai[2] below 0: its owner sends it when it strikes an enemy; a block, or <see cref="LifeSteps"/> steps with
	/// nothing in its way, end it on every side): it can't hurt anything any more, stays there for <see cref="TrailSteps"/> steps while
	/// the stream behind it runs out (into a burst where it struck), and is gone.</para>
	/// <para><b>Drawn</b> from the steps it took (vanilla's <c>oldPos</c>, one a step): round stamps laid along them in three passes (a
	/// dark silver edge, silver, a white heart) that thin out down the trail, a second strand that twists round it, little arcs at the
	/// corners it turned, its light and its crackling head. All on the art's 2 px grid; nothing is allocated.</para>
	/// </summary>
	public class ElderBolt : CogpunkProjectile
	{
		public const float StepLength = 11f;
		public const int LifeSteps = 120;                              // 60 ticks, 1320 px
		public const int Seeds = 30000;
		// the jumps: a sharp corner every two or three steps (KnotEvery on average), up to Sway px off the line, and a slow drift under them
		public const float KnotEvery = 2.5f, Sway = 21f, Wander = 7f;
		public const int EaseSteps = 6, WanderSteps = 46;
		public const float LineHalf = 4f;                              // half the line's width, for blocks
		public const int TrailSteps = 24;
		// drawing
		public const int HeadCell = 38, HeadFrames = 6, HeadTicks = 2, StampCell = 20, StampRows = 6, ArcCell = 26, ArcHeadings = 8;
		public const int ArcSteps = 12, ArcBright = 7;
		public const float TwistWidth = 12f, TwistTurn = 0.95f, StrandEnd = 0.8f, StrandThin = 0.45f;
		public const float Struck = -1f, Spent = -2f;                  // ai[2] once it has landed

		/// <summary>Art px across of each stamp, by tone (edge, silver, white) and row, and how far down the trail (0 to 1) a row reaches.</summary>
		private static readonly byte[] StampSizes = { 7, 6, 5, 4, 3, 2, 5, 4, 3, 2, 1, 0, 3, 2, 1, 0, 0, 0 };
		private static readonly float[] RowEnds = { 0.10f, 0.34f, 0.58f, 0.76f, 0.90f, 2f };

		private static readonly SoundStyle Crack = SoundID.Item94 with { Pitch = 0.25f, PitchVariance = 0.15f, Volume = 0.7f, MaxInstances = 4 };

		private static Asset<Texture2D> stream, arcs, glow;

		private float Aim => Projectile.ai[0];
		private int Seed => (int)Projectile.ai[1];
		private ref float Age => ref Projectile.ai[2];
		private bool Landed => Age < 0f;

		// every side for itself: the last age in flight, the steps since it landed, how far off its line it is (px)
		private ref float FlownSteps => ref Projectile.localAI[0];
		private ref float RestSteps => ref Projectile.localAI[1];
		private ref float Astray => ref Projectile.localAI[2];

		public override void SetStaticDefaults() {
			Main.projFrames[Type] = HeadFrames;
			ProjectileID.Sets.TrailCacheLength[Type] = TrailSteps + 1;
			ProjectileID.Sets.TrailingMode[Type] = 0;                  // every step (decompiled Projectile.Update: extra updates too)
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = 480;        // the stream shows after the head left the screen
			stream = DepthLayers.RequestOptional(Texture + "Stream");
			arcs = DepthLayers.RequestOptional(Texture + "Arc");
			glow = DepthLayers.RequestOptional(Texture + "_Glow");
		}

		public override void Unload() {
			stream = arcs = glow = null;
		}

		public override void SetDefaults() {
			Projectile.width = 16;
			Projectile.height = 16;
			Projectile.friendly = true;
			Projectile.DamageType = DamageClass.Magic;
			Projectile.penetrate = -1;                                 // one enemy: it lands on the first (CanHitNPC)
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;
			Projectile.tileCollide = false;                            // its line does it: Blocked
			Projectile.ignoreWater = true;
			Projectile.extraUpdates = 1;
			Projectile.timeLeft = LifeSteps + TrailSteps + 10;         // Rest ends it
			Projectile.aiStyle = -1;
		}

		// ---- the path -----------------------------------------------------------------------------------------------------------

		/// <summary>A number from 0 to 1 for <paramref name="k"/> of <paramref name="seed"/>, the same on every side.</summary>
		private static float Hash(int seed, int k) {
			unchecked {
				uint h = (uint)seed * 374761393u + (uint)k * 668265263u;
				h = (h ^ (h >> 13)) * 1274126177u;
				return ((h ^ (h >> 16)) & 0xFFFF) / 65536f;
			}
		}

		/// <summary>The step of corner <paramref name="k"/>: two or three after the last one, and always a whole step, so the stream (drawn
		/// from step to step) turns sharply there.</summary>
		private static int KnotAge(int seed, int k) => k <= 0 ? 0 : 2 * k + (int)(k * 0.5f + Hash(seed, k + 500) * 0.999f);

		/// <summary>How far off the line corner <paramref name="k"/> is: mostly from side to side, now and then short of it.</summary>
		private static float Knot(int seed, int k) {
			if (k <= 0) {
				return 0f;
			}
			float side = (k % 2 == 0 ? 1f : -1f) * (Hash(seed, 97) < 0.5f ? 1f : -1f);
			float reach = 0.35f + 0.65f * Hash(seed, k);
			if (Hash(seed, k + 1000) < 0.2f) {
				reach *= -0.3f;
			}
			return side * reach * Sway * Math.Min(1f, k * KnotEvery / EaseSteps);
		}

		/// <summary>Its distance from the line it was aimed along, px, <paramref name="age"/> steps into its flight.</summary>
		public static float Offset(int seed, float age) {
			if (age <= 0f) {
				return 0f;
			}
			int k = Math.Max(0, (int)(age / KnotEvery) - 1);
			for (int guard = 0; guard < 3 && KnotAge(seed, k + 1) <= age; guard++) {
				k++;
			}
			int from = KnotAge(seed, k), to = KnotAge(seed, k + 1);
			float along = MathHelper.Clamp((age - from) / Math.Max(1, to - from), 0f, 1f);
			float phase = MathHelper.TwoPi * Hash(seed, 7);
			float drift = Wander * (MathF.Sin(MathHelper.TwoPi * age / WanderSteps + phase) - MathF.Sin(phase)) * Math.Min(1f, age / 12f);
			return MathHelper.Lerp(Knot(seed, k), Knot(seed, k + 1), along) + drift;
		}

		public override void AI() {
			if (!float.IsFinite(Aim) || !float.IsFinite(Age)) {
				Projectile.Kill();
				return;
			}
			if (Age >= LifeSteps) {
				Land(Spent);
			}
			if (Landed) {
				Rest();
				return;
			}
			if (Age == 0f && !Main.dedServ && Projectile.owner >= 0 && Projectile.owner < Main.maxPlayers) {
				FrameBurst.TryPlay<ElderFlash>(Projectile.Center, Main.player[Projectile.owner]);
			}
			Vector2 ahead = Aim.ToRotationVector2(), aside = new(-ahead.Y, ahead.X);
			Vector2 line = Projectile.Center - aside * Astray, next = line + ahead * StepLength;
			bool blocked = Blocked(next);
			Astray = blocked ? 0f : Fit(next, aside, Offset(Seed, Age + 1f));
			Projectile.velocity = (blocked ? line : next + aside * Astray) - Projectile.Center;
			MathSafety.Sanitize(ref Projectile.velocity, ahead * StepLength);
			Age++;
			FlownSteps = Age;
			if (blocked) {
				Land(Struck);                                          // against the block, on every side
			}
			if (Main.dedServ) {
				return;
			}
			Lighting.AddLight(Projectile.Center, 0.85f, 0.9f, 1.05f);
			if (Main.rand.NextBool(3) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.SilverFlame, out Dust spark)) {
				spark.noGravity = true;
				spark.velocity = Projectile.velocity * 0.08f + Main.rand.NextVector2Circular(1.6f, 1.6f);
				spark.scale = Main.rand.NextFloat(0.8f, 1.3f);
			}
		}

		/// <summary>True if a solid block (platforms let it through) is on its line at <paramref name="at"/>.</summary>
		private static bool Blocked(Vector2 at) => Collision.SolidCollision(at - new Vector2(LineHalf), (int)(LineHalf * 2f), (int)(LineHalf * 2f));

		/// <summary>How far it can jump off its line here without going into a block, or over a thin one: all of <paramref name="want"/>, half
		/// of it, or not at all.</summary>
		private static float Fit(Vector2 line, Vector2 aside, float want) {
			if (Blocked(line + aside * (want * 0.5f))) {
				return 0f;
			}
			return Blocked(line + aside * want) ? want * 0.5f : want;
		}

		/// <summary>It has landed: it holds still while the stream runs out.</summary>
		private void Rest() {
			if (RestSteps == 0f) {
				Projectile.timeLeft = TrailSteps + 1;
				if (Age == Struck) {
					Strike();
				}
			}
			RestSteps++;
			Projectile.velocity = Vector2.Zero;
		}

		private void Land(float how) {
			if (!Landed) {
				Age = how;
				Projectile.netUpdate = true;                           // sent by its owner only
			}
		}

		public override bool? CanDamage() => Landed ? false : null;

		/// <summary>The whole step strikes, not only where it ends (up to 30 px from the last): it jumps past nothing on its way (it has
		/// just moved by its velocity, decompiled <c>Projectile.Update</c>).</summary>
		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			Vector2 center = Projectile.Center;
			return SwingPose.CapsuleHitsRect(center - Projectile.velocity, center, Projectile.width * 0.5f, targetHitbox);
		}

		/// <summary>Asked for each enemy it touches in a step: only the first is struck.</summary>
		public override bool? CanHitNPC(NPC target) => Landed ? false : null;

		public override bool CanHitPvp(Player target) => !Landed;

		public override bool? CanCutTiles() => Landed ? false : null;

		/// <summary>Knocked along the aim, not along the sideways jump it struck in.</summary>
		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			float ahead = MathF.Cos(Aim);
			modifiers.HitDirectionOverride = MathF.Abs(ahead) > 0.15f ? Math.Sign(ahead) : target.Center.X >= Main.player[Projectile.owner].Center.X ? 1 : -1;
		}

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			Land(Struck);
		}

		public override void OnHitPlayer(Player target, Player.HurtInfo info) {
			Land(Struck);
		}

		/// <summary>Clients: where it struck.</summary>
		private void Strike() {
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(Crack, Projectile.Center);
			FrameBurst.TryPlay<ElderBurst>(Projectile.Center);
			for (int k = 0; k < 16; k++) {
				if (k >= 6 && !CogpunkClientConfig.RollEffect()) {
					continue;
				}
				if (SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, k % 4 == 0 ? DustID.GemDiamond : DustID.SilverFlame, out Dust d)) {
					d.noGravity = true;
					d.velocity = Main.rand.NextVector2Circular(6.5f, 6.5f) - Aim.ToRotationVector2() * 1.5f;
					d.scale = Main.rand.NextFloat(1f, 1.6f);
				}
			}
		}

		// ---- drawing ------------------------------------------------------------------------------------------------------------

		public override bool PreDraw(ref Color lightColor) {
			if (stream?.IsLoaded != true || arcs?.IsLoaded != true || glow?.IsLoaded != true) {
				return false;
			}
			Vector2 head = Projectile.Center - Main.screenPosition;
			if (!Landed) {
				Texture2D light = glow.Value;                          // opaque on black, added to what is behind it (alpha 0)
				Main.EntitySpriteDraw(light, head - light.Size() * 0.5f, null, new Color(205, 205, 205, 0), 0f, Vector2.Zero, 1f, SpriteEffects.None);
			}
			Arcs(arcs.Value);
			Texture2D stamps = stream.Value;
			Lay(stamps, 0, true);
			Lay(stamps, 1, true);
			Lay(stamps, 0, false);
			Lay(stamps, 1, false);
			Lay(stamps, 2, false);
			if (!Landed) {
				Rectangle source = new(0, (int)Main.GameUpdateCount / HeadTicks % HeadFrames * (HeadCell + 2), HeadCell, HeadCell);
				Main.EntitySpriteDraw(TextureAssets.Projectile[Type].Value, Snapped(head - new Vector2(HeadCell * 0.5f)), source, Color.White, 0f, Vector2.Zero, 1f,
					SpriteEffects.None);
			}
			return false;
		}

		private static Vector2 Snapped(Vector2 at) => new(DepthLayers.Snap(at.X), DepthLayers.Snap(at.Y));

		/// <summary>The age it had at place <paramref name="i"/> of the trail (0: now, or where it landed).</summary>
		private float AgeAt(int i) => FlownSteps - Math.Max(0, i - (int)RestSteps);

		/// <summary>Place <paramref name="i"/> of the trail in the world, or of the strand that twists round it; false past its end.</summary>
		private bool TryPlace(int i, bool strand, out Vector2 place) {
			place = default;
			if (i >= Projectile.oldPos.Length || Projectile.oldPos[i] == Vector2.Zero) {
				return false;
			}
			place = Projectile.oldPos[i] + Projectile.Size * 0.5f;
			if (strand) {
				float age = AgeAt(i);
				float off = TwistWidth * MathF.Sin(age * TwistTurn + MathHelper.TwoPi * Hash(Seed, 11)) * MathHelper.Clamp(age / 8f, 0f, 1f);
				place += new Vector2(-MathF.Sin(Aim), MathF.Cos(Aim)) * off;
			}
			return true;
		}

		/// <summary>One pass of stamps down the trail (or the strand), in one tone. A stamp every 0.4 of its width: at most about 90 a pass.</summary>
		private void Lay(Texture2D sheet, int tone, bool strand) {
			if (!TryPlace(0, strand, out Vector2 a)) {
				return;
			}
			float gone = 0f;                                           // px into this stretch where the next stamp goes
			for (int i = 0; i < TrailSteps; i++) {
				if (!TryPlace(i + 1, strand, out Vector2 b)) {
					return;
				}
				float length = Vector2.Distance(a, b);
				if (length > 0.01f) {
					for (int guard = 0; gone < length && guard < 32; guard++) {
						float t = (i + gone / length) / TrailSteps;
						int row = 0;
						if (strand) {
							if (t >= (tone == 0 ? StrandEnd : StrandThin)) {
								return;
							}
							row = t < StrandThin ? 3 : 5;
						}
						else {
							while (row < StampRows - 1 && t >= RowEnds[row]) {
								row++;
							}
						}
						int size = StampSizes[tone * StampRows + row];
						if (size == 0) {
							return;
						}
						// it crackles: some of its joints swell by a size
						int shown = !strand && row > 0 && Hash(Seed, (int)AgeAt(i) * 13 + 77) < 0.3f ? row - 1 : row;
						Vector2 at = Vector2.Lerp(a, b, gone / length) - Main.screenPosition - new Vector2(StampCell * 0.5f);
						Main.EntitySpriteDraw(sheet, Snapped(at), new Rectangle(tone * (StampCell + 2), shown * (StampCell + 2), StampCell, StampCell), Color.White, 0f,
							Vector2.Zero, 1f, SpriteEffects.None);
						gone += size == 1 ? 2f : Math.Max(4f, size * 0.8f);
					}
					gone -= length;
				}
				a = b;
			}
		}

		/// <summary>Little arcs that jump off the corners it turned in its last <see cref="ArcSteps"/> steps, on the outside of the turn.</summary>
		private void Arcs(Texture2D sheet) {
			float now = FlownSteps + RestSteps;
			int last = (int)(FlownSteps / KnotEvery) + 1;
			for (int k = Math.Max(1, last - (int)(ArcSteps / KnotEvery) - 2); k <= last; k++) {
				int turned = KnotAge(Seed, k);
				float old = now - turned;
				if (turned > FlownSteps || old < 1f || old >= ArcSteps || Hash(Seed, k + 300) < 0.12f || !TryPlace((int)MathF.Round(old), false, out Vector2 place)) {
					continue;
				}
				float side = Knot(Seed, k) > 0f ? 1f : -1f;
				float way = Aim + MathHelper.PiOver2 * side + (Hash(Seed, k + 200) - 0.5f) * 1.4f - side * 0.5f;
				int heading = (int)MathF.Round((way - 0.2f) / MathHelper.TwoPi * ArcHeadings) % ArcHeadings;
				if (heading < 0) {
					heading += ArcHeadings;
				}
				Vector2 at = place + (heading * MathHelper.TwoPi / ArcHeadings + 0.2f).ToRotationVector2() * (ArcCell * 0.5f) - Main.screenPosition - new Vector2(ArcCell * 0.5f);
				Main.EntitySpriteDraw(sheet, Snapped(at), new Rectangle(heading * (ArcCell + 2), old < ArcBright ? 0 : ArcCell + 2, ArcCell, ArcCell), Color.White, 0f,
					Vector2.Zero, 1f, SpriteEffects.None);
			}
		}
	}

	/// <summary>The flash at the wand's tip as it casts.</summary>
	public class ElderFlash : FrameBurst
	{
		protected override int Cell => 50;
		protected override int Frames => 5;
		protected override int TicksPerFrame => 2;
		protected override Vector3 Light => new(1f, 1.05f, 1.2f);
	}

	/// <summary>Where an <see cref="ElderBolt"/> struck.</summary>
	public class ElderBurst : FrameBurst
	{
		protected override int Cell => 102;
		protected override int Frames => 8;
		protected override int TicksPerFrame => 3;
		protected override Vector3 Light => new(1.1f, 1.15f, 1.3f);
	}
}
