using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Desert.Weapons
{
	/// <summary>
	/// Cacti Whip (0.38.0, user, 2026-12-14: "add a new whip that has a small chance to be fished from the oasis called "cacti whip"
	/// (the chance is lower when one has already been fished). it should be as strong as tar whip and shoot cactus spikes when
	/// hitting an enemy"): a braided cactus stem, spines and all, a flower for its tip. The Tar Whip's numbers (<see
	/// cref="Junkyard.Weapons.TarWhip"/>: <see cref="Damage"/>, its knockback, speed and range, a <see
	/// cref="CactiWhipDebuff.TagDamage"/> tag, -10% a further enemy); each of the first <see cref="CactiWhipProjectile.SpikeHits"/>
	/// enemies a lash strikes throws <see cref="CactiWhipProjectile.SpikeCount"/> cactus spikes on through it (<see
	/// cref="CactiWhipSpike"/>, <see cref="CactiWhipProjectile.SpikeDamagePercent"/>% of the lash's damage each). Fished in the
	/// Desert's surface water (<see cref="CactiWhipFishing"/>); no recipe.
	/// </summary>
	public class CactiWhip : CogpunkItem
	{
		public const int Damage = Junkyard.Weapons.TarWhip.Damage;     // "as strong as tar whip": 35
		public const float Knockback = Junkyard.Weapons.TarWhip.Knockback;
		public const float ShootSpeed = Junkyard.Weapons.TarWhip.ShootSpeed;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(CactiWhipDebuff.TagDamage, CactiWhipProjectile.SpikeCount);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.DefaultToWhip(ModContent.ProjectileType<CactiWhipProjectile>(), Damage, Knockback, ShootSpeed);
			Item.width = 32;
			Item.height = 32;
			Item.value = Item.sellPrice(gold: 2);
			Item.rare = ItemRarityID.Orange;
		}

		public override bool MeleePrefix() => true;
	}

	/// <summary>The Cacti Whip's tag (<see cref="DesertWhipTags"/>): +<see cref="TagDamage"/> to minion and sentry hits, the Tar Whip's.</summary>
	public class CactiWhipDebuff : CogpunkBuff
	{
		public const int TagDamage = 7;
		public const int TagTicks = 240;

		public override void SetStaticDefaults() {
			BuffID.Sets.IsATagBuff[Type] = true;
		}
	}
}
