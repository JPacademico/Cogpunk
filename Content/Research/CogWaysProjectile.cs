using System;
using System.IO;
using Cogpunk.Core.Systems;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using Terraria.ModLoader.IO;

namespace Cogpunk.Content.Research
{
	/// <summary>The Cog Ways' bonus on loose cogs. Cog-named weapons already get it in ModifyWeaponDamage.</summary>
	public sealed class CogWaysProjectile : GlobalProjectile
	{
		internal const float DamageMultiplier = 1.05f;
		private bool fromBoostedWeapon;
		private bool extraBounce;

		public override bool InstancePerEntity => true;

		public override bool AppliesToEntity(Projectile entity, bool lateInstantiation) =>
			lateInstantiation && entity.friendly && !entity.hostile;

		internal static bool IsCogWeapon(Item item) {
			if (item.damage <= 0) {
				return false;
			}
			// Content names keep Cogpunk's English weapon names eligible in every translation.
			string contentName = item.ModItem?.Name ?? ItemID.Search.GetName(item.type);
			return contentName?.Contains("cog", StringComparison.OrdinalIgnoreCase) == true
				|| (Language.ActiveCulture == GameCulture.DefaultCulture && item.Name.Contains("cog", StringComparison.OrdinalIgnoreCase));
		}

		public override void OnSpawn(Projectile projectile, IEntitySource source) {
			if (projectile.owner < 0 || projectile.owner >= Main.maxPlayers || !Main.player[projectile.owner].active) {
				return;
			}
			Player owner = Main.player[projectile.owner];
			bool learned = owner.GetModPlayer<ResearchPlayer>().Has(ResearchNodes.TheCogWays);
			extraBounce = learned && CogpunkSets.IsRustedCog(projectile.type);
			// A Cogspring Whip cog inherits the lash's weapon damage. The same bonus must not be applied to it again.
			fromBoostedWeapon = source switch {
				IEntitySource_WithStatsFromItem use => learned && use.Player == owner && IsCogWeapon(use.Item),
				EntitySource_Parent { Entity: Projectile parent } => parent.owner == projectile.owner
					&& parent.TryGetGlobalProjectile(out CogWaysProjectile origin) && origin.fromBoostedWeapon,
				_ => false,
			};
		}

		public override void ModifyHitNPC(Projectile projectile, NPC target, ref NPC.HitModifiers modifiers) {
			if (extraBounce && !fromBoostedWeapon && projectile.friendly && !projectile.hostile) {
				modifiers.SourceDamage *= DamageMultiplier;
			}
		}

		public override void SendExtraAI(Projectile projectile, BitWriter bitWriter, BinaryWriter binaryWriter) {
			if (CogpunkSets.IsRustedCog(projectile.type)) {
				bitWriter.WriteBit(extraBounce);
			}
		}

		public override void ReceiveExtraAI(Projectile projectile, BitReader bitReader, BinaryReader binaryReader) {
			if (CogpunkSets.IsRustedCog(projectile.type)) {
				extraBounce = bitReader.ReadBit();
			}
		}

		internal static int ExtraBounces(Projectile projectile) => projectile.friendly && !projectile.hostile
			&& projectile.TryGetGlobalProjectile(out CogWaysProjectile research) && research.extraBounce ? 1 : 0;
	}
}
