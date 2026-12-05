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
	public class BanditsDream : CogpunkItem, ISteamSkill
	{
		public const int Damage = 30, UseTime = 23;               // 0.10.0: 34 -> 30 (user, 2026-12-02: "decrease the base damage ... by 4")
		public const int SlashSteamCost = 10;
		public const float SlashMultiplier = 3.0f;                // 0.10.0: 6 -> 4.2 (user, 2026-12-02: the slash "by 30%"); 0.18.0: 4.2 -> 3 (user: 'reduce damage for the right click')
		public const float AimSpread = 1f, ShotSpeed = 16f, MuzzleDistance = 44f;   // the muzzle: 44 px from the hand (the sprite)
		public const int TarCost = 8, BarCost = 10;

		public int SkillSteamCost => SlashSteamCost;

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
			return player.GetModPlayer<GunCylinderPlayer>().CanFire(Type) && player.GetModPlayer<BanditsDreamPlayer>().SlashTicks <= 0;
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
	/// The Bandit's Dream's right click (the Metal Wrench's pattern: caught just before the item check, where
	/// vanilla takes its own right clicks, so it is no item use and needs no bullet): pays <see
	/// cref="BanditsDream.SlashSteamCost"/> steam and throws the <see cref="BanditsSlash"/> at the cursor, <see
	/// cref="BanditsDream.SlashMultiplier"/>x the gun's damage. The owner's; the slash projectile carries the aim
	/// (ai[0]) to everyone.
	/// </summary>
	public sealed class BanditsDreamPlayer : ModPlayer
	{
		/// <summary>Owner: ticks until the next slash may start (the slash and a short pause; no shots meanwhile).</summary>
		public int SlashTicks;
		public const int PauseTicks = 10;                         // 0.10.0: 6 -> 10, the faster sweep's 4 ticks: a slash every 18 still

		public override void PostUpdate() {
			if (SlashTicks > 0) {
				SlashTicks--;
			}
		}

		public override bool PreItemCheck() {
			if (Player.whoAmI != Main.myPlayer || SlashTicks > 0 || Player.HeldItem?.type != ModContent.ItemType<BanditsDream>()) {
				return true;
			}
			bool rightClick = Player.controlUseTile && Main.mouseRightRelease && !Player.tileInteractionHappened && Player.releaseUseItem
				&& !Player.controlUseItem && !Player.mouseInterface && !Main.HoveringOverAnNPC && !Main.SmartInteractShowingGenuine;
			if (!rightClick || Player.itemAnimation > 0 || Player.CCed || Player.noItems || Player.dead) {
				return true;
			}
			Main.mouseRightRelease = false;
			if (!Player.GetModPlayer<SteamPlayer>().TryPayAttack(BanditsDream.SlashSteamCost, out _)) {
				return true;
			}
			Vector2 aim = (Main.MouseWorld - Player.MountedCenter).SafeNormalize(Vector2.UnitX * Player.direction);
			Player.direction = aim.X >= 0f ? 1 : -1;
			int damage = (int)Math.Round(Player.GetWeaponDamage(Player.HeldItem) * BanditsDream.SlashMultiplier);
			float knockback = Player.GetWeaponKnockback(Player.HeldItem) * 1.5f;
			if (SafeSpawn.TryNewProjectile(Player.GetSource_ItemUse(Player.HeldItem), Player.MountedCenter, aim, ModContent.ProjectileType<BanditsSlash>(),
				damage, knockback, out _, Player.whoAmI, aim.ToRotation(), Player.direction)) {
				SlashTicks = BanditsSlash.Ticks + PauseTicks;
				SoundEngine.PlaySound(SoundID.Item71 with { Pitch = 0.2f, Volume = 0.8f }, Player.Center);
			}
			return true;
		}
	}

	/// <summary>
	/// The Bandit's Dream's slash: the whole weapon swept through <see cref="Arc"/> radians round the aim in <see
	/// cref="Ticks"/> ticks, blade first, out to <see cref="Reach"/> px (the Volcano's: its 54 px sprite held at arm's
	/// length), eased in and out so it whips through the middle. Each enemy is hit once; every hostile projectile its
	/// blade crosses is destroyed (the server's copy of this player projectile does it, authoritative in multiplayer; the
	/// owner's copy too, so it shows at once). A phantom slash follows the blade (0.10.0): a gold crescent over the
	/// sweep's last <see cref="TrailTicks"/> ticks, added (art/research/make_bandits_slash_art.py, the Cogspring
	/// Sword's way).
	/// <para>0.10.0 (user, 2026-12-02: "increase the speed (motion speed, not use time) of the bandit's dream weapon right
	/// click slash and add a slash phanton trail effect to it"): <see cref="Ticks"/> 12 -> 8, the same arc half again as
	/// fast; <see cref="BanditsDreamPlayer.PauseTicks"/> takes the 4 ticks, so a slash still comes every 18.</para>
	/// </summary>
	public class BanditsSlash : CogpunkProjectile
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
		public const int HitSamples = 4;                          // blade lines tested across a tick's sweep (0.15 rad apart at most)

		private static Asset<Texture2D> trail;

		private float Aim => Projectile.ai[0];
		private int Side => Projectile.ai[1] < 0f ? -1 : 1;
		/// <summary>Ticks of the sweep done (1 on its first, <see cref="Ticks"/> on its last); written by AI, read by the
		/// hit test and the drawing, so all three use the same blade. Local, and worked out the same on every side.</summary>
		private int Elapsed => (int)Projectile.localAI[0];

		public override string Texture => "Cogpunk/Content/Research/Weapons/BanditsDream";

		public override void SetStaticDefaults() {
			if (!Main.dedServ) {
				trail = DepthLayers.RequestOptional("Cogpunk/Content/Research/Weapons/BanditsSlashTrail");
			}
		}

		public override void Unload() {
			trail = null;
		}

		public override void SetDefaults() {
			Projectile.width = 16;
			Projectile.height = 16;
			Projectile.friendly = true;
			Projectile.hostile = false;
			Projectile.DamageType = DamageClass.Ranged;
			Projectile.penetrate = -1;
			Projectile.tileCollide = false;
			Projectile.ownerHitCheck = true;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = -1;
			Projectile.timeLeft = Ticks;
			Projectile.aiStyle = -1;
			Projectile.hide = true;
		}

		/// <summary>The blade's angle after <paramref name="elapsed"/> ticks of the sweep: from behind the aim to past it,
		/// over the facing side, eased in and out (smoothstep).</summary>
		private float AngleAt(int elapsed) {
			float t = Math.Clamp(elapsed / (float)Ticks, 0f, 1f);
			return Aim - Side * Arc * 0.5f + Side * Arc * (t * t * (3f - 2f * t));
		}

		public override void AI() {
			if (Projectile.owner < 0 || Projectile.owner >= Main.maxPlayers || !Main.player[Projectile.owner].active || Main.player[Projectile.owner].dead) {
				Projectile.Kill();
				return;
			}
			Projectile.localAI[0] = Math.Clamp(Ticks - Projectile.timeLeft + 1, 1, Ticks);   // timeLeft drops after AI (Projectile.Update)
			Player owner = Main.player[Projectile.owner];
			Projectile.Center = owner.MountedCenter;
			float angle = AngleAt(Elapsed);
			Projectile.rotation = angle;
			owner.heldProj = Projectile.whoAmI;
			owner.SetCompositeArmFront(true, Player.CompositeArmStretchAmount.Full, angle - MathHelper.PiOver2);
			if (Main.netMode != NetmodeID.MultiplayerClient || Projectile.owner == Main.myPlayer) {
				foreach (Projectile p in Main.ActiveProjectiles) {
					if (!p.hostile || p.friendly || p.damage <= 0) {
						continue;
					}
					if (SweptBladeHits(p.Hitbox)) {
						p.Kill();
						if (!Main.dedServ) {
							SoundEngine.PlaySound(SoundID.Item10 with { Pitch = 0.8f, Volume = 0.5f, MaxInstances = 3 }, p.Center);
						}
					}
				}
			}
			if (!Main.dedServ && Main.rand.NextBool(2)) {
				Vector2 at = Projectile.Center + angle.ToRotationVector2() * Main.rand.NextFloat(Reach * 0.5f, Reach);
				if (SafeSpawn.TryNewDust(at - new Vector2(2f), 4, 4, DustID.GoldFlame, out Dust d)) {
					d.noGravity = true;
					d.velocity = (angle + Side * MathHelper.PiOver2).ToRotationVector2() * 2f;
					d.scale = 0.9f;
				}
			}
		}

		public override bool? Colliding(Rectangle projHitbox, Rectangle targetHitbox) => SweptBladeHits(targetHitbox);

		/// <summary>The blade's lines over this tick's sweep (from the last tick's angle to this one's) against a box.</summary>
		private bool SweptBladeHits(Rectangle target) {
			float now = AngleAt(Elapsed);
			float before = AngleAt(Elapsed - 1);
			for (int step = 0; step < HitSamples; step++) {
				float point = 0f;
				Vector2 tip = Projectile.Center + MathHelper.Lerp(before, now, step / (float)(HitSamples - 1)).ToRotationVector2() * Reach;
				if (Collision.CheckAABBvLineCollision(target.TopLeft(), target.Size(), Projectile.Center, tip, BladeWidth, ref point)) {
					return true;
				}
			}
			return false;
		}

		// The phantom slash, then the weapon itself, turned along the blade (held items turn in vanilla), its grip at the
		// hand. Drawn once, by the owner's held-projectile layer (heldProj; hide keeps vanilla's projectile pass from drawing
		// it a second time).
		public override bool PreDraw(ref Color lightColor) {
			float angle = AngleAt(Elapsed);
			Vector2 hand = Projectile.Center - Main.screenPosition + new Vector2(0f, Projectile.gfxOffY);
			if (trail is { IsLoaded: true } && Elapsed > 0) {
				float span = MathF.Abs(angle - AngleAt(Elapsed - TrailTicks));
				if (span >= TrailMin) {
					int frame = Math.Clamp((int)(span / TrailStep + 0.5f), 1, TrailFrames) - 1;
					Rectangle source = new(0, frame * (TrailH + TrailGap), TrailW, TrailH);
					if (source.Bottom <= trail.Value.Height) {
						bool clockwise = Side > 0;                // the angle grows: clockwise on screen
						Vector2 pivot = new(TrailPivotX, clockwise ? TrailPivotY : TrailH - TrailPivotY);
						float opacity = TrailOpacity * MathHelper.Clamp(span / TrailFull, 0.35f, 1f);
						Main.EntitySpriteDraw(trail.Value, hand, source, new Color(255, 255, 255, 0) * opacity, angle, pivot, 1f,
							clockwise ? SpriteEffects.None : SpriteEffects.FlipVertically);   // alpha 0: added onto what is behind it
					}
				}
			}
			Texture2D texture = TextureAssets.Projectile[Type].Value;
			bool left = Math.Cos(angle) < 0;
			SpriteEffects fx = left ? SpriteEffects.FlipVertically : SpriteEffects.None;
			Vector2 origin = new(GripX, left ? texture.Height - GripY : GripY);
			float rotation = angle + (left ? -TipTilt : TipTilt);
			Main.EntitySpriteDraw(texture, hand, null, lightColor, rotation, origin, 1f, fx);
			return false;
		}
	}
}
