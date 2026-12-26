using System;
using System.IO;
using System.Numerics;
using Cogpunk.Content.Bosses;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;
using Terraria.Utilities;

namespace Cogpunk.Content.Elites
{
	/// <summary>Elite ranks. Infernal (named Eldritch until 0.13.0, same value) is the quest-only fourth rank.</summary>
	public enum EliteTier : byte { None, Bronze, Silver, Gold, Infernal }

	[Flags]
	public enum ElitePower : uint
	{
		None = 0, BubbleShield = 1 << 0, KnockbackImmunity = 1 << 1, DebuffImmunity = 1 << 2,
		Haste = 1 << 3, Sparks = 1 << 4, GuardAura = 1 << 5, SlowAura = 1 << 6,
		SoulAura = 1 << 7, DamageResistance = 1 << 8, Split = 1 << 9,
		Regeneration = 1 << 10, DeathBlast = 1 << 11, Lifesteal = 1 << 12, Dodge = 1 << 13,
		BatSummons = 1 << 14, Imps = 1 << 15, BouncingCogs = 1 << 16,
	}

	public sealed class EliteNPC : GlobalNPC
	{
		public const int NaturalRollSize = 200;
		public const float StatBonusPerTier = 0.25f;
		public const double SoulStatBonus = 0.05;
		public const double SoulHealFraction = 0.15;
		private const int StatLimit = int.MaxValue / 16;
		private const ElitePower AllPowers = (ElitePower)(((uint)ElitePower.BouncingCogs << 1) - 1);
		private const float ResistanceMultiplier = 0.75f;
		internal const uint DodgePercent = 30;
		internal const int DodgeSmoke = 8;
		private static readonly Microsoft.Xna.Framework.Color DodgeColor = new(170, 220, 255);
		private static LocalizedText dodgedText;
		private const int MaxLinkId = 0xFFFFFF;  // Exact in projectile AI floats.
		private static int nextLinkId;

		private EliteTier tier;
		private ElitePower powers;
		private byte shieldHits;
		private ushort souls;
		private int baseLife;
		private float damageMultiplier = 1f;
		private uint dodgeSeed, dodgeHits;
		private bool halfLifeStolen;
		private int linkId;
		private NPC lifestealTarget;
		private int targetLifeBeforeHit;

		public override bool InstancePerEntity => true;

		public override void Load() {
			On_NPC.StrikeNPC_HitInfo_bool_bool += CheckDefenses;
			On_NPC.Transform += KeepOnTransform;
			dodgedText = Mod.GetLocalization("Elites.Dodged");
		}

		public override void Unload() {
			dodgedText = null;
		}

		public override bool AppliesToEntity(NPC npc, bool lateInstantiation) => lateInstantiation && IsHostileBody(npc);

		/// <summary>The NPCs that can carry a rank at all (the elite globals apply only to these).</summary>
		internal static bool IsHostileBody(NPC npc) => npc.type > NPCID.None && npc.type < NPCLoader.NPCCount
			&& !npc.friendly && !npc.townNPC && npc.lifeMax > 5 && !npc.immortal && !CogpunkSets.IsNeverElite(npc.type)
			&& !NPCID.Sets.ProjectileNPC[npc.type] && !NPCID.Sets.CountsAsCritter[npc.type]
			&& !Main.npcCatchable[npc.type];

		public static bool IsEligibleEnemy(NPC npc) => IsHostileBody(npc) && !npc.SpawnedFromStatue
			&& (npc.realLife < 0 || npc.realLife == npc.whoAmI)
			&& !npc.boss && !NPCID.Sets.ShouldBeCountedAsBoss[npc.type] && !VanillaBossScaling.Boosts(npc.type);

		private static bool CanRollElite(NPC npc) => IsEligibleEnemy(npc) && !CogpunkSets.IsBossOrMiniboss(npc);

		public static EliteTier GetTier(NPC npc) => npc.TryGetGlobalNPC(out EliteNPC elite) ? elite.tier : EliteTier.None;
		/// <summary>An elite of any rank, judged on the root of linked parts (the one that carries the rank).</summary>
		public static bool IsElite(NPC npc) => GetTier(HitRoot(npc)) != EliteTier.None;
		public static int GetShieldHits(NPC npc) => npc.TryGetGlobalNPC(out EliteNPC elite) ? elite.shieldHits : 0;
		public static bool HasPower(NPC npc, ElitePower power) => npc.TryGetGlobalNPC(out EliteNPC elite) && (elite.powers & power) != 0;

		internal static int LinkId(NPC npc) => npc.TryGetGlobalNPC(out EliteNPC elite) ? elite.linkId : 0;

		internal static NPC LinkedElite(int index, int id, ElitePower power) {
			if (index < 0 || index >= Main.maxNPCs || id == 0) {
				return null;
			}
			NPC npc = Main.npc[index];
			return npc.active && npc.life > 0 && LinkId(npc) == id && HasPower(npc, power) ? npc : null;
		}

		internal static EliteTier NaturalTier(int roll, bool defeatedSkeletron, bool hardmode) => roll switch {
			0 when hardmode => EliteTier.Gold,
			>= 1 and < 3 when defeatedSkeletron => EliteTier.Silver,
			>= 3 and < 7 => EliteTier.Bronze,
			_ => EliteTier.None,
		};

		public override void OnSpawn(NPC npc, IEntitySource source) {
			if (Main.netMode == NetmodeID.MultiplayerClient || source is EliteBatSource || source is EliteEscortSource) {
				return;
			}
			if (source is EliteRankSource ranked) {
				if (ranked.Tier != EliteTier.None && IsHostileBody(npc)) {
					Promote(npc, ranked.Tier);
				}
				return;
			}
			if (!CanRollElite(npc) || source is EntitySource_Wiring
				|| (source is EntitySource_Parent { Entity: NPC } && npc.aiStyle == NPCAIStyleID.Worm)) {
				return;
			}
			// 0.63.0: by a Cursed Candle the roll's odds multiply (the rank bands keep their order: the die is smaller)
			int size = CursedCandle.NearCandle(npc) ? NaturalRollSize / CursedCandle.EliteChanceMultiplier : NaturalRollSize;
			EliteTier natural = NaturalTier(Main.rand.Next(size), NPC.downedBoss3, Main.hardMode);
			if (natural != EliteTier.None) {
				Promote(npc, natural);
			}
		}

		/// <summary>Quest code can promote a spawned enemy to the Infernal rank explicitly on the authority side.</summary>
		public static bool TryMakeInfernal(NPC npc) {
			if (Main.netMode == NetmodeID.MultiplayerClient || npc == null || !npc.active || npc.life <= 0
				|| !IsHostileBody(npc) || npc.SpawnedFromStatue || (npc.realLife >= 0 && npc.realLife != npc.whoAmI)
				|| !npc.TryGetGlobalNPC(out EliteNPC elite) || elite.tier == EliteTier.Infernal) {
				return false;
			}
			elite.Promote(npc, EliteTier.Infernal);
			return true;
		}

		private void Promote(NPC npc, EliteTier newTier) {
			int oldMax = npc.lifeMax;
			if (tier == EliteTier.None) {
				baseLife = oldMax;
			}
			int oldShieldCapacity = MaxShieldHits(tier, powers);
			bool alreadyDodged = (powers & ElitePower.Dodge) != 0;
			int targetPowerCount = (int)newTier + 1;
			for (int count = BitOperations.PopCount((uint)powers); count < targetPowerCount; count++) {
				powers |= RollPower(powers, Main.rand);
			}
			if (!alreadyDodged && (powers & ElitePower.Dodge) != 0) {
				dodgeSeed = (uint)Main.rand.Next();
			}
			if (linkId == 0 && (powers & (ElitePower.Lifesteal | ElitePower.Imps)) != 0) {
				linkId = nextLinkId = nextLinkId % MaxLinkId + 1;
			}
			tier = newTier;
			shieldHits += (byte)(MaxShieldHits(tier, powers) - oldShieldCapacity);
			UpdateStats(npc);
			npc.life = Math.Clamp(Scale(npc.life, npc.lifeMax / (double)oldMax), 1, npc.lifeMax);
			SetImmunities(npc);
			npc.netUpdate = true;
		}

		private static ElitePower RollPower(ElitePower existing, UnifiedRandom random) {
			uint available = (uint)(AllPowers & ~existing);
			int roll = random.Next(BitOperations.PopCount(available));
			while (roll-- > 0) {
				available &= available - 1;
			}
			return (ElitePower)(1u << BitOperations.TrailingZeroCount(available));
		}

		private static byte MaxShieldHits(EliteTier rank, ElitePower effects) =>
			(effects & ElitePower.BubbleShield) != 0 ? (byte)rank : (byte)0;

		private static int Scale(int value, double factor) => (int)Math.Min(StatLimit, Math.Round(value * factor, MidpointRounding.AwayFromZero));

		private void UpdateStats(NPC npc) {
			UpdateDamageMultiplier();
			npc.lifeMax = Scale(baseLife, damageMultiplier);
		}

		private void UpdateDamageMultiplier() {
			damageMultiplier = (float)Math.Min(StatLimit, (1.0 + (int)tier * StatBonusPerTier) * Math.Pow(1.0 + SoulStatBonus, souls));
		}

		internal static void AbsorbSoul(NPC npc) {
			if (Main.netMode == NetmodeID.MultiplayerClient || !npc.active || npc.life <= 0
				|| !npc.TryGetGlobalNPC(out EliteNPC elite) || (elite.powers & ElitePower.SoulAura) == 0) {
				return;
			}
			if (elite.souls < ushort.MaxValue) {
				elite.souls++;
			}
			elite.UpdateStats(npc);
			npc.life = Math.Min(npc.lifeMax, npc.life + Scale(npc.lifeMax, SoulHealFraction));
			npc.netUpdate = true;
		}

		internal static void Heal(NPC npc, int amount) {
			int healing = Math.Min(amount, npc.lifeMax - npc.life);
			if (npc.active && npc.life > 0 && healing > 0) {
				npc.life += healing;
				npc.netUpdate = true;
			}
		}

		internal static void StealLife(NPC source, int damage) {
			NPC npc = HitRoot(source);
			if (damage <= 0 || !npc.active || npc.life <= 0 || npc.life >= npc.lifeMax
				|| !npc.TryGetGlobalNPC(out EliteNPC elite) || (elite.powers & ElitePower.Lifesteal) == 0) {
				return;
			}
			int healing = damage / 2;
			if ((damage & 1) != 0) {
				if (elite.halfLifeStolen) {
					healing++;
				}
				elite.halfLifeStolen = !elite.halfLifeStolen;
			}
			Heal(npc, healing);
		}

		private void SetImmunities(NPC npc) {
			if ((powers & ElitePower.KnockbackImmunity) != 0) {
				npc.knockBackResist = 0f;
			}
			if ((powers & ElitePower.DebuffImmunity) != 0) {
				for (int i = 0; i < Math.Min(npc.buffImmune.Length, Main.debuff.Length); i++) {
					if (Main.debuff[i]) {
						npc.buffImmune[i] = true;
					}
				}
				RemoveDebuffs(npc);
			}
		}

		private static void RemoveDebuffs(NPC npc) {
			for (int i = npc.buffType.Length - 1; i >= 0; i--) {
				int buff = npc.buffType[i];
				if (buff > 0 && buff < Main.debuff.Length && Main.debuff[buff]) {
					npc.DelBuff(i);
				}
			}
		}

		public override void ResetEffects(NPC npc) {
			if ((powers & ElitePower.Haste) != 0) {
				NPCHaste.Apply(npc, 1);
			}
			if ((powers & ElitePower.DebuffImmunity) != 0) {
				RemoveDebuffs(npc);
			}
		}

		internal static NPC HitRoot(NPC npc) => npc.realLife >= 0 && npc.realLife < Main.maxNPCs && Main.npc[npc.realLife].active
			? Main.npc[npc.realLife] : npc;

		private static int CheckDefenses(On_NPC.orig_StrikeNPC_HitInfo_bool_bool orig, NPC npc, NPC.HitInfo hit, bool fromNet, bool noPlayerInteraction) {
			NPC root = HitRoot(npc);
			if (!hit.InstantKill && npc.active && npc.life > 0 && !npc.dontTakeDamage && root.TryGetGlobalNPC(out EliteNPC elite)) {
				if (elite.shieldHits > 0) {
					elite.shieldHits--;
					if (Main.netMode != NetmodeID.MultiplayerClient) {
						root.netUpdate = true;
					}
					if (!Main.dedServ) {
						SoundEngine.PlaySound(SoundID.Tink, npc.Center);
					}
					return 0;
				}
				if ((elite.powers & ElitePower.Dodge) != 0) {
					bool dodged = elite.RollDodge();
					if (Main.netMode == NetmodeID.Server) {
						root.netUpdate = true;
					}
					if (dodged) {
						if (!Main.dedServ) {
							DodgeFeedback(npc);
						}
						return 0;
					}
				}
				if ((elite.powers & ElitePower.KnockbackImmunity) != 0) {
					hit.Knockback = 0f;
				}
			}
			return orig(npc, hit, fromNet, noPlayerInteraction);
		}

		/// <summary>
		/// A dodged strike, on each client that applies it (the attacker's, then the others as the server passes it on: every
		/// player sees it, as they see vanilla's damage numbers). 0.17.1 (user: "add a "dodged!" for when a elite enemy dodges a
		/// attack when it has the dodge bonus effect, currently nothing happens and it just looks like it phased without sound or
		/// visual queue"): "Dodged!" pops over it where a damage number would, a quick whoosh plays (a pitched-up swing) and a
		/// little smoke slips off it (a small cut of vanilla's own dodge puff, decompiled <c>Player.NinjaDodge</c>).
		/// </summary>
		private static void DodgeFeedback(NPC npc) {
			CombatText.NewText(npc.Hitbox, DodgeColor, dodgedText?.Value ?? "Dodged!");
			SoundEngine.PlaySound(SoundID.Item1 with { Pitch = 0.55f, Volume = 0.55f, MaxInstances = 3 }, npc.Center);
			for (int k = 0; k < DodgeSmoke; k++) {
				if (CogpunkClientConfig.RollEffect() && SafeSpawn.TryNewDust(npc.position, npc.width, npc.height, DustID.Smoke, out Dust d)) {
					d.velocity *= 0.4f;
					d.noGravity = true;
					d.alpha = 100;
				}
			}
		}

		// A shared sequence lets the attacking client predict the server's result for each strike.
		private bool RollDodge() {
			unchecked {
				uint roll = dodgeSeed + ++dodgeHits * 0x9E3779B9u;
				roll = (roll ^ (roll >> 16)) * 0x85EBCA6Bu;
				roll = (roll ^ (roll >> 13)) * 0xC2B2AE35u;
				return ((roll ^ (roll >> 16)) % 100) < DodgePercent;
			}
		}

		private static void KeepOnTransform(On_NPC.orig_Transform orig, NPC npc, int newType) {
			if (Main.netMode == NetmodeID.MultiplayerClient || !npc.TryGetGlobalNPC(out EliteNPC previous) || previous.tier == EliteTier.None) {
				orig(npc, newType);
				return;
			}
			double lifeFraction = npc.life / (double)Math.Max(1, npc.lifeMax);
			EliteTier previousTier = previous.tier;
			ElitePower previousPowers = previous.powers;
			byte previousShield = previous.shieldHits;
			ushort previousSouls = previous.souls;
			orig(npc, newType);
			if (npc.type == newType && CanRollElite(npc) && npc.TryGetGlobalNPC(out EliteNPC current) && current.tier == EliteTier.None) {
				current.baseLife = npc.lifeMax;
				current.tier = previousTier;
				current.powers = previousPowers;
				current.shieldHits = previousShield;
				current.souls = previousSouls;
				current.dodgeSeed = previous.dodgeSeed;
				current.dodgeHits = previous.dodgeHits;
				current.halfLifeStolen = previous.halfLifeStolen;
				current.linkId = previous.linkId;
				current.UpdateStats(npc);
				npc.life = Math.Clamp(Scale(npc.lifeMax, lifeFraction), 1, npc.lifeMax);
				current.SetImmunities(npc);
				npc.netUpdate = true;
			}
		}

		internal static float DamageFactor(NPC npc) => HitRoot(npc).TryGetGlobalNPC(out EliteNPC elite) ? elite.damageMultiplier : 1f;
		private static float ContactFactor(NPC npc) => Math.Min(DamageFactor(npc), Math.Max(1f, StatLimit / (float)Math.Max(1, npc.damage)));

		public override void ModifyHitPlayer(NPC npc, Player target, ref Player.HurtModifiers modifiers) {
			modifiers.SourceDamage *= ContactFactor(npc);
		}

		public override void ModifyHitNPC(NPC npc, NPC target, ref NPC.HitModifiers modifiers) {
			modifiers.SourceDamage *= ContactFactor(npc);
			if (Main.netMode != NetmodeID.MultiplayerClient && HasPower(HitRoot(npc), ElitePower.Lifesteal)) {
				lifestealTarget = HitRoot(target);
				targetLifeBeforeHit = lifestealTarget.life;
			}
		}

		public override void OnHitNPC(NPC npc, NPC target, NPC.HitInfo hit) {
			if (lifestealTarget != null) {
				int damageDone = targetLifeBeforeHit - Math.Max(0, lifestealTarget.life);
				lifestealTarget = null;
				StealLife(npc, Math.Min(hit.Damage, damageDone));
			}
		}

		public override void ModifyIncomingHit(NPC npc, ref NPC.HitModifiers modifiers) {
			if (HasPower(HitRoot(npc), ElitePower.DamageResistance)) {
				modifiers.FinalDamage *= ResistanceMultiplier;
			}
		}

		public override void SendExtraAI(NPC npc, BitWriter bitWriter, BinaryWriter writer) {
			bitWriter.WriteBit(tier != EliteTier.None);
			if (tier == EliteTier.None) {
				return;
			}
			writer.Write((byte)tier);
			writer.Write((uint)powers);
			writer.Write(shieldHits);
			writer.Write(souls);
			writer.Write(npc.lifeMax);
			writer.Write(npc.life);
			if ((powers & (ElitePower.Lifesteal | ElitePower.Imps)) != 0) {
				writer.Write7BitEncodedInt(linkId);
			}
			if ((powers & ElitePower.Dodge) != 0) {
				writer.Write(dodgeSeed);
				writer.Write(dodgeHits);
			}
		}

		public override void ReceiveExtraAI(NPC npc, BitReader bitReader, BinaryReader reader) {
			if (!bitReader.ReadBit()) {
				if (tier != EliteTier.None && baseLife > 0) {
					npc.lifeMax = baseLife;
					npc.life = Math.Min(npc.life, baseLife);
				}
				tier = EliteTier.None;
				powers = ElitePower.None;
				shieldHits = 0;
				souls = 0;
				dodgeHits = 0;
				linkId = 0;
				damageMultiplier = 1f;
				return;
			}
			if (tier == EliteTier.None) {
				baseLife = npc.lifeMax;
			}
			tier = (EliteTier)Math.Clamp(reader.ReadByte(), (byte)EliteTier.Bronze, (byte)EliteTier.Infernal);
			ElitePower updatedPowers = (ElitePower)reader.ReadUInt32() & AllPowers;
			shieldHits = Math.Min(reader.ReadByte(), MaxShieldHits(tier, updatedPowers));
			souls = reader.ReadUInt16();
			npc.lifeMax = Math.Clamp(reader.ReadInt32(), 1, StatLimit);
			npc.life = Math.Clamp(reader.ReadInt32(), 0, npc.lifeMax);
			linkId = (updatedPowers & (ElitePower.Lifesteal | ElitePower.Imps)) != 0 ? reader.Read7BitEncodedInt() : 0;
			if ((updatedPowers & ElitePower.Dodge) != 0) {
				dodgeSeed = reader.ReadUInt32();
				dodgeHits = reader.ReadUInt32();
			}
			UpdateDamageMultiplier();
			if (powers != updatedPowers) {
				powers = updatedPowers;
				SetImmunities(npc);
			}
		}
	}

	internal sealed class EliteProjectileDamage : GlobalProjectile
	{
		private int lifestealOwner = -1;
		private int lifestealLink;

		public override bool InstancePerEntity => true;
		public override bool AppliesToEntity(Projectile entity, bool lateInstantiation) => lateInstantiation && entity.hostile;

		public override void OnSpawn(Projectile projectile, IEntitySource source) {
			if (Main.netMode == NetmodeID.MultiplayerClient || projectile.damage <= 0) {
				return;
			}
			if (source is EntitySource_Parent { Entity: NPC npc }) {
				projectile.damage = (int)Math.Min(int.MaxValue / 16, Math.Round(projectile.damage * (double)EliteNPC.DamageFactor(npc), MidpointRounding.AwayFromZero));
				NPC root = EliteNPC.HitRoot(npc);
				if (EliteNPC.HasPower(root, ElitePower.Lifesteal)) {
					lifestealOwner = root.whoAmI;
					lifestealLink = EliteNPC.LinkId(root);
				}
			}
			else if (source is EntitySource_Parent { Entity: Projectile original }
				&& original.TryGetGlobalProjectile(out EliteProjectileDamage parent)) {
				lifestealOwner = parent.lifestealOwner;
				lifestealLink = parent.lifestealLink;
			}
		}

		public override void ModifyHitPlayer(Projectile projectile, Player target, ref Player.HurtModifiers modifiers) {
			if (EliteNPC.LinkedElite(lifestealOwner, lifestealLink, ElitePower.Lifesteal) != null) {
				modifiers.ModifyHurtInfo += AttributeNpcDamage;
			}
		}

		private void AttributeNpcDamage(ref Player.HurtInfo info) {
			// Hurt packets carry the shared NPC index. Their projectile slots are local to the hit player.
			if (info.DamageSource != null) {
				info.DamageSource.SourceNPCIndex = lifestealOwner;
			}
		}

		public override void SendExtraAI(Projectile projectile, BitWriter bitWriter, BinaryWriter writer) {
			bitWriter.WriteBit(lifestealOwner >= 0);
			if (lifestealOwner >= 0) {
				writer.Write((byte)lifestealOwner);
				writer.Write7BitEncodedInt(lifestealLink);
			}
		}

		public override void ReceiveExtraAI(Projectile projectile, BitReader bitReader, BinaryReader reader) {
			if (bitReader.ReadBit()) {
				lifestealOwner = reader.ReadByte();
				lifestealLink = reader.Read7BitEncodedInt();
			}
			else {
				lifestealOwner = -1;
				lifestealLink = 0;
			}
		}
	}
}
