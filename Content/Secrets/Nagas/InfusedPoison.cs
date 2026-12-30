using System;
using System.IO;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Nagas
{
	/// <summary>
	/// Infused Poison (0.37.0, user: "a more damaging poison version that also drains mana and restore health to the naga that
	/// aplyed"), from a Naga Raider's lunge. Vanilla's Poisoned costs 2 life a second (-4 life regeneration, decompiled
	/// <c>Player.UpdateLifeRegen</c>); this costs <see cref="InfusedPoisonPlayer.TickDamage"/> life every <see
	/// cref="InfusedPoisonPlayer.TickInterval"/> ticks (0.40.0, user: "make so the infused poison now deals 8 damage every 0.5 seconds
	/// instead of 1, so it is more dangerous"; it was 8 a second through the life regeneration), drains <see
	/// cref="InfusedPoisonPlayer.ManaPerSecond"/> mana a second and holds mana's refill, and gives the life it takes back to the
	/// Raider that bit (<see cref="InfusedPoisonPlayer"/>). A poison (<see cref="CogpunkSets.Poison"/>): The Dose Makes the Poison
	/// doubles its chunks on its researcher. The Nurse can cure it.
	/// <para>0.69.0 (user: "infused poison should heal 50% of the damage it causes instead of 100% (for players, enemies keep the 100%)"): a
	/// Raider drinks all the life its poison takes (<see cref="EnemyDrain"/>), a player half of it (<see cref="PlayerDrain"/>, <see
	/// cref="InfusedPoisonNPC"/>). No weapon of the players' lays it yet: one that will calls <see cref="Infect(NPC, Player, int)"/> from its
	/// hit. Only the Nagas themselves are immune to it (0.85.0, <see cref="EnemyImmunities"/>).</para>
	/// </summary>
	public sealed class InfusedPoison : CogpunkBuff
	{
		public const float EnemyDrain = 1f, PlayerDrain = 0.5f;            // of the life the poison takes, what its giver gets back

		public override void SetStaticDefaults() {
			Main.debuff[Type] = true;
			Main.pvpBuff[Type] = true;
			Main.buffNoSave[Type] = true;
			CogpunkSets.Poison[Type] = true;                     // 0.40.0: a poison: The Dose Makes the Poison doubles it
		}

		public override void Update(Player player, ref int buffIndex) {
			player.GetModPlayer<InfusedPoisonPlayer>().Poisoned = true;
		}

		public override void Update(NPC npc, ref int buffIndex) {
			if (npc.TryGetGlobalNPC(out InfusedPoisonNPC poison)) {
				poison.Poisoned = true;
			}
		}

		/// <summary>A player's hit poisons an enemy (call it on that player's own client, from a hit hook): half the life it takes comes back to
		/// them.</summary>
		public static void Infect(NPC target, Player giver, int ticks) {
			if (giver.whoAmI != Main.myPlayer) {
				return;
			}
			target.AddBuff(ModContent.BuffType<InfusedPoison>(), ticks);
			if (target.TryGetGlobalNPC(out InfusedPoisonNPC poison)) {
				poison.Mine = true;
			}
		}
	}

	/// <summary>
	/// The poison on an enemy (0.69.0), as hard as on a player (<see cref="InfusedPoisonPlayer.LifePerSecond"/> a second in chunks of <see
	/// cref="InfusedPoisonPlayer.TickDamage"/>, times its dose). Every side works the damage out, as vanilla's own; the heal is only on the
	/// client of the player who laid it (<see cref="Mine"/>), which is where a player's life is decided: half of what the poison takes, through
	/// vanilla's life steal budget (decompiled <c>Projectile.vampireHeal</c>), so a poisoned crowd can't heal past what vanilla allows.
	/// </summary>
	public sealed class InfusedPoisonNPC : GlobalNPC
	{
		internal bool Poisoned, Mine;
		private float owed;

		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => lateInstantiation && !entity.friendly && entity.lifeMax > 5;

		public override void ResetEffects(NPC npc) {
			Poisoned = false;
		}

		public override void UpdateLifeRegen(NPC npc, ref int damage) {
			if (!Poisoned) {
				Mine = false;
				owed = 0f;
				return;
			}
			if (npc.lifeRegen > 0) {
				npc.lifeRegen = 0;
			}
			int perSecond = InfusedPoisonPlayer.LifePerSecond * PoisonDose.Factor(npc);
			npc.lifeRegen -= perSecond * 2;                            // vanilla counts it in halves a second
			damage = Math.Max(damage, InfusedPoisonPlayer.TickDamage);
			if (Mine && !npc.immortal) {
				Drink(npc, perSecond * InfusedPoison.PlayerDrain / 60f);
			}
		}

		/// <summary>The giver's client: a tick's worth, handed over in whole sips.</summary>
		private void Drink(NPC npc, float life) {
			owed += life;
			int sip = (int)owed;
			if (sip < InfusedPoisonPlayer.TickDamage * InfusedPoison.PlayerDrain) {
				return;
			}
			owed -= sip;
			Player giver = Main.player[Main.myPlayer];
			if (!giver.active || giver.dead || giver.moonLeech || giver.lifeSteal <= 0f || giver.statLife >= giver.statLifeMax2
				|| Vector2.DistanceSquared(npc.Center, giver.Center) > InfusedPoisonPlayer.HealRange * InfusedPoisonPlayer.HealRange) {
				return;
			}
			giver.lifeSteal -= sip;
			giver.Heal(sip);
		}
	}

	/// <summary>
	/// The poison's work. Life: <c>UpdateBadLifeRegen</c> on every side, in chunks the way the Tar Plague's are (<c>TarPlayer</c>:
	/// positive regeneration stops, a DoT number, only the owner kills, which syncs the death and the life total). Mana: the owner
	/// drains it and holds its refill. The heal: the server (or a single player) gives the life the poison takes (<see
	/// cref="LifePerSecond"/>, times the player's dose) to the Raider every second while the poison lasts and the Raider lives, near enough;
	/// it learns which Raider from the bitten client (<see cref="InfusedPoisonPacket"/>: one message a bite, validated).
	/// </summary>
	public sealed class InfusedPoisonPlayer : ModPlayer
	{
		public const int TickDamage = 8, TickInterval = 30;   // 0.40.0 (user): "8 damage every 0.5 seconds instead of 1"
		public const int LifePerSecond = TickDamage * 60 / TickInterval;   // 16
		public const int ManaPerSecond = 8;
		public const float HealRange = 60f * 16f;

		internal bool Poisoned;
		private int source = -1;                              // the server: the Raider that bit, else -1
		private float manaOwed;
		private int healClock;
		private int tickTimer;

		public override void ResetEffects() {
			Poisoned = false;
		}

		public override void UpdateDead() {
			source = -1;
			manaOwed = 0f;
		}

		/// <summary>The hit player's client, as a Raider's lunge lands: the debuff, and the server told who bit.</summary>
		public static void Infect(Player target, NPC raider, int ticks) {
			target.AddBuff(ModContent.BuffType<InfusedPoison>(), ticks);
			if (Main.netMode == NetmodeID.SinglePlayer) {
				target.GetModPlayer<InfusedPoisonPlayer>().source = raider.whoAmI;
			}
			else if (Main.netMode == NetmodeID.MultiplayerClient) {
				ModContent.GetInstance<InfusedPoisonPacket>().Send(raider.whoAmI);
			}
		}

		internal void SetSource(int npc) => source = npc;

		public override void UpdateBadLifeRegen() {
			if (!Poisoned || Player.dead) {
				tickTimer = 0;
				return;
			}
			if (Player.lifeRegen > 0) {
				Player.lifeRegen = 0;
			}
			Player.lifeRegenTime = 0f;
			if (GrabAttack.Holds(Player) || ++tickTimer < TickInterval) {      // a grab has them: it waits (0.88.0)
				return;
			}
			tickTimer = 0;                                       // chunks, as the Tar Plague's: every side, the owner kills
			int dealt = TickDamage * PoisonDose.Factor(Player);
			Player.statLife -= dealt;
			CombatText.NewText(Player.Hitbox, CombatText.LifeRegen, dealt, dramatic: false, dot: true);
			if (Player.statLife <= 0 && Player.whoAmI == Main.myPlayer) {
				Player.KillMe(PlayerDeathReason.ByOther(9), 10.0, 0);   // vanilla's poison death
			}
		}

		public override void PostUpdate() {
			if (!Poisoned) {
				healClock = 0;                                // the source stays: the bite's message can reach the server before the buff does
				return;
			}
			if (Player.whoAmI == Main.myPlayer) {
				manaOwed += ManaPerSecond / 60f;
				int take = (int)manaOwed;
				if (take > 0) {
					manaOwed -= take;
					Player.statMana = Math.Max(0, Player.statMana - take);
				}
				Player.manaRegenDelay = Math.Max(Player.manaRegenDelay, 20);   // no refill while it lasts
			}
			if (Main.netMode != NetmodeID.MultiplayerClient && ++healClock >= 60) {
				healClock = 0;
				HealSource();
			}
			if (!Main.dedServ && Main.rand.NextBool(6) && CogpunkClientConfig.RollEffect()) {
				if (SafeSpawn.TryNewDust(Player.position, Player.width, Player.height, Main.rand.NextBool() ? DustID.Venom : DustID.GemEmerald, out Dust d)) {
					d.velocity = new Vector2(0f, -0.8f);
					d.noGravity = true;
					d.scale = 0.9f;
				}
			}
		}

		/// <summary>The server: the second's life to the Raider that bit (alive, a Raider, near), shown as its heal.</summary>
		private void HealSource() {
			if (source < 0 || source >= Main.maxNPCs) {
				return;
			}
			NPC raider = Main.npc[source];
			if (!raider.active || raider.life <= 0 || raider.ModNPC is not NagaRaider
				|| Vector2.DistanceSquared(raider.Center, Player.Center) > HealRange * HealRange) {
				source = -1;
				return;
			}
			int heal = Math.Min((int)(LifePerSecond * PoisonDose.Factor(Player) * InfusedPoison.EnemyDrain), raider.lifeMax - raider.life);
			if (heal <= 0) {
				return;
			}
			raider.life += heal;
			raider.HealEffect(heal);
			raider.netUpdate = true;
		}

		public override void DrawEffects(PlayerDrawSet drawInfo, ref float r, ref float g, ref float b, ref float a, ref bool fullBright) {
			if (Poisoned) {
				r *= 0.72f;
				g *= 0.95f;
				b *= 0.8f;
			}
		}
	}

	/// <summary>A bitten client tells the server which Raider bit it (a short). The server checks the NPC is a living Raider near
	/// the sender before it keeps it.</summary>
	public sealed class InfusedPoisonPacket : CogpunkPacket
	{
		public void Send(int npc) {
			ModPacket packet = Begin();
			packet.Write((short)npc);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			int index = reader.ReadInt16();
			if (Main.netMode != NetmodeID.Server || sender < 0 || sender >= Main.maxPlayers || !Main.player[sender].active
				|| index < 0 || index >= Main.maxNPCs) {
				return;
			}
			NPC npc = Main.npc[index];
			Player player = Main.player[sender];
			if (!npc.active || npc.life <= 0 || npc.ModNPC is not NagaRaider
				|| Vector2.DistanceSquared(npc.Center, player.Center) > InfusedPoisonPlayer.HealRange * InfusedPoisonPlayer.HealRange) {
				return;
			}
			player.GetModPlayer<InfusedPoisonPlayer>().SetSource(index);
		}
	}
}
