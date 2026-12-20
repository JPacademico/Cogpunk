using System;
using System.IO;
using Cogpunk.Content.Bosses.CursedConductor.Items;
using Cogpunk.Content.Research;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Networking;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Combat
{
	/// <summary>Converts critical chance above 100% to a second tier of critical hit.</summary>
	public static class Hypercritical
	{
		public const float DamageMultiplier = 1.5f;

		public static int Chance(int criticalChance, int targetBonus = 0) => (int)Math.Clamp((long)criticalChance + targetBonus - 100L, 0L, 100L);

		/// <summary>True if the player or their gear normally rolls this projectile's crit chance.</summary>
		internal static bool RollsProjectileCrit(Player owner, Projectile projectile) => projectile.DamageType.UseStandardCritCalcs
			|| CogpunkSets.RollsOwnCritType(projectile.type)
			|| (LostSoulsPlayer.Applies(projectile) && owner.GetModPlayer<LostSoulsPlayer>().MinionCrits);

		/// <summary>Use in a player attack that supplies its own critical chance. The engine still resolves whether crits are allowed.</summary>
		public static void ModifyHit(NPC target, int criticalChance, int targetBonus, ref NPC.HitModifiers modifiers) {
			int chance = Chance(criticalChance, targetBonus);
			if (chance == 0 || (chance < 100 && Main.rand.Next(100) >= chance)) {
				return;
			}
			modifiers.CritDamage *= DamageMultiplier;
			if (HypercriticalText.Enabled && target.TryGetGlobalNPC(out HypercriticalNPC marker)) {
				marker.MarkHit(ref modifiers);
			}
		}
	}

	internal sealed class HypercriticalPlayer : ModPlayer
	{
		private int recentTarget = -1, recentDamage;
		private uint recentTick;
		private Rectangle recentArea;

		public override void ModifyHitNPCWithItem(Item item, NPC target, ref NPC.HitModifiers modifiers) {
			if (Player.whoAmI == Main.myPlayer && item.DamageType.UseStandardCritCalcs) {
				Apply(target, Player.GetWeaponCrit(item), ref modifiers);
			}
		}

		public override void ModifyHitNPCWithProj(Projectile projectile, NPC target, ref NPC.HitModifiers modifiers) {
			if (Player.whoAmI == Main.myPlayer && projectile.friendly && !projectile.hostile && !projectile.npcProj && !projectile.trap
				&& projectile.CritChance > 100 - ResearchNodes.UndeadCritBonus && Hypercritical.RollsProjectileCrit(Player, projectile)) {
				Apply(target, projectile.CritChance, ref modifiers);
			}
		}

		private void Apply(NPC target, int criticalChance, ref NPC.HitModifiers modifiers) {
			if (criticalChance > 100 - ResearchNodes.UndeadCritBonus) {
				Hypercritical.ModifyHit(target, criticalChance, Player.GetModPlayer<ResearchPlayer>().CriticalBonusAgainst(target), ref modifiers);
			}
		}

		internal void RememberRemoteHit(int target, int damage, Rectangle area) {
			recentTarget = target;
			recentDamage = damage;
			recentArea = area;
			recentTick = Main.GameUpdateCount;
		}

		internal bool TryTakeRemoteHit(int target, int damage, out Rectangle area) {
			area = recentArea;
			if (target != recentTarget || damage != recentDamage || Main.GameUpdateCount - recentTick > 120u) {
				return false;
			}
			recentTarget = -1;
			return true;
		}
	}

	internal sealed class HypercriticalNPC : GlobalNPC
	{
		private NPC.HitModifiers.HitInfoModifier finalize;
		private NPC.HitInfo pending;
		private int outgoingDamage;
		private uint pendingTick, outgoingTick;

		public override bool InstancePerEntity => true;
		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => lateInstantiation && !entity.friendly;

		public override GlobalNPC NewInstance(NPC target) {
			var instance = (HypercriticalNPC)base.NewInstance(target);
			instance.finalize = instance.FinalizeHit;
			return instance;
		}

		internal void MarkHit(ref NPC.HitModifiers modifiers) => modifiers.ModifyHitInfo += finalize;

		private void FinalizeHit(ref NPC.HitInfo hit) {
			if (hit.Crit && !hit.InstantKill && !hit.HideCombatText) {
				hit.HideCombatText = true;
				pending = hit;
				pendingTick = Main.GameUpdateCount;
			}
		}

		internal bool ConsumeLocalHit(in NPC.HitInfo hit) {
			if (pendingTick != Main.GameUpdateCount || !pending.Crit || pending.Damage != hit.Damage || pending.SourceDamage != hit.SourceDamage
				|| pending.HitDirection != hit.HitDirection || pending.DamageType != hit.DamageType) {
				return false;
			}
			pending = default;
			return true;
		}

		internal void QueueVisualSync(int damage) {
			outgoingDamage = damage;
			outgoingTick = Main.GameUpdateCount;
		}

		internal bool ConsumeVisualSync(int damage) {
			if (outgoingTick != Main.GameUpdateCount || outgoingDamage != damage) {
				return false;
			}
			outgoingDamage = 0;
			return true;
		}
	}

	internal sealed class HypercriticalText : ModSystem
	{
		private static readonly Color Red = new(255, 49, 75);
		internal static bool Enabled { get; private set; }

		public override void Load() {
			try {
				On_NPC.StrikeNPC_HitInfo_bool_bool += Strike;
				On_NetMessage.SendStrikeNPC += SendStrike;
				Enabled = true;
			}
			catch (Exception e) {
				On_NPC.StrikeNPC_HitInfo_bool_bool -= Strike;
				SafeLog.Error("Hypercritical.CombatText", e);
			}
		}

		public override void Unload() {
			if (Enabled) {
				On_NPC.StrikeNPC_HitInfo_bool_bool -= Strike;
				On_NetMessage.SendStrikeNPC -= SendStrike;
				Enabled = false;
			}
		}

		private static int Strike(On_NPC.orig_StrikeNPC_HitInfo_bool_bool orig, NPC target, NPC.HitInfo hit,
			bool fromNet, bool noPlayerInteraction) {
			if (!hit.Crit || !hit.HideCombatText || hit.InstantKill || target.lifeMax <= 1 || target.HideStrikeDamage || target.friendly) {
				return orig(target, hit, fromNet, noPlayerInteraction);
			}

			Rectangle area = target.Hitbox;
			HypercriticalNPC marker = null;
			bool local = !fromNet && target.TryGetGlobalNPC(out marker) && marker.ConsumeLocalHit(in hit);
			int attacker = (uint)target.realLife < Main.maxNPCs ? Main.npc[target.realLife].lastInteraction : target.lastInteraction;
			int dealt = orig(target, hit, fromNet, noPlayerInteraction);
			if (dealt > 0) {
				if (local) {
					Draw(area, hit.Damage);
					if (Main.netMode == NetmodeID.MultiplayerClient) {
						marker.QueueVisualSync(hit.Damage);
					}
				}
				else if (fromNet && Main.netMode == NetmodeID.Server && (uint)attacker < Main.maxPlayers && Main.player[attacker].active) {
					Main.player[attacker].GetModPlayer<HypercriticalPlayer>().RememberRemoteHit(target.whoAmI, hit.Damage, area);
				}
			}
			return dealt;
		}

		private static void SendStrike(On_NetMessage.orig_SendStrikeNPC orig, NPC target, ref NPC.HitInfo hit, int ignoreClient) {
			orig(target, ref hit, ignoreClient);
			if (Main.netMode == NetmodeID.MultiplayerClient && hit.Crit && hit.HideCombatText && hit.Damage > 0
				&& target.TryGetGlobalNPC(out HypercriticalNPC marker) && marker.ConsumeVisualSync(hit.Damage)) {
				ModContent.GetInstance<HypercriticalTextPacket>().Request(target.whoAmI, hit.Damage);
			}
		}

		internal static void Draw(Rectangle area, int damage) {
			if (Main.dedServ) {
				return;
			}
			int text = CombatText.NewText(area, Red, damage, dramatic: true);
			if ((uint)text >= Main.maxCombatText || CogpunkClientConfig.Instance?.ReduceFlashing == true) {
				return;
			}
			Vector2 at = Main.combatText[text].position;
			for (int i = 0; i < 2; i++) {
				if (SafeSpawn.TryNewDust(at + new Vector2(i * 14f, 1f), 2, 2, DustID.GemRuby, out Dust sparkle)) {
					sparkle.velocity = new Vector2(i == 0 ? -0.8f : 0.8f, -2.2f);
					sparkle.scale = 0.85f;
					sparkle.noGravity = true;
				}
			}
		}
	}

	/// <summary>Replaces the hidden vanilla number across clients. The server relays only a matching, accepted NPC strike.</summary>
	internal sealed class HypercriticalTextPacket : CogpunkPacket
	{
		internal void Request(int target, int damage) {
			ModPacket packet = Begin();
			packet.Write((byte)target);
			packet.Write7BitEncodedInt(damage);
			packet.Send();
		}

		public override void Receive(BinaryReader reader, int sender) {
			if (Main.netMode == NetmodeID.Server) {
				int target = reader.ReadByte();
				int damage = reader.Read7BitEncodedInt();
				if (target >= Main.maxNPCs || damage <= 0 || (uint)sender >= Main.maxPlayers || !Main.player[sender].active
					|| !Main.player[sender].GetModPlayer<HypercriticalPlayer>().TryTakeRemoteHit(target, damage, out Rectangle area)) {
					return;
				}
				ModPacket packet = Begin();
				packet.Write(area.X);
				packet.Write(area.Y);
				packet.Write((ushort)Math.Clamp(area.Width, 1, ushort.MaxValue));
				packet.Write((ushort)Math.Clamp(area.Height, 1, ushort.MaxValue));
				packet.Write7BitEncodedInt(damage);
				packet.Send(ignoreClient: sender);
			}
			else if (Main.netMode == NetmodeID.MultiplayerClient) {
				Rectangle area = new(reader.ReadInt32(), reader.ReadInt32(), reader.ReadUInt16(), reader.ReadUInt16());
				int damage = reader.Read7BitEncodedInt();
				if (damage > 0 && area.Width > 0 && area.Height > 0 && WorldGen.InWorld(area.X / 16, area.Y / 16)) {
					HypercriticalText.Draw(area, damage);
				}
			}
		}
	}
}
