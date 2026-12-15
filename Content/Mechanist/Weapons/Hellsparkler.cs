using System.Collections.Generic;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Weapons
{
	/// <summary>
	/// Hellsparkler (0.27.0, user, 2026-12-08: "a new weapon that is a direct upgrade of the sparkler for hardmode. it should
	/// be crafted using sparkler + cobalt and hellbars. It should shoot a burst of 5 sparks with a slightly better fire rate
	/// (and hardmode intended damage) than sparkler and perform a slash with the right click (just like bandit's dream) that
	/// destroy enemy projectiles and cost 10 steam", with a reference picture): a spark blunderbuss with a bayonet
	/// (art/mechanist/make_hellsparkler_art.py). Its flintlock cock is the Sparkler's striker hammer (<see
	/// cref="SparklerLayer"/> draws its four beats and the lantern's glow): each strike blasts <see cref="SparkCount"/> Wand of
	/// Sparking sparks across a <see cref="SpreadDegrees"/>-degree cone for <see cref="Cost"/> steam (<see
	/// cref="Sparkler.ShowerSparks"/>, the Sparkler's own shower). The right click is the Bandit's Dream's slash made with the
	/// bayonet (<see cref="HellsparklerSlash"/>, <see cref="GunbladeSlashPlayer"/>): <see cref="SlashMultiplier"/>x the
	/// weapon's damage for <see cref="SlashSteamCost"/> steam, cutting down enemy projectiles (a cut explosive still blows up,
	/// <see cref="SkillCut"/>). Balance: docs/balance/weapons.csv (Breaker Blade anchor; the Shotgun for the spread).
	/// </summary>
	public class Hellsparkler : MechanistWeapon, IGunbladeSlash, ISteamSkill
	{
		public const int Cost = 8;
		public const int Damage = 26;
		public const int SparkCount = 5;
		public const int UseTime = 42;                            // the Sparkler 48: "a slightly better fire rate"
		public const float SpreadDegrees = 30f;
		public const float ShotSpeed = 8f, Knockback = 3f;
		public const int SpriteWidth = 68, SpriteHeight = 32;
		/// <summary>From the hand to the bore along the aim, and how far the bore sits above that line (the 68 x 32 sprite: 55 px
		/// out, 7 up from the frame's middle minus the holdout's 1 down).</summary>
		public const float MuzzleForward = 55f, MuzzleUp = 6f;
		public const int LocalImmunityTicks = 15;
		public const int CobaltCost = 10, HellstoneCost = 10;
		public const int SlashSteamCost = 10;
		public const float SlashMultiplier = 3.0f;                // the Bandit's Dream's
		public const int PauseTicks = 10;                         // firing lock after the sweep

		/// <summary>The held sprite's pivot: 8 px into the 68 x 32 frame (the grip), 1 px under its middle.</summary>
		public static readonly Vector2 Holdout = new(-8f, 1f);

		public override decimal SteamCost => Cost;

		public int SkillSteamCost => SlashSteamCost;

		int IGunbladeSlash.SlashSteamCost => SlashSteamCost;
		float IGunbladeSlash.SlashMultiplier => SlashMultiplier;
		int IGunbladeSlash.SlashPauseTicks => PauseTicks;
		int IGunbladeSlash.SlashProjectile => ModContent.ProjectileType<HellsparklerSlash>();

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(SparkCount, SlashSteamCost, GunbladeSlashPlayer.SlashCooldownTicks / 60);

		public override void SetDefaults() {
			Item.damage = Damage;
			Item.knockBack = Knockback;
			Item.DamageType = ModContent.GetInstance<MechanistDamage>();
			Item.useStyle = ItemUseStyleID.Shoot;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.autoReuse = true;
			Item.noMelee = true;
			Item.noUseGraphic = true;                             // SparklerLayer draws the cock's strike and the lantern's glow
			Item.UseSound = SoundID.Item36 with { Pitch = -0.15f, Volume = 0.9f };
			Item.shoot = ProjectileID.WandOfSparkingSpark;
			Item.shootSpeed = ShotSpeed;
			Item.width = SpriteWidth;
			Item.height = SpriteHeight;
			Item.value = Item.sellPrice(gold: 2);
			Item.rare = ItemRarityID.LightRed;
		}

		/// <summary>The gun waits out a slash (and its pause).</summary>
		protected override bool CanUseMechanist(Player player) => player.GetModPlayer<GunbladeSlashPlayer>().SlashTicks <= 0;

		public override Vector2? HoldoutOffset() => Holdout;

		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			Vector2 dir = velocity.SafeNormalize(Vector2.UnitX * player.direction);
			Vector2 up = dir.RotatedBy(-MathHelper.PiOver2 * player.direction) * player.gravDir;
			Sparkler.ShowerSparks(player, source, position, dir, dir * MuzzleForward + up * MuzzleUp, velocity.Length(), SparkCount,
				SpreadDegrees, damage, knockback, LocalImmunityTicks, 8);
			return false;
		}

		public override void ModifyTooltips(List<TooltipLine> tooltips) {
			base.ModifyTooltips(tooltips);
			if (!tooltips.Exists(static line => line.Name == "NoTank")) {
				SteamSkillTooltip.AddNoTankLine(Mod, tooltips, SlashSteamCost, this);
			}
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<Sparkler>()
				.AddRecipeGroup(VanillaRecipeGroups.CobaltBar, CobaltCost)
				.AddIngredient(ItemID.HellstoneBar, HellstoneCost)
				.AddTile(TileID.Anvils)
				.Register();
		}
	}

	/// <summary>
	/// The Hellsparkler's slash: the Bandit's Dream's (<see cref="GunbladeSlash"/>: the same 8-tick eased sweep through 2.4
	/// radians, one hit an enemy, enemy projectiles cut by <see cref="SkillCut"/>'s rule), made with the bayonet: the
	/// blunderbuss turned about its grip so the bayonet's tip runs on the cutting line, out to <see cref="Reach"/> px, a violet
	/// phantom slash behind it (an Aether crescent: a friendly effect, SKILL D3) and the lantern glowing. Mechanist damage.
	/// Numbers from make_hellsparkler_art.py.
	/// </summary>
	public class HellsparklerSlash : GunbladeSlash
	{
		public const int Ticks = 8;
		public const float Arc = 2.4f, Reach = 66f, BladeWidth = 18f;
		/// <summary>The sprite's hand hold (game px) and how far the bayonet's tip sits above the line from there (radians).</summary>
		public const float GripX = 8f, GripY = 18f, TipTilt = 0.017f;
		/// <summary>HellsparklerSlashTrail.png: frame k spans (k + 1) * 12 degrees behind a blade along +x from its pivot.</summary>
		public const int TrailFrames = 8, TrailGap = 2, TrailW = 76, TrailH = 68, TrailPivotX = 12, TrailPivotY = 64;
		public const int GlowFrame = 3;                           // the held glow sheet's Poised beat: the item sprite's own pose

		private static Asset<Texture2D> trail;
		private static Asset<Texture2D> glow;

		public override int SweepTicks => Ticks;
		protected override float SweepArc => Arc;
		protected override float SweepReach => Reach;
		protected override float CutWidth => BladeWidth;
		protected override string WeaponTexture => "Cogpunk/Content/Mechanist/Weapons/Hellsparkler";
		protected override float HoldX => GripX;
		protected override float HoldY => GripY;
		protected override float DrawTilt => TipTilt;
		protected override Asset<Texture2D> TrailSheet => trail;
		protected override int TrailSheetFrames => TrailFrames;
		protected override int TrailSheetGap => TrailGap;
		protected override int TrailFrameW => TrailW;
		protected override int TrailFrameH => TrailH;
		protected override int TrailPivotXPx => TrailPivotX;
		protected override int TrailPivotYPx => TrailPivotY;
		protected override DamageClass SlashClass => ModContent.GetInstance<MechanistDamage>();
		protected override int SweepDust => DustID.PurpleTorch;
		public override SoundStyle SwingSound => SoundID.Item71 with { Pitch = -0.05f, Volume = 0.85f };

		public override void SetStaticDefaults() {
			if (!Main.dedServ) {
				trail = DepthLayers.RequestOptional("Cogpunk/Content/Mechanist/Weapons/HellsparklerSlashTrail");
				glow = DepthLayers.RequestOptional("Cogpunk/Content/Mechanist/Weapons/Hellsparkler_Held_Glow");
			}
		}

		public override void Unload() {
			trail = null;
			glow = null;
		}

		/// <summary>The lantern and the gem, full-bright over the turned weapon (the held glow sheet's Poised beat).</summary>
		protected override void PostDrawWeapon(Texture2D texture, Vector2 hand, float rotation, Vector2 origin, SpriteEffects fx) {
			if (glow is not { IsLoaded: true }) {
				return;
			}
			Rectangle source = new(0, GlowFrame * (texture.Height + 2), texture.Width, texture.Height);
			if (source.Bottom > glow.Value.Height) {
				return;
			}
			Main.EntitySpriteDraw(glow.Value, hand, source, Color.White, rotation, origin, 1f, fx);
		}
	}
}
