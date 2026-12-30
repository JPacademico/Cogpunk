using Cogpunk.Core.Combat;
using Cogpunk.Content.Junkyard.Items;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Junkyard.Weapons
{
	/// <summary>
	/// Macuahuitl, an obsidian-edged wooden war club: <see cref="Damage"/> a hit, <see cref="UseTime"/> ticks a swing (the
	/// Metal Wrench's 30, faster), the Metal Wrench's 68x68 sprite, its rarity's base crit (<see cref="Core.Combat.RarityCrit"/>:
	/// Green, 6%; 12% until 0.15.0). Since 0.31.0 it slams like the Metal Wrench (<see cref="SlamSwing"/>; user, 2026-12-09:
	/// "the macuhatil weapons should use slam attack animation now (like the wrench)"): lifted overhead and brought down to the
	/// foot line in front, the owner turned to the cursor's side as each swing starts. It swung as a directional sword before.
	/// <para><b>The first cut</b>: the first time the wearer's club strikes an enemy it deals x<see
	/// cref="FirstHitMultiplier"/> (a crit doubles that again: x4), with a crack of obsidian; every later hit on
	/// that enemy is plain. Kept per enemy (the root of a worm's or a boss's linked parts) on the striker's own
	/// client (<see cref="MacuahuitlStruck"/>), which is where vanilla works out a player's melee hits. It is the base of the
	/// <see cref="JadeMacuahuitl"/>.</para>
	/// </summary>
	public class Macuahuitl : CogpunkItem, ISlamWeapon
	{
		public const int Damage = 30;
		public const int UseTime = 25;
		public const float Knockback = 5f;
		public const float FirstHitMultiplier = 2f;
		public const int WoodCost = 20, ObsidianCost = 8, TarCost = 3;

		private static readonly SoundStyle CrackSound = SoundID.Item70 with { Pitch = 0.4f, Volume = 0.6f, PitchVariance = 0.15f };

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs((int)FirstHitMultiplier, (int)(FirstHitMultiplier * 2));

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
			Item.width = 40;
			Item.height = 40;
			Item.value = Item.sellPrice(silver: 40);
			Item.rare = ItemRarityID.Green;
		}

		// the slam. The sprite measured along its diagonal from the corner the game draws it from (game px at scale 1): the
		// wrapped handle and its strap loop to 26 (the hand at 12, the ring pommel behind it), the paddle and its obsidian
		// teeth from 26 to the tip at 91, 15 px either side (Macuahuitl.png, 68 x 68)
		public const float GripFromCorner = 12f, BladeFrom = 26f, BladeTo = 91f, BladeRadius = 15f, HandleRadius = 5f;
		private static readonly SlamShape Shape = new(GripFromCorner, BladeFrom, BladeTo, BladeRadius, GripFromCorner, 0f, HandleRadius, DustID.Obsidian, SlamLook.Ember);

		/// <summary>The slam's shape (<see cref="SlamSwing"/>).</summary>
		public SlamShape Slam => Shape;

		/// <summary>The owner turns to the cursor's side as every swing starts (<see cref="SlamSwing.TurnToCursor"/>).</summary>
		public override bool? UseItem(Player player) {
			SlamSwing.TurnToCursor(player);
			return null;
		}

		/// <summary>The slam (<see cref="SlamSwing.Pose"/>): every side poses it from the synced use; the game still draws the
		/// sprite, the grip in the hand.</summary>
		public override void UseStyle(Player player, Rectangle heldItemFrame) {
			SlamSwing.Pose(player, Shape, player.GetAdjustedItemScale(Item));
		}

		/// <summary>Only while it comes down and recoils: the paddle's bounds (vanilla cuts grass and pots with it); the hits are
		/// <see cref="CanMeleeAttackCollideWithNPC"/>.</summary>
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

		public override void ModifyHitNPC(Player player, NPC target, ref NPC.HitModifiers modifiers) {
			if (!MacuahuitlStruck.Struck(target)) {
				modifiers.SourceDamage *= FirstHitMultiplier;    // a crit doubles the result again: x4
			}
		}

		public override void OnHitNPC(Player player, NPC target, NPC.HitInfo hit, int damageDone) {
			if (MacuahuitlStruck.Mark(target) && !Main.dedServ) {
				SoundEngine.PlaySound(CrackSound, target.Center);
				if (CogpunkClientConfig.RollEffect()) {
					for (int i = 0; i < 8; i++) {                // obsidian chips off the first cut
						if (SafeSpawn.TryNewDust(target.Center - new Vector2(10f), 20, 20, DustID.Obsidian, out Dust chip)) {
							chip.velocity = Main.rand.NextVector2Circular(3f, 3f) - Vector2.UnitY;
							chip.scale = 1.1f;
						}
					}
				}
			}
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddRecipeGroup(RecipeGroupID.Wood, WoodCost)
				.AddIngredient(ItemID.Obsidian, ObsidianCost)
				.AddIngredient<CondensedTar>(TarCost)
				.AddTile(TileID.Anvils)
				.Register();
		}
	}

	/// <summary>
	/// Which enemies this client's player has already cut with the <see cref="Macuahuitl"/>: a flag per NPC (the
	/// root of linked parts), only ever set by the local player's hits (vanilla works out a player's melee hits on
	/// that player's client, so each client keeps its own player's: two club-wielders each get their own first cut).
	/// A new NPC in the slot gets new globals (decompiled <c>NPCLoader.SetDefaults</c> re-creates them through
	/// <c>GlobalLoaderUtils.SetDefaults</c>), so the flag never outlives its enemy.
	/// </summary>
	public sealed class MacuahuitlStruck : GlobalNPC
	{
		public override bool InstancePerEntity => true;

		// Decided after SetDefaults, when friendly is known.
		public override bool AppliesToEntity(NPC entity, bool lateInstantiation) => lateInstantiation && !entity.friendly;

		private bool struck;

		/// <summary>The NPC whose flag counts: the root of a worm's or a boss's parts.</summary>
		private static NPC Root(NPC npc) {
			int root = npc.realLife;
			return root >= 0 && root < Main.maxNPCs && Main.npc[root].active ? Main.npc[root] : npc;
		}

		/// <summary>True if this client's player has already cut <paramref name="npc"/> with the club (or the NPC isn't
		/// tracked, which means no bonus).</summary>
		public static bool Struck(NPC npc) => !Root(npc).TryGetGlobalNPC(out MacuahuitlStruck g) || g.struck;

		/// <summary>Marks <paramref name="npc"/> cut; true if this was the first time.</summary>
		public static bool Mark(NPC npc) {
			if (!Root(npc).TryGetGlobalNPC(out MacuahuitlStruck g) || g.struck) {
				return false;
			}
			g.struck = true;
			return true;
		}
	}
}
