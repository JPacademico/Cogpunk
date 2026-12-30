using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// A cactus needle that sticks in what it hits: the Cak-ti's own rules, shared since 0.65.0 with the Mechactus Core's miniguns
	/// (user, 2026-12-23: "they should stick like cak-ti"), so both behave the same by construction.
	/// <para>It flies straight (<see cref="Flying"/>), embeds in the enemy it hits (<see cref="Stuck"/>: it rides that enemy for as
	/// long as it lives) and, once <see cref="NeedlesToBurst"/> of one owner's needles are in the same enemy (a worm's segments
	/// count as one), every one of them is thrown outward (<see cref="Flung"/>) while the enemy takes the burst: <see
	/// cref="NeedleDamage"/> times <see cref="BurstMultiplier"/>. A host that dies throws its needles too. A thrown needle hits
	/// once and never sticks again, so a burst can't feed another (D0).</para>
	/// <para>The owner decides every change of state and syncs it (D2): <c>ai[0]</c> the state, <c>ai[1]</c> the enemy it is in
	/// (negative while flying: the enemy a piercing continuation ignores), <c>ai[2]</c> the drawn heading.</para>
	/// </summary>
	public abstract class StickingNeedle : CogpunkProjectile
	{
		public const float Flying = 0f, Stuck = 1f, Flung = 2f;
		public const int StuckRefreshTicks = 3600;           // refreshed every tick while the host lives (it never falls out)
		public const float FlingSpeed = 9.5f;
		public const int FlingTicks = 50;
		public const float Embed = 0.7f;
		public const int Headings = 16, Cell = 18, Gap = 2;

		protected ref float State => ref Projectile.ai[0];
		protected ref float Victim => ref Projectile.ai[1];
		protected ref float Heading => ref Projectile.ai[2];
		private ref float VictimType => ref Projectile.localAI[0];
		private bool flungPierced;

		/// <summary>Owner: the damage a burst multiplies.</summary>
		protected int NeedleDamage = 1;

		/// <summary>Owner: how many of their needles in one enemy make it burst.</summary>
		protected abstract int NeedlesToBurst { get; }

		/// <summary>Owner: the burst's hit on the host, as a multiple of <see cref="NeedleDamage"/>.</summary>
		protected abstract double BurstMultiplier { get; }

		/// <summary>Extra updates a tick in straight flight.</summary>
		protected virtual int FlightUpdates => 1;

		/// <summary>Owner: the needle goes on through its first enemy (a second one flies on), and a thrown one through its first.</summary>
		protected virtual bool PiercesOnce => false;

		/// <summary>False: a stuck needle works loose when its time runs out instead of staying for as long as the host lives.</summary>
		protected virtual bool HoldsOn => true;

		/// <summary>Whether a thrown needle breaks on tiles.</summary>
		protected virtual bool FlungHitsTiles => true;

		/// <summary>How long a thrown needle flies.</summary>
		protected virtual int ThrownTicks => FlingTicks;

		/// <summary>Owner, after <paramref name="host"/> burst.</summary>
		protected virtual void OnBurst(NPC host) {
		}

		/// <summary>Owner, as this needle is thrown out of <paramref name="host"/> (an index, or -1).</summary>
		protected virtual void OnFlung(int host) {
		}

		/// <summary>Every side, each tick of a thrown needle's flight.</summary>
		protected virtual void FlungAI() {
		}

		/// <summary>Owner: a thrown needle went through its first enemy.</summary>
		protected virtual void OnFlungPierce() {
		}

		public override bool ShouldUpdatePosition() => State != Stuck;

		public override void AI() {
			Projectile.extraUpdates = State == Flying ? FlightUpdates : 0;
			Projectile.tileCollide = State == Flying || (State == Flung && FlungHitsTiles);
			if (State == Stuck) {
				Ride();
				return;
			}
			if (State == Flung) {
				// timeLeft isn't synced: the sides told of the throw still hold the stuck needle's.
				Projectile.timeLeft = Math.Min(Projectile.timeLeft, ThrownTicks);
				FlungAI();
			}
			Heading = HeadingSprite.RowOf(Projectile.velocity, Headings);
		}

		private void Ride() {
			int v = (int)Victim;
			NPC npc = v >= 0 && v < Main.maxNPCs ? Main.npc[v] : null;
			bool sameNpc = npc != null && (VictimType == 0f || npc.type == (int)VictimType);
			if (!sameNpc || !npc.active || npc.life <= 0) {
				// Quietly clean up if the NPC merely despawned far off-screen with positive life; burst on kill!
				if (npc != null && sameNpc && !npc.active && npc.life > 0) {
					Projectile.Kill();
					return;
				}
				if (Projectile.owner == Main.myPlayer) {
					Fling(v);
				}
				return;
			}
			if (HoldsOn) {
				Projectile.timeLeft = StuckRefreshTicks;
			}
			Projectile.Center = npc.Center + Projectile.velocity;
			Projectile.gfxOffY = npc.gfxOffY;
		}

		private void Fling(int hostWhoAmI, float? customAngle = null) {
			State = Flung;
			float a = customAngle ?? Main.rand.NextFloat(MathHelper.TwoPi);
			Projectile.velocity = new Vector2(MathF.Cos(a), MathF.Sin(a)) * FlingSpeed;
			Projectile.timeLeft = ThrownTicks;
			Array.Clear(Projectile.localNPCImmunity);
			bool known = hostWhoAmI >= 0 && hostWhoAmI < Projectile.localNPCImmunity.Length;
			if (known) {
				Projectile.localNPCImmunity[hostWhoAmI] = -1; // burst outward cleanly without dying inside a living host's hitbox
			}
			OnFlung(known ? hostWhoAmI : -1);
			Projectile.tileCollide = FlungHitsTiles;
			Projectile.netUpdate = true;
		}

		public override bool? CanHitNPC(NPC target) => State == Stuck
			|| (State == Flying && Victim < 0 && RootEnemyIndex(target.whoAmI) == -(int)Victim - 1) ? false : null;

		public override bool? CanDamage() => State == Stuck ? false : null;

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			if (Projectile.owner != Main.myPlayer || (uint)Projectile.owner >= Main.maxPlayers) {
				return;
			}
			bool extraPierce = PiercesOnce;
			if (State == Flung) {
				if (extraPierce && !flungPierced) {
					flungPierced = true;
					OnFlungPierce();
				}
				else {
					Projectile.Kill();
				}
				return;
			}
			if (State != Flying) {
				return;
			}
			int root = RootEnemyIndex(target.whoAmI);
			if (extraPierce && Victim >= 0 && root >= 0
				&& SafeSpawn.TryNewProjectile(Projectile.GetSource_FromThis(), Projectile.Center, Projectile.velocity, Type,
					Projectile.damage, Projectile.knockBack, out Projectile continuation, Projectile.owner, ai1: -root - 1)) {
				// The first needle can still embed even against a lone target. The continuation ignores that enemy
				// and has only the original flight's remaining time.
				continuation.timeLeft = Projectile.timeLeft;
			}
			if (!target.active || target.life <= 0) {
				Projectile.Kill();
				return;
			}

			State = Stuck;
			Victim = target.whoAmI;
			VictimType = target.type;
			Projectile.velocity = (Projectile.Center - target.Center) * Embed;
			Projectile.timeLeft = StuckRefreshTicks;
			Projectile.tileCollide = false;
			Projectile.netUpdate = true;

			BurstIfFull(target, root, hit.HitDirection);
		}

		/// <summary>Owner: this needle has just gone into <paramref name="target"/>; if that makes enough of them, they burst.</summary>
		private void BurstIfFull(NPC target, int root, int hitDirection) {
			int stuckCount = CountStuckOnEnemy(root);
			if (stuckCount < Math.Max(1, NeedlesToBurst)) {
				return;
			}
			double multiplier = BurstMultiplier;
			BurstAllOnEnemy(root, stuckCount, target.Center);
			int burstDamage = (int)Math.Clamp(Math.Round(NeedleDamage * multiplier), 1d, int.MaxValue);
			Main.player[Projectile.owner].ApplyDamageToNPC(target, burstDamage, 0f, hitDirection, false, Projectile.DamageType);
			OnBurst(target);
		}

		/// <summary>Owner: <paramref name="count"/> needles of <paramref name="type"/> go straight into <paramref name="host"/>, as a lash leaves them that is dragged across it (0.97.0, the cactus whips; user: "should stick 2
		/// spikes on the enemy (like the cak-ti spike mechanic) per hit instead of launching spikes"), on the side that faces <paramref name="from"/>. From there on they are as any that flew.</summary>
		public static void Plant(Projectile source, NPC host, int type, int damage, int count, Vector2 from, int hitDirection) {
			if (source.owner != Main.myPlayer || !host.active || host.life <= 0) {
				return;
			}
			Vector2 side = (from - host.Center).SafeNormalize(-Vector2.UnitX * hitDirection);
			StickingNeedle last = null;
			for (int k = 0; k < count; k++) {
				Vector2 out_ = side.RotatedBy(Main.rand.NextFloat(-1.1f, 1.1f)), at = new Vector2(out_.X * host.width, out_.Y * host.height) * (0.5f * Embed);
				if (SafeSpawn.TryNewProjectile(source.GetSource_FromThis(), host.Center + at, at, type, damage, 1f, out Projectile p, source.owner, Stuck, host.whoAmI, HeadingSprite.RowOf(-out_, Headings))
					&& p.ModProjectile is StickingNeedle needle) {
					p.tileCollide = false;
					needle.VictimType = host.type;
					needle.NeedleDamage = damage;
					last = needle;
				}
			}
			last?.BurstIfFull(host, RootEnemyIndex(host.whoAmI), hitDirection);
		}

		/// <summary>The enemy an index belongs to: a worm's segments, their head.</summary>
		protected static int RootEnemyIndex(int who) {
			if (who < 0 || who >= Main.maxNPCs) {
				return -1;
			}
			NPC n = Main.npc[who];
			if (n == null) {
				return -1;
			}
			return n.realLife >= 0 && n.realLife < Main.maxNPCs ? n.realLife : who;
		}

		private int CountStuckOnEnemy(int root) {
			if (root < 0) {
				return 0;
			}
			int count = 0;
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (p.type == Type && p.owner == Projectile.owner && p.ai[0] == Stuck && RootEnemyIndex((int)p.ai[1]) == root) {
					count++;
				}
			}
			return count;
		}

		private void BurstAllOnEnemy(int root, int total, Vector2 burstCenter) {
			int idx = 0;
			float baseAngle = Main.rand.NextFloat(MathHelper.TwoPi);
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (p.type == Type && p.owner == Projectile.owner && p.ai[0] == Stuck && RootEnemyIndex((int)p.ai[1]) == root
					&& p.ModProjectile is StickingNeedle needle) {
					float angle = baseAngle + (idx / (float)Math.Max(1, total)) * MathHelper.TwoPi + Main.rand.NextFloat(-0.22f, 0.22f);
					needle.Fling((int)p.ai[1], angle);
					idx++;
				}
			}
			BurstEffects(burstCenter);
		}

		/// <summary>Clients: the pop of a burst.</summary>
		public static void BurstEffects(Vector2 center) {
			if (Main.dedServ || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item17 with { Pitch = 0.25f, Volume = 0.7f, MaxInstances = 4 }, center);
			for (int i = 0; i < 7; i++) {
				if (SafeSpawn.TryNewDust(center - new Vector2(8f), 16, 16, DustID.JunglePlants, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(3.2f, 3.2f);
					d.scale = 0.85f;
				}
			}
		}

		/// <summary>Clients: two specks of cactus where a needle breaks.</summary>
		public static void BreakDust(Projectile needle) {
			for (int i = 0; i < 2; i++) {
				if (SafeSpawn.TryNewDust(needle.position, needle.width, needle.height, DustID.JunglePlants, out Dust d)) {
					d.velocity *= 0.4f;
					d.scale = 0.7f;
				}
			}
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ || State == Stuck || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Dig with { Pitch = 0.6f, Volume = 0.35f, MaxInstances = 3 }, Projectile.Center);
			BreakDust(Projectile);
		}

		public override bool PreDraw(ref Color lightColor) {
			HeadingSprite.Draw(TextureAssets.Projectile[Type].Value, Projectile.Center - Main.screenPosition + new Vector2(0f, Projectile.gfxOffY),
				Math.Clamp((int)Heading, 0, Headings - 1), Cell, Gap, lightColor);
			return false;
		}
	}
}
