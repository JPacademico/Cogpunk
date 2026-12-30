using System;
using Cogpunk.Content.Junkyard.Items;
using Cogpunk.Content.Junkyard.Tiles;
using Cogpunk.Content.OldBrassTown.Items;
using Cogpunk.Core.Combat;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Audio;
using Terraria.Graphics.CameraModifiers;
using Terraria.ID;
using Terraria.Localization;
using Terraria.ModLoader;

namespace Cogpunk.Content.Mechanist.Weapons
{
	/// <summary>Firesaw, a Mechanist chainsaw greatsword with a petrol engine.</summary>
	public class Firesaw : MechanistWeapon, IElementAtTimes
	{
		public const int Damage = 42;
		public const int UseTime = 26;
		public const int Steam = 3, FireSteam = 6;
		public const float Knockback = 0.5f;
		public const int OnFireTicks = 180;                       // the Volcano's 3 s
		public const int BarCost = 7, MetalCost = 11, TarCost = 8;

		// the swing: fractions of the use; angles in the facing frame (radians, 0 ahead, + down, - up)
		public const float WindEnd = 0.24f, SlashEnd = 0.5f, OverEnd = 0.62f, SettleEnd = 0.85f;
		public const float HitFrom = WindEnd, HitTo = 0.56f;
		public const float High = -2.2f, Low = 1.0f;              // the slash's two ends: up behind the head, down ahead
		public const float PullBack = 0.3f, Overshoot = 0.2f;

		// the sprite (FiresawSwing.png, 80x80 frames; FiresawFire.png, 104x104, their bottom-left corners shared)
		public const int Size = 80, FireSize = 104, Frames = 3, FrameTicks = 2, Gap = 2;
		public const int GripX = 23, GripY = 57, FireGripY = 81;  // the hand, on the blade's axis
		// measured along the axis from the hand (game px at scale 1): the bar from 22 to the nose at 76, 8.5 px either side
		// of the axis with the teeth; the fire's jet to 109 (two tiles past the nose) and its flames 14 px off the teeth
		public const float BladeStart = 22f, Reach = 77f, FireReach = 109f, BladeRadius = 9f, FireRadius = 13f, FireBelow = 3f;

		private static readonly SoundStyle SwingSound = SoundID.Item1 with { Pitch = -0.35f, Volume = 0.85f, PitchVariance = 0.15f };
		private static readonly SoundStyle RevSound = SoundID.Item22 with { Pitch = -0.1f, Volume = 0.45f, PitchVariance = 0.2f, MaxInstances = 2 };
		private static readonly SoundStyle FireSound = SoundID.Item34 with { Volume = 0.45f, PitchVariance = 0.2f, MaxInstances = 2 };

		public override decimal SteamCost => Steam;

		/// <summary>The right click infuses the blade with fire: <see cref="FireSteam"/> instead of <see cref="Steam"/>.</summary>
		public override decimal SteamCostFor(Player player) => player.altFunctionUse == 2 ? FireSteam : Steam;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(FireSteam, OnFireTicks / 60);

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			ItemID.Sets.ItemsThatAllowRepeatedRightClick[Type] = true;
			CogpunkSets.FireBlade[Type] = true;                       // while its fire runs (0.90.0)
		}

		public override void SetDefaults() {
			Item.damage = Damage;
			Item.DamageType = ModContent.GetInstance<MechanistDamage>();
			Item.knockBack = Knockback;
			Item.useStyle = ItemUseStyleID.Swing;
			Item.useTime = UseTime;
			Item.useAnimation = UseTime;
			Item.autoReuse = true;
			Item.noUseGraphic = true;                        // FiresawLayer draws it (the chain runs, the fire burns)
			Item.UseSound = null;                            // the slash plays its own sounds
			Item.width = 40;
			Item.height = 40;
			Item.value = Item.sellPrice(gold: 2);
			Item.rare = ItemRarityID.Orange;
		}

		public override bool AltFunctionUse(Player player) => true;

		public override void ModifyItemScale(Player player, ref float scale) => scale *= SwingPose.SwordScale;

		// The swing

		/// <summary>0.1: how far <paramref name="player"/>'s swing has run, <paramref name="ticksBack"/> ticks ago.</summary>
		public static float Done(Player player, int ticksBack = 0) => player.GetModPlayer<FiresawPlayer>().Progress(ticksBack);

		private static float EaseInOutCubic(float t) => t < 0.5f ? 4f * t * t * t : 1f - MathF.Pow(-2f * t + 2f, 3f) * 0.5f;

		/// <summary>The blade's facing-frame angle at <paramref name="done"/> of a down-slash (<paramref name="up"/> false) or
		/// an up-slash: from where the last slash ended, pulled back past its start, slashed through to the far end, over it
		/// and back.</summary>
		public static float SwingAngle(float done, bool up) {
			float from = up ? Low : High;                    // where the other slash left the blade
			float to = up ? High : Low;
			float sign = up ? -1f : 1f;                      // the slash's way: down (+) or up (-)
			float start = from - sign * PullBack;
			float over = to + sign * Overshoot;
			if (done < WindEnd) {
				return MathHelper.Lerp(from, start, SwingPose.EaseOutCubic(SwingPose.Phase(done, 0f, WindEnd)));
			}
			if (done < SlashEnd) {
				return MathHelper.Lerp(start, to, EaseInOutCubic(SwingPose.Phase(done, WindEnd, SlashEnd)));
			}
			if (done < OverEnd) {
				return MathHelper.Lerp(to, over, SwingPose.EaseOutCubic(SwingPose.Phase(done, SlashEnd, OverEnd)));
			}
			return MathHelper.Lerp(over, to, EaseInOutCubic(SwingPose.Phase(done, OverEnd, SettleEnd)));
		}

		/// <summary>
		/// <paramref name="player"/>'s blade angle, <paramref name="ticksBack"/> ticks ago (same swing), turned by the
		/// swing's aim now.
		/// </summary>
		public static float SwingAngle(Player player, int ticksBack = 0) {
			return SwingAngle(Done(player, ticksBack), player.GetModPlayer<FiresawPlayer>().Upswing) + DirectionalSwing.AimOf(player);
		}

		/// <summary>True if the current swing started as a fire attack.</summary>
		public static bool Burning(Player player) => player.GetModPlayer<FiresawPlayer>().Burning;

		public bool HasElementNow(Player wielder) => Burning(wielder);

		/// <summary>The owner aims and poses their attack before vanilla checks melee hits.</summary>
		public override void UseStyle(Player player, Rectangle heldItemFrame) {
			if (player.whoAmI != Main.myPlayer) {
				return;
			}
			DirectionalSwing.Aim(player);
			if (player.ItemAnimationJustStarted) {
				player.GetModPlayer<FiresawPlayer>().BeginSwing();
			}
			SwingPose.Apply(player, SwingAngle(player));
		}

		internal static void SwingEffects(Player player) {
			float done = Done(player);
			float prev = Done(player, 1);
			bool burning = Burning(player);
			if (prev < WindEnd && done >= WindEnd) {
				SoundEngine.PlaySound(SwingSound, player.Center);
				SoundEngine.PlaySound(RevSound, player.Center);
				if (burning) {
					SoundEngine.PlaySound(FireSound, player.Center);
				}
			}

			float facing = SwingAngle(player);
			float scale = player.GetAdjustedItemScale(player.HeldItem);
			SwingPose.Compute(player, facing, out Vector2 hand, out _);
			if (!MathSafety.IsFinite(hand) || !float.IsFinite(facing) || !float.IsFinite(scale)) {
				return;
			}
			if (burning) {
				for (float along = BladeStart; along <= FireReach; along += 29f) {
					Lighting.AddLight(SwingPose.BladePoint(player, hand, facing, along * scale, 0f), 0.85f, 0.45f, 0.12f);
				}
			}
			if (done < HitFrom || done >= HitTo || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			if (Main.rand.NextBool(2)) {
				Vector2 at = SwingPose.BladePoint(player, hand, facing, Main.rand.NextFloat(BladeStart, Reach) * scale, BladeRadius * scale);
				if (SafeSpawn.TryNewDust(at - new Vector2(2f), 4, 4, DustID.Iron, out Dust spark)) {
					spark.velocity = SwingPose.BladeDirection(player, facing) * 2f + Main.rand.NextVector2Circular(1f, 1f);
					spark.noGravity = true;
					spark.scale = 0.9f;
				}
			}
			if (burning) {
				for (int i = 0; i < 2; i++) {
					Vector2 at = SwingPose.BladePoint(player, hand, facing, Main.rand.NextFloat(BladeStart, FireReach) * scale, FireBelow * scale);
					if (SafeSpawn.TryNewDust(at - new Vector2(4f), 8, 8, DustID.Torch, out Dust ember)) {
						ember.noGravity = true;
						ember.velocity = Main.rand.NextVector2Circular(1.5f, 1.5f) - Vector2.UnitY * 0.6f;
						ember.scale = 1.4f;
					}
				}
			}
		}

		/// <summary>Only while the slash comes through; the box is the blade's bounds (vanilla cuts grass and pots with it),
		/// the real test is <see cref="CanMeleeAttackCollideWithNPC"/>.</summary>
		public override void UseItemHitbox(Player player, ref Rectangle hitbox, ref bool noHitbox) {
			float done = Done(player);
			if (done < HitFrom || done >= HitTo) {
				noHitbox = true;
				return;
			}
			bool fire = Burning(player);
			float scale = player.GetAdjustedItemScale(Item);
			float facing = SwingAngle(player);
			Vector2 a = SwingPose.BladePoint(player, player.itemLocation, facing, BladeStart * scale, 0f);
			Vector2 b = SwingPose.BladePoint(player, player.itemLocation, facing, (fire ? FireReach : Reach) * scale, fire ? FireBelow * scale : 0f);
			if (!MathSafety.IsFinite(a) || !MathSafety.IsFinite(b)) {
				noHitbox = true;
				return;
			}
			float r = (fire ? FireRadius : BladeRadius) * scale;
			int left = (int)(MathF.Min(a.X, b.X) - r), top = (int)(MathF.Min(a.Y, b.Y) - r);
			hitbox = new Rectangle(left, top, (int)(MathF.Abs(a.X - b.X) + 2f * r), (int)(MathF.Abs(a.Y - b.Y) + 2f * r));
		}

		/// <summary>The blade as drawn (on fire: with its flames and jet), as a capsule, at this tick's angle and half a tick
		/// and a tick back (it turns up to ~50 degrees a tick through the slash: an enemy between two poses must not slip
		/// through).</summary>
		public override bool? CanMeleeAttackCollideWithNPC(Rectangle meleeAttackHitbox, Player player, NPC target) {
			float done = Done(player);
			if (done < HitFrom || done >= HitTo) {
				return false;
			}
			bool fire = Burning(player);
			float scale = player.GetAdjustedItemScale(Item);
			float now = SwingAngle(player);
			float before = SwingAngle(player, 1);
			Rectangle box = target.Hitbox;
			return BladeHits(player, now, scale, fire, box) || BladeHits(player, (now + before) * 0.5f, scale, fire, box)
				|| BladeHits(player, before, scale, fire, box);
		}

		private static bool BladeHits(Player player, float facing, float scale, bool fire, Rectangle box) {
			SwingPose.Compute(player, facing, out Vector2 hand, out _);
			Vector2 a = SwingPose.BladePoint(player, hand, facing, BladeStart * scale, 0f);
			Vector2 b = SwingPose.BladePoint(player, hand, facing, (fire ? FireReach : Reach) * scale, fire ? FireBelow * scale : 0f);
			return SwingPose.CapsuleHitsRect(a, b, (fire ? FireRadius : BladeRadius) * scale, box);
		}

		public override void OnHitNPC(Player player, NPC target, NPC.HitInfo hit, int damageDone) {
			if (Burning(player)) {
				target.AddBuff(BuffID.OnFire, OnFireTicks);
			}
			if (player.whoAmI == Main.myPlayer && (CogpunkClientConfig.Instance?.ScreenShake ?? true)) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(target.Center, SwingPose.BladeDirection(player, SwingAngle(player)), 1.6f, 8f, 6,
					600f, "Cogpunk:Firesaw"));
			}
			if (Main.dedServ || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			for (int i = 0; i < 5; i++) {                       // the teeth bite: sparks (and embers on fire)
				if (SafeSpawn.TryNewDust(target.Center - new Vector2(8f), 16, 16, Burning(player) && i % 2 == 0 ? DustID.Torch : DustID.Iron,
					out Dust spark)) {
					spark.velocity = Main.rand.NextVector2Circular(3.5f, 3.5f) - Vector2.UnitY;
					spark.noGravity = i % 2 == 0;
					spark.scale = 1.1f;
				}
			}
		}

		public override void AddRecipes() {
			CreateRecipe()
				.AddIngredient<TarnishedBrassBar>(BarCost)
				.AddIngredient<PolishedMetal>(MetalCost)
				.AddIngredient<CondensedTar>(TarCost)
				.AddTile<RustPolisherTile>()
				.Register();
		}
	}
}
