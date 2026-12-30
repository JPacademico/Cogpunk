using System;
using System.Collections.Generic;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Research.Summons
{
	/// <summary>
	/// The Jade Coin, an artifact (0.19.0, user: "update the jade coin (but keep the design as it is) as now it should be a
	/// artifact summon weapon obtained via a new secret quest called "make a wish""): a platinum coin thrown into Coghaven's koi
	/// pond turns into it, once a world (<see cref="Coghaven.MakeAWishSystem"/>). Until then it was crafted once the research
	/// node Jade Menagerie was unlocked (retired; its knowledge point refunded). It calls only jade bats until its artifact
	/// chain grows its spirits further (<see cref="JadeSpirit.StagesFor"/>: Jademancy 1, the beetle; Jademancy 2, the golem's
	/// arm; since 0.34.0 the Jade Loong or the Jade Behemoth).
	/// <para>Built as vanilla's Abigail's Flower (decompiled 1.4.4: every use makes an invisible counter, projectile
	/// 970, that takes the minion slot, and one visible Abigail, 963, with no slot of her own, grows with the
	/// counters): every use makes a <see cref="JadeCoinCounter"/> (one slot); the visible <see cref="JadeSpirit"/>s
	/// take none, and spirit k shows the forms its artifact chain has taught (<see cref="JadeSpirit.FormOf"/>): with the bat
	/// alone every use calls a new bat; with the beetle, every second use; with the golem's arm, every third. Freeing a slot (vanilla sacrifices the oldest
	/// counter when another minion needs it) takes the youngest spirit a form back.</para>
	/// </summary>
	public class JadeCoin : CogpunkItem
	{
		public const int Damage = 15, UseTime = 36, ManaCost = 10;          // 0.19.0: 18 -> 15 (the forms rebalanced: JadeSpirit.FormDamage)

		public override void SetStaticDefaults() {
			ItemID.Sets.GamepadWholeScreenUseRange[Type] = true;
			ItemID.Sets.LockOnIgnoresCollision[Type] = true;
			ItemID.Sets.StaffMinionSlotsRequired[Type] = JadeCoinCounter.MinionSlots;
			Item.ResearchUnlockCount = 0;                       // an artifact: never duplicated in Journey mode
			Core.Systems.CogpunkSets.Artifact[Type] = true;
		}

		public override void SetDefaults() {
			Item.damage = Damage;
			Item.knockBack = 2f;
			Item.mana = ManaCost;
			Item.DamageType = DamageClass.Summon;
			Item.useStyle = ItemUseStyleID.HoldUp;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.UseSound = SoundID.Item44;
			Item.autoReuse = true;
			Item.noMelee = true;
			Item.buffType = ModContent.BuffType<JadeCoinBuff>();
			Item.shoot = ModContent.ProjectileType<JadeCoinCounter>();
			Item.width = 40;
			Item.height = 40;
			Item.value = Item.buyPrice(platinum: 1);          // a platinum coin once (an artifact: never sold; the value only shows)
			Item.rare = ModContent.RarityType<Artifacts.ArtifactRarity>();
		}

		public override void ModifyShootStats(Player player, ref Vector2 position, ref Vector2 velocity, ref int type, ref int damage, ref float knockback) {
			position = player.Center;                         // the counter rides on its owner
			velocity = Vector2.Zero;
		}

		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			player.AddBuff(Item.buffType, 2);
			int counters = player.ownedProjectileCounts[type];
			if (SafeSpawn.TryNewProjectile(source, position, Vector2.Zero, type, damage, knockback, out Projectile counter, player.whoAmI)) {
				counter.originalDamage = Item.damage;
				JadeSpirit.EnsureSpirits(player, source, counters + 1, Item.damage);
			}
			return false;
		}

		// Summon damage hides vanilla's crit line (SummonDamageClass), but the spirits crit: shown as vanilla words it
		// (Lang.tip[41]), after the damage line, as the Mice-bot does.
		public override void ModifyTooltips(List<TooltipLine> tooltips) {
			int index = tooltips.FindIndex(static line => line.Mod == "Terraria" && line.Name == "Damage");
			if (index < 0) {
				return;
			}
			int crit = Main.LocalPlayer.GetWeaponCrit(Item);
			tooltips.Insert(index + 1, new TooltipLine(Mod, "CritChance", crit + Lang.tip[41].Value));
		}

	}

	/// <summary>The Jade Coin's buff: kept while any counter lives (as every minion buff).</summary>
	public class JadeCoinBuff : CogpunkBuff
	{
		public override void SetStaticDefaults() {
			Main.buffNoSave[Type] = true;
			Main.buffNoTimeDisplay[Type] = true;
		}

		public override void Update(Player player, ref int buffIndex) {
			if (player.ownedProjectileCounts[ModContent.ProjectileType<JadeCoinCounter>()] > 0) {
				player.buffTime[buffIndex] = 18000;
			}
			else {
				player.DelBuff(buffIndex);
				buffIndex--;
			}
		}
	}

	/// <summary>
	/// One use of the Jade Coin: an invisible counter on its owner that holds one minion slot (vanilla's Abigail counter,
	/// decompiled 1.4.4 type 970: hidden, no damage, sacrificed first when a new minion needs room). The spirits read how
	/// many there are.
	/// </summary>
	public class JadeCoinCounter : CogpunkProjectile
	{
		public const float MinionSlots = 1f;

		public override string Texture => "Cogpunk/Content/Research/Summons/JadeCoin";

		public override void SetStaticDefaults() {
			Main.projPet[Type] = true;                        // vanilla frees slots only from "pet" minions
			ProjectileID.Sets.MinionSacrificable[Type] = true;
		}

		public override void SetDefaults() {
			Projectile.width = 10;
			Projectile.height = 10;
			Projectile.friendly = false;
			Projectile.minion = true;
			Projectile.minionSlots = MinionSlots;
			Projectile.DamageType = DamageClass.Summon;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.netImportant = true;
			Projectile.hide = true;
			Projectile.timeLeft = 60;
		}

		public override bool? CanCutTiles() => false;

		public override bool? CanDamage() => false;

		public override void AI() {
			if (Projectile.owner < 0 || Projectile.owner >= Main.maxPlayers) {
				Projectile.Kill();
				return;
			}
			Player owner = Main.player[Projectile.owner];
			int buff = ModContent.BuffType<JadeCoinBuff>();
			if (!owner.active || owner.dead) {
				owner.ClearBuff(buff);
				return;
			}
			if (owner.HasBuff(buff)) {
				Projectile.timeLeft = 2;
			}
			Projectile.Center = owner.Center;
			Projectile.velocity = Vector2.Zero;
		}

		public override bool PreDraw(ref Color lightColor) => false;
	}

	/// <summary>
	/// The owner's counters, for the spirits: how strong the coin that made them was (the highest <c>originalDamage</c>, as
	/// vanilla keeps <c>highestAbigailCounterOriginalDamage</c>), counted once a tick per player that has any; and, on the
	/// owner's client, a spirit that went missing (a counter with no spirit to show it) is called back every
	/// <see cref="RefillTicks"/> ticks.
	/// </summary>
	public class JadeCoinPlayer : ModPlayer
	{
		public const int RefillTicks = 30;

		/// <summary>The strongest counter's base damage (0 with none).</summary>
		public int CounterDamage { get; private set; }

		private int refill;

		public override void PostUpdate() {
			int type = ModContent.ProjectileType<JadeCoinCounter>();
			int counters = Player.ownedProjectileCounts[type];
			if (counters <= 0) {
				CounterDamage = 0;
				return;
			}
			int best = 0;
			foreach (Projectile p in Main.ActiveProjectiles) {
				if (p.owner == Player.whoAmI && p.type == type && p.originalDamage > best) {
					best = p.originalDamage;
				}
			}
			CounterDamage = best > 0 ? best : JadeCoin.Damage;
			if (Player.whoAmI == Main.myPlayer && ++refill >= RefillTicks) {
				refill = 0;
				JadeSpirit.EnsureSpirits(Player, Player.GetSource_Misc("JadeCoin"), counters, -1);
			}
		}
	}
}
