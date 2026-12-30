using Cogpunk.Content.Junkyard.Items;
using Cogpunk.Content.Scrap.Items;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Junkyard.Weapons
{
	/// <summary>
	/// Metal Wrench: a big, slow wrench of polished metal swung like a sword (<see cref="UseTime"/> ticks a swing).
	/// A 72x72 pipe wrench after the user's reference image (a long handle with a hanging hole, the knurled nut, the heel and
	/// hook jaws), drawn anew in 0.92.0 (user: "improve the design of the meatl wrench as it is bellow average"; art/junkyard/make_metal_wrench_art.py);
	/// a swing's hitbox is the
	/// sprite's frame, decompiled <c>Player.ItemCheck_GetMeleeHitbox</c>; the item's own 40x40 is only its hitbox on
	/// the ground, as the Blade of Grass's) that deals +<see cref="MechanicalBonus"/>% to mechanical enemies (<see
	/// cref="CogpunkSets.Mechanical"/>).
	/// <para>It slams (<see cref="SlamSwing"/>, its own code until 0.31.0, now shared with the Macuahuitls): each swing, auto-swing
	/// included, turns the player to the cursor's side as it starts. Its right-click parry was taken off: the parry and riposte live
	/// on in <see cref="MetalWrenchPlayer"/> for a weapon that declares <see cref="IParryWeapon"/>.</para>
	/// </summary>
	public class MetalWrench : CogpunkItem, ISlamWeapon
	{
		public const int Damage = 34;
		public const int UseTime = 30;
		public const int MechanicalBonus = 50;

		// the sprite measured along its diagonal from the handle corner (game px at scale 1; MetalWrench.png): the shaft from
		// 14 px, the jaws from 44 to 78 px, 14 px either side (the reach of the old drawing); held by the corner itself
		public const float ShaftStart = 14f, HeadStart = 44f, HeadEnd = 78f, ShaftBelow = 0f, ShaftRadius = 6f, HeadRadius = 14f;
		private static readonly SlamShape Shape = new(0f, HeadStart, HeadEnd, HeadRadius, ShaftStart, ShaftBelow, ShaftRadius, DustID.Iron, SlamLook.Steel);

		/// <summary>The slam's shape (<see cref="SlamSwing"/>).</summary>
		public SlamShape Slam => Shape;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(MechanicalBonus);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void ModifyItemScale(Player player, ref float scale) => scale *= SwingPose.SwordScale;

		public override void SetDefaults() {
			Item.damage = Damage;
			Item.knockBack = 6.5f;
			Item.DamageType = DamageClass.Melee;
			Item.useStyle = ItemUseStyleID.Swing;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.autoReuse = true;
			Item.UseSound = null;                          // the slam plays its whoosh as it comes down (SlamSwing.Pose)
			Item.width = 40;
			Item.height = 40;
			Item.value = Item.sellPrice(silver: 60);
			Item.rare = ItemRarityID.Orange;
		}

		/// <summary>The owner turns to the cursor's side as every swing starts (<see cref="SlamSwing.TurnToCursor"/>).</summary>
		public override bool? UseItem(Player player) {
			SlamSwing.TurnToCursor(player);
			return null;
		}

		public override void ModifyHitNPC(Player player, NPC target, ref NPC.HitModifiers modifiers) {
			if (CogpunkSets.IsMechanical(target)) {
				modifiers.SourceDamage *= 1f + MechanicalBonus / 100f;
			}
		}

		/// <summary>The slam (<see cref="SlamSwing.Pose"/>): every side poses it from the synced use; clients hear and see the strike.</summary>
		public override void UseStyle(Player player, Rectangle heldItemFrame) {
			SlamSwing.Pose(player, Shape, player.GetAdjustedItemScale(Item));
		}

		/// <summary>Only while it comes down and recoils; the box is the jaws' bounds, the real test is <see cref="CanMeleeAttackCollideWithNPC"/>.</summary>
		public override void UseItemHitbox(Player player, ref Rectangle hitbox, ref bool noHitbox) {
			if (SlamSwing.Hitbox(player, Shape, player.GetAdjustedItemScale(Item), out Rectangle box)) {
				hitbox = box;
			}
			else {
				noHitbox = true;
			}
		}

		/// <summary>The wrench as drawn: the shaft and the jaws as two capsules, swept from the last tick.</summary>
		public override bool? CanMeleeAttackCollideWithNPC(Rectangle meleeAttackHitbox, Player player, NPC target) {
			return SlamSwing.Hits(player, Shape, player.GetAdjustedItemScale(Item), target.Hitbox);
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<PolishedMetal>(22)
				.AddIngredient<CondensedTar>(4)
				.AddIngredient<RustedCog>(19)
				.AddTile(TileID.Anvils)
				.Register();
		}
	}
}
