using System;
using System.Collections.Generic;
using Cogpunk.Content.Bosses.TrashTr0m.Weapons;
using Cogpunk.Content.CogCultists.Items;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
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
	/// Cogmancer, the magic weapon of the Enchanted Cog (0.83.0, <see cref="RuneCogs"/>): the Scrapmancer, rebound by the cult. Read out loud it sets a great gear in the air where
	/// the cursor is, and whoever is in it is ground (<see cref="CogmancerGear"/>). One gear since 0.85.0 (user: "make it only one big gear (without the smaller ones). dont compensate the size").
	/// <para>Anchor since 0.85.0: adamantite and titanium make no magic weapon, so those of their time (decompiled 1.4.4 <c>Item.SetDefaults</c>): Cursed Flames (519: 55 damage, 15 ticks, 9 mana),
	/// Crystal Storm (518: 32, 7 ticks, 5 mana) and Sky Fracture (3787). An enemy that stays for the whole turn takes three bites; one that walks out takes one.</para>
	/// </summary>
	public class Cogmancer : CogpunkItem, IHeldGlow, ICombinatorPassives
	{
		public const int Damage = 45, UseTime = 34, ManaCost = 18;
		public const float Reach = 44f * 16f;

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void SetDefaults() {
			Item.damage = Damage;
			Item.knockBack = 3f;
			Item.DamageType = DamageClass.Magic;
			Item.mana = ManaCost;
			Item.useStyle = ItemUseStyleID.Shoot;          // held out towards the cursor, as vanilla's spell tomes
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.autoReuse = true;
			Item.noMelee = true;
			Item.UseSound = SoundID.Item8 with { Pitch = -0.15f };
			Item.shoot = ModContent.ProjectileType<CogmancerGear>();
			Item.shootSpeed = 1f;
			Item.width = 34;
			Item.height = 40;
			Item.value = Item.sellPrice(gold: 3);
			Item.rare = ItemRarityID.LightRed;
		}

		/// <summary>The owner: where the cursor is, or as near to it as the book reaches.</summary>
		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			Vector2 off = Main.MouseWorld - player.Center;
			float far = off.Length();
			Vector2 at = player.Center + (far > Reach ? off * (Reach / far) : off);
			SafeSpawn.TryNewProjectile(source, at, Vector2.Zero, type, damage, knockback, out _, player.whoAmI, player.direction);
			return false;
		}

		public void AddCombinatorTraits(List<CombinatorTrait> traits) {
			traits.Add(new CombinatorTrait(TraitKind.AreaBurst, 4f * 16f, 0.45f));
			traits.Add(RuneCogs.Tetanus);
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<Scrapmancer>()
				.AddIngredient<EnchantedCog>(RuneCogs.Cost)
				.AddTile(TileID.MythrilAnvil)
				.Register();
		}
	}

	/// <summary>
	/// The <see cref="Cogmancer"/>'s great gear: it grows out of its eye in <see cref="OpenTicks"/>, turns, and comes apart. It bites everybody it reaches every <see cref="BiteTicks"/> ticks, three
	/// times in all, and gives them Tetanus. Drawn from pictures (<c>CogmancerGear.png</c>: opening, one tooth pair of its turn, closing), behind whoever it grinds.
	/// <para><c>ai[0]</c> which way it turns.</para>
	/// </summary>
	public class CogmancerGear : CogpunkProjectile
	{
		public const int OpenTicks = 12, TurnTicks = 46, CloseTicks = 15, BiteTicks = 20;
		public const float Radius = 67f;
		private const int LifeTicks = OpenTicks + TurnTicks + CloseTicks;
		private const int Cell = 142, Columns = 6, Opening = 6, Turning = 12, Closing = 5, TicksAPicture = 3;

		private static Asset<Texture2D> glow;

		private int Age => LifeTicks - Projectile.timeLeft;
		private float Way => Projectile.ai[0] >= 0f ? 1f : -1f;

		public override void Load() {
			glow = DepthLayers.RequestOptional("Cogpunk/Content/CogCultists/Weapons/CogmancerGear_Glow");
		}

		public override void Unload() {
			glow = null;
		}

		public override void SetStaticDefaults() {
			Core.Systems.CogpunkSets.RustedCog[Type] = true;                 // it gives Tetanus (0.85.0)
			ProjectileID.Sets.DrawScreenCheckFluff[Type] = 300;
		}

		public override void SetDefaults() {
			Projectile.width = Projectile.height = (int)(Radius * 2f);
			Projectile.friendly = true;
			Projectile.DamageType = DamageClass.Magic;
			Projectile.penetrate = -1;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = BiteTicks;
			Projectile.tileCollide = false;
			Projectile.ignoreWater = true;
			Projectile.timeLeft = LifeTicks;
			Projectile.hide = true;                                          // behind the enemies (DrawBehind)
			Projectile.aiStyle = -1;
		}

		public override bool ShouldUpdatePosition() => false;

		public override void DrawBehind(int index, List<int> behindNPCsAndTiles, List<int> behindNPCs, List<int> behindProjectiles, List<int> overPlayers, List<int> overWiresUI) {
			behindNPCs.Add(index);
		}

		public override bool? CanDamage() => Age >= OpenTicks - 4 && Age < OpenTicks + TurnTicks ? null : false;

		private static bool Meets(Vector2 centre, float radius, Rectangle box) {
			float x = MathHelper.Clamp(centre.X, box.Left, box.Right) - centre.X, y = MathHelper.Clamp(centre.Y, box.Top, box.Bottom) - centre.Y;
			return x * x + y * y < radius * radius;
		}

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) {
			return Meets(Projectile.Center, Radius, targetHitbox);
		}

		public override void AI() {
			if (Main.dedServ) {
				return;
			}
			int age = Age;
			float light = MathHelper.Clamp(age / (float)OpenTicks, 0f, 1f) * MathHelper.Clamp(Projectile.timeLeft / (float)CloseTicks, 0f, 1f);
			Lighting.AddLight(Projectile.Center, 0.95f * light, 0.60f * light, 0.18f * light);
			if (age <= 1) {
				SoundEngine.PlaySound(SoundID.Item29 with { Volume = 0.55f, Pitch = -0.2f, MaxInstances = 3 }, Projectile.Center);
				SoundEngine.PlaySound(SoundID.Item37 with { Volume = 0.45f, Pitch = -0.35f, MaxInstances = 3 }, Projectile.Center);
				RuneCogs.Sparks(Projectile.Center, 12, 4.5f);
			}
			if (age == OpenTicks + TurnTicks) {
				SoundEngine.PlaySound(SoundID.Item27 with { Volume = 0.5f, Pitch = -0.1f, MaxInstances = 3 }, Projectile.Center);
				for (int k = 0; k < 14; k++) {
					Vector2 way = (MathHelper.TwoPi * k / 14f).ToRotationVector2();
					RuneCogs.Sparks(Projectile.Center + way * Radius * 0.9f, 1, 0.8f, way * 2.6f);
				}
			}
			if (age > OpenTicks && age < OpenTicks + TurnTicks && Main.rand.NextBool(2)) {      // off its teeth, the way they turn
				Vector2 way = Main.rand.NextFloat(MathHelper.TwoPi).ToRotationVector2();
				RuneCogs.Sparks(Projectile.Center + way * Radius * 0.96f, 1, 1.0f, way.RotatedBy(MathHelper.PiOver2 * Way) * 2.8f, 0.9f);
			}
		}

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) {
			RuneCogs.Sparks(target.Center, 6, 3f);
			SoundEngine.PlaySound(SoundID.Item22 with { Volume = 0.25f, Pitch = 0.5f, MaxInstances = 2 }, target.Center);
		}

		/// <summary>Which picture, and how much of it there is.</summary>
		private int Picture(out float opacity) {
			int age = Age;
			opacity = 1f;
			if (age < OpenTicks) {
				return Math.Clamp(age * Opening / OpenTicks, 0, Opening - 1);
			}
			if (age < OpenTicks + TurnTicks) {
				int turn = (age - OpenTicks) / TicksAPicture % Turning;
				return Opening + (Way >= 0f ? turn : (Turning - turn) % Turning);
			}
			int gone = age - OpenTicks - TurnTicks;
			opacity = 1f - gone / (float)CloseTicks * 0.5f;
			return Opening + Turning + Math.Clamp(gone * Closing / CloseTicks, 0, Closing - 1);
		}

		public override bool PreDraw(ref Color lightColor) {
			Texture2D sheet = Terraria.GameContent.TextureAssets.Projectile[Type].Value;
			int picture = Picture(out float opacity);
			Rectangle source = new(picture % Columns * (Cell + 2), picture / Columns * (Cell + 2), Cell, Cell);
			if (source.Right > sheet.Width || source.Bottom > sheet.Height) {
				return false;                                                 // no sheet
			}
			float open = MathHelper.Clamp(Age / (float)OpenTicks, 0f, 1f), shut = MathHelper.Clamp(Projectile.timeLeft / (float)CloseTicks, 0f, 1f);
			float flash = CogpunkClientConfig.Instance?.ReduceFlashing == true ? 0f : MathF.Max(0f, 1f - Age / 9f);
			RuneCogs.Halo(Projectile.Center, 250f * open, (0.38f + 0.35f * flash) * shut);
			Vector2 screen = RuneCogs.Whole(Projectile.Center - Main.screenPosition), origin = new(Cell * 0.5f);
			Color light = Color.Lerp(Lighting.GetColor(Projectile.Center.ToTileCoordinates()), Color.White, 0.55f) * opacity;
			Main.EntitySpriteDraw(sheet, screen, source, light, 0f, origin, 1f, SpriteEffects.None);
			if (glow?.IsLoaded == true) {
				Main.EntitySpriteDraw(glow.Value, screen, source, Color.White * opacity, 0f, origin, 1f, SpriteEffects.None);
			}
			RuneCogs.Halo(Projectile.Center, 60f, 0.55f * open * shut);       // its eye
			return false;
		}
	}
}
