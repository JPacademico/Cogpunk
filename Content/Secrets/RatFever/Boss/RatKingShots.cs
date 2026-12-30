using System;
using System.IO;
using Cogpunk.Content.Secrets.RatFever.Buffs;
using Cogpunk.Content.Secrets.RatFever.Weapons;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;
using R = Cogpunk.Content.Secrets.RatFever.Boss.RatKingRigData;
using W = Cogpunk.Content.Secrets.RatFever.Weapons.TheShitgunRigData;

namespace Cogpunk.Content.Secrets.RatFever.Boss
{
	/// <summary>What the <see cref="RatKing"/>'s shots share: hostile, the bosses' hit slot, the server's; all of them give the plague. 0.83.0 (user: "increase speed of
	/// rat king projectyles a bit"): everything he fires is 15% faster and gets as far as it did, by the same paths (a weight that goes with the speed squared, a turn that goes
	/// with it, a life that much shorter). What he shows before each shot, and for how long, is the same; so is the slice he waits for (the user's 2 seconds).</summary>
	public abstract class RatKingShot : CogpunkProjectile, IRatKingShot
	{
		protected void Defaults(int width, int height, int life, bool tiles) {
			Projectile.width = width;
			Projectile.height = height;
			Projectile.hostile = true;
			Projectile.friendly = false;
			Projectile.penetrate = -1;
			Projectile.tileCollide = tiles;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = life;
			Projectile.aiStyle = -1;
			CooldownSlot = ImmunityCooldownID.Bosses;
		}

		public override void OnHitPlayer(Player target, Player.HurtInfo info) {
			BubonicPlague.Infect(target);
		}
	}

	/// <summary>One dropping out of the king's double barrel: along its lane of the <see cref="LaneVolley"/> (<c>ai[0]</c> the way they fly,
	/// <c>ai[1]</c> the lane, <c>ai[2]</c> how far they take to fan out), straight, until something stops it.</summary>
	public class RatKingDropping : RatKingShot
	{
		public const int LifeTicks = 84;

		public override string Texture => "Cogpunk/Content/Secrets/RatFever/Weapons/RatDropping";

		public override void SetDefaults() => Defaults((int)LaneVolley.ShotSize, (int)LaneVolley.ShotSize, LifeTicks, tiles: true);

		public override void AI() {
			Vector2 v = LaneVolley.VelocityAt(Projectile.ai[0], Projectile.ai[1], Projectile.ai[2], LifeTicks - Projectile.timeLeft);
			if (MathSafety.IsFinite(v)) {
				Projectile.velocity = v;
			}
			if (!Main.dedServ && Main.rand.NextBool(3) && CogpunkClientConfig.RollEffect()) {
				RatDropping.Trail(Projectile);
			}
		}

		public override void OnKill(int timeLeft) => RatDropping.Splat(Projectile);

		public override bool PreDraw(ref Color lightColor) => DrawDropping(Projectile, lightColor);

		internal static bool DrawDropping(Projectile p, Color light) {
			HeadingSprite.Draw(TextureAssets.Projectile[p.type].Value, p.Center - Main.screenPosition, HeadingSprite.RowOf(p.velocity, W.DroppingHeadings), W.DroppingCell, 2,
				Color.Lerp(light, Color.White, 0.45f));
			return false;
		}
	}

	/// <summary>One dropping the ground threw up as the king broke through it: up and over, and down round the hole.</summary>
	public class RatKingClod : RatKingShot
	{
		public const int LifeTicks = 200;
		public const float Weight = 0.344f, MaxFall = 15f;

		public override string Texture => "Cogpunk/Content/Secrets/RatFever/Weapons/RatDropping";

		public override void SetDefaults() => Defaults(12, 12, LifeTicks, tiles: true);

		public override void AI() {
			Projectile.velocity.Y = Math.Min(Projectile.velocity.Y + Weight, MaxFall);
			Projectile.tileCollide = Projectile.velocity.Y > 0f;                 // thrown up through the hole it came out of
			if (!Main.dedServ && Main.rand.NextBool(4) && CogpunkClientConfig.RollEffect()) {
				RatDropping.Trail(Projectile);
			}
		}

		public override void OnKill(int timeLeft) => RatDropping.Splat(Projectile);

		public override bool PreDraw(ref Color lightColor) => RatKingDropping.DrawDropping(Projectile, lightColor);
	}

	/// <summary>A sharp sliver of cheese: straight out of the king's storm (<c>ai[0]</c> 0), or thrown out of a burst wheel and falling a little
	/// (1). Drawn from <see cref="R.WedgeHeadings"/> pre-turned cells, point first, with a short tail of itself.</summary>
	public class RatCheeseWedge : RatKingShot
	{
		public const int LifeTicks = 90;
		public const float StormSpeed = 10.4f, WheelSpeed = 8.5f, Weight = 0.16f, MaxFall = 12.7f;

		public override void SetStaticDefaults() {
			ProjectileID.Sets.TrailCacheLength[Type] = 4;
			ProjectileID.Sets.TrailingMode[Type] = 0;
		}

		public override void SetDefaults() => Defaults(16, 16, LifeTicks, tiles: true);

		public override void AI() {
			if (Projectile.ai[0] > 0f) {
				Projectile.velocity.Y = Math.Min(Projectile.velocity.Y + Weight, MaxFall);
			}
			if (!Main.dedServ) {
				Lighting.AddLight(Projectile.Center, 0.32f, 0.24f, 0.07f);
			}
		}

		public override void OnKill(int timeLeft) => Crumbs(Projectile.position, Projectile.width, Projectile.height, 4, 1.6f);

		/// <summary>Clients: bits of cheese.</summary>
		internal static void Crumbs(Vector2 position, int width, int height, int count, float speed) {
			if (Main.dedServ) {
				return;
			}
			for (int k = 0; k < count && CogpunkClientConfig.RollEffect(); k++) {
				if (SafeSpawn.TryNewDust(position, width, height, DustID.Honey2, out Dust d)) {
					d.velocity = Main.rand.NextVector2Circular(speed, speed);
					d.noGravity = k % 3 == 0;
				}
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D strip = TextureAssets.Projectile[Type].Value;
			int row = HeadingSprite.RowOf(Projectile.velocity, R.WedgeHeadings);
			Color c = Color.Lerp(lightColor, Color.White, 0.6f);
			for (int k = Projectile.oldPos.Length - 1; k > 0; k--) {
				if (Projectile.oldPos[k] != Vector2.Zero) {
					HeadingSprite.Draw(strip, Projectile.oldPos[k] + Projectile.Size * 0.5f - Main.screenPosition, row, R.WedgeCell, 2, c * (0.34f - k * 0.08f));
				}
			}
			HeadingSprite.Draw(strip, Projectile.Center - Main.screenPosition, row, R.WedgeCell, 2, c);
			return false;
		}
	}

	/// <summary>
	/// What the king's two cheeses that can be shot down share: they are NPCs (as vanilla's Detonating Bubbles are), so every weapon, minion
	/// and homing shot can hit them; no loot, no banner, no bestiary page, never an elite (<see cref="NPCID.Sets.ProjectileNPC"/>: vanilla
	/// doesn't scale their life by the world's mode, so <see cref="ScaledLife"/> does), and gone with their king.
	/// </summary>
	public abstract class RatKingCheese : CogpunkNPC
	{
		protected abstract int ExpertLife { get; }
		protected virtual int ContactDamage => 0;

		public override void SetStaticDefaults() {
			NPCID.Sets.ProjectileNPC[Type] = true;
			NPCID.Sets.DontDoHardmodeScaling[Type] = true;
			NPCID.Sets.ImmuneToAllBuffs[Type] = true;
			NPCID.Sets.NPCBestiaryDrawOffset.Add(Type, new NPCID.Sets.NPCBestiaryDrawModifiers() { Hide = true });
		}

		protected void CheeseDefaults(int size) {
			NPC.width = NPC.height = size;
			SetExpertStats(ExpertLife, ContactDamage, 0);
			NPC.lifeMax = ScaledLife();
			NPC.knockBackResist = 0f;
			NPC.noGravity = true;
			NPC.noTileCollide = true;
			NPC.lavaImmune = true;
			NPC.aiStyle = -1;
			NPC.value = 0f;
			NPC.npcSlots = 0f;
			NPC.HitSound = SoundID.NPCHit18 with { Pitch = 0.4f, Volume = 0.7f, MaxInstances = 4 };
			NPC.DeathSound = null;
		}

		private int ScaledLife() => Math.Max(6, (int)Math.Round(ExpertLife * Main.GameModeInfo.EnemyMaxLifeMultiplier * 0.5f));

		public override void ApplyDifficultyAndPlayerScaling(int numPlayers, float balance, float bossAdjustment) {
			NPC.lifeMax = ScaledLife();
			NPC.damage = ExpertStats.Snap(NPC.damage, ContactDamage);
		}

		/// <summary>Server: tougher the more of them are shooting at it, as the king is.</summary>
		public override void OnSpawn(IEntitySource source) {
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				NPC.lifeMax = NPC.life = (int)Math.Round(NPC.lifeMax * RatKing.PlayerFactor(Math.Max(1, NPC.GetActivePlayerCount())));
			}
		}

		public override void SendExtraAI(BinaryWriter writer) {
			writer.Write(NPC.lifeMax);
		}

		public override void ReceiveExtraAI(BinaryReader reader) {
			int most = reader.ReadInt32();
			if (most > 0) {
				NPC.lifeMax = most;
			}
		}

		public override bool CheckActive() => false;                         // they last a few seconds; never gone by distance

		/// <summary>Server: gone without a crumb (its king is, or it was eaten).</summary>
		internal void Vanish() {
			NPC.active = false;
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.SyncNPC, number: NPC.whoAmI);
			}
		}

		public override void HitEffect(NPC.HitInfo hit) {
			if (Main.dedServ) {
				return;
			}
			RatCheeseWedge.Crumbs(NPC.position, NPC.width, NPC.height, NPC.life > 0 ? 4 : 24, NPC.life > 0 ? 2.4f : 5.5f);
			if (NPC.life <= 0) {
				SoundEngine.PlaySound(SoundID.NPCDeath1 with { Pitch = 0.3f, Volume = 0.8f }, NPC.Center);
				SoundEngine.PlaySound(SoundID.Item14 with { Pitch = 0.4f, Volume = 0.6f }, NPC.Center);
			}
		}
	}

	/// <summary>
	/// The slice of the Royal Snack (0.68.0, user: "he should throw a cheese slice on the air and wait for it to fall (2 seconds falling time)
	/// if the players dont destroy the slice before it falls on his mouth he heals for 25% max health"): up out of his paw in <see
	/// cref="RiseTicks"/>, then down into his mouth for <see cref="FallTicks"/>, swaying like a leaf. Shot to crumbs, he goes hungry.
	/// <para><c>ai[0]</c> the king, <c>ai[1]</c> its age, <c>ai[2]</c>/<c>ai[3]</c> his open mouth: every side flies it from those.</para>
	/// </summary>
	public class RatCheeseSlice : RatKingCheese
	{
		public const int Size = 34;
		public const int RiseTicks = 26, FallTicks = 120;                    // the user's 2 seconds
		public const float Height = 15f * 16f, Sway = 26f;

		/// <summary>0.69.0 (user: "in crease cheese slice health to 380"; 340 before). About a second and a third of a mechanical boss's tier
		/// weapon (the Megashark: 285 a second), out of the two and a half it is up there.</summary>
		protected override int ExpertLife => 380;

		private ref float Age => ref NPC.ai[1];
		private Vector2 Mouth => new(NPC.ai[2], NPC.ai[3]);

		public override void SetDefaults() => CheeseDefaults(Size);

		public override bool CanHitPlayer(Player target, ref int cooldownSlot) => false;

		private bool TryKing(out RatKing king) {
			int index = (int)NPC.ai[0];
			king = index >= 0 && index < Main.maxNPCs && Main.npc[index].active ? Main.npc[index].ModNPC as RatKing : null;
			return king != null;
		}

		/// <summary>Where it is at an age, from the paw it left (<see cref="from"/>, noted when it is first seen here).</summary>
		private Vector2 PathAt(float age) {
			Vector2 mouth = Mouth, top = mouth - new Vector2(0f, Height);
			if (age < RiseTicks) {
				float t = age / RiseTicks, ease = 1f - (1f - t) * (1f - t);
				return new Vector2(MathHelper.Lerp(from.X, top.X, t), MathHelper.Lerp(from.Y, top.Y, ease));
			}
			float u = MathHelper.Clamp((age - RiseTicks) / FallTicks, 0f, 1f);
			return new Vector2(mouth.X + MathF.Sin(u * MathHelper.TwoPi * 2f) * Sway * MathF.Sqrt(1f - u), MathHelper.Lerp(top.Y, mouth.Y, u));
		}

		private Vector2 from;

		public override void AI() {
			if (from == Vector2.Zero) {
				from = Age <= 2f ? NPC.Center : Mouth - new Vector2(0f, 30f);
			}
			Age++;
			Vector2 next = PathAt(Age);
			NPC.velocity = MathSafety.IsFinite(next) ? next - NPC.Center : Vector2.Zero;
			if (Main.netMode != NetmodeID.MultiplayerClient) {
				if (!TryKing(out RatKing king) || !king.Snacking) {
					Vanish();
					return;
				}
				if (Age >= RiseTicks + FallTicks) {
					king.SnackOver(eaten: true);
					Vanish();
					return;
				}
			}
			if (Main.dedServ) {
				return;
			}
			Lighting.AddLight(NPC.Center, 0.6f, 0.45f, 0.14f);
			if (Main.rand.NextBool(5) && CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(NPC.position, NPC.width, NPC.height, DustID.GoldCoin, out Dust d)) {
				d.velocity *= 0.2f;
				d.noGravity = true;
			}
		}

		public override void OnKill() {
			if (TryKing(out RatKing king)) {
				king.SnackOver(eaten: false);
			}
		}

		/// <summary>Tumbling slowly, its light pulsing quicker the nearer it is to his mouth.</summary>
		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			float u = MathHelper.Clamp((Age - RiseTicks) / FallTicks, 0f, 1f);
			int row = (int)(Age / (Age < RiseTicks ? 2f : 5f)) % R.WheelTurns;
			float pulse = 0.5f + 0.5f * MathF.Sin(Age * (0.12f + u * 0.32f));
			Color c = Color.Lerp(Color.Lerp(drawColor, Color.White, 0.6f), new Color(255, 150, 90), u * pulse * 0.6f);
			HeadingSprite.Draw(TextureAssets.Npc[Type].Value, NPC.Center - screenPos, row, R.SliceCell, 2, c);
			return false;
		}
	}

	/// <summary>
	/// The flying wheel (0.68.0, user: "he should throw a flying homing cheese well (slower them his other projectiles) that explodes into chese
	/// slices when destroied or on contact"): it comes after its target through everything at <see cref="Speed"/>, turning slowly, and
	/// bursts into <see cref="Wedges"/> slivers on a player, when it is shot down, or when its time is up (it blinks and hisses over its last
	/// <see cref="WarnTicks"/> ticks). <c>ai[1]</c>: its age. Shoot it down from afar.
	/// </summary>
	public class RatCheeseWheel : RatKingCheese
	{
		public const int Size = 36, LifeTicks = 9 * 60, WarnTicks = 40, ArmTicks = 12, Wedges = 10;
		public const float Speed = 5.2f, Turn = 0.052f;

		/// <summary>About a second of a mechanical boss's tier weapon.</summary>
		protected override int ExpertLife => 300;
		protected override int ContactDamage => RatKing.WheelDamage;

		private ref float Age => ref NPC.ai[1];
		private ref float Rolled => ref NPC.localAI[0];
		private int touching;                                                 // server: ticks on a player

		public override void SetDefaults() => CheeseDefaults(Size);

		public override bool CanHitPlayer(Player target, ref int cooldownSlot) {
			cooldownSlot = ImmunityCooldownID.Bosses;
			return Age > ArmTicks;
		}

		public override void OnHitPlayer(Player target, Player.HurtInfo hurtInfo) {
			BubonicPlague.Infect(target);
		}

		public override void AI() {
			Age++;
			bool server = Main.netMode != NetmodeID.MultiplayerClient;
			if (server && (!RatKing.TryGet(out RatKing king) || king.IsDying)) {
				Vanish();
				return;
			}
			if (server && !NPC.HasValidTarget) {
				NPC.TargetClosest(false);
				NPC.netUpdate = true;
			}
			if (NPC.HasValidTarget) {
				Vector2 want = (Main.player[NPC.target].Center - NPC.Center).SafeNormalize(Vector2.Zero) * Speed;
				NPC.velocity += (want - NPC.velocity) * (Age < ArmTicks ? 0.01f : Turn);
			}
			Rolled += NPC.velocity.X * 1.2f + (NPC.velocity.X >= 0f ? 2f : -2f);
			if (server) {
				if (Age % 40f == 0f) {
					NPC.netUpdate = true;
				}
				if (Age >= LifeTicks || Touches()) {
					NPC.StrikeInstantKill();                                      // the clients see it as its last hit
					if (Main.netMode == NetmodeID.Server) {
						NetMessage.SendData(MessageID.SyncNPC, number: NPC.whoAmI);
					}
					return;
				}
			}
			if (Main.dedServ) {
				return;
			}
			Lighting.AddLight(NPC.Center, 0.7f, 0.5f, 0.16f);
			if ((int)Age == LifeTicks - WarnTicks) {
				SoundEngine.PlaySound(SoundID.Item13 with { Pitch = 0.3f, Volume = 0.8f }, NPC.Center);
			}
			if (Main.rand.NextBool(3)) {
				RatCheeseWedge.Crumbs(NPC.position, NPC.width, NPC.height, 1, 0.8f);
			}
		}

		/// <summary>The server's eye: whoever it reaches takes its hit first (the third tick on them), then it goes off.</summary>
		private bool Touches() {
			if (Age <= ArmTicks) {
				return false;
			}
			Rectangle box = NPC.Hitbox;
			foreach (Player player in Main.ActivePlayers) {
				if (!player.dead && !player.ghost && box.Intersects(player.Hitbox)) {
					return ++touching >= 3;
				}
			}
			touching = 0;
			return false;
		}

		/// <summary>Server: slivers all round, the first one's place rolled.</summary>
		public override void OnKill() {
			if (!RatKing.TryGet(out RatKing king) || king.IsDying) {
				return;
			}
			int damage = ExpertStats.HostileProjectile(king.NPC, RatKing.WedgeDamage);
			float turn = Main.rand.NextFloat(MathHelper.TwoPi);
			for (int k = 0; k < Wedges; k++) {
				Vector2 way = (turn + MathHelper.TwoPi * k / Wedges).ToRotationVector2();
				SafeSpawn.TryNewProjectile(NPC.GetSource_Death(), NPC.Center + way * 10f, way * RatCheeseWedge.WheelSpeed, ModContent.ProjectileType<RatCheeseWedge>(), damage, 0f,
					out _, Main.myPlayer, 1f);
			}
		}

		public override bool PreDraw(SpriteBatch spriteBatch, Vector2 screenPos, Color drawColor) {
			int row = ((int)MathF.Round(Rolled / (MathHelper.Pi * R.WheelCell) * R.WheelTurns) % R.WheelTurns + R.WheelTurns) % R.WheelTurns;
			Color c = Color.Lerp(drawColor, Color.White, 0.5f);
			if (Age > LifeTicks - WarnTicks && (int)Age / 4 % 2 == 0) {
				c = new Color(255, 130, 90);                                        // about to go
			}
			HeadingSprite.Draw(TextureAssets.Npc[Type].Value, NPC.Center - screenPos, row, R.WheelCell, 2, c);
			return false;
		}
	}
}
