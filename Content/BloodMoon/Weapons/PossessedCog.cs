using Cogpunk.Content.BloodMoon.Projectiles;
using Cogpunk.Core.Templates;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.BloodMoon.Weapons
{
	/// <summary>
	/// Possessed Cog, the Mechromancer's drop (a Hardmode one since 0.18.0, user: "make so "possessed cog" is a hardmode drop
	/// from mechromancer ... Also increase the damage to fit better with the state of the game": 17 -> 28, Light Red). Thrown and steered like any yoyo (vanilla's yoyo AI, ExampleMod
	/// 1.4.4's ExampleYoyo), but its spinning cog grinds straight through enemies instead of being knocked back off
	/// them: it keeps cutting every enemy it overlaps, each at most once every <see
	/// cref="PossessedCogYoyo.HitCooldown"/> ticks (<see cref="PossessedCogYoyo"/>).
	/// </summary>
	public class PossessedCog : CogpunkItem
	{
		public const int Damage = 28;                            // 0.18.0: 17 -> 28 (the Amarok's single-target pace)
		public const float Knockback = 2f;                       // a weak push: it stays in the enemy it grinds
		public const int UseTime = 25;                           // every vanilla yoyo's (ExampleMod 1.4.4)
		public const float ShootSpeed = 16f;

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
			ItemID.Sets.Yoyo[Type] = true;                        // vanilla's yoyo set: gamepad range, the Combinator's yoyo rules
			ItemID.Sets.GamepadExtraRange[Type] = 12;             // between the Valor's 10 and the Yelets' 13 (ExampleMod's notes)
			ItemID.Sets.GamepadSmartQuickReach[Type] = true;
		}

		public override void SetDefaults() {
			Item.width = 28;
			Item.height = 28;
			Item.useStyle = ItemUseStyleID.Shoot;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.noMelee = true;
			Item.noUseGraphic = true;
			Item.UseSound = SoundID.Item1;
			Item.damage = Damage;
			Item.DamageType = DamageClass.MeleeNoSpeed;
			Item.knockBack = Knockback;
			Item.channel = true;
			Item.rare = ItemRarityID.LightRed;                       // 0.18.0: a Hardmode drop (Green before)
			Item.value = Item.sellPrice(gold: 4);                    // the early Hardmode yoyos' (Amarok, Hel-Fire: 4 gold)
			Item.shoot = ModContent.ProjectileType<PossessedCogYoyo>();
			Item.shootSpeed = ShootSpeed;
		}
	}
}
