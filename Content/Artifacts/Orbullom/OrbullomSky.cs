using System;
using Cogpunk.Content.Gems;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.ModLoader;
using A = Cogpunk.Content.Artifacts.Orbullom.OrbullomArtData;

namespace Cogpunk.Content.Artifacts.Orbullom
{
	/// <summary>
	/// Something out of the Orbullom's sky (<see cref="OrbullomChain"/>), its wearer's. Its damage is a share of the weapon's that called it.
	/// <para>It strikes beside the weapon, whatever that is: a piercing shot leaves an enemy ten ticks in which nothing of the same player's strikes it (decompiled <c>Projectile.Damage</c>: <c>npc.immune[owner]</c>, asked of
	/// every projectile, those with an immunity of their own too), long enough for a whole burst to go by; so whoever can be fought is struck all the same, as often as its own cooldown says. And vanilla ends those ten
	/// ticks when such a projectile strikes, which would give whatever is still in the enemy another hit: they are put back.</para>
	/// </summary>
	public abstract class OrbCall : CogpunkProjectile
	{
		private int shared;

		protected Player Owner => Main.player[Projectile.owner];
		protected bool Mine => Projectile.owner == Main.myPlayer;
		protected int Clock => (int)Projectile.localAI[0];

		public override void SetDefaults() {
			Projectile.friendly = true;
			Projectile.DamageType = DamageClass.Magic;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.aiStyle = -1;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;
		}

		public override bool? CanCutTiles() => false;

		public override bool? CanHitNPC(NPC target) => target.CanBeChasedBy(Projectile) ? true : null;

		public sealed override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			shared = target.immune[Projectile.owner];
			Strikes(target, ref modifiers);
		}

		public sealed override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			target.immune[Projectile.owner] = shared;
			if (Mine) {
				Struck(target, hit.HitDirection, damageDone);
			}
		}

		protected virtual void Strikes(NPC target, ref NPC.HitModifiers modifiers) {
		}

		/// <summary>The owner's client.</summary>
		protected virtual void Struck(NPC target, int direction, int done) {
		}

		protected static float Even(float v) => MathF.Round(v * 0.5f) * 2f;

		protected static Vector2 Snapped(Vector2 v) => new(Even(v.X), Even(v.Y));

		protected static bool Within(Vector2 middle, float reach, Rectangle target) => Vector2.DistanceSquared(Vector2.Clamp(middle, target.TopLeft(), target.BottomRight()), middle) <= reach * reach;

		/// <summary>The enemy in <c>ai[0]</c>, while it can be fought.</summary>
		protected NPC Goal {
			get {
				int k = (int)Projectile.ai[0];
				return k >= 0 && k < Main.maxNPCs && OrbullomChain.Foe(Main.npc[k]) ? Main.npc[k] : null;
			}
		}

		protected int Nearest(float reach = 480f) {
			float least = reach * reach;
			int best = -1;
			foreach (NPC npc in Main.ActiveNPCs) {
				float far = Vector2.DistanceSquared(npc.Center, Projectile.Center);
				if (far < least && OrbullomChain.Foe(npc)) {
					(least, best) = (far, npc.whoAmI);
				}
			}
			return best;
		}

		/// <summary>Clients: <paramref name="count"/> sparks off <paramref name="at"/>.</summary>
		protected static void Sparks(Vector2 at, int dust, int count, float speed, float up = 0f, float size = 1f) {
			for (int k = 0; k < count && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(at, 0, 0, dust, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(speed, speed) - new Vector2(0f, up);
					d.noGravity = true;
					d.scale = Main.rand.NextFloat(0.8f, 1.4f) * size;
				}
			}
		}
	}

	/// <summary>
	/// A shooting star: it waits its turn (<c>ai[1]</c> ticks), leaves in an arc and bends to its goal (<c>ai[0]</c>), through walls, and is spent on it. If its goal is gone it takes the nearest other one. <c>ai[2]</c>: its
	/// element (<see cref="OrbElement"/>), which gives it its colour and its debuff. With Wishing Star it goes through any defense.
	/// </summary>
	public sealed class OrbStar : OrbCall
	{
		private const int Free = 8, Life = 170, Trail = 9;
		private const float Slow = 12f, Fast = 21f;

		public override void SetStaticDefaults() {
			ProjectileID.Sets.TrailCacheLength[Type] = Trail;
			ProjectileID.Sets.TrailingMode[Type] = 0;
		}

		public override void SetDefaults() {
			base.SetDefaults();
			Projectile.width = Projectile.height = 18;
			Projectile.penetrate = 1;
			Projectile.timeLeft = Life;
		}

		private int Age => Clock - Math.Clamp((int)Projectile.ai[1], 0, 60);
		private OrbElement Element => (OrbElement)Math.Clamp((int)Projectile.ai[2], 0, OrbElements.Kinds - 1);

		public override bool ShouldUpdatePosition() => Age >= 0;

		public override bool? CanDamage() => Age >= Free ? null : false;

		/// <summary>Nobody but its goal, while that lives (any part of the same body).</summary>
		public override bool? CanHitNPC(NPC target) => Goal is NPC goal && JadeCurseNPC.Root(goal).whoAmI != JadeCurseNPC.Root(target).whoAmI ? false : base.CanHitNPC(target);

		public override void AI() {
			int age = Age;
			Projectile.localAI[0]++;
			if (age < 0) {
				Projectile.Center = Owner.GetModPlayer<OrbullomPlayer>().Globe;
				return;
			}
			if (Goal == null && Mine && age % 6 == 0) {
				Projectile.ai[0] = Nearest();
				Projectile.netUpdate = true;
			}
			if (Goal is NPC goal && age >= Free / 2) {
				float sure = MathHelper.Clamp((age - Free / 2) / 24f, 0f, 1f);
				Vector2 want = (goal.Center - Projectile.Center).SafeNormalize(Vector2.UnitY) * MathHelper.Lerp(Slow, Fast, sure);
				Projectile.velocity = Vector2.Lerp(Projectile.velocity, want, MathHelper.Lerp(0.05f, 0.34f, sure));
			}
			else if (Goal == null) {
				Projectile.velocity *= 0.95f;
				Projectile.timeLeft = Math.Min(Projectile.timeLeft, 24);
			}
			MathSafety.Sanitize(ref Projectile.velocity);
			if (Main.dedServ) {
				return;
			}
			if (age == 0) {
				SoundEngine.PlaySound(SoundID.Item9 with { Pitch = 0.35f + 0.08f * Projectile.ai[1] / 3f, Volume = 0.35f, MaxInstances = 4 }, Projectile.Center);
			}
			Lighting.AddLight(Projectile.Center, OrbElements.Light(Element) * 0.6f);
			if (age % 3 == 0) {
				Sparks(Projectile.Center, OrbElements.Dust(Element), 1, 0.8f);
			}
		}

		protected override void Strikes(NPC target, ref NPC.HitModifiers modifiers) {
			if (OrbullomChain.Has(Owner, OrbullomChain.WishNode)) {
				modifiers.DefenseEffectiveness *= 0f;
			}
		}

		protected override void Struck(NPC target, int direction, int done) {
			OrbElements.Infuse(target, Element, done, direction);
			Owner.GetModPlayer<OrbullomPlayer>().StarStruck(Projectile, target, 1, OrbullomChain.WishChance);
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item27 with { Pitch = 0.6f, Volume = 0.28f, MaxInstances = 4 }, Projectile.Center);
			Sparks(Projectile.Center, OrbElements.Dust(Element), Element >= OrbElement.Celled ? 16 : 8, 3.4f);
		}

		public override bool PreDraw(ref Color lightColor) {
			if (Age < 0) {
				return false;
			}
			OrbElement element = Element;
			float seen = Math.Min(1f, Projectile.timeLeft / 12f);
			for (int k = Projectile.oldPos.Length - 1; k >= 0; k--) {
				if (Projectile.oldPos[k] == Vector2.Zero || k >= Age) {
					continue;
				}
				float p = 1f - (k + 1f) / (Projectile.oldPos.Length + 1f);
				OrbullomArt.Glow(Projectile.oldPos[k] + Projectile.Size * 0.5f - Main.screenPosition, Color.Lerp(OrbElements.Hem(element), OrbElements.Glow(element), p) * (0.75f * p * seen), 8f + 22f * p);
			}
			Vector2 at = Projectile.Center - Main.screenPosition;
			OrbullomArt.Glow(at, OrbElements.Glow(element) * (0.8f * seen), element >= OrbElement.Celled ? 78f : 56f);
			Rectangle source = new((int)element * (A.Star + 2), Clock / 3 % A.StarFrames * (A.Star + 2), A.Star, A.Star);
			Main.EntitySpriteDraw(TextureAssets.Projectile[Type].Value, Snapped(at), source, Color.White * seen, 0f, source.Size() * 0.5f, 1f, SpriteEffects.None);
			return false;
		}
	}

	/// <summary>
	/// Wishing Star: the star that floats where a shooting star has struck ("lasts 5 seconds"). It pops up, drifts a little way towards its wearer and hangs there; close by it comes to their hand. Touched, it is theirs
	/// (<see cref="OrbullomPlayer.Wished"/>). Its wearer's own client says when it is caught.
	/// </summary>
	public sealed class OrbWish : OrbCall
	{
		private const float Reach = 12f, Drawn = 96f;

		public override void SetDefaults() {
			base.SetDefaults();
			Projectile.width = Projectile.height = 24;
			Projectile.timeLeft = OrbullomChain.WishTicks;
			Projectile.netImportant = true;
		}

		public override bool? CanDamage() => false;

		internal static void Drop(Player owner, IEntitySource source, Vector2 at) {
			int type = ModContent.ProjectileType<OrbWish>();
			if (owner.ownedProjectileCounts[type] >= OrbullomChain.MostAfloat || !MathSafety.IsFinite(at)) {
				return;
			}
			Vector2 speed = (owner.Center - at).SafeNormalize(-Vector2.UnitY) * Main.rand.NextFloat(3f, 7f) + new Vector2(Main.rand.NextFloat(-2f, 2f), -Main.rand.NextFloat(3f, 6f));
			SafeSpawn.TryNewProjectile(source, at, speed, type, 0, 0f, out _, owner.whoAmI);
		}

		public override void AI() {
			Player owner = Owner;
			Projectile.localAI[0]++;
			if (!owner.active || owner.dead) {
				Projectile.Kill();
				return;
			}
			Vector2 to = owner.Center - Projectile.Center;
			bool buried = Clock > 20 && Collision.SolidCollision(Projectile.position, Projectile.width, Projectile.height);
			if (Clock > 24 && (buried || to.LengthSquared() < Drawn * Drawn)) {
				Projectile.velocity = Vector2.Lerp(Projectile.velocity, to.SafeNormalize(Vector2.Zero) * (buried ? 5f : 11f), 0.12f);       // out of the wall; or to a hand that is near
			}
			else {
				Projectile.velocity *= 0.93f;
			}
			MathSafety.Sanitize(ref Projectile.velocity);
			if (Mine && Clock > 12) {
				Rectangle hands = owner.Hitbox;
				hands.Inflate((int)Reach, (int)Reach);
				if (hands.Intersects(Projectile.Hitbox)) {
					Projectile.ai[2] = 1f;
					owner.GetModPlayer<OrbullomPlayer>().Wished();
					Projectile.Kill();
					return;
				}
			}
			if (!Main.dedServ) {
				Lighting.AddLight(Projectile.Center, 0.7f, 0.58f, 0.26f);
				if (Clock % 6 == 0 && CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(Projectile.position, 24, 24, DustID.GoldFlame, out Dust d)) {
					d.velocity = new Vector2(Main.rand.NextFloat(-0.3f, 0.3f), -Main.rand.NextFloat(0.4f, 1.2f));
					d.noGravity = true;
				}
			}
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ) {
				return;
			}
			bool caught = Projectile.ai[2] > 0f || timeLeft > 2 && Vector2.DistanceSquared(Owner.Center, Projectile.Center) < 90f * 90f;      // the others hear only that it is gone
			if (caught) {
				SoundEngine.PlaySound(SoundID.Item4 with { Pitch = 0.7f, Volume = 0.45f }, Projectile.Center);
			}
			for (int k = 0; k < (caught ? 16 : 6) && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(Projectile.Center, 0, 0, DustID.GoldFlame, out Dust d)) {
					d.velocity = (MathHelper.TwoPi * k / 16f).ToRotationVector2() * (caught ? 3.4f : 1.4f);
					d.noGravity = true;
					d.scale = 1.2f;
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			float left = MathHelper.Clamp(Projectile.timeLeft / 60f, 0f, 1f), time = Main.GlobalTimeWrappedHourly;
			if (left < 1f && Clock / 4 % 2 == 0) {
				left *= 0.45f;                                              // it goes out
			}
			Vector2 at = Projectile.Center - Main.screenPosition + new Vector2(0f, 2f * MathF.Round(MathF.Sin(time * 3f + Projectile.identity) * 1.5f));
			if (OrbullomArt.Halo is Texture2D halo) {                          // to be found: a thread of light through it
				Main.EntitySpriteDraw(halo, at, null, new Color(230, 180, 70, 0) * (0.30f * left), 0f, halo.Size() * 0.5f, new Vector2(20f, 190f) / halo.Size(), SpriteEffects.None);
			}
			OrbullomArt.Glow(at, new Color(230, 170, 60, 0) * (0.7f * left), 70f + 8f * MathF.Sin(time * 5f));
			Rectangle source = new(0, Clock / 5 % A.WishFrames * (A.Wish + 2), A.Wish, A.Wish);
			Main.EntitySpriteDraw(TextureAssets.Projectile[Type].Value, Snapped(at), source, Color.White * left, 0f, source.Size() * 0.5f, 1f, SpriteEffects.None);
			return false;
		}
	}

	/// <summary>
	/// Second Sun: a whole volley in one star. It gathers over the globe, four elements spinning into it (<c>ai[1]</c>: which, a bit each), goes for its goal (<c>ai[0]</c>) and bursts on it (<c>ai[2]</c>: it has): <see
	/// cref="OrbullomChain.SunTiles"/> tiles round, everybody once, holy, through any defense, and everybody gets all four debuffs. Its owner says when it bursts.
	/// </summary>
	public sealed class OrbSun : OrbCall
	{
		private const int Gathers = 24, Life = 260, TicksPerFrame = 4, BurstTicks = A.BurstFrames * TicksPerFrame, HurtsTo = 6;
		private bool dropped;

		private bool Burst => Projectile.ai[2] > 0f;

		public override void SetStaticDefaults() {
			ProjectileID.Sets.TrailCacheLength[Type] = 12;
			ProjectileID.Sets.TrailingMode[Type] = 0;
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = 700;
			Core.Systems.CogpunkSets.SuctionProof[Type] = true;             // it has come out of a sky of its own
		}

		public override void SetDefaults() {
			base.SetDefaults();
			Projectile.width = Projectile.height = 40;
			Projectile.timeLeft = Life;
			Projectile.DamageType = ModContent.GetInstance<HolyDamageClass>();
		}

		/// <summary>The owner's client.</summary>
		internal static bool Send(Player owner, IEntitySource source, Vector2 at, int goal, int damage) {
			Span<OrbElement> elements = stackalloc OrbElement[OrbullomChain.SunElements];
			elements.Clear();
			OrbElements.Draw(elements);
			int bits = 0;
			foreach (OrbElement e in elements) {
				bits |= 1 << (int)e;
			}
			return SafeSpawn.TryNewProjectile(source, at, new Vector2(owner.direction * 1.2f, -4.6f), ModContent.ProjectileType<OrbSun>(), damage, 5f, out _, owner.whoAmI, goal, bits);
		}

		public override bool? CanDamage() => Burst && Projectile.localAI[1] <= HurtsTo ? null : false;

		public override bool ShouldUpdatePosition() => !Burst;

		public override void AI() {
			int clock = Clock;
			Projectile.localAI[0]++;
			if (Burst) {
				if (Projectile.localAI[1]++ == 0f) {
					Projectile.velocity = Vector2.Zero;
					Projectile.timeLeft = BurstTicks;
					Flash();
				}
				return;
			}
			if (clock < Gathers) {
				Projectile.velocity *= 0.94f;
			}
			else {
				if (Goal == null && Mine && clock % 6 == 0) {
					Projectile.ai[0] = Nearest(800f);
					Projectile.netUpdate = true;
				}
				NPC goal = Goal;
				float sure = MathHelper.Clamp((clock - Gathers) / 26f, 0f, 1f);
				if (goal != null) {
					Vector2 to = goal.Center - Projectile.Center;
					Projectile.velocity = Vector2.Lerp(Projectile.velocity, to.SafeNormalize(Vector2.UnitY) * MathHelper.Lerp(6f, 24f, sure), MathHelper.Lerp(0.06f, 0.30f, sure));
				}
				MathSafety.Sanitize(ref Projectile.velocity);
				Rectangle near = Projectile.Hitbox;
				near.Inflate((int)Math.Abs(Projectile.velocity.X) / 2, (int)Math.Abs(Projectile.velocity.Y) / 2);
				if (Mine && (goal == null ? clock > Gathers + 40 : near.Intersects(goal.Hitbox)) || Projectile.timeLeft < BurstTicks + 2 && Mine) {
					Projectile.ai[2] = 1f;
					Projectile.netUpdate = true;
				}
			}
			if (Main.dedServ) {
				return;
			}
			if (clock == 0) {
				SoundEngine.PlaySound(SoundID.Item29 with { Pitch = 0.2f, Volume = 0.6f, MaxInstances = 2 }, Projectile.Center);
			}
			Lighting.AddLight(Projectile.Center, 1.3f, 0.95f, 0.45f);
			Sparks(Projectile.Center + Main.rand.NextVector2Circular(16f, 16f), DustID.GoldFlame, 1, 1.4f, 0f, 1.3f);
		}

		private void Flash() {
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.15f, Volume = 0.8f, MaxInstances = 2 }, Projectile.Center);
			SoundEngine.PlaySound(SoundID.Item29 with { Pitch = 0.1f, Volume = 0.8f, MaxInstances = 2 }, Projectile.Center);
			for (int e = 1; e < OrbElements.Kinds; e++) {
				if (((int)Projectile.ai[1] >> e & 1) != 0) {
					Sparks(Projectile.Center, OrbElements.Dust((OrbElement)e), 14, 9f, 1f, 1.3f);
				}
			}
			if (Mine && (CogpunkClientConfig.Instance?.ScreenShake ?? true)) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(Projectile.Center, Vector2.UnitY, 6f, 7f, 16, 1200f, "Cogpunk:OrbSun"));
			}
		}

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) => Within(Projectile.Center, OrbullomChain.SunTiles * 16f, targetHitbox);

		protected override void Strikes(NPC target, ref NPC.HitModifiers modifiers) {
			modifiers.DefenseEffectiveness *= 0f;
			modifiers.HitDirectionOverride = target.Center.X < Projectile.Center.X ? -1 : 1;
		}

		protected override void Struck(NPC target, int direction, int done) {
			for (int e = 1; e < OrbElements.Kinds; e++) {
				if (((int)Projectile.ai[1] >> e & 1) != 0) {
					OrbElements.Infuse(target, (OrbElement)e, done, direction);
				}
			}
			Owner.GetModPlayer<OrbullomPlayer>().StarStruck(Projectile, target, OrbullomChain.MostStars, dropped ? 0 : OrbullomChain.SunWishChance);       // four stars in one; its chance is asked once
			dropped = true;
		}

		public override bool PreDraw(ref Color lightColor) {
			Vector2 at = Projectile.Center - Main.screenPosition;
			if (Burst) {
				int since = Math.Max(0, (int)Projectile.localAI[1] - 1), frame = Math.Min(since / TicksPerFrame, A.BurstFrames - 1);
				OrbullomArt.Glow(at, new Color(230, 130, 30, 0) * (0.8f * (1f - since / (float)BurstTicks)), 440f);
				if (OrbullomArt.Burst is Texture2D sheet) {
					Rectangle cell = new(frame / A.BurstRows * (A.Burst + 2), frame % A.BurstRows * (A.Burst + 2), A.Burst, A.Burst);
					Main.EntitySpriteDraw(sheet, Snapped(at) - new Vector2(A.Burst * 0.5f), cell, Color.White, 0f, Vector2.Zero, 1f, SpriteEffects.None);
				}
				return false;
			}
			int clock = Clock;
			float grown = MathHelper.Clamp(clock / (float)Gathers, 0f, 1f);
			for (int k = Projectile.oldPos.Length - 1; k >= 0 && clock > Gathers; k--) {
				if (Projectile.oldPos[k] != Vector2.Zero) {
					float p = 1f - (k + 1f) / (Projectile.oldPos.Length + 1f);
					OrbullomArt.Glow(Projectile.oldPos[k] + Projectile.Size * 0.5f - Main.screenPosition, Color.Lerp(new Color(200, 50, 10, 0), new Color(240, 160, 50, 0), p) * (0.7f * p), 26f + 70f * p);
				}
			}
			OrbullomArt.Glow(at, new Color(230, 130, 30, 0) * (0.9f * grown), 70f + 110f * grown);
			if (grown > 0.35f) {
				Rectangle source = new(0, clock / 4 % A.SunFrames * (A.Sun + 2), A.Sun, A.Sun);
				Main.EntitySpriteDraw(TextureAssets.Projectile[Type].Value, Snapped(at), source, Color.White * MathHelper.Clamp((grown - 0.35f) * 3f, 0f, 1f), 0f, source.Size() * 0.5f, 1f, SpriteEffects.None);
			}
			int n = 0;
			Texture2D stars = TextureAssets.Projectile[ModContent.ProjectileType<OrbStar>()].Value;
			for (int e = 1; e < OrbElements.Kinds; e++) {                       // its four elements round it: they fall in as it gathers, and stay close
				if (((int)Projectile.ai[1] >> e & 1) == 0) {
					continue;
				}
				float turn = clock * 0.13f + n++ * MathHelper.PiOver2, far = MathHelper.Lerp(64f, 34f, grown);
				Vector2 mote = at + new Vector2(MathF.Cos(turn), MathF.Sin(turn) * 0.8f) * far;
				OrbullomArt.Glow(mote, OrbElements.Glow((OrbElement)e) * 0.9f, 40f);
				Rectangle cell = new(e * (A.Star + 2), clock / 3 % A.StarFrames * (A.Star + 2), A.Star, A.Star);
				Main.EntitySpriteDraw(stars, Snapped(mote), cell, Color.White, 0f, cell.Size() * 0.5f, 1f, SpriteEffects.None);
			}
			return false;
		}
	}
}
