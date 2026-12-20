using System.IO;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;

namespace Cogpunk.Content.Elites
{
	/// <summary>Roll enemy critical hits on the side calculating the player's hurt, before vanilla broadcasts the result.</summary>
	public sealed class EnemyCriticalHits : ModPlayer
	{
		public const int EnemyChance = 4, MinibossChance = 6, BossChance = 8, BezorroChance = 10, PerEliteTier = 2;
		public const float DamageMultiplier = 2f;
		private PlayerDeathReason criticalSource;

		internal static byte Chance(NPC npc) {
			if (npc == null || npc.type <= NPCID.None || npc.type >= NPCLoader.NPCCount || npc.friendly || npc.townNPC || npc.CountsAsACritter) {
				return 0;
			}
			NPC root = EliteNPC.HitRoot(npc);
			int chance;
			if (root.ModNPC is Bosses.Bezorro.Bezorro) {
				chance = BezorroChance;
			}
			else if (IsMiniboss(root.type) || IsMiniboss(npc.type)) {
				chance = MinibossChance;
			}
			else {
				chance = CogpunkSets.IsBossOrMiniboss(npc) || CogpunkSets.IsBossOrMiniboss(root) ? BossChance : EnemyChance;
			}
			return (byte)(chance + (int)EliteNPC.GetTier(root) * PerEliteTier);
		}

		private static bool IsMiniboss(int type) => (type > NPCID.None && type < CogpunkSets.Miniboss.Length && CogpunkSets.Miniboss[type])
			|| type is NPCID.DD2DarkMageT1 or NPCID.DD2DarkMageT3 or NPCID.DD2OgreT2 or NPCID.DD2OgreT3 or NPCID.GoblinSummoner or NPCID.PirateShip
				or NPCID.MourningWood or NPCID.Pumpking or NPCID.Everscream or NPCID.SantaNK1 or NPCID.IceQueen or NPCID.MartianSaucerCore
				or NPCID.Mothron or NPCID.BloodNautilus or NPCID.SandElemental or NPCID.IceGolem;

		private static byte Chance(PlayerDeathReason source) {
			int projectile = source.SourceProjectileLocalIndex;
			if ((uint)projectile < Main.maxProjectiles && Main.projectile[projectile] is Projectile shot && shot.type == source.SourceProjectileType) {
				return EnemyCriticalProjectile.Chance(shot);
			}
			int npc = source.SourceNPCIndex;
			return projectile < 0 && source.SourceProjectileType <= 0 && (uint)npc < Main.maxNPCs && Main.npc[npc].active
				? Chance(Main.npc[npc]) : (byte)0;
		}

		public override void ModifyHurt(ref Player.HurtModifiers modifiers) {
			criticalSource = null;
			if (modifiers.PvP || modifiers.DamageSource == null) {
				return;
			}
			byte chance = Chance(modifiers.DamageSource);
			if (chance > 0 && Main.rand.Next(100) < chance) {
				modifiers.FinalDamage *= DamageMultiplier;
				criticalSource = modifiers.DamageSource;
			}
		}

		public override void OnHurt(Player.HurtInfo info) {
			bool critical = criticalSource != null && ReferenceEquals(criticalSource, info.DamageSource);
			criticalSource = null;
			if (critical && Player.whoAmI == Main.myPlayer && !Main.dedServ) {
				Rectangle textArea = Player.Hitbox;
				textArea.Offset(0, -24);
				CombatText.NewText(textArea, new Color(255, 120, 85), Language.GetTextValue("Mods.Cogpunk.Combat.EnemyCriticalHit"), dramatic: true);
			}
		}
	}

	/// <summary>Keep the shooter's rate after the shooter despawns, including on secondary projectiles and other clients.</summary>
	internal sealed class EnemyCriticalProjectile : GlobalProjectile
	{
		private byte critChance;

		public override bool InstancePerEntity => true;
		public override bool AppliesToEntity(Projectile entity, bool lateInstantiation) => lateInstantiation && entity.hostile;

		internal static byte Chance(Projectile projectile) =>
			projectile.hostile && projectile.TryGetGlobalProjectile(out EnemyCriticalProjectile crit) ? crit.critChance : (byte)0;

		public override void OnSpawn(Projectile projectile, IEntitySource source) {
			critChance = source is EntitySource_Parent parent ? parent.Entity switch {
				NPC npc => EnemyCriticalHits.Chance(npc),
				Projectile shot => Chance(shot),
				_ => (byte)0,
			} : (byte)0;
		}

		public override void SendExtraAI(Projectile projectile, BitWriter bitWriter, BinaryWriter writer) {
			bitWriter.WriteBit(critChance != 0);
			if (critChance != 0) {
				writer.Write(critChance);
			}
		}

		public override void ReceiveExtraAI(Projectile projectile, BitReader bitReader, BinaryReader reader) {
			byte chance = bitReader.ReadBit() ? reader.ReadByte() : (byte)0;
			critChance = chance <= EnemyCriticalHits.BezorroChance + EnemyCriticalHits.PerEliteTier * (int)EliteTier.Infernal ? chance : (byte)0;
		}
	}
}
