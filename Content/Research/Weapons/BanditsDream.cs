using System;
using System.Collections.Generic;
using Cogpunk.Content.Mechanist;
using Cogpunk.Content.OldBrassTown.Weapons;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Research.Weapons
{
	/// <summary>
	/// Bandit's Dream, the Sheriff's Revolver with a sabre's blade along its barrel. Its recipe is locked until the
	/// node (the Sheriff's Law Book reveals it).
	/// </summary>
	public class BanditsDream : CogpunkItem, ISteamSkill, IGunbladeSlash
	{
		public const int Damage = 30, UseTime = 23;               // 0.10.0: 34 -> 30 (user, 2026-12-02: "decrease the base damage ... by 4")
		public const int SlashSteamCost = 10;
		public const float SlashMultiplier = 3.0f;                // 0.10.0: 6 -> 4.2 (user, 2026-12-02: the slash "by 30%"); 0.18.0: 4.2 -> 3 (user: 'reduce damage for the right click')
		public const float AimSpread = 1f, ShotSpeed = 16f, MuzzleDistance = 44f;   // the muzzle: 44 px from the hand (the sprite)
		public const int TarCost = 8, BarCost = 10;
		public const int PauseTicks = 10;                         // 0.10.0: 6 -> 10, the faster sweep's 4 ticks: a slash every 18 still

		public int SkillSteamCost => SlashSteamCost;

		int IGunbladeSlash.SlashSteamCost => SlashSteamCost;
		float IGunbladeSlash.SlashMultiplier => SlashMultiplier;
		int IGunbladeSlash.SlashPauseTicks => PauseTicks;
		int IGunbladeSlash.SlashProjectile => ModContent.ProjectileType<BanditsSlash>();

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(GunCylinderPlayer.Chambers, GunCylinderPlayer.ReloadTicks / 60f,
			SlashMultiplier, SlashSteamCost, GunCylinderPlayer.AutoReloadDelay / 60f);

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
			GunCylinderPlayer.Register(Type);                       // its own cylinder, not the revolver's (0.10.0)
			GunRecoil.Register(Type, kickBackPx: 4.5f, kickUpRadians: 0.16f, durationTicks: 13);   // 0.17.0: a gentler kick (user: 'too exagerated')
		}

		public override void SetDefaults() {
			Item.damage = Damage;
			Item.knockBack = 4f;
			Item.DamageType = DamageClass.Ranged;
			Item.useStyle = ItemUseStyleID.Shoot;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.autoReuse = true;
			Item.noMelee = true;
			Item.shoot = ModContent.ProjectileType<SheriffsBullet>();
			Item.shootSpeed = ShotSpeed;
			Item.useAmmo = AmmoID.Bullet;
			Item.UseSound = SoundID.Item41 with { Pitch = -0.2f };
			Item.width = 80;                                        // the sprite: 40 x 15 at 1x
			Item.height = 30;
			Item.value = Item.sellPrice(gold: 6);
			Item.rare = ItemRarityID.LightRed;
		}

		public override bool CanUseItem(Player player) {
			return player.GetModPlayer<GunCylinderPlayer>().CanFire(Type) && player.GetModPlayer<GunbladeSlashPlayer>().SlashTicks <= 0;
		}

		public override Vector2? HoldoutOffset() => new Vector2(-4f, 0f);  // the hand on the frame over the grip

		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			GunCylinderPlayer cylinder = player.GetModPlayer<GunCylinderPlayer>();
			if (cylinder.Rounds(Type) <= 0) {
				return false;
			}
			type = ModContent.ProjectileType<SheriffsBullet>();
			Vector2 direction = velocity.SafeNormalize(Vector2.UnitX * player.direction);
			Vector2 muzzle = direction * MuzzleDistance;
			if (Collision.CanHit(position, 0, 0, position + muzzle, 0, 0)) {
				position += muzzle;
			}
			velocity = velocity.RotatedBy(Main.rand.NextFloat(-1f, 1f) * MathHelper.ToRadians(AimSpread));
			SafeSpawn.TryNewProjectile(source, position, velocity, type, damage, knockback, out _, player.whoAmI);
			cylinder.Fired(Type);
			return false;
		}

		public override void ModifyTooltips(List<TooltipLine> tooltips) {
			SteamSkillTooltip.AddNoTankLine(Mod, tooltips, SlashSteamCost);
			GunCylinderPlayer cylinder = Main.LocalPlayer.GetModPlayer<GunCylinderPlayer>();
			int index = tooltips.FindIndex(static line => line.Mod == "Terraria" && line.Name == "Knockback");
			TooltipLine rounds = new(Mod, "Rounds", Language.GetTextValue("Mods.Cogpunk.Items.SheriffsRevolver.Rounds", cylinder.Rounds(Type), GunCylinderPlayer.Chambers));
			if (index >= 0) {
				tooltips.Insert(index + 1, rounds);
			}
			else {
				tooltips.Add(rounds);
			}
		}

		public override void AddRecipes() {
			CreateRecipe().AddIngredient<SheriffsRevolver>().AddIngredient<Junkyard.Items.CondensedTar>(TarCost)
				.AddRecipeGroup(VanillaRecipeGroups.GoldBar, BarCost).AddTile(TileID.Anvils).Register();
		}
	}

	/// <summary>
	/// The Bandit's Dream's slash: the whole weapon swept through <see cref="Arc"/> radians round the aim in <see
	/// cref="Ticks"/> ticks, blade first, out to <see cref="Reach"/> px (the Volcano's: its 54 px sprite held at arm's
	/// length), eased in and out so it whips through the middle. Each enemy is hit once; every enemy projectile its blade
	/// crosses is cut down (a cut explosive still blows up, 0.27.0: <see cref="SkillCut"/>). A phantom slash follows the
	/// blade (0.10.0): a gold crescent over the sweep's last <see cref="TrailTicks"/> ticks, added
	/// (art/research/make_bandits_slash_art.py, the Cogspring Sword's way). The right click itself is <see
	/// cref="GunbladeSlashPlayer"/>'s, and the sweep, cut and drawing <see cref="GunbladeSlash"/>'s (0.27.0: shared with the
	/// Hellsparkler); these numbers are the Bandit's Dream's own.
	/// <para>0.10.0 (user, 2026-12-02: "increase the speed (motion speed, not use time) of the bandit's dream weapon right
	/// click slash and add a slash phanton trail effect to it"): <see cref="Ticks"/> 12 -> 8, the same arc half again as
	/// fast; <see cref="BanditsDream.PauseTicks"/> takes the 4 ticks, so a slash still comes every 18.</para>
	/// </summary>
	public class BanditsSlash : GunbladeSlash
	{
		public const int Ticks = 8;
		public const float Arc = 2.4f, Reach = 80f, BladeWidth = 16f;
		/// <summary>The sprite's hand hold (2x px) and how far its blade's tip sits above the line from there (radians): the
		/// drawing turns by it so the drawn tip lies on the cutting line.</summary>
		public const float GripX = 8f, GripY = 17f, TipTilt = 0.22f;
		/// <summary>The phantom slash's sheet (make_bandits_slash_art.py): frame k spans (k + 1) * <see cref="TrailStep"/>
		/// behind a blade along +x from its pivot (the hand).</summary>
		public const int TrailFrames = 8, TrailGap = 2, TrailW = 90, TrailH = 82, TrailPivotX = 12, TrailPivotY = 78;
		public const float TrailStep = 12f * MathHelper.Pi / 180f;
		public const int TrailTicks = 3;                          // the sweep it shows
		public const float TrailMin = 0.1f, TrailFull = 0.9f, TrailOpacity = 0.7f;
		public const int HitSamples = 4;                         // blade lines tested across a tick's sweep (0.15 rad apart at most)

		private static Asset<Texture2D> trail;

		public override int SweepTicks => Ticks;
		protected override float SweepArc => Arc;
		protected override float SweepReach => Reach;
		protected override float CutWidth => BladeWidth;
		protected override int CutSamples => HitSamples;
		protected override string WeaponTexture => "Cogpunk/Content/Research/Weapons/BanditsDream";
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
		protected override float TrailStepRadians => TrailStep;
		protected override int TrailSweepTicks => TrailTicks;
		protected override float TrailMinSpan => TrailMin;
		protected override float TrailFullSpan => TrailFull;
		protected override float TrailAlpha => TrailOpacity;
		protected override DamageClass SlashClass => DamageClass.Ranged;

		public override void SetStaticDefaults() {
			if (!Main.dedServ) {
				trail = DepthLayers.RequestOptional("Cogpunk/Content/Research/Weapons/BanditsSlashTrail");
			}
		}

		public override void Unload() {
			trail = null;
		}
	}
}
