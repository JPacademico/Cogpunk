using System;
using System.IO;
using Cogpunk.Content.Mechanist;
using Cogpunk.Content.Research;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.GrottoGarden
{
	/// <summary>
	/// The Eternal Fruit's artifact chain (0.90.0, user, 2026-12-29): what the seven nodes make of a bite. The nodes themselves are <see cref="ResearchNodes"/>' (<c>AddEternalFruitChain</c>).
	/// <list type="number">
	/// <item><b>Yummers</b>: "increase the buff to plenty satisfied".</item>
	/// <item><b>Glazed</b>: "gives the honey regen buff for the duration and increases speed by 10% for the duration" (<see cref="EternalFlavour"/>).</item>
	/// <item><b>Life Changing</b>: "upon eating it restores 150 health and all mana/steam".</item>
	/// <item><b>Palate Cleanser</b>: "increases the buff to Exquisitely Stuffed increases 5 minutes to the duration and removes all debufs on consumption".</item>
	/// <item><b>Fruit of Life</b>: "increases healing recieved by 20% during the duration also makes so it restores full health upon consumption and gives brief ivulnerability and speed burst after eating
	/// (2 seconds)" (<see cref="FruitRush"/>); or <b>Fruit of Death</b>: "reduces buff duration by -10 minutes but now it also gives +5% damage reduction and +10% critical hit damage during the effect it
	/// also gives the player 20% more gold from enemies and killing enemy restores 10 health and adds +10 seconds to buff duration" (<see cref="EternalFruitReaper"/>). One seals the other.</item>
	/// <item><b>Flavour Explosion</b>: <see cref="GrottoGarden.FlavourExplosion"/>.</item>
	/// </list>
	/// </summary>
	public static class EternalFruitChain
	{
		// the user's
		public const int Minutes = 10, PalateMinutes = 5, DeathMinutes = 10;
		public const int Speed = 10, Restored = 150, MoreHealing = 20, RushTicks = 2 * 60;
		public const int DeathResistance = 5, DeathCritDamage = 10, DeathGold = 20, KillHeal = 10, KillSeconds = 10;
		public const int ExplosionDamage = 500;
		// mine: how fast the burst of speed is, how far the explosion reaches (the mech's Self Destruction's), and an end to what kills can add
		public const int RushSpeed = 50, ExplosionTiles = 20, MostMinutes = 60;

		public static bool Has(Player player, string node) => player.GetModPlayer<ResearchPlayer>().Has(node);

		/// <summary>Which of vanilla's three meals a bite is.</summary>
		public static int Meal(Player player) => Has(player, ResearchNodes.PalateCleanser) ? BuffID.WellFed3 : Has(player, ResearchNodes.Yummers) ? BuffID.WellFed2 : BuffID.WellFed;

		public static int MinutesOf(Player player) => Minutes + (Has(player, ResearchNodes.PalateCleanser) ? PalateMinutes : 0) - (Has(player, ResearchNodes.FruitOfDeath) ? DeathMinutes : 0);

		public static int Ticks(Player player) => Math.Max(1, MinutesOf(player)) * 60 * 60;

		/// <summary>On any side (the server knows everybody's buffs and research): this player's kills pay while their fruit lasts.</summary>
		public static bool Reaps(Player player) => player.HasBuff<EternalFlavour>() && Has(player, ResearchNodes.FruitOfDeath);

		/// <summary>The explosion's damage: every damage bonus the player has, of whatever class, each counted once (user: "scaling with all damage classes").</summary>
		public static int DamageOf(Player player) {
			StatModifier all = StatModifier.Default;
			for (int k = 0; k < DamageClassLoader.DamageClassCount; k++) {
				DamageClass kind = DamageClassLoader.GetDamageClass(k);
				if (kind != null) {
					all = all.CombineWith(player.GetDamage(kind));                 // the class's own bonus, without what it inherits: that is counted where it is from
				}
			}
			float damage = all.ApplyTo(ExplosionDamage);
			return float.IsFinite(damage) ? (int)Math.Clamp(damage, 1f, 1_000_000f) : ExplosionDamage;
		}
	}

	/// <summary>What a bite does besides the meal itself, for as long as that lasts: from Glazed on. Its text says what it is to this player.</summary>
	public class EternalFlavour : CogpunkBuff
	{
		public override void Update(Player player, ref int buffIndex) {
			player.moveSpeed += EternalFruitChain.Speed / 100f;
			if (EternalFruitChain.Has(player, ResearchNodes.FruitOfLife)) {
				Healing.Scale(player, 1f + EternalFruitChain.MoreHealing / 100f);
			}
			else if (EternalFruitChain.Has(player, ResearchNodes.FruitOfDeath)) {
				player.endurance += EternalFruitChain.DeathResistance / 100f;
				player.GetModPlayer<EternalFruitPlayer>().Deadly = true;
			}
		}

		public override void ModifyBuffText(ref string buffName, ref string tip, ref int rare) {
			Player player = Main.LocalPlayer;
			tip = Description.Format(EternalFruitChain.Speed);
			if (EternalFruitChain.Has(player, ResearchNodes.FruitOfLife)) {
				tip += "\n" + this.GetLocalization("Life").Format(EternalFruitChain.MoreHealing);
			}
			else if (EternalFruitChain.Has(player, ResearchNodes.FruitOfDeath)) {
				tip += "\n" + this.GetLocalization("Death").Format(EternalFruitChain.DeathResistance, EternalFruitChain.DeathCritDamage, EternalFruitChain.DeathGold, EternalFruitChain.KillHeal, EternalFruitChain.KillSeconds);
			}
		}
	}

	/// <summary>The two seconds after a bite of the Fruit of Life: nothing hurts them and they run. The buff is the sync: every side has it.</summary>
	public class FruitRush : CogpunkBuff
	{
		public override LocalizedText Description => base.Description.WithFormatArgs(EternalFruitChain.RushSpeed);

		public override void SetStaticDefaults() => Main.buffNoSave[Type] = true;

		public override void Update(Player player, ref int buffIndex) => player.GetModPlayer<EternalFruitPlayer>().Rushing = true;
	}

	/// <summary>Who ate it.</summary>
	public sealed class EternalFruitPlayer : ModPlayer
	{
		internal bool Deadly, Rushing;                              // this tick, from the buffs

		public override void ResetEffects() => Deadly = Rushing = false;

		public override void UpdateDead() => Deadly = Rushing = false;

		/// <summary>Ticks the fruit's own effect still has.</summary>
		private int Left() {
			int at = Player.FindBuffIndex(ModContent.BuffType<EternalFlavour>());
			return at < 0 ? 0 : Player.buffTime[at];
		}

		/// <summary>How long a bite taken now lasts: what kills have added to the last one isn't lost.</summary>
		internal int NextTicks() => Math.Max(EternalFruitChain.Ticks(Player), Left());

		/// <summary>The eater's own client, as they bite (<see cref="EternalFruit.UseItem"/>). The meal itself is vanilla's to add, right after this.</summary>
		internal void Eat() {
			if (Player.HasBuff<EternalFruitCooldown>()) {
				return;                                                 // one bite, however often the use is told of
			}
			int ticks = NextTicks();
			if (EternalFruitChain.Has(Player, ResearchNodes.PalateCleanser)) {
				Cleanse.Debuffs(Player);                                 // first, so that nothing on them holds back what follows
			}
			if (EternalFruitChain.Has(Player, ResearchNodes.Glazed)) {
				Player.AddBuff(BuffID.Honey, ticks);
				Player.AddBuff(ModContent.BuffType<EternalFlavour>(), ticks);
			}
			bool life = EternalFruitChain.Has(Player, ResearchNodes.FruitOfLife);
			if (EternalFruitChain.Has(Player, ResearchNodes.LifeChanging)) {
				Heal(life ? int.MaxValue : EternalFruitChain.Restored);
				int mana = Player.statManaMax2 - Player.statMana;
				if (mana > 0) {
					Player.statMana = Player.statManaMax2;
					Player.ManaEffect(mana);
				}
				Player.GetModPlayer<SteamPlayer>().Refill();
			}
			if (life) {
				Player.AddBuff(ModContent.BuffType<FruitRush>(), EternalFruitChain.RushTicks);
			}
			if (EternalFruitChain.Has(Player, ResearchNodes.FlavourExplosion)) {
				FlavourExplosion.Burst(Player, death: !life);
			}
			Player.AddBuff(ModContent.BuffType<EternalFruitCooldown>(), EternalFruit.RegrowTicks);
		}

		private void Heal(int most) {
			int life = Math.Min(most, Player.statLifeMax2 - Player.statLife);
			if (life > 0 && !HealBlock.IsBlocked(Player)) {
				Player.Heal(life);
			}
		}

		/// <summary>The eater's own client: an enemy they killed fell at <paramref name="from"/> (<see cref="EternalFruitReaper"/>). A little life, and a little more of everything the fruit gave.</summary>
		internal void Reap(Vector2 from) {
			int left = Left();
			if (left <= 0 || Player.dead) {
				return;                                                 // it ran out while the word was on its way
			}
			int more = Math.Max(left, Math.Min(left + EternalFruitChain.KillSeconds * 60, EternalFruitChain.MostMinutes * 60 * 60));
			Last(ModContent.BuffType<EternalFlavour>(), more);
			Last(BuffID.Honey, more);
			Last(EternalFruitChain.Meal(Player), more);
			Heal(EternalFruitChain.KillHeal);
			if (Main.dedServ || !MathSafety.IsFinite(from) || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			Vector2 way = (Player.Center - from) / 22f;                  // what was left of it comes over
			if (way.LengthSquared() > 40f * 40f) {
				return;
			}
			for (int k = 0; k < 9; k++) {
				if (SafeSpawn.TryNewDust(from - new Vector2(6f), 12, 12, k % 3 == 0 ? DustID.GoldFlame : DustID.LifeDrain, out Dust d)) {
					d.velocity = way * Main.rand.NextFloat(0.85f, 1.1f) + Main.rand.NextVector2Circular(0.7f, 0.7f);
					d.scale = Main.rand.NextFloat(1.0f, 1.4f);
					d.noGravity = true;
				}
			}
		}

		private void Last(int type, int ticks) {
			int at = Player.FindBuffIndex(type);
			if (at >= 0 && Player.buffTime[at] < ticks) {
				Player.buffTime[at] = ticks;
			}
		}

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			if (Deadly) {
				modifiers.CritDamage *= 1f + EternalFruitChain.DeathCritDamage / 100f;
			}
		}

		/// <summary>Vanilla asks this before anything else, on the hurt player's own client; on the attacker's in a duel, which has the buff, too.</summary>
		public override bool ImmuneTo(PlayerDeathReason damageSource, int cooldownCounter, bool dodgeable) => Rushing;

		/// <summary>Nor does what burns or poisons them meanwhile (as <see cref="GrabGuard"/>: after every debuff has taken its share).</summary>
		public override void UpdateLifeRegen() {
			if (Rushing && Player.lifeRegen < 0) {
				Player.lifeRegen = 0;
			}
		}

		public override void PostUpdateEquips() {
			if (!Rushing) {
				return;
			}
			Player.immune = true;                                      // shots pass through, and enemies do as well
			Player.immuneNoBlink = true;
			Player.immuneTime = Math.Max(Player.immuneTime, 2);
			for (int k = 0; k < Player.hurtCooldowns.Length; k++) {
				Player.hurtCooldowns[k] = Math.Max(Player.hurtCooldowns[k], 2);
			}
		}

		public override void PostUpdateRunSpeeds() {
			if (Rushing) {
				const float Faster = 1f + EternalFruitChain.RushSpeed / 100f;
				Player.maxRunSpeed *= Faster;
				Player.accRunSpeed *= Faster;
				Player.runAcceleration *= 2f;
			}
		}

		/// <summary>Everybody sees them run: their own likeness behind them, and leaves.</summary>
		public override void FrameEffects() {
			if (Rushing) {
				Player.armorEffectDrawShadow = true;
			}
		}

		public override void PostUpdate() {
			if (!Rushing || Main.dedServ) {
				return;
			}
			Lighting.AddLight(Player.Center, 0.30f, 0.62f, 0.34f);
			if (Main.rand.NextBool(2) && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(Player.position, Player.width, Player.height, Main.rand.NextBool(3) ? DustID.GoldFlame : DustID.GrassBlades, out Dust d)) {
				d.velocity = Player.velocity * -0.15f + Main.rand.NextVector2Circular(0.8f, 0.8f);
				d.scale = Main.rand.NextFloat(0.9f, 1.3f);
				d.noGravity = true;
			}
		}
	}

	/// <summary>
	/// The Fruit of Death's kills, on the server or in a single player's game, where enemies die: more coins fall (vanilla rolls them right after this from the enemy's <c>value</c>, decompiled
	/// <c>NPC.NPCLoot</c>), and whoever killed it is told (<see cref="EternalFruitPacket"/>). A kill is theirs when the last player to touch the enemy was they (<c>lastInteraction</c>), however it died:
	/// a shot, a minion, a burn. Statues' enemies are nobody's.
	/// </summary>
	public sealed class EternalFruitReaper : GlobalNPC
	{
		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => lateInstantiation && !entity.friendly && !entity.townNPC && entity.lifeMax > 5;

		public override void OnKill(NPC npc) {
			int who = npc.lastInteraction;
			if (who < 0 || who >= Main.maxPlayers || npc.SpawnedFromStatue || npc.CountsAsACritter) {
				return;
			}
			Player player = Main.player[who];
			if (!player.active || player.dead || !EternalFruitChain.Reaps(player)) {
				return;
			}
			if (npc.value > 0f && npc.value < 1e8f) {
				npc.value *= 1f + EternalFruitChain.DeathGold / 100f;
			}
			if (Main.netMode == NetmodeID.SinglePlayer) {
				player.GetModPlayer<EternalFruitPlayer>().Reap(npc.Center);
			}
			else {
				ModContent.GetInstance<EternalFruitPacket>().Send(who, npc.Center);
			}
		}
	}

	/// <summary>Server -> the client of whoever killed it: where the enemy fell.</summary>
	public sealed class EternalFruitPacket : CogpunkPacket
	{
		public void Send(int toClient, Vector2 from) {
			ModPacket packet = Begin();
			packet.WriteVector2(from);
			packet.Send(toClient);
		}

		public override void Receive(BinaryReader reader, int sender) {
			Vector2 from = reader.ReadVector2();
			if (Main.netMode == NetmodeID.MultiplayerClient && Main.LocalPlayer.active) {
				Main.LocalPlayer.GetModPlayer<EternalFruitPlayer>().Reap(from);
			}
		}
	}
}
