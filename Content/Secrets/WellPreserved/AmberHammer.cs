using System;
using Cogpunk.Content.Artifacts;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.Audio;
using Terraria.DataStructures;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.WellPreserved
{
	/// <summary>
	/// The Amber Hammer, a melee artifact (0.62.0, the "Well Preserved" quest's reward; user: "This hammer should have chargeable slam
	/// attack animation (like iron wrench but bigger because the weapon is bigger) if the player holds the normal attack it should
	/// charge to deal up to 300% the damage and increased knockback, on the right click it should shoot the amber from the hammer
	/// dealing a bit more damage when hitting a enemy and then returning (like a mace). This hammer should have 60 base damage and a
	/// one attack per second base attack speed, i will give its artifact node chain on future updates. The amber hammer design has to
	/// be EXACTLY as the one on this prompt").
	/// <para><b>The slam</b> (<see cref="SlamSwing"/>, the Metal Wrench's overhead curve, true melee): held, the swing stops at the top
	/// of its wind-up (<see cref="HoldAt"/>: vanilla takes a tick off <c>itemAnimation</c> before <c>UseStyle</c>, decompiled
	/// <c>Player.ItemCheck_Inner</c>, and the hold puts it back) and charges for up to <see cref="ChargeTicks"/>; let go, it comes
	/// down for up to <see cref="MaxDamageMult"/> x damage and <see cref="MaxKnockbackMult"/> x knockback (in proportion to the charge).
	/// A tap slams at once. The hold reads <c>controlUseItem</c>, which reaches other clients with the player's controls, so every
	/// side poses it alike; the damage is the owner's (melee hits are judged on the owner's client).</para>
	/// <para><b>The throw</b> (right click): the hammer swings forward and its amber flies off it (<see cref="AmberHammerAmber"/>,
	/// <see cref="ThrowDamageMult"/> x damage) and comes back; until it is back the hammer is headless and can't be used.</para>
	/// <para>The sprite is the user's design (art/artifacts/amber_hammer): 84 x 146 px, its head up. Vanilla's swing draws a sprite that
	/// points to its top right, so the hammer is drawn by <see cref="AmberHammerLayer"/> (no use graphic), turned along the haft's
	/// direction at the hand (the shape below: measured from its bottom along the haft, game px). The amber slab's left end in the
	/// sprite is its steep, blunt one, its right end a sloped wedge; the layer mirrors the sprite so the blunt end is the one that
	/// strikes, facing either way (0.63.0, user: "the amber hammer is hitting with the wrong side, it should hit with the more blunt
	/// side instead of the sharper one").</para>
	/// </summary>
	public class AmberHammer : CogpunkItem
	{
		// 0.63.0 (user: "Increase its base damage to 71. the charge should deal up to 400% now"): 71 (was 60), x4 at full charge (was x3)
		public const int Damage = 71, UseTime = 60;
		public const float Knockback = 8f;
		public const int ChargeTicks = 75;
		public const float MaxDamageMult = 4f, MaxKnockbackMult = 2f;
		public const float HoldAt = 0.235f;                      // in the wind-up's held beat (SlamSwing: lift to 0.2, hang to 0.26)
		public const int ThrowUseTime = 50;
		public const float ThrowDamageMult = 1.25f, ThrowSpeed = 15f, ThrowReleaseAt = 0.3f;

		// the sprite measured from its bottom (the gem's point) up the haft, game px: the hand round the lower haft, the amber slab
		// as a capsule (its middle at 127, half its height either side, 22 px round: the slab is wider than it is tall), the haft
		public const float Grip = 32f, AmberAlong = 127f;
		public static readonly SlamShape Shape = new(Grip, 111f, 143f, 22f, Grip, 0f, 4f, DustID.AmberBolt);
		public const int OriginX = 43, OriginY = 146;            // the haft's bottom middle in the 2x texture

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs((int)(MaxDamageMult * 100f), (int)(ThrowDamageMult * 100f));

		public override void SetStaticDefaults() {
			Item.ResearchUnlockCount = 0;                        // an artifact: never duplicated in Journey mode
			CogpunkSets.Artifact[Type] = true;
		}

		public override void SetDefaults() {
			Item.width = 40;
			Item.height = 40;
			Item.DamageType = DamageClass.Melee;
			Item.damage = Damage;
			Item.knockBack = Knockback;
			Item.useStyle = ItemUseStyleID.Swing;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.autoReuse = false;
			Item.noUseGraphic = true;
			Item.UseSound = null;
			Item.value = Item.sellPrice(gold: 10);
			Item.rare = ModContent.RarityType<ArtifactRarity>();
		}

		public static bool AmberOut(Player player) => player.ownedProjectileCounts[ModContent.ProjectileType<AmberHammerAmber>()] > 0;

		public override bool AltFunctionUse(Player player) => true;

		/// <summary>Not while its amber is away; the right click is the throw (a shorter use, no melee hit of its own).</summary>
		public override bool CanUseItem(Player player) {
			if (AmberOut(player)) {
				return false;
			}
			bool throwing = player.altFunctionUse == 2;
			Item.useTime = Item.useAnimation = throwing ? ThrowUseTime : UseTime;
			Item.noMelee = throwing;
			return true;
		}

		public override bool? UseItem(Player player) {
			SlamSwing.TurnToCursor(player);
			return null;
		}

		public override void ModifyItemScale(Player player, ref float scale) {
			scale = 1f;                                          // drawn at its own size (the hits are measured on it)
		}

		/// <summary>Every side, from the synced use: the slam (held at the top of the wind-up while the attack is held), or the throw.</summary>
		public override void UseStyle(Player player, Rectangle heldItemFrame) {
			AmberHammerPlayer hp = player.GetModPlayer<AmberHammerPlayer>();
			if (player.ItemAnimationJustStarted) {
				hp.Begin();
			}
			if (player.altFunctionUse == 2) {
				ThrowPose(player, hp);
				return;
			}
			int hold = (int)MathF.Ceiling(player.itemAnimationMax * (1f - HoldAt));
			if (!hp.Released && player.itemAnimation <= hold) {
				if (player.controlUseItem && !player.dead) {
					player.itemAnimation = hold;                   // back the tick vanilla took: the swing waits at the top
					player.itemTime = Math.Max(player.itemTime, hold);
					hp.Charging(player);
				}
				else {
					hp.Released = true;
				}
			}
			SlamSwing.Pose(player, Shape, 1f);
			hp.SlamEffects(player);
		}

		/// <summary>The throw: the arm swung from up behind the head forward to the cursor's side; the owner lets the amber go at
		/// <see cref="ThrowReleaseAt"/> of the use, aimed at the cursor.</summary>
		private void ThrowPose(Player player, AmberHammerPlayer hp) {
			float done = SlamSwing.Done(player);
			float facing = done < ThrowReleaseAt
				? MathHelper.Lerp(-2.3f, 0.35f, SwingPose.EaseInCubic(done / ThrowReleaseAt))
				: MathHelper.Lerp(0.35f, 0.6f, SwingPose.EaseOutCubic(MathHelper.Clamp((done - ThrowReleaseAt) / (1f - ThrowReleaseAt), 0f, 1f)));
			SwingPose.Apply(player, facing);
			Vector2 corner = player.itemLocation - SwingPose.BladeDirection(player, facing) * Grip;
			if (MathSafety.IsFinite(corner)) {
				player.itemLocation = corner;
			}
			float prev = SlamSwing.Done(player, 1);
			if (prev < ThrowReleaseAt && done >= ThrowReleaseAt && !hp.Thrown) {
				hp.Thrown = true;
				if (!Main.dedServ) {
					SoundEngine.PlaySound(SoundID.Item1 with { Pitch = -0.5f, Volume = 0.9f }, player.Center);
				}
				if (player.whoAmI == Main.myPlayer) {
					Vector2 head = player.itemLocation + SwingPose.BladeDirection(player, facing) * AmberAlong;
					Vector2 aim = (Main.MouseWorld - head).SafeNormalize(new Vector2(player.direction, 0f));
					if (!MathSafety.IsFinite(head)) {
						head = player.MountedCenter;
					}
					int damage = (int)Math.Round(player.GetWeaponDamage(Item) * ThrowDamageMult);
					SafeSpawn.TryNewProjectile(player.GetSource_ItemUse(Item), head, aim * ThrowSpeed, ModContent.ProjectileType<AmberHammerAmber>(),
						damage, player.GetWeaponKnockback(Item), out _, player.whoAmI);
				}
			}
		}

		/// <summary>Only while it comes down and recoils (the slam: not the throw).</summary>
		public override void UseItemHitbox(Player player, ref Rectangle hitbox, ref bool noHitbox) {
			if (player.altFunctionUse != 2 && SlamSwing.Hitbox(player, Shape, 1f, out Rectangle box)) {
				hitbox = box;
			}
			else {
				noHitbox = true;
			}
		}

		public override bool? CanMeleeAttackCollideWithNPC(Rectangle meleeAttackHitbox, Player player, NPC target) {
			return player.altFunctionUse != 2 && SlamSwing.Hits(player, Shape, 1f, target.Hitbox);
		}

		/// <summary>The charge: x1 to x3 damage and x1 to x2 knockback, in proportion to how long the slam was held.</summary>
		public override void ModifyHitNPC(Player player, NPC target, ref NPC.HitModifiers modifiers) {
			float f = player.GetModPlayer<AmberHammerPlayer>().Fraction;
			modifiers.SourceDamage *= 1f + (MaxDamageMult - 1f) * f;
			modifiers.Knockback *= 1f + (MaxKnockbackMult - 1f) * f;
		}

		public override void ModifyHitPvp(Player player, Player target, ref Player.HurtModifiers modifiers) {
			float f = player.GetModPlayer<AmberHammerPlayer>().Fraction;
			modifiers.SourceDamage *= 1f + (MaxDamageMult - 1f) * f;
			modifiers.Knockback *= 1f + (MaxKnockbackMult - 1f) * f;
		}
	}

	/// <summary>The Amber Hammer's slam charge (every side poses it from the synced use; the owner's counts for the damage).</summary>
	public sealed class AmberHammerPlayer : ModPlayer
	{
		public int Charge;
		public bool Released, Thrown;
		private bool fullAnnounced;

		public float Fraction => Math.Clamp(Charge / (float)AmberHammer.ChargeTicks, 0f, 1f);

		internal void Begin() {
			Charge = 0;
			Released = Thrown = fullAnnounced = false;
		}

		internal void Charging(Player player) {
			if (Charge < AmberHammer.ChargeTicks) {
				Charge++;
			}
			if (Main.dedServ) {
				return;
			}
			Vector2 head = HeadAt(player);
			if (Charge % 6 == 0 && CogpunkClientConfig.RollEffect()
				&& SafeSpawn.TryNewDust(head + Main.rand.NextVector2Circular(30f, 16f), 0, 0, DustID.GoldFlame, out Dust d, 0f, -0.8f)) {
				d.noGravity = true;
				d.scale = 0.8f + Fraction * 0.6f;
			}
			if (Charge >= AmberHammer.ChargeTicks && !fullAnnounced) {
				fullAnnounced = true;                            // fully charged: a ring and a flare of amber light
				SoundEngine.PlaySound(SoundID.MaxMana with { Pitch = -0.3f }, head);
				for (int k = 0; k < 14; k++) {
					if (SafeSpawn.TryNewDust(head, 0, 0, DustID.AmberBolt, out Dust f, Main.rand.NextFloat(-3f, 3f), Main.rand.NextFloat(-3f, 3f))) {
						f.noGravity = true;
					}
				}
			}
		}

		/// <summary>Clients: the charged slam's strike: more amber shards, a heavier sound and a harder punch of the swinger's camera.</summary>
		internal void SlamEffects(Player player) {
			if (Main.dedServ || Fraction < 0.05f) {
				return;
			}
			float done = SlamSwing.Done(player), prev = SlamSwing.Done(player, 1);
			if (prev >= SlamSwing.ImpactAt || done < SlamSwing.ImpactAt) {
				return;
			}
			Vector2 head = HeadAt(player);
			SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.6f, Volume = 0.5f + 0.5f * Fraction }, head);
			int n = (int)(8 + 20 * Fraction);
			for (int k = 0; k < n; k++) {
				SafeSpawn.TryNewDust(head + Main.rand.NextVector2Circular(20f, 8f), 0, 0, DustID.AmberBolt, out _,
					Main.rand.NextFloat(-4f, 4f) * (0.5f + Fraction), -Main.rand.NextFloat(1f, 5f) * (0.5f + Fraction));
			}
			if (player.whoAmI == Main.myPlayer && (CogpunkClientConfig.Instance?.ScreenShake ?? true)) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(head, Vector2.UnitY, 3f + 6f * Fraction, 8f, 14, 900f, "Cogpunk:AmberSlam"));
			}
		}

		/// <summary>The amber's middle this tick (the slam's pose: the corner plus the haft's direction).</summary>
		internal static Vector2 HeadAt(Player player) {
			Vector2 d = SwingPose.HeldBladeDirection(player, player.itemRotation);
			Vector2 head = player.itemLocation + d * AmberHammer.AmberAlong;
			return MathSafety.IsFinite(head) ? head : player.Center;
		}
	}

	/// <summary>
	/// Draws the Amber Hammer in use (it has no use graphic): its sprite (head up) turned along the haft's direction, the haft's bottom
	/// at the corner the slam's pose puts in <c>itemLocation</c>, with vanilla's held-item light and flip; the amber's own light over it
	/// (brighter as the slam charges; an alpha-0 colour adds light); while it comes down, three fading copies where it was (the smear);
	/// headless while its amber is away. Every client draws every player's from the synced use.
	/// </summary>
	public sealed class AmberHammerLayer : PlayerDrawLayer
	{
		private static Asset<Texture2D> full, headless, glow;
		private static readonly float[] Smear = { 0.4f, 0.24f, 0.11f };

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			full = ModContent.Request<Texture2D>("Cogpunk/Content/Secrets/WellPreserved/AmberHammer");
			headless = ModContent.Request<Texture2D>("Cogpunk/Content/Secrets/WellPreserved/AmberHammer_Headless");
			glow = ModContent.Request<Texture2D>("Cogpunk/Content/Secrets/WellPreserved/AmberHammer_Glow");
		}

		public override void Unload() {
			full = headless = glow = null;
		}

		public override Position GetDefaultPosition() => new AfterParent(PlayerDrawLayers.HeldItem);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			return drawInfo.shadow == 0f && player.itemAnimation > 0 && !player.dead && !player.frozen && player.HeldItem.ModItem is AmberHammer;
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			bool away = AmberHammer.AmberOut(player);
			Asset<Texture2D> sheet = away ? headless : full;
			if (sheet?.IsLoaded != true) {
				return;
			}
			Texture2D tex = sheet.Value;
			// turned along the haft, the slab's left end leads the strike when unmirrored facing left, so the sprite is mirrored facing
			// right: the blunt end comes down either way (the wedge-shaped right end trails)
			SpriteEffects flip = player.direction == 1 ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
			Vector2 origin = new(player.direction == 1 ? tex.Width - AmberHammer.OriginX : AmberHammer.OriginX, AmberHammer.OriginY);
			Color light = Lighting.GetColor((int)(player.Center.X / 16f), (int)(player.Center.Y / 16f));
			Color tint = player.HeldItem.GetAlpha(light);
			float charge = player.GetModPlayer<AmberHammerPlayer>().Fraction;
			if (player.altFunctionUse != 2 && !away) {
				float done = SlamSwing.Done(player);
				if (done >= SlamSwing.HangEnd && done < SlamSwing.ImpactAt + 0.05f) {
					float ground = SlamSwing.GroundAngle(player, AmberHammer.Shape, 1f);
					for (int k = 0; k < Smear.Length; k++) {
						float d = SlamSwing.Done(player, k + 1);
						if (d < SlamSwing.HangEnd) {
							break;
						}
						Vector2 corner = SlamSwing.Corner(player, AmberHammer.Shape, SlamSwing.Angle(d, ground), 1f, out float rot);
						if (MathSafety.IsFinite(corner)) {
							Add(ref drawInfo, tex, corner, Turn(player, rot), origin, tint * Smear[k], flip);
						}
					}
				}
			}
			Vector2 at = player.itemLocation;
			if (!MathSafety.IsFinite(at)) {
				return;
			}
			float rotation = Turn(player, player.itemRotation);
			Add(ref drawInfo, tex, at, rotation, origin, tint, flip);
			if (!away && glow?.IsLoaded == true) {
				Add(ref drawInfo, glow.Value, at, rotation, origin, new Color(255, 232, 170, 0) * (0.3f + 0.7f * charge), flip);
			}
		}

		/// <summary>The rotation that lays the head-up sprite along the haft (vanilla's itemRotation describes a sprite pointing to its
		/// top right: <c>SwingPose.HeldBladeDirection</c> turns it into the haft's direction).</summary>
		private static float Turn(Player player, float itemRotation) {
			Vector2 d = SwingPose.HeldBladeDirection(player, itemRotation);
			return MathF.Atan2(d.Y, d.X) + MathHelper.PiOver2;
		}

		private static void Add(ref PlayerDrawSet drawInfo, Texture2D tex, Vector2 worldCorner, float rotation, Vector2 origin, Color color, SpriteEffects flip) {
			Vector2 location = drawInfo.Position + (worldCorner - drawInfo.drawPlayer.position);    // as PlayerDrawSet.ItemLocation is made
			Vector2 at = new((int)(location.X - Main.screenPosition.X), (int)(location.Y - Main.screenPosition.Y));
			drawInfo.DrawDataCache.Add(new DrawData(tex, at, null, color, rotation, origin, 1f, flip));
		}
	}
}
