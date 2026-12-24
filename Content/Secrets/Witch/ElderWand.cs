using System;
using Cogpunk.Content.Artifacts;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Witch
{
	/// <summary>
	/// The Elder Wand, a magic artifact (0.66.0): what the witch of "Shes Mocking You!" drops when she is killed (user: "dropping a new
	/// artifact mage weapon called "Elder wand" ("Varinha das Varinhas", in portuguese) that shoots a fast erratic high damage and
	/// knockback white silver colored harry potter like projectile ... i will give the Elder wand artifact chain on the future"). Each
	/// cast throws one <see cref="ElderBolt"/> from the wand's tip.
	/// <para>It is a wand, not a staff: held by its handle at the end of the stretched arm (<see cref="ElderWandLayer"/> draws it, the arm
	/// follows in <see cref="UseItemFrame"/>, which vanilla calls after the use has turned to the cursor, decompiled
	/// <c>Player.PlayerFrame</c>), and it flicks up after every cast and settles back on the aim. The use and its aim are synced by
	/// vanilla, so every side poses it alike.</para>
	/// <para>Artifacts float where they fall, and the witch is shot down high over the ground: dropped in the air it sinks, and brakes
	/// <see cref="BrakeTiles"/> tiles over something solid (or a liquid), which leaves it hovering about a tile up.</para>
	/// </summary>
	public class ElderWand : CogpunkItem
	{
		public const int Damage = 210, UseTime = 24, Mana = 16;
		public const float Knockback = 9.5f;
		// the sprite (2x, its tip at the top right): the hand's place on the handle, from its bottom-left corner, and the tip's distance from it
		public const float GripX = 9f, GripY = 9f, TipReach = 48f;
		public const float Flick = 0.42f, FlickPeak = 0.28f;
		public const int BrakeTiles = 5;
		public const float SinkSpeed = 2.4f;

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 0;                              // an artifact: never duplicated in Journey mode
			CogpunkSets.Artifact[Type] = true;
		}

		public override void SetDefaults() {
			Item.width = 32;
			Item.height = 32;
			Item.DamageType = DamageClass.Magic;
			Item.damage = Damage;
			Item.knockBack = Knockback;
			Item.mana = Mana;
			Item.useStyle = ItemUseStyleID.Shoot;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.autoReuse = true;
			Item.noMelee = true;
			Item.noUseGraphic = true;                                  // ElderWandLayer draws it
			Item.UseSound = SoundID.Item72 with { Pitch = 0.35f, PitchVariance = 0.15f, Volume = 0.9f };
			Item.shoot = ModContent.ProjectileType<ElderBolt>();
			Item.shootSpeed = ElderBolt.StepLength;
			Item.value = Item.sellPrice(gold: 10);
			Item.rare = ModContent.RarityType<ArtifactRarity>();
		}

		/// <summary>The bolt leaves the wand's tip (its owner's side; from the chest when a wall is in the way) along the aim, with a seed of
		/// its own for the way it jumps about.</summary>
		public override bool Shoot(Player player, EntitySource_ItemUse_WithAmmo source, Vector2 position, Vector2 velocity, int type, int damage, float knockback) {
			float aim = velocity.ToRotation();
			if (!float.IsFinite(aim)) {
				return false;
			}
			Vector2 tip = Hand(player, player.gravDir == -1f ? -aim : aim) + aim.ToRotationVector2() * TipReach;
			if (MathSafety.IsFinite(tip) && Collision.CanHitLine(player.MountedCenter - new Vector2(2f), 4, 4, tip - new Vector2(2f), 4, 4)) {
				position = tip;
			}
			SafeSpawn.TryNewProjectile(source, position, aim.ToRotationVector2() * ElderBolt.StepLength, type, damage, knockback, out _, player.whoAmI, aim,
				Main.rand.Next(1, ElderBolt.Seeds));
			return false;
		}

		public override void UseItemFrame(Player player) {
			player.SetCompositeArmFront(true, Player.CompositeArmStretchAmount.Full, Upright(player) - MathHelper.PiOver2);
		}

		/// <summary>The way it points, radians, as if the player stood upright (reversed gravity mirrors it): the aim, and the flick of the
		/// wrist after the cast.</summary>
		public static float Upright(Player player) {
			float aim = player.itemRotation + (player.direction == -1 ? MathHelper.Pi : 0f);
			float done = player.itemAnimationMax > 0 ? MathHelper.Clamp(1f - player.itemAnimation / (float)player.itemAnimationMax, 0f, 1f) : 1f;
			float up = done < FlickPeak ? SwingPose.EaseOutCubic(done / FlickPeak) : 1f - MathHelper.SmoothStep(0f, 1f, (done - FlickPeak) / (1f - FlickPeak));
			return (player.gravDir == -1f ? -aim : aim) - (player.direction == -1 ? -1 : 1) * Flick * up;
		}

		/// <summary>The hand's place in the world with the arm stretched along <paramref name="upright"/> (<see cref="Upright"/>).</summary>
		public static Vector2 Hand(Player player, float upright) {
			Vector2 hand = player.GetFrontHandPosition(Player.CompositeArmStretchAmount.Full, upright - MathHelper.PiOver2);
			if (player.gravDir == -1f) {
				hand.Y = player.position.Y + player.height + (player.position.Y - hand.Y);
			}
			return hand;
		}

		/// <summary>Just before vanilla moves a dropped item (decompiled <c>Item.UpdateItem</c>: a floating one keeps 0.95 of its speed a
		/// tick, so it drifts 44 px more once it is let go).</summary>
		public override void Update(ref float gravity, ref float maxFallSpeed) {
			if (!NearGround()) {
				Item.velocity.Y = SinkSpeed / 0.95f;
			}
		}

		private bool NearGround() {
			int i = (int)(Item.Center.X / 16f), from = (int)(Item.Bottom.Y / 16f);
			for (int j = from; j < from + BrakeTiles; j++) {
				if (!TileSafety.TryGetTile(i, j, out Tile tile) || tile.LiquidAmount > 0 || tile.HasUnactuatedTile && Main.tileSolid[tile.TileType]) {
					return true;
				}
			}
			return false;
		}
	}

	/// <summary>The Elder Wand in the hand while it casts: turned about its handle along the arm, mirrored facing left (and upside down) so
	/// its lit side stays up; between the body and the front arm, as vanilla's held items.</summary>
	public sealed class ElderWandLayer : PlayerDrawLayer
	{
		private static int type = -1;                                  // resolved on first use, after loading

		public override void Unload() {
			type = -1;
		}

		public override Position GetDefaultPosition() => new AfterParent(PlayerDrawLayers.HeldItem);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			if (type < 0) {
				type = ModContent.ItemType<ElderWand>();
			}
			Player player = drawInfo.drawPlayer;
			return drawInfo.shadow == 0f && player.itemAnimation > 0 && player.HeldItem.type == type && !player.dead && !player.frozen && !player.JustDroppedAnItem;
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			if (type < 0 || type >= TextureAssets.Item.Length || TextureAssets.Item[type]?.IsLoaded != true) {
				return;
			}
			Texture2D texture = TextureAssets.Item[type].Value;
			float upright = ElderWand.Upright(player);
			Vector2 hand = ElderWand.Hand(player, upright) + drawInfo.Position - player.position - Main.screenPosition;
			if (!float.IsFinite(upright) || !MathSafety.IsFinite(hand)) {
				return;
			}
			bool left = player.direction == -1, upsideDown = player.gravDir == -1f;
			// the sprite points up and to the right (-pi/4); its mirrored copies to the left (-3pi/4), and down under reversed gravity
			float drawn = left ? -3f * MathHelper.PiOver4 : -MathHelper.PiOver4;
			float rotation = upsideDown ? -(upright - drawn) : upright - drawn;
			Vector2 origin = new(left ? texture.Width - ElderWand.GripX : ElderWand.GripX, upsideDown ? ElderWand.GripY : texture.Height - ElderWand.GripY);
			SpriteEffects effects = (left ? SpriteEffects.FlipHorizontally : SpriteEffects.None) | (upsideDown ? SpriteEffects.FlipVertically : SpriteEffects.None);
			Color light = Lighting.GetColor((int)((drawInfo.Position.X + player.width * 0.5f) / 16f), (int)((drawInfo.Position.Y + player.height * 0.5f) / 16f));
			drawInfo.DrawDataCache.Add(new DrawData(texture, new Vector2((int)hand.X, (int)hand.Y), null, player.HeldItem.GetAlpha(light), rotation, origin, 1f, effects));
		}
	}
}
