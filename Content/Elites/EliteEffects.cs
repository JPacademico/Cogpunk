using System;
using Cogpunk.Content.Research;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Elites
{
	internal sealed class EliteEffects : ModSystem
	{
		internal const float AuraRadius = 20f * 16f;
		internal const float AuraRadiusSquared = AuraRadius * AuraRadius;
		internal const float GuardDamageMultiplier = 0.5f;
		internal const float SlowSpeedMultiplier = 0.8f;
		private static readonly NPC[] auraSources = new NPC[Main.maxNPCs];
		private static ulong auraTick = ulong.MaxValue;
		private static int auraCount;

		public override void ClearWorld() {
			Array.Clear(auraSources);
			auraTick = ulong.MaxValue;
			auraCount = 0;
		}

		// Slow aura tests and frequent multi-hit attacks share one list of nearby candidates per update.
		internal static ReadOnlySpan<NPC> AuraSources() {
			if (auraTick != Main.GameUpdateCount) {
				auraTick = Main.GameUpdateCount;
				auraCount = 0;
				foreach (NPC npc in Main.ActiveNPCs) {
					if (npc.life > 0 && EliteNPC.GetTier(npc) != EliteTier.None) {
						auraSources[auraCount++] = npc;
					}
				}
			}
			return auraSources.AsSpan(0, auraCount);
		}

		internal static bool IsAuraSource(NPC npc, Vector2 position, ElitePower power) =>
			npc.active && npc.life > 0 && EliteNPC.HasPower(npc, power)
			&& Vector2.DistanceSquared(npc.Center, position) <= AuraRadiusSquared;
	}

	internal sealed class EliteEffectsNPC : GlobalNPC
	{
		internal const int SparkInterval = 60;
		internal const float SparkContactFraction = 0.4f;
		internal const int RegenerationInterval = 60;
		internal const int RegenerationDivisor = 20;
		internal const int BatInterval = 420;
		internal const int CogInterval = 150;
		private int sparkTicks, regenerationTicks, regenerationRemainder, batTicks, cogTicks, impRetryTicks;
		private int[] impSlots;
		private NPC batSummoner;
		private int batLife;
		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) =>
			lateInstantiation && !entity.friendly && entity.lifeMax > 5 && entity.type != NPCID.TargetDummy;

		public override void OnSpawn(NPC npc, IEntitySource source) {
			if (source is EliteBatSource bat) {
				batSummoner = (NPC)bat.Entity;
				batLife = EliteSummons.BatLifetime;
				npc.value = 0;
			}
		}

		internal static bool IsSummonedBat(NPC npc) =>
			npc.TryGetGlobalNPC(out EliteEffectsNPC effects) && effects.batSummoner != null;

		public override bool PreAI(NPC npc) {
			if (Main.netMode == NetmodeID.MultiplayerClient || batSummoner == null) {
				return true;
			}
			if (--batLife > 0 && batSummoner.active && batSummoner.life > 0 && Main.npc[batSummoner.whoAmI] == batSummoner) {
				return true;
			}
			npc.active = false;
			if (Main.netMode == NetmodeID.Server) {
				NetMessage.SendData(MessageID.SyncNPC, number: npc.whoAmI);
			}
			return false;
		}

		public override bool PreKill(NPC npc) => batSummoner == null;

		public override void PostAI(NPC npc) {
			if (Main.netMode == NetmodeID.MultiplayerClient || !npc.active || npc.life <= 0) {
				return;
			}
			EliteTier tier = EliteNPC.GetTier(npc);
			if (tier == EliteTier.None) {
				return;
			}

			if (EliteNPC.HasPower(npc, ElitePower.Sparks) && IntervalElapsed(ref sparkTicks, SparkInterval)) {
				ShootSpark(npc);
			}
			if (EliteNPC.HasPower(npc, ElitePower.Regeneration) && IntervalElapsed(ref regenerationTicks, RegenerationInterval)) {
				regenerationRemainder = npc.life < npc.lifeMax ? regenerationRemainder + npc.lifeMax : 0;
				EliteNPC.Heal(npc, regenerationRemainder / RegenerationDivisor);
				regenerationRemainder %= RegenerationDivisor;
			}
			if (EliteNPC.HasPower(npc, ElitePower.BatSummons) && IntervalElapsed(ref batTicks, BatInterval)) {
				EliteSummons.SpawnBats(npc, tier);
			}
			if (EliteNPC.HasPower(npc, ElitePower.Imps) && impRetryTicks-- <= 0) {
				impRetryTicks = 59;
				impSlots ??= new int[EliteSummons.MaxImps];
				EliteSummons.EnsureImps(npc, tier, impSlots);
			}
			if (EliteNPC.HasPower(npc, ElitePower.BouncingCogs) && IntervalElapsed(ref cogTicks, CogInterval)) {
				Vector2 velocity = Main.rand.NextVector2CircularEdge(7f, 7f);
				SafeSpawn.TryNewProjectile(npc.GetSource_FromAI(), npc.Center, velocity, ModContent.ProjectileType<EliteBouncingCog>(),
					Math.Max(4, npc.defDamage / 3), 0f, out _);
			}
		}

		private static bool IntervalElapsed(ref int ticks, int interval) {
			if (++ticks < interval) {
				return false;
			}
			ticks = 0;
			return true;
		}

		private static void ShootSpark(NPC npc) {
			Vector2 velocity = Main.rand.NextVector2CircularEdge(5.5f, 5.5f);
			// Hostile projectiles deal twice their damage field. Elite projectile scaling applies after spawn.
			int damage = Math.Max(2, (int)MathF.Round(npc.damage * (SparkContactFraction * 0.5f)));
			SafeSpawn.TryNewProjectile(npc.GetSource_FromAI(), npc.Center, velocity, ModContent.ProjectileType<EliteSpark>(),
				damage, 0f, out _);
		}

		public override void ModifyIncomingHit(NPC npc, ref NPC.HitModifiers modifiers) {
			if (!EliteNPC.IsEligibleEnemy(npc)) {
				return;
			}
			foreach (NPC source in EliteEffects.AuraSources()) {
				if (source != npc && EliteEffects.IsAuraSource(source, npc.Center, ElitePower.GuardAura)) {
					modifiers.FinalDamage *= EliteEffects.GuardDamageMultiplier;
					return;
				}
			}
		}

		public override void OnKill(NPC npc) {
			if (Main.netMode == NetmodeID.MultiplayerClient || batSummoner != null) {
				return;
			}
			EliteTier tier = EliteNPC.GetTier(npc);
			if (tier != EliteTier.None) {
				GrantFirstKill(npc, tier);
			}
			DeathPowers(npc);
		}

		/// <summary>Server: what a death sets off by itself: an elite's blast and its halves, the souls it feeds to the auras near it. A body
		/// whose loot is refused (<c>PreKill</c> false: vanilla then never gets to <see cref="OnKill"/>) calls it from there (0.72.1, the
		/// Mechromancer's raised dead).</summary>
		internal static void DeathPowers(NPC npc) {
			EliteTier tier = EliteNPC.GetTier(npc);
			if (tier != EliteTier.None) {
				if (EliteNPC.HasPower(npc, ElitePower.DeathBlast)) {
					SafeSpawn.TryNewProjectile(npc.GetSource_Death(), npc.Center, Vector2.Zero, ModContent.ProjectileType<EliteDeathBlast>(),
						Math.Max(EliteDeathBlast.MinimumDamageField, npc.defDamage), 0f, out _);
				}
				if (EliteNPC.HasPower(npc, ElitePower.Split)) {
					EliteSummons.SpawnSplit(npc, tier);
				}
			}
			if (!EliteNPC.IsEligibleEnemy(npc)) {
				return;
			}
			foreach (NPC source in EliteEffects.AuraSources()) {
				if (source != npc && EliteEffects.IsAuraSource(source, npc.Center, ElitePower.SoulAura)) {
					EliteNPC.AbsorbSoul(source);
					SafeSpawn.TryNewProjectile(source.GetSource_FromAI(), npc.Center, Vector2.Zero,
						ModContent.ProjectileType<EliteSoul>(), 0, 0f, out _, ai0: source.whoAmI);
				}
			}
		}

		private static void GrantFirstKill(NPC npc, EliteTier tier) {
			for (int player = 0; player < Main.maxPlayers; player++) {
				if (player == npc.lastInteraction || npc.playerInteraction[player]) {
					ResearchGrantPacket.ToPlayer(player, ResearchGrantPacket.Kind.Elite, (int)tier);
				}
			}
		}
	}

	internal sealed class EliteEffectsPlayer : ModPlayer
	{
		private bool slowed;

		public override void ResetEffects() => slowed = false;

		public override void PreUpdate() {
			foreach (NPC source in EliteEffects.AuraSources()) {
				if (EliteEffects.IsAuraSource(source, Player.Center, ElitePower.SlowAura)) {
					slowed = true;
					return;
				}
			}
		}

		public override void OnHurt(Player.HurtInfo info) {
			int attacker = info.DamageSource?.SourceNPCIndex ?? -1;
			if (Main.netMode != NetmodeID.MultiplayerClient && !info.PvP && attacker >= 0 && attacker < Main.maxNPCs) {
				EliteNPC.StealLife(Main.npc[attacker], info.Damage);
			}
		}

		public override float UseSpeedMultiplier(Item item) => slowed && item.damage > 0 ? EliteEffects.SlowSpeedMultiplier : 1f;

		public override void PostUpdateRunSpeeds() {
			if (slowed) {
				Player.maxRunSpeed *= EliteEffects.SlowSpeedMultiplier;
				Player.accRunSpeed *= EliteEffects.SlowSpeedMultiplier;
				Player.runAcceleration *= EliteEffects.SlowSpeedMultiplier;
			}
		}
	}

	internal sealed class EliteSpark : CogpunkProjectile
	{
		internal const int FrameCount = 4;
		private const int FrameTicks = 3;
		public override string Texture => "Cogpunk/Content/Mechanist/Weapons/DiamondCutterSpark";
		public override void SetStaticDefaults() => Main.projFrames[Type] = FrameCount;

		public override void SetDefaults() {
			Projectile.width = Projectile.height = 8;
			Projectile.hostile = true;
			Projectile.aiStyle = -1;
			Projectile.penetrate = 1;
			Projectile.timeLeft = 60;
			Projectile.light = 0.25f;
		}

		public override Color? GetAlpha(Color lightColor) => new Color(255, 198, 114);

		public override void AI() {
			Animate(Projectile);
			if (!Main.dedServ && Main.GameUpdateCount % 3 == 0 && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(Projectile.position, Projectile.width, Projectile.height, DustID.Torch, out Dust dust)) {
				dust.noGravity = true;
				dust.velocity = Projectile.velocity * 0.15f;
			}
		}

		internal static void Animate(Projectile projectile) => projectile.frame = projectile.frameCounter++ / FrameTicks % FrameCount;
	}

	internal sealed class EliteSoul : CogpunkProjectile
	{
		public override string Texture => "Cogpunk/Content/Mechanist/Weapons/DiamondCutterSpark";
		public override void SetStaticDefaults() => Main.projFrames[Type] = EliteSpark.FrameCount;

		public override void SetDefaults() {
			Projectile.width = Projectile.height = 8;
			Projectile.tileCollide = false;
			Projectile.aiStyle = -1;
			Projectile.timeLeft = 18;
			Projectile.light = 0.2f;
		}

		public override bool? CanDamage() => false;

		public override Color? GetAlpha(Color lightColor) => new Color(164, 235, 214);

		public override void AI() {
			int targetIndex = (int)Projectile.ai[0];
			if (targetIndex < 0 || targetIndex >= Main.maxNPCs || !Main.npc[targetIndex].active
				|| !EliteNPC.HasPower(Main.npc[targetIndex], ElitePower.SoulAura)) {
				Projectile.Kill();
				return;
			}
			NPC target = Main.npc[targetIndex];
			Projectile.Center = Vector2.Lerp(Projectile.Center, target.Center, 0.25f);
			EliteSpark.Animate(Projectile);
		}
	}
}
