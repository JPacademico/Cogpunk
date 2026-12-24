using System;
using Cogpunk.Content.Mechanist;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Dungeon.Weapons
{
	/// <summary>
	/// The Bag of Cogs (0.17.0, user: "a new mage weapon called "bag of cogs" it should shoot a burst of 5 bouncing rusted
	/// cog projectiles at once (with gravity/drop off) with varying sizes (50% bigger or 50% smaller, at random). It should
	/// cost 15 mana and deal 37 damage. It should have a chance to spawn on dungeon chests (not on the biome key hardmode
	/// ones). Smaller cogs deal less damage but are quicker and big cogs deal more damage but are slower. it should aply
	/// tetanus").
	/// <para>A use throws <see cref="Cogs"/> rusted cogs in a fan (<see cref="Spread"/>), each of a random size from half to
	/// one and a half of the middle one (<see cref="BagOfCogsCog.Sizes"/>, five drawn sizes): its damage is the size times
	/// <see cref="Damage"/> and its speed falls as it grows (<see cref="BagOfCogsCog.SpeedFor"/>). They fall under gravity,
	/// bounce off three walls and break on the first enemy, giving it Tetanus (<see cref="Core.Systems.CogpunkSets.RustedCog"/>).
	/// Found in 1 in <see cref="ChestOneIn"/> of the Dungeon's Locked Gold Chests (as each of vanilla's main items is: 1 in 7),
	/// an extra item, never in the biome chests (<see cref="DungeonChests"/>).</para>
	/// <para>The owner rolls the sizes and spawns the cogs in <see cref="Shoot"/> (the size rides <c>ai[1]</c>).</para>
	/// <para>0.17.1 (user: "nerf bag of cogs damage to 34"): 34 damage, 37 before.</para>
	/// <para>0.69.0 (user: "make the bag of cogs a mechanist weapon instead of a mage one"): Mechanist damage, and <see cref="Steam"/> steam a
	/// burst in the place of its 15 mana (my call: what the Cog-launcher, its tier's other cog thrower, spends in the same time).</para>
	/// </summary>
	public class BagOfCogs : MechanistWeapon
	{
		public const int Damage = 34, Steam = 8, UseTime = 50, Cogs = 5;   // 0.17.1 (user: 'nerf bag of cogs damage to 34'; 37 before)
		public const float ShootSpeed = 8.5f, Spread = 0.36f, Knockback = 3f;   // the fan: radians from the first cog to the last
		public const int ChestOneIn = 7;

		public override decimal SteamCost => Steam;

		public override void SetDefaults() {
			Item.damage = Damage;
			Item.DamageType = ModContent.GetInstance<MechanistDamage>();
			Item.knockBack = Knockback;
			Item.useStyle = ItemUseStyleID.Shoot;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.autoReuse = true;
			Item.noMelee = true;
			Item.UseSound = SoundID.Item1 with { Pitch = -0.4f, Volume = 0.8f };
			Item.shoot = ModContent.ProjectileType<BagOfCogsCog>();
			Item.shootSpeed = ShootSpeed;
			Item.width = 32;
			Item.height = 32;
			Item.value = Item.sellPrice(gold: 1, silver: 75);              // Magic Missile's, its chest-mate
			Item.rare = ItemRarityID.Green;
		}

		public override Vector2? HoldoutOffset() => new Vector2(-4f, 2f);

		/// <summary>The owner: five cogs fanned round the aim, each its own size (damage up, speed down as it grows), a little
		/// jitter in their angle and speed so the burst spreads like a shaken bag.</summary>
		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage,
			float knockback) {
			Vector2 aim = velocity.SafeNormalize(Vector2.UnitX * player.direction);
			Vector2 mouth = aim * 18f;
			if (Collision.CanHit(position, 0, 0, position + mouth, 0, 0)) {
				position += mouth;
			}
			for (int k = 0; k < Cogs; k++) {
				int size = Main.rand.Next(BagOfCogsCog.Sizes);
				float angle = (k - (Cogs - 1) * 0.5f) * (Spread / (Cogs - 1)) + Main.rand.NextFloat(-0.04f, 0.04f);
				float speed = Item.shootSpeed * BagOfCogsCog.SpeedFor(size) * Main.rand.NextFloat(0.93f, 1.07f);
				int hit = Math.Max(1, (int)Math.Round(damage * BagOfCogsCog.DamageFor(size)));
				SafeSpawn.TryNewProjectile(source, position, aim.RotatedBy(angle) * speed, type, hit, knockback, out _, player.whoAmI, 0f, size);
			}
			return false;
		}
	}
}
