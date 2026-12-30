using System;
using System.Collections.Generic;
using Cogpunk.Content.CogCultists.Items;
using Cogpunk.Content.Junkyard.Weapons;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.GameContent;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;
using D = Cogpunk.Content.CogCultists.Weapons.CogwrenchData;

namespace Cogpunk.Content.CogCultists.Weapons
{
	/// <summary>
	/// Cogwrench, the melee weapon of the Enchanted Cog (<see cref="RuneCogs"/>; the Runewrench of 0.83.0, renamed and redrawn in 0.85.0, user: "instead of rune wrench it should be Cogwrench, the cog
	/// that it launches should deal more damage and knockback and it should launch even while hitting on the air aswell. Also rework the design tso it is less silly and more cooler"): a haft of old
	/// bone whose end holds the hub of a great saw wheel, as a wrench holds a nut. It slams as the Metal Wrench it is made of (<see cref="SlamSwing"/>, +<see cref="MechanicalBonus"/>% against
	/// machines, the wheel's too), the wheel running up on its hub as it comes round, and every blow tears the wheel loose (<see cref="CogwrenchCog"/>): off the ground it rolls away; where the blow
	/// meets nothing but air it flies at the cursor. The next one burns in on the hub before the haft is lifted again.
	/// <para>Anchor since 0.85.0: the Adamantite and the Titanium Sword (decompiled 1.4.4 <c>Item.SetDefaults</c> 482: 61 damage, 21 ticks; 1199: 61, 20 ticks).</para>
	/// </summary>
	[LegacyName("Runewrench")]
	public class Cogwrench : CogpunkItem, ISlamWeapon, IHeldGlow, ICombinatorPassives
	{
		public const int Damage = 56, UseTime = 32, MechanicalBonus = 50;
		/// <summary>The wheel's damage and knockback, of the blow's.</summary>
		public const float CogShare = 0.80f, CogKnockback = 1.25f;
		/// <summary>In the air it may be sent this far above or below straight ahead (radians).</summary>
		public const float MostAim = 1.15f;

		// along the sprite's diagonal from the haft's foot (px): held a hand's breadth up it, the wheel round its hub, the haft
		private static readonly SlamShape Shape = new(20f, D.Hub - 2f, D.Hub + 2f, D.Tip - 4f, 20f, 0f, 6f, DustID.Iron, SlamLook.Soul);

		public SlamShape Slam => Shape;

		/// <summary>In the hand it is the haft alone, and the wheel its own picture under it (<see cref="CogwrenchWheelLayer"/>).</summary>
		public string OtherPicture => Texture + "_Haft";

		public bool ShowsOther(Player player) => true;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(MechanicalBonus, (int)MathF.Round(CogShare * 100f));

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 1;
		}

		public override void ModifyItemScale(Player player, ref float scale) => scale *= SwingPose.SwordScale;

		public override void SetDefaults() {
			Item.damage = Damage;
			Item.knockBack = 7.5f;
			Item.DamageType = DamageClass.Melee;
			Item.useStyle = ItemUseStyleID.Swing;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.autoReuse = true;
			Item.UseSound = null;                          // the slam plays its whoosh as it comes down
			Item.width = 40;
			Item.height = 40;
			Item.value = Item.sellPrice(gold: 3);
			Item.rare = ItemRarityID.LightRed;
		}

		public override bool? UseItem(Player player) {
			SlamSwing.TurnToCursor(player);
			return null;
		}

		public override void ModifyHitNPC(Player player, NPC target, ref NPC.HitModifiers modifiers) => AgainstMachines(target, ref modifiers);

		internal static void AgainstMachines(NPC target, ref NPC.HitModifiers modifiers) {
			if (CogpunkSets.IsMechanical(target)) {
				modifiers.SourceDamage *= 1f + MechanicalBonus / 100f;
			}
		}

		public override void UseStyle(Player player, Rectangle heldItemFrame) {
			float scale = player.GetAdjustedItemScale(Item);
			SlamSwing.Pose(player, Shape, scale);
			if (player.whoAmI == Main.myPlayer && SlamSwing.Done(player, 1) < SlamSwing.ImpactAt && SlamSwing.Done(player) >= SlamSwing.ImpactAt) {
				Loose(player, scale);
			}
		}

		/// <summary>The owner, once a swing, as the blow lands or goes through the air: the wheel is off its hub. From the player's own middle if a wall stands between them.</summary>
		private void Loose(Player player, float scale) {
			float facing = SlamSwing.Angle(player, Shape, scale);
			bool ground = SlamSwing.StrikesGround(player, Shape, facing, scale);
			Vector2 from, way;
			if (ground) {
				from = SwingPose.BladePoint(player, player.itemLocation, facing, D.Hub * scale, 0f);
				way = new Vector2(player.direction * CogwrenchCog.Speed, -1.5f * player.gravDir);
			}
			else {
				Vector2 to = Main.MouseWorld - player.MountedCenter;
				float aim = MathHelper.Clamp(MathF.Atan2(to.Y, Math.Max(1f, MathF.Abs(to.X))), -MostAim, MostAim);
				way = new Vector2(MathF.Cos(aim) * player.direction, MathF.Sin(aim));
				from = player.MountedCenter + way * ((D.Hub - Shape.Grip) * scale);        // where the wheel was as the blow went by
				way *= CogwrenchCog.FlySpeed;
			}
			Vector2 half = new(CogwrenchCog.Box * 0.5f);
			if (!MathSafety.IsFinite(from) || !Collision.CanHitLine(player.Center, 1, 1, from, 1, 1)) {
				from = player.Center;
			}
			for (int k = 0; k < 5 && Collision.SolidCollision(from - half, CogwrenchCog.Box, CogwrenchCog.Box); k++) {
				from.Y -= 8f * player.gravDir;                             // out of the floor it was driven into
			}
			SafeSpawn.TryNewProjectile(player.GetSource_ItemUse(Item), from, way, ModContent.ProjectileType<CogwrenchCog>(), Math.Max(1, (int)MathF.Round(player.GetWeaponDamage(Item) * CogShare)),
				player.GetWeaponKnockback(Item) * CogKnockback, out _, player.whoAmI, player.direction, 0f, ground ? 0f : CogwrenchCog.FlyTicks);
		}

		public override void UseItemHitbox(Player player, ref Rectangle hitbox, ref bool noHitbox) {
			if (SlamSwing.Hitbox(player, Shape, player.GetAdjustedItemScale(Item), out Rectangle box)) {
				hitbox = box;
			}
			else {
				noHitbox = true;
			}
		}

		public override bool? CanMeleeAttackCollideWithNPC(Rectangle meleeAttackHitbox, Player player, NPC target) {
			return SlamSwing.Hits(player, Shape, player.GetAdjustedItemScale(Item), target.Hitbox);
		}

		public void AddCombinatorTraits(List<CombinatorTrait> traits) {
			traits.Add(new CombinatorTrait(TraitKind.BonusVsMechanical, 1f + MechanicalBonus / 100f));
			traits.Add(RuneCogs.Tetanus);
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<MetalWrench>()
				.AddIngredient<EnchantedCog>(RuneCogs.Cost)
				.AddTile(TileID.MythrilAnvil)
				.Register();
		}
	}

	/// <summary>
	/// The wheel on the haft, under the bone that holds it (so it goes into the drawing right before the haft's own entry): it runs up as the blow comes round (<see cref="Turned"/>), is gone from
	/// the moment the blow lands, and the next one burns in on the hub: its runes first, from <see cref="RunesAt"/> of the use, then its steel. Drawn pictures of its turn, laid where vanilla lays
	/// the item (its place, turn, flip and scale), never turned themselves. Every client draws every player's from the synced use.
	/// </summary>
	public sealed class CogwrenchWheelLayer : PlayerDrawLayer
	{
		public const float RunesAt = 0.52f, SteelAt = 0.74f, WholeAt = 0.96f;

		public override Position GetDefaultPosition() => new AfterParent(PlayerDrawLayers.HeldItem);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			return drawInfo.shadow == 0f && drawInfo.drawPlayer.itemAnimation > 0 && drawInfo.heldItem?.ModItem is Cogwrench;
		}

		/// <summary>How far it has turned (radians): from rest, faster and faster.</summary>
		private static float Turned(float done) => done < SlamSwing.ImpactAt ? 34f * done * done * done : 0f;

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			float done = SlamSwing.Done(drawInfo.drawPlayer);
			float runes = done < SlamSwing.ImpactAt ? 1f : SwingPose.Phase(done, RunesAt, SteelAt), steel = done < SlamSwing.ImpactAt ? 1f : SwingPose.Phase(done, SteelAt, WholeAt);
			int type = drawInfo.heldItem.type;
			if (runes <= 0f || type <= 0 || type >= TextureAssets.Item.Length || !RuneCogs.TryPicture(RuneCogs.Size.Saw, Turned(done), out Texture2D sheet, out Texture2D glow, out Rectangle source)) {
				return;
			}
			HeldGlow.TryGetOther(type, out Texture2D haft, out _);
			Texture2D sprite = TextureAssets.Item[type].Value;
			for (int k = drawInfo.DrawDataCache.Count - 1; k >= 0; k--) {
				DrawData held = drawInfo.DrawDataCache[k];
				if (!ReferenceEquals(held.texture, sprite) && !ReferenceEquals(held.texture, haft)) {
					continue;
				}
				Vector2 hub = new((held.effect & SpriteEffects.FlipHorizontally) != 0 ? sprite.Width - D.HubX : D.HubX, (held.effect & SpriteEffects.FlipVertically) != 0 ? sprite.Height - D.HubY : D.HubY);
				held.position += ((hub - held.origin) * held.scale).RotatedBy(held.rotation);
				held.rotation = 0f;
				held.sourceRect = source;
				held.origin = source.Size() * 0.5f;
				Color lit = held.color;
				held.texture = glow;
				held.color = Color.White * (lit.A / 255f * runes);
				drawInfo.DrawDataCache.Insert(k, held);
				if (steel > 0f) {
					held.texture = sheet;
					held.color = lit * steel;
					drawInfo.DrawDataCache.Insert(k, held);
				}
				return;
			}
		}
	}

	/// <summary>
	/// The wheel off the <see cref="Cogwrench"/>. It rolls the way of the blow (<c>ai[0]</c>), over steps and down drops, bites into a wall and climbs it for as long as it has breath (<c>ai[1]</c>
	/// counts, <see cref="ClimbTicks"/>), then rolls back. Sent through the air it first flies straight (<c>ai[2]</c> ticks of it left) and rolls on from where it comes down. It goes through enemies,
	/// each once a pass, carries them along, and gives them Tetanus.
	/// </summary>
	public class CogwrenchCog : CogpunkProjectile
	{
		/// <summary>What it stands on the blocks with: smaller than its ring, so it fits where a player does and its claws bite into what it rolls on. What it cuts with is <see cref="Cut"/>, round.</summary>
		public const int Box = 40;
		public const float Cut = D.Tip - 3f;
		public const int LifeTicks = 110, ClimbTicks = 28, HitAgain = 30, FlyTicks = 26;
		public const float Speed = 9.4f, FlySpeed = 13.5f, Gravity = 0.45f, MaxFall = 14f, ClimbSpeed = 6.8f;

		private ref float Way => ref Projectile.ai[0];
		private ref float Climbed => ref Projectile.ai[1];
		private ref float Flying => ref Projectile.ai[2];
		private ref float OnWall => ref Projectile.localAI[0];
		private ref float OnFloor => ref Projectile.localAI[1];

		public override string Texture => "Cogpunk/Content/CogCultists/Weapons/CogwrenchWheel";

		public override void SetStaticDefaults() {
			CogpunkSets.RustedCog[Type] = true;                            // it gives Tetanus (0.85.0)
			Main.projFrames[Type] = D.WheelPictures;
			ProjectileID.Sets.TrailCacheLength[Type] = 7;
			ProjectileID.Sets.TrailingMode[Type] = 0;
		}

		public override void SetDefaults() {
			Projectile.width = Projectile.height = Box;
			Projectile.friendly = true;
			Projectile.DamageType = DamageClass.Melee;
			Projectile.penetrate = -1;
			Projectile.usesLocalNPCImmunity = true;
			Projectile.localNPCHitCooldown = HitAgain;
			Projectile.timeLeft = LifeTicks;
			Projectile.aiStyle = -1;
		}

		public override bool TileCollideStyle(ref int width, ref int height, ref bool fallThrough, ref Vector2 hitboxCenterFrac) {
			fallThrough = false;                                           // platforms carry it
			return true;
		}

		/// <summary>As round as it is.</summary>
		public override bool? Colliding(Rectangle projHitbox, Rectangle box) {
			Vector2 c = projHitbox.Center.ToVector2();
			float x = MathHelper.Clamp(c.X, box.Left, box.Right) - c.X, y = MathHelper.Clamp(c.Y, box.Top, box.Bottom) - c.Y;
			return x * x + y * y < Cut * Cut;
		}

		public override void AI() {
			if (Way == 0f) {
				Way = Projectile.velocity.X >= 0f ? 1f : -1f;
			}
			bool wall = OnWall > 0f, floor = OnFloor > 0f;
			OnWall = Math.Max(0f, OnWall - 1f);
			OnFloor = Math.Max(0f, OnFloor - 1f);
			if (Flying > 0f) {
				Flying--;
			}
			else if (wall) {
				Projectile.velocity = new Vector2(Way * 2f, -ClimbSpeed);        // pressed against it: the game's own collision says how far it gets
			}
			else {
				Projectile.velocity.X = MathHelper.Lerp(Projectile.velocity.X, Way * Speed, 0.25f);
				Projectile.velocity.Y = Math.Min(Projectile.velocity.Y + Gravity, MaxFall);
				if (TileSafety.InWorld((int)(Projectile.Center.X / 16f), (int)(Projectile.Center.Y / 16f), 6)) {
					Collision.StepUp(ref Projectile.position, ref Projectile.velocity, Projectile.width, Projectile.height, ref Projectile.stepSpeed, ref Projectile.gfxOffY);
				}
			}
			MathSafety.Sanitize(ref Projectile.velocity);
			Projectile.rotation += Flying > 0f ? 0.50f : (wall ? ClimbSpeed : Speed) / D.Ring;
			if (Main.dedServ) {
				return;
			}
			Lighting.AddLight(Projectile.Center, 0.55f, 0.32f, 0.10f);
			if ((wall || floor) && Flying <= 0f) {                         // sparks off what its claws bite into
				Vector2 bite = Projectile.Center + (wall ? new Vector2(Way * Box * 0.5f, 0f) : new Vector2(0f, Box * 0.5f));
				RuneCogs.Sparks(bite, Main.rand.NextBool() ? 2 : 1, 0.9f, wall ? new Vector2(-Way, 2.8f) : new Vector2(-Way * 3.4f, -1.8f), 1.05f);
				if (floor && Main.rand.NextBool(5) && CogpunkClientConfig.RollEffect()) {
					Collision.HitTiles(bite - new Vector2(8f, 4f), new Vector2(-Way * 1.5f, -1f), 16, 10);
				}
			}
			else if (Main.rand.NextBool(3)) {
				RuneCogs.Sparks(Projectile.Center + Main.rand.NextVector2CircularEdge(D.Ring, D.Ring), 1, 0.5f, Projectile.velocity * -0.1f, 0.9f);
			}
			if (Projectile.timeLeft % 14 == 0) {
				SoundEngine.PlaySound(SoundID.Item22 with { Volume = 0.22f, Pitch = 0.35f, MaxInstances = 2 }, Projectile.Center);
			}
		}

		/// <summary>Vanilla moves it by whatever velocity is left here without another look at the blocks (decompiled <c>Projectile.HandleMovement</c>), so what the collision cut is
		/// never made longer: the climb itself is <see cref="AI"/>'s, a tick later.</summary>
		public override bool OnTileCollide(Vector2 oldVelocity) {
			bool side = Projectile.velocity.X != oldVelocity.X, cut = Projectile.velocity.Y != oldVelocity.Y, down = cut && oldVelocity.Y > 0f;
			if (Flying > 0f) {                                              // the end of its flight: from here on it rolls
				Flying = 0f;
				Clang(0.5f);
				RuneCogs.Sparks(Projectile.Center, 8, 3f);
				if (Projectile.owner == Main.myPlayer) {
					Projectile.netUpdate = true;
				}
			}
			if (side) {
				if (Climbed < ClimbTicks && !(cut && oldVelocity.Y < 0f)) {
					Climbed++;
					OnWall = 2f;
				}
				else {                                                     // too high, or a ceiling over it: it comes back
					Way = -Way;
					Climbed = 0f;
					OnWall = 0f;
					if (Projectile.owner == Main.myPlayer) {
						Projectile.netUpdate = true;
					}
					Clang(0.5f);
				}
			}
			else if (down) {
				OnFloor = 3f;
				if (oldVelocity.Y > 6f) {
					Projectile.velocity.Y = -oldVelocity.Y * 0.28f;
					Clang(0.4f);
					RuneCogs.Sparks(Projectile.Bottom, 5, 2f, new Vector2(0f, -1.6f));
				}
			}
			return false;
		}

		private void Clang(float volume) {
			if (!Main.dedServ) {
				SoundEngine.PlaySound(SoundID.Item37 with { Volume = volume, Pitch = 0.1f, PitchVariance = 0.15f, MaxInstances = 4 }, Projectile.Center);
			}
		}

		public override void ModifyHitNPC(NPC target, ref NPC.HitModifiers modifiers) {
			Cogwrench.AgainstMachines(target, ref modifiers);
			modifiers.HitDirectionOverride = Way >= 0f ? 1 : -1;           // carried along with it
		}

		public override void OnHitNPC(NPC target, NPC.HitInfo hit, int damageDone) => RuneCogs.Sparks(Vector2.Lerp(Projectile.Center, target.Center, 0.6f), 10, 3.6f, Projectile.velocity * 0.25f, 1.1f);

		public override void OnKill(int timeLeft) {
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item27 with { Volume = 0.5f, Pitch = 0.1f, MaxInstances = 3 }, Projectile.Center);
			for (int k = 0; k < 10; k++) {
				Vector2 way = (MathHelper.TwoPi * k / 10f + Projectile.rotation * Way).ToRotationVector2();
				RuneCogs.Sparks(Projectile.Center + way * D.Ring, 2, 1.2f, way * 2.6f + Projectile.velocity * 0.2f);
			}
		}

		public override bool PreDraw(ref Color lightColor) {
			float fade = Math.Min(1f, Projectile.timeLeft / 14f);
			Vector2 lift = new(0f, Projectile.gfxOffY);
			RuneCogs.Halo(Projectile.Center + lift, 150f, 0.36f * fade);
			RuneCogs.Trail(Projectile, RuneCogs.Size.Saw, 7, 0.22f * fade, Way < 0f);
			RuneCogs.Draw(Projectile.Center + lift, Projectile.rotation, RuneCogs.Size.Saw, fade, mirrored: Way < 0f);
			return false;
		}
	}
}
