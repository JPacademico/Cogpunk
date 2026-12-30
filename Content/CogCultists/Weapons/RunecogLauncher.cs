using System;
using System.Collections.Generic;
using Cogpunk.Content.CogCultists.Items;
using Cogpunk.Content.Dungeon.Weapons;
using Cogpunk.Content.Mechanist;
using Cogpunk.Content.Mechanist.Weapons;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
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

namespace Cogpunk.Content.CogCultists.Weapons
{
	/// <summary>
	/// Runecog Launcher, the Mechanist's weapon of the Enchanted Cog (0.83.0, <see cref="RuneCogs"/>): the Cog-launcher with an Enchanted Cog in its cup. The cog bounces off walls and
	/// enemies as its parent's, but at every bounce it knows where to go, and its shooter can take it out of the air again, and half of its steam with it (<see cref="RunecogLauncherCog"/>).
	/// <para>Anchor since 0.85.0: far-range (D3 rule 10), so the ranged weapons of the tier, the Adamantite and the Titanium Repeater.</para>
	/// </summary>
	public class RunecogLauncher : MechanistWeapon, IHeldGlow, ICombinatorPassives
	{
		public const int Cost = 6, Damage = 60, UseTime = 24;
		/// <summary>Of the steam a shot cost, what its cog gives back when it is caught.</summary>
		public const decimal Refund = 0.5m;
		public const float ShotSpeed = 14.5f, MuzzleDistance = 38f;

		public override decimal SteamCost => Cost;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(RunecogLauncherCog.MaxBounces);

		public override void SetDefaults() {
			Item.damage = Damage;
			Item.knockBack = 4.5f;
			Item.DamageType = ModContent.GetInstance<MechanistDamage>();
			Item.useStyle = ItemUseStyleID.Shoot;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.autoReuse = true;
			Item.noMelee = true;
			Item.noUseGraphic = true;                              // RunecogLauncherLayer draws it
			Item.UseSound = SoundID.Item61 with { Pitch = 0.4f, Volume = 0.8f };
			Item.shoot = ModContent.ProjectileType<RunecogLauncherCog>();
			Item.shootSpeed = ShotSpeed;
			Item.width = 68;
			Item.height = RunecogLauncherData.ItemHeight;
			Item.value = Item.sellPrice(gold: 3);
			Item.rare = ItemRarityID.LightRed;
		}

		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			Vector2 muzzle = velocity.SafeNormalize(Vector2.UnitX * player.direction) * MuzzleDistance;
			if (Collision.CanHit(position, 0, 0, position + muzzle, 0, 0)) {
				position += muzzle;
			}
			float back = (float)(player.GetModPlayer<SteamPlayer>().SteamForUse(Item) * Refund);
			SafeSpawn.TryNewProjectile(source, position, velocity, type, damage, knockback, out _, player.whoAmI, 0f, 0f, back);
			return false;
		}

		public void AddCombinatorTraits(List<CombinatorTrait> traits) {
			traits.Add(RuneCogs.Tetanus);
			traits.Add(new CombinatorTrait(TraitKind.Homing, RunecogLauncherCog.SeekRange, 0.04f));
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<CogLauncher>()
				.AddIngredient<BagOfCogs>()                          // 0.96.0 (user: "make so crafting the runecog launcher also uses bag of cogs weapon as material")
				.AddIngredient<EnchantedCog>(RuneCogs.Cost)
				.AddTile(TileID.MythrilAnvil)
				.Register();
		}
	}

	/// <summary>
	/// The Runecog Launcher's cog (0.85.0, user: "Runecog launcher should also have this new behaviour but also seek enemies off walls (not exactly "homing", but targeted bounce) and when the
	/// player that shoot it enters in contact withn the cog it absorbs back into half the steam spent"): off walls and enemies alike (<see cref="BouncingCog"/>), <see cref="MaxBounces"/> times,
	/// each time straight at the nearest enemy it can see from there (<see cref="SeekRange"/>), never at the one it has just struck; between bounces it flies as straight as any. Its shooter, and
	/// nobody else, takes it back by touching it: <c>ai[2]</c> is the steam in it.
	/// </summary>
	public class RunecogLauncherCog : BouncingCog
	{
		public const int MaxBounces = 4, HitCooldown = 14, LifeTicks = 200, CatchAfter = 14;
		public const float SeekRange = 30f * 16f, SpinSpeed = 0.38f;

		/// <summary>How near its shooter's body counts as touching it (px): it flies half its own width a tick.</summary>
		private const int Reach = 6;

		private bool caught;

		private ref float Steam => ref Projectile.ai[2];
		private ref float Age => ref Projectile.localAI[0];
		private ref float Flash => ref Projectile.localAI[1];

		public override string Texture => "Cogpunk/Content/CogCultists/Weapons/RuneCog";

		protected override int Bounces => MaxBounces;

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			ProjectileID.Sets.TrailCacheLength[Type] = 8;
			ProjectileID.Sets.TrailingMode[Type] = 0;
		}

		public override void SetDefaults() {
			base.SetDefaults();
			Projectile.width = Projectile.height = 24;
			Projectile.localNPCHitCooldown = HitCooldown;
			Projectile.timeLeft = LifeTicks;
		}

		protected override void Fly() {
			Age++;
			Flash = Math.Max(0f, Flash - 0.06f);
			Projectile.rotation += SpinSpeed * (Projectile.velocity.X >= 0f ? 1f : -1f);
			if (Projectile.owner == Main.myPlayer && Age >= CatchAfter && Touches(Main.player[Projectile.owner], Reach)) {
				Caught(Main.player[Projectile.owner]);
				return;
			}
			if (!Main.dedServ) {
				Lighting.AddLight(Projectile.Center, 0.5f, 0.31f, 0.09f);
				if (Main.rand.NextBool(3)) {
					RuneCogs.Sparks(Projectile.Center, 1, 0.8f, Projectile.velocity * -0.08f, 0.85f);
				}
			}
		}

		private bool Touches(Player player, int more) {
			Rectangle box = player.Hitbox;
			box.Inflate(more, more);
			return player.active && !player.dead && box.Intersects(Projectile.Hitbox);
		}

		/// <summary>The shooter's own client: back in the cup, and its steam in the tank.</summary>
		private void Caught(Player owner) {
			caught = true;
			decimal back = (decimal)Math.Clamp(Steam, 0f, 1000f);
			if (back > 0m) {
				owner.GetModPlayer<SteamPlayer>().GiveBack(back);
				CombatText.NewText(owner.Hitbox, new Color(226, 232, 240), "+" + SteamPlayer.FormatAmount(back), dramatic: false, dot: true);
			}
			Projectile.Kill();
		}

		protected override void OnBounce(NPC struck) {
			Flash = 1f;
			if (Projectile.owner == Main.myPlayer) {
				int next = RuneCogs.Nearest(Projectile.Center, SeekRange, Projectile, struck?.whoAmI ?? -1);
				if (next >= 0) {
					Vector2 aimed = (Main.npc[next].Center + Main.npc[next].velocity * 6f - Projectile.Center).SafeNormalize(Projectile.velocity) * RunecogLauncher.ShotSpeed;
					if (!Collision.SolidCollision(Projectile.position + aimed, Projectile.width, Projectile.height)) {      // not along the wall it just left
						Projectile.velocity = aimed;
					}
				}
			}
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item37 with { Pitch = Math.Min(0.9f, 0.2f + 0.10f * Bounced), Volume = 0.5f, MaxInstances = 4 }, Projectile.Center);
				RuneCogs.Sparks(Projectile.Center, 6, 2.6f, Projectile.velocity * 0.12f);
			}
		}

		public override void OnKill(int timeLeft) {
			if (Main.dedServ) {
				return;
			}
			Player owner = Main.player[Projectile.owner];
			if (Projectile.owner == Main.myPlayer ? caught : Age >= CatchAfter && Touches(owner, Reach + 12)) {      // the others are only told that it is gone: gone at its shooter's hands is caught
				SoundEngine.PlaySound(SoundID.Item108 with { Volume = 0.35f, Pitch = 0.6f, MaxInstances = 3 }, owner.Center);
				for (int k = 0; k < 10; k++) {
					Vector2 way = (MathHelper.TwoPi * k / 10f).ToRotationVector2();
					RuneCogs.Sparks(owner.Center + way * 34f, 1, 0.3f, way * -3f);
				}
				return;
			}
			SoundEngine.PlaySound(SoundID.Item27 with { Pitch = 0.3f, Volume = 0.5f, MaxInstances = 4 }, Projectile.Center);
			RuneCogs.Sparks(Projectile.Center, 14, 3.2f);
		}

		public override bool PreDraw(ref Color lightColor) {
			float hot = Math.Min(1f, Bounced / MaxBounces);
			RuneCogs.Halo(Projectile.Center, 78f + 26f * hot + 60f * Flash, 0.34f + 0.16f * hot + 0.35f * Flash);
			RuneCogs.Trail(Projectile, RuneCogs.Size.Middle, 8, 0.24f + 0.12f * hot);
			RuneCogs.Draw(Projectile.Center, Projectile.rotation, RuneCogs.Size.Middle);
			return false;
		}
	}

	/// <summary>In its holder's hands while it fires, as the older one, its runes and embers at full light.</summary>
	public sealed class RunecogLauncherLayer : CogGunLayer
	{
		protected override int Weapon => ModContent.ItemType<RunecogLauncher>();
		protected override string Sheet => "Cogpunk/Content/CogCultists/Weapons/RunecogLauncher_Held";
		protected override (Point Size, Vector2 Hand, int Count, int ItemHeight) Pictures => (new Point(RunecogLauncherData.Width, RunecogLauncherData.Height),
			new Vector2(RunecogLauncherData.HandX, RunecogLauncherData.HandY), RunecogLauncherData.Frames, RunecogLauncherData.ItemHeight);
	}
}
