using System;
using System.Collections.Generic;
using Cogpunk.Core.Combat;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Dungeon.Weapons
{
	/// <summary>
	/// Vanilla's Paladin's Hammer strikes half with iron and half with faith (0.91.0, user: "make so the paladin hammer deals half of its damage as holy damage (scaling with melee damage)"). The thrown
	/// hammer keeps half of its blow, melee as ever; the other half lands with it as a holy strike of its own (<see cref="HolyDamageClass"/>): past any defense, a tenth more on the undead. Both come from
	/// the hammer's own damage, so whatever raises melee damage raises both alike, and a critical blow doubles both.
	/// </summary>
	public sealed class PaladinsHammer : GlobalProjectile
	{
		public const float HolyShare = 0.5f;

		public override bool AppliesToEntity(Projectile entity, bool lateInstantiation) => entity.type == ProjectileID.PaladinsHammerFriendly;

		public override void ModifyHitNPC(Projectile projectile, NPC target, ref NPC.HitModifiers modifiers) => modifiers.SourceDamage *= 1f - HolyShare;

		/// <summary>The thrower's client. What the iron half was worth before the enemy's defense is what the holy half is worth after it.</summary>
		public override void OnHitNPC(Projectile projectile, NPC target, NPC.HitInfo hit, int damageDone) {
			float holy = hit.SourceDamage * (HolyShare / (1f - HolyShare)) * (hit.Crit ? 2f : 1f);
			HolyDamageClass.Strike(target, (int)MathF.Round(holy), hit.HitDirection);
		}
	}

	/// <summary>What its tooltip says about it.</summary>
	public sealed class PaladinsHammerTooltip : GlobalItem
	{
		private static LocalizedText line;

		public override bool AppliesToEntity(Item entity, bool lateInstantiation) => entity.type == ItemID.PaladinsHammer;

		public override void SetStaticDefaults() => line = Language.GetOrRegister("Mods.Cogpunk.Elements.HalfHoly");

		public override void Unload() => line = null;

		public override void ModifyTooltips(Item item, List<TooltipLine> tooltips) => ElementTooltip.Add(tooltips, Mod, "Element", line?.Format(Elements.WeaknessPercent), ElementTooltip.Holy);
	}
}
