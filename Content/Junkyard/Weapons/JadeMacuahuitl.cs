using Cogpunk.Content.Gems;
using Cogpunk.Content.Gems.Items;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Junkyard.Weapons
{
	/// <summary>
	/// Jade Macuahuitl (0.31.0; user, 2026-12-09: "Jade Macuhatil" evolution of macuhatil (makuhatil + jade + bones) dealing
	/// heavy damage with slightly bigger range, aplying jade curse and healing when it hits a jade petrified enemy (10 health per
	/// hit). design referance on image of the prompt"): the Macuahuitl rebuilt with jade teeth on a brass and blued-steel paddle,
	/// slammed like the Metal Wrench (<see cref="SlamSwing"/>).
	/// <list type="bullet">
	/// <item><b>Heavy</b>: <see cref="Damage"/> a hit over <see cref="UseTime"/> ticks (the Macuahuitl's 30 over 25), Orange (7%
	/// crit through <see cref="RarityCrit"/>), against the post-Skeletron melee anchor (Muramasa; docs/balance/weapons.csv).</item>
	/// <item><b>Reach</b>: a 76x76 sprite (the Macuahuitl's 68x68), held by the stem over its lotus pommel: the head ends
	/// <see cref="BladeTo"/> - <see cref="GripFromCorner"/> = 88 px from the hand (the Macuahuitl's 79: +11%), and its longer
	/// reach lands it flatter and further out.</item>
	/// <item><b>The jade curse</b>: every hit lays a stack (<see cref="JadeCurseNPC.Hit"/>: the Jade Staff's rate; the server
	/// counts them, three turn an enemy to jade, six a boss, behind the curse's ward).</item>
	/// <item><b>Jade's mercy</b>: a hit on an enemy already turned to jade heals the wielder <see cref="PetrifiedHeal"/>
	/// (vanilla's <c>Player.Heal</c>: the number shows and message 35 tells the others), judged before this hit's own stack, on
	/// the striker's own client, where vanilla works out a player's melee hits; never off statue spawns, critters or
	/// dummies.</item>
	/// </list>
	/// The Macuahuitl's first-cut doubling is not carried over (my call: the user listed what the evolution does).
	/// </summary>
	public class JadeMacuahuitl : CogpunkItem, ISlamWeapon
	{
		public const int Damage = 61;
		public const int UseTime = 36;
		public const float Knockback = 6.5f;
		public const int PetrifiedHeal = 10;                // "healing when it hits a jade petrified enemy (10 health per hit)"
		public const int JadeCost = 12, BoneCost = 25;       // my call: "makuhatil + jade + bones"

		// the slam. The sprite measured along its diagonal from the corner the game draws it from (game px at scale 1; art
		// s = x - y sits at (2 s + 76) / sqrt 2): the lotus pommel to 15, the hand on the stem just over it, the red wrap and
		// the collar to 37, the guard and the paddle with its jade teeth from 37 to the tip at 103, 14 px either side
		// (JadeMacuahuitl.png, 76 x 76; art/junkyard/make_jade_macuahuitl_art.py)
		public const float GripFromCorner = 15f, BladeFrom = 37f, BladeTo = 103f, BladeRadius = 14f, HandleRadius = 5f;
		private static readonly SlamShape Shape = new(GripFromCorner, BladeFrom, BladeTo, BladeRadius, GripFromCorner, 0f, HandleRadius, DustID.GemEmerald, SlamLook.Jade);

		/// <summary>The slam's shape (<see cref="SlamSwing"/>).</summary>
		public SlamShape Slam => Shape;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(PetrifiedHeal);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void ModifyItemScale(Player player, ref float scale) => scale *= SwingPose.SwordScale;

		public override void SetDefaults() {
			Item.damage = Damage;
			Item.knockBack = Knockback;
			Item.DamageType = DamageClass.Melee;
			Item.useStyle = ItemUseStyleID.Swing;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.autoReuse = true;
			Item.UseSound = null;                          // the slam plays its whoosh as it comes down (SlamSwing.Pose)
			Item.width = 44;
			Item.height = 44;
			Item.value = Item.sellPrice(gold: 1, silver: 50);
			Item.rare = ItemRarityID.Orange;
		}

		/// <summary>The owner turns to the cursor's side as every swing starts (<see cref="SlamSwing.TurnToCursor"/>).</summary>
		public override bool? UseItem(Player player) {
			SlamSwing.TurnToCursor(player);
			return null;
		}

		/// <summary>The slam (<see cref="SlamSwing.Pose"/>): every side poses it from the synced use; the game draws the sprite.</summary>
		public override void UseStyle(Player player, Rectangle heldItemFrame) {
			SlamSwing.Pose(player, Shape, player.GetAdjustedItemScale(Item));
		}

		/// <summary>Only while it comes down and recoils: the paddle's bounds; the hits are <see cref="CanMeleeAttackCollideWithNPC"/>.</summary>
		public override void UseItemHitbox(Player player, ref Rectangle hitbox, ref bool noHitbox) {
			if (SlamSwing.Hitbox(player, Shape, player.GetAdjustedItemScale(Item), out Rectangle box)) {
				hitbox = box;
			}
			else {
				noHitbox = true;
			}
		}

		/// <summary>The club as drawn (the handle and the paddle as two capsules), swept from the last tick.</summary>
		public override bool? CanMeleeAttackCollideWithNPC(Rectangle meleeAttackHitbox, Player player, NPC target) {
			return SlamSwing.Hits(player, Shape, player.GetAdjustedItemScale(Item), target.Hitbox);
		}

		/// <summary>The striker's client: the heal on an enemy already turned to jade (read before this hit's own stack), then the
		/// curse's stack (sent to the server from a client), then jade chips off the strike.</summary>
		public override void OnHitNPC(Player player, NPC target, NPC.HitInfo hit, int damageDone) {
			if (player.whoAmI == Main.myPlayer && JadeCurseNPC.Petrified(target) && CountsForMercy(target) && !player.dead) {
				player.Heal(PetrifiedHeal);
			}
			JadeCurseNPC.Hit(target);
			if (Main.dedServ || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			for (int i = 0; i < 6; i++) {
				if (SafeSpawn.TryNewDust(target.position, target.width, target.height, DustID.GemEmerald, out Dust shard)) {
					shard.velocity = Main.rand.NextVector2Circular(2.5f, 2.5f) - Vector2.UnitY;
					shard.noGravity = true;
				}
			}
		}

		/// <summary>A real enemy: not a statue spawn, a critter, a friendly NPC or a dummy.</summary>
		private static bool CountsForMercy(NPC target) {
			return target != null && !target.SpawnedFromStatue && !target.friendly && !target.CountsAsACritter && !target.immortal
				&& target.lifeMax > 5;
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<Macuahuitl>()
				.AddIngredient<Jade>(JadeCost)
				.AddIngredient(ItemID.Bone, BoneCost)
				.AddTile(TileID.Anvils)
				.Register();
		}
	}
}
