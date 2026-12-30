using System;
using System.Collections.Generic;
using Cogpunk.Content.Artifacts;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Cogpunk.Core.Templates;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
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
	/// <para>That chain is the user's since 0.93.0: <see cref="AmberHammerChain"/>; its fork turns the amber to jade or hallows it (<see cref="HammerForm"/>).</para>
	/// <para><b>The slam</b> (<see cref="SlamSwing"/>, the Metal Wrench's overhead curve, true melee): held, the swing stops at the top
	/// of its wind-up (<see cref="HoldAt"/>: vanilla takes a tick off <c>itemAnimation</c> before <c>UseStyle</c>, decompiled
	/// <c>Player.ItemCheck_Inner</c>, and the hold puts it back) and charges for up to <see cref="ChargeTicks"/>; let go, it comes
	/// down for up to <see cref="MaxDamageMult"/> x damage and <see cref="MaxKnockbackMult"/> x knockback (in proportion to the charge).
	/// A tap slams at once. The hold reads <c>controlUseItem</c>, which reaches other clients with the player's controls, so every
	/// side poses it alike; the damage is the owner's (melee hits are judged on the owner's client).</para>
	/// <para><b>The throw</b> (right click): the hammer swings forward and its amber flies off it (<see cref="AmberHammerAmber"/>,
	/// <see cref="ThrowDamageMult"/> x damage) and comes back, or shatters and leaves its skull to come back; until then the hammer is headless and can't be used.</para>
	/// <para>The sprite is the user's design (art/artifacts/amber_hammer): 84 x 146 px, its head up. Vanilla's swing draws a sprite that
	/// points to its top right, so the hammer is drawn by <see cref="AmberHammerLayer"/> (no use graphic), turned along the haft's
	/// direction at the hand (the shape below: measured from its bottom along the haft, game px). The amber slab's left end in the
	/// sprite is its steep, blunt one, its right end a sloped wedge; the layer mirrors the sprite so the blunt end is the one that
	/// strikes, facing either way (0.63.0, user: "the amber hammer is hitting with the wrong side, it should hit with the more blunt
	/// side instead of the sharper one").</para>
	/// </summary>
	public class AmberHammer : CogpunkItem, ISlamWeapon, IArtifactLook
	{
		// 0.63.0 (user: "Increase its base damage to 71. the charge should deal up to 400% now"): 71 (was 60), x4 at full charge (was x3)
		public const int Damage = 71, UseTime = 60;
		public const float Knockback = 8f;
		public const int ChargeTicks = 75;
		public const float MaxDamageMult = 4f, MaxKnockbackMult = 2f;
		public const float HoldAt = 0.235f;                      // in the wind-up's held beat (SlamSwing: lift to 0.2, hang to 0.26)
		public const int ThrowUseTime = 50;
		public const float ThrowDamageMult = 1.25f, ThrowSpeed = 15f, ThrowReleaseAt = 0.3f;

		// the sprite measured from its bottom (the gem's point) up the haft, game px: the hand round the lower haft, the amber slab round its
		// middle at 127 (as far out as it was struck with until 0.92.0; to the sides it now is as wide as it is drawn), the haft. What
		// touches the ground is the slab's blunt end, 38 px off the haft's line. Its forms change the stone, not its shape
		public const float Grip = 32f, AmberAlong = 127f;
		private static readonly SlamShape[] shapes = { Made(HammerForm.Amber, SlamLook.Amber), Made(HammerForm.Jade, SlamLook.AmberInJade), Made(HammerForm.Reliquary, SlamLook.AmberInLight) };

		private static SlamShape Made(HammerForm form, SlamLook look) => new(Grip, AmberAlong - 1f, AmberAlong + 1f, 34f, Grip, 0f, 4f, AmberHammerChain.DustOf(form), look, 35f);

		/// <summary>The slam's shape by its wielder's form (<see cref="HammerForm"/>).</summary>
		public static ref readonly SlamShape ShapeOf(Player player) => ref shapes[(int)AmberHammerChain.FormOf(player)];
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

		public SlamShape Slam => shapes[0];
		SlamShape ISlamWeapon.ShapeFor(Player player) => ShapeOf(player);
		bool ISlamWeapon.Slams(Player player) => player.altFunctionUse != 2 && !AmberOut(player);
		bool ISlamWeapon.DrawsItself => true;

		public static bool AmberOut(Player player) => player.ownedProjectileCounts[ModContent.ProjectileType<AmberHammerAmber>()] > 0;

		/// <summary>Every node of its chain adds base damage (<see cref="AmberHammerChain.BonusDamage"/>).</summary>
		public override void ModifyWeaponDamage(Player player, ref StatModifier damage) => damage.Base += AmberHammerChain.BonusDamage(player);

		// the transformation's look (0.92.0): the wielder's research names and draws it, as the Jade Cursed Glaives'

		public override void UpdateInventory(Player player) {
			if (player.whoAmI != Main.myPlayer) {
				return;
			}
			HammerForm form = AmberHammerChain.FormOf(player);
			if (form == HammerForm.Amber) {
				Item.ClearNameOverride();
			}
			else {
				Item.SetNameOverride(AmberHammerChain.NameOf(form));
			}
		}

		public override void ModifyTooltips(List<TooltipLine> tooltips) => AmberHammerChain.Tell(tooltips, Mod, Main.LocalPlayer);

		/// <summary>The form's sprite, fitted to the slot the way vanilla fits the base one.</summary>
		public override bool PreDrawInInventory(SpriteBatch spriteBatch, Vector2 position, Rectangle frame, Color drawColor, Color itemColor, Vector2 origin, float scale) {
			Texture2D look = LookTexture();
			if (look == null) {
				return true;
			}
			float fit = scale * Math.Max(frame.Width, frame.Height) / Math.Max(look.Width, look.Height);
			spriteBatch.Draw(look, position, null, drawColor, 0f, look.Size() * 0.5f, fit, SpriteEffects.None, 0f);
			return false;
		}

		/// <summary>On the ground and in the slots: the form of whoever looks at it; the item's own sprite as it was found.</summary>
		public Texture2D LookTexture() {
			HammerForm form = AmberHammerChain.FormOf(Main.LocalPlayer);
			return form == HammerForm.Amber ? null : AmberHammerArt.Whole(form);
		}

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
				hp.Begin(player.altFunctionUse != 2);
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
			SlamSwing.Pose(player, ShapeOf(player), 1f, 0.8f + 0.9f * hp.Fraction);
			hp.SlamEffects(player, Item);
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
					Vector2 head = player.itemLocation + SwingPose.BladeDirection(player, facing) * AmberAlong, off = Main.MouseWorld - player.MountedCenter;
					float reach = AmberAlong - Grip + 50f;
					if (off.LengthSquared() < reach * reach || !MathSafety.IsFinite(head) || Collision.SolidCollision(head - new Vector2(23f, 15f), 46, 30) || !Collision.CanHitLine(player.Center, 1, 1, head, 1, 1)) {
						// 0.92.0: at somebody closer than the hammer's head it would start behind them, and let go over flat ground it would start in the floor and bounce straight back
						head = player.MountedCenter;
					}
					Vector2 aim = (Main.MouseWorld - head).SafeNormalize(new Vector2(player.direction, 0f));
					bool charged = hp.Awake;                                 // Preserved: this counts as a charged attack, too
					int damage = (int)Math.Round(player.GetWeaponDamage(Item) * ThrowDamageMult * (charged ? MaxDamageMult : 1f));
					SafeSpawn.TryNewProjectile(player.GetSource_ItemUse(Item), head, aim * ThrowSpeed, ModContent.ProjectileType<AmberHammerAmber>(),
						damage, player.GetWeaponKnockback(Item), out _, player.whoAmI, ai2: charged ? AmberHammerAmber.ChargedFlag : 0f);
				}
			}
		}

		/// <summary>Only while it comes down and recoils (the slam: not the throw).</summary>
		public override void UseItemHitbox(Player player, ref Rectangle hitbox, ref bool noHitbox) {
			if (player.altFunctionUse != 2 && SlamSwing.Hitbox(player, ShapeOf(player), 1f, out Rectangle box)) {
				hitbox = box;
			}
			else {
				noHitbox = true;
			}
		}

		public override bool? CanMeleeAttackCollideWithNPC(Rectangle meleeAttackHitbox, Player player, NPC target) {
			return player.altFunctionUse != 2 && SlamSwing.Hits(player, ShapeOf(player), 1f, target.Hitbox);
		}

		/// <summary>The charge: x1 to x4 damage and x1 to x2 knockback, in proportion to how long the slam was held.</summary>
		public override void ModifyHitNPC(Player player, NPC target, ref NPC.HitModifiers modifiers) {
			AmberHammerPlayer hp = player.GetModPlayer<AmberHammerPlayer>();
			float f = hp.Fraction;
			modifiers.SourceDamage *= 1f + (MaxDamageMult - 1f) * f;
			modifiers.Knockback *= 1f + (MaxKnockbackMult - 1f) * f;
			AmberHammerChain.Modify(player, target, hp.Full, ref modifiers);
		}

		/// <summary>The slam's own blow: whom it struck is whom a meteor falls on if nobody is far off.</summary>
		public override void OnHitNPC(Player player, NPC target, NPC.HitInfo hit, int damageDone) {
			AmberHammerChain.OnHit(player, target);
			player.GetModPlayer<AmberHammerPlayer>().Struck(target);
		}

		public override void ModifyHitPvp(Player player, Player target, ref Player.HurtModifiers modifiers) {
			float f = player.GetModPlayer<AmberHammerPlayer>().Fraction;
			modifiers.SourceDamage *= 1f + (MaxDamageMult - 1f) * f;
			modifiers.Knockback *= 1f + (MaxKnockbackMult - 1f) * f;
		}
	}

	/// <summary>The Amber Hammer's slam charge (every side poses it from the synced use; the owner's counts for the damage), and what makes a slam start with a full one.</summary>
	public sealed class AmberHammerPlayer : ModPlayer
	{
		public int Charge;
		public bool Released, Thrown;
		private bool fullAnnounced, spiked, called;
		/// <summary>Ticks in which the next slam is charged as it starts (Full Circle: the skull was caught).</summary>
		private int primed;
		/// <summary>Quick Set: slams since the last fourth.</summary>
		private int slams;
		private int struck = -1;

		public float Fraction => Math.Clamp(Charge / (float)AmberHammer.ChargeTicks, 0f, 1f);
		public bool Full => Charge >= AmberHammer.ChargeTicks;
		/// <summary>Preserved: the amber has shattered under a blow, and for a while every attack counts as charged.</summary>
		public bool Awake => Player.HasBuff(ModContent.BuffType<AmberWrath>());
		/// <summary>The next slam starts with a full charge, whatever for.</summary>
		public bool Ready => primed > 0 || Awake || slams == AmberHammerChain.QuickEvery - 1 && AmberHammerChain.Has(Player, AmberHammerChain.QuickNode);

		/// <summary>Every side, as a use starts. Two reasons at once for a full charge are one charge: the other is spent with it (user: "its wasted if the player also procs with the "full circle" charged effect").</summary>
		internal void Begin(bool slam) {
			Charge = 0;
			Released = Thrown = spiked = called = fullAnnounced = false;
			struck = -1;
			if (!slam) {
				return;
			}
			if (Ready) {
				Charge = AmberHammer.ChargeTicks;
			}
			slams = AmberHammerChain.Has(Player, AmberHammerChain.QuickNode) ? (slams + 1) % AmberHammerChain.QuickEvery : 0;
			primed = 0;
		}

		/// <summary>The owner's client: how often the last slam's spikes have struck each enemy.</summary>
		private readonly byte[] spikes = new byte[Main.maxNPCs];

		internal void NewSpikes() => Array.Clear(spikes);

		internal bool SpikesMayStrike(NPC npc) => npc.whoAmI < 0 || npc.whoAmI >= spikes.Length || spikes[npc.whoAmI] < AmberHammerChain.SpikeStrikes(Player);

		internal void SpikeStruck(NPC npc) {
			if (npc.whoAmI >= 0 && npc.whoAmI < spikes.Length && spikes[npc.whoAmI] < byte.MaxValue) {
				spikes[npc.whoAmI]++;
			}
		}

		/// <summary>The owner's client: the slam has hit somebody; the one of them with the most life left is remembered.</summary>
		internal void Struck(NPC npc) {
			if (struck < 0 || !Main.npc[struck].active || npc.life > Main.npc[struck].life) {
				struck = npc.whoAmI;
			}
		}

		/// <summary>Every side, as its wielder catches the skull (<see cref="AmberHammerAmber"/>): with Full Circle the next slam is charged.</summary>
		internal void Caught() {
			if (!AmberHammerChain.Has(Player, AmberHammerChain.CircleNode)) {
				return;
			}
			primed = AmberHammerChain.CircleTicks;
			Sparkle(Player.Center, 14);
		}

		public override void PostUpdate() => primed = Math.Max(0, primed - 1);

		public override void UpdateDead() => primed = slams = 0;

		/// <summary>Clients: a chime and a ring of the stone's sparks. A slam is charged.</summary>
		private void Sparkle(Vector2 at, int count) {
			if (Main.dedServ) {
				return;
			}
			SoundEngine.PlaySound(SoundID.MaxMana with { Pitch = -0.3f }, at);
			int dust = AmberHammerChain.DustOf(AmberHammerChain.FormOf(Player));
			for (int k = 0; k < count; k++) {
				if (SafeSpawn.TryNewDust(at, 0, 0, dust, out Dust f)) {
					f.velocity = (MathHelper.TwoPi * k / count).ToRotationVector2() * Main.rand.NextFloat(2.2f, 3.4f);
					f.noGravity = true;
				}
			}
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
				&& SafeSpawn.TryNewDust(head + Main.rand.NextVector2Circular(30f, 16f), 0, 0, AmberHammerChain.FormOf(player) == HammerForm.Jade ? DustID.GemEmerald : DustID.GoldFlame, out Dust d, 0f, -0.8f)) {
				d.noGravity = true;
				d.scale = 0.8f + Fraction * 0.6f;
			}
		}

		/// <summary>
		/// Every tick of a slam. As it is fully charged: a flare on its head. As it lands, on its wielder's own client: the spikes (<see cref="AmberHammerChain.Spikes"/>); and once its blow is over and it is
		/// known who was struck, a charged one's meteor (<see cref="AmberHammerChain.Meteor"/>). Clients: more shards, a heavier sound and a harder punch of the swinger's camera, by the charge.
		/// </summary>
		internal void SlamEffects(Player player, Item item) {
			float done = SlamSwing.Done(player), prev = SlamSwing.Done(player, 1);
			Vector2 head = HeadAt(player);
			if (Full && !fullAnnounced) {
				fullAnnounced = true;
				Sparkle(head, 14);
			}
			if (Full && !called && done >= SlamSwing.BounceEnd) {
				called = true;
				if (player.whoAmI == Main.myPlayer) {
					AmberHammerChain.Meteor(player, player.GetSource_ItemUse(item), player.GetWeaponDamage(item), player.GetWeaponKnockback(item), head, struck >= 0 ? Main.npc[struck] : null);
				}
			}
			if (spiked || done < SlamSwing.ImpactAt) {
				return;
			}
			spiked = true;
			AmberHammerChain.Spikes(player, item, head, Fraction);
			if (Main.dedServ || Fraction < 0.05f || prev >= SlamSwing.ImpactAt) {
				return;
			}
			SoundEngine.PlaySound(SoundID.Item14 with { Pitch = -0.6f, Volume = 0.5f + 0.5f * Fraction }, head);
			int n = (int)(8 + 20 * Fraction), dust = AmberHammerChain.DustOf(AmberHammerChain.FormOf(player));
			for (int k = 0; k < n; k++) {
				SafeSpawn.TryNewDust(head + Main.rand.NextVector2Circular(20f, 8f), 0, 0, dust, out _,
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
		private static readonly float[] Smear = { 0.4f, 0.24f, 0.11f };

		public override Position GetDefaultPosition() => new AfterParent(PlayerDrawLayers.HeldItem);

		public override bool GetDefaultVisibility(PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			return drawInfo.shadow == 0f && player.itemAnimation > 0 && !player.dead && !player.frozen && player.HeldItem.ModItem is AmberHammer;
		}

		protected override void Draw(ref PlayerDrawSet drawInfo) {
			Player player = drawInfo.drawPlayer;
			bool away = AmberHammer.AmberOut(player);
			HammerForm form = AmberHammerChain.FormOf(player);
			Texture2D tex = away ? AmberHammerArt.Headless(form) : AmberHammerArt.Whole(form);
			if (tex == null) {
				return;
			}
			// turned along the haft, the slab's left end leads the strike when unmirrored facing left, so the sprite is mirrored facing
			// right: the blunt end comes down either way (the wedge-shaped right end trails)
			SpriteEffects flip = player.direction == 1 ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
			Vector2 origin = new(AmberHammer.OriginX, AmberHammer.OriginY);
			if (player.direction == 1) {
				origin.X = tex.Width - origin.X;
			}
			Color light = Lighting.GetColor((int)(player.Center.X / 16f), (int)(player.Center.Y / 16f));
			Color tint = player.HeldItem.GetAlpha(light);
			AmberHammerPlayer hammer = player.GetModPlayer<AmberHammerPlayer>();
			float charge = hammer.Fraction;
			Vector2 shake = Vector2.Zero;
			if (player.altFunctionUse != 2 && !away) {
				float done = SlamSwing.Done(player);
				if (done >= SlamSwing.HangEnd && done < SlamSwing.ImpactAt + 0.05f) {
					ref readonly SlamShape shape = ref AmberHammer.ShapeOf(player);
					float ground = SlamSwing.GroundAngle(player, shape, 1f);
					for (int k = Smear.Length - 1; k >= 0; k--) {
						float d = SlamSwing.Done(player, k + 1);
						if (d < SlamSwing.HangEnd) {
							continue;
						}
						Vector2 corner = SlamSwing.Corner(player, shape, SlamSwing.Angle(d, ground), 1f, out float rot);
						if (MathSafety.IsFinite(corner)) {
							Add(ref drawInfo, tex, corner, Turn(player, rot), origin, tint * Smear[k], flip);
						}
					}
				}
				else if (!hammer.Released && charge > 0.35f) {                  // it trembles as it fills
					shake = new Vector2(Main.GameUpdateCount / 2 % 2 == 0 ? 0f : 2f, Main.GameUpdateCount / 3 % 2 == 0 ? 0f : -2f) * (charge >= 1f ? 1f : 0.5f);
				}
			}
			Vector2 at = player.itemLocation + shake;
			if (!MathSafety.IsFinite(at)) {
				return;
			}
			float rotation = Turn(player, player.itemRotation);
			if (!away && form == HammerForm.Reliquary && AmberHammerArt.Aura is Texture2D aura) {          // the light that lies round the stone
				Rectangle frame = AmberHammerArt.AuraFrame;
				Vector2 round = new(AmberHammer.OriginX + AmberArtData.AuraPad, AmberHammer.OriginY + AmberArtData.AuraPad);
				if (player.direction == 1) {
					round.X = frame.Width - round.X;
				}
				Add(ref drawInfo, aura, at, rotation, round, new Color(255, 255, 255, 0) * (0.42f + 0.38f * charge), flip, frame);
			}
			Add(ref drawInfo, tex, at, rotation, origin, tint, flip);
			if (!away && AmberHammerArt.Glow(form) is Texture2D glow) {
				Add(ref drawInfo, glow, at, rotation, origin, (form == HammerForm.Jade ? new Color(190, 255, 214, 0) : new Color(255, 232, 170, 0)) * (0.3f + 0.7f * charge), flip);
			}
		}

		/// <summary>The rotation that lays the head-up sprite along the haft (vanilla's itemRotation describes a sprite pointing to its
		/// top right: <c>SwingPose.HeldBladeDirection</c> turns it into the haft's direction).</summary>
		private static float Turn(Player player, float itemRotation) {
			Vector2 d = SwingPose.HeldBladeDirection(player, itemRotation);
			return MathF.Atan2(d.Y, d.X) + MathHelper.PiOver2;
		}

		private static void Add(ref PlayerDrawSet drawInfo, Texture2D tex, Vector2 worldCorner, float rotation, Vector2 origin, Color color, SpriteEffects flip, Rectangle? source = null) {
			Vector2 location = drawInfo.Position + (worldCorner - drawInfo.drawPlayer.position);    // as PlayerDrawSet.ItemLocation is made
			Vector2 at = new((int)(location.X - Main.screenPosition.X), (int)(location.Y - Main.screenPosition.Y));
			drawInfo.DrawDataCache.Add(new DrawData(tex, at, source, color, rotation, origin, 1f, flip));
		}
	}
}
