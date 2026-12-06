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
	/// Macuahuitl, an obsidian-edged wooden war club. Swung like a sword: <see cref="Damage"/> a hit, <see
	/// cref="UseTime"/> ticks a swing (the Metal Wrench's 30, faster), the Metal Wrench's 68x68 sprite (a swing
	/// reaches as far as its sprite's frame, decompiled <c>Player.ItemCheck_GetMeleeHitbox</c>), its rarity's base crit
	/// (<see cref="Core.Combat.RarityCrit"/>: Green, 6%; 12% until 0.15.0).
	/// <para><b>The first cut</b>: the first time the wearer's club strikes an enemy it deals x<see
	/// cref="FirstHitMultiplier"/> (a crit doubles that again: x4), with a crack of obsidian; every later hit on
	/// that enemy is plain. Kept per enemy (the root of a worm's or a boss's linked parts) on the striker's own
	/// client (<see cref="MacuahuitlStruck"/>), which is where vanilla works out a player's melee hits. The future
	/// weapon it is a material for will list it in its recipe (tModLoader marks recipe ingredients as materials
	/// itself).</para>
	/// </summary>
	public class Macuahuitl : CogpunkItem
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
			Item.UseSound = SoundID.Item1;
			Item.width = 40;
			Item.height = 40;
			Item.value = Item.sellPrice(silver: 40);
			Item.rare = ItemRarityID.Green;
		}

		// the swing. The sprite measured along its diagonal from the corner the game draws it from (game px at scale
		// 1): the wrapped handle and its strap loop to 26, the paddle and its obsidian teeth from 26 to the tip at 91,
		// 15 px either side (Macuahuitl.png, 68 x 68)
		public const float GripFromCorner = 12f, BladeFrom = 26f, BladeTo = 91f, BladeRadius = 15f;

		/// <summary>Vanilla's arc turned to the cursor (<see cref="DirectionalSwing"/>): the wielder turned to the cursor's side as
		/// each swing starts, the arm along the blade, the grip in the hand; the game still draws the sprite. Every side, from the
		/// synced use and aim.</summary>
		public override void UseStyle(Player player, Rectangle heldItemFrame) {
			float aim = DirectionalSwing.Aim(player);
			DirectionalSwing.PoseHeld(player, DirectionalSwing.VanillaArc(DirectionalSwing.Done(player)) + aim, GripFromCorner,
				player.GetAdjustedItemScale(Item));
			DirectionalSwing.Note(player);
		}

		/// <summary>The drawn blade's bounds (vanilla cuts grass and pots with it); the hits are <see cref="CanMeleeAttackCollideWithNPC"/>.</summary>
		public override void UseItemHitbox(Player player, ref Rectangle hitbox, ref bool noHitbox) {
			float scale = player.GetAdjustedItemScale(Item);
			if (DirectionalSwing.HeldBladeBounds(player, BladeFrom * scale, BladeTo * scale, BladeRadius * scale, out Rectangle bounds)) {
				hitbox = bounds;
			}
			else {
				noHitbox = true;
			}
		}

		/// <summary>The blade as drawn, swept from the last tick.</summary>
		public override bool? CanMeleeAttackCollideWithNPC(Rectangle meleeAttackHitbox, Player player, NPC target) {
			float scale = player.GetAdjustedItemScale(Item);
			return DirectionalSwing.HeldBladeSweepHits(player, BladeFrom * scale, BladeTo * scale, BladeRadius * scale, target.Hitbox);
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
