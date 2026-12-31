using System;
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
	/// <summary>
	/// What sets one chainsaw greatsword apart from another: its sheets, where they are held, how far it reaches (px from the hand along the blade, at scale 1), its fire. One object a saw, made once.
	/// <para>The sheets (under <c>Content/Mechanist/Weapons/</c>, by <see cref="Name"/>): <c>Swing</c>, <see cref="Frames"/> square frames of <see cref="Size"/>, the chain running; <c>Fire</c>, as many of <see cref="FireSize"/>, the
	/// right click's fire over it, their bottom-left corners shared; <c>Trail</c> and <c>TrailFire</c>, the phantom slash. If they are there: <c>Swing_Glow</c>, what burns on it always; <c>Burn</c>, <see cref="BurnFrames"/> frames of
	/// the slash its fire leaves in the air.</para>
	/// </summary>
	public sealed record SawShape
	{
		public string Name { get; init; }
		public decimal Steam { get; init; }
		public decimal FireSteam { get; init; }

		public int Size { get; init; }
		public int FireSize { get; init; }
		public int Frames { get; init; }
		public int FrameTicks { get; init; } = 2;
		/// <summary>The hand on the blade's axis in a frame, from its left and its top; in the fire's, from its top.</summary>
		public int GripX { get; init; }
		public int GripY { get; init; }
		public int FireGripY { get; init; }

		/// <summary>The bar from the hand on, to its nose, and with its fire to the end of the jet; half its width with the teeth and with the flames; how far the flames hang under the axis.</summary>
		public float BladeStart { get; init; }
		public float Reach { get; init; }
		public float FireReach { get; init; }
		public float BladeRadius { get; init; }
		public float FireRadius { get; init; }
		public float FireBelow { get; init; }

		/// <summary>The crescents: the shoulder in a frame (X, Y) and the frame's size.</summary>
		public Rectangle Trail { get; init; }
		public Rectangle FireTrail { get; init; }

		/// <summary>The debuff its fire leaves, and for how long.</summary>
		public int Burn { get; init; }
		public int BurnTicks { get; init; }
		public int EmberDust { get; init; }
		public int SparkDust { get; init; } = DustID.Iron;
		public Vector3 FireLight { get; init; }
		/// <summary>What it gives off without its fire (none: zero).</summary>
		public Vector3 IdleLight { get; init; }
		public int BurnFrames { get; init; }
	}

	/// <summary>
	/// A Mechanist chainsaw greatsword (the Firesaw's, 2026-11-10; a base of its own since 0.99.0, for the Fel Firesaw): a down-slash, then an up-slash, turned to the cursor; every enemy the blade passes is struck once a swing. The right
	/// click is the same slash with the blade on fire: further, dearer, and it burns.
	/// <para>The owner's item animation drives the swing; the other clients time it from a message (<see cref="FiresawPlayer"/>). <see cref="FiresawLayer"/> draws it.</para>
	/// </summary>
	public abstract class SawSword : MechanistWeapon, IElementAtTimes
	{
		// the swing: fractions of the use; angles in the facing frame (radians, 0 ahead, + down, - up)
		public const float WindEnd = 0.24f, SlashEnd = 0.5f, OverEnd = 0.62f, SettleEnd = 0.85f;
		public const float HitFrom = WindEnd, HitTo = 0.56f;
		public const float High = -2.2f, Low = 1.0f;              // the slash's two ends: up behind the head, down ahead
		public const float PullBack = 0.3f, Overshoot = 0.2f;

		private static readonly SoundStyle SwingSound = SoundID.Item1 with { Pitch = -0.35f, Volume = 0.85f, PitchVariance = 0.15f };
		private static readonly SoundStyle RevSound = SoundID.Item22 with { Pitch = -0.1f, Volume = 0.45f, PitchVariance = 0.2f, MaxInstances = 2 };
		private static readonly SoundStyle FireSound = SoundID.Item34 with { Volume = 0.45f, PitchVariance = 0.2f, MaxInstances = 2 };

		public abstract SawShape Shape { get; }

		public override decimal SteamCost => Shape.Steam;

		/// <summary>The right click infuses the blade with fire: <see cref="SawShape.FireSteam"/> instead of <see cref="SawShape.Steam"/>.</summary>
		public override decimal SteamCostFor(Player player) => player.altFunctionUse == 2 ? Shape.FireSteam : Shape.Steam;

		public override LocalizedText Tooltip => base.Tooltip.WithFormatArgs(Shape.FireSteam, Shape.BurnTicks / 60);

		public override void SetStaticDefaults() {
			base.SetStaticDefaults();
			ItemID.Sets.ItemsThatAllowRepeatedRightClick[Type] = true;
			CogpunkSets.FireBlade[Type] = true;                       // while its fire runs (0.90.0)
		}

		/// <summary>What every saw has: <paramref name="damage"/> a blow, one a <paramref name="useTime"/> ticks.</summary>
		protected void SetSaw(int damage, int useTime, float knockback) {
			Item.damage = damage;
			Item.DamageType = ModContent.GetInstance<MechanistDamage>();
			Item.knockBack = knockback;
			Item.useStyle = ItemUseStyleID.Swing;
			Item.useTime = useTime;
			Item.useAnimation = useTime;
			Item.autoReuse = true;
			Item.noUseGraphic = true;                        // FiresawLayer draws it (the chain runs, the fire burns)
			Item.UseSound = null;                            // the slash plays its own sounds
			Item.width = 40;
			Item.height = 40;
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

		internal static void SwingEffects(Player player, SawShape it) {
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
			if (burning || it.IdleLight != Vector3.Zero) {
				for (float along = it.BladeStart; along <= (burning ? it.FireReach : it.Reach); along += 29f) {
					Lighting.AddLight(SwingPose.BladePoint(player, hand, facing, along * scale, 0f), burning ? it.FireLight : it.IdleLight);
				}
			}
			if (done < HitFrom || done >= HitTo || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			if (Main.rand.NextBool(2)) {
				Vector2 at = SwingPose.BladePoint(player, hand, facing, Main.rand.NextFloat(it.BladeStart, it.Reach) * scale, it.BladeRadius * scale);
				if (SafeSpawn.TryNewDust(at - new Vector2(2f), 4, 4, it.SparkDust, out Dust spark)) {
					spark.velocity = SwingPose.BladeDirection(player, facing) * 2f + Main.rand.NextVector2Circular(1f, 1f);
					spark.noGravity = true;
					spark.scale = 0.9f;
				}
			}
			if (burning) {
				for (int i = 0; i < 2; i++) {
					Vector2 at = SwingPose.BladePoint(player, hand, facing, Main.rand.NextFloat(it.BladeStart, it.FireReach) * scale, it.FireBelow * scale);
					if (SafeSpawn.TryNewDust(at - new Vector2(4f), 8, 8, it.EmberDust, out Dust ember)) {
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
			SawShape it = Shape;
			float scale = player.GetAdjustedItemScale(Item);
			float facing = SwingAngle(player);
			Vector2 a = SwingPose.BladePoint(player, player.itemLocation, facing, it.BladeStart * scale, 0f);
			Vector2 b = SwingPose.BladePoint(player, player.itemLocation, facing, (fire ? it.FireReach : it.Reach) * scale, fire ? it.FireBelow * scale : 0f);
			if (!MathSafety.IsFinite(a) || !MathSafety.IsFinite(b)) {
				noHitbox = true;
				return;
			}
			float r = (fire ? it.FireRadius : it.BladeRadius) * scale;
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

		private bool BladeHits(Player player, float facing, float scale, bool fire, Rectangle box) {
			SawShape it = Shape;
			SwingPose.Compute(player, facing, out Vector2 hand, out _);
			Vector2 a = SwingPose.BladePoint(player, hand, facing, it.BladeStart * scale, 0f);
			Vector2 b = SwingPose.BladePoint(player, hand, facing, (fire ? it.FireReach : it.Reach) * scale, fire ? it.FireBelow * scale : 0f);
			return SwingPose.CapsuleHitsRect(a, b, (fire ? it.FireRadius : it.BladeRadius) * scale, box);
		}

		public override void OnHitNPC(Player player, NPC target, NPC.HitInfo hit, int damageDone) {
			SawShape it = Shape;
			if (Burning(player)) {
				target.AddBuff(it.Burn, it.BurnTicks);
			}
			if (player.whoAmI == Main.myPlayer && (CogpunkClientConfig.Instance?.ScreenShake ?? true)) {
				Main.instance.CameraModifiers.Add(new PunchCameraModifier(target.Center, SwingPose.BladeDirection(player, SwingAngle(player)), 1.6f, 8f, 6,
					600f, "Cogpunk:Firesaw"));
			}
			if (Main.dedServ || !CogpunkClientConfig.RollEffect()) {
				return;
			}
			for (int i = 0; i < 5; i++) {                       // the teeth bite: sparks (and embers on fire)
				if (SafeSpawn.TryNewDust(target.Center - new Vector2(8f), 16, 16, Burning(player) && i % 2 == 0 ? it.EmberDust : it.SparkDust,
					out Dust spark)) {
					spark.velocity = Main.rand.NextVector2Circular(3.5f, 3.5f) - Vector2.UnitY;
					spark.noGravity = i % 2 == 0;
					spark.scale = 1.1f;
				}
			}
		}
	}
}
